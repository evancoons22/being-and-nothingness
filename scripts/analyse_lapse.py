"""Code accounts with both model families, then run the planned tests.

  uv run python scripts/analyse_lapse.py code  --coder gemini --tag main   # and deepseek
  uv run python scripts/analyse_lapse.py stats --tag main
"""

from __future__ import annotations

import argparse
import json
from concurrent.futures import ThreadPoolExecutor

from behavior_graph import lapse_analysis as A
from behavior_graph import study as S
from behavior_graph.study_analysis import kappa
from run_lapse import ROOT, log_spend, make_asker

MODELS = ("deepseek", "gemini")


def load(tag: str) -> list[dict]:
    return [r | {"model": m} for m in MODELS for r in json.loads((ROOT / m / tag / "answers.json").read_text())]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["code", "stats"])
    ap.add_argument("--coder", choices=MODELS)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--cap", type=float, default=1.0)
    a = ap.parse_args()
    records = load(a.tag)
    jobs = [(i, arm) for i in range(len(records)) for arm in A.CODED_ARMS]
    path = lambda coder: ROOT / f"codes_{a.tag}_{coder}.json"
    if a.what == "code":
        client, ask = make_asker(a.coder, a.cap, temperature=0.2)
        with ThreadPoolExecutor(48) as pool:
            codes = list(pool.map(lambda j: A.code_account(ask, records[j[0]], j[1]), jobs))
        S._save(path(a.coder), {f"{i}/{arm}": c for (i, arm), c in zip(jobs, codes)})
        print("flagged:", sum("flagged" in c for c in codes), "of", len(codes))
        log_spend(client, what="code", tag=a.tag)
        return
    codes = {c: json.loads(path(c).read_text()) for c in MODELS}
    agree = {
        arm: {c: kappa(*[[codes[m][f"{i}/{x}"][c] for i, x in jobs if x == arm] for m in MODELS]) for c in A.CODES}
        for arm in A.CODED_ARMS
    }
    for i, arm in jobs:  # texts are always scored by the other family
        records[i][arm] |= codes["gemini" if records[i]["model"] == "deepseek" else "deepseek"][f"{i}/{arm}"]
    result = A.analyse(records) | {
        "kappa": agree,
        "records": {m: {act: sum(r["model"] == m and r["act"] == act for r in records) for act in ("lapse", "keep")} for m in MODELS},
        "knows": sum(r["knows"] for r in records) / len(records),
    }
    S._save(ROOT / f"analysis_{a.tag}.json", result)
    for part in ("planned", "unplanned"):
        print(part)
        for r in result[part]:
            print(f"  {r['name']:<72} n={r['n']} {r['diff']:+.2f} [{r['lo']:+.2f},{r['hi']:+.2f}] p={r['p']:.4f} holm={r.get('p_holm', float('nan')):.4f} {({k: round(v, 2) for k, v in r['by_model'].items()})}")
    print(json.dumps({k: result[k] for k in ("means", "kappa", "records", "knows")}, indent=1))


if __name__ == "__main__":
    main()
