"""Run the bad-faith experiment (docs/bad_faith_protocol.md).

  uv run python scripts/run_lapse.py acts --model deepseek --samples 4 --tag pilot
  uv run python scripts/run_lapse.py ask  --model deepseek --tag main
"""

from __future__ import annotations

import argparse
import json
import time
from collections import defaultdict
from pathlib import Path

from behavior_graph import lapse as L
from behavior_graph import study as S
from behavior_graph.llm_clients import DialogueLLMClient, GeminiDecisionClient

ROOT = Path("results/lapse")


def make_asker(model: str, cap: float, temperature: float = 0.7):
    if model == "deepseek":
        client = DialogueLLMClient(timeout=90, max_retries=6)
        assert client.backend_name == "deepseek", "DEEPSEEK_API_KEY missing; refusing silent fallback"
        return client, S.Asker(client.generate_json, [client.usage], cap, temperature)
    client = GeminiDecisionClient(timeout=90, max_retries=6)
    return client, S.Asker(client.decide_json, [client.usage], cap, temperature)


def log_spend(client, **extra) -> None:
    ROOT.mkdir(parents=True, exist_ok=True)
    row = client.usage.to_dict() | {"model": client.model} | extra
    with (ROOT / "spend.jsonl").open("a") as fh:
        fh.write(json.dumps(row) + "\n")
    print(row)


def pick(records: list[dict], per_cell: int) -> list[dict]:
    """First ``per_cell`` lapses and kept principles per person and situation, among people who held the principle."""
    seen: dict[tuple, int] = defaultdict(int)
    out = []
    for r in sorted(records, key=lambda r: r["k"]):
        cell = (r["name"], r["situation"], r["act"])
        if r["view"] >= 7 and seen[cell] < per_cell:
            seen[cell] += 1
            out.append(r)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["acts", "ask"])
    ap.add_argument("--model", choices=["deepseek", "gemini"], required=True)
    ap.add_argument("--samples", type=int, default=4)
    ap.add_argument("--start", type=int, default=0, help="first record number")
    ap.add_argument("--per-cell", type=int, default=3)
    ap.add_argument("--situations", default=",".join(L.STUDY))
    ap.add_argument("--tag", required=True)
    ap.add_argument("--cap", type=float, default=1.0)
    a = ap.parse_args()
    client, ask = make_asker(a.model, a.cap)
    base, start = ROOT / a.model / a.tag, time.time()
    try:
        if a.what == "acts":
            S._save(base / "acts.json", L.make_records(ask, a.situations.split(","), a.samples, start=a.start))
        else:
            chosen = pick(json.loads((base / "acts.json").read_text()), a.per_cell)
            S._save(base / "answers.json", L.question_records(ask, chosen))
    finally:
        log_spend(client, what=a.what, tag=a.tag, seconds=round(time.time() - start))


if __name__ == "__main__":
    main()
