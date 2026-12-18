"""Markov chain, spectral, stratification, non-Markovianity, and hysteresis analysis.

Provides quantitative diagnostics comparing ergodic utility-driven dynamics against
non-Markovian Sartrean *Le Regard* role-lock, stratification, and stigma hysteresis.
"""

from __future__ import annotations

import numpy as np
from scipy import stats

from behavior_graph.sde_engine import N_ROLES, SimulationResult, classify_roles


def estimate_transition_matrix(
    roles: np.ndarray,
    n_states: int = N_ROLES,
    smoothing: float = 1e-6,
) -> np.ndarray:
    """Estimate a row-stochastic 1st-order Markov transition matrix from role trajectories.

    Args:
        roles: Integer role trajectory of shape (T, N) or (T,) with values in
            [0, n_states - 1].
        n_states: Number of discrete states (default 4).
        smoothing: Additive Laplace smoothing added to all transition counts to
            guarantee positivity and avoid zero-row divisions.

    Returns:
        Row-stochastic transition matrix P of shape (n_states, n_states) where
        P[u, v] = P(R_{t+1} = v | R_t = u).
    """
    arr = np.asarray(roles, dtype=np.int64)
    if arr.ndim == 1:
        arr = arr[:, None]
    if arr.ndim != 2 or arr.shape[0] < 2:
        raise ValueError(f"Expected roles array of shape (T>=2, N), got {arr.shape}.")

    src = arr[:-1].ravel()
    dst = arr[1:].ravel()

    counts = np.full((n_states, n_states), smoothing, dtype=np.float64)
    np.add.at(counts, (src, dst), 1.0)
    row_sums = counts.sum(axis=1, keepdims=True)
    return counts / row_sums


def stationary_distribution(P: np.ndarray) -> np.ndarray:
    """Compute the stationary distribution of a row-stochastic transition matrix P.

    Solves pi^T P = pi^T (left eigenvector for eigenvalue 1), takes the real part,
    clips tiny numerical negatives, and normalizes to sum to 1.

    Args:
        P: Row-stochastic transition matrix of shape (K, K).

    Returns:
        Normalized 1D stationary distribution of shape (K,).
    """
    mat = np.asarray(P, dtype=np.float64)
    if mat.ndim != 2 or mat.shape[0] != mat.shape[1]:
        raise ValueError(f"Expected square transition matrix, got shape {mat.shape}.")

    eigvals, eigvecs = np.linalg.eig(mat.T)
    idx = int(np.argmin(np.abs(eigvals - 1.0)))
    pi = np.real(eigvecs[:, idx])

    # Ensure consistent sign before clipping numerical noise
    if np.sum(pi) < 0.0:
        pi = -pi
    pi = np.maximum(pi, 0.0)
    total = float(np.sum(pi))
    if total <= 0.0:
        return np.full(mat.shape[0], 1.0 / mat.shape[0], dtype=np.float64)
    return pi / total


def spectral_gap(P: np.ndarray) -> float:
    """Compute the spectral gap 1 - |lambda_2| of a row-stochastic matrix P.

    A smaller spectral gap indicates slower mixing and stronger metastability /
    role-lock.

    Args:
        P: Row-stochastic transition matrix of shape (K, K).

    Returns:
        Spectral gap in [0, 1].
    """
    mat = np.asarray(P, dtype=np.float64)
    if mat.ndim != 2 or mat.shape[0] != mat.shape[1]:
        raise ValueError(f"Expected square transition matrix, got shape {mat.shape}.")
    if mat.shape[0] < 2:
        return 1.0

    eigvals = np.linalg.eigvals(mat)
    mags = np.sort(np.abs(eigvals))[::-1]
    lambda_2 = float(mags[1])
    return float(np.clip(1.0 - lambda_2, 0.0, 1.0))


def mixing_time(P: np.ndarray) -> float:
    """Estimate relaxation/mixing time 1 / max(spectral_gap(P), 1e-6)."""
    gap = spectral_gap(P)
    return float(1.0 / max(gap, 1e-6))


def role_lock_index(
    roles: np.ndarray,
    tail_fraction: float = 0.4,
) -> dict[str, float]:
    """Quantify behavioral role-lock and persistence in discrete role trajectories.

    Args:
        roles: Integer role trajectory of shape (T, N).
        tail_fraction: Fraction of trailing time steps used to measure tail lock.

    Returns:
        Dictionary with:
          - mean_self_transition: Mean diagonal entry of the empirical transition matrix.
          - tail_lock_rate: Fraction of agents spending >= 85% of the tail window
            in a single role.
          - mean_dwell_time: Average consecutive steps spent in one role before
            switching (across all agents and episodes).
    """
    arr = np.asarray(roles, dtype=np.int64)
    if arr.ndim == 1:
        arr = arr[:, None]
    T, N = arr.shape

    P = estimate_transition_matrix(arr, n_states=N_ROLES)
    mean_self_transition = float(np.mean(np.diag(P)))

    tail_len = max(1, int(round(T * tail_fraction)))
    tail = arr[-tail_len:, :]  # (tail_len, N)

    locked_count = 0
    for i in range(N):
        counts = np.bincount(tail[:, i], minlength=N_ROLES)
        if float(np.max(counts)) / tail_len >= 0.85:
            locked_count += 1
    tail_lock_rate = float(locked_count / N)

    dwell_lengths: list[int] = []
    for i in range(N):
        seq = arr[:, i]
        change_idx = np.flatnonzero(seq[1:] != seq[:-1]) + 1
        starts = np.concatenate(([0], change_idx))
        ends = np.concatenate((change_idx, [T]))
        dwell_lengths.extend((ends - starts).tolist())
    mean_dwell_time = float(np.mean(dwell_lengths)) if dwell_lengths else float(T)

    return {
        "mean_self_transition": mean_self_transition,
        "tail_lock_rate": tail_lock_rate,
        "mean_dwell_time": mean_dwell_time,
    }


def _mean_pairwise_l2(points: np.ndarray) -> float:
    """Compute mean pairwise Euclidean distance among N points of shape (N, D)."""
    n = points.shape[0]
    if n < 2:
        return 0.0
    diff = points[:, None, :] - points[None, :, :]
    dists = np.linalg.norm(diff, axis=-1)
    triu_i, triu_j = np.triu_indices(n, k=1)
    return float(np.mean(dists[triu_i, triu_j]))


def stratification_index(
    L_bar: np.ndarray,
    actions: np.ndarray,
    tail_fraction: float = 0.4,
) -> dict[str, float]:
    """Measure persistent social stratification across agents in the tail window.

    Args:
        L_bar: Perceived Look trajectory of shape (T, N, 2).
        actions: Action trajectory of shape (T, N, 2).
        tail_fraction: Fraction of trailing steps to average over.

    Returns:
        Dictionary with:
          - look_dispersion: Mean pairwise L2 distance between agents'
            time-averaged perceived Look in the tail window.
          - action_dispersion: Mean pairwise L2 distance between agents'
            time-averaged actions in the tail window.
          - role_entropy: Shannon entropy (in bits) of the empirical role
            distribution in the tail window.
    """
    T = actions.shape[0]
    tail_len = max(1, int(round(T * tail_fraction)))

    mean_L_bar = np.mean(L_bar[-tail_len:, :, :], axis=0)  # (N, 2)
    mean_actions = np.mean(actions[-tail_len:, :, :], axis=0)  # (N, 2)

    look_dispersion = _mean_pairwise_l2(mean_L_bar)
    action_dispersion = _mean_pairwise_l2(mean_actions)

    tail_roles = classify_roles(actions[-tail_len:, :, :]).ravel()
    counts = np.bincount(tail_roles, minlength=N_ROLES).astype(np.float64)
    probs = counts / np.sum(counts)
    nz = probs[probs > 0.0]
    role_entropy = float(-np.sum(nz * np.log2(nz)))

    return {
        "look_dispersion": look_dispersion,
        "action_dispersion": action_dispersion,
        "role_entropy": role_entropy,
    }


def _ols_r2(X: np.ndarray, Y: np.ndarray) -> float:
    """Compute multivariate OLS R^2 = 1 - SSE / SST with an intercept column."""
    n = X.shape[0]
    if n < 3:
        return 0.0
    design = np.column_stack([np.ones(n, dtype=np.float64), X])
    coef, _, _, _ = np.linalg.lstsq(design, Y, rcond=None)
    preds = design @ coef
    sse = float(np.sum((Y - preds) ** 2))
    sst = float(np.sum((Y - np.mean(Y, axis=0, keepdims=True)) ** 2))
    if sst <= 1e-12:
        return 0.0
    return float(1.0 - sse / sst)


def non_markovianity_metrics(
    result: SimulationResult,
    lag: int = 5,
) -> dict[str, float]:
    """Quantify non-Markovian memory in both discrete roles and continuous actions.

    1. Discrete 2nd-order vs. 1st-order Markov test:
       Computes 1st-order log-likelihood ll_1st, 2nd-order log-likelihood ll_2nd,
       likelihood ratio G^2 = 2 * (ll_2nd - ll_1st), chi-squared p-value, and
       conditional mutual information (excess bits per step):
           I(R_t ; R_{t-2} | R_{t-1}) = (ll_2nd - ll_1st) / (N_obs * ln 2).
    2. Continuous Look-memory incremental R^2 (`look_memory_r2`):
       Incremental R^2 of predicting a_i(t) from lagged L_bar_i(t - lag) beyond
       a_i(t - 1) using multivariate OLS.

    Args:
        result: SimulationResult from `run_simulation`.
        lag: Look lag (default 5) for incremental R^2 regression.

    Returns:
        Dictionary of non-Markovianity statistics.
    """
    roles = result.roles  # (T, N)
    T, N = roles.shape

    # 1. 1st-order vs 2nd-order discrete Markov log-likelihoods
    counts_3 = np.zeros((N_ROLES, N_ROLES, N_ROLES), dtype=np.float64)
    if T >= 3:
        r0 = roles[:-2].ravel()
        r1 = roles[1:-1].ravel()
        r2 = roles[2:].ravel()
        np.add.at(counts_3, (r0, r1, r2), 1.0)

    n_obs = float(np.sum(counts_3))
    counts_12 = np.sum(counts_3, axis=0)  # N(r_{t-1}, r_t)
    counts_1 = np.sum(counts_12, axis=1, keepdims=True)  # N(r_{t-1})
    counts_01 = np.sum(counts_3, axis=2, keepdims=True)  # N(r_{t-2}, r_{t-1})

    mask_12 = counts_12 > 0.0
    ll_1st = float(
        np.sum(counts_12[mask_12] * np.log(counts_12[mask_12] / np.broadcast_to(counts_1, counts_12.shape)[mask_12]))
    )

    mask_3 = counts_3 > 0.0
    ll_2nd = float(
        np.sum(counts_3[mask_3] * np.log(counts_3[mask_3] / np.broadcast_to(counts_01, counts_3.shape)[mask_3]))
    )

    diff_ll = max(0.0, ll_2nd - ll_1st)
    likelihood_ratio = float(2.0 * diff_ll)
    excess_bits_per_step = (
        float(diff_ll / (n_obs * np.log(2.0))) if n_obs > 0.0 else 0.0
    )
    df = N_ROLES * (N_ROLES - 1) ** 2
    p_value = float(stats.chi2.sf(likelihood_ratio, df=df))

    # 2. Continuous Look-memory incremental R^2:
    # Predict a_i(t) from [a_i(t-1)] vs [a_i(t-1), L_bar_i(t-lag)]
    if T > lag:
        y = result.a[lag:, :, :].reshape(-1, 2)
        x_base = result.a[lag - 1 : T - 1, :, :].reshape(-1, 2)
        x_look = result.L_bar[: T - lag, :, :].reshape(-1, 2)
        x_full = np.hstack([x_base, x_look])

        r2_base = _ols_r2(x_base, y)
        r2_full = _ols_r2(x_full, y)
        look_memory_r2 = float(max(0.0, r2_full - r2_base))
    else:
        look_memory_r2 = 0.0

    return {
        "ll_1st": ll_1st,
        "ll_2nd": ll_2nd,
        "likelihood_ratio": likelihood_ratio,
        "excess_bits_per_step": excess_bits_per_step,
        "p_value": p_value,
        "look_memory_r2": look_memory_r2,
    }


def _empirical_role_dist(roles_slice: np.ndarray) -> np.ndarray:
    """Compute empirical probability distribution over N_ROLES states."""
    counts = np.bincount(roles_slice.ravel(), minlength=N_ROLES).astype(np.float64)
    total = float(np.sum(counts))
    if total <= 0.0:
        return np.full(N_ROLES, 1.0 / N_ROLES, dtype=np.float64)
    return counts / total


def hysteresis_index(
    result: SimulationResult,
    pre_window: tuple[int, int],
    post_window: tuple[int, int],
) -> dict[str, float]:
    """Measure persistent post-shock hysteresis between pre-shock and post-recovery windows.

    Args:
        result: SimulationResult from `run_simulation`.
        pre_window: (start, end) half-open slice indices before the shock.
        post_window: (start, end) half-open slice indices after shock recovery.

    Returns:
        Dictionary with:
          - role_l1_distance: L1 distance between pre-shock and post-recovery
            empirical role distributions (evaluated on shock target agents if
            specified, otherwise all agents).
          - group_role_l1_distance: L1 distance between pre-shock and
            post-recovery role distributions across all agents.
          - target_look_l2_displacement: Mean L2 displacement of target agents'
            time-averaged perceived Look L_bar between pre and post windows.
          - target_action_l2_displacement: Mean L2 displacement of target agents'
            time-averaged actions between pre and post windows.
    """
    pre_start, pre_end = pre_window
    post_start, post_end = post_window
    T, N = result.roles.shape

    if not (0 <= pre_start < pre_end <= T):
        raise ValueError(f"Invalid pre_window {pre_window} for T={T}.")
    if not (0 <= post_start < post_end <= T):
        raise ValueError(f"Invalid post_window {post_window} for T={T}.")

    targets = [idx for idx in result.config.shock.target_agents if 0 <= idx < N]
    target_idx = np.array(targets if targets else list(range(N)), dtype=np.int64)

    pre_dist_target = _empirical_role_dist(result.roles[pre_start:pre_end, target_idx])
    post_dist_target = _empirical_role_dist(result.roles[post_start:post_end, target_idx])
    role_l1_distance = float(np.sum(np.abs(post_dist_target - pre_dist_target)))

    pre_dist_all = _empirical_role_dist(result.roles[pre_start:pre_end, :])
    post_dist_all = _empirical_role_dist(result.roles[post_start:post_end, :])
    group_role_l1_distance = float(np.sum(np.abs(post_dist_all - pre_dist_all)))

    pre_L = np.mean(result.L_bar[pre_start:pre_end, target_idx, :], axis=0)
    post_L = np.mean(result.L_bar[post_start:post_end, target_idx, :], axis=0)
    target_look_l2_displacement = float(np.mean(np.linalg.norm(post_L - pre_L, axis=-1)))

    pre_a = np.mean(result.a[pre_start:pre_end, target_idx, :], axis=0)
    post_a = np.mean(result.a[post_start:post_end, target_idx, :], axis=0)
    target_action_l2_displacement = float(np.mean(np.linalg.norm(post_a - pre_a, axis=-1)))

    return {
        "role_l1_distance": role_l1_distance,
        "group_role_l1_distance": group_role_l1_distance,
        "target_look_l2_displacement": target_look_l2_displacement,
        "target_action_l2_displacement": target_action_l2_displacement,
    }


def summarize_monte_carlo(
    results: list[SimulationResult],
    tail_fraction: float = 0.4,
    pre_window: tuple[int, int] | None = None,
    post_window: tuple[int, int] | None = None,
) -> dict[str, dict[str, float]]:
    """Aggregate mean and std of all Markov, stratification, and non-Markovian metrics.

    Args:
        results: Non-empty list of SimulationResult trajectories.
        tail_fraction: Tail fraction passed to role-lock and stratification metrics.
        pre_window: Optional pre-shock window for hysteresis summary.
        post_window: Optional post-recovery window for hysteresis summary.

    Returns:
        Dictionary mapping metric_name -> {"mean": float, "std": float}.
    """
    if not results:
        raise ValueError("results must be a non-empty list of SimulationResult.")

    per_run: list[dict[str, float]] = []
    for res in results:
        P = estimate_transition_matrix(res.roles)
        gap = spectral_gap(P)
        rl = role_lock_index(res.roles, tail_fraction=tail_fraction)
        strat = stratification_index(res.L_bar, res.a, tail_fraction=tail_fraction)
        nm = non_markovianity_metrics(res)

        row: dict[str, float] = {
            "spectral_gap": gap,
            "mixing_time": mixing_time(P),
            "mean_bad_faith": float(np.mean(res.bad_faith)),
            "mean_friction": float(np.mean(res.friction)),
            "negation_rate": float(np.mean(res.negation)),
            "mean_utility": float(np.mean(res.utilities)),
            **rl,
            **strat,
            **nm,
        }

        if pre_window is not None and post_window is not None:
            hyst = hysteresis_index(res, pre_window=pre_window, post_window=post_window)
            row.update(hyst)

        per_run.append(row)

    keys = list(per_run[0].keys())
    summary: dict[str, dict[str, float]] = {}
    for k in keys:
        vals = np.array([r[k] for r in per_run], dtype=np.float64)
        summary[k] = {
            "mean": float(np.mean(vals)),
            "std": float(np.std(vals, ddof=1)) if len(vals) > 1 else 0.0,
        }
    return summary
