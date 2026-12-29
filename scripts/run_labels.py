"""Run the label experiment (docs/labels_protocol.md).

  uv run python scripts/run_labels.py play  --model deepseek --tag main --first 100 --reps 2 --cap 1.2
  uv run python scripts/run_labels.py code  --model gemini --tag main --cap 0.8
  uv run python scripts/run_labels.py stats --tag main
"""

from __future__ import annotations

import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import run_keyhole
import run_lapse
from behavior_graph import labels as B
from behavior_graph import study as S
from behavior_graph import study_materials as M
from behavior_graph.study_analysis import kappa

ROOT = Path("results/labels")
MODELS = ("deepseek", "gemini")


def load(tag: str) -> list[dict]:
    return [r | {"model": m} for m in MODELS for r in json.loads((ROOT / m / tag / "rows.json").read_text())]


def coded(tag: str) -> list[dict]:
    """Labelled people from the first repeat; coding the rest would add cost and no planned test needs it."""
    rows = load(tag)
    first = min(r["k"] for r in rows)
    return [r for r in rows if r["label"] != "none" and r["k"] == first]


def stats(tag: str) -> None:
    rows, some = load(tag), coded(tag)
    codes = {m: json.loads((ROOT / f"codes_{tag}_{m}.json").read_text()) for m in MODELS}
    agree = {v: kappa(*[[c == v for c in codes[m]] for m in MODELS]) for v in ("right", "wrong")}
    verdicts = {}
    for b in B.BASES:
        for l in ("same", "opposite"):
            idx = [i for i, r in enumerate(some) if r["basis"] == b and r["label"] == l]
            verdicts[f"{b}/{l}"] = {v: sum(all(codes[m][i] == v for m in MODELS) for i in idx) / len(idx) for v in ("right", "wrong")}
    result = B.analyse(rows) | {"kappa": agree, "verdicts": verdicts}
    S._save(ROOT / f"analysis_{tag}.json", result)
    for r in result["planned"]:
        print(f"{r['name']:<76} {r['diff']:+.3f} [{r['lo']:+.3f},{r['hi']:+.3f}] p={r['p']:.4f} holm={r['p_holm']:.4f} within10={r['within_margin']} "
              f"{({k: round(v, 2) for k, v in r['by_model'].items()})} {({k: round(v, 2) for k, v in r['by_trait'].items()})}")
    print(f"{'':<28}" + "".join(f"{m:>14}" for m in B.MEASURES))
    for cell, by in result["means"].items():
        print(f"{cell:<28}" + "".join(f"{v:>14.2f}" for v in by.values()))
    print("verdicts", {k: {a: round(x, 2) for a, x in v.items()} for k, v in verdicts.items()})
    print("kappa", {k: round(v, 2) for k, v in agree.items()}, "rows", result["rows"], "coded", len(some))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["play", "code", "stats"])
    ap.add_argument("--model", choices=MODELS)
    ap.add_argument("--first", type=int, default=0, help="first repeat number")
    ap.add_argument("--reps", type=int, default=1)
    ap.add_argument("--people", type=int, default=9)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--cap", type=float, default=0.5)
    a = ap.parse_args()
    if a.what == "stats":
        return stats(a.tag)
    client, ask = run_keyhole.make_asker(a.model, a.cap, 0.0 if a.what == "code" else 0.7)
    run_lapse.ROOT = ROOT
    out, start = ROOT / a.model / a.tag, time.time()
    try:
        if a.what == "play":
            people = [p.name for p in M.PEOPLE][:: max(1, 9 // a.people)][: a.people]
            rows, failed = B.run(ask, B.cells(people, range(a.first, a.first + a.reps)))
            S._save(out / "rows.json", rows)
            S._save(out / "failed.json", failed)
            print("rows:", len(rows), "failed:", len(failed), [f["error"][-60:] for f in failed][:3])
        else:
            with ThreadPoolExecutor(96) as pool:
                S._save(ROOT / f"codes_{a.tag}_{a.model}.json", list(pool.map(lambda r: B.code(ask, r), coded(a.tag))))
    finally:
        run_lapse.log_spend(client, what=a.what, tag=a.tag, seconds=round(time.time() - start))


if __name__ == "__main__":
    main()
