"""Run Monte Carlo SDE experiments & phase-transition sweep for Le Regard."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from behavior_graph.markov_analysis import (
    estimate_transition_matrix,
    stationary_distribution,
    summarize_monte_carlo,
)
from behavior_graph.sde_engine import (
    ROLE_NAMES,
    ShockConfig,
    SimulationConfig,
    run_monte_carlo,
    run_simulation,
)


def main() -> None:
    out_dir = Path("results")
    out_dir.mkdir(parents=True, exist_ok=True)

    n_runs = 30
    n_agents = 12
    n_steps = 500

    print(f"[1/4] Running Utility baseline ({n_runs} runs x {n_steps} steps x {n_agents} agents)...")
    cfg_utility = SimulationConfig(
        n_agents=n_agents,
        n_steps=n_steps,
        regime="utility",
        seed=100,
    )
    res_utility = run_monte_carlo(cfg_utility, n_runs=n_runs)
    sum_utility = summarize_monte_carlo(res_utility)

    print(f"[2/4] Running Le Regard regime ({n_runs} runs x {n_steps} steps x {n_agents} agents)...")
    cfg_regard = SimulationConfig(
        n_agents=n_agents,
        n_steps=n_steps,
        regime="le_regard",
        seed=100,
    )
    res_regard = run_monte_carlo(cfg_regard, n_runs=n_runs)
    sum_regard = summarize_monte_carlo(res_regard)

    print(f"[3/4] Running Look Stigma Shock hysteresis comparison ({n_runs} runs each)...")
    shock = ShockConfig(
        kind="look_stigma",
        start_step=150,
        end_step=220,
        target_agents=(0, 1, 2),
        vector=(0.85, -0.85),
        strength=0.9,
    )
    pre_window = (50, 150)
    post_window = (350, 500)

    cfg_utility_shock = SimulationConfig(
        n_agents=n_agents,
        n_steps=n_steps,
        regime="utility",
        seed=200,
        shock=shock,
    )
    res_utility_shock = run_monte_carlo(cfg_utility_shock, n_runs=n_runs)
    sum_utility_shock = summarize_monte_carlo(
        res_utility_shock, pre_window=pre_window, post_window=post_window
    )

    cfg_regard_shock = SimulationConfig(
        n_agents=n_agents,
        n_steps=n_steps,
        regime="le_regard",
        seed=200,
        shock=shock,
    )
    res_regard_shock = run_monte_carlo(cfg_regard_shock, n_runs=n_runs)
    sum_regard_shock = summarize_monte_carlo(
        res_regard_shock, pre_window=pre_window, post_window=post_window
    )

    print("[4/4] Running phase-transition sweep over look_weight...")
    look_weights = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.3, 1.6, 2.0]
    sweep_rows = []
    for lw in look_weights:
        cfg_lw = SimulationConfig(
            n_agents=n_agents,
            n_steps=400,
            regime="le_regard",
            look_weight=lw,
            seed=300,
        )
        runs_lw = run_monte_carlo(cfg_lw, n_runs=15)
        s_lw = summarize_monte_carlo(runs_lw)
        sweep_rows.append(
            {
                "look_weight": lw,
                "tail_lock_rate_mean": s_lw["tail_lock_rate"]["mean"],
                "tail_lock_rate_std": s_lw["tail_lock_rate"]["std"],
                "spectral_gap_mean": s_lw["spectral_gap"]["mean"],
                "spectral_gap_std": s_lw["spectral_gap"]["std"],
                "action_dispersion_mean": s_lw["action_dispersion"]["mean"],
                "action_dispersion_std": s_lw["action_dispersion"]["std"],
                "excess_bits_mean": s_lw["excess_bits_per_step"]["mean"],
                "excess_bits_std": s_lw["excess_bits_per_step"]["std"],
                "mean_bad_faith": s_lw["mean_bad_faith"]["mean"],
                "mean_friction": s_lw["mean_friction"]["mean"],
            }
        )

    # Empirical pooled transition matrices and stationary distributions
    P_util = np.mean([estimate_transition_matrix(r.roles) for r in res_utility], axis=0)
    P_reg = np.mean([estimate_transition_matrix(r.roles) for r in res_regard], axis=0)
    pi_util = stationary_distribution(P_util)
    pi_reg = stationary_distribution(P_reg)

    # Representative single trajectories for plotting (subsampled every 2 steps)
    sample_util = run_simulation(cfg_utility)
    sample_reg = run_simulation(cfg_regard)
    sample_shock_util = run_simulation(cfg_utility_shock)
    sample_shock_reg = run_simulation(cfg_regard_shock)

    def _pack_sample(res, stride: int = 2) -> dict:
        return {
            "t": list(range(0, res.a.shape[0], stride)),
            "a": np.round(res.a[::stride, :6, :], 4).tolist(),
            "p": np.round(res.p[::stride, :6, :], 4).tolist(),
            "L_bar": np.round(res.L_bar[::stride, :6, :], 4).tolist(),
            "mean_friction": np.round(np.mean(res.friction[::stride], axis=1), 4).tolist(),
            "mean_bad_faith": np.round(np.mean(res.bad_faith[::stride], axis=1), 4).tolist(),
            "target_L_bar": np.round(np.mean(res.L_bar[::stride, :3, :], axis=1), 4).tolist(),
            "target_a": np.round(np.mean(res.a[::stride, :3, :], axis=1), 4).tolist(),
        }

    payload = {
        "role_names": list(ROLE_NAMES),
        "n_runs": n_runs,
        "n_agents": n_agents,
        "n_steps": n_steps,
        "summaries": {
            "utility": sum_utility,
            "le_regard": sum_regard,
            "utility_shock": sum_utility_shock,
            "le_regard_shock": sum_regard_shock,
        },
        "transition_matrices": {
            "utility": np.round(P_util, 4).tolist(),
            "le_regard": np.round(P_reg, 4).tolist(),
            "pi_utility": np.round(pi_util, 4).tolist(),
            "pi_le_regard": np.round(pi_reg, 4).tolist(),
        },
        "phase_sweep": sweep_rows,
        "samples": {
            "utility": _pack_sample(sample_util),
            "le_regard": _pack_sample(sample_reg),
            "utility_shock": _pack_sample(sample_shock_util),
            "le_regard_shock": _pack_sample(sample_shock_reg),
        },
    }

    out_path = out_dir / "sde_results.json"
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Saved SDE results to {out_path}")

    # Concise console summary
    for name, s in [
        ("Utility", sum_utility),
        ("Le Regard", sum_regard),
        ("Utility + Shock", sum_utility_shock),
        ("Le Regard + Shock", sum_regard_shock),
    ]:
        line = (
            f"  {name:18s} | lock={s['tail_lock_rate']['mean']:.3f} "
            f"| gap={s['spectral_gap']['mean']:.3f} "
            f"| strat={s['action_dispersion']['mean']:.3f} "
            f"| nonMarkov={s['excess_bits_per_step']['mean']:.4f}"
        )
        if "role_l1_distance" in s:
            line += f" | hyst_L1={s['role_l1_distance']['mean']:.3f}"
        print(line)


if __name__ == "__main__":
    main()
