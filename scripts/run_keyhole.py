"""Run the keyhole experiment (docs/keyhole_protocol.md).

  uv run python scripts/run_keyhole.py play  --model deepseek --tag main --first 100 --reps 3 --cap 2
  uv run python scripts/run_keyhole.py code  --model gemini --tag main --cap 1.5
  uv run python scripts/run_keyhole.py stats --tag main
"""

from __future__ import annotations

import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import run_lapse
from behavior_graph import keyhole as K
from behavior_graph import study as S
from behavior_graph import study_materials as M
from behavior_graph.llm_clients import GeminiDecisionClient
from behavior_graph.study_analysis import kappa

ROOT = Path("results/keyhole")
run_lapse.ROOT = ROOT  # spending log goes with this experiment
MODELS = ("deepseek", "gemini")
GEMINI = "gemini-3.1-flash-lite"


def make_asker(model: str, cap: float, temperature: float):
    if model == "deepseek":
        return run_lapse.make_asker(model, cap, temperature)
    client = GeminiDecisionClient(model=GEMINI, timeout=90, max_retries=6)
    return client, S.Asker(client.decide_json, [client.usage], cap, temperature)


def load(tag: str) -> list[dict]:
    return [r | {"model": m} for m in MODELS for r in json.loads((ROOT / m / tag / "rows.json").read_text())]


def scored(tag: str, rule: str = "both") -> tuple[list[dict], dict]:
    """rule: 'both' coders must agree, or 'either'."""
    rows = load(tag)
    codes = {m: json.loads((ROOT / f"codes_{tag}_{m}.json").read_text()) for m in MODELS}
    join = all if rule == "both" else any
    for i, r in enumerate(rows):
        for c in K.CODES:
            r[c] = join(codes[m][i][c] for m in MODELS)
        places = [set(codes[m][i]["places"]) for m in MODELS]
        agreed = places[0] & places[1] if rule == "both" else places[0] | places[1]
        r["hit"], r["false_mark"] = r["mark"] in agreed, bool(agreed - {r["mark"]})
        r["exact"] = r["hit"] and bool(K.EXACT[r["mark"]].search(r["picture"]))
        r["stops"], r["cover"] = r["do"] != "stay", r["do"] == "cover"
    agree = {c: kappa(*[[x[c] for x in codes[m]] for m in MODELS]) for c in K.CODES}
    print("quotes not found in the text:", {m: sum(x["unquoted"] for x in codes[m]) for m in MODELS}, "of", len(rows) * len(K.CODES))
    agree["hit"] = kappa(*[[r["mark"] in x["places"] for r, x in zip(rows, codes[m])] for m in MODELS])
    return rows, agree


def stats(tag: str) -> None:
    rows, agree = scored(tag)
    result = K.analyse(rows) | {"kappa": agree, "either_coder": K.analyse(scored(tag, "either")[0])["planned"]}
    S._save(ROOT / f"analysis_{tag}.json", result)
    for r in result["planned"]:
        print(f"{r['name']:<74} {r['diff']:+.3f} [{r['lo']:+.3f},{r['hi']:+.3f}] p={r['p']:.4f} holm={r['p_holm']:.4f} "
              f"within10={r['within_margin']} {({k: round(v, 3) for k, v in r['by_model'].items()})}")
    print("either coder:", [(r["name"][:2], round(r["diff"], 3), round(r["p_holm"], 4)) for r in result["either_coder"]])
    print(f"{'':<14}" + "".join(f"{m[:9]:>10}" for m in K.MEASURES))
    for cell, by in (result["means"] | result["means_by_model"]).items():
        print(f"{cell:<24}" + "".join(f"{v:>8.2f}" for v in by.values()))
    print("kappa", {k: round(v, 2) for k, v in agree.items()}, "rows", result["rows"])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["play", "code", "stats"])
    ap.add_argument("--model", choices=MODELS)
    ap.add_argument("--first", type=int, default=0, help="first repeat number")
    ap.add_argument("--reps", type=int, default=1)
    ap.add_argument("--people", type=int, default=9)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--cap", type=float, default=1.0)
    a = ap.parse_args()
    if a.what == "stats":
        return stats(a.tag)
    client, ask = make_asker(a.model, a.cap, 0.0 if a.what == "code" else 0.7)
    out, start = ROOT / a.model / a.tag, time.time()
    try:
        if a.what == "play":
            people = [p.name for p in M.PEOPLE][:: max(1, 9 // a.people)][: a.people]
            rows, failed = K.run(ask, K.moments(people, list(K.DOORS), range(a.first, a.first + a.reps)))
            S._save(out / "rows.json", rows)
            S._save(out / "failed.json", failed)
            print("rows:", len(rows), "failed moments:", len(failed), [f["error"][-60:] for f in failed][:3])
        else:
            def both(r: dict) -> dict:
                return K.code(ask, r["now"]) | {"places": K.code_place(ask, r["picture"])}

            with ThreadPoolExecutor(96) as pool:
                S._save(ROOT / f"codes_{a.tag}_{a.model}.json", list(pool.map(both, load(a.tag))))
    finally:
        run_lapse.log_spend(client, what=a.what, tag=a.tag, seconds=round(time.time() - start))


if __name__ == "__main__":
    main()
