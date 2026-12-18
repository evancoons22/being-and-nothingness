"""Quantitative SDE engine for Sartre's *Le Regard* (The Look) in multi-agent systems.

Models N agents moving in a continuous 2D identity/behavioral space [-1, 1]^2:
  - Axis 0 (x): Conformity (-1) <-> Autonomy / Negation (+1)
  - Axis 1 (y): Self-Interest (-1) <-> Solidarity (+1)

Discretized 4-state roles (quadrants):
  - 0: "Conformist"  (x < 0,  y >= 0)
  - 1: "Opportunist" (x < 0,  y < 0)
  - 2: "Visionary"   (x >= 0, y >= 0)
  - 3: "Iconoclast"  (x >= 0, y < 0)

Compares two dynamical regimes integrated via Euler-Maruyama:
  1. "utility": Pure utility maximization + Brownian exploration. Agents converge
     to an ergodic interior Nash equilibrium around moderate solidarity and mix
     freely across quadrants without artificial stratification.
  2. "le_regard": Full Sartrean dynamics coupling facticity (en-soi),
     self-projection (pour-soi), peer objectification (Le Regard), existential
     friction, non-Markovian Bad Faith (mauvaise foi), and stochastic Negation
     bursts.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Literal

import numpy as np

ROLE_NAMES: tuple[str, str, str, str] = (
    "Conformist",
    "Opportunist",
    "Visionary",
    "Iconoclast",
)

N_ROLES: int = 4

ShockKind = Literal["none", "look_stigma", "payoff_shift", "state_impulse"]
RegimeKind = Literal["utility", "le_regard"]


def classify_roles(coords: np.ndarray) -> np.ndarray:
    """Map 2D coordinates in [-1, 1]^2 to discretized 4-state role indices.

    Quadrant mapping:
      - 0 ("Conformist"):  x < 0,  y >= 0
      - 1 ("Opportunist"): x < 0,  y < 0
      - 2 ("Visionary"):   x >= 0, y >= 0
      - 3 ("Iconoclast"):  x >= 0, y < 0

    Args:
        coords: Array of shape (..., 2).

    Returns:
        Integer array of shape (...) with values in {0, 1, 2, 3}.
    """
    arr = np.asarray(coords)
    if arr.shape[-1] != 2:
        raise ValueError(f"Expected last dimension of size 2, got shape {arr.shape}.")
    x = arr[..., 0]
    y = arr[..., 1]
    return (2 * (x >= 0.0).astype(np.int64) + (y < 0.0).astype(np.int64))


@dataclass(frozen=True)
class ShockConfig:
    """Configuration for an exogenous intervention or social shock.

    Attributes:
        kind: Type of shock:
            - "none": No shock applied.
            - "look_stigma": Peers abruptly pin a strong stereotype/stigma label
              (`vector`) onto `target_agents` during [start_step, end_step], then
              external forcing ceases so hysteresis can be measured.
            - "payoff_shift": Shifts the utility optimum of `target_agents` by
              `strength * vector` during [start_step, end_step].
            - "state_impulse": Applies a direct drift impulse toward `vector` on
              `target_agents`' actions and self-projections during
              [start_step, end_step].
        start_step: Inclusive simulation step when shock begins.
        end_step: Inclusive simulation step when shock ends.
        target_agents: Indices of agents targeted by the shock.
        vector: 2D target/direction vector in [-1, 1]^2.
        strength: Non-negative magnitude of the shock.
    """

    kind: ShockKind = "none"
    start_step: int = 0
    end_step: int = 0
    target_agents: tuple[int, ...] = ()
    vector: tuple[float, float] = (0.85, -0.85)
    strength: float = 0.8


@dataclass(frozen=True)
class SimulationConfig:
    """Hyperparameters for the multi-agent Sartrean SDE simulation.

    Attributes:
        n_agents: Number of agents N.
        n_steps: Number of discrete time steps T.
        dt: Euler-Maruyama time step size.
        regime: "utility" (pure payoff + noise) or "le_regard" (full Sartrean).
        seed: Random seed for reproducibility.
        target_anchor: Interior moderate-solidarity utility anchor in [-1, 1]^2.
        anchor_weight: Attraction strength toward `target_anchor`.
        coord_weight: Social coordination weight toward group mean action.
        public_goods_bonus: Linear public-goods payoff weight on group solidarity.
        utility_weight: Scaling on utility gradient in action drift.
        alpha_e: Facticity (en-soi) EMA adaptation rate toward actions.
        sigma_p: Brownian volatility of self-projection (pour-soi).
        negation_drift: Gentle drift of pour-soi away from stale facticity when
            authentic.
        bad_faith_collapse_rate: Pull collapsing pour-soi onto perceived Look
            under Bad Faith.
        self_fidelity_weight: Weight pulling action toward self-projection.
        alpha_L: Slow inertia rate of peer Look L_{j->i} toward action a_i.
        sigma_L: Perceptual Brownian noise on peer Look.
        stereotype_amp: Confirmation-bias / quadrant polarization strength on
            peer Look labels.
        stereotype_scale: Asymptotic magnitude of quadrant stereotypes.
        gaze_salience_beta: Softmax inverse temperature for gaze salience weights.
        look_weight: Conformity pressure of perceived Look on action choice
            (ignored / set to 0 in "utility" regime).
        bad_faith_rate: Accumulation rate of Bad Faith under high friction
            (ignored / set to 0 in "utility" regime).
        bad_faith_decay: Recovery rate of Bad Faith when gaze is weak.
        friction_threshold: Friction level above which Bad Faith accumulates.
        negation_prob: Base per-unit-time hazard rate of Negation bursts.
        negation_impulse: Step impulse magnitude pushing action and pour-soi away
            from perceived Look during a Negation burst.
        negation_bad_faith_drop: Sharp drop in Bad Faith upon Negation.
        action_rate: Euler-Maruyama relaxation speed for actions.
        sigma_a: Brownian exploration volatility on actions.
        init_spread: Standard deviation of initial agent positions around origin.
        shock: Exogenous shock configuration.
    """

    n_agents: int = 12
    n_steps: int = 500
    dt: float = 0.1
    regime: RegimeKind = "le_regard"
    seed: int = 42

    # Utility / payoff geometry
    target_anchor: tuple[float, float] = (0.0, 0.2)
    anchor_weight: float = 1.0
    coord_weight: float = 0.55
    public_goods_bonus: float = 0.25
    utility_weight: float = 1.0

    # Facticity (en-soi)
    alpha_e: float = 0.18

    # Self-projection (pour-soi)
    sigma_p: float = 0.35
    negation_drift: float = 0.15
    bad_faith_collapse_rate: float = 1.8
    self_fidelity_weight: float = 0.65

    # The Look (Le Regard)
    alpha_L: float = 0.08
    sigma_L: float = 0.14
    stereotype_amp: float = 0.42
    stereotype_scale: float = 0.78
    gaze_salience_beta: float = 2.2
    look_weight: float = 1.8

    # Bad Faith & Negation
    bad_faith_rate: float = 0.55
    bad_faith_decay: float = 0.05
    friction_threshold: float = 0.22
    negation_prob: float = 0.045
    negation_impulse: float = 0.85
    negation_bad_faith_drop: float = 0.60

    # Action dynamics
    action_rate: float = 2.4
    sigma_a: float = 0.50
    init_spread: float = 0.20

    # Exogenous shock
    shock: ShockConfig = field(default_factory=ShockConfig)


@dataclass
class SimulationResult:
    """Full trajectory output of a multi-agent SDE simulation.

    All trajectory arrays have leading dimension T = config.n_steps and
    agent dimension N = config.n_agents.
    """

    config: SimulationConfig
    a: np.ndarray  # (T, N, 2) actions
    e: np.ndarray  # (T, N, 2) facticity (en-soi)
    p: np.ndarray  # (T, N, 2) self-projection (pour-soi)
    L_bar: np.ndarray  # (T, N, 2) perceived Look
    L: np.ndarray  # (T, N, N, 2) peer Look tensor L[t, j, i, :]
    friction: np.ndarray  # (T, N) existential friction ||p_i - L_bar_i||_2
    bad_faith: np.ndarray  # (T, N) bad faith state in [0, 1]
    negation: np.ndarray  # (T, N) bool negation event indicators
    roles: np.ndarray  # (T, N) int role indices in {0, 1, 2, 3}
    utilities: np.ndarray  # (T, N) instantaneous utility payoffs


def _compute_utility_and_grad(
    a: np.ndarray,
    anchors: np.ndarray,
    anchor_weight: float,
    coord_weight: float,
    public_goods_bonus: float,
) -> tuple[np.ndarray, np.ndarray]:
    """Compute smooth 2D social-coordination + public-goods payoffs and gradients.

    Payoff for agent i:
        U_i(a) = -0.5 * anchor_weight * ||a_i - a_i*||^2
                 -0.5 * coord_weight  * ||a_i - mean(a)||^2
                 + public_goods_bonus * mean(a)_y

    Under pure utility maximization + Brownian noise, agents fluctuate around
    an ergodic interior equilibrium near `anchors` with free mixing.
    """
    n_agents = a.shape[0]
    group_mean = np.mean(a, axis=0)  # (2,)

    diff_anchor = a - anchors  # (N, 2)
    diff_mean = a - group_mean  # (N, 2)

    utilities = (
        -0.5 * anchor_weight * np.sum(diff_anchor * diff_anchor, axis=-1)
        - 0.5 * coord_weight * np.sum(diff_mean * diff_mean, axis=-1)
        + public_goods_bonus * group_mean[1]
    )

    grad = (
        -anchor_weight * diff_anchor
        - coord_weight * ((n_agents - 1.0) / n_agents) * diff_mean
    )
    grad[:, 1] += public_goods_bonus / n_agents
    return utilities, grad


def _compute_perceived_look(
    L: np.ndarray,
    gaze_salience_beta: float,
    off_diag_mask: np.ndarray,
) -> np.ndarray:
    """Aggregate peer Looks L[j, i, :] into perceived Look L_bar[i, :].

    Gaze salience weights w_{ji} give higher weight to peers j whose label
    L_{j->i} is more extreme (higher L2 norm) and who are more socially central
    (higher mean outgoing/incoming visibility).
    """
    n_agents = L.shape[0]
    if n_agents <= 1:
        return np.zeros((n_agents, 2), dtype=np.float64)

    # Norms of peer labels: shape (N, N) where entry (j, i) is ||L_{j->i}||_2
    label_norms = np.linalg.norm(L, axis=-1)

    # Social centrality of peer j: mean norm of labels others hold of j
    centrality = np.sum(label_norms * off_diag_mask, axis=0) / max(n_agents - 1, 1)

    # Salience score for peer j gazing at i: shape (N, N)
    scores = gaze_salience_beta * (label_norms + 0.35 * centrality[:, None])
    scores = np.where(off_diag_mask, scores, -np.inf)

    # Numerically stable softmax over peers j for each target i
    max_scores = np.max(scores, axis=0, keepdims=True)
    exp_scores = np.where(off_diag_mask, np.exp(scores - max_scores), 0.0)
    weights = exp_scores / np.sum(exp_scores, axis=0, keepdims=True)  # (N, N)

    # Weighted sum over j: L_bar[i, d] = sum_j weights[j, i] * L[j, i, d]
    L_bar = np.einsum("ji,jid->id", weights, L)
    return L_bar


def run_simulation(config: SimulationConfig) -> SimulationResult:
    """Run a single multi-agent Sartrean SDE trajectory via Euler-Maruyama.

    Args:
        config: SimulationConfig specifying regime, dynamics, and optional shock.

    Returns:
        SimulationResult containing full time series for all state variables.
    """
    if config.n_agents < 2:
        raise ValueError("n_agents must be at least 2.")
    if config.n_steps < 2:
        raise ValueError("n_steps must be at least 2.")
    if config.dt <= 0.0:
        raise ValueError("dt must be positive.")

    rng = np.random.default_rng(config.seed)
    T = config.n_steps
    N = config.n_agents
    dt = config.dt
    sqrt_dt = float(np.sqrt(dt))

    is_le_regard = config.regime == "le_regard"
    eff_look_weight = config.look_weight if is_le_regard else 0.0
    eff_bad_faith_rate = config.bad_faith_rate if is_le_regard else 0.0

    # Pre-allocate trajectory arrays
    a_hist = np.zeros((T, N, 2), dtype=np.float64)
    e_hist = np.zeros((T, N, 2), dtype=np.float64)
    p_hist = np.zeros((T, N, 2), dtype=np.float64)
    L_bar_hist = np.zeros((T, N, 2), dtype=np.float64)
    L_hist = np.zeros((T, N, N, 2), dtype=np.float64)
    friction_hist = np.zeros((T, N), dtype=np.float64)
    bad_faith_hist = np.zeros((T, N), dtype=np.float64)
    negation_hist = np.zeros((T, N), dtype=bool)
    roles_hist = np.zeros((T, N), dtype=np.int64)
    utilities_hist = np.zeros((T, N), dtype=np.float64)

    off_diag_mask = ~np.eye(N, dtype=bool)
    base_anchor = np.array(config.target_anchor, dtype=np.float64)

    # Validate shock target indices
    valid_targets = np.array(
        [idx for idx in config.shock.target_agents if 0 <= idx < N],
        dtype=np.int64,
    )
    shock_vec = np.array(config.shock.vector, dtype=np.float64)

    # Initialize states symmetrically around the origin
    a = np.clip(rng.normal(0.0, config.init_spread, size=(N, 2)), -1.0, 1.0)
    e = a.copy()
    p = np.clip(a + rng.normal(0.0, 0.12, size=(N, 2)), -1.0, 1.0)
    L = np.broadcast_to(a[None, :, :], (N, N, 2)).copy()
    L += rng.normal(0.0, 0.12, size=(N, N, 2))
    L = np.clip(L, -1.0, 1.0)
    L[~off_diag_mask] = 0.0

    bad_faith = np.full(N, 0.05 if is_le_regard else 0.0, dtype=np.float64)

    # Record initial state t = 0
    L_bar = _compute_perceived_look(L, config.gaze_salience_beta, off_diag_mask)
    friction = np.linalg.norm(p - L_bar, axis=-1)
    anchors = np.broadcast_to(base_anchor, (N, 2)).copy()
    utilities, _ = _compute_utility_and_grad(
        a,
        anchors,
        config.anchor_weight,
        config.coord_weight,
        config.public_goods_bonus,
    )

    a_hist[0] = a
    e_hist[0] = e
    p_hist[0] = p
    L_bar_hist[0] = L_bar
    L_hist[0] = L
    friction_hist[0] = friction
    bad_faith_hist[0] = bad_faith
    negation_hist[0] = False
    roles_hist[0] = classify_roles(a)
    utilities_hist[0] = utilities

    # Main Euler-Maruyama integration loop
    for t in range(1, T):
        shock_active = (
            config.shock.kind != "none"
            and valid_targets.size > 0
            and config.shock.start_step <= t <= config.shock.end_step
        )

        # 1. Compute anchors (with optional payoff_shift shock)
        anchors = np.broadcast_to(base_anchor, (N, 2)).copy()
        if shock_active and config.shock.kind == "payoff_shift":
            anchors[valid_targets] = np.clip(
                anchors[valid_targets] + config.shock.strength * shock_vec,
                -1.0,
                1.0,
            )

        # 2. Utility gradient at current actions
        _, grad_u = _compute_utility_and_grad(
            a,
            anchors,
            config.anchor_weight,
            config.coord_weight,
            config.public_goods_bonus,
        )

        # 3. Update peer Look tensor L_{j->i}
        # Slow observation tracking + quadrant stereotyping/confirmation bias + noise
        obs_drift = config.alpha_L * (a[None, :, :] - L)
        stereo_target = config.stereotype_scale * np.tanh(3.0 * L)
        stereo_drift = config.stereotype_amp * (stereo_target - L)
        dW_L = rng.normal(0.0, 1.0, size=(N, N, 2))
        L = L + (obs_drift + stereo_drift) * dt + config.sigma_L * sqrt_dt * dW_L

        # Apply look_stigma shock: peers pin stigma label onto target agents
        if shock_active and config.shock.kind == "look_stigma":
            stigma_pull = 5.0 * config.shock.strength * (
                shock_vec[None, None, :] - L[:, valid_targets, :]
            )
            L[:, valid_targets, :] += stigma_pull * dt

        L = np.clip(L, -1.0, 1.0)
        L[~off_diag_mask] = 0.0

        # 4. Aggregate perceived Look and existential friction
        L_bar = _compute_perceived_look(L, config.gaze_salience_beta, off_diag_mask)
        friction = np.linalg.norm(p - L_bar, axis=-1)

        # 5. Update non-Markovian Bad Faith state & sample Negation bursts
        negation_events = np.zeros(N, dtype=bool)
        if is_le_regard:
            look_intensity = np.linalg.norm(L_bar, axis=-1) / np.sqrt(2.0)
            excess_friction = np.maximum(0.0, friction - config.friction_threshold)

            # Accumulation under sustained friction + self-reinforcing lock under strong gaze
            bf_gain = (
                eff_bad_faith_rate
                * (excess_friction + 0.40 * look_intensity * bad_faith)
                * (1.0 - bad_faith)
            )
            # Slow recovery only when The Look is weak
            bf_loss = config.bad_faith_decay * (1.0 - look_intensity) * bad_faith
            bad_faith = np.clip(bad_faith + (bf_gain - bf_loss) * dt, 0.0, 1.0)

            # Stochastic Negation bursts: probability rises with friction, suppressed slightly by deep bad faith
            neg_rate = (
                config.negation_prob
                * (0.5 + 1.5 * friction)
                * (1.0 - 0.55 * bad_faith)
            )
            neg_p = np.clip(neg_rate * dt, 0.0, 1.0)
            negation_events = rng.random(N) < neg_p
            if np.any(negation_events):
                bad_faith[negation_events] = np.maximum(
                    0.0,
                    bad_faith[negation_events] - config.negation_bad_faith_drop,
                )
        else:
            bad_faith.fill(0.0)

        # 6. Update self-projection (pour-soi) p_i(t)
        # Brownian freedom + gentle negation drift away from stale facticity + Bad Faith collapse
        diff_e = p - e
        diff_e_norm = np.linalg.norm(diff_e, axis=-1, keepdims=True)
        away_from_e = np.where(
            diff_e_norm > 1e-6,
            diff_e / np.maximum(diff_e_norm, 1e-6),
            0.0,
        )
        authenticity = (1.0 - bad_faith)[:, None]
        p_drift = (
            config.negation_drift * authenticity * away_from_e
            + config.bad_faith_collapse_rate * bad_faith[:, None] * (L_bar - p)
        )
        if not is_le_regard:
            # In utility regime, pour-soi simply tracks actions + Brownian motion
            p_drift = 0.5 * (a - p)

        dW_p = rng.normal(0.0, 1.0, size=(N, 2))
        p = p + p_drift * dt + config.sigma_p * sqrt_dt * dW_p

        # 7. Update actions a_i(t)
        dW_a = rng.normal(0.0, 1.0, size=(N, 2))
        if is_le_regard:
            # Balance utility, self-projection fidelity, and Bad-Faith-amplified Look conformity
            look_pressure = eff_look_weight * (0.35 + 1.65 * bad_faith)[:, None]
            util_scale = config.utility_weight * (1.0 - 0.45 * bad_faith)[:, None]
            a_drift = config.action_rate * (
                util_scale * grad_u
                + config.self_fidelity_weight * (p - a)
                + look_pressure * (L_bar - a)
            )
            # Agents in deep Bad Faith become behaviorally rigid (less spontaneous noise)
            eff_sigma_a = config.sigma_a * (1.0 - 0.50 * bad_faith)[:, None]
            a = a + a_drift * dt + eff_sigma_a * sqrt_dt * dW_a

            # Apply Negation burst: push action and self-projection sharply away from L_bar
            if np.any(negation_events):
                neg_idx = np.where(negation_events)[0]
                away_dir = -L_bar[neg_idx]
                away_norm = np.linalg.norm(away_dir, axis=-1, keepdims=True)
                rand_dir = rng.normal(0.0, 1.0, size=away_dir.shape)
                rand_dir /= np.maximum(
                    np.linalg.norm(rand_dir, axis=-1, keepdims=True), 1e-6
                )
                unit_away = np.where(
                    away_norm > 1e-4,
                    away_dir / np.maximum(away_norm, 1e-4),
                    rand_dir,
                )
                # Blend slight orthogonal exploration into negation burst
                burst_dir = unit_away + 0.35 * rand_dir
                burst_dir /= np.maximum(
                    np.linalg.norm(burst_dir, axis=-1, keepdims=True), 1e-6
                )
                a[neg_idx] += config.negation_impulse * burst_dir
                p[neg_idx] += 0.85 * config.negation_impulse * burst_dir
        else:
            # Pure utility maximization + Brownian exploration
            a_drift = config.action_rate * (config.utility_weight * grad_u)
            a = a + a_drift * dt + config.sigma_a * sqrt_dt * dW_a

        # Apply state_impulse shock if active
        if shock_active and config.shock.kind == "state_impulse":
            impulse = 3.0 * config.shock.strength * (shock_vec[None, :] - a[valid_targets])
            a[valid_targets] += impulse * dt
            p[valid_targets] += impulse * dt

        a = np.clip(a, -1.0, 1.0)
        p = np.clip(p, -1.0, 1.0)

        # 8. Update facticity (en-soi) e_i(t) as EMA of past actions
        e = np.clip(e + config.alpha_e * (a - e) * dt, -1.0, 1.0)

        # Recompute realized utility and friction at updated state
        utilities, _ = _compute_utility_and_grad(
            a,
            anchors,
            config.anchor_weight,
            config.coord_weight,
            config.public_goods_bonus,
        )
        friction = np.linalg.norm(p - L_bar, axis=-1)

        # Store step t
        a_hist[t] = a
        e_hist[t] = e
        p_hist[t] = p
        L_bar_hist[t] = L_bar
        L_hist[t] = L
        friction_hist[t] = friction
        bad_faith_hist[t] = bad_faith
        negation_hist[t] = negation_events
        roles_hist[t] = classify_roles(a)
        utilities_hist[t] = utilities

    return SimulationResult(
        config=config,
        a=a_hist,
        e=e_hist,
        p=p_hist,
        L_bar=L_bar_hist,
        L=L_hist,
        friction=friction_hist,
        bad_faith=bad_faith_hist,
        negation=negation_hist,
        roles=roles_hist,
        utilities=utilities_hist,
    )


def run_monte_carlo(
    config: SimulationConfig,
    n_runs: int,
) -> list[SimulationResult]:
    """Run an ensemble of independent SDE trajectories with consecutive seeds.

    Args:
        config: Base SimulationConfig. Run k uses seed = config.seed + k.
        n_runs: Number of Monte Carlo trajectories to simulate.

    Returns:
        List of `n_runs` SimulationResult instances.
    """
    if n_runs < 1:
        raise ValueError("n_runs must be at least 1.")
    return [
        run_simulation(replace(config, seed=config.seed + k))
        for k in range(n_runs)
    ]
