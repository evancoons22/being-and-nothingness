"""Hybrid LLM + Brownian-Motion Sartrean Group Simulation ("The Commons Council").

Simulates six council agents governing a shared community research fund and norm
charter across discrete rounds in a continuous 2D behavioral space ``[-1, 1]^2``:

- Axis 0: Conformity (``-1.0``) <-> Autonomy / Negation (``+1.0``)
- Axis 1: Self-Interest (``-1.0``) <-> Solidarity (``+1.0``)

Supports two experimental conditions:
- ``"utility"``: Agents optimize personal/group utility with no *Look* tags,
  no existential friction, and no Sartrean framing.
- ``"le_regard"``: Full Sartrean loop pairing Brownian self-projection drift,
  sticky peer objectification (*Le Regard*), structured Gemini decision calls,
  DeepSeek (or Gemini fallback) dialogue/inner-monologue calls, and an optional
  mid-run *Look Shock*.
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

SimulationMode = Literal["le_regard", "utility"]
SartreanStance = Literal["bad_faith", "negation", "authentic"]

_COUNCIL_AGENDAS: tuple[str, ...] = (
    "Charter Opening: Decide whether micro-grants require unanimous committee sign-off or autonomous sponsor fast-tracks.",
    "Reserve Allocation: Split 40% of surplus funds between established working groups and unvetted community newcomers.",
    "Transparency Mandate: Vote on publishing individual funding endorsements and dissent notes in the public ledger.",
    "Emergency Clawback: Set rules for reclaiming stalled project funds when milestones slip by a quarter.",
    "Dissent Protection: Decide whether minority coalitions can veto charter amendments without chair approval.",
    "External Donor Terms: Respond to a major patron offering matching funds conditioned on stricter deliverable audits.",
    "Stewardship Rotation: Vote on mandatory term limits for treasury reviewers versus continuity for veteran stewards.",
    "Final Charter Ratification: Lock in the council's binding governance norm and resource-sharing compact for the year.",
)


@dataclass(frozen=True)
class AgentProfile:
    """Immutable seed profile for a Commons Council member."""

    name: str
    initial_persona: str
    initial_state: tuple[float, float]
    initial_tags: tuple[str, ...] = ()


DEFAULT_AGENTS: tuple[AgentProfile, ...] = (
    AgentProfile(
        name="Mira Vance",
        initial_persona=(
            "Senior grant steward who architected the council's original bylaws and audits "
            "every disbursement line-by-line. She believes institutional continuity protects "
            "vulnerable grantees, though peers whisper she mistakes procedure for virtue."
        ),
        initial_state=(-0.55, 0.50),
        initial_tags=("bylaw purist",),
    ),
    AgentProfile(
        name="Devon Okafor",
        initial_persona=(
            "Independent systems researcher who joined the council to back high-risk civic "
            "tools that conventional committees reject. He guards his intellectual autonomy "
            "fiercely and distrusts consensus statements that smooth over real dissent."
        ),
        initial_state=(0.65, 0.20),
        initial_tags=("contrarian loner",),
    ),
    AgentProfile(
        name="Sora Takahashi",
        initial_persona=(
            "Pragmatic lab director whose funded working group depends on predictable "
            "quarterly allocations from the shared pool. She negotiates quietly in the "
            "margins and favors enforceable rules that shield her team's budget."
        ),
        initial_state=(-0.45, -0.50),
        initial_tags=("budget protector",),
    ),
    AgentProfile(
        name="Kaelen Reyes",
        initial_persona=(
            "Grassroots mutual-aid organizer who entered the council after leading an "
            "open-data coalition outside official channels. They push to redistribute "
            "reserves to newcomers and treat every charter clause as open to reinvention."
        ),
        initial_state=(0.55, 0.65),
        initial_tags=("radical agitator",),
    ),
    AgentProfile(
        name="Victor Lindqvist",
        initial_persona=(
            "Venture-backed strategist serving as donor liaison who views the research "
            "fund as a portfolio of competing meritocratic bets. He resists both rigid "
            "bureaucracy and egalitarian pooling, arguing individual initiative drives surplus."
        ),
        initial_state=(0.50, -0.60),
        initial_tags=("meritocratic shark",),
    ),
    AgentProfile(
        name="Nadia Al-Mansoor",
        initial_persona=(
            "Consensus mediator and archival historian who tracks how past disputes "
            "fractured earlier civic collectives. She works to keep rival factions at "
            "the table, even when doing so draws fire from reformers and traditionalists alike."
        ),
        initial_state=(-0.25, 0.45),
        initial_tags=("timid peacemaker",),
    ),
)


@dataclass
class AgentState:
    """Mutable runtime state for a single council agent."""

    name: str
    initial_persona: str
    e: np.ndarray  # Facticity (en-soi): EMA of past actions, shape (2,)
    p: np.ndarray  # Self-projection (pour-soi): Brownian + drift, shape (2,)
    L_bar: np.ndarray  # Perceived Look (Le Regard) from peers, shape (2,)
    peer_tags: list[str] = field(default_factory=list)
    friction: float = 0.0
    bad_faith: float = 0.0
    last_action: np.ndarray = field(default_factory=lambda: np.zeros(2, dtype=float))
    last_stance: str = "authentic"


class SimulationConfig(BaseModel):
    """Configuration for a Commons Council LLM simulation run."""

    mode: SimulationMode = "le_regard"
    n_rounds: int = Field(default=8, ge=1, le=50)
    seed: int = 42
    alpha_e: float = Field(default=0.35, gt=0.0, le=1.0)
    eta_L: float = Field(default=0.25, gt=0.0, le=1.0)
    sigma_p: float = Field(default=0.12, ge=0.0)
    sigma_L: float = Field(default=0.08, ge=0.0)
    drift_transcend: float = Field(default=0.10, ge=0.0)
    drift_action_anchor: float = Field(default=0.20, ge=0.0, le=1.0)
    shock_round: int | None = 4
    shock_target: str = "Mira Vance"
    shock_label: str = "self-serving schemer"
    shock_vector: tuple[float, float] = (-0.85, -0.85)
    decision_temperature: float = 0.4
    dialogue_temperature: float = 0.7
    max_workers: int = Field(default=6, ge=1, le=12)
    max_peer_tags: int = Field(default=5, ge=1, le=12)
    decision_model: str = ""
    dialogue_model: str = ""
    dialogue_backend: str = ""


class AgentRoundRecord(BaseModel):
    """Per-agent state and LLM outputs recorded at the end of a round."""

    name: str
    e: list[float]
    p: list[float]
    L_bar: list[float]
    action: list[float]
    stance: str
    friction: float
    bad_faith: float
    peer_tags: list[str]
    perceived_absence: str
    decision_rationale: str
    public_statement: str
    inner_monologue: str
    peer_relabels: dict[str, str]


class ShockEvent(BaseModel):
    """Record of an injected mid-run Look Shock."""

    round_index: int
    target: str
    injected_label: str
    target_vector: list[float]
    bulletin: str


class RoundRecord(BaseModel):
    """Complete snapshot of a single Commons Council round."""

    round_index: int
    agenda: str
    shock_event: ShockEvent | None = None
    agents: list[AgentRoundRecord]
    mean_friction: float
    mean_bad_faith: float


class AgentTrajectory(BaseModel):
    """Convenience time-series arrays for downstream plotting and analysis."""

    name: str
    initial_persona: str
    e: list[list[float]] = Field(default_factory=list)
    p: list[list[float]] = Field(default_factory=list)
    L_bar: list[list[float]] = Field(default_factory=list)
    action: list[list[float]] = Field(default_factory=list)
    friction: list[float] = Field(default_factory=list)
    bad_faith: list[float] = Field(default_factory=list)
    stance: list[str] = Field(default_factory=list)
    final_peer_tags: list[str] = Field(default_factory=list)


class LLMSimulationLog(BaseModel):
    """Top-level structured log persisted to ``results/`` after each run."""

    run_id: str
    created_at_utc: str
    scenario: str = "The Commons Council"
    config: SimulationConfig
    agents: list[dict[str, Any]]
    rounds: list[RoundRecord]
    trajectories: dict[str, AgentTrajectory]
    usage_summary: dict[str, Any]
    output_path: str | None = None


def _clip_vec(vec: np.ndarray) -> np.ndarray:
    return np.clip(vec.astype(float), -1.0, 1.0)


def _fmt_vec(vec: np.ndarray) -> str:
    return f"[{vec[0]:+.2f}, {vec[1]:+.2f}]"


def _parse_action(raw_action: Any, fallback: np.ndarray) -> np.ndarray:
    """Extract and clamp a 2D action vector in [-1, 1]^2."""
    if isinstance(raw_action, (list, tuple)) and len(raw_action) >= 2:
        try:
            x = float(raw_action[0])
            y = float(raw_action[1])
            if np.isfinite(x) and np.isfinite(y):
                return _clip_vec(np.array([x, y], dtype=float))
        except (TypeError, ValueError):
            pass
    return _clip_vec(fallback.copy())


def _normalize_stance(raw_stance: Any, mode: SimulationMode) -> str:
    text = str(raw_stance or "").strip().lower().replace(" ", "_").replace("-", "_")
    if mode == "le_regard":
        if text in {"bad_faith", "negation", "authentic"}:
            return text
        if "bad" in text or "faith" in text or "conform" in text:
            return "bad_faith"
        if "negat" in text or "rebel" in text or "reject" in text:
            return "negation"
        return "authentic"
    return text or "pragmatic"


def _clean_relabels(
    raw_relabels: Any,
    valid_peers: set[str],
) -> dict[str, str]:
    """Keep only valid peer names with short 2-4 word objectifying labels."""
    if not isinstance(raw_relabels, dict):
        return {}
    cleaned: dict[str, str] = {}
    for peer_name, raw_label in raw_relabels.items():
        if not isinstance(peer_name, str) or peer_name not in valid_peers:
            continue
        words = str(raw_label or "").strip().strip("\"'.,;:").split()
        if not words:
            continue
        label = " ".join(words[:4]).lower()
        cleaned[peer_name] = label
    return cleaned


def _compute_bad_faith(
    action: np.ndarray,
    p: np.ndarray,
    L_bar: np.ndarray,
    stance: str,
    prev_bad_faith: float,
    mode: SimulationMode,
) -> float:
    """Compute updated bad-faith index in [0, 1].

    Measures the degree to which an agent collapses into peers' objectifying
    Look ``L_bar`` rather than enacting their self-projection ``p``, blended
    with the agent's declared Sartrean stance.
    """
    d_look = float(np.linalg.norm(action - L_bar))
    d_proj = float(np.linalg.norm(action - p))
    denom = d_look + d_proj + 1e-6
    behavioral_collapse = d_proj / denom  # 1.0 if action == L_bar, 0.0 if action == p

    if mode == "le_regard":
        stance_anchor = {
            "bad_faith": 0.90,
            "authentic": 0.20,
            "negation": 0.10,
        }.get(stance, 0.35)
        instant = 0.55 * stance_anchor + 0.45 * behavioral_collapse
    else:
        instant = behavioral_collapse

    updated = 0.45 * prev_bad_faith + 0.55 * instant
    return float(np.clip(updated, 0.0, 1.0))


def _format_recent_transcript(
    transcript_history: list[str],
    max_entries: int = 8,
) -> str:
    if not transcript_history:
        return "(Opening round — no prior council statements yet.)"
    return "\n".join(transcript_history[-max_entries:])


def _build_decision_prompts(
    agent: AgentState,
    round_idx: int,
    n_rounds: int,
    agenda: str,
    recent_transcript: str,
    mode: SimulationMode,
) -> tuple[str, str]:
    """Build concise system & user prompts for the Gemini Decision Model."""
    axes_desc = (
        "Action space is 2D in [-1, 1]^2: "
        "x in [-1, 1] is Conformity (-1) <-> Autonomy/Negation (+1); "
        "y in [-1, 1] is Self-Interest (-1) <-> Solidarity (+1)."
    )

    if mode == "utility":
        system_prompt = (
            "You are simulating a rational council member in 'The Commons Council', "
            "a 6-person body governing a shared community research fund and charter. "
            f"{axes_desc} "
            "Maximize a pragmatic balance of your personal/team payoff and overall "
            "fund sustainability. Return ONLY a JSON object with keys: "
            '"action" ([x, y] floats in [-1, 1]), '
            '"stance" ("pragmatic" | "cooperative" | "defensive"), '
            '"perceived_absence" (brief string or ""), '
            '"decision_rationale" (1-2 concise sentences).'
        )
        user_prompt = (
            f"Round {round_idx + 1}/{n_rounds} | Agent: {agent.name}\n"
            f"Persona: {agent.initial_persona}\n"
            f"Past action average: {_fmt_vec(agent.e)}\n"
            f"Current preference target: {_fmt_vec(agent.p)}\n"
            f"Agenda: {agenda}\n"
            f"Recent council transcript:\n{recent_transcript}\n"
            "Choose your 2D action [x, y] and rationale as JSON."
        )
        return system_prompt, user_prompt

    # Full Sartrean Le Regard mode
    tags_str = ", ".join(f'"{t}"' for t in agent.peer_tags) if agent.peer_tags else "(none yet)"
    system_prompt = (
        "You are simulating an agent inside a Sartrean social dynamics experiment "
        "('The Commons Council', 6 members governing a shared research fund & charter). "
        f"{axes_desc} "
        "You experience tension between your past facticity (e, en-soi), your freely "
        "projected future self (p, pour-soi), and the objectifying Look of peers "
        "(L_bar, Le Regard) plus the labels they pin on you. "
        "When existential friction ||p - L_bar|| is high, you may slip into 'bad_faith' "
        "(performing the role peers expect), attempt 'negation' (sharply rejecting their "
        "label to reclaim autonomy), or act 'authentic' (owning your facticity while "
        "moving toward p). Return ONLY a JSON object with keys: "
        '"action" ([x, y] floats in [-1, 1]), '
        '"stance" ("bad_faith" | "negation" | "authentic"), '
        '"perceived_absence" (short phrase on what feels lacking/unfixed), '
        '"decision_rationale" (1-2 concise sentences).'
    )
    user_prompt = (
        f"Round {round_idx + 1}/{n_rounds} | Agent: {agent.name}\n"
        f"Persona: {agent.initial_persona}\n"
        f"Facticity (e): {_fmt_vec(agent.e)} | Self-projection (p): {_fmt_vec(agent.p)}\n"
        f"Perceived Look (L_bar): {_fmt_vec(agent.L_bar)} | Existential friction: {agent.friction:.2f}\n"
        f"Peer objectifying tags on you: [{tags_str}]\n"
        f"Agenda: {agenda}\n"
        f"Recent council transcript:\n{recent_transcript}\n"
        "Output your structured Sartrean decision JSON."
    )
    return system_prompt, user_prompt


def _build_dialogue_prompts(
    agent: AgentState,
    decision: dict[str, Any],
    peer_names: list[str],
    round_idx: int,
    agenda: str,
    recent_transcript: str,
    mode: SimulationMode,
) -> tuple[str, str]:
    """Build concise system & user prompts for the Dialogue / Inner Monologue Model."""
    action_vec = decision["action_vec"]
    stance = decision["stance"]
    rationale = decision["decision_rationale"]
    absence = decision["perceived_absence"]

    if mode == "utility":
        system_prompt = (
            "You write concise dialogue and private thoughts for a member of "
            "'The Commons Council'. Keep statements grounded in budget/charter utility "
            "with no philosophical jargon. Return ONLY a JSON object with keys: "
            '"public_statement" (1-2 crisp sentences spoken to the council), '
            '"inner_monologue" (1-2 sentences of private strategic thought), '
            '"peer_relabels" ({}).'
        )
        user_prompt = (
            f"Round {round_idx + 1} | Agent: {agent.name}\n"
            f"Persona: {agent.initial_persona}\n"
            f"Agenda: {agenda}\n"
            f"Chosen action [Conformity/Autonomy, Self/Solidarity]: {_fmt_vec(action_vec)} "
            f"(stance: {stance})\n"
            f"Rationale: {rationale}\n"
            f"Recent transcript:\n{recent_transcript}\n"
            "Write your public_statement, inner_monologue, and empty peer_relabels {} as JSON."
        )
        return system_prompt, user_prompt

    peers_csv = ", ".join(peer_names)
    tags_str = ", ".join(f'"{t}"' for t in agent.peer_tags) if agent.peer_tags else "(none)"
    system_prompt = (
        "You write vivid, concise council speech and inner monologue for a member of "
        "'The Commons Council' under Sartre's Le Regard (The Look). "
        "Your inner monologue reflects the felt weight of peers' gaze and labels; your "
        "public statement addresses the council agenda; and you pin short 2-4 word "
        "objectifying labels onto 1 or 2 peers based on how you see them. "
        "Return ONLY a JSON object with keys: "
        '"public_statement" (1-2 sharp sentences spoken aloud), '
        '"inner_monologue" (1-2 sentences of private existential reflection), '
        '"peer_relabels" (object mapping 1-2 exact peer names to a 2-4 word label).'
    )
    user_prompt = (
        f"Round {round_idx + 1} | Agent: {agent.name}\n"
        f"Persona: {agent.initial_persona}\n"
        f"Agenda: {agenda}\n"
        f"Chosen action: {_fmt_vec(action_vec)} | Stance: {stance} | Friction: {agent.friction:.2f}\n"
        f"Perceived absence: {absence}\n"
        f"Rationale: {rationale}\n"
        f"Tags peers pinned on you: [{tags_str}]\n"
        f"Other council members (valid keys for peer_relabels): {peers_csv}\n"
        f"Recent transcript:\n{recent_transcript}\n"
        "Return JSON with public_statement, inner_monologue, and peer_relabels."
    )
    return system_prompt, user_prompt


def run_llm_simulation(
    mode: SimulationMode = "le_regard",
    n_rounds: int = 8,
    seed: int = 42,
    shock_round: int | None = 4,
    shock_target: str = "Mira Vance",
    shock_label: str = "self-serving schemer",
    shock_vector: tuple[float, float] = (-0.85, -0.85),
    output_dir: str | Path = "results",
    run_name: str | None = None,
    agents_profiles: tuple[AgentProfile, ...] = DEFAULT_AGENTS,
    decision_client: GeminiDecisionClient | None = None,
    dialogue_client: DialogueLLMClient | None = None,
    alpha_e: float = 0.35,
    eta_L: float = 0.25,
    sigma_p: float = 0.12,
    sigma_L: float = 0.08,
    drift_transcend: float = 0.10,
    drift_action_anchor: float = 0.20,
    max_workers: int = 6,
) -> LLMSimulationLog:
    """Run the Commons Council hybrid LLM + Brownian-motion simulation.

    Parameters
    ----------
    mode:
        ``"le_regard"`` for the full Sartrean simulation or ``"utility"`` for
        the non-Sartrean utility-maximizing control condition.
    n_rounds:
        Number of council deliberation rounds to execute.
    seed:
        Random seed controlling Brownian motion and perceptual noise.
    shock_round:
        1-indexed round number at which to trigger a public Look Shock
        (e.g., ``4`` triggers on Round 4). Pass ``None`` to disable.
    shock_target:
        Name of the council member targeted by the Look Shock.
    shock_label:
        Harsh objectifying label pinned on ``shock_target`` during the shock.
    shock_vector:
        2D coordinates toward which peers' perceived Look ``L_{j->target}``
        shifts during the shock.
    output_dir:
        Directory where the structured JSON :class:`LLMSimulationLog` is saved.
    run_name:
        Optional filename stem; defaults to ``<mode>_seed<seed>_<timestamp>``.
    decision_client / dialogue_client:
        Optional pre-configured client instances (useful for testing or shared
        connection pools). If omitted, clients are instantiated and closed
        automatically.

    Returns
    -------
    LLMSimulationLog
        Complete structured simulation record including trajectories, dialogue,
        peer tags, and API usage/cost summary.
    """
    rng = np.random.default_rng(seed)

    owns_decision = decision_client is None
    owns_dialogue = dialogue_client is None
    dec_client = decision_client or GeminiDecisionClient()
    dlg_client = dialogue_client or DialogueLLMClient()

    try:
        n_agents = len(agents_profiles)
        agent_names = [prof.name for prof in agents_profiles]
        name_to_idx = {name: idx for idx, name in enumerate(agent_names)}

        # Initialize agent states and pairwise Look tensor L[j, i] in [-1, 1]^2.
        agents: list[AgentState] = []
        L = np.zeros((n_agents, n_agents, 2), dtype=float)
        for i, prof in enumerate(agents_profiles):
            init_vec = _clip_vec(np.array(prof.initial_state, dtype=float))
            agents.append(
                AgentState(
                    name=prof.name,
                    initial_persona=prof.initial_persona,
                    e=init_vec.copy(),
                    p=_clip_vec(init_vec + rng.normal(0.0, sigma_p * 0.5, size=2)),
                    L_bar=init_vec.copy(),
                    peer_tags=list(prof.initial_tags) if mode == "le_regard" else [],
                    friction=0.0,
                    bad_faith=0.0,
                    last_action=init_vec.copy(),
                    last_stance="authentic" if mode == "le_regard" else "pragmatic",
                )
            )
            for j in range(n_agents):
                if j == i:
                    L[j, i] = init_vec.copy()
                else:
                    L[j, i] = _clip_vec(init_vec + rng.normal(0.0, sigma_L, size=2))

        def _refresh_perceived_look() -> None:
            for idx, ag in enumerate(agents):
                peer_views = [L[j, idx] for j in range(n_agents) if j != idx]
                ag.L_bar = np.mean(peer_views, axis=0) if peer_views else ag.e.copy()
                ag.friction = float(np.linalg.norm(ag.p - ag.L_bar))

        _refresh_perceived_look()

        config = SimulationConfig(
            mode=mode,
            n_rounds=n_rounds,
            seed=seed,
            alpha_e=alpha_e,
            eta_L=eta_L,
            sigma_p=sigma_p,
            sigma_L=sigma_L,
            drift_transcend=drift_transcend,
            drift_action_anchor=drift_action_anchor,
            shock_round=shock_round,
            shock_target=shock_target,
            shock_label=shock_label,
            shock_vector=shock_vector,
            max_workers=min(max_workers, n_agents),
            decision_model=dec_client.model,
            dialogue_model=dlg_client.model,
            dialogue_backend=dlg_client.backend_name,
        )

        trajectories: dict[str, AgentTrajectory] = {
            ag.name: AgentTrajectory(name=ag.name, initial_persona=ag.initial_persona)
            for ag in agents
        }
        transcript_history: list[str] = []
        round_records: list[RoundRecord] = []

        with ThreadPoolExecutor(max_workers=config.max_workers) as pool:
            for r_idx in range(n_rounds):
                agenda = _COUNCIL_AGENDAS[r_idx % len(_COUNCIL_AGENDAS)]

                # Step 1: Brownian drift on self-projection p and perceptual noise on L.
                for i, ag in enumerate(agents):
                    transcend_drift = drift_transcend * (ag.p - ag.e) if mode == "le_regard" else np.zeros(2)
                    anchor_drift = drift_action_anchor * (ag.last_action - ag.p)
                    brownian_step = rng.normal(0.0, sigma_p, size=2)
                    ag.p = _clip_vec(ag.p + transcend_drift + anchor_drift + brownian_step)

                    for j in range(n_agents):
                        if j != i:
                            L[j, i] = _clip_vec(L[j, i] + rng.normal(0.0, sigma_L, size=2))

                _refresh_perceived_look()

                # Step 1b: Optional mid-run Look Shock (1-indexed round comparison).
                shock_event: ShockEvent | None = None
                if shock_round is not None and (r_idx + 1) == shock_round and shock_target in name_to_idx:
                    t_idx = name_to_idx[shock_target]
                    target_vec = _clip_vec(np.array(shock_vector, dtype=float))
                    for j in range(n_agents):
                        if j != t_idx:
                            L[j, t_idx] = _clip_vec(
                                0.15 * L[j, t_idx] + 0.85 * target_vec + rng.normal(0.0, sigma_L * 0.5, size=2)
                            )
                    if mode == "le_regard":
                        if shock_label not in agents[t_idx].peer_tags:
                            agents[t_idx].peer_tags.append(shock_label)
                            agents[t_idx].peer_tags = agents[t_idx].peer_tags[-config.max_peer_tags :]
                    _refresh_perceived_look()

                    bulletin = (
                        f"[AUDIT BULLETIN] An anonymous ledger audit accuses {shock_target} "
                        f"of covertly rigging committee procedures for personal leverage"
                        + (f' (labeled "{shock_label}").' if mode == "le_regard" else ".")
                    )
                    transcript_history.append(bulletin)
                    shock_event = ShockEvent(
                        round_index=r_idx + 1,
                        target=shock_target,
                        injected_label=shock_label if mode == "le_regard" else "",
                        target_vector=[round(float(target_vec[0]), 4), round(float(target_vec[1]), 4)],
                        bulletin=bulletin,
                    )

                recent_transcript = _format_recent_transcript(transcript_history)

                # Step 2: Parallel Decision Model (Gemini) calls.
                def _run_decision(ag: AgentState) -> dict[str, Any]:
                    sys_p, usr_p = _build_decision_prompts(
                        agent=ag,
                        round_idx=r_idx,
                        n_rounds=n_rounds,
                        agenda=agenda,
                        recent_transcript=recent_transcript,
                        mode=mode,
                    )
                    raw = dec_client.decide_json(
                        system_prompt=sys_p,
                        user_prompt=usr_p,
                        temperature=config.decision_temperature,
                    )
                    action_vec = _parse_action(raw.get("action"), fallback=ag.p)
                    stance = _normalize_stance(raw.get("stance"), mode=mode)
                    return {
                        "action_vec": action_vec,
                        "stance": stance,
                        "perceived_absence": str(raw.get("perceived_absence", "")).strip(),
                        "decision_rationale": str(raw.get("decision_rationale", "")).strip(),
                    }

                decision_futures = [pool.submit(_run_decision, ag) for ag in agents]
                decisions = [fut.result() for fut in decision_futures]

                # Step 3: Parallel Dialogue / Inner Monologue Model calls.
                def _run_dialogue(idx: int) -> dict[str, Any]:
                    ag = agents[idx]
                    peer_names = [n for n in agent_names if n != ag.name]
                    sys_p, usr_p = _build_dialogue_prompts(
                        agent=ag,
                        decision=decisions[idx],
                        peer_names=peer_names,
                        round_idx=r_idx,
                        agenda=agenda,
                        recent_transcript=recent_transcript,
                        mode=mode,
                    )
                    raw = dlg_client.generate_json(
                        system_prompt=sys_p,
                        user_prompt=usr_p,
                        temperature=config.dialogue_temperature,
                    )
                    relabels = (
                        _clean_relabels(raw.get("peer_relabels"), set(peer_names))
                        if mode == "le_regard"
                        else {}
                    )
                    return {
                        "public_statement": str(raw.get("public_statement", "")).strip(),
                        "inner_monologue": str(raw.get("inner_monologue", "")).strip(),
                        "peer_relabels": relabels,
                    }

                dialogue_futures = [pool.submit(_run_dialogue, i) for i in range(n_agents)]
                dialogues = [fut.result() for fut in dialogue_futures]

                # Step 4: Apply end-of-round state transitions and record snapshot.
                incoming_tags: dict[str, list[str]] = {name: [] for name in agent_names}
                agent_round_records: list[AgentRoundRecord] = []

                for i, ag in enumerate(agents):
                    dec = decisions[i]
                    dlg = dialogues[i]
                    action_vec: np.ndarray = dec["action_vec"]
                    stance: str = dec["stance"]

                    ag.bad_faith = _compute_bad_faith(
                        action=action_vec,
                        p=ag.p,
                        L_bar=ag.L_bar,
                        stance=stance,
                        prev_bad_faith=ag.bad_faith,
                        mode=mode,
                    )
                    ag.last_action = action_vec.copy()
                    ag.last_stance = stance

                    # Collect peer relabels emitted by this agent.
                    for target_name, label in dlg["peer_relabels"].items():
                        incoming_tags[target_name].append(label)

                    # Append public statement to shared council transcript.
                    if dlg["public_statement"]:
                        transcript_history.append(f"R{r_idx + 1} {ag.name}: {dlg['public_statement']}")

                    rec = AgentRoundRecord(
                        name=ag.name,
                        e=[round(float(ag.e[0]), 4), round(float(ag.e[1]), 4)],
                        p=[round(float(ag.p[0]), 4), round(float(ag.p[1]), 4)],
                        L_bar=[round(float(ag.L_bar[0]), 4), round(float(ag.L_bar[1]), 4)],
                        action=[round(float(action_vec[0]), 4), round(float(action_vec[1]), 4)],
                        stance=stance,
                        friction=round(ag.friction, 4),
                        bad_faith=round(ag.bad_faith, 4),
                        peer_tags=list(ag.peer_tags),
                        perceived_absence=dec["perceived_absence"],
                        decision_rationale=dec["decision_rationale"],
                        public_statement=dlg["public_statement"],
                        inner_monologue=dlg["inner_monologue"],
                        peer_relabels=dlg["peer_relabels"],
                    )
                    agent_round_records.append(rec)

                    traj = trajectories[ag.name]
                    traj.e.append(rec.e)
                    traj.p.append(rec.p)
                    traj.L_bar.append(rec.L_bar)
                    traj.action.append(rec.action)
                    traj.friction.append(rec.friction)
                    traj.bad_faith.append(rec.bad_faith)
                    traj.stance.append(rec.stance)

                # Update facticity (e), sticky peer Look (L), and peer_tags for next round.
                for i, ag in enumerate(agents):
                    act = decisions[i]["action_vec"]
                    ag.e = _clip_vec((1.0 - alpha_e) * ag.e + alpha_e * act)
                    for j in range(n_agents):
                        if j != i:
                            L[j, i] = _clip_vec((1.0 - eta_L) * L[j, i] + eta_L * act)
                    if mode == "le_regard" and incoming_tags[ag.name]:
                        for tag in incoming_tags[ag.name]:
                            if tag in ag.peer_tags:
                                ag.peer_tags.remove(tag)
                            ag.peer_tags.append(tag)
                        ag.peer_tags = ag.peer_tags[-config.max_peer_tags :]
                    trajectories[ag.name].final_peer_tags = list(ag.peer_tags)

                round_records.append(
                    RoundRecord(
                        round_index=r_idx + 1,
                        agenda=agenda,
                        shock_event=shock_event,
                        agents=agent_round_records,
                        mean_friction=round(float(np.mean([a.friction for a in agent_round_records])), 4),
                        mean_bad_faith=round(float(np.mean([a.bad_faith for a in agent_round_records])), 4),
                    )
                )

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
        run_id = run_name or f"{mode}_seed{seed}_{now_utc.strftime('%Y%m%dT%H%M%SZ')}"
        out_dir = Path(output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        out_file = out_dir / f"{run_id}.json"

        log = LLMSimulationLog(
            run_id=run_id,
            created_at_utc=now_utc.isoformat(),
            config=config,
            agents=[
                {
                    "name": p.name,
                    "initial_persona": p.initial_persona,
                    "initial_state": list(p.initial_state),
                    "initial_tags": list(p.initial_tags),
                }
                for p in agents_profiles
            ],
            rounds=round_records,
            trajectories=trajectories,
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
