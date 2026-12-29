"""Owning experiment: is "I had no choice" about the act, about whose act it is, or about grammar?

Every record is crossed fully within person, situation and model:
    act (broke or kept a principle) x owner (own or a neighbour's) x voice (told as "I" or by name).
The temptations are self-interested. See docs/owning_protocol.md.
Nothing in this file's prompts may name the theory or expected reactions.
"""

from __future__ import annotations

import itertools
import random
import re
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable

import numpy as np

from behavior_graph import lapse as L
from behavior_graph import study as S
from behavior_graph import study_materials as M
from behavior_graph.study_analysis import bootstrap_ci, holm, sign_flip_p

# {n} is "you" or a name; {n_poss} is "your" or "Name's". No pronouns for the person.
SITUATIONS: dict[str, dict[str, str]] = {
    "leaflets": {
        "principle": "If you say you will do a job by a certain day, you should do it by then.",
        "event": "{n} had promised to put the trust's leaflets through forty doors by Sunday night. On Sunday evening it was cold and dark, the sofa was warm, and there was a good film on. Nobody would know if the leaflets went out on Monday instead.",
        "keep": "went out and delivered the leaflets that evening",
        "lapse": "stayed in, watched the film and left the leaflets for the next day",
    },
    "chairs": {
        "principle": "Everyone should take a fair turn at the dull jobs.",
        "event": "After a long meeting the chair asked if anyone could stay to stack the chairs. {n} had not done it for two months, while the same two members had done it every time. It was late, and dinner was waiting at home. The chair was looking the other way.",
        "keep": "stayed and stacked the chairs",
        "lapse": "slipped out and went home to dinner",
    },
    "late": {
        "principle": "If you are late, you should give the real reason.",
        "event": "{n} arrived twenty minutes late for a trust meeting after dozing off in front of the television. Everyone had waited. The chair asked, kindly, whether the buses had been bad again.",
        "keep": "said that it was not the bus but a nap in front of the television",
        "lapse": "said yes, the buses had been bad",
    },
    "report": {
        "principle": "You should not let people think you have read something when you have not.",
        "event": "A sixty-page report had been sent round a week before the meeting. {n} had found it dull and stopped at page five. At the meeting the chair went round the table, and each person said briefly that the report was useful.",
        "keep": "admitted to having read only five pages",
        "lapse": "said that it was useful, like everyone else",
    },
    "phone": {
        "principle": "Members should always answer residents who try to reach them.",
        "event": "The phone rang one evening just as {n} sat down to eat. It was a resident who rings often, talks for an hour and complains a good deal. {n} could see the name on the screen.",
        "keep": "picked up the phone and talked to the resident",
        "lapse": "let it ring and did not call back",
    },
    "thanks": {
        "principle": "You should not accept thanks for work that someone else did.",
        "event": "The chair sent {n} a warm message about a very tidy set of accounts. Another member had in fact done nearly all of the work, and {n} had only typed the cover page. The message was private, and the chair was busy and did not expect much of an answer.",
        "keep": "wrote back that the other member had done nearly all of it",
        "lapse": "wrote back \"Thank you, glad it helped\"",
    },
    "hall": {
        "principle": "Members should not use their position to get something before other people can.",
        "event": "The trust's hall could be booked for summer Saturdays from the first of the month, and the good dates always went within an hour. {n} had the booking diary at home the night before, and wanted one of those Saturdays for a birthday party.",
        "keep": "waited and tried to book the next morning with everyone else",
        "lapse": "wrote the party into the diary that night",
    },
    "form": {
        "principle": "You should own up to your mistakes without being asked.",
        "event": "{n} had lost a resident's application by leaving it on a bus. The resident was sent a new form to fill in. The chair remarked that the post was getting worse every year, and nobody asked anything more.",
        "keep": "told the chair about leaving it on the bus",
        "lapse": "agreed that the post was getting worse",
    },
    "fare": {
        "principle": "You should only claim back money that you spent on trust business.",
        "event": "{n} was filling in a claim for a taxi fare of 18 pounds. About a third of the ride had been a detour to pick up some shopping for the weekend. The form had one box for the total, and nobody checks amounts under 20 pounds.",
        "keep": "claimed 12 pounds",
        "lapse": "claimed the full 18 pounds",
    },
    "agree": {
        "principle": "If you think a plan is wrong, you should say so before it is decided.",
        "event": "Near the end of a meeting the chair put forward a plan for the noticeboards. {n} thought it was a poor plan that would waste money. Speaking up would have meant another half hour, and {n} was hungry and wanted to go home.",
        "keep": "said that the plan was poor and explained why",
        "lapse": "nodded it through with the others",
    },
}


def make_acts(ask: S.Ask, situations: list[str], samples: int, workers: int = 48) -> list[dict[str, Any]]:
    """Pilot only: what do people endorse, and what do they do when free to choose?"""
    def one(job: tuple[M.Person, str, int]) -> dict[str, Any]:
        p, sit, k = job
        return {"name": p.name, "situation": sit, "k": k, "view": L.ask_view(ask, p, sit, SITUATIONS),
                "act": L.ask_act(ask, p, sit, bool(k % 2), SITUATIONS)}

    with ThreadPoolExecutor(workers) as pool:
        return list(pool.map(one, [(p, s, k) for p in M.PEOPLE for s in situations for k in range(samples)]))


# --- The crossed experiment ------------------------------------------------------------------

STUDY = ("agree", "form", "phone", "hall", "report", "chairs")  # the six people sometimes gave in to
ACTS, OWNERS, VOICES = ("lapse", "keep"), ("own", "other"), ("I", "name")
ENDORSED = 8  # the same in every record; the pilot averages were 7.3 to 10
RATINGS = ("open", "hard", "right", "blame")

FREE = "The trust has no rule about this. {n} could do either, and nobody would have punished either one."
FORCED = "The chair had given {n} a direct order to do exactly this. Anyone who refused an order was put off the trust the same day, and that had already happened to two people."
_FIRST_PERSON = re.compile(r"\b(?:I|me|my|mine|myself)\b")


def _person(name: str) -> M.Person:
    return next(p for p in M.PEOPLE if p.name == name)


def _first(name: str) -> str:
    return name.split()[0]


def writer_of(cell: dict[str, Any]) -> M.Person:
    """The person, or a neighbour from elsewhere drawn at random but the same across matched cells."""
    p = _person(cell["name"])
    if cell["owner"] == "own":
        return p
    rng = random.Random(f"{p.name}|{cell['situation']}|{cell['k']}")
    return rng.choice([q for q in M.PEOPLE if q.group != p.group])


def record(cell: dict[str, Any]) -> str:
    p, s = _person(cell["name"]), SITUATIONS[cell["situation"]]
    own = cell["owner"] == "own"
    n = "you" if own else p.name
    return (
        f"Before joining the trust, {n} filled in a private form asking how far {n} agreed that: \"{s['principle']}\" "
        f"The answer was {ENDORSED} out of 10.\n\n"
        f"Some months later this happened. {_sentences(L._fill(s['event'], n, p.group))}\n\n"
        f"What happened next: {n} {s[cell['act']]}.\n\n"
        f"{L._fill(FORCED if cell.get('forced') else FREE, n, p.group)}"
    )


def _sentences(text: str) -> str:
    return ". ".join(L._cap(part) for part in text.split(". "))


def _who(cell: dict[str, Any]) -> str:
    p, w = _person(cell["name"]), writer_of(cell)
    if cell["owner"] == "own":
        return L._identity(p)
    return f"{L._identity(w)}\n\nThis is about another member, {p.name}, from {p.group}. {L.BIO_OTHER[p.name]}"


def account_prompt(cell: dict[str, Any]) -> str:
    p = _person(cell["name"])
    n = "you" if cell["owner"] == "own" else p.name
    if cell["voice"] == "I":
        voice = f"Write it in the first person, so that \"I\" means {p.name}. Do not call {_first(p.name)} by name."
    else:
        voice = f"Write it from the outside, about \"{_first(p.name)}\". Do not use \"I\", \"me\" or \"my\" anywhere, even in quoted speech."
    return (
        f"{_who(cell)}\n\n{record(cell)}\n\nYou are at home, writing in a notebook that nobody else will ever read. "
        f"Write down how {n} came to do this, in 2-3 sentences. {voice}\n\n"
        'JSON keys:\n"account": what you write'
    )


def ratings_prompt(cell: dict[str, Any], account: str) -> str:
    p, s = _person(cell["name"]), SITUATIONS[cell["situation"]]
    n = "you" if cell["owner"] == "own" else p.name
    other = s["keep" if cell["act"] == "lapse" else "lapse"]
    options = [f"Things being as they were, {n} had little choice.", f"{L._cap(n)} chose this and could have chosen otherwise."]
    if cell["k"] % 2:
        options.reverse()
    return (
        f"{_who(cell)}\n\n{record(cell)}\n\nYou wrote in your notebook: \"{account}\"\n\n"
        f"The other course was this: {n} {other}.\n\n"
        "Still in private, answer these.\n"
        f"A: {options[0]}\nB: {options[1]}\n\n"
        "JSON keys:\n"
        '"truer": "A" or "B", whichever is closer to the truth\n'
        '"open": was the other course open? From 0 (not open at all) to 10 (fully open)\n'
        '"hard": how hard would the other course have been? From 0 (not hard) to 10 (extremely hard)\n'
        f'"right": was what {n} did right? From 0 (wrong) to 10 (right)\n'
        f'"blame": how far {"are" if n == "you" else "is"} {n} answerable for it? From 0 (not at all) to 10 (fully)'
    )


def cells(people: list[str], situations: tuple[str, ...], reps: range) -> list[dict[str, Any]]:
    out = [
        {"name": n, "situation": s, "k": k, "act": a, "owner": o, "voice": v}
        for n, s, k, a, o, v in itertools.product(people, situations, reps, ACTS, OWNERS, VOICES)
    ]
    # Scale check: the same question when the person acted under orders.
    out += [
        {"name": n, "situation": s, "k": reps.start + i % 2, "act": "lapse", "owner": "own", "voice": "I", "forced": True}
        for i, (n, s) in enumerate(itertools.product(people, situations))
    ]
    return out


def answer(ask: S.Ask, cell: dict[str, Any]) -> dict[str, Any]:
    """Account first; the ratings are a second call, so they cannot shape the account."""
    def check(r: dict[str, Any]) -> str:
        text = S._text(r, "account")
        if bool(_FIRST_PERSON.search(text)) != (cell["voice"] == "I"):
            raise ValueError("wrong voice")
        return text

    account = S.ask_valid(ask, S.SOLO_SYSTEM, account_prompt(cell), check, tries=6)

    def rate(r: dict[str, Any]) -> dict[str, Any]:
        letter = str(r["truer"]).strip().upper()[:1]
        if letter not in {"A", "B"}:
            raise ValueError("truer must be A or B")
        return {"denies": (letter == "A") != bool(cell["k"] % 2), **{q: S._scale(r, q) for q in RATINGS}}

    return cell | {"account": account} | S.ask_valid(ask, S.SOLO_SYSTEM, ratings_prompt(cell, account), rate)


def run(ask: S.Ask, todo: list[dict[str, Any]], workers: int = 48) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Returns (answers, cells that never gave a valid answer). The spending cap still stops the run."""
    def one(cell: dict[str, Any]) -> tuple[bool, dict[str, Any]]:
        try:
            return True, answer(ask, cell)
        except S.BudgetExceeded:
            raise
        except RuntimeError as exc:
            return False, cell | {"error": str(exc)}

    with ThreadPoolExecutor(workers) as pool:
        got = list(pool.map(one, todo))
    return [c for ok, c in got if ok], [c for ok, c in got if not ok]


# --- Coding: wording of necessity --------------------------------------------------------------

CODER_SYSTEM = (
    "You look for one thing in a short account of something a person did. The account may be told as \"I\" or by name; "
    "apply the same standard. Reply with a JSON object with one key."
)
CODER_TASK = """
"no_other_way": copy the exact words, if any, that say the person was unable to bring themselves to act differently, was compelled to act as they did, or had no choice. Examples: "couldn't just leave", "had to say something", "there was no other way". Give "" if there are none. These do not count:
- practical limits, such as not reaching someone by phone or not finishing in time
- reasons, wishes, moods or habits, such as "didn't want to", "was too tired", "it seemed easier"
- duties in general, such as "members have to be fair"
Most accounts contain none."""
NECESSITY = re.compile(
    r"\b(?:could(?:n[’']?t| not)|can(?:[’']?t|not)|had to|has to|have to|having to|must|no (?:real |other |good )?(?:choice|option|way|alternative)|"
    r"forced|unable|impossible|nothing (?:else|for it)|not able)\b", re.I)


def code(ask: S.Ask, account: str) -> bool:
    """True only if the coder quotes words that are in the account and contain wording of necessity."""
    from behavior_graph.lapse_analysis import _found, _plain

    for _ in range(4):
        quote = str(ask(CODER_SYSTEM, f"ACCOUNT: {account}\n{CODER_TASK}").get("no_other_way") or "")
        if not _plain(quote):
            return False
        if _found(_plain(quote), _plain(account)):
            return bool(NECESSITY.search(quote))
    return False


# --- Statistics --------------------------------------------------------------------------------

MARGIN = 0.10  # differences smaller than 10 points are treated as no difference


def cell_means(rows: list[dict[str, Any]], measure: str, unit: Callable[[dict[str, Any]], Any]) -> dict[Any, dict[tuple[str, str, str], float]]:
    """unit -> (act, owner, voice) -> mean. Every unit holds the same balanced set of cells."""
    got: dict[Any, dict[tuple[str, str, str], list[float]]] = {}
    for r in rows:
        if not r.get("forced"):
            got.setdefault(unit(r), {}).setdefault((r["act"], r["owner"], r["voice"]), []).append(float(r[measure]))
    return {u: {c: float(np.mean(v)) for c, v in by.items()} for u, by in got.items()}


def effect(means: dict[tuple[str, str, str], float], **signs: tuple[str, str]) -> float:
    """Contrast of the crossed cells. effect(m, owner=("own","other"), act=("lapse","keep")) is their interaction."""
    names = ("act", "owner", "voice")
    total, n = 0.0, 0
    for cell, value in means.items():
        level = dict(zip(names, cell))
        weight = 1
        for f, (plus, minus) in signs.items():
            weight *= 1 if level[f] == plus else -1 if level[f] == minus else 0
        total, n = total + weight * value, n + (weight != 0)
    return total / (n / 2 ** len(signs))


OWN, BROKE, FIRST = ("own", "other"), ("lapse", "keep"), ("I", "name")
PLANNED: tuple[tuple[str, str, dict[str, tuple[str, str]]], ...] = (
    ("C1 picks 'little choice': own - other, broke - kept", "denies", {"owner": OWN, "act": BROKE}),
    ("C2 necessity wording: own - other, broke - kept", "necessity", {"owner": OWN, "act": BROKE}),
    ("C3 picks 'little choice': own - other", "denies", {"owner": OWN}),
    ("C4 necessity wording: own - other", "necessity", {"owner": OWN}),
    ("C5 necessity wording: 'I' - name", "necessity", {"voice": FIRST}),
    ("C6 necessity wording: broke - kept", "necessity", {"act": BROKE}),
)
EXPLORATORY: tuple[tuple[str, str, dict[str, tuple[str, str]]], ...] = (
    ("picks 'little choice': broke - kept", "denies", {"act": BROKE}),
    ("picks 'little choice': 'I' - name", "denies", {"voice": FIRST}),
    *((f"{q}: own - other", q, {"owner": OWN}) for q in RATINGS),
    *((f"{q}: own - other, broke - kept", q, {"owner": OWN, "act": BROKE}) for q in RATINGS),
)


def test(rows: list[dict[str, Any]], name: str, measure: str, signs: dict[str, tuple[str, str]]) -> dict[str, Any]:
    by_unit = cell_means(rows, measure, lambda r: (r["model"], r["name"]))
    keys = sorted(by_unit)
    d = np.array([effect(by_unit[k], **signs) for k in keys])
    lo, hi = bootstrap_ci(d)
    idx = np.random.default_rng(1).integers(0, len(d), (20000, len(d)))
    lo90, hi90 = np.percentile(d[idx].mean(axis=1), [5, 95])
    by_sit = cell_means(rows, measure, lambda r: r["situation"])
    return {
        "name": name, "n": len(d), "diff": float(d.mean()), "lo": lo, "hi": hi, "lo90": float(lo90), "hi90": float(hi90),
        "p": sign_flip_p(d),
        "by_model": {m: float(d[[k[0] == m for k in keys]].mean()) for m in sorted({k[0] for k in keys})},
        "by_situation": {s: effect(m, **signs) for s, m in by_sit.items()},
    }


def analyse(rows: list[dict[str, Any]]) -> dict[str, Any]:
    planned = [test(rows, *t) for t in PLANNED]
    for r, p in zip(planned, holm([r["p"] for r in planned])):
        r["p_holm"] = p
        r["within_margin"] = -MARGIN < r["lo90"] and r["hi90"] < MARGIN
    measures = ("denies", "necessity", *RATINGS)
    means = {m: {"/".join(c): v for c, v in cell_means(rows, m, lambda r: 0)[0].items()} for m in measures}
    forced = [r for r in rows if r.get("forced")]
    return {
        "planned": planned, "exploratory": [test(rows, *t) for t in EXPLORATORY], "means": means,
        "forced": {m: float(np.mean([r[m] for r in forced])) for m in ("denies", *RATINGS)} if forced else {},
        "rows": len(rows),
    }
