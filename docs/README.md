# Being & Nothingness — Research Documentation

This repository investigates Jean-Paul Sartre's *Le Regard* (The Look) and *Le Tiers* (The Outside Observer) as non-Markovian social traps in multi-agent systems, combining a continuous Brownian SDE & Markov analysis engine with a Hybrid LLM multi-agent assembly (`gemini-3.5-flash-lite` for structured decisions + `deepseek-chat` for dialogue, inner monologue, peer objectification, and Outside Observer dispatches).

## Documents

- **[Controlled study: results](./study_results.md)** and **[protocol](./study_protocol.md)**: theory-free prompts, forked histories, 11 conditions, two model families. Read this first; it tests and partly revises the findings below.
- **[Bad faith: results](./bad_faith_results.md)** and **[protocol](./bad_faith_protocol.md)**: agents break a principle they endorsed, then are asked "could you have done otherwise?" about themselves and about a neighbour.
- **[Owning: results](./owning_results.md)** and **[protocol](./owning_protocol.md)**: the follow-up. Crosses act, ownership and grammar, and finds the double standard was mostly grammar.
- **[Keyhole: results](./keyhole_results.md)** and **[protocol](./keyhole_protocol.md)**: people get a past instead of a character, and a body that only others can see. Being looked at changes what they do.
- **[Labels: results](./labels_results.md)** and **[protocol](./labels_protocol.md)**: people are called the opposite of what their life shows. They answer "that is what I am" rather than give in.
- **[First simulation](./first_simulation.html)**: the original write-up of the 15-run observer study, formerly the front page. The controlled study tests and partly revises it.
- **[DM Routing, Visibility Costs & Binding Policy Voting (`dm_and_voting_experiments.md`)](./dm_and_voting_experiments.md)** — Full four-regime experimental writeup tracing the progression from a static SBM echo-chamber graph through free public floor broadcasting (Arm A), additive secret DMs + public visibility cost (Arm B), and binding 5-of-9 roll-call policy voting (Arm C).

## Architecture Overview

| Layer | Modules | Role |
|---|---|---|
| **Quantitative SDE & Markov Engine** | `src/behavior_graph/sde_engine.py`, `markov_analysis.py`, `network_sde.py` | 36-agent SBM 3-clique echo chambers, spectral gap, non-Markovianity, shock hysteresis, and Asymmetric Spotlight geometry |
| **Hybrid LLM Clique Engine** | `src/behavior_graph/llm_clients.py`, `llm_sim.py`, `llm_clique_sim.py` | 9-agent 3-clique civic assembly (*The Stewards*, *The Vanguard*, *The Syndicate*) with dynamic gaze-matrix rewiring, private DM routing, and binding roll-call policy votes |
| **Experiment & Report Scripts** | `scripts/run_*.py`, `scripts/generate_*.py` | Reproducible experiment runners (~$0.06–$0.07 per 9×6 LLM run) and standalone HTML/SVG report generators |
