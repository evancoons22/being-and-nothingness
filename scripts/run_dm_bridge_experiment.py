"""Run Hybrid LLM (Gemini + DeepSeek) Clique simulation with Agent-Chosen DM & Bridge Routing."""

from __future__ import annotations

from pathlib import Path

from behavior_graph.llm_clique_sim import run_llm_clique_simulation


def main() -> None:
    out_dir = Path("results")
    out_dir.mkdir(parents=True, exist_ok=True)

    print("Running Hybrid LLM Cliques + DM/Bridge Routing + Asymmetric Spotlight (9 agents x 6 rounds)...")
    log = run_llm_clique_simulation(
        observer_mode="asymmetric_spotlight",
        spotlight_clique="The Vanguard",
        observer_round=4,
        n_rounds=6,
        seed=42,
        enable_dm_routing=True,
        bridge_boost=0.22,
        floor_boost=0.08,
        bridge_decay=0.04,
        output_dir=out_dir,
        run_name="llm_dm_bridge_asymmetric",
    )

    print(
        f"\nSaved: {log.output_path} | calls={log.usage_summary['total_usage']['calls']} "
        f"| cost=${log.usage_summary['total_usage']['estimated_cost_usd']:.4f}"
    )
    print("\n--- Per-Round Routing & Graph Rewiring ---")
    for rd in log.rounds:
        m = rd.metrics
        print(
            f"R{rd.round_index} | channels={m.channel_counts} "
            f"| cross_clique_DMs={m.cross_clique_dm_count} "
            f"| mean_out_W={m.mean_cross_clique_weight:.3f} "
            f"| echo={m.echo_chamber_index:.2f} "
            f"| neg={m.stance_counts['negation']}/9"
        )

    print(f"\n--- Private DMs Sent ({len(log.dm_log)} total) ---")
    for dm in log.dm_log:
        tag = "CROSS-CLIQUE BRIDGE" if dm.cross_clique else "intra-clique"
        print(
            f"R{dm.round_index} [{tag} | {dm.bridge_intent}] "
            f"{dm.sender} ({dm.sender_clique}) -> {dm.recipient} ({dm.recipient_clique}): "
            f"{dm.message}"
        )


if __name__ == "__main__":
    main()
