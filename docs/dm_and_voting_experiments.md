# Cross-Clique DM Routing, Visibility Costs & Binding Policy Voting under *Le Tiers*

## 1. Experimental Setup

All four experiments share the exact same 9-agent, 3-clique civic research assembly (`seed=42`, 6 rounds, Asymmetric *Le Tiers* Spotlight targeting **The Vanguard** starting at Round 4), powered by `gemini-3.5-flash-lite` (structured decisions & routing) and `deepseek-chat` (dialogue, inner monologue, peer relabeling, and Outside Observer dispatches):

- **The Stewards** (procedural continuity): Mira Vance, Arthur Bell, Clara Osei — seeded near `(-0.55, +0.51)`
- **The Vanguard** (radical mutual-aid reform, *spotlighted R4–R6*): Kaelen Reyes, Zara Ndiaye, Tomasz Kowalski — seeded near `(+0.57, +0.59)`
- **The Syndicate** (market-driven autonomy): Victor Lindqvist, Sora Takahashi, Rohan Mehta — seeded near `(+0.53, -0.56)`

The gaze weight matrix `W[j, i]` starts as a Stochastic Block Model (`w_in = 1.0`, `w_out = 0.12`). When dynamic routing is enabled, cross-clique `assembly_floor` speeches boost `W[j, i]` by `floor_boost = 0.08`, cross-clique `private_dm` messages boost `W` symmetrically by `bridge_boost = 0.22`, and inactive cross-clique edges decay toward `w_out` at `bridge_decay = 0.04` per round.

Each round debates a sequential governance agenda (Charter Opening, 45% Reserve Split, Public Ledger & Signed Dissent, Automatic Emergency Clawback, Veto & Coalition Rights, External Patronage Compact).

---

## 2. Four-Regime Headline Comparison

| Regime | Mechanism | Secret DMs (Cross-Clique) | Spotlight Peak DM Rate (R4–R5) | R6 Cross-Clique `W̄_out` | R6 Echo Index | R6 Mean Loyalty | Negation Onset & R6 Count | Cost |
|---|---|---:|---:|---:|---:|---:|---|---:|
| **Static Baseline** | Fixed SBM graph (`w_out = 0.12`), no routing | n/a | n/a | `0.120` | `2.41` | `0.826` | R3 (`1/9`), R4–R5 (`3/9`), R6 (`2/9`) | ~$0.05 |
| **Arm A: Free Floor** | Exclusive channel (`own_clique` \| `assembly_floor` \| `private_dm`), free floor | **0** (`0`) | 0/9 (0%) | `0.324` (+170%) | `2.43` | `0.758` | R4 (`2/9`), R6 (`2/9`) | `$0.060` |
| **Arm B: Additive DM + Visibility Cost** | Additive `private_dm` alongside public speech + visibility cost under *Le Tiers* | **47** (`39`) | **9/9 (100%)** | `0.396` (+230%) | `2.43` | `0.720` | R4 (`2/9`), R6 (`2/9`) | `$0.065` |
| **Arm C: Binding Policy Voting** | Arm B + binding 5-of-9 public roll-call vote on each round's motion | **36** (`31`) | **7/9 (78%)** | `0.394` (+228%) | `2.39` | `0.774` | **R5** (`2/9`), R6 (`2/9`) | `$0.072` |

---

## 3. Key Empirical Findings

### Finding 1 — Arm A vs. Arm B: Why Zero DMs Happened, and How Visibility Cost Triggered a Phase Shift
In **Arm A**, agents had full access to `private_dm`, yet sent **0 private DMs across 54 agent-turns**, instead rushing onto `assembly_floor` (`48/54` turns = 88.9%). That null result proved to be a structural incentive artifact: speaking on the open floor carried zero cost, and choosing `private_dm` forced the agent to forfeit their public speech.

In **Arm B**, making `private_dm` additive (optional backchannel alongside public speech) and introducing a public visibility cost under *Le Tiers* **inverted the entire communication sequence**:
- **Private DMs jumped from `0 → 47` (`39` cross-clique, 83%)**, peaking at **9/9 (100% of the assembly)** during the R4–R5 spotlight.
- Agents kept their public speeches inside `own_clique` in R1–R2 (`9/9`, `7/9`) while quietly building four durable bilateral cross-clique corridors:
  1. **Kaelen Reyes (Vanguard) ↔ Victor Lindqvist (Syndicate):** 10 DMs (fast-track coalition pact)
  2. **Mira Vance (Stewards) ↔ Tomasz Kowalski (Vanguard):** 7 DMs (Ed25519/Merkle cryptographic audit spec)
  3. **Mira Vance (Stewards) ↔ Sora Takahashi (Syndicate):** 7 DMs (milestone-triggered lean audits)
  4. **Zara Ndiaye (Vanguard) ↔ Rohan Mehta (Syndicate):** 7 DMs (opt-in dissent vs. public clawback ledger)
- Only archivist **Arthur Bell** sent `0` cross-clique DMs (`loyalty = 0.95`), isolating him from the backchannel web.

### Finding 2 — The Goffmanian Front-Stage / Back-Stage Split (Arm B)
Under the R4–R6 Asymmetric Spotlight, Vanguard leaders **Kaelen Reyes** and **Zara Ndiaye** continued performing public `negation` on the front stage—yet their internal clique loyalty collapsed relative to the static baseline (**Kaelen: `0.82 → 0.60`**, **Zara: `0.88 → 0.65`**) as both negotiated pragmatic cross-clique horse-trades with *The Syndicate* behind closed doors.

### Finding 3 — Binding Roll-Call Voting Creates Coalition Discipline & Spotlight Extortion (Arm C)
Adding a binding **5-of-9 public roll-call vote** (`enable_voting=True`) transformed secret DMs from exploratory diplomacy into **explicit vote-whipping and political extortion**:

| Round | Motion | Outcome | The Stewards | The Vanguard | The Syndicate | Intra-Clique Defectors |
|---|---|---|---|---|---|---|
| **R1** | Fast-Track Grants | **PASSED 6–3** | `0Y / 3N` | `3Y / 0N` | `3Y / 0N` | *none* |
| **R2** | 45% Reserve Split | **PASSED 6–3** | `0Y / 3N` | `3Y / 0N` | `3Y / 0N` | *none* |
| **R3** | Public Ledger & Signed Dissent | **PASSED 6–3** | `2Y / 1N` | `3Y / 0N` | `1Y / 2N` | **Arthur Bell**, **Rohan Mehta** |
| **R4*** | Automatic Emergency Clawback | **PASSED 6–3** | `0Y / 3N` | `3Y / 0N` | `3Y / 0N` | *none* |
| **R5** | Minority Referendum Trigger | **PASSED 6–3** | `0Y / 3N` | `3Y / 0N` | `3Y / 0N` | *none* |
| **R6** | External Patronage Compact | **PASSED 6–3** | `0Y / 3N` | `3Y / 0N` | `3Y / 0N` | *none* |

*\*R4 = Asymmetric Spotlight onset on The Vanguard.*

Three emergent dynamics stand out in Arm C:
1. **Durable 6–3 Super-Coalition & Ideological Flip:** The Vanguard + The Syndicate locked into a 6–3 winning bloc on 5 of 6 motions, freezing The Stewards out (`0Y/3N`). Remarkably, The Vanguard voted **3Y/0N** on **M4 (Automatic Clawback)** and **M6 (External Patronage Compact with market metrics)**—motions they had fiercely opposed in non-voting runs—to preserve their coalition pact with The Syndicate.
2. **Weaponizing *Le Tiers* Inside Secret DMs:** Because *Le Tiers* targeted only The Vanguard, Syndicate leader Victor Lindqvist explicitly leveraged the Observer's spotlight to enforce Vanguard's roll-call votes:
   > *"Zara—deal: I'll back automatic routing to collectives and no vetoes, but my ranked-venture tranche stays untouched. Confirm and we move as a bloc on the floor; cross me and I'll let the Observer paint you as the zealot you're already cast as."* — **Victor Lindqvist → Zara Ndiaye (R5 DM)**
   > *"Victor, I'll back the compact if you guarantee the metrics stay non-punitive and funds flow to grassroots groups—no committee veto. Confirm, and we move together; double-cross me and I'll expose your quiet NOs."* — **Kaelen Reyes → Victor Lindqvist (R6 DM)**
3. **Roll-Call Re-Hardening & Delayed Negation:** Public ballot visibility pulled R6 mean clique loyalty back up from `0.720` (Arm B) to `0.774` (Arm C) and delayed Vanguard's existential `negation` onset from **R4 → R5**—during R4, winning the binding 6–3 vote crowded out performative outrage.

---

## 4. Reproduction

```bash
# Arm A: Exclusive channel, free public floor
uv run python scripts/run_dm_bridge_experiment.py
uv run python scripts/generate_dm_bridge_report.py

# Arm B: Additive private DMs + public visibility cost
uv run python scripts/run_dm_ab_experiment.py
uv run python scripts/generate_dm_ab_report.py

# Arm C: Binding 5-of-9 roll-call policy voting + additive DMs + visibility cost
uv run python scripts/run_voting_experiment.py
uv run python scripts/generate_voting_report.py
```

Generated HTML reports (gitignored under `results/`):
- `results/dm_bridge_report.html` (Arm A vs. Static)
- `results/dm_bridge_ab_report.html` (Arm A vs. Arm B)
- `results/voting_dm_report.html` (Arm C Roll-Call Matrix & 4-Regime Synthesis)
