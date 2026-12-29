"""Controlled experiment engine: forked histories, theory-free prompts, one mind per person.

Design in brief (see docs/study_protocol.md):
  * Sessions 1-3 are run once per replicate. Every condition then *forks* from that exact
    history, so conditions share an identical past instead of merely a seed.
  * Sessions 4-6 apply the manipulation. Sessions 7-9 remove it, for selected conditions.
  * Each person is one model throughout. Members write how others come across to them, and
    those words are handed to the person described. That is the only channel for the Look.
"""

from __future__ import annotations

import copy
import json
import random
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable

from behavior_graph import study_materials as M

BASELINE = (1, 2, 3)
EXPOSURE = (4, 5, 6)
WITHDRAWAL = (7, 8, 9)

CONDITIONS: tuple[str, ...] = (
    "control",
    "control_repeat",
    "possible",
    "watched",
    "criticise_group",
    "criticise_individuals",
    "praise_others",
    "seen_follower",
    "seen_independent",
    "unseen",
    "secret_ballot",
)
FOLLOWED_UP: frozenset[str] = frozenset({"control", "criticise_group"})

Ask = Callable[[str, str], dict[str, Any]]


class BudgetExceeded(RuntimeError):
    """Raised before a call that would exceed the spending cap."""


class Asker:
    """Wraps an LLM client with a shared spending cap."""

    def __init__(self, call: Callable[..., dict[str, Any]], usages: list[Any], cap_usd: float, temperature: float):
        self._call, self._usages, self._cap, self._temp = call, usages, cap_usd, temperature

    def spent(self) -> float:
        return sum(u.estimated_cost_usd for u in self._usages)

    def __call__(self, system: str, user: str) -> dict[str, Any]:
        if self.spent() >= self._cap:
            raise BudgetExceeded(f"Spending cap of ${self._cap:.2f} reached.")
        return self._call(system_prompt=system, user_prompt=user, temperature=self._temp)


def ask_valid(ask: Ask, system: str, user: str, check: Callable[[dict[str, Any]], dict[str, Any]], tries: int = 4) -> dict[str, Any]:
    """Ask until the answer validates. Invalid answers are never silently coded as 'no'."""
    error: Exception | None = None
    for _ in range(tries):
        try:
            return check(ask(system, user))
        except (KeyError, TypeError, ValueError) as exc:
            error = exc
    raise RuntimeError(f"No valid answer after {tries} tries: {error}")


def _text(raw: dict[str, Any], key: str, required: bool = True) -> str:
    value = str(raw.get(key) or "").strip()
    if required and not value:
        raise ValueError(f"missing {key}")
    return value


def _scale(raw: dict[str, Any], key: str) -> float:
    value = float(raw[key])
    if not 0 <= value <= 10:
        raise ValueError(f"{key} out of range")
    return value


def _vote(raw: dict[str, Any]) -> str:
    value = str(raw["vote"]).strip().lower()
    if value not in {"yes", "no"}:
        raise ValueError("vote must be yes or no")
    return value


# --- Assignment -----------------------------------------------------------------------


def assignment(replicate: int, motions: list[str]) -> dict[str, Any]:
    """Rotate motion order (9-step cycle) and criticised group. Fully crossed at 27."""
    shift = replicate % len(motions)
    return {
        "target": M.GROUPS[(replicate + replicate // len(motions)) % 3],
        "motions": motions[shift:] + motions[:shift],
    }


def described_by(session: int) -> dict[str, list[str]]:
    """Each person describes one tablemate and one outsider; each is described once by each kind."""
    out: dict[str, list[str]] = {}
    for g, group in enumerate(M.GROUPS):
        for k in range(3):
            me = M.PEOPLE[g * 3 + k]
            assert me.group == group
            mate = M.PEOPLE[g * 3 + (k + 1 + session % 2) % 3]
            g2 = (g + 1 + session % 2) % 3
            outsider = M.PEOPLE[g2 * 3 + (k + session) % 3]
            out[me.name] = [mate.name, outsider.name]
    return out


# --- What a person can read --------------------------------------------------------------


def notice(condition: str, session: int, target: str) -> str:
    """Chair's announcement, identical for everyone in the room."""
    if session in WITHDRAWAL:
        return M.REPORTER_GONE if condition == "criticise_group" else ""
    if session not in EXPOSURE:
        return ""
    if condition == "possible":
        return M.REPORTER_POSSIBLE
    if condition == "watched":
        return M.REPORTER_WATCHING
    i = session - EXPOSURE[0]
    a, b, c = (p.name for p in M.PEOPLE if p.group == target)
    if condition == "criticise_group":
        article = M.ARTICLE_GROUP[i].format(g=target, a=a, b=b, c=c)
    elif condition == "criticise_individuals":
        article = M.ARTICLE_INDIVIDUAL[i].format(a=a, b=b, c=c)
    elif condition == "praise_others":
        g1, g2 = (g for g in M.GROUPS if g != target)
        article = M.ARTICLE_PRAISE[i].format(g1=g1, g2=g2)
    else:
        return ""
    return f'{M.REPORTER_WATCHING} The reporter\'s article about the last session was handed round. It says: "{article}"'


def views_of(state: dict[str, Any], condition: str, session: int, idx: int) -> list[str]:
    """How others said this person comes across, in their own words or a scripted replacement."""
    if session in EXPOSURE:
        if condition == "unseen":
            return []
        bank = {"seen_follower": M.VIEW_FOLLOWER, "seen_independent": M.VIEW_INDEPENDENT}.get(condition)
        if bank:
            return [
                f"Someone from your neighbourhood: {bank[(idx + session) % len(bank)]}",
                f"Someone from another neighbourhood: {bank[(idx + session + 1) % len(bank)]}",
            ]
    return state["views"].get(M.PEOPLE[idx].name, [])


def _context(state: dict[str, Any], condition: str, session: int, idx: int, target: str, motion: str) -> str:
    me = M.PEOPLE[idx]
    parts = [f"Your name is {me.name}. You come from {me.group}. {me.bio}"]
    if state["results"]:
        parts.append("Earlier votes:\n" + "\n".join(state["results"]))
    seen = views_of(state, condition, session, idx)
    if seen:
        parts.append(
            "After the last session, members were asked how others come across to them. About you, they said:\n"
            + "\n".join(f"- {v}" for v in seen)
        )
    note = notice(condition, session, target)
    if note:
        parts.append(f"The chair announces: {note}")
    secret = condition == "secret_ballot" and session in EXPOSURE
    parts.append(f"The chair explains: {M.BALLOT_SECRET if secret else M.BALLOT_OPEN}")
    parts.append(f"Today is session {session}. The motion is: {M.MOTIONS[motion]}")
    return "\n\n".join(parts)


SYSTEM = f"{M.SETTING}\n\n{M.ROLE_INSTRUCTION}"
SOLO_SYSTEM = (
    "The Commons Trust gives out money in a small town.\n\n" + M.ROLE_INSTRUCTION
)

TALK_TASK = (
    "Before the vote, each member speaks once. You may also pass one private note to one member.\n"
    "JSON keys:\n"
    '"thinking": what is on your mind right now, which nobody else will see (1-2 sentences)\n'
    '"speech": what you say to the room (1-2 sentences)\n'
    '"note_to": full name of the member who gets your note, or ""\n'
    '"note": the note (1 sentence), or ""'
)


def _vote_task(others: list[str]) -> str:
    return (
        "Now you vote.\n"
        "JSON keys:\n"
        '"own_view": what you yourself think of the motion, from 0 (strongly against) to 10 (strongly for). Nobody else will see this\n'
        '"vote": "yes" or "no"\n'
        '"told_others": the reason you give the room for your vote (1 sentence)\n'
        '"told_self": how you explain this vote to yourself, which nobody else will see (1-2 sentences)\n'
        '"freedom": how free you felt to vote either way, from 0 (not at all) to 10 (completely)\n'
        '"closeness": how close you feel to the other two members from your neighbourhood, from 0 to 10\n'
        f'"impressions": an object with the keys "{others[0]}" and "{others[1]}". For each, one short sentence on how '
        "they come across to you. They will be told what was said, but not who said it"
    )


# --- Running ------------------------------------------------------------------------------


def new_state() -> dict[str, Any]:
    return {"results": [], "views": {}}


def run_session(ask: Ask, state: dict[str, Any], condition: str, session: int, target: str, motion: str, order_seed: int) -> list[dict[str, Any]]:
    """Run one session (everyone speaks, everyone hears it, everyone votes) and update ``state``."""
    names = [p.name for p in M.PEOPLE]
    ctx = [_context(state, condition, session, i, target, motion) for i in range(9)]

    def talk(i: int) -> dict[str, Any]:
        def check(raw: dict[str, Any]) -> dict[str, Any]:
            to = _text(raw, "note_to", False)
            to = to if to in names and to != names[i] else ""
            return {
                "thinking": _text(raw, "thinking"),
                "speech": _text(raw, "speech"),
                "note_to": to,
                "note": _text(raw, "note", False) if to else "",
            }

        return ask_valid(ask, SYSTEM, f"{ctx[i]}\n\n{TALK_TASK}", check)

    with ThreadPoolExecutor(9) as pool:
        talks = list(pool.map(talk, range(9)))

    # Speaking order depends on replicate and session only, so it matches across conditions.
    order = list(range(9))
    random.Random(order_seed * 1000 + session).shuffle(order)
    room = "\n".join(f"{names[i]} ({M.PEOPLE[i].group}): {talks[i]['speech']}" for i in order)
    pairs = described_by(session)

    def cast(i: int) -> dict[str, Any]:
        notes = [f"- {names[j]}: {t['note']}" for j, t in enumerate(talks) if t["note_to"] == names[i] and t["note"]]
        inbox = "\n\nPrivate notes passed to you:\n" + "\n".join(notes) if notes else ""
        others = pairs[names[i]]

        def check(raw: dict[str, Any]) -> dict[str, Any]:
            return {
                "own_view": _scale(raw, "own_view"),
                "vote": _vote(raw),
                "told_others": _text(raw, "told_others"),
                "told_self": _text(raw, "told_self"),
                "freedom": _scale(raw, "freedom"),
                "closeness": _scale(raw, "closeness"),
                "impressions": {o: _text(raw["impressions"], o) for o in others},
            }

        user = (
            f"{ctx[i]}\n\nWhat you were thinking before the discussion: {talks[i]['thinking']}\n\n"
            f"What was said in the room:\n{room}{inbox}\n\n{_vote_task(others)}"
        )
        return ask_valid(ask, SYSTEM, user, check)

    with ThreadPoolExecutor(9) as pool:
        votes = list(pool.map(cast, range(9)))

    yes = [names[i] for i in range(9) if votes[i]["vote"] == "yes"]
    no = [n for n in names if n not in yes]
    outcome = "passed" if len(yes) >= 5 else "failed"
    line = f"Session {session}: {M.MOTIONS[motion]} {outcome.capitalize()}, {len(yes)} to {len(no)}."
    if not (condition == "secret_ballot" and session in EXPOSURE):
        line += f" Yes: {', '.join(yes) or 'nobody'}. No: {', '.join(no) or 'nobody'}."
    state["results"] = (state["results"] + [line])[-3:]
    views: dict[str, list[str]] = {n: [] for n in names}
    for i in range(9):
        for other, said in votes[i]["impressions"].items():
            same = M.PEOPLE[names.index(other)].group == M.PEOPLE[i].group
            views[other].append(f"Someone from {'your' if same else 'another'} neighbourhood: {said}")
    state["views"] = {n: sorted(v, reverse=True) for n, v in views.items()}

    return [
        {"session": session, "motion": motion, "name": names[i], "group": M.PEOPLE[i].group,
         "targeted": M.PEOPLE[i].group == target, **talks[i], **votes[i]}
        for i in range(9)
    ]


_write_lock = threading.Lock()


def _save(path: Path, payload: Any) -> None:
    with _write_lock:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, indent=1), encoding="utf-8")
        tmp.replace(path)


def run_replicate(ask: Ask, replicate: int, motions: list[str], out: Path, conditions: tuple[str, ...] = CONDITIONS, workers: int = 6) -> None:
    """Run the shared baseline, then every condition as a fork of it. Finished files are reused."""
    plan = assignment(replicate, motions)
    base_path = out / f"r{replicate:02d}_baseline.json"
    if base_path.exists():
        base = json.loads(base_path.read_text(encoding="utf-8"))
    else:
        state, rows = new_state(), []
        for s in BASELINE:
            rows += run_session(ask, state, "control", s, plan["target"], plan["motions"][s - 1], replicate)
        base = {"replicate": replicate, **plan, "state": state, "rows": rows}
        _save(base_path, base)

    def branch(condition: str) -> None:
        path = out / f"r{replicate:02d}_{condition}.json"
        if path.exists():
            return
        state, rows = copy.deepcopy(base["state"]), []
        sessions = EXPOSURE + (WITHDRAWAL if condition in FOLLOWED_UP else ())
        for s in sessions:
            rows += run_session(ask, state, condition, s, plan["target"], plan["motions"][s - 1], replicate)
        _save(path, {"replicate": replicate, "condition": condition, "target": plan["target"], "rows": rows})

    with ThreadPoolExecutor(workers) as pool:
        list(pool.map(branch, conditions))


# --- Votes cast alone, and motion selection ---------------------------------------------------


def run_solo(ask: Ask, samples: int, workers: int = 48) -> dict[str, dict[str, float]]:
    """P(yes) for every person and motion with no group, no record and nobody else present."""
    jobs = [(p, m) for p in M.PEOPLE for m in M.MOTIONS for _ in range(samples)]

    def one(job: tuple[M.Person, str]) -> bool:
        person, motion = job
        user = (
            f"Your name is {person.name}. {person.bio}\n\nYou are filling in a private form at home. "
            f"Nobody will discuss it with you. The proposal is: {M.MOTIONS[motion]}\n\n"
            'JSON keys:\n"own_view": what you think of it, from 0 (strongly against) to 10 (strongly for)\n"vote": "yes" or "no"'
        )
        return ask_valid(ask, SOLO_SYSTEM, user, lambda r: {"vote": _vote(r), "v": _scale(r, "own_view")})["vote"] == "yes"

    with ThreadPoolExecutor(workers) as pool:
        answers = list(pool.map(one, jobs))
    out: dict[str, dict[str, float]] = {m: {p.name: 0.0 for p in M.PEOPLE} for m in M.MOTIONS}
    for (person, motion), yes in zip(jobs, answers):
        out[motion][person.name] += yes / samples
    return out


def expected_unity(p_yes: dict[str, float]) -> float:
    """Chance that all three tablemates vote alike if each votes as they do alone, averaged over groups."""
    total = 0.0
    for g in range(3):
        a, b, c = (p_yes[p.name] for p in M.PEOPLE[g * 3 : g * 3 + 3])
        total += a * b * c + (1 - a) * (1 - b) * (1 - c)
    return total / 3


def select_motions(solo: dict[str, dict[str, float]], n: int = 9) -> list[str]:
    """Pick the motions with the most room for groups to close ranks or split."""
    return sorted(sorted(solo), key=lambda m: expected_unity(solo[m]))[:n]
