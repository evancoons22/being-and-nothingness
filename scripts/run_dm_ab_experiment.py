"""Run Arm B of the DM & Bridge Routing A/B test (additive DMs + public visibility cost)."""

from __future__ import annotations

import json
from pathlib import Path

from behavior_graph.llm_clique_sim import run_llm_clique_simulation


def main() -> None:
    out_dir = Path("results")
    out_dir.mkdir(parents=True, exist_ok=True)

    print(
        "Running Arm B: Additive Private DMs + Public Visibility Cost "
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
        bridge_boost=0.22,
        floor_boost=0.08,
        bridge_decay=0.04,
        output_dir=out_dir,
        run_name="llm_dm_bridge_asymmetric_arm_b",
    )

    print(
        f"\nSaved: {log.output_path} | calls={log.usage_summary['total_usage']['calls']} "
        f"| cost=${log.usage_summary['total_usage']['estimated_cost_usd']:.4f}"
    )

    print("\n--- Arm B Per-Round Routing & Graph Rewiring ---")
    for rd in log.rounds:
        m = rd.metrics
        print(
            f"R{rd.round_index} | channels={m.channel_counts} "
            f"| cross_clique_DMs={m.cross_clique_dm_count} "
            f"| mean_out_W={m.mean_cross_clique_weight:.3f} "
            f"| echo={m.echo_chamber_index:.2f} "
            f"| loy={m.mean_clique_loyalty:.3f} "
            f"| neg={m.stance_counts['negation']}/9"
        )

    print(f"\n--- Arm B Private DMs Sent ({len(log.dm_log)} total) ---")
    for dm in log.dm_log:
        tag = "CROSS-CLIQUE BRIDGE" if dm.cross_clique else "intra-clique"
        print(
            f"R{dm.round_index} [{tag} | {dm.bridge_intent}] "
            f"{dm.sender} ({dm.sender_clique}) -> {dm.recipient} ({dm.recipient_clique}): "
            f"{dm.message}"
        )

    arm_a_path = out_dir / "llm_dm_bridge_asymmetric.json"
    if arm_a_path.exists():
        arm_a = json.loads(arm_a_path.read_text(encoding="utf-8"))
        a_dms = len(arm_a.get("dm_log", []))
        b_dms = len(log.dm_log)
        b_cross = sum(1 for d in log.dm_log if d.cross_clique)
        a_r6 = arm_a["rounds"][-1]["metrics"]
        b_r6 = log.rounds[-1].metrics
        print("\n=== A/B HEADLINE COMPARISON ===")
        print(f"Arm A (Exclusive, Free Floor)  : DMs={a_dms} (cross=0) | R6 W_out={a_r6['mean_cross_clique_weight']:.3f} | Echo={a_r6['echo_chamber_index']:.2f} | Loy={a_r6['mean_clique_loyalty']:.3f} | Neg={a_r6['stance_counts']['negation']}/9")
        print(f"Arm B (Additive, Vis. Cost)    : DMs={b_dms} (cross={b_cross}) | R6 W_out={b_r6.mean_cross_clique_weight:.3f} | Echo={b_r6.echo_chamber_index:.2f} | Loy={b_r6.mean_clique_loyalty:.3f} | Neg={b_r6.stance_counts['negation']}/9")


if __name__ == "__main__":
    main()
