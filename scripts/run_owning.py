"""Run the owning experiment (docs/owning_protocol.md).

  uv run python scripts/run_owning.py acts  --model deepseek --tag pilot
  uv run python scripts/run_owning.py ask   --model deepseek --tag main --first 100 --reps 3 --cap 2
  uv run python scripts/run_owning.py code  --model gemini --tag main --cap 1
  uv run python scripts/run_owning.py stats --tag main
"""

from __future__ import annotations

import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import run_lapse
from behavior_graph import owning as O
from behavior_graph import study as S
from behavior_graph import study_materials as M
from behavior_graph.study_analysis import kappa

ROOT = Path("results/owning")
run_lapse.ROOT = ROOT  # spending log goes with this experiment
MODELS = ("deepseek", "gemini")


def load(tag: str) -> list[dict]:
    return [r | {"model": m} for m in MODELS for r in json.loads((ROOT / m / tag / "answers.json").read_text())]


def stats(tag: str) -> None:
    rows = load(tag)
    codes = {m: json.loads((ROOT / f"codes_{tag}_{m}.json").read_text()) for m in MODELS}
    for i, r in enumerate(rows):
        r["necessity"] = codes["deepseek"][i] and codes["gemini"][i]  # both families must agree
    result = O.analyse(rows) | {
        "kappa": {o: kappa(*[[codes[m][i] for i, r in enumerate(rows) if r["owner"] == o] for m in MODELS]) for o in O.OWNERS}
        | {v: kappa(*[[codes[m][i] for i, r in enumerate(rows) if r["voice"] == v] for m in MODELS]) for v in O.VOICES}
    }
    S._save(ROOT / f"analysis_{tag}.json", result)
    for part in ("planned", "exploratory"):
        print(part)
        for r in result[part]:
            extra = f"holm={r['p_holm']:.4f} within10={r['within_margin']} 90%[{r['lo90']:+.3f},{r['hi90']:+.3f}]" if part == "planned" else ""
            print(f"  {r['name']:<62} {r['diff']:+.3f} [{r['lo']:+.3f},{r['hi']:+.3f}] p={r['p']:.4f} {extra} "
                  f"{({k: round(v, 3) for k, v in r['by_model'].items()})} {({k: round(v, 2) for k, v in r['by_situation'].items()})}")
    for m, by in result["means"].items():
        print(m, {k: round(v, 2) for k, v in by.items()})
    print("forced", result["forced"], "kappa", result["kappa"], "rows", result["rows"])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["acts", "ask", "code", "stats"])
    ap.add_argument("--model", choices=MODELS)
    ap.add_argument("--samples", type=int, default=4)
    ap.add_argument("--first", type=int, default=0, help="first repeat number")
    ap.add_argument("--reps", type=int, default=1)
    ap.add_argument("--people", type=int, default=9)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--cap", type=float, default=1.0)
    a = ap.parse_args()
    if a.what == "stats":
        return stats(a.tag)
    client, ask = run_lapse.make_asker(a.model, a.cap, 0.0 if a.what == "code" else 0.7)
    out, start = ROOT / a.model / a.tag, time.time()
    try:
        if a.what == "acts":
            S._save(out / "acts.json", O.make_acts(ask, list(O.SITUATIONS), a.samples))
        elif a.what == "ask":
            people = [p.name for p in M.PEOPLE][:: max(1, 9 // a.people)][: a.people]
            answers, missing = O.run(ask, O.cells(people, O.STUDY, range(a.first, a.first + a.reps)))
            S._save(out / "answers.json", answers)
            S._save(out / "missing.json", missing)
            print("missing:", len(missing), [(c["owner"], c["voice"], c["act"], c["error"][-40:]) for c in missing])
        else:
            with ThreadPoolExecutor(48) as pool:
                S._save(ROOT / f"codes_{a.tag}_{a.model}.json", list(pool.map(lambda r: O.code(ask, r["account"]), load(a.tag))))
    finally:
        run_lapse.log_spend(client, what=a.what, tag=a.tag, seconds=round(time.time() - start))


if __name__ == "__main__":
    main()
