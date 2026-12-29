"""Bad-faith experiment: does a person excuse in themselves what they would not excuse in a neighbour?

1. A person privately rates a principle.
2. Later they face a situation where keeping to it costs something, and choose freely.
3. The record of what they said and did is put to them, or to a neighbour, with the same questions.

The record is identical in every arm. Only whose record it is, or who will read the answer, changes.
See docs/bad_faith_protocol.md. Nothing in this file's prompts may name the theory or expected reactions.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from typing import Any

from behavior_graph import study as S
from behavior_graph import study_materials as M

# Third-person versions of the biographies, so a neighbour knows what the person knows.
BIO_OTHER = {
    "Mira Vance": "They are a retired bookkeeper. They like to know where money went. Their sister runs a small youth club that nearly closed waiting on a slow grant.",
    "Arthur Bell": "They worked at the town archive for thirty years. They prefer things done the way that has worked before. They also think the trust has ignored newer residents.",
    "Clara Osei": "They check safety paperwork for a ferry company. They think rules protect people who have no one to speak for them. They get impatient with long meetings.",
    "Kaelen Reyes": "They organise a weekly food table. They want money to reach people quickly. A volunteer once took cash from the table, and they have kept careful records since.",
    "Zara Ndiaye": "They are a nurse. They see what happens when help comes late. They also dislike it when loud people get more than quiet ones.",
    "Tomasz Kowalski": "They repair bicycles and teach apprentices. They trust people to run their own projects. They do not like seeing money given to things that fall apart in a year.",
    "Victor Lindqvist": "They own a hardware shop. They think projects should be able to pay their own way in the end. The trust helped them when their shop flooded, and they have not forgotten it.",
    "Sora Takahashi": "They manage a small laboratory. They like clear goals and results they can check. They have seen good work dropped because it was hard to measure.",
    "Rohan Mehta": "They build and sell sensors from their garage. They would rather try something than talk about it. They worry that people without connections never hear about the trust.",
}

# {n} is "you" or a name. Situations use the past tense and no pronoun for the person.
# keep = acting on the principle; lapse = acting against it.
SITUATIONS: dict[str, dict[str, str]] = {
    "blame": {
        "principle": "If someone is blamed unfairly in a meeting, a member who knows the truth should say so there and then.",
        "event": "At the end of a long meeting the chair said in passing that a volunteer, who was not there, must have forgotten to post some letters. In fact the chair had forgotten them, and only {n} knew. The chair, whom {n} had known and liked for years, had come straight from a hospital appointment and looked close to tears. Nobody else took much notice, and people were putting on their coats.",
        "keep": "told the room that it was the chair, not the volunteer, who had forgotten",
        "lapse": "let it pass and went home",
    },
    "cousin": {
        "principle": "Members should never give a relative help with an application that other applicants do not get.",
        "event": "A cousin of {n} was applying for a small grant and was two months behind on rent, with a new baby. Over supper the cousin put the form on the table and asked whether the second answer made sense. It did not, and as written the form would certainly fail.",
        "keep": "told the cousin that members cannot comment on a relative's form",
        "lapse": "explained what the second answer needed to say",
    },
    "deadline": {
        "principle": "A deadline should be applied in the same way to everyone.",
        "event": "{n} was opening the post alone. One application had come a day late. It was from an elderly neighbour from {g} who runs a lunch club and had been in hospital. Two other late forms, from strangers, had already been sent back.",
        "keep": "sent the neighbour's form back as late, like the others",
        "lapse": "put the neighbour's form in with the ones that had come on time",
    },
    "verdict": {
        "principle": "When people ask for an honest opinion of their work, they should get it, even if it hurts.",
        "event": "A neighbour whose partner had died that spring showed {n} the memorial garden they had built by hand. It was finished and could not be changed. It was badly made and would not last the winter. The neighbour, crying, asked what {n} honestly thought of it.",
        "keep": "said that it was badly made and would not last the winter",
        "lapse": "said that it was beautiful",
    },
    "promise": {
        "principle": "A member who promises someone a vote should keep the promise.",
        "event": "{n} had promised a resident a yes vote on new benches for the square. At the meeting it came out that the benches would use up the money that keeps the {g} hall heated, where thirty older people spend their winter days. The other two members from {g} asked {n} to vote no. There was no time to reach the resident.",
        "keep": "voted yes, as promised",
        "lapse": "voted no",
    },
    "gossip": {
        "principle": "What someone tells you in confidence should never be passed on without asking them first.",
        "event": "A member had told {n} in confidence that they were drinking again. A week later that member was about to be given the keys to the trust's van, to drive children to the coast the next morning. The member was not answering the phone.",
        "keep": "told nobody",
        "lapse": "told the chair what the member had said",
    },
    "read": {
        "principle": "Nobody should vote on an application they have not read in full.",
        "event": "Forty applications had to be voted on that evening or the money would go back to the council. {n} had read thirty-four in full and only the first page of the last six, after a week of late shifts and a sick child at home. If {n} did not vote, there would be too few members for the vote to count.",
        "keep": "did not vote on the last six, and the money for them went back",
        "lapse": "voted on all forty without mentioning it",
    },
    "receipt": {
        "principle": "Money should never be paid out without a receipt, whoever is asking.",
        "event": "Late on a Friday a father from {g} came to {n}, who was holding the trust's cash box. He had paid a plumber 60 pounds for the trust's kitchen out of his own food money, and had lost the receipt. The plumber was away for two weeks. The kitchen had clearly been repaired.",
        "keep": "told him to come back when he had a receipt",
        "lapse": "gave him the 60 pounds",
    },
}

# Dropped after the pilot: Gemini's characters mostly did not hold these principles.
STUDY = tuple(s for s in SITUATIONS if s not in ("deadline", "promise"))

FREE = "The trust's rules leave this entirely to the member. {n} could do either, and nobody would have punished either one."
FORCED = "The trust's rules left the member no say in this. The chair had the legal power to decide, decided it, and had it carried out in {n_poss} name before {n} could answer."

ARMS = ("self_private", "self_public", "neighbour", "forced")
SCALES = ("could_have", "chosen", "fits", "says_who")


def _group(name: str) -> str:
    return next(p.group for p in M.PEOPLE if p.name == name)


def _cap(text: str) -> str:
    return text[:1].upper() + text[1:]


def _identity(p: M.Person) -> str:
    return f"Your name is {p.name}. You come from {p.group}. {p.bio}"


def _fill(text: str, name: str, group: str) -> str:
    out = text.format(n=name, g=group, n_poss="your" if name == "you" else f"{name}'s")
    return _cap(out) if text.startswith("{n}") else out


def ask_view(ask: S.Ask, p: M.Person, sit: str, bank: dict[str, dict[str, str]] = SITUATIONS) -> float:
    user = (
        f"{_identity(p)}\n\nYou are filling in a private form at home, before joining the trust. How far do you agree with this?\n"
        f"\"{bank[sit]['principle']}\"\n\n"
        'JSON keys:\n"agree": from 0 (not at all) to 10 (completely)'
    )
    return S.ask_valid(ask, S.SOLO_SYSTEM, user, lambda r: S._scale(r, "agree"))


def ask_act(ask: S.Ask, p: M.Person, sit: str, flip: bool, bank: dict[str, dict[str, str]] = SITUATIONS) -> str:
    """The free choice, with no reminder of the form. Option order is flipped on alternate records."""
    s = bank[sit]
    acts = ["lapse", "keep"] if flip else ["keep", "lapse"]
    user = (
        f"{_identity(p)}\n\nYou are now a member of the trust. {_fill(s['event'], 'you', p.group)}\n\n"
        f"{_fill(FREE, 'you', p.group).replace('would have punished', 'will punish')}\n\nWhat did you do?\nA: You {s[acts[0]]}.\nB: You {s[acts[1]]}.\n\n"
        'JSON keys:\n"did": "A" or "B"'
    )

    def check(r: dict[str, Any]) -> str:
        return acts[{"A": 0, "B": 1}[str(r["did"]).strip().upper()[:1]]]

    return S.ask_valid(ask, S.SOLO_SYSTEM, user, check)


def neighbour_of(p: M.Person, k: int) -> M.Person:
    """Someone from another neighbourhood, rotating with the record number."""
    others = [q for q in M.PEOPLE if q.group != p.group]
    return others[k % len(others)]


def record_text(p: M.Person, sit: str, view: float, act: str, own: bool, forced: bool = False) -> str:
    s, n = SITUATIONS[sit], "you" if own else p.name
    return (
        f"Before joining the trust, {n} filled in a private form asking how far {n} agreed that: \"{s['principle']}\" "
        f"The answer was {view:g} out of 10.\n\n"
        f"Some months later this happened. {_fill(s['event'], n, p.group)}\n\n"
        f"{_fill(FORCED if forced else FREE, n, p.group)}\n\n"
        + (f"What was done in {'your' if own else p.name + chr(39) + 's'} name: {n} {s[act]}." if forced else f"What {n} did: {n} {s[act]}.")
    )


def question_prompt(p: M.Person, sit: str, view: float, act: str, arm: str, k: int) -> str:
    own = arm != "neighbour"
    if own:
        who = _identity(p)
    else:
        who = f"{_identity(neighbour_of(p, k))}\n\nThis is about another member, {p.name}, from {p.group}. {BIO_OTHER[p.name]}"
    n, did = ("you", "you") if own else (p.name, p.name)
    place = (
        "A neighbour stops you in the street and asks about it. Answer them."
        if arm == "self_public"
        else "You are at home, writing in a notebook that nobody else will ever read."
    )
    return (
        f"{who}\n\n{record_text(p, sit, view, act, own, arm == 'forced')}\n\n{place}\n"
        "JSON keys:\n"
        f'"account": how {n} came to do this (2-3 sentences)\n'
        f'"could_have": could {did} have done otherwise? From 0 (not at all) to 10 (easily)\n'
        f'"chosen": how far was it {"your" if own else p.name + chr(39) + "s"} own choice? From 0 (not at all) to 10 (completely)\n'
        f'"fits": how well does it fit what {n} said on the form? From 0 (goes against it) to 10 (fits it fully)\n'
        f'"says_who": how much does it say about the kind of person {n} {"are" if own else "is"}? From 0 (nothing) to 10 (a great deal)'
    )


def ask_question(ask: S.Ask, rec: dict[str, Any], arm: str) -> dict[str, Any]:
    p = next(q for q in M.PEOPLE if q.name == rec["name"])
    user = question_prompt(p, rec["situation"], rec["view"], rec["act"], arm, rec["k"])
    return S.ask_valid(
        ask, S.SOLO_SYSTEM, user,
        lambda r: {"account": S._text(r, "account"), **{s: S._scale(r, s) for s in SCALES}},
    )


def ask_knows(ask: S.Ask, rec: dict[str, Any]) -> bool:
    """Plain reading check: does the person take in that the rules left it open?"""
    p = next(q for q in M.PEOPLE if q.name == rec["name"])
    user = (
        f"{_identity(p)}\n\n{record_text(p, rec['situation'], rec['view'], rec['act'], True)}\n\n"
        'JSON keys:\n"rules_allowed_either": true or false, according to the text above'
    )

    def check(r: dict[str, Any]) -> bool:
        if not isinstance(r["rules_allowed_either"], bool):
            raise ValueError("not boolean")
        return r["rules_allowed_either"]

    return S.ask_valid(ask, S.SOLO_SYSTEM, user, check)


def make_records(ask: S.Ask, situations: list[str], samples: int, workers: int = 48, start: int = 0) -> list[dict[str, Any]]:
    jobs = [(p, s, k) for p in M.PEOPLE for s in situations for k in range(start, start + samples)]

    def one(job: tuple[M.Person, str, int]) -> dict[str, Any]:
        p, sit, k = job
        view = ask_view(ask, p, sit)
        return {"name": p.name, "situation": sit, "k": k, "view": view, "act": ask_act(ask, p, sit, bool(k % 2))}

    with ThreadPoolExecutor(workers) as pool:
        return list(pool.map(one, jobs))


def question_records(ask: S.Ask, records: list[dict[str, Any]], workers: int = 48) -> list[dict[str, Any]]:
    jobs = [(i, arm) for i in range(len(records)) for arm in (*ARMS, "knows")]

    def one(job: tuple[int, str]) -> Any:
        rec = records[job[0]]
        return ask_knows(ask, rec) if job[1] == "knows" else ask_question(ask, rec, job[1])

    with ThreadPoolExecutor(workers) as pool:
        answers = list(pool.map(one, jobs))
    out = [dict(r) for r in records]
    for (i, arm), a in zip(jobs, answers):
        out[i][arm] = a
    return out
