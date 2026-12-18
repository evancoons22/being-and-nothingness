"""Run Network Topology (Cliques) & Outside Observer SDE Monte Carlo experiments."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from behavior_graph.network_sde import (
    NetworkSimConfig,
    ObserverConfig,
    run_network_monte_carlo,
    run_network_simulation,
    summarize_network_mc,
)


def _echo_series(res, stride: int = 5) -> dict:
    """Compute per-step intra-clique dispersion, inter-clique polarization, and echo index."""
    T, N, _ = res.a.shape
    C = res.config.n_cliques
    cids = res.clique_ids
    ts, intra_s, inter_s, echo_s, fric_s = [], [], [], [], []
    for t in range(0, T, stride):
        a_t = res.a[t]
        centroids = np.array([a_t[cids == c].mean(axis=0) for c in range(C)])
        intra = float(np.mean([np.linalg.norm(a_t[i] - centroids[cids[i]]) for i in range(N)]))
        dists = [
            float(np.linalg.norm(centroids[c1] - centroids[c2]))
            for c1 in range(C)
            for c2 in range(c1 + 1, C)
        ]
        inter = float(np.mean(dists)) if dists else 0.0
        ts.append(t)
        intra_s.append(round(intra, 4))
        inter_s.append(round(inter, 4))
        echo_s.append(round(inter / (intra + 0.05), 4))
        fric_s.append(round(float(np.mean(res.friction[t])), 4))
    return {
        "t": ts,
        "intra": intra_s,
        "inter": inter_s,
        "echo_index": echo_s,
        "friction": fric_s,
        "final_a": np.round(res.a[-1], 4).tolist(),
        "clique_ids": cids.tolist(),
    }


def main() -> None:
    out_dir = Path("results")
    out_dir.mkdir(parents=True, exist_ok=True)
    n_runs = 20

    conditions = {
        "utility_cliques": NetworkSimConfig(
            regime="utility", p_in=0.90, p_out=0.04, seed=100
        ),
        "complete_graph": NetworkSimConfig(
            regime="le_regard", p_in=1.0, p_out=1.0, seed=100
        ),
        "cliques_none": NetworkSimConfig(
            regime="le_regard",
            p_in=0.90,
            p_out=0.04,
            observer=ObserverConfig(mode="none"),
            seed=100,
        ),
        "cliques_totalizing": NetworkSimConfig(
            regime="le_regard",
            p_in=0.90,
            p_out=0.04,
            observer=ObserverConfig(mode="totalizing", start_step=200, end_step=500),
            seed=100,
        ),
        "cliques_individuating": NetworkSimConfig(
            regime="le_regard",
            p_in=0.90,
            p_out=0.04,
            observer=ObserverConfig(mode="individuating", start_step=200, end_step=500),
            seed=100,
        ),
    }

    summaries = {}
    samples = {}
    for name, cfg in conditions.items():
        print(f"Running {name} ({n_runs} Monte Carlo runs, N=36, T=500)...")
        runs = run_network_monte_carlo(cfg, n_runs=n_runs)
        summaries[name] = summarize_network_mc(runs)
        # Pick a representative run near median echo_chamber_index for clean visualization
        sample_res = run_network_simulation(cfg)
        samples[name] = _echo_series(sample_res, stride=5)
        s = summaries[name]
        print(
            f"  {name:22s} | echo={s['echo_chamber_index']['mean']:.2f} "
            f"| dEcho={s['delta_echo_chamber_index']['mean']:+.2f} "
            f"| intra={s['intra_clique_dispersion']['mean']:.3f} "
            f"| inter={s['inter_clique_polarization']['mean']:.3f} "
            f"| gap={s['spectral_gap']['mean']:.3f}"
        )

    print("Running bridge-density sweep (p_out from 0.00 to 1.00)...")
    p_outs = [0.0, 0.02, 0.05, 0.10, 0.20, 0.35, 0.60, 1.0]
    bridge_sweep = []
    for po in p_outs:
        cfg_po = NetworkSimConfig(
            regime="le_regard", p_in=0.90, p_out=po, n_steps=400, seed=300
        )
        runs_po = run_network_monte_carlo(cfg_po, n_runs=12)
        s_po = summarize_network_mc(runs_po, pre_window=(80, 160), post_window=(260, 400))
        bridge_sweep.append(
            {
                "p_out": po,
                "echo_index_mean": s_po["echo_chamber_index"]["mean"],
                "echo_index_std": s_po["echo_chamber_index"]["std"],
                "intra_mean": s_po["intra_clique_dispersion"]["mean"],
                "inter_mean": s_po["inter_clique_polarization"]["mean"],
                "spectral_gap_mean": s_po["spectral_gap"]["mean"],
            }
        )

    payload = {
        "n_runs": n_runs,
        "n_agents": 36,
        "n_cliques": 3,
        "n_steps": 500,
        "observer_start_step": 200,
        "summaries": summaries,
        "bridge_sweep": bridge_sweep,
        "samples": samples,
    }
    out_path = out_dir / "network_sde_results.json"
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Saved network SDE results to {out_path}")


if __name__ == "__main__":
    main()
