# Being & Nothingness — Research Documentation

This repository investigates Jean-Paul Sartre's *Le Regard* (The Look) and *Le Tiers* (The Outside Observer) as non-Markovian social traps in multi-agent systems, combining a continuous Brownian SDE & Markov analysis engine with a Hybrid LLM multi-agent assembly (`gemini-3.5-flash-lite` for structured decisions + `deepseek-chat` for dialogue, inner monologue, peer objectification, and Outside Observer dispatches).

## Documents

- **[DM Routing, Visibility Costs & Binding Policy Voting (`dm_and_voting_experiments.md`)](./dm_and_voting_experiments.md)** — Full four-regime experimental writeup tracing the progression from a static SBM echo-chamber graph through free public floor broadcasting (Arm A), additive secret DMs + public visibility cost (Arm B), and binding 5-of-9 roll-call policy voting (Arm C).

## Architecture Overview

| Layer | Modules | Role |
|---|---|---|
| **Quantitative SDE & Markov Engine** | `src/behavior_graph/sde_engine.py`, `markov_analysis.py`, `network_sde.py` | 36-agent SBM 3-clique echo chambers, spectral gap, non-Markovianity, shock hysteresis, and Asymmetric Spotlight geometry |
| **Hybrid LLM Clique Engine** | `src/behavior_graph/llm_clients.py`, `llm_sim.py`, `llm_clique_sim.py` | 9-agent 3-clique civic assembly (*The Stewards*, *The Vanguard*, *The Syndicate*) with dynamic gaze-matrix rewiring, private DM routing, and binding roll-call policy votes |
| **Experiment & Report Scripts** | `scripts/run_*.py`, `scripts/generate_*.py` | Reproducible experiment runners (~$0.06–$0.07 per 9×6 LLM run) and standalone HTML/SVG report generators |
