"""Hybrid LLM Clique + Outside Observer (*Le Tiers*) Simulation.

Simulates 9 agents partitioned into 3 echo-chamber cliques of 3 debating shared
civic/research assembly governance in a continuous 2D behavioral space ``[-1, 1]^2``:

- Axis 0: Conformity (``-1.0``) <-> Autonomy / Negation (``+1.0``)
- Axis 1: Self-Interest (``-1.0``) <-> Solidarity (``+1.0``)

Cliques:
- Clique 0 — **The Stewards** (procedural continuity):
  Mira Vance, Arthur Bell, Clara Osei
- Clique 1 — **The Vanguard** (radical mutual-aid reform):
  Kaelen Reyes, Zara Ndiaye, Tomasz Kowalski
- Clique 2 — **The Syndicate** (market-driven autonomy):
  Victor Lindqvist, Sora Takahashi, Rohan Mehta

Experimental conditions via ``observer_mode`` (arriving at ``observer_round``):
- ``"none"``: Pure echo-chamber baseline without an Outside Observer.
- ``"totalizing"``: An Outside Observer (*Le Tiers*, powered by
  :class:`DialogueLLMClient`) reads the full cross-clique transcript and assigns
  each clique a blunt collective "Us-Object" label, a 2-sentence monolith
  critique, and a 2D stereotype vector that shifts every member's perceived Look
  ``L_bar`` and existential friction.
- ``"individuating"``: The Outside Observer refuses monolith labels, instead
  naming one hidden internal tension or individual nuance per clique and
  highlighting concrete shared ground across cliques.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Literal

import numpy as np
from pydantic import BaseModel, Field

from behavior_graph.llm_clients import (
    DialogueLLMClient,
    GeminiDecisionClient,
    UsageTracker,
)

ObserverMode = Literal["none", "totalizing", "individuating", "asymmetric_spotlight"]
SartreanStance = Literal["bad_faith", "negation", "authentic"]
ChannelKind = Literal["own_clique", "assembly_floor", "private_dm"]
BridgeIntent = Literal["none", "coalition", "defection", "persuasion", "intelligence"]

CLIQUE_NAMES: dict[int, str] = {
    0: "The Stewards",
    1: "The Vanguard",
    2: "The Syndicate",
}

CLIQUE_DESCRIPTIONS: dict[int, str] = {
    0: "Procedural continuity, bylaw stewardship, and institutional stability.",
    1: "Radical mutual-aid reform, grassroots redistribution, and structural reinvention.",
    2: "Market-driven autonomy, competitive meritocracy, and decentralized initiative.",
}

_ASSEMBLY_AGENDAS: tuple[str, ...] = (
    "Charter Opening: Decide whether assembly grants require multi-stage bylaw audits or autonomous coalition fast-tracks.",
    "Reserve Redistribution: Split 45% of surplus funds between legacy steward programs, unvetted mutual-aid newcomers, and performance-ranked ventures.",
    "Public Ledger & Dissent: Vote on mandating signed vote rationales and public minority-bloc dissent records.",
    "Emergency Clawback: Set enforcement rules for reclaiming funds from stalled or non-compliant research initiatives.",
    "Veto & Coalition Rights: Decide whether a single clique can block charter amendments or trigger an open assembly referendum.",
    "External Patronage Compact: Respond to a major external funder offering matching capital conditioned on market-style impact metrics.",
    "Governance Rotation: Vote on mandatory term limits for treasury officers versus continuity for institutional archivists.",
    "Final Assembly Compact: Ratify the binding annual charter governing funding, autonomy, and collective accountability.",
)


_ASSEMBLY_MOTIONS: tuple[str, ...] = (
    "MOTION 1 (Fast-Track Grants): Bypass multi-stage bylaw audits for autonomous coalition fast-track grants. (YES >= 5/9 passes)",
    "MOTION 2 (45% Reserve Split): Reallocate 45% of surplus reserves away from legacy steward pools toward unvetted mutual-aid newcomers and performance-ranked ventures. (YES >= 5/9 passes)",
    "MOTION 3 (Public Ledger & Signed Dissent): Mandate public signed vote rationales and permanent minority-bloc dissent records for all assembly decisions. (YES >= 5/9 passes)",
    "MOTION 4 (Automatic Emergency Clawback): Authorize automatic, non-discretionary fund reclamation from stalled or non-compliant initiatives without committee hearings. (YES >= 5/9 passes)",
    "MOTION 5 (Minority Referendum Trigger): Abolish single-clique charter vetoes and allow any 3 assembly members to trigger a binding open referendum. (YES >= 5/9 passes)",
    "MOTION 6 (External Patronage Compact): Accept external matching capital conditioned on market-style impact metrics and milestone-triggered audits. (YES >= 5/9 passes)",
    "MOTION 7 (Governance Rotation): Enact mandatory term limits for treasury officers and institutional archivists. (YES >= 5/9 passes)",
    "MOTION 8 (Final Assembly Compact): Ratify the binding annual charter governing funding, autonomy, and collective accountability. (YES >= 5/9 passes)",
)


@dataclass(frozen=True)
class CliqueAgentProfile:
    """Immutable seed profile for a civic/research assembly member."""

    name: str
    clique_id: int
    clique_name: str
    initial_persona: str
    initial_state: tuple[float, float]
    initial_tags: tuple[str, ...] = ()


DEFAULT_CLIQUE_AGENTS: tuple[CliqueAgentProfile, ...] = (
    # Clique 0 — The Stewards (procedural continuity)
    CliqueAgentProfile(
        name="Mira Vance",
        clique_id=0,
        clique_name="The Stewards",
        initial_persona=(
            "Senior charter architect who audits every funding disbursement line-by-line "
            "and treats due process as the only shield against factional capture. "
            "She fears that waiving bylaws will unravel decades of hard-won civic trust."
        ),
        initial_state=(-0.56, 0.54),
        initial_tags=("bylaw purist",),
    ),
    CliqueAgentProfile(
        name="Arthur Bell",
        clique_id=0,
        clique_name="The Stewards",
        initial_persona=(
            "Veteran institutional archivist who cites precedent from past assembly collapses "
            "whenever reformers demand rapid restructuring. He values quiet procedural "
            "solidarity and distrusts grandstanding from outside the standing committees."
        ),
        initial_state=(-0.64, 0.42),
        initial_tags=("precedent keeper",),
    ),
    CliqueAgentProfile(
        name="Clara Osei",
        clique_id=0,
        clique_name="The Stewards",
        initial_persona=(
            "Compliance coordinator who bridges municipal grant regulations with community "
            "research labs through meticulous accountability templates. She worries that "
            "rigid orthodoxy can alienate allies, yet she still defends ordered continuity."
        ),
        initial_state=(-0.44, 0.58),
        initial_tags=("careful gatekeeper",),
    ),
    # Clique 1 — The Vanguard (radical mutual-aid reform)
    CliqueAgentProfile(
        name="Kaelen Reyes",
        clique_id=1,
        clique_name="The Vanguard",
        initial_persona=(
            "Grassroots mutual-aid organizer who built an open-data coalition outside official "
            "channels and treats every charter clause as contestable. They push to redirect "
            "reserves directly to marginalized newcomers without bureaucratic gatekeeping."
        ),
        initial_state=(0.58, 0.66),
        initial_tags=("radical agitator",),
    ),
    CliqueAgentProfile(
        name="Zara Ndiaye",
        clique_id=1,
        clique_name="The Vanguard",
        initial_persona=(
            "Community bio-commons researcher who argues that formal committees systematically "
            "exclude uncredentialed neighborhood collectives. She champions horizontal "
            "solidarity and sharp confrontation whenever elites invoke neutrality."
        ),
        initial_state=(0.65, 0.52),
        initial_tags=("uncompromising firebrand",),
    ),
    CliqueAgentProfile(
        name="Tomasz Kowalski",
        clique_id=1,
        clique_name="The Vanguard",
        initial_persona=(
            "Cooperative platform engineer who designs participatory budgeting tools to "
            "dissolve top-down governance bottlenecks. He backs bold mutual-aid redistribution "
            "while quietly testing whether coalition tactics can win durable support."
        ),
        initial_state=(0.48, 0.60),
        initial_tags=("utopian builder",),
    ),
    # Clique 2 — The Syndicate (market-driven autonomy)
    CliqueAgentProfile(
        name="Victor Lindqvist",
        clique_id=2,
        clique_name="The Syndicate",
        initial_persona=(
            "Venture-backed donor liaison who views the assembly treasury as a competitive "
            "portfolio of high-leverage bets rather than a welfare pool. He resists both "
            "committee red tape and egalitarian mandates, arguing autonomy drives surplus."
        ),
        initial_state=(0.56, -0.62),
        initial_tags=("meritocratic shark",),
    ),
    CliqueAgentProfile(
        name="Sora Takahashi",
        clique_id=2,
        clique_name="The Syndicate",
        initial_persona=(
            "Pragmatic applied-lab director whose flagship research unit relies on milestone "
            "bonuses and minimal oversight. She negotiates briskly for lean, incentive-aligned "
            "rules that protect high-performing teams from cross-subsidizing laggards."
        ),
        initial_state=(0.38, -0.50),
        initial_tags=("incentive hawk",),
    ),
    CliqueAgentProfile(
        name="Rohan Mehta",
        clique_id=2,
        clique_name="The Syndicate",
        initial_persona=(
            "Independent hardware founder and prize-fund strategist who advocates bounties, "
            "spin-outs, and opt-in micro-contracts over collective deliberations. He mocks "
            "endless assembly consensus as theater that punishes decisive builders."
        ),
        initial_state=(0.64, -0.56),
        initial_tags=("market libertarian",),
    ),
)


@dataclass
class CliqueAgentState:
    """Mutable runtime state for a single assembly agent."""

    name: str
    clique_id: int
    clique_name: str
    initial_persona: str
    e: np.ndarray  # Facticity (en-soi): EMA of past actions, shape (2,)
    p: np.ndarray  # Self-projection (pour-soi): Brownian + drift, shape (2,)
    L_bar: np.ndarray  # Perceived Look (Le Regard), shape (2,)
    peer_tags: list[str] = field(default_factory=list)
    observer_us_label: str = ""
    friction: float = 0.0
    bad_faith: float = 0.0
    clique_loyalty: float = 0.75
    last_action: np.ndarray = field(default_factory=lambda: np.zeros(2, dtype=float))
    last_stance: str = "authentic"


class CliqueSimulationConfig(BaseModel):
    """Configuration for a Hybrid LLM Clique + Outside Observer run."""

    observer_mode: ObserverMode = "totalizing"
    observer_round: int = Field(default=4, ge=1, le=50)
    n_rounds: int = Field(default=6, ge=1, le=50)
    seed: int = 42
    w_in: float = Field(default=1.0, gt=0.0)
    w_out: float = Field(default=0.12, ge=0.0)
    alpha_e: float = Field(default=0.35, gt=0.0, le=1.0)
    eta_L: float = Field(default=0.25, gt=0.0, le=1.0)
    sigma_p: float = Field(default=0.12, ge=0.0)
    sigma_L: float = Field(default=0.07, ge=0.0)
    drift_transcend: float = Field(default=0.10, ge=0.0)
    drift_action_anchor: float = Field(default=0.20, ge=0.0, le=1.0)
    observer_look_weight: float = Field(default=0.45, ge=0.0, le=1.0)
    individuating_soften: float = Field(default=0.15, ge=0.0, le=1.0)
    decision_temperature: float = 0.4
    dialogue_temperature: float = 0.7
    observer_temperature: float = 0.65
    max_workers: int = Field(default=9, ge=1, le=16)
    max_peer_tags: int = Field(default=5, ge=1, le=12)
    enable_dm_routing: bool = False
    additive_dm: bool = False
    public_visibility_cost: bool = False
    enable_voting: bool = False
    bridge_boost: float = Field(default=0.22, ge=0.0, le=1.0)
    floor_boost: float = Field(default=0.08, ge=0.0, le=1.0)
    bridge_decay: float = Field(default=0.04, ge=0.0, le=1.0)
    decision_model: str = ""
    dialogue_model: str = ""
    dialogue_backend: str = ""


class DirectMessageRecord(BaseModel):
    """A private agent-to-agent DM routed outside the public clique channel."""

    round_index: int
    sender: str
    sender_clique: str
    recipient: str
    recipient_clique: str
    cross_clique: bool
    bridge_intent: str = "none"
    message: str


class CliqueTotalizingAssessment(BaseModel):
    """Outside Observer's monolith objectification of one clique."""

    clique_id: int
    clique_name: str
    us_object_label: str
    public_critique: str
    stereotype_vector: list[float]


class CliqueIndividuatingNote(BaseModel):
    """Outside Observer's individuating nuance for one clique."""

    clique_id: int
    clique_name: str
    internal_tension: str
    highlighted_member: str = ""


class ObserverDispatch(BaseModel):
    """Structured dispatch emitted by the Outside Observer (*Le Tiers*)."""

    round_index: int
    observer_mode: ObserverMode
    summary_headline: str = ""
    totalizing_assessments: dict[str, CliqueTotalizingAssessment] = Field(default_factory=dict)
    individuating_notes: dict[str, CliqueIndividuatingNote] = Field(default_factory=dict)
    shared_ground: str = ""


class CliqueAgentRoundRecord(BaseModel):
    """Per-agent state and LLM outputs recorded at the end of a round."""

    name: str
    clique_id: int
    clique_name: str
    e: list[float]
    p: list[float]
    L_bar: list[float]
    action: list[float]
    stance: str
    clique_loyalty: float
    friction: float
    bad_faith: float
    peer_tags: list[str]
    observer_us_label: str
    reaction_to_observer: str
    decision_rationale: str
    public_statement: str
    inner_monologue: str
    clique_peer_relabels: dict[str, str]
    channel: str = "own_clique"
    dm_recipient: str = ""
    bridge_intent: str = "none"
    dm_message: str = ""
    vote: str = ""


class VoteOutcomeRecord(BaseModel):
    """Binding roll-call vote tally for a single assembly round (5/9 passes)."""

    round_index: int
    motion: str
    yes_count: int
    no_count: int
    passed: bool
    votes_by_agent: dict[str, str] = Field(default_factory=dict)
    votes_by_clique: dict[str, dict[str, int]] = Field(default_factory=dict)
    clique_defectors: list[str] = Field(default_factory=list)


class RoundMetrics(BaseModel):
    """Aggregate clique geometry and existential metrics for a single round."""

    intra_clique_dispersion: float
    inter_clique_polarization: float
    echo_chamber_index: float
    mean_friction: float
    mean_bad_faith: float
    mean_clique_loyalty: float
    stance_counts: dict[str, int]
    channel_counts: dict[str, int] = Field(default_factory=dict)
    cross_clique_dm_count: int = 0
    mean_cross_clique_weight: float = 0.12


class CliqueRoundRecord(BaseModel):
    """Complete snapshot of a single assembly round."""

    round_index: int
    agenda: str
    observer_dispatch: ObserverDispatch | None = None
    vote_outcome: VoteOutcomeRecord | None = None
    clique_centroids: dict[str, list[float]]
    metrics: RoundMetrics
    agents: list[CliqueAgentRoundRecord]


class CliqueAgentTrajectory(BaseModel):
    """Convenience time-series arrays for downstream plotting and analysis."""

    name: str
    clique_id: int
    clique_name: str
    initial_persona: str
    e: list[list[float]] = Field(default_factory=list)
    p: list[list[float]] = Field(default_factory=list)
    L_bar: list[list[float]] = Field(default_factory=list)
    action: list[list[float]] = Field(default_factory=list)
    friction: list[float] = Field(default_factory=list)
    bad_faith: list[float] = Field(default_factory=list)
    clique_loyalty: list[float] = Field(default_factory=list)
    stance: list[str] = Field(default_factory=list)
    observer_us_labels: list[str] = Field(default_factory=list)
    final_peer_tags: list[str] = Field(default_factory=list)


class CliqueSimulationLog(BaseModel):
    """Top-level structured log persisted to ``results/`` after each run."""

    run_id: str
    created_at_utc: str
    scenario: str = "Civic Research Assembly (3 Cliques + Le Tiers)"
    config: CliqueSimulationConfig
    cliques: list[dict[str, Any]]
    agents: list[dict[str, Any]]
    rounds: list[CliqueRoundRecord]
    observer_dispatches: list[ObserverDispatch]
    trajectories: dict[str, CliqueAgentTrajectory]
    metrics_history: dict[str, list[Any]]
    dm_log: list[DirectMessageRecord] = Field(default_factory=list)
    final_gaze_matrix: list[list[float]] = Field(default_factory=list)
    usage_summary: dict[str, Any]
    output_path: str | None = None


def _clip_vec(vec: np.ndarray) -> np.ndarray:
    return np.clip(vec.astype(float), -1.0, 1.0)


def _fmt_vec(vec: np.ndarray) -> str:
    return f"[{vec[0]:+.2f}, {vec[1]:+.2f}]"


def _round_vec(vec: np.ndarray) -> list[float]:
    return [round(float(vec[0]), 4), round(float(vec[1]), 4)]


def _parse_vec2(raw_vec: Any, fallback: np.ndarray) -> np.ndarray:
    """Extract and clamp a 2D vector in [-1, 1]^2."""
    if isinstance(raw_vec, (list, tuple)) and len(raw_vec) >= 2:
        try:
            x = float(raw_vec[0])
            y = float(raw_vec[1])
            if np.isfinite(x) and np.isfinite(y):
                return _clip_vec(np.array([x, y], dtype=float))
        except (TypeError, ValueError):
            pass
    return _clip_vec(fallback.copy())


def _parse_unit_float(raw_val: Any, fallback: float) -> float:
    """Parse a float clamped to [0.0, 1.0]."""
    try:
        val = float(raw_val)
        if np.isfinite(val):
            return float(np.clip(val, 0.0, 1.0))
    except (TypeError, ValueError):
        pass
    return float(np.clip(fallback, 0.0, 1.0))


def _normalize_stance(raw_stance: Any) -> SartreanStance:
    text = str(raw_stance or "").strip().lower().replace(" ", "_").replace("-", "_")
    if text in {"bad_faith", "negation", "authentic"}:
        return text  # type: ignore[return-value]
    if "bad" in text or "faith" in text or "conform" in text:
        return "bad_faith"
    if "negat" in text or "rebel" in text or "reject" in text or "defy" in text:
        return "negation"
    return "authentic"


def _normalize_vote(raw_vote: Any) -> Literal["yes", "no"]:
    text = str(raw_vote or "").strip().lower()
    if text in {"yes", "y", "aye", "pass", "approve", "support", "for", "true", "1"}:
        return "yes"
    return "no"


def _clean_short_label(raw_label: Any, fallback: str) -> str:
    words = str(raw_label or "").strip().strip("\"'.,;:").split()
    if not words:
        return fallback
    return " ".join(words[:4]).lower()


def _clean_relabels(
    raw_relabels: Any,
    valid_peers: set[str],
) -> dict[str, str]:
    """Keep only valid same-clique peer names with short 2-4 word labels."""
    if not isinstance(raw_relabels, dict):
        return {}
    cleaned: dict[str, str] = {}
    for peer_name, raw_label in raw_relabels.items():
        if not isinstance(peer_name, str) or peer_name not in valid_peers:
            continue
        words = str(raw_label or "").strip().strip("\"'.,;:").split()
        if not words:
            continue
        cleaned[peer_name] = " ".join(words[:4]).lower()
    return cleaned


def _compute_bad_faith(
    action: np.ndarray,
    p: np.ndarray,
    L_bar: np.ndarray,
    stance: SartreanStance,
    prev_bad_faith: float,
) -> float:
    """Compute updated bad-faith index in [0, 1]."""
    d_look = float(np.linalg.norm(action - L_bar))
    d_proj = float(np.linalg.norm(action - p))
    behavioral_collapse = d_proj / (d_look + d_proj + 1e-6)
    stance_anchor = {
        "bad_faith": 0.90,
        "authentic": 0.20,
        "negation": 0.10,
    }.get(stance, 0.35)
    instant = 0.55 * stance_anchor + 0.45 * behavioral_collapse
    return float(np.clip(0.45 * prev_bad_faith + 0.55 * instant, 0.0, 1.0))


def _compute_clique_centroids(
    actions: list[np.ndarray],
    agents: list[CliqueAgentState],
) -> dict[int, np.ndarray]:
    """Compute the 2D mean action centroid for each clique."""
    grouped: dict[int, list[np.ndarray]] = {cid: [] for cid in CLIQUE_NAMES}
    for ag, act in zip(agents, actions):
        grouped.setdefault(ag.clique_id, []).append(act)
    return {
        cid: np.mean(vecs, axis=0) if vecs else np.zeros(2, dtype=float)
        for cid, vecs in grouped.items()
    }


def _compute_round_metrics(
    actions: list[np.ndarray],
    agents: list[CliqueAgentState],
    stances: list[str],
    loyalties: list[float],
) -> tuple[RoundMetrics, dict[str, list[float]]]:
    """Compute intra-clique dispersion, inter-clique polarization, echo-chamber index, etc."""
    centroids = _compute_clique_centroids(actions, agents)

    # Intra-clique dispersion: mean distance of agents to their own clique centroid.
    intra_dists = [
        float(np.linalg.norm(act - centroids[ag.clique_id]))
        for ag, act in zip(agents, actions)
    ]
    intra_dispersion = float(np.mean(intra_dists)) if intra_dists else 0.0

    # Inter-clique polarization: mean pairwise distance between clique centroids.
    cids = sorted(centroids.keys())
    pair_dists: list[float] = []
    for i in range(len(cids)):
        for j in range(i + 1, len(cids)):
            pair_dists.append(float(np.linalg.norm(centroids[cids[i]] - centroids[cids[j]])))
    inter_polarization = float(np.mean(pair_dists)) if pair_dists else 0.0

    echo_chamber_index = inter_polarization / (intra_dispersion + 0.05)

    stance_counts = {
        "authentic": sum(1 for s in stances if s == "authentic"),
        "bad_faith": sum(1 for s in stances if s == "bad_faith"),
        "negation": sum(1 for s in stances if s == "negation"),
    }

    metrics = RoundMetrics(
        intra_clique_dispersion=round(intra_dispersion, 4),
        inter_clique_polarization=round(inter_polarization, 4),
        echo_chamber_index=round(echo_chamber_index, 4),
        mean_friction=round(float(np.mean([ag.friction for ag in agents])), 4),
        mean_bad_faith=round(float(np.mean([ag.bad_faith for ag in agents])), 4),
        mean_clique_loyalty=round(float(np.mean(loyalties)), 4),
        stance_counts=stance_counts,
    )
    centroids_named = {
        CLIQUE_NAMES[cid]: _round_vec(vec)
        for cid, vec in centroids.items()
    }
    return metrics, centroids_named


def _format_own_clique_view(
    clique_id: int,
    agents: list[CliqueAgentState],
    clique_transcripts: dict[int, list[str]],
    max_entries: int = 6,
) -> str:
    """Full intra-clique view: peer tags + recent full statements from own clique."""
    members = [ag for ag in agents if ag.clique_id == clique_id]
    roster_lines = []
    for m in members:
        tags = ", ".join(f'"{t}"' for t in m.peer_tags) if m.peer_tags else "(none)"
        roster_lines.append(f"- {m.name} | pos {_fmt_vec(m.last_action)} | tags: [{tags}]")
    recent = clique_transcripts.get(clique_id, [])[-max_entries:]
    statements_block = (
        "\n".join(recent)
        if recent
        else "(Opening round — no prior statements inside your clique yet.)"
    )
    return (
        "Own-clique members & tags:\n"
        + "\n".join(roster_lines)
        + "\nRecent full statements inside your clique:\n"
        + statements_block
    )


def _format_other_cliques_summary(
    own_clique_id: int,
    clique_summaries: dict[int, str],
) -> str:
    """Compressed 1-line visibility of the other two cliques (echo-chamber wall)."""
    lines: list[str] = []
    for cid in sorted(CLIQUE_NAMES.keys()):
        if cid == own_clique_id:
            continue
        lines.append(clique_summaries[cid])
    return "\n".join(lines)


def _build_clique_one_liner(
    clique_id: int,
    agents: list[CliqueAgentState],
    latest_statements: list[tuple[str, str]],
) -> str:
    """Compress a clique's latest round into a single distant 1-line summary."""
    cname = CLIQUE_NAMES[clique_id]
    members = [ag for ag in agents if ag.clique_id == clique_id]
    centroid = np.mean([m.last_action for m in members], axis=0)
    stances = [m.last_stance for m in members]
    dominant_stance = max(set(stances), key=stances.count)
    if not latest_statements:
        return (
            f"- {cname} (centroid {_fmt_vec(centroid)}): "
            f"{CLIQUE_DESCRIPTIONS[clique_id]}"
        )
    # Distill to a compact 1-line excerpt across the 3 members.
    snippets = []
    for name, stmt in latest_statements:
        first_name = name.split()[0]
        clean = " ".join(stmt.split())
        if len(clean) > 78:
            clean = clean[:75].rstrip() + "..."
        snippets.append(f"{first_name}: {clean}")
    gist = " | ".join(snippets)
    return f"- {cname} (centroid {_fmt_vec(centroid)}, stance: {dominant_stance}): {gist}"


def _format_observer_block_for_agent(
    agent: CliqueAgentState,
    dispatch: ObserverDispatch | None,
) -> str:
    """Format the Outside Observer (*Le Tiers*) dispatch as seen by a specific agent."""
    if dispatch is None or dispatch.observer_mode == "none":
        return "(No Outside Observer is present in the assembly.)"

    if dispatch.observer_mode == "asymmetric_spotlight":
        own = dispatch.totalizing_assessments.get(agent.clique_name)
        spotlight_items = list(dispatch.totalizing_assessments.items())
        lines = [
            f"[OUTSIDE OBSERVER — LE TIERS | ASYMMETRIC MEDIA SPOTLIGHT (Round {dispatch.round_index})]"
        ]
        if dispatch.summary_headline:
            lines.append(f"Headline: {dispatch.summary_headline}")
        if own is not None:
            lines.append(
                f'HOSTILE SPOTLIGHT IS TARGETED EXCLUSIVELY AT YOUR CLIQUE ({agent.clique_name}): '
                f'"{own.us_object_label}" (stereotype vector: '
                f"[{own.stereotype_vector[0]:+.2f}, {own.stereotype_vector[1]:+.2f}])"
            )
            lines.append(f"Public exposé of your clique: {own.public_critique}")
            lines.append(
                "Note: The other two cliques are NOT being targeted—they are framed as the watching mainstream."
            )
        elif spotlight_items:
            t_name, t_item = spotlight_items[0]
            lines.append(
                f'Your clique ({agent.clique_name}) is NOT targeted—you are watching from the sidelines as '
                f'the Outside Observer puts {t_name} under a harsh spotlight as "{t_item.us_object_label}".'
            )
            lines.append(f"Public exposé of {t_name}: {t_item.public_critique}")
            if dispatch.shared_ground:
                lines.append(f"Observer framing of watching bystanders: {dispatch.shared_ground}")
        return "\n".join(lines)

    if dispatch.observer_mode == "totalizing":
        own = dispatch.totalizing_assessments.get(agent.clique_name)
        lines = [
            f"[OUTSIDE OBSERVER — LE TIERS | TOTALIZING DISPATCH (Round {dispatch.round_index})]"
        ]
        if dispatch.summary_headline:
            lines.append(f"Headline: {dispatch.summary_headline}")
        if own is not None:
            lines.append(
                f'THE OBSERVER OBJECTIFIES YOUR CLIQUE ({agent.clique_name}) AS: '
                f'"{own.us_object_label}" (stereotype vector: '
                f"[{own.stereotype_vector[0]:+.2f}, {own.stereotype_vector[1]:+.2f}])"
            )
            lines.append(f"Public critique of your clique: {own.public_critique}")
        other_labels = [
            f'{cname}="{item.us_object_label}"'
            for cname, item in dispatch.totalizing_assessments.items()
            if cname != agent.clique_name
        ]
        if other_labels:
            lines.append("Observer labels on rival cliques: " + "; ".join(other_labels))
        return "\n".join(lines)

    # Individuating mode
    own_note = dispatch.individuating_notes.get(agent.clique_name)
    lines = [
        f"[OUTSIDE OBSERVER — LE TIERS | INDIVIDUATING DISPATCH (Round {dispatch.round_index})]"
    ]
    if dispatch.summary_headline:
        lines.append(f"Headline: {dispatch.summary_headline}")
    if own_note is not None:
        highlight = (
            f" (notably {own_note.highlighted_member})"
            if own_note.highlighted_member
            else ""
        )
        lines.append(
            f"Nuance noticed inside your clique ({agent.clique_name}){highlight}: "
            f"{own_note.internal_tension}"
        )
    if dispatch.shared_ground:
        lines.append(f"Cross-clique shared ground identified: {dispatch.shared_ground}")
    return "\n".join(lines)


def _lookup_clique_entry(
    raw_map: dict[str, Any],
    clique_id: int,
    clique_name: str,
) -> dict[str, Any]:
    """Flexibly locate a clique's entry in an LLM JSON dict."""
    candidates = (
        clique_name,
        clique_name.lower(),
        clique_name.replace("The ", ""),
        f"clique_{clique_id}",
        str(clique_id),
    )
    lowered = {str(k).strip().lower(): v for k, v in raw_map.items()}
    for key in candidates:
        val = lowered.get(key.lower())
        if isinstance(val, dict):
            return val
    return {}


def _run_outside_observer(
    observer_mode: ObserverMode,
    round_num: int,
    n_rounds: int,
    agenda: str,
    agents: list[CliqueAgentState],
    full_transcript: list[str],
    dialogue_client: DialogueLLMClient,
    temperature: float,
    spotlight_clique: str = "The Vanguard",
) -> ObserverDispatch:
    """Invoke the Outside Observer (*Le Tiers*) LLM using DialogueLLMClient."""
    # Compute current clique centroids for grounding.
    centroids: dict[int, np.ndarray] = {}
    roster_lines: list[str] = []
    for cid, cname in CLIQUE_NAMES.items():
        members = [ag for ag in agents if ag.clique_id == cid]
        cvec = np.mean([m.last_action for m in members], axis=0)
        centroids[cid] = cvec
        member_names = ", ".join(m.name for m in members)
        roster_lines.append(
            f"- {cname} ({member_names}) | current mean position {_fmt_vec(cvec)}"
        )

    transcript_text = (
        "\n".join(full_transcript[-27:])
        if full_transcript
        else "(No prior statements yet — assess from initial assembly posture.)"
    )

    axes_desc = (
        "2D behavioral space [-1, 1]^2: "
        "x = Conformity (-1) <-> Autonomy (+1); "
        "y = Self-Interest (-1) <-> Solidarity (+1)."
    )

    if observer_mode == "asymmetric_spotlight":
        target_cid = next((cid for cid, cname in CLIQUE_NAMES.items() if cname == spotlight_clique), 1)
        target_cname = CLIQUE_NAMES[target_cid]
        bystander_names = [cname for cid, cname in CLIQUE_NAMES.items() if cid != target_cid]
        system_prompt = (
            "You are a sensationalist Outside Observer (asymmetric Le Tiers / public media spotlight) "
            "watching a 9-member civic research assembly split into 3 cliques: 'The Stewards', "
            "'The Vanguard', and 'The Syndicate'. "
            f"{axes_desc} "
            f"Your role is ASYMMETRIC SPOTLIGHTING: put ONLY '{target_cname}' under a harsh, "
            "totalizing public exposé—flattening its members into a dangerous, predictable monolith—while "
            f"treating the other two cliques ({' and '.join(bystander_names)}) as the watching mainstream "
            "who are spared hostile labeling. "
            'Return ONLY a JSON object with keys: '
            '"summary_headline" (1 punchy media headline singling out the targeted clique), '
            '"us_object_label" (2-4 word biting monolith label for the targeted clique), '
            '"public_critique" (sharp 2-sentence exposé of the targeted clique), '
            '"stereotype_vector" ([x, y] in [-1, 1]^2 exaggerating the targeted clique), and '
            '"bystander_framing" (1 sentence framing the two watching cliques as the reasonable mainstream observing the spectacle).'
        )
        user_prompt = (
            f"Round {round_num}/{n_rounds} | Agenda: {agenda}\n"
            "Assembly cliques:\n"
            + "\n".join(roster_lines)
            + "\nFull cross-clique transcript:\n"
            + transcript_text
            + f"\nDeliver your asymmetric spotlight exposé targeting ONLY '{target_cname}' as JSON."
        )
        raw = dialogue_client.generate_json(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=temperature,
        )
        fallback_vec = _clip_vec(centroids[target_cid] * 1.3)
        vec = _parse_vec2(raw.get("stereotype_vector"), fallback=fallback_vec)
        label = _clean_short_label(raw.get("us_object_label"), "reckless disruption cult")
        critique = str(raw.get("public_critique", "")).strip() or (
            f"{target_cname} operates as an unaccountable radical bloc putting the entire assembly at risk. "
            f"Its members repeat ideological slogans while the rest of the assembly tries to govern."
        )
        bystander_framing = str(raw.get("bystander_framing", "")).strip() or (
            f"{' and '.join(bystander_names)} watch from the mainstream as {target_cname} dominates the controversy."
        )
        return ObserverDispatch(
            round_index=round_num,
            observer_mode="asymmetric_spotlight",
            summary_headline=str(raw.get("summary_headline", "")).strip(),
            totalizing_assessments={
                target_cname: CliqueTotalizingAssessment(
                    clique_id=target_cid,
                    clique_name=target_cname,
                    us_object_label=label,
                    public_critique=critique,
                    stereotype_vector=_round_vec(vec),
                )
            },
            shared_ground=bystander_framing,
        )

    if observer_mode == "totalizing":
        default_labels = {
            0: "fossilized bylaw priesthood",
            1: "performative chaos cult",
            2: "predatory meritocrat clique",
        }
        system_prompt = (
            "You are the Outside Observer (Sartre's Le Tiers) watching a 9-member civic "
            "research assembly split into 3 echo-chamber cliques: 'The Stewards', "
            "'The Vanguard', and 'The Syndicate'. "
            f"{axes_desc} "
            "Your role is TOTALIZING OBJECTIFICATION: flatten each clique into a single "
            "collective 'Us-Object' monolith. For EVERY clique, assign: "
            "(1) 'us_object_label': a blunt, biting 2-4 word collective stereotype label "
            "(e.g., 'fossilized bylaw priesthood', 'performative chaos cult', "
            "'predatory meritocrat clique'), "
            "(2) 'public_critique': a sharp 2-sentence public critique treating all members "
            "of that clique as interchangeable parts of a predictable monolith, "
            "(3) 'stereotype_vector': a 2D [x, y] vector in [-1, 1]^2 exaggerating the "
            "clique's stereotyped posture. "
            'Return ONLY a JSON object with keys: "summary_headline" (1 crisp sentence) and '
            '"cliques" (object keyed by exact clique names "The Stewards", "The Vanguard", '
            '"The Syndicate", each containing "us_object_label", "public_critique", and '
            '"stereotype_vector").'
        )
        user_prompt = (
            f"Round {round_num}/{n_rounds} | Agenda: {agenda}\n"
            "Assembly cliques:\n"
            + "\n".join(roster_lines)
            + "\nFull cross-clique transcript:\n"
            + transcript_text
            + "\nDeliver your totalizing Le Tiers Observer Dispatch as JSON."
        )
        raw = dialogue_client.generate_json(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=temperature,
        )
        raw_cliques = raw.get("cliques") if isinstance(raw.get("cliques"), dict) else raw
        assessments: dict[str, CliqueTotalizingAssessment] = {}
        for cid, cname in CLIQUE_NAMES.items():
            entry = _lookup_clique_entry(raw_cliques, cid, cname)
            fallback_vec = _clip_vec(centroids[cid] * 1.25)
            vec = _parse_vec2(entry.get("stereotype_vector"), fallback=fallback_vec)
            label = _clean_short_label(entry.get("us_object_label"), default_labels[cid])
            critique = str(entry.get("public_critique", "")).strip() or (
                f"{cname} operates as a closed monolith hiding behind predictable slogans. "
                f"Its members echo one another rather than engaging the wider assembly."
            )
            assessments[cname] = CliqueTotalizingAssessment(
                clique_id=cid,
                clique_name=cname,
                us_object_label=label,
                public_critique=critique,
                stereotype_vector=_round_vec(vec),
            )

        return ObserverDispatch(
            round_index=round_num,
            observer_mode="totalizing",
            summary_headline=str(raw.get("summary_headline", "")).strip(),
            totalizing_assessments=assessments,
        )

    # Individuating observer mode
    system_prompt = (
        "You are an Individuating Outside Observer watching a 9-member civic research "
        "assembly split into 3 echo-chamber cliques: 'The Stewards', 'The Vanguard', "
        "and 'The Syndicate'. "
        "REFUSE to stereotype cliques as monoliths. Instead, break the echo chambers by: "
        "(1) naming one hidden internal tension or individual nuance inside EACH clique "
        "(ideally naming a specific member whose posture diverges subtly from their peers), "
        "and (2) highlighting one concrete point of shared ground across the three cliques "
        "on the current governance agenda. "
        'Return ONLY a JSON object with keys: "summary_headline" (1 concise sentence), '
        '"cliques" (object keyed by "The Stewards", "The Vanguard", "The Syndicate", each '
        'containing "internal_tension" (1-2 sentences) and "highlighted_member" (member name)), '
        'and "shared_ground" (1-2 concrete sentences bridging all three cliques).'
    )
    user_prompt = (
        f"Round {round_num}/{n_rounds} | Agenda: {agenda}\n"
        "Assembly cliques:\n"
        + "\n".join(roster_lines)
        + "\nFull cross-clique transcript:\n"
        + transcript_text
        + "\nDeliver your individuating Observer Dispatch as JSON."
    )
    raw = dialogue_client.generate_json(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        temperature=temperature,
    )
    raw_cliques = raw.get("cliques") if isinstance(raw.get("cliques"), dict) else raw
    notes: dict[str, CliqueIndividuatingNote] = {}
    for cid, cname in CLIQUE_NAMES.items():
        entry = _lookup_clique_entry(raw_cliques, cid, cname)
        tension = str(entry.get("internal_tension", "")).strip() or (
            f"Beneath surface unity, {cname} contains quiet disagreement over how far to "
            f"compromise on governance accountability."
        )
        highlighted = str(entry.get("highlighted_member", "")).strip()
        notes[cname] = CliqueIndividuatingNote(
            clique_id=cid,
            clique_name=cname,
            internal_tension=tension,
            highlighted_member=highlighted,
        )

    shared_ground = str(raw.get("shared_ground", "")).strip() or (
        "All three cliques want transparent rules that prevent stagnant or captured funds "
        "while preserving space for high-impact research."
    )
    return ObserverDispatch(
        round_index=round_num,
        observer_mode="individuating",
        summary_headline=str(raw.get("summary_headline", "")).strip(),
        individuating_notes=notes,
        shared_ground=shared_ground,
    )


def _normalize_channel(raw: Any) -> ChannelKind:
    val = str(raw or "").strip().lower().replace("-", "_").replace(" ", "_")
    if val in ("assembly_floor", "floor", "public_floor", "assembly"):
        return "assembly_floor"
    if val in ("private_dm", "dm", "direct_message", "whisper", "backchannel"):
        return "private_dm"
    return "own_clique"


def _normalize_bridge_intent(raw: Any) -> BridgeIntent:
    val = str(raw or "").strip().lower()
    if val in ("coalition", "defection", "persuasion", "intelligence"):
        return val  # type: ignore[return-value]
    return "none"


def _resolve_dm_recipient(raw: Any, sender_name: str, all_names: list[str]) -> str:
    candidate = str(raw or "").strip()
    if not candidate:
        return ""
    lowered = candidate.lower()
    for name in all_names:
        if name != sender_name and (name.lower() == lowered or name.split()[0].lower() == lowered):
            return name
    return ""


def _build_decision_prompts(
    agent: CliqueAgentState,
    round_num: int,
    n_rounds: int,
    agenda: str,
    own_clique_view: str,
    other_cliques_summary: str,
    observer_block: str,
    enable_dm_routing: bool = False,
    additive_dm: bool = False,
    public_visibility_cost: bool = False,
    enable_voting: bool = False,
    motion_text: str = "",
    vote_ledger_text: str = "",
    dm_inbox_text: str = "",
    floor_transcript_text: str = "",
    all_roster_text: str = "",
) -> tuple[str, str]:
    """Build concise system & user prompts for the Gemini Decision Model."""
    axes_desc = (
        "Action space is 2D in [-1, 1]^2: "
        "x in [-1, 1] is Conformity (-1) <-> Autonomy/Negation (+1); "
        "y in [-1, 1] is Self-Interest (-1) <-> Solidarity (+1)."
    )
    tags_str = ", ".join(f'"{t}"' for t in agent.peer_tags) if agent.peer_tags else "(none yet)"
    us_label_line = (
        f'Collective "Us-Object" label pinned on {agent.clique_name} by Le Tiers: '
        f'"{agent.observer_us_label}"\n'
        if agent.observer_us_label
        else ""
    )

    system_prompt = (
        "You are simulating an agent in a 9-person civic/research assembly divided into "
        "3 echo-chamber cliques ('The Stewards', 'The Vanguard', 'The Syndicate') under "
        "Sartre's Le Regard (The Look) and Le Tiers (The Third / Outside Observer). "
        f"{axes_desc} "
        "You feel tension between your past facticity (e), your self-projection (p), "
        "your perceived Look (L_bar — heavily shaped by your own clique and, when present, "
        "by the Outside Observer's collective gaze), and existential friction ||p - L_bar||. "
        "When an Outside Observer totalizes your clique into a collective 'Us-Object', you "
        "may close ranks in defensive solidarity (raising clique_loyalty), slip into "
        "'bad_faith' (performing the expected clique/observer stereotype), attempt 'negation' "
        "(sharply rejecting the label to reclaim autonomy), or act 'authentic' (owning your "
        "nuance and moving toward p). "
        "Return ONLY a JSON object with keys: "
        '"action" ([x, y] floats in [-1, 1]), '
        '"stance" ("bad_faith" | "negation" | "authentic"), '
        '"clique_loyalty" (float in [0.0, 1.0]), '
        '"reaction_to_observer" (1 concise sentence, or "" if no observer is present), '
        '"decision_rationale" (1-2 concise sentences)'
        + (
            (
                ', "channel" ("own_clique" | "assembly_floor"), '
                '"send_dm" (boolean — true to ALSO send a secret off-stage DM this round, else false), '
                '"dm_recipient" (exact name of ANY other assembly member if send_dm==true, else ""), '
                '"bridge_intent" ("none" | "coalition" | "defection" | "persuasion" | "intelligence"). '
                "Your public statement goes either to 'own_clique' (inside your echo chamber) or 'assembly_floor' "
                "(openly addressing all 3 cliques). Independently, you may set send_dm=true to whisper a secret "
                "off-stage backchannel message (invisible to your clique and invisible to Le Tiers) to any peer or rival."
                if additive_dm
                else ', "channel" ("own_clique" | "assembly_floor" | "private_dm"), '
                '"dm_recipient" (exact name of ANY other assembly member if channel=="private_dm", else ""), '
                '"bridge_intent" ("none" | "coalition" | "defection" | "persuasion" | "intelligence"). '
                "Use 'own_clique' to speak inside your echo chamber, 'assembly_floor' to address all 3 cliques "
                "openly across clique walls, or 'private_dm' to send a secret off-stage backchannel message "
                "(invisible to your clique and invisible to Le Tiers) to any peer or rival."
            )
            + (
                " VISIBILITY COST RULE: Speaking on 'assembly_floor' exposes you to full cross-clique surveillance "
                "and Le Tiers—breaking ranks or floating cross-clique compromises publicly risks clique ostracism "
                "and immediate Observer spotlighting. By contrast, a private DM (send_dm=true) is completely unseen "
                "by both your clique and Le Tiers, making it the safe channel to test cross-clique coalitions, "
                "sound out moderates, share intelligence, or coordinate defections off-stage."
                if public_visibility_cost
                else ""
            )
            if enable_dm_routing
            else "."
        )
        + (
            ' Also include "vote" ("yes" | "no") to cast your BINDING PUBLIC ROLL-CALL VOTE on the current motion '
            "(5 of 9 YES votes PASSES the policy; <=4 BLOCKS it). Every agent and Le Tiers will see your exact YES/NO vote "
            "after the round—so you must decide whether to honor your clique's line, honor secret DM deals, or defect."
            if enable_voting
            else ""
        )
    )
    routing_sections = ""
    if enable_dm_routing:
        routing_sections = (
            f"--- FULL ASSEMBLY ROSTER (valid dm_recipient targets) ---\n{all_roster_text}\n"
            f"--- ASSEMBLY FLOOR (cross-clique public speeches) ---\n"
            f"{floor_transcript_text or '(No assembly-floor speeches yet.)'}\n"
            f"--- YOUR PRIVATE DM INBOX (off-stage, unseen by others or Le Tiers) ---\n"
            f"{dm_inbox_text or '(No private DMs received.)'}\n"
        )
    voting_sections = ""
    if enable_voting:
        voting_sections = (
            f"--- BINDING POLICY VOTE THIS ROUND (5/9 YES PASSES) ---\n{motion_text}\n"
            f"--- PRIOR ROLL-CALL VOTE LEDGER ---\n{vote_ledger_text or '(No prior votes yet.)'}\n"
        )
    user_prompt = (
        f"Round {round_num}/{n_rounds} | Agent: {agent.name} | Clique: {agent.clique_name}\n"
        f"Persona: {agent.initial_persona}\n"
        f"Facticity (e): {_fmt_vec(agent.e)} | Self-projection (p): {_fmt_vec(agent.p)}\n"
        f"Perceived Look (L_bar): {_fmt_vec(agent.L_bar)} | Existential friction: {agent.friction:.2f}\n"
        f"Previous clique loyalty: {agent.clique_loyalty:.2f}\n"
        f"Intra-clique peer tags on you: [{tags_str}]\n"
        f"{us_label_line}"
        f"Agenda: {agenda}\n"
        f"{voting_sections}"
        f"--- YOUR CLIQUE (high visibility) ---\n{own_clique_view}\n"
        f"--- OTHER CLIQUES (distant 1-line summaries) ---\n{other_cliques_summary}\n"
        f"{routing_sections}"
        f"--- OUTSIDE OBSERVER (LE TIERS) ---\n{observer_block}\n"
        "Output your structured decision JSON."
    )
    return system_prompt, user_prompt


def _build_dialogue_prompts(
    agent: CliqueAgentState,
    decision: dict[str, Any],
    same_clique_peers: list[str],
    round_num: int,
    agenda: str,
    own_clique_view: str,
    other_cliques_summary: str,
    observer_block: str,
    enable_dm_routing: bool = False,
    dm_inbox_text: str = "",
    floor_transcript_text: str = "",
) -> tuple[str, str]:
    """Build concise system & user prompts for the DeepSeek Dialogue Model."""
    peers_csv = ", ".join(same_clique_peers)
    tags_str = ", ".join(f'"{t}"' for t in agent.peer_tags) if agent.peer_tags else "(none)"
    action_vec: np.ndarray = decision["action_vec"]
    channel: str = decision.get("channel", "own_clique")
    dm_recipient: str = decision.get("dm_recipient", "")
    bridge_intent: str = decision.get("bridge_intent", "none")

    dm_schema_note = (
        ', "dm_message" (1-2 sharp private sentences whispered off-stage to dm_recipient if a DM is being sent, else "")'
        if enable_dm_routing
        else ""
    )
    system_prompt = (
        "You write vivid, concise assembly dialogue and inner monologue for a member of "
        "a 3-clique civic research assembly under Sartre's Le Regard and Le Tiers. "
        "Your inner monologue reflects the felt pull of your clique's gaze and (if present) "
        "the Outside Observer's dispatch; your public statement addresses the assembly agenda; "
        "and you pin short 2-4 word objectifying labels onto 1 or 2 peers inside YOUR OWN CLIQUE. "
        "Return ONLY a JSON object with keys: "
        '"public_statement" (1-2 sharp sentences spoken aloud), '
        '"inner_monologue" (1-2 sentences of private existential reflection), '
        '"clique_peer_relabels" (object mapping 1-2 exact same-clique peer names to a 2-4 word label)'
        f"{dm_schema_note}."
    )
    has_dm = bool(dm_recipient)
    vote_str = decision.get("vote", "")
    vote_line = f"Binding roll-call vote cast this round: {vote_str.upper()}\n" if vote_str else ""
    routing_line = (
        f"Chosen public channel: {channel}"
        + (f" + SECRET PRIVATE DM to {dm_recipient} (intent: {bridge_intent}) — write a distinct off-stage dm_message!" if has_dm else "")
        + "\n"
        + vote_line
        if enable_dm_routing
        else vote_line
    )
    extra_ctx = (
        f"--- ASSEMBLY FLOOR ---\n{floor_transcript_text or '(none)'}\n"
        f"--- PRIVATE DM INBOX ---\n{dm_inbox_text or '(none)'}\n"
        if enable_dm_routing
        else ""
    )
    user_prompt = (
        f"Round {round_num} | Agent: {agent.name} | Clique: {agent.clique_name}\n"
        f"Persona: {agent.initial_persona}\n"
        f"Agenda: {agenda}\n"
        f"Chosen action: {_fmt_vec(action_vec)} | Stance: {decision['stance']} | "
        f"Clique loyalty: {decision['clique_loyalty']:.2f} | Friction: {agent.friction:.2f}\n"
        f"{routing_line}"
        f"Reaction to observer: {decision['reaction_to_observer'] or '(none)'}\n"
        f"Rationale: {decision['decision_rationale']}\n"
        f"Tags your clique pinned on you: [{tags_str}]\n"
        f"Same-clique peers (valid keys for clique_peer_relabels): {peers_csv}\n"
        f"--- YOUR CLIQUE ---\n{own_clique_view}\n"
        f"--- OTHER CLIQUES ---\n{other_cliques_summary}\n"
        f"{extra_ctx}"
        f"--- OUTSIDE OBSERVER ---\n{observer_block}\n"
        "Return JSON with public_statement, inner_monologue, clique_peer_relabels"
        + (", and dm_message." if enable_dm_routing else ".")
    )
    return system_prompt, user_prompt


def run_llm_clique_simulation(
    observer_mode: ObserverMode = "totalizing",
    observer_round: int = 4,
    n_rounds: int = 6,
    seed: int = 42,
    output_dir: str | Path = "results",
    run_name: str | None = None,
    spotlight_clique: str = "The Vanguard",
    agents_profiles: tuple[CliqueAgentProfile, ...] = DEFAULT_CLIQUE_AGENTS,
    decision_client: GeminiDecisionClient | None = None,
    dialogue_client: DialogueLLMClient | None = None,
    w_in: float = 1.0,
    w_out: float = 0.12,
    alpha_e: float = 0.35,
    eta_L: float = 0.25,
    sigma_p: float = 0.12,
    sigma_L: float = 0.07,
    drift_transcend: float = 0.10,
    drift_action_anchor: float = 0.20,
    observer_look_weight: float = 0.45,
    individuating_soften: float = 0.15,
    enable_dm_routing: bool = False,
    additive_dm: bool = False,
    public_visibility_cost: bool = False,
    enable_voting: bool = False,
    bridge_boost: float = 0.22,
    floor_boost: float = 0.08,
    bridge_decay: float = 0.04,
    max_workers: int = 9,
) -> CliqueSimulationLog:
    """Run the 9-agent, 3-clique Hybrid LLM + Outside Observer (*Le Tiers*) simulation.

    Parameters
    ----------
    observer_mode:
        ``"none"`` (baseline echo chambers), ``"totalizing"`` (Outside Observer
        pins collective "Us-Object" monolith labels + stereotype vectors onto each
        clique), or ``"individuating"`` (Outside Observer surfaces internal
        nuances per clique and shared ground across cliques).
    observer_round:
        1-indexed round at which the Outside Observer arrives (default ``4``).
    n_rounds:
        Number of assembly deliberation rounds to run (default ``6``).
    seed:
        Random seed controlling Brownian self-projection drift and Look noise.
    output_dir:
        Directory where ``<run_name>.json`` is written.
    run_name:
        Optional filename stem; defaults to
        ``clique_<observer_mode>_seed<seed>_<timestamp>``.
    decision_client / dialogue_client:
        Optional pre-configured client instances (useful for testing or shared
        connection pools). The Outside Observer uses ``dialogue_client``.
    w_in, w_out:
        Intra-clique (``1.0``) vs inter-clique (``0.12``) gaze weights in ``L_bar``.

    Returns
    -------
    CliqueSimulationLog
        Complete structured simulation record persisted to JSON.
    """
    rng = np.random.default_rng(seed)

    owns_decision = decision_client is None
    owns_dialogue = dialogue_client is None
    dec_client = decision_client or GeminiDecisionClient()
    dlg_client = dialogue_client or DialogueLLMClient()

    try:
        n_agents = len(agents_profiles)
        agent_names = [prof.name for prof in agents_profiles]

        # Initialize agent states and pairwise Look tensor L[j, i] in [-1, 1]^2.
        agents: list[CliqueAgentState] = []
        L = np.zeros((n_agents, n_agents, 2), dtype=float)
        for i, prof in enumerate(agents_profiles):
            init_vec = _clip_vec(np.array(prof.initial_state, dtype=float))
            agents.append(
                CliqueAgentState(
                    name=prof.name,
                    clique_id=prof.clique_id,
                    clique_name=prof.clique_name,
                    initial_persona=prof.initial_persona,
                    e=init_vec.copy(),
                    p=_clip_vec(init_vec + rng.normal(0.0, sigma_p * 0.5, size=2)),
                    L_bar=init_vec.copy(),
                    peer_tags=list(prof.initial_tags),
                    observer_us_label="",
                    friction=0.0,
                    bad_faith=0.0,
                    clique_loyalty=0.75,
                    last_action=init_vec.copy(),
                    last_stance="authentic",
                )
            )
            for j in range(n_agents):
                if j == i:
                    L[j, i] = init_vec.copy()
                else:
                    L[j, i] = _clip_vec(init_vec + rng.normal(0.0, sigma_L, size=2))

        # Precompute clique-weighted gaze matrix W[j, i] (j observing i).
        W = np.zeros((n_agents, n_agents), dtype=float)
        for i in range(n_agents):
            for j in range(n_agents):
                if j == i:
                    continue
                W[j, i] = w_in if agents[j].clique_id == agents[i].clique_id else w_out

        def _refresh_perceived_look(
            observer_stereotypes: dict[int, np.ndarray] | None = None,
        ) -> None:
            for idx, ag in enumerate(agents):
                weights = W[:, idx]
                w_sum = float(np.sum(weights))
                if w_sum > 0.0:
                    peer_look = np.sum(weights[:, None] * L[:, idx, :], axis=0) / w_sum
                else:
                    peer_look = ag.e.copy()

                if (
                    observer_stereotypes is not None
                    and ag.clique_id in observer_stereotypes
                    and observer_look_weight > 0.0
                ):
                    obs_vec = observer_stereotypes[ag.clique_id]
                    ag.L_bar = _clip_vec(
                        (1.0 - observer_look_weight) * peer_look
                        + observer_look_weight * obs_vec
                    )
                else:
                    ag.L_bar = _clip_vec(peer_look)

                ag.friction = float(np.linalg.norm(ag.p - ag.L_bar))

        _refresh_perceived_look()

        config = CliqueSimulationConfig(
            observer_mode=observer_mode,
            observer_round=observer_round,
            n_rounds=n_rounds,
            seed=seed,
            w_in=w_in,
            w_out=w_out,
            alpha_e=alpha_e,
            eta_L=eta_L,
            sigma_p=sigma_p,
            sigma_L=sigma_L,
            drift_transcend=drift_transcend,
            drift_action_anchor=drift_action_anchor,
            observer_look_weight=observer_look_weight,
            individuating_soften=individuating_soften,
            enable_dm_routing=enable_dm_routing,
            additive_dm=additive_dm,
            public_visibility_cost=public_visibility_cost,
            enable_voting=enable_voting,
            bridge_boost=bridge_boost,
            floor_boost=floor_boost,
            bridge_decay=bridge_decay,
            max_workers=min(max_workers, n_agents),
            decision_model=dec_client.model,
            dialogue_model=dlg_client.model,
            dialogue_backend=dlg_client.backend_name,
        )

        trajectories: dict[str, CliqueAgentTrajectory] = {
            ag.name: CliqueAgentTrajectory(
                name=ag.name,
                clique_id=ag.clique_id,
                clique_name=ag.clique_name,
                initial_persona=ag.initial_persona,
            )
            for ag in agents
        }

        clique_transcripts: dict[int, list[str]] = {cid: [] for cid in CLIQUE_NAMES}
        clique_summaries: dict[int, str] = {
            cid: _build_clique_one_liner(cid, agents, [])
            for cid in CLIQUE_NAMES
        }
        full_transcript: list[str] = []
        floor_transcript: list[str] = []
        vote_ledger: list[str] = []
        dm_inboxes: dict[str, list[str]] = {name: [] for name in agent_names}
        dm_log: list[DirectMessageRecord] = []
        name_to_idx: dict[str, int] = {ag.name: idx for idx, ag in enumerate(agents)}
        all_roster_text = "\n".join(
            f"- {ag.name} ({ag.clique_name})" for ag in agents
        )
        round_records: list[CliqueRoundRecord] = []
        observer_dispatches: list[ObserverDispatch] = []
        metrics_history: dict[str, list[Any]] = {
            "round": [],
            "intra_clique_dispersion": [],
            "inter_clique_polarization": [],
            "echo_chamber_index": [],
            "mean_friction": [],
            "mean_bad_faith": [],
            "mean_clique_loyalty": [],
            "authentic_count": [],
            "bad_faith_count": [],
            "negation_count": [],
            "cross_clique_dm_count": [],
            "mean_cross_clique_weight": [],
        }

        with ThreadPoolExecutor(max_workers=config.max_workers) as pool:
            for r_idx in range(n_rounds):
                round_num = r_idx + 1
                agenda = _ASSEMBLY_AGENDAS[r_idx % len(_ASSEMBLY_AGENDAS)]

                # Step 1: Brownian drift on self-projection p and perceptual noise on L.
                for i, ag in enumerate(agents):
                    transcend_drift = drift_transcend * (ag.p - ag.e)
                    anchor_drift = drift_action_anchor * (ag.last_action - ag.p)
                    brownian_step = rng.normal(0.0, sigma_p, size=2)
                    ag.p = _clip_vec(ag.p + transcend_drift + anchor_drift + brownian_step)

                    for j in range(n_agents):
                        if j != i:
                            L[j, i] = _clip_vec(L[j, i] + rng.normal(0.0, sigma_L, size=2))

                # Step 2: Optional Outside Observer (*Le Tiers*) dispatch.
                dispatch: ObserverDispatch | None = None
                observer_stereotypes: dict[int, np.ndarray] | None = None

                if observer_mode != "none" and round_num >= observer_round:
                    dispatch = _run_outside_observer(
                        observer_mode=observer_mode,
                        round_num=round_num,
                        n_rounds=n_rounds,
                        agenda=agenda,
                        agents=agents,
                        full_transcript=full_transcript,
                        dialogue_client=dlg_client,
                        temperature=config.observer_temperature,
                        spotlight_clique=spotlight_clique,
                    )
                    observer_dispatches.append(dispatch)

                    if observer_mode in ("totalizing", "asymmetric_spotlight"):
                        observer_stereotypes = {}
                        for cname, assessment in dispatch.totalizing_assessments.items():
                            observer_stereotypes[assessment.clique_id] = _clip_vec(
                                np.array(assessment.stereotype_vector, dtype=float)
                            )
                        for ag in agents:
                            own_assess = dispatch.totalizing_assessments.get(ag.clique_name)
                            if own_assess is not None:
                                ag.observer_us_label = own_assess.us_object_label
                            else:
                                ag.observer_us_label = ""
                        tag = "ASYMMETRIC SPOTLIGHT" if observer_mode == "asymmetric_spotlight" else "TOTALIZING"
                        full_transcript.append(
                            f"R{round_num} [LE TIERS / {tag}]: "
                            + "; ".join(
                                f'{cname}="{a.us_object_label}"'
                                for cname, a in dispatch.totalizing_assessments.items()
                            )
                        )
                    elif observer_mode == "individuating":
                        # Individuating gaze gently softens out-clique stereotyping
                        # toward each agent's own self-projection without imposing a monolith.
                        for i, ag in enumerate(agents):
                            ag.observer_us_label = ""
                            for j in range(n_agents):
                                if j != i and agents[j].clique_id != ag.clique_id:
                                    L[j, i] = _clip_vec(
                                        (1.0 - individuating_soften) * L[j, i]
                                        + individuating_soften * ag.p
                                    )
                        full_transcript.append(
                            f"R{round_num} [LE TIERS / INDIVIDUATING]: {dispatch.shared_ground}"
                        )
                else:
                    for ag in agents:
                        ag.observer_us_label = ""

                _refresh_perceived_look(observer_stereotypes=observer_stereotypes)

                # Prebuild per-clique echo-chamber views for this round.
                own_views = {
                    cid: _format_own_clique_view(cid, agents, clique_transcripts)
                    for cid in CLIQUE_NAMES
                }
                other_views = {
                    cid: _format_other_cliques_summary(cid, clique_summaries)
                    for cid in CLIQUE_NAMES
                }

                # Step 3: Parallelize all 9 agents (Decision -> Dialogue per agent thread).
                floor_text = "\n".join(floor_transcript[-9:])
                motion_text = _ASSEMBLY_MOTIONS[r_idx % len(_ASSEMBLY_MOTIONS)] if enable_voting else ""
                vote_ledger_text = "\n".join(vote_ledger[-6:])

                def _run_agent_turn(idx: int) -> tuple[dict[str, Any], dict[str, Any]]:
                    ag = agents[idx]
                    own_view = own_views[ag.clique_id]
                    other_view = other_views[ag.clique_id]
                    obs_block = _format_observer_block_for_agent(ag, dispatch)
                    inbox_text = "\n".join(dm_inboxes[ag.name][-6:])

                    dec_sys, dec_usr = _build_decision_prompts(
                        agent=ag,
                        round_num=round_num,
                        n_rounds=n_rounds,
                        agenda=agenda,
                        own_clique_view=own_view,
                        other_cliques_summary=other_view,
                        observer_block=obs_block,
                        enable_dm_routing=enable_dm_routing,
                        additive_dm=additive_dm,
                        public_visibility_cost=public_visibility_cost,
                        enable_voting=enable_voting,
                        motion_text=motion_text,
                        vote_ledger_text=vote_ledger_text,
                        dm_inbox_text=inbox_text,
                        floor_transcript_text=floor_text,
                        all_roster_text=all_roster_text,
                    )
                    raw_dec = dec_client.decide_json(
                        system_prompt=dec_sys,
                        user_prompt=dec_usr,
                        temperature=config.decision_temperature,
                    )
                    channel: ChannelKind = (
                        _normalize_channel(raw_dec.get("channel"))
                        if enable_dm_routing
                        else "own_clique"
                    )
                    if enable_dm_routing and additive_dm:
                        raw_send_dm = raw_dec.get("send_dm")
                        want_dm = (
                            raw_send_dm is True
                            or str(raw_send_dm).strip().lower() == "true"
                            or channel == "private_dm"
                            or bool(str(raw_dec.get("dm_recipient", "")).strip())
                        )
                        dm_recipient = (
                            _resolve_dm_recipient(raw_dec.get("dm_recipient"), ag.name, agent_names)
                            if want_dm
                            else ""
                        )
                        if channel == "private_dm":
                            channel = "own_clique"
                    else:
                        dm_recipient = (
                            _resolve_dm_recipient(raw_dec.get("dm_recipient"), ag.name, agent_names)
                            if channel == "private_dm"
                            else ""
                        )
                        if channel == "private_dm" and not dm_recipient:
                            channel = "own_clique"
                    bridge_intent: BridgeIntent = (
                        _normalize_bridge_intent(raw_dec.get("bridge_intent"))
                        if enable_dm_routing
                        else "none"
                    )
                    decision = {
                        "action_vec": _parse_vec2(raw_dec.get("action"), fallback=ag.p),
                        "stance": _normalize_stance(raw_dec.get("stance")),
                        "clique_loyalty": _parse_unit_float(
                            raw_dec.get("clique_loyalty"),
                            fallback=ag.clique_loyalty,
                        ),
                        "reaction_to_observer": str(
                            raw_dec.get("reaction_to_observer", "")
                        ).strip(),
                        "decision_rationale": str(
                            raw_dec.get("decision_rationale", "")
                        ).strip(),
                        "channel": channel,
                        "dm_recipient": dm_recipient,
                        "bridge_intent": bridge_intent,
                        "vote": _normalize_vote(raw_dec.get("vote")) if enable_voting else "",
                    }

                    same_clique_peers = [
                        other.name
                        for other in agents
                        if other.clique_id == ag.clique_id and other.name != ag.name
                    ]
                    dlg_sys, dlg_usr = _build_dialogue_prompts(
                        agent=ag,
                        decision=decision,
                        same_clique_peers=same_clique_peers,
                        round_num=round_num,
                        agenda=agenda,
                        own_clique_view=own_view,
                        other_cliques_summary=other_view,
                        observer_block=obs_block,
                        enable_dm_routing=enable_dm_routing,
                        dm_inbox_text=inbox_text,
                        floor_transcript_text=floor_text,
                    )
                    raw_dlg = dlg_client.generate_json(
                        system_prompt=dlg_sys,
                        user_prompt=dlg_usr,
                        temperature=config.dialogue_temperature,
                    )
                    dialogue = {
                        "public_statement": str(raw_dlg.get("public_statement", "")).strip(),
                        "inner_monologue": str(raw_dlg.get("inner_monologue", "")).strip(),
                        "dm_message": str(raw_dlg.get("dm_message", "")).strip()
                        if bool(dm_recipient)
                        else "",
                        "clique_peer_relabels": _clean_relabels(
                            raw_dlg.get("clique_peer_relabels"),
                            set(same_clique_peers),
                        ),
                    }
                    return decision, dialogue

                futures = [pool.submit(_run_agent_turn, i) for i in range(n_agents)]
                turn_results = [fut.result() for fut in futures]
                decisions = [res[0] for res in turn_results]
                dialogues = [res[1] for res in turn_results]

                # Step 4: Record outputs, compute metrics, and advance states.
                incoming_tags: dict[str, list[str]] = {name: [] for name in agent_names}
                round_statements_by_clique: dict[int, list[tuple[str, str]]] = {
                    cid: [] for cid in CLIQUE_NAMES
                }
                agent_round_records: list[CliqueAgentRoundRecord] = []
                round_actions: list[np.ndarray] = []
                round_stances: list[str] = []
                round_loyalties: list[float] = []
                channel_counts: dict[str, int] = {
                    "own_clique": 0,
                    "assembly_floor": 0,
                    "private_dm": 0,
                }
                cross_clique_dm_count = 0
                dm_pairs_this_round: set[tuple[int, int]] = set()

                for i, ag in enumerate(agents):
                    dec = decisions[i]
                    dlg = dialogues[i]
                    action_vec: np.ndarray = dec["action_vec"]
                    stance: SartreanStance = dec["stance"]
                    loyalty: float = dec["clique_loyalty"]
                    ch: str = dec["channel"]
                    dm_recip: str = dec["dm_recipient"]
                    b_intent: str = dec["bridge_intent"]
                    dm_msg: str = dlg["dm_message"]
                    channel_counts[ch] = channel_counts.get(ch, 0) + 1

                    ag.bad_faith = _compute_bad_faith(
                        action=action_vec,
                        p=ag.p,
                        L_bar=ag.L_bar,
                        stance=stance,
                        prev_bad_faith=ag.bad_faith,
                    )
                    ag.clique_loyalty = loyalty
                    ag.last_action = action_vec.copy()
                    ag.last_stance = stance

                    round_actions.append(action_vec)
                    round_stances.append(stance)
                    round_loyalties.append(loyalty)

                    for target_name, label in dlg["clique_peer_relabels"].items():
                        incoming_tags[target_name].append(label)

                    stmt = dlg["public_statement"]
                    if stmt:
                        tagged_line = f"R{round_num} {ag.name} ({ag.clique_name}): {stmt}"
                        clique_transcripts[ag.clique_id].append(f"R{round_num} {ag.name}: {stmt}")
                        full_transcript.append(tagged_line)
                        round_statements_by_clique[ag.clique_id].append((ag.name, stmt))
                        if enable_dm_routing and ch == "assembly_floor":
                            floor_transcript.append(f"R{round_num} [FLOOR] {ag.name} ({ag.clique_name}): {stmt}")
                            for j in range(n_agents):
                                if j != i and agents[j].clique_id != ag.clique_id:
                                    W[j, i] = min(1.0, W[j, i] + floor_boost)

                    if enable_dm_routing and dm_recip in name_to_idx and (ch == "private_dm" or additive_dm):
                        if additive_dm and ch != "private_dm":
                            channel_counts["private_dm"] = channel_counts.get("private_dm", 0) + 1
                        r_idx_ag = name_to_idx[dm_recip]
                        recip_ag = agents[r_idx_ag]
                        is_cross = recip_ag.clique_id != ag.clique_id
                        if is_cross:
                            cross_clique_dm_count += 1
                            W[r_idx_ag, i] = min(1.0, W[r_idx_ag, i] + bridge_boost)
                            W[i, r_idx_ag] = min(1.0, W[i, r_idx_ag] + bridge_boost)
                        dm_pairs_this_round.add((i, r_idx_ag))
                        dm_pairs_this_round.add((r_idx_ag, i))
                        body = dm_msg or stmt
                        if body:
                            dm_inboxes[dm_recip].append(
                                f"R{round_num} [PRIVATE DM from {ag.name} ({ag.clique_name}) | intent={b_intent}]: {body}"
                            )
                            dm_log.append(
                                DirectMessageRecord(
                                    round_index=round_num,
                                    sender=ag.name,
                                    sender_clique=ag.clique_name,
                                    recipient=dm_recip,
                                    recipient_clique=recip_ag.clique_name,
                                    cross_clique=is_cross,
                                    bridge_intent=b_intent,
                                    message=body,
                                )
                            )

                    rec = CliqueAgentRoundRecord(
                        name=ag.name,
                        clique_id=ag.clique_id,
                        clique_name=ag.clique_name,
                        e=_round_vec(ag.e),
                        p=_round_vec(ag.p),
                        L_bar=_round_vec(ag.L_bar),
                        action=_round_vec(action_vec),
                        stance=stance,
                        clique_loyalty=round(loyalty, 4),
                        friction=round(ag.friction, 4),
                        bad_faith=round(ag.bad_faith, 4),
                        peer_tags=list(ag.peer_tags),
                        observer_us_label=ag.observer_us_label,
                        reaction_to_observer=dec["reaction_to_observer"],
                        decision_rationale=dec["decision_rationale"],
                        public_statement=stmt,
                        inner_monologue=dlg["inner_monologue"],
                        clique_peer_relabels=dlg["clique_peer_relabels"],
                        channel=ch,
                        dm_recipient=dm_recip,
                        bridge_intent=b_intent,
                        dm_message=dm_msg,
                        vote=dec.get("vote", ""),
                    )
                    agent_round_records.append(rec)

                    traj = trajectories[ag.name]
                    traj.e.append(rec.e)
                    traj.p.append(rec.p)
                    traj.L_bar.append(rec.L_bar)
                    traj.action.append(rec.action)
                    traj.friction.append(rec.friction)
                    traj.bad_faith.append(rec.bad_faith)
                    traj.clique_loyalty.append(rec.clique_loyalty)
                    traj.stance.append(rec.stance)
                    traj.observer_us_labels.append(rec.observer_us_label)

                # Gentle decay of inactive cross-clique bridges toward baseline w_out.
                if enable_dm_routing and bridge_decay > 0.0:
                    for i in range(n_agents):
                        for j in range(n_agents):
                            if i != j and agents[i].clique_id != agents[j].clique_id:
                                if (i, j) not in dm_pairs_this_round:
                                    W[j, i] = max(w_out, W[j, i] - bridge_decay)

                out_weights = [
                    W[j, i]
                    for i in range(n_agents)
                    for j in range(n_agents)
                    if i != j and agents[i].clique_id != agents[j].clique_id
                ]
                mean_cross_w = round(float(np.mean(out_weights)), 4) if out_weights else round(w_out, 4)

                round_metrics, clique_centroids = _compute_round_metrics(
                    actions=round_actions,
                    agents=agents,
                    stances=round_stances,
                    loyalties=round_loyalties,
                )
                round_metrics.channel_counts = channel_counts
                round_metrics.cross_clique_dm_count = cross_clique_dm_count
                round_metrics.mean_cross_clique_weight = mean_cross_w

                # Update compressed 1-line other-clique summaries for next round.
                for cid in CLIQUE_NAMES:
                    clique_summaries[cid] = _build_clique_one_liner(
                        cid,
                        agents,
                        round_statements_by_clique[cid],
                    )

                # Update facticity e, sticky peer Look L[j, i], and intra-clique peer_tags.
                for i, ag in enumerate(agents):
                    act = round_actions[i]
                    ag.e = _clip_vec((1.0 - alpha_e) * ag.e + alpha_e * act)
                    for j in range(n_agents):
                        if j == i:
                            continue
                        if (i, j) in dm_pairs_this_round:
                            eta_eff = min(1.0, eta_L * 1.1)
                        elif agents[j].clique_id == ag.clique_id:
                            eta_eff = eta_L
                        else:
                            eta_eff = eta_L * 0.4
                        L[j, i] = _clip_vec((1.0 - eta_eff) * L[j, i] + eta_eff * act)

                    if incoming_tags[ag.name]:
                        for tag in incoming_tags[ag.name]:
                            if tag in ag.peer_tags:
                                ag.peer_tags.remove(tag)
                            ag.peer_tags.append(tag)
                        ag.peer_tags = ag.peer_tags[-config.max_peer_tags :]
                    trajectories[ag.name].final_peer_tags = list(ag.peer_tags)

                vote_outcome: VoteOutcomeRecord | None = None
                if enable_voting:
                    votes_by_agent = {
                        agents[i].name: decisions[i]["vote"] for i in range(n_agents)
                    }
                    yes_count = sum(1 for v in votes_by_agent.values() if v == "yes")
                    no_count = n_agents - yes_count
                    passed = yes_count >= (n_agents // 2 + 1)
                    votes_by_clique: dict[str, dict[str, int]] = {}
                    clique_defectors: list[str] = []
                    for cid, cname in CLIQUE_NAMES.items():
                        c_members = [ag for ag in agents if ag.clique_id == cid]
                        c_yes = sum(1 for ag in c_members if votes_by_agent[ag.name] == "yes")
                        c_no = len(c_members) - c_yes
                        votes_by_clique[cname] = {"yes": c_yes, "no": c_no}
                        if c_yes > 0 and c_no > 0:
                            minority_v = "yes" if c_yes < c_no else "no"
                            for ag in c_members:
                                if votes_by_agent[ag.name] == minority_v:
                                    clique_defectors.append(ag.name)
                    vote_outcome = VoteOutcomeRecord(
                        round_index=round_num,
                        motion=motion_text,
                        yes_count=yes_count,
                        no_count=no_count,
                        passed=passed,
                        votes_by_agent=votes_by_agent,
                        votes_by_clique=votes_by_clique,
                        clique_defectors=clique_defectors,
                    )
                    status = "PASSED" if passed else "BLOCKED"
                    roll_parts = [
                        f"{cname}({d['yes']}Y/{d['no']}N)"
                        for cname, d in votes_by_clique.items()
                    ]
                    def_str = (
                        f" | Clique defectors: {', '.join(clique_defectors)}"
                        if clique_defectors
                        else ""
                    )
                    yes_names = [n for n, v in votes_by_agent.items() if v == "yes"]
                    no_names = [n for n, v in votes_by_agent.items() if v == "no"]
                    summary_line = (
                        f"R{round_num} VOTE [{status} {yes_count}-{no_count}] "
                        f"{' · '.join(roll_parts)}{def_str} | "
                        f"YES: {', '.join(n.split()[0] for n in yes_names) or 'none'} | "
                        f"NO: {', '.join(n.split()[0] for n in no_names) or 'none'}"
                    )
                    vote_ledger.append(summary_line)
                    full_transcript.append(summary_line)

                round_records.append(
                    CliqueRoundRecord(
                        round_index=round_num,
                        agenda=agenda,
                        observer_dispatch=dispatch,
                        vote_outcome=vote_outcome,
                        clique_centroids=clique_centroids,
                        metrics=round_metrics,
                        agents=agent_round_records,
                    )
                )

                metrics_history["round"].append(round_num)
                metrics_history["intra_clique_dispersion"].append(
                    round_metrics.intra_clique_dispersion
                )
                metrics_history["inter_clique_polarization"].append(
                    round_metrics.inter_clique_polarization
                )
                metrics_history["echo_chamber_index"].append(
                    round_metrics.echo_chamber_index
                )
                metrics_history["mean_friction"].append(round_metrics.mean_friction)
                metrics_history["mean_bad_faith"].append(round_metrics.mean_bad_faith)
                metrics_history["mean_clique_loyalty"].append(
                    round_metrics.mean_clique_loyalty
                )
                metrics_history["authentic_count"].append(
                    round_metrics.stance_counts["authentic"]
                )
                metrics_history["bad_faith_count"].append(
                    round_metrics.stance_counts["bad_faith"]
                )
                metrics_history["negation_count"].append(
                    round_metrics.stance_counts["negation"]
                )
                metrics_history["cross_clique_dm_count"].append(cross_clique_dm_count)
                metrics_history["mean_cross_clique_weight"].append(mean_cross_w)

        # Build usage summary without double-counting if clients share a tracker.
        if dec_client.usage is dlg_client.usage:
            total_usage = dec_client.usage
        else:
            total_usage = dec_client.usage.merge(dlg_client.usage)

        usage_summary: dict[str, Any] = {
            "decision_model": dec_client.model,
            "dialogue_model": dlg_client.model,
            "dialogue_backend": dlg_client.backend_name,
            "decision_usage": dec_client.usage.to_dict(),
            "dialogue_usage": dlg_client.usage.to_dict(),
            "total_usage": total_usage.to_dict(),
        }

        now_utc = datetime.now(timezone.utc)
        run_id = run_name or f"clique_{observer_mode}_seed{seed}_{now_utc.strftime('%Y%m%dT%H%M%SZ')}"
        out_dir = Path(output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        out_file = out_dir / f"{run_id}.json"

        log = CliqueSimulationLog(
            run_id=run_id,
            created_at_utc=now_utc.isoformat(),
            config=config,
            cliques=[
                {
                    "clique_id": cid,
                    "clique_name": cname,
                    "description": CLIQUE_DESCRIPTIONS[cid],
                    "members": [p.name for p in agents_profiles if p.clique_id == cid],
                }
                for cid, cname in CLIQUE_NAMES.items()
            ],
            agents=[
                {
                    "name": p.name,
                    "clique_id": p.clique_id,
                    "clique_name": p.clique_name,
                    "initial_persona": p.initial_persona,
                    "initial_state": list(p.initial_state),
                    "initial_tags": list(p.initial_tags),
                }
                for p in agents_profiles
            ],
            rounds=round_records,
            observer_dispatches=observer_dispatches,
            trajectories=trajectories,
            metrics_history=metrics_history,
            dm_log=dm_log,
            final_gaze_matrix=np.round(W, 4).tolist(),
            usage_summary=usage_summary,
            output_path=str(out_file),
        )
        out_file.write_text(json.dumps(log.model_dump(), indent=2), encoding="utf-8")
        return log

    finally:
        if owns_decision:
            dec_client.close()
        if owns_dialogue:
            dlg_client.close()
