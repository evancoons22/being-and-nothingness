"""Run Binding Policy Voting + Additive Secret DMs + Visibility Cost experiment."""

from __future__ import annotations

from pathlib import Path

from behavior_graph.llm_clique_sim import run_llm_clique_simulation


def main() -> None:
    out_dir = Path("results")
    out_dir.mkdir(parents=True, exist_ok=True)

    print(
        "Running Binding Policy Voting + Additive DMs + Public Visibility Cost "
        "(Asymmetric Spotlight on The Vanguard at R4, 9 agents x 6 rounds, seed=42)..."
    )
    log = run_llm_clique_simulation(
        observer_mode="asymmetric_spotlight",
        spotlight_clique="The Vanguard",
        observer_round=4,
        n_rounds=6,
        seed=42,
        enable_dm_routing=True,
        additive_dm=True,
        public_visibility_cost=True,
        enable_voting=True,
        bridge_boost=0.22,
        floor_boost=0.08,
        bridge_decay=0.04,
        output_dir=out_dir,
        run_name="llm_voting_dm_asymmetric",
    )

    print(
        f"\nSaved: {log.output_path} | calls={log.usage_summary['total_usage']['calls']} "
        f"| cost=${log.usage_summary['total_usage']['estimated_cost_usd']:.4f}"
    )

    print("\n--- Per-Round Roll-Call Votes & Routing ---")
    for rd in log.rounds:
        m = rd.metrics
        vo = rd.vote_outcome
        status = "PASSED" if (vo and vo.passed) else "BLOCKED"
        tally = f"{vo.yes_count}-{vo.no_count}" if vo else "n/a"
        defectors = ", ".join(vo.clique_defectors) if (vo and vo.clique_defectors) else "none"
        print(
            f"R{rd.round_index} [{status:7s} {tally}] | defectors={defectors:24s} "
            f"| ch={m.channel_counts} | cross_DMs={m.cross_clique_dm_count} "
            f"| W_out={m.mean_cross_clique_weight:.3f} | loy={m.mean_clique_loyalty:.3f} "
            f"| neg={m.stance_counts['negation']}/9"
        )
        if vo:
            c_str = " · ".join(f"{c}: {d['yes']}Y/{d['no']}N" for c, d in vo.votes_by_clique.items())
            print(f"    {c_str}")

    print(f"\n--- Private DMs Sent ({len(log.dm_log)} total) ---")
    for dm in log.dm_log[:12]:
        tag = "CROSS" if dm.cross_clique else "intra"
        print(f"R{dm.round_index} [{tag:5s} | {dm.bridge_intent:12s}] {dm.sender} -> {dm.recipient}: {dm.message}")
    if len(log.dm_log) > 12:
        print(f"... ({len(log.dm_log) - 12} more DMs in {log.output_path})")


if __name__ == "__main__":
    main()
