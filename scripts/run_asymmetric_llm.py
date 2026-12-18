"""Run live Hybrid LLM (Gemini + DeepSeek) Asymmetric Spotlight experiment."""

from __future__ import annotations

from pathlib import Path

from behavior_graph.llm_clique_sim import run_llm_clique_simulation


def main() -> None:
    out_dir = Path("results")
    out_dir.mkdir(parents=True, exist_ok=True)
    print("Running Hybrid LLM Asymmetric Spotlight on 'The Vanguard' (9 agents x 6 rounds)...")
    log = run_llm_clique_simulation(
        observer_mode="asymmetric_spotlight",
        spotlight_clique="The Vanguard",
        observer_round=4,
        n_rounds=6,
        seed=42,
        output_dir=out_dir,
        run_name="llm_asymmetric_spotlight",
    )
    print(
        f"Done! {log.output_path} | "
        f"calls={log.usage_summary['total_usage']['calls']} | "
        f"cost=${log.usage_summary['total_usage']['estimated_cost_usd']:.4f}"
    )


if __name__ == "__main__":
    main()
