"""LLM client wrappers with usage tracking, retries, and safe JSON parsing.

Provides:
- :class:`UsageTracker`: Thread-safe token and cost accounting.
- :class:`GeminiDecisionClient`: Structured JSON decision client backed by the
  Gemini REST API via ``httpx``.
- :class:`DialogueLLMClient`: OpenAI-compatible DeepSeek client with automatic
  fallback to :class:`GeminiDecisionClient` when ``DEEPSEEK_API_KEY`` is unset.
"""

from __future__ import annotations

import json
import os
import random
import re
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx
from dotenv import load_dotenv

_SYSTEM_ENV_PATH = Path("/etc/being-and-nothingness/being-and-nothingness.env")
if _SYSTEM_ENV_PATH.is_file():
    load_dotenv(_SYSTEM_ENV_PATH)
load_dotenv()

# Approximate USD pricing per 1M tokens (input, output).
# DeepSeek uses its higher peak-hour rate, so estimates err on the expensive side.
_MODEL_PRICING_PER_1M: dict[str, tuple[float, float]] = {
    "gemini-3.5-flash-lite": (0.30, 2.50),
    "gemini-3.1-flash-lite": (0.25, 1.50),
    "gemini-2.5-flash": (0.15, 0.60),
    "gemini-2.5-flash-lite": (0.10, 0.40),
    "gemini-2.5-pro": (1.25, 10.00),
    "gemini-2.0-flash": (0.10, 0.40),
    "gemini-1.5-flash": (0.075, 0.30),
    "deepseek-chat": (0.30, 1.20),
    "deepseek-reasoner": (0.55, 2.19),
}
_DEFAULT_PRICING_PER_1M: tuple[float, float] = (0.20, 0.80)

_RETRYABLE_STATUS_CODES: frozenset[int] = frozenset({408, 429, 500, 502, 503, 504})
_CODE_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL | re.IGNORECASE)


def _estimate_cost_usd(
    model: str,
    prompt_tokens: int,
    completion_tokens: int,
) -> float:
    """Estimate USD cost for a single call given model name and token counts."""
    normalized = model.lower()
    in_rate, out_rate = _DEFAULT_PRICING_PER_1M
    for prefix, rates in _MODEL_PRICING_PER_1M.items():
        if normalized.startswith(prefix):
            in_rate, out_rate = rates
            break
    return (prompt_tokens * in_rate + completion_tokens * out_rate) / 1_000_000.0


def _parse_json_object(raw_text: str) -> dict[str, Any]:
    """Safely parse a JSON object from an LLM response string.

    Handles raw JSON, markdown-fenced JSON blocks, and minor leading/trailing
    prose around a top-level JSON object.
    """
    text = raw_text.strip()
    if not text:
        raise ValueError("Empty response text; expected JSON object.")

    # Direct parse first.
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    # Try fenced code block extraction.
    fence_match = _CODE_FENCE_RE.search(text)
    if fence_match:
        fenced = fence_match.group(1).strip()
        try:
            parsed = json.loads(fenced)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass

    # Fallback: slice from first '{' to last '}'.
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        candidate = text[start : end + 1]
        parsed = json.loads(candidate)
        if isinstance(parsed, dict):
            return parsed

    raise ValueError(f"Could not extract a JSON object from model output: {text[:160]!r}")


@dataclass
class UsageTracker:
    """Thread-safe tracker for LLM API calls, token counts, and estimated cost."""

    calls: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    estimated_cost_usd: float = 0.0
    _lock: threading.Lock = field(
        default_factory=threading.Lock,
        init=False,
        repr=False,
        compare=False,
    )

    def record(
        self,
        prompt_tokens: int,
        completion_tokens: int,
        model: str,
    ) -> None:
        """Record token usage and update estimated cost for one API call."""
        cost = _estimate_cost_usd(model, prompt_tokens, completion_tokens)
        with self._lock:
            self.calls += 1
            self.prompt_tokens += max(0, int(prompt_tokens))
            self.completion_tokens += max(0, int(completion_tokens))
            self.estimated_cost_usd += cost

    def merge(self, other: UsageTracker) -> UsageTracker:
        """Return a new UsageTracker combining ``self`` and ``other``."""
        with self._lock, other._lock:
            return UsageTracker(
                calls=self.calls + other.calls,
                prompt_tokens=self.prompt_tokens + other.prompt_tokens,
                completion_tokens=self.completion_tokens + other.completion_tokens,
                estimated_cost_usd=self.estimated_cost_usd + other.estimated_cost_usd,
            )

    def to_dict(self) -> dict[str, Any]:
        """Serialize usage statistics into a plain dictionary."""
        with self._lock:
            return {
                "calls": self.calls,
                "prompt_tokens": self.prompt_tokens,
                "completion_tokens": self.completion_tokens,
                "total_tokens": self.prompt_tokens + self.completion_tokens,
                "estimated_cost_usd": round(self.estimated_cost_usd, 6),
            }


class GeminiDecisionClient:
    """Gemini REST API client for structured JSON decision outputs."""

    _BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        timeout: float = 45.0,
        max_retries: int = 4,
        base_backoff_s: float = 1.0,
        usage: UsageTracker | None = None,
    ) -> None:
        load_dotenv()
        resolved_key = (api_key if api_key is not None else os.getenv("GEMINI_API_KEY", "")).strip()
        self._api_key = resolved_key
        self.model = (model or os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")).strip()
        self.timeout = timeout
        self.max_retries = max_retries
        self.base_backoff_s = base_backoff_s
        self.usage = usage if usage is not None else UsageTracker()
        self._client = httpx.Client(timeout=timeout)

    def __repr__(self) -> str:
        key_state = "configured" if self._api_key else "missing"
        return f"GeminiDecisionClient(model={self.model!r}, api_key={key_state})"

    def close(self) -> None:
        """Close the underlying HTTP connection pool."""
        self._client.close()

    def __enter__(self) -> GeminiDecisionClient:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def decide_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.4,
    ) -> dict[str, Any]:
        """Request a structured JSON object from the Gemini generateContent API."""
        if not self._api_key:
            raise RuntimeError(
                "GEMINI_API_KEY is not set. Add GEMINI_API_KEY to your environment or .env file."
            )

        url = f"{self._BASE_URL}/{self.model}:generateContent"
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self._api_key,
        }
        payload: dict[str, Any] = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "responseMimeType": "application/json",
                "temperature": temperature,
            },
        }

        last_error: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                response = self._client.post(url, headers=headers, json=payload)
                if response.status_code in _RETRYABLE_STATUS_CODES:
                    raise httpx.HTTPStatusError(
                        f"Gemini API returned retryable HTTP {response.status_code}",
                        request=response.request,
                        response=response,
                    )
                if response.status_code >= 400:
                    # Avoid echoing headers/keys; include only status and short body excerpt.
                    body_snippet = response.text[:300]
                    raise RuntimeError(
                        f"Gemini API error HTTP {response.status_code}: {body_snippet}"
                    )

                data = response.json()
                usage_meta = data.get("usageMetadata", {})
                self.usage.record(
                    prompt_tokens=int(usage_meta.get("promptTokenCount", 0)),
                    # Thinking tokens are billed as output but reported separately.
                    completion_tokens=int(usage_meta.get("candidatesTokenCount", 0))
                    + int(usage_meta.get("thoughtsTokenCount", 0)),
                    model=self.model,
                )

                candidates = data.get("candidates") or []
                if not candidates:
                    raise ValueError("Gemini response contained no candidates.")
                parts = candidates[0].get("content", {}).get("parts") or []
                text = "".join(str(p.get("text", "")) for p in parts if isinstance(p, dict))
                return _parse_json_object(text)

            except (httpx.TransportError, httpx.HTTPStatusError, ValueError, json.JSONDecodeError) as exc:
                last_error = exc
                if attempt >= self.max_retries:
                    break
                sleep_s = self.base_backoff_s * (2**attempt) + random.uniform(0.0, 0.35)
                time.sleep(sleep_s)

        raise RuntimeError(
            f"GeminiDecisionClient failed after {self.max_retries + 1} attempts: {last_error}"
        ) from last_error


class DialogueLLMClient:
    """Dialogue & inner-monologue LLM client targeting DeepSeek with Gemini fallback."""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
        timeout: float = 45.0,
        max_retries: int = 4,
        base_backoff_s: float = 1.0,
        usage: UsageTracker | None = None,
        fallback_client: GeminiDecisionClient | None = None,
    ) -> None:
        load_dotenv()
        resolved_key = (
            api_key if api_key is not None else os.getenv("DEEPSEEK_API_KEY", "")
        ).strip()
        self._api_key = resolved_key
        self.base_url = (
            base_url or os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")
        ).rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries
        self.base_backoff_s = base_backoff_s
        self.usage = usage if usage is not None else UsageTracker()

        self._client: httpx.Client | None = None
        self._fallback: GeminiDecisionClient | None = None
        self._owns_fallback: bool = False

        if self._api_key:
            self.backend_name = "deepseek"
            self.model = (model or os.getenv("DEEPSEEK_MODEL", "deepseek-chat")).strip()
            self._client = httpx.Client(timeout=timeout)
        else:
            self.backend_name = "gemini-fallback"
            if fallback_client is not None:
                self._fallback = fallback_client
                self._owns_fallback = False
                self.usage = fallback_client.usage
            else:
                self._fallback = GeminiDecisionClient(
                    timeout=timeout,
                    max_retries=max_retries,
                    base_backoff_s=base_backoff_s,
                    usage=self.usage,
                )
                self._owns_fallback = True
            self.model = self._fallback.model

    def __repr__(self) -> str:
        return (
            f"DialogueLLMClient(backend={self.backend_name!r}, model={self.model!r})"
        )

    def close(self) -> None:
        """Close underlying HTTP resources owned by this client."""
        if self._client is not None:
            self._client.close()
        if self._fallback is not None and self._owns_fallback:
            self._fallback.close()

    def __enter__(self) -> DialogueLLMClient:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.7,
    ) -> dict[str, Any]:
        """Generate a structured JSON object via DeepSeek or Gemini fallback."""
        if self._fallback is not None:
            return self._fallback.decide_json(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=temperature,
            )

        assert self._client is not None
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._api_key}",
        }
        payload: dict[str, Any] = {
            "model": self.model,
            "temperature": temperature,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }

        last_error: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                response = self._client.post(url, headers=headers, json=payload)
                if response.status_code in _RETRYABLE_STATUS_CODES:
                    raise httpx.HTTPStatusError(
                        f"DeepSeek API returned retryable HTTP {response.status_code}",
                        request=response.request,
                        response=response,
                    )
                if response.status_code >= 400:
                    body_snippet = response.text[:300]
                    raise RuntimeError(
                        f"DeepSeek API error HTTP {response.status_code}: {body_snippet}"
                    )

                data = response.json()
                usage_obj = data.get("usage") or {}
                self.usage.record(
                    prompt_tokens=int(usage_obj.get("prompt_tokens", 0)),
                    completion_tokens=int(usage_obj.get("completion_tokens", 0)),
                    model=self.model,
                )

                choices = data.get("choices") or []
                if not choices:
                    raise ValueError("DeepSeek response contained no choices.")
                content = str(choices[0].get("message", {}).get("content", ""))
                return _parse_json_object(content)

            except (httpx.TransportError, httpx.HTTPStatusError, ValueError, json.JSONDecodeError) as exc:
                last_error = exc
                if attempt >= self.max_retries:
                    break
                sleep_s = self.base_backoff_s * (2**attempt) + random.uniform(0.0, 0.35)
                time.sleep(sleep_s)

        raise RuntimeError(
            f"DialogueLLMClient failed after {self.max_retries + 1} attempts: {last_error}"
        ) from last_error
