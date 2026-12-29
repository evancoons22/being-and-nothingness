"""Run the controlled study. Resumable: finished files are reused.

  uv run python scripts/run_study.py solo  --model deepseek
  uv run python scripts/run_study.py run   --model deepseek --first 0 --n 18 --cap 6
Pilot replicates use --pilot and are stored apart from study data.
"""

from __future__ import annotations

import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from behavior_graph import study as S
from behavior_graph.llm_clients import DialogueLLMClient, GeminiDecisionClient

ROOT = Path("results/study")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["solo", "run"])
    ap.add_argument("--model", choices=["deepseek", "gemini"], required=True)
    ap.add_argument("--first", type=int, default=0)
    ap.add_argument("--n", type=int, default=1)
    ap.add_argument("--cap", type=float, default=1.0, help="USD cap for this invocation")
    ap.add_argument("--samples", type=int, default=10)
    ap.add_argument("--parallel", type=int, default=3, help="replicates at once")
    ap.add_argument("--pilot", action="store_true")
    a = ap.parse_args()

    if a.model == "deepseek":
        client = DialogueLLMClient(timeout=90, max_retries=6)
        assert client.backend_name == "deepseek", "DEEPSEEK_API_KEY missing; refusing silent fallback"
        ask = S.Asker(client.generate_json, [client.usage], a.cap, 0.7)
    else:
        client = GeminiDecisionClient(timeout=90, max_retries=6)
        ask = S.Asker(client.decide_json, [client.usage], a.cap, 0.7)
    out = ROOT / a.model / ("pilot" if a.pilot else "main")
    solo_path = ROOT / a.model / "solo.json"
    start = time.time()
    try:
        if a.what == "solo":
            S._save(solo_path, S.run_solo(ask, a.samples))
        else:
            motions = json.loads((ROOT / "motions.json").read_text())
            errors = []

            def one(r: int) -> None:
                try:
                    S.run_replicate(ask, r, motions, out)
                    print(f"replicate {r} done, ${ask.spent():.2f}, {time.time() - start:.0f}s", flush=True)
                except Exception as exc:  # report every failure, keep the rest going
                    errors.append((r, repr(exc)))
                    print(f"replicate {r} FAILED: {exc!r}", flush=True)

            with ThreadPoolExecutor(a.parallel) as pool:
                list(pool.map(one, range(a.first, a.first + a.n)))
            if errors:
                raise SystemExit(f"{len(errors)} replicate(s) incomplete; rerun to resume")
    finally:
        usage = client.usage.to_dict() | {"what": a.what, "model": client.model, "pilot": a.pilot, "seconds": round(time.time() - start)}
        ROOT.mkdir(parents=True, exist_ok=True)
        with (ROOT / "spend.jsonl").open("a") as fh:
            fh.write(json.dumps(usage) + "\n")
        print(usage)


if __name__ == "__main__":
    main()
