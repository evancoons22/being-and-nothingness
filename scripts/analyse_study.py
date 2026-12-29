"""Blind-code the study texts, then run the planned analysis.

  uv run python scripts/analyse_study.py code --cap 3
  uv run python scripts/analyse_study.py stats
"""

from __future__ import annotations

import argparse
import json
import random
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from behavior_graph import study as S
from behavior_graph import study_analysis as A
from behavior_graph.llm_clients import DialogueLLMClient, GeminiDecisionClient

ROOT = Path("results/study")
PLAN = {"deepseek": range(0, 9), "gemini": range(9, 18)}
CODES_PATH = ROOT / "codes.json"


def texts(data):
    return {f"{m}|{r}|{c}|{row['session']}|{row['name']}": row
            for (m, r), conds in data.items() for c, rows in conds.items() for row in rows}


def code(cap: float) -> None:
    items = texts(A.load(ROOT, PLAN))
    ds, gm = DialogueLLMClient(timeout=90, max_retries=6), GeminiDecisionClient(timeout=90, max_retries=6)
    usages = [ds.usage, gm.usage]
    coder = {"deepseek": S.Asker(ds.generate_json, usages, cap, 0.0), "gemini": S.Asker(gm.decide_json, usages, cap, 0.0)}
    other = {"deepseek": "gemini", "gemini": "deepseek"}
    keys = sorted(items)
    random.Random(7).shuffle(keys)
    done = json.loads(CODES_PATH.read_text()) if CODES_PATH.exists() else {"main": {}, "second": {}}
    jobs = [("main", k, other[k.split("|")[0]]) for k in keys] + [("second", k, k.split("|")[0]) for k in keys[:400]]
    jobs = [j for j in jobs if j[1] not in done[j[0]]]

    def one(job):
        try:
            return job, A.code_text(coder[job[2]], items[job[1]])
        except Exception as exc:
            return job, repr(exc)

    with ThreadPoolExecutor(96) as pool:
        results = list(pool.map(one, jobs))
    failed = [r for r in results if isinstance(r[1], str)]
    for (kind, key, _), got in results:
        if not isinstance(got, str):
            done[kind][key] = got
    S._save(CODES_PATH, done)
    with (ROOT / "spend.jsonl").open("a") as fh:
        for client in (ds, gm):
            fh.write(json.dumps(client.usage.to_dict() | {"what": "coding", "model": client.model}) + "\n")
    print(f"coded {len(results) - len(failed)}, failed {len(failed)}, ${sum(u.estimated_cost_usd for u in usages):.2f}", failed[:2])


def stats() -> None:
    data, codes = A.load(ROOT, PLAN), json.loads(CODES_PATH.read_text())
    items = texts(data)
    missing = set(items) - set(codes["main"])
    if missing:
        raise SystemExit(f"{len(missing)} texts are not coded yet")
    for key, row in items.items():
        row.update(codes["main"][key])
    result = A.analyse(data, {m: json.loads((ROOT / m / "solo.json").read_text()) for m in PLAN})
    second = codes["second"]
    result["kappa"] = {c: A.kappa([codes["main"][k][c] for k in second], [second[k][c] for k in second]) for c in A.CODES}
    result["turns"] = len(items)
    S._save(ROOT / "analysis.json", result)
    print("n =", result["n"], "| texts", len(items), "| kappa", {k: round(v, 2) for k, v in result["kappa"].items()})
    for outcome, rows in result["outcomes"].items():
        print(f"\n## {outcome}  " + " ".join(f"{c}={v:.2f}" for c, v in result["means"][outcome].items()))
        for r in rows:
            print(f"{r['name']:4} {r['treatment']:16}-{r['comparison']:21} {r['who']:6} {r['comparison_mean']:.2f}->{r['treatment_mean']:.2f} "
                  f"d={r['diff']:+.3f} [{r['lo']:+.3f},{r['hi']:+.3f}] p={r['p']:.4f} holm={r.get('p_holm', float('nan')):.3f} "
                  + " ".join(f"{m}={v:+.2f}" for m, v in r["by_model"].items()))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["code", "stats"])
    ap.add_argument("--cap", type=float, default=3.0)
    a = ap.parse_args()
    code(a.cap) if a.what == "code" else stats()
