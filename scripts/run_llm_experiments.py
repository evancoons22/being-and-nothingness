"""Run live LLM Commons Council experiments (Utility vs. Le Regard + Look Shock)."""

from __future__ import annotations

import json
from pathlib import Path

from behavior_graph.llm_sim import run_llm_simulation


def main() -> None:
    out_dir = Path("results")
    out_dir.mkdir(parents=True, exist_ok=True)

    print("[1/2] Running live LLM Commons Council: UTILITY control (6 agents x 6 rounds)...")
    log_util = run_llm_simulation(
        mode="utility",
        n_rounds=6,
        seed=42,
        shock_round=3,
        shock_target="Mira Vance",
        shock_label="corrupt gatekeeper",
        output_dir=out_dir,
        run_name="llm_utility_control",
    )
    print(
        f"  Done! Saved {log_util.output_path} | "
        f"calls={log_util.usage_summary['total_usage']['calls']} | "
        f"est_cost=${log_util.usage_summary['total_usage']['estimated_cost_usd']:.4f}"
    )

    print("[2/2] Running live LLM Commons Council: LE REGARD + Look Shock (6 agents x 8 rounds)...")
    log_reg = run_llm_simulation(
        mode="le_regard",
        n_rounds=8,
        seed=42,
        shock_round=4,
        shock_target="Mira Vance",
        shock_label="corrupt gatekeeper",
        output_dir=out_dir,
        run_name="llm_le_regard_shock",
    )
    print(
        f"  Done! Saved {log_reg.output_path} | "
        f"calls={log_reg.usage_summary['total_usage']['calls']} | "
        f"est_cost=${log_reg.usage_summary['total_usage']['estimated_cost_usd']:.4f} | "
        f"dialogue_backend={log_reg.usage_summary['dialogue_backend']}"
    )

    # Save quick comparison summary
    summary = {
        "utility": {
            "run_id": log_util.run_id,
            "output_path": log_util.output_path,
            "usage": log_util.usage_summary,
            "round_mean_friction": [r.mean_friction for r in log_util.rounds],
            "round_mean_bad_faith": [r.mean_bad_faith for r in log_util.rounds],
        },
        "le_regard": {
            "run_id": log_reg.run_id,
            "output_path": log_reg.output_path,
            "usage": log_reg.usage_summary,
            "round_mean_friction": [r.mean_friction for r in log_reg.rounds],
            "round_mean_bad_faith": [r.mean_bad_faith for r in log_reg.rounds],
        },
    }
    (out_dir / "llm_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
