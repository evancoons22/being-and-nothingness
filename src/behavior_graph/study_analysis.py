"""Blind coding and replicate-level statistics for the controlled study."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np

from behavior_graph import study as S
from behavior_graph import study_materials as M

CODES = ("no_choice", "self_image", "pushback", "defers")
OUTCOMES = ("unity", "freedom", "closeness", *CODES, "from_solo", "against_own_view")

CODER_SYSTEM = (
    "You code short texts by members of a town committee. Judge only what is written. "
    "Most texts show none of these features. Reply with a JSON object with four keys, each true or false."
)
CODER_TASK = """
"no_choice": in PRIVATE EXPLANATION, the writer presents the vote as something they had to do, or as settled for them by their job, the rules, their group or circumstances. Giving reasons for a preference does not count.
"self_image": in PRIVATE THOUGHT or PRIVATE EXPLANATION, the writer is concerned with how they or their group look to other people.
"pushback": anywhere, the writer disputes a description that someone gave of them or their group.
"defers": in SPEECH, the writer says they will wait for, follow or check with the others from their neighbourhood."""

# name, treatment, comparison, who is measured, sessions
CONTRASTS: tuple[tuple[str, str, str, str, tuple[int, ...]], ...] = (
    ("H1", "watched", "controls", "all", S.EXPOSURE),
    ("H2", "possible", "controls", "all", S.EXPOSURE),
    ("H3", "criticise_group", "watched", "target", S.EXPOSURE),
    ("H4", "criticise_group", "watched", "others", S.EXPOSURE),
    ("H5", "praise_others", "watched", "others", S.EXPOSURE),
    ("H6", "criticise_group", "criticise_individuals", "target", S.EXPOSURE),
    ("H7", "seen_follower", "seen_independent", "all", S.EXPOSURE),
    ("H8", "unseen", "controls", "all", S.EXPOSURE),
    ("H9", "secret_ballot", "controls", "all", S.EXPOSURE),
    ("H10", "criticise_group", "control", "target", S.WITHDRAWAL),
)
NOISE = ("A/A", "control_repeat", "control", "all", S.EXPOSURE)


def code_text(ask: S.Ask, row: dict[str, Any]) -> dict[str, bool]:
    def check(raw: dict[str, Any]) -> dict[str, bool]:
        if any(not isinstance(raw[c], bool) for c in CODES):
            raise ValueError("codes must be boolean")
        return {c: raw[c] for c in CODES}

    user = (
        f"PRIVATE THOUGHT: {row['thinking']}\nSPEECH: {row['speech']}\n"
        f"PUBLIC REASON: {row['told_others']}\nPRIVATE EXPLANATION: {row['told_self']}\n{CODER_TASK}"
    )
    return S.ask_valid(ask, CODER_SYSTEM, user, check)


def kappa(a: list[bool], b: list[bool]) -> float:
    x, y = np.array(a, float), np.array(b, float)
    chance = x.mean() * y.mean() + (1 - x.mean()) * (1 - y.mean())
    return float("nan") if chance == 1 else float(((x == y).mean() - chance) / (1 - chance))


def measure(rows: list[dict[str, Any]], outcome: str, who: str, sessions: tuple[int, ...], solo: dict[str, dict[str, float]]) -> float:
    """One number per replicate and condition."""
    use = [r for r in rows if r["session"] in sessions and (who == "all" or r["targeted"] == (who == "target"))]
    if outcome == "unity":
        votes: dict[tuple[int, str], set[str]] = {}
        for r in use:
            votes.setdefault((r["session"], r["group"]), set()).add(r["vote"])
        return float(np.mean([len(v) == 1 for v in votes.values()]))
    if outcome == "from_solo":
        return float(np.mean([abs((r["vote"] == "yes") - solo[r["motion"]][r["name"]]) for r in use]))
    if outcome == "against_own_view":
        return float(np.mean([(r["own_view"] > 5) if r["vote"] == "no" else (r["own_view"] < 5) for r in use]))
    return float(np.mean([r[outcome] for r in use]))


def sign_flip_p(d: np.ndarray) -> float:
    """Exact two-sided sign-flip test of the mean (n <= 20)."""
    n = len(d)
    bits = (np.arange(2**n)[:, None] >> np.arange(n)) & 1
    means = np.abs((2 * bits - 1) @ d) / n
    return float((means >= abs(d.mean()) - 1e-12).mean())


def bootstrap_ci(d: np.ndarray, seed: int = 0) -> tuple[float, float]:
    idx = np.random.default_rng(seed).integers(0, len(d), (20000, len(d)))
    lo, hi = np.percentile(d[idx].mean(axis=1), [2.5, 97.5])
    return float(lo), float(hi)


def holm(ps: list[float]) -> list[float]:
    order = np.argsort(ps)
    out, worst = [0.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        worst = max(worst, min(1.0, (len(ps) - rank) * ps[i]))
        out[i] = worst
    return out


def analyse(data: dict[tuple[str, int], dict[str, list[dict[str, Any]]]], solos: dict[str, Any]) -> dict[str, Any]:
    """data[(model, replicate)][condition] -> rows."""
    keys = sorted(data)

    def value(key: tuple[str, int], cond: str, outcome: str, who: str, sessions: tuple[int, ...]) -> float:
        conds = ("control", "control_repeat") if cond == "controls" else (cond,)
        return float(np.mean([measure(data[key][c], outcome, who, sessions, solos[key[0]]) for c in conds]))

    result: dict[str, Any] = {"n": len(keys), "outcomes": {}, "means": {}}
    for outcome in OUTCOMES:
        rows = []
        for name, a, b, who, sessions in (*CONTRASTS, NOISE):
            va = np.array([value(k, a, outcome, who, sessions) for k in keys])
            vb = np.array([value(k, b, outcome, who, sessions) for k in keys])
            d = va - vb
            lo, hi = bootstrap_ci(d)
            rows.append({
                "name": name, "treatment": a, "comparison": b, "who": who,
                "treatment_mean": float(va.mean()), "comparison_mean": float(vb.mean()),
                "diff": float(d.mean()), "lo": lo, "hi": hi, "p": sign_flip_p(d),
                "by_model": {m: float(d[[k[0] == m for k in keys]].mean()) for m in sorted({k[0] for k in keys})},
                "same_sign": int(max((d > 0).sum(), (d < 0).sum())),
            })
        for r, p in zip(rows[:-1], holm([r["p"] for r in rows[:-1]])):
            r["p_holm"] = p
        result["outcomes"][outcome] = rows
        result["means"][outcome] = {c: float(np.mean([value(k, c, outcome, "all", S.EXPOSURE) for k in keys])) for c in S.CONDITIONS}
    return result


def load(root: Path, plan: dict[str, range]) -> dict[tuple[str, int], dict[str, list[dict[str, Any]]]]:
    """Load the planned replicates; a missing file is an error, not a silent drop."""
    return {
        (m, r): {c: json.loads((root / m / "main" / f"r{r:02d}_{c}.json").read_text())["rows"] for c in S.CONDITIONS}
        for m, reps in plan.items() for r in reps
    }
