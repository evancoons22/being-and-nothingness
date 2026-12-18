"""Run Asymmetric Observation (Single-Clique Spotlight + Bystanders) SDE Monte Carlo."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from behavior_graph.network_sde import (
    NetworkSimConfig,
    ObserverConfig,
    run_network_monte_carlo,
    run_network_simulation,
    summarize_asymmetric_mc,
)


def _pack_asymmetric_series(res, target_clique: int = 0, stride: int = 5) -> dict:
    T, N, _ = res.a.shape
    C = res.config.n_cliques
    cids = res.clique_ids
    bystanders = [c for c in range(C) if c != target_clique]
    ts, t_intra, b_intra, tb_dist, bb_dist = [], [], [], [], []
    for t in range(0, T, stride):
        at = res.a[t]
        cents = np.array([at[cids == c].mean(axis=0) for c in range(C)])
        t_mask = cids == target_clique
        b_mask = ~t_mask
        ts.append(t)
        t_intra.append(round(float(np.mean(np.linalg.norm(at[t_mask] - cents[target_clique], axis=-1))), 4))
        b_intra.append(
            round(float(np.mean([np.linalg.norm(at[i] - cents[cids[i]]) for i in np.flatnonzero(b_mask)])), 4)
        )
        tb_dist.append(round(float(np.mean([np.linalg.norm(cents[target_clique] - cents[b]) for b in bystanders])), 4))
        bb_dist.append(round(float(np.linalg.norm(cents[bystanders[0]] - cents[bystanders[1]])), 4))
    return {
        "t": ts,
        "target_intra": t_intra,
        "bystander_intra": b_intra,
        "target_to_bystander": tb_dist,
        "bystander_to_bystander": bb_dist,
        "final_a": np.round(res.a[-1], 4).tolist(),
        "mid_a": np.round(res.a[290], 4).tolist(),
        "clique_ids": cids.tolist(),
    }


def main() -> None:
    out_dir = Path("results")
    out_dir.mkdir(parents=True, exist_ok=True)
    n_runs = 25

    pre_win = (100, 180)
    spot_win = (220, 300)
    post_win = (380, 500)

    configs = {
        "no_observer": NetworkSimConfig(
            regime="le_regard",
            p_in=0.90,
            p_out=0.04,
            observer=ObserverConfig(mode="none"),
            seed=400,
        ),
        "symmetric_spotlight": NetworkSimConfig(
            regime="le_regard",
            p_in=0.90,
            p_out=0.04,
            observer=ObserverConfig(
                mode="totalizing",
                start_step=180,
                end_step=300,
                target_cliques=(),
            ),
            seed=400,
        ),
        "asymmetric_spotlight": NetworkSimConfig(
            regime="le_regard",
            p_in=0.90,
            p_out=0.04,
            observer=ObserverConfig(
                mode="totalizing",
                start_step=180,
                end_step=300,
                target_cliques=(0,),
                bystander_recoil=0.25,
            ),
            seed=400,
        ),
    }

    summaries = {}
    samples = {}
    for name, cfg in configs.items():
        print(f"Running {name} ({n_runs} runs x 500 steps x 36 agents)...")
        runs = run_network_monte_carlo(cfg, n_runs=n_runs)
        summaries[name] = summarize_asymmetric_mc(
            runs,
            target_clique=0,
            pre_window=pre_win,
            spotlight_window=spot_win,
            post_window=post_win,
        )
        samples[name] = _pack_asymmetric_series(run_network_simulation(cfg), target_clique=0, stride=5)
        s = summaries[name]
        print(
            f"  {name:22s} | t_intra: {s['target_intra_pre']['mean']:.3f}->{s['target_intra_during']['mean']:.3f}->{s['target_intra_post']['mean']:.3f} "
            f"| T-B dist: {s['target_to_bystander_pre']['mean']:.3f}->{s['target_to_bystander_during']['mean']:.3f}->{s['target_to_bystander_post']['mean']:.3f} "
            f"| B-B dist: {s['bystander_to_bystander_pre']['mean']:.3f}->{s['bystander_to_bystander_during']['mean']:.3f}->{s['bystander_to_bystander_post']['mean']:.3f}"
        )

    payload = {
        "n_runs": n_runs,
        "n_agents": 36,
        "n_cliques": 3,
        "n_steps": 500,
        "spotlight_window": [180, 300],
        "summaries": summaries,
        "samples": samples,
    }
    out_path = out_dir / "asymmetric_sde_results.json"
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Saved asymmetric SDE results to {out_path}")


if __name__ == "__main__":
    main()
