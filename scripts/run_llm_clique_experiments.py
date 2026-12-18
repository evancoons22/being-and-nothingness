"""Run live Hybrid LLM (Gemini + DeepSeek) Clique & Outside Observer experiments."""

from __future__ import annotations

import json
from pathlib import Path

from behavior_graph.llm_clique_sim import run_llm_clique_simulation


def main() -> None:
    out_dir = Path("results")
    out_dir.mkdir(parents=True, exist_ok=True)

    tot_path = out_dir / "llm_clique_totalizing.json"
    if tot_path.exists():
        print(f"[1/2] Reusing existing {tot_path}")
        tot_data = json.loads(tot_path.read_text(encoding="utf-8"))
    else:
        print("[1/2] Running Hybrid LLM Cliques + TOTALIZING Outside Observer (9 agents x 6 rounds)...")
        log_tot = run_llm_clique_simulation(
            observer_mode="totalizing",
            n_rounds=6,
            observer_round=4,
            seed=42,
            output_dir=out_dir,
            run_name="llm_clique_totalizing",
        )
        tot_data = log_tot.model_dump()
    print(
        f"  Totalizing | echo={[round(x, 2) for x in tot_data['metrics_history']['echo_chamber_index']]} | "
        f"loyalty={[round(x, 2) for x in tot_data['metrics_history']['mean_clique_loyalty']]} | "
        f"cost=${tot_data['usage_summary']['total_usage']['estimated_cost_usd']:.4f}"
    )

    print("[2/2] Running Hybrid LLM Cliques + INDIVIDUATING Outside Observer (9 agents x 6 rounds)...")
    log_ind = run_llm_clique_simulation(
        observer_mode="individuating",
        n_rounds=6,
        observer_round=4,
        seed=42,
        output_dir=out_dir,
        run_name="llm_clique_individuating",
    )
    ind_data = log_ind.model_dump()
    print(
        f"  Individuating | echo={[round(x, 2) for x in ind_data['metrics_history']['echo_chamber_index']]} | "
        f"loyalty={[round(x, 2) for x in ind_data['metrics_history']['mean_clique_loyalty']]} | "
        f"cost=${ind_data['usage_summary']['total_usage']['estimated_cost_usd']:.4f}"
    )

    summary = {
        "totalizing": {
            "output_path": str(tot_path),
            "usage": tot_data["usage_summary"],
            "metrics": tot_data["metrics_history"],
        },
        "individuating": {
            "output_path": log_ind.output_path,
            "usage": ind_data["usage_summary"],
            "metrics": ind_data["metrics_history"],
        },
    }
    (out_dir / "llm_clique_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
