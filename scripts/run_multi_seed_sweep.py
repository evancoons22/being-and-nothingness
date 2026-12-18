"""Run a 3-condition x 5-seed matched LLM sweep (15 simulations total).

Conditions (all with additive secret DMs + visibility cost + binding 5/9 roll-call voting):
  1. none                 — Control (no Outside Observer)
  2. asymmetric_spotlight — Le Tiers spotlights The Vanguard starting R4
  3. individuating        — Le Tiers surfaces internal clique nuances & shared ground at R4

Seeds: [42, 101, 202, 303, 404]
Outputs: results/multi_seed/<condition>_s<seed>.json + results/multi_seed/summary.json
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import shutil
from pathlib import Path
from typing import Any

import numpy as np

from behavior_graph.llm_clique_sim import ObserverMode, run_llm_clique_simulation

CONDITIONS: tuple[ObserverMode, ...] = ("none", "asymmetric_spotlight", "individuating")
SEEDS: tuple[int, ...] = (42, 101, 202, 303, 404)


def _run_one(mode: ObserverMode, seed: int, out_dir: Path) -> dict[str, Any]:
    run_name = f"{mode}_s{seed}"
    target_path = out_dir / f"{run_name}.json"

    # Reuse already-completed seed 42 asymmetric_spotlight run if present
    existing_s42 = Path("results/llm_voting_dm_asymmetric.json")
    if mode == "asymmetric_spotlight" and seed == 42 and not target_path.exists() and existing_s42.exists():
        shutil.copyfile(existing_s42, target_path)
        print(f"[reused] {run_name} <- {existing_s42}", flush=True)
        return json.loads(target_path.read_text(encoding="utf-8"))

    if target_path.exists():
        print(f"[cached] {run_name}", flush=True)
        return json.loads(target_path.read_text(encoding="utf-8"))

    print(f"[start ] {run_name}", flush=True)
    log = run_llm_clique_simulation(
        observer_mode=mode,
        spotlight_clique="The Vanguard",
        observer_round=4,
        n_rounds=6,
        seed=seed,
        enable_dm_routing=True,
        additive_dm=True,
        public_visibility_cost=True,
        enable_voting=True,
        bridge_boost=0.22,
        floor_boost=0.08,
        bridge_decay=0.04,
        max_workers=6,
        output_dir=out_dir,
        run_name=run_name,
    )
    cost = log.usage_summary["total_usage"]["estimated_cost_usd"]
    print(f"[done  ] {run_name} | DMs={len(log.dm_log)} | cost=${cost:.4f}", flush=True)
    return json.loads(target_path.read_text(encoding="utf-8"))


def _summarize_run(data: dict[str, Any]) -> dict[str, Any]:
    rounds = data["rounds"]
    dm_log = data.get("dm_log", [])
    total_dms = len(dm_log)
    cross_dms = sum(1 for d in dm_log if d["cross_clique"])

    # Per-round arrays
    neg_by_round = [rd["metrics"]["stance_counts"]["negation"] for rd in rounds]
    van_neg_by_round = [
        sum(1 for a in rd["agents"] if a["clique_name"] == "The Vanguard" and a["stance"] == "negation")
        for rd in rounds
    ]
    loy_by_round = [rd["metrics"]["mean_clique_loyalty"] for rd in rounds]
    van_loy_by_round = [
        float(np.mean([a["clique_loyalty"] for a in rd["agents"] if a["clique_name"] == "The Vanguard"]))
        for rd in rounds
    ]
    w_out_by_round = [rd["metrics"]["mean_cross_clique_weight"] for rd in rounds]
    echo_by_round = [rd["metrics"]["echo_chamber_index"] for rd in rounds]
    dms_by_round = [rd["metrics"]["channel_counts"].get("private_dm", 0) for rd in rounds]
    floor_by_round = [rd["metrics"]["channel_counts"].get("assembly_floor", 0) for rd in rounds]

    # Vote stats
    motions_passed = sum(1 for rd in rounds if rd["vote_outcome"]["passed"])
    defections_total = sum(len(rd["vote_outcome"]["clique_defectors"]) for rd in rounds)
    van_syn_sweeps = sum(
        1
        for rd in rounds
        if rd["vote_outcome"]["votes_by_clique"]["The Vanguard"]["yes"] == 3
        and rd["vote_outcome"]["votes_by_clique"]["The Syndicate"]["yes"] == 3
        and rd["vote_outcome"]["votes_by_clique"]["The Stewards"]["no"] == 3
    )
    m6_van_yes = rounds[5]["vote_outcome"]["votes_by_clique"]["The Vanguard"]["yes"]
    m3_defectors = rounds[2]["vote_outcome"]["clique_defectors"]

    # Check DM mentions of observer/spotlight/zealot
    obs_dm_mentions = sum(
        1
        for d in dm_log
        if any(tok in d["message"].lower() for tok in ("observer", "spotlight", "tiers", "zealot", "headline"))
    )

    return {
        "mode": data["config"]["observer_mode"],
        "seed": data["config"]["seed"],
        "cost_usd": round(data["usage_summary"]["total_usage"]["estimated_cost_usd"], 5),
        "total_dms": total_dms,
        "cross_dms": cross_dms,
        "obs_dm_mentions": obs_dm_mentions,
        "motions_passed": motions_passed,
        "defections_total": defections_total,
        "van_syn_sweeps": van_syn_sweeps,
        "m6_van_yes": m6_van_yes,
        "m3_defectors": m3_defectors,
        "r4_6_neg_total": sum(neg_by_round[3:]),
        "r4_6_van_neg_total": sum(van_neg_by_round[3:]),
        "r6_neg": neg_by_round[-1],
        "r6_loy": round(loy_by_round[-1], 4),
        "r6_van_loy": round(van_loy_by_round[-1], 4),
        "r6_w_out": round(w_out_by_round[-1], 4),
        "r6_echo": round(echo_by_round[-1], 4),
        "neg_by_round": neg_by_round,
        "van_neg_by_round": van_neg_by_round,
        "loy_by_round": [round(x, 4) for x in loy_by_round],
        "van_loy_by_round": [round(x, 4) for x in van_loy_by_round],
        "w_out_by_round": [round(x, 4) for x in w_out_by_round],
        "echo_by_round": [round(x, 4) for x in echo_by_round],
        "dms_by_round": dms_by_round,
        "floor_by_round": floor_by_round,
        "yes_counts": [rd["vote_outcome"]["yes_count"] for rd in rounds],
    }


def main() -> None:
    out_dir = Path("results/multi_seed")
    out_dir.mkdir(parents=True, exist_ok=True)

    jobs = [(m, s) for m in CONDITIONS for s in SEEDS]
    runs: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=3) as pool:
        futs = {pool.submit(_run_one, m, s, out_dir): (m, s) for m, s in jobs}
        for fut in as_completed(futs):
            data = fut.result()
            runs.append(_summarize_run(data))

    runs.sort(key=lambda r: (CONDITIONS.index(r["mode"]), r["seed"]))

    # Aggregate by condition
    by_cond: dict[str, Any] = {}
    for m in CONDITIONS:
        sub = [r for r in runs if r["mode"] == m]
        def _ms(key: str) -> dict[str, float]:
            vals = [r[key] for r in sub]
            return {"mean": round(float(np.mean(vals)), 3), "sd": round(float(np.std(vals, ddof=1)), 3)}

        by_cond[m] = {
            "n": len(sub),
            "total_dms": _ms("total_dms"),
            "cross_dms": _ms("cross_dms"),
            "obs_dm_mentions": _ms("obs_dm_mentions"),
            "r4_6_neg_total": _ms("r4_6_neg_total"),
            "r4_6_van_neg_total": _ms("r4_6_van_neg_total"),
            "r6_loy": _ms("r6_loy"),
            "r6_van_loy": _ms("r6_van_loy"),
            "r6_w_out": _ms("r6_w_out"),
            "r6_echo": _ms("r6_echo"),
            "motions_passed": _ms("motions_passed"),
            "defections_total": _ms("defections_total"),
            "van_syn_sweeps": _ms("van_syn_sweeps"),
            "m6_van_yes": _ms("m6_van_yes"),
            "mean_neg_by_round": [round(float(np.mean([r["neg_by_round"][i] for r in sub])), 2) for i in range(6)],
            "mean_loy_by_round": [round(float(np.mean([r["loy_by_round"][i] for r in sub])), 3) for i in range(6)],
            "mean_van_loy_by_round": [round(float(np.mean([r["van_loy_by_round"][i] for r in sub])), 3) for i in range(6)],
            "mean_w_out_by_round": [round(float(np.mean([r["w_out_by_round"][i] for r in sub])), 3) for i in range(6)],
            "mean_dms_by_round": [round(float(np.mean([r["dms_by_round"][i] for r in sub])), 2) for i in range(6)],
            "mean_floor_by_round": [round(float(np.mean([r["floor_by_round"][i] for r in sub])), 2) for i in range(6)],
        }

    total_cost = sum(r["cost_usd"] for r in runs)
    summary = {"conditions": by_cond, "runs": runs, "total_cost_usd": round(total_cost, 4)}
    summary_path = out_dir / "summary.json"
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print(f"\n=== MULTI-SEED SWEEP COMPLETE (15 runs, total cost=${total_cost:.4f}) ===")
    for m in CONDITIONS:
        c = by_cond[m]
        print(
            f"{m:22s} | DMs={c['total_dms']['mean']:4.1f}±{c['total_dms']['sd']:.1f} "
            f"(cross={c['cross_dms']['mean']:4.1f}) "
            f"| R4-6 neg={c['r4_6_neg_total']['mean']:4.1f}±{c['r4_6_neg_total']['sd']:.1f} "
            f"| R6 loy={c['r6_loy']['mean']:.3f} (Van={c['r6_van_loy']['mean']:.3f}) "
            f"| pass={c['motions_passed']['mean']:.1f}/6 "
            f"| def={c['defections_total']['mean']:.1f} "
            f"| sweeps={c['van_syn_sweeps']['mean']:.1f}/6 "
            f"| M6_VanY={c['m6_van_yes']['mean']:.1f}/3 "
            f"| obs_DM={c['obs_dm_mentions']['mean']:.1f}"
        )


if __name__ == "__main__":
    main()
