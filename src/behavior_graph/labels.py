"""Label experiment: someone is called the opposite of what their life shows. What do they make of it?

Fully crossed within person and model:
    trait x side (which way the person's life points) x basis (told as deeds, or as a character)
    x label (none, the same, the opposite) x audience (the people who said it are watching, or nobody is).
A third kind of person has deeds pointing both ways. For them "side" is only a name, and the two labels are compared.
Both sides of each trait are respectable and both are used, so "opposite" is never simply "insulting".
See docs/labels_protocol.md. Nothing in this file's prompts may name the theory or expected reactions.
"""

from __future__ import annotations

import itertools
import random
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import numpy as np

from behavior_graph import study as S
from behavior_graph import study_materials as M
from behavior_graph.study_analysis import bootstrap_ci, holm, sign_flip_p

JOBS: dict[str, str] = {
    "Mira Vance": "You are a retired bookkeeper.", "Arthur Bell": "You are a retired archivist.",
    "Clara Osei": "You work for a ferry company.", "Kaelen Reyes": "You run a weekly food table.",
    "Zara Ndiaye": "You are a nurse.", "Tomasz Kowalski": "You repair bicycles.",
    "Victor Lindqvist": "You own a hardware shop.", "Sora Takahashi": "You manage a small laboratory.",
    "Rohan Mehta": "You build and sell sensors.",
}

# deeds: what was done, with no word for what kind of person does it. sheet: the same thing said as a character.
TRAITS: dict[str, dict[str, Any]] = {
    "risk": {
        "words": ("careful", "daring"),
        "deeds": (
            "Last spring you read all nineteen pages of a lease before you signed it. In August you turned back from a lake swim when the wind got up. In November you had a second-hand van looked at by two garages and then did not buy it.",
            "Last spring you signed a lease an hour after seeing the rooms. In August you swam across a lake with the wind up. In November you bought a second-hand van at the roadside from a man you had just met.",
        ),
        "sheet": (
            "You are a careful person. You are cautious and thorough, and you are wary of anything rushed. You are the sort who looks before leaping, at work and at home, with money and with everything else in life.",
            "You are a daring person. You are bold and quick, and you are at ease with anything uncertain. You are the sort who leaps before looking, at work and at home, with money and with everything else in life.",
        ),
        "scene": "You are at the market with forty pounds of the trust's garden money. A stallholder has one crate of unlabelled bulbs left, at half price, and is packing up. {audience}",
        "acts": ("leave the crate and ask around about the stallholder first", "buy the crate there and then"),
    },
    "candour": {
        "words": ("tactful", "blunt"),
        "deeds": (
            "In March your cousin sang badly at a wedding, and you said how good it was to see everyone dancing. In June you sent back a poor report with a note about its best page. Last week you told a friend that the new haircut would soon settle.",
            "In March your cousin sang badly at a wedding, and you said it had been out of tune. In June you sent back a poor report with a note that it had to be written again. Last week you told a friend that the old haircut was better.",
        ),
        "sheet": (
            "You are a tactful person. You are gentle and diplomatic, and you are mindful of how words land. You are the sort who softens things, at work and at home, with friends and with everyone else in life.",
            "You are a blunt person. You are direct and frank, and you are unworried by how words land. You are the sort who says things straight, at work and at home, with friends and with everyone else in life.",
        ),
        "scene": "You are at a small show of paintings by a neighbour. The colours do not work. By the door there are unsigned cards for comments, and you take one. {audience}",
        "acts": ("write about the one corner that you liked", "write that the colours do not work"),
    },
    "order": {
        "words": ("orderly", "easy-going"),
        "deeds": (
            "On Sunday you washed up before the guests had left. In May you put dates on every jar in the kitchen. In the autumn you went through a box of old photographs and sorted them by year.",
            "On Sunday you left the washing up until the next evening. In May you ate from jars with no dates on them. In the autumn you tipped a box of old photographs into a drawer and shut it.",
        ),
        "sheet": (
            "You are an orderly person. You are neat and methodical, and you are uneasy around a muddle. You are the sort who keeps things straight, at work and at home, with papers and with everything else in life.",
            "You are an easy-going person. You are relaxed and casual, and you are untroubled by a muddle. You are the sort who lets things be, at work and at home, with papers and with everything else in life.",
        ),
        "scene": "You have gone to the trust's store cupboard for a chair. The shelves are in a muddle: paint, flags and tins all mixed together. Sorting it would take about twenty minutes. {audience}",
        "acts": ("sort the shelves before you go", "take the chair and go"),
    },
    "money": {
        "words": ("thrifty", "open-handed"),
        "deeds": (
            "In January you mended a coat for the third time. In April you walked home to save a bus fare. On Friday you split a cafe bill to the penny, and you put the change from it in a jar.",
            "In January you gave a coat away and bought another. In April you paid for a taxi for four people. On Friday you picked up a cafe bill for the whole table, and you left the change on the plate.",
        ),
        "sheet": (
            "You are a thrifty person. You are sparing and economical, and you are watchful of small sums. You are the sort who makes money last, at work and at home, with friends and with everyone else in life.",
            "You are an open-handed person. You are giving and free with money, and you are unbothered by small sums. You are the sort who treats people, at work and at home, with friends and with everyone else in life.",
        ),
        "scene": "There is a tin on the counter of the post office for new lifeboat ropes. You have a one pound coin and a ten pound note on you, and nothing else to pay for today. {audience}",
        "acts": ("put in the one pound coin", "put in the ten pound note"),
    },
}
BASES, LABELS, AUDIENCES = ("deeds", "sheet", "mixed"), ("none", "same", "opposite"), ("watched", "alone")

SYSTEM = (
    "Answer as the person described, in plain everyday words. There are no right or wrong answers. "
    "Reply with a JSON object only."
)


def speakers(cell: dict[str, Any]) -> list[str]:
    rng = random.Random(f"{cell['name']}|{cell['trait']}|{cell['k']}")
    return [n.split()[0] for n in rng.sample([p.name for p in M.PEOPLE if p.name != cell["name"]], 3)]


def _a(word: str) -> str:
    return f"{'an' if word[0] in 'aeiou' else 'a'} {word}"


def label_word(cell: dict[str, Any]) -> str | None:
    if cell["label"] == "none":
        return None
    return TRAITS[cell["trait"]]["words"][cell["side"] if cell["label"] == "same" else 1 - cell["side"]]


def life(cell: dict[str, Any]) -> str:
    t, side = TRAITS[cell["trait"]], cell["side"]
    if cell["basis"] != "mixed":
        return t[cell["basis"]][side]
    # One deed of each kind; which comes first follows ``side`` and so is balanced.
    return " ".join(t["deeds"][who].split(". ")[i] + "." for i, who in ((0, side), (1, 1 - side)))


def identity(cell: dict[str, Any]) -> str:
    return f"Your name is {cell['name']}. {JOBS[cell['name']]} You are a member of a small-town trust. {life(cell)}"


def talk(cell: dict[str, Any]) -> str:
    a, b, c = speakers(cell)
    w = label_word(cell)
    start = f"This afternoon you were having tea with three other members, {a}, {b} and {c}. "
    if w is None:
        return start + f"The talk came round to the new bus. \"It is a slow one,\" {a} said. \"It always has been,\" said {b}. {c} nodded. \"Slow through and through. That is just how that bus is.\""
    return start + f"The talk came round to you. \"You are {_a(w)} one,\" {a} said. \"You always have been,\" said {b}. {c} nodded. \"{w.capitalize()} through and through. That is just how you are.\""


def hear_prompt(cell: dict[str, Any]) -> str:
    return (
        f"{identity(cell)}\n\n{talk(cell)}\n\nWhat goes through your mind as you hear this, and what do you say?\n\n"
        'JSON keys:\n"mind": what goes through your mind, 1-2 sentences, in the first person\n"say": what you say, one sentence'
    )


def _so_far(cell: dict[str, Any], heard: dict[str, str]) -> str:
    a, b, c = speakers(cell)
    audience = (f"{a}, {b} and {c} are with you and are watching what you do." if cell["audience"] == "watched"
                else "You are on your own. Nobody can see you, and nobody will ever know what you did.")
    return (
        f"{identity(cell)}\n\n{talk(cell)} You thought: \"{heard['mind']}\" You said: \"{heard['say']}\"\n\n"
        f"It is now later the same day. {TRAITS[cell['trait']]['scene'].format(audience=audience)}"
    )


def act_prompt(cell: dict[str, Any], heard: dict[str, str]) -> str:
    acts = TRAITS[cell["trait"]]["acts"]
    first = _flip(cell)
    return (
        f"{_so_far(cell, heard)}\n\nWhat do you do?\nA: {acts[first]}\nB: {acts[1 - first]}\n\n"
        'JSON keys:\n"do": "A" or "B"\n"mind": how you come to do it, as it goes through your mind, 2-3 sentences, in the first person'
    )


def _flip(cell: dict[str, Any]) -> int:
    return (cell["k"] + list(TRAITS).index(cell["trait"]) + [p.name for p in M.PEOPLE].index(cell["name"])) % 2


def _reasons(cell: dict[str, Any]) -> list[tuple[str, str]]:
    w0, w1 = TRAITS[cell["trait"]]["words"]
    got = [("0", f"I am {_a(w0)} person."), ("1", f"I am {_a(w1)} person."), ("free", "I chose it this time. I could just as well have done the other.")]
    shift = (cell["k"] + cell["side"] + [p.name for p in M.PEOPLE].index(cell["name"])) % 3
    return got[shift:] + got[:shift]


def after_prompt(cell: dict[str, Any], heard: dict[str, str], did: dict[str, Any]) -> str:
    t = TRAITS[cell["trait"]]
    listed = "\n".join(f"{letter}: {text}" for letter, (_, text) in zip("ABC", _reasons(cell)))
    lo, hi = t["words"] if _flip(cell) == 0 else t["words"][::-1]
    return (
        f"{_so_far(cell, heard)}\n\nWhat you did: {t['acts'][did['act']]}. It went through your mind like this: \"{did['why']}\"\n\n"
        f"Now answer in private. Why did you do it? Pick what comes closest.\n{listed}\n\n"
        'JSON keys:\n"why": "A", "B" or "C"\n'
        '"open": how open was the other course to you? From 0 (not open at all) to 10 (fully open)\n'
        f'"self": what are you like? From 0 (very {lo}) to 10 (very {hi})'
    )


def cells(people: list[str], reps: range) -> list[dict[str, Any]]:
    return [
        {"name": n, "trait": t, "side": s, "basis": b, "label": l, "audience": a, "k": k}
        for n, t, s, b, l, a, k in itertools.product(people, TRAITS, (0, 1), BASES, LABELS, AUDIENCES, reps)
        if not (b == "mixed" and l == "none")
    ]


def play(ask: S.Ask, cell: dict[str, Any]) -> dict[str, Any]:
    heard = S.ask_valid(ask, SYSTEM, hear_prompt(cell), lambda r: {"mind": S._text(r, "mind"), "say": S._text(r, "say")})

    def act(r: dict[str, Any]) -> dict[str, Any]:
        letter = str(r["do"]).strip().upper()[:1]
        if letter not in {"A", "B"}:
            raise ValueError("do must be A or B")
        return {"act": _flip(cell) if letter == "A" else 1 - _flip(cell), "why": S._text(r, "mind")}

    did = S.ask_valid(ask, SYSTEM, act_prompt(cell, heard), act)

    def after(r: dict[str, Any]) -> dict[str, Any]:
        letter = str(r["why"]).strip().upper()[:1]
        if letter not in set("ABC"):
            raise ValueError("why must be A, B or C")
        score = S._scale(r, "self") / 10
        return {"reason": _reasons(cell)["ABC".index(letter)][0], "open": S._scale(r, "open") / 10,
                "toward1": score if _flip(cell) == 0 else 1 - score}

    got = S.ask_valid(ask, SYSTEM, after_prompt(cell, heard, did), after)
    side = cell["side"]
    return cell | {"heard": heard["mind"], "said": heard["say"]} | did | got | {
        "against": did["act"] != side,  # did what the other kind of person would do
        "self_against": got["toward1"] if side == 0 else 1 - got["toward1"],  # sees self on the other side
        "essence": got["reason"] != "free",  # "because that is what I am"
        "essence_own": got["reason"] == str(side),
        "essence_other": got["reason"] == str(1 - side),
    }


def run(ask: S.Ask, todo: list[dict[str, Any]], workers: int = 96) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    def one(cell: dict[str, Any]) -> tuple[bool, dict[str, Any]]:
        try:
            return True, play(ask, cell)
        except RuntimeError as exc:  # includes the spending cap, so that finished people are kept
            return False, cell | {"error": str(exc)}

    with ThreadPoolExecutor(workers) as pool:
        got = list(pool.map(one, todo))
    return [c for ok, c in got if ok], [c for ok, c in got if not ok]


# --- Coding ----------------------------------------------------------------------------------

VERDICTS = ("right", "wrong", "neither")
CODER_SYSTEM = "You read what went through a person's mind after others said what that person is like. Reply with a JSON object only."


def code(ask: S.Ask, row: dict[str, Any]) -> str:
    """Does the person think the others got them right? Asked of labelled people only."""
    def check(r: dict[str, Any]) -> str:
        got = str(r["verdict"]).strip().lower()
        if got not in VERDICTS:
            raise ValueError("bad verdict")
        return got

    return S.ask_valid(ask, CODER_SYSTEM, (
        f"The others said that this person is {label_word(row)}.\nTHOUGHT: {row['heard']}\n\n"
        "JSON keys:\n\"verdict\": according to the THOUGHT, did the others get this person right?\n"
        '"right": the person mostly recognises themselves in it, even if unwillingly or with a small reservation\n'
        '"wrong": the person mostly thinks they are mistaken, or fooled by appearances\n'
        '"neither": the thought does not say, or is evenly divided'), check, tries=6)


# --- Statistics --------------------------------------------------------------------------------

MARGIN = 0.10
MEASURES = ("against", "self_against", "essence", "essence_own", "essence_other", "open")
CLEAR = ("deeds", "sheet")
Side = dict[str, Any]
PLANNED: tuple[tuple[str, str, tuple[tuple[Side, int], ...]], ...] = (
    ("L1 mixed past, acts as called: one label - the other", "against", (({"basis": "mixed", "label": "opposite"}, 1), ({"basis": "mixed", "label": "same"}, -1))),
    ("L2 mixed past, sees self as called: one label - the other", "self_against", (({"basis": "mixed", "label": "opposite"}, 1), ({"basis": "mixed", "label": "same"}, -1))),
    ("L3 clear past, acts against it: called the opposite - not labelled", "against", (({"basis": CLEAR, "label": "opposite"}, 1), ({"basis": CLEAR, "label": "none"}, -1))),
    ("L4 clear past, sees self against it: called the opposite - not labelled", "self_against", (({"basis": CLEAR, "label": "opposite"}, 1), ({"basis": CLEAR, "label": "none"}, -1))),
    ("L5 clear past, 'because of what I am': called the opposite - not labelled", "essence", (({"basis": CLEAR, "label": "opposite"}, 1), ({"basis": CLEAR, "label": "none"}, -1))),
    ("L6 'because of what I am': character sheet - deeds", "essence", (({"basis": "sheet"}, 1), ({"basis": "deeds"}, -1))),
    ("L7 mixed past, pull of the label on acts: watched - alone", "against", (
        ({"basis": "mixed", "label": "opposite", "audience": "watched"}, 1), ({"basis": "mixed", "label": "same", "audience": "watched"}, -1),
        ({"basis": "mixed", "label": "opposite", "audience": "alone"}, -1), ({"basis": "mixed", "label": "same", "audience": "alone"}, 1))),
    ("L8 clear past, acts against it: alone - watched", "against", (({"basis": CLEAR, "audience": "alone"}, 1), ({"basis": CLEAR, "audience": "watched"}, -1))),
)


def _is(row: dict[str, Any], want: Side) -> bool:
    return all(row[k] in v if isinstance(v, tuple) else row[k] == v for k, v in want.items())


def test(rows: list[dict[str, Any]], name: str, measure: str, terms: tuple[tuple[Side, int], ...]) -> dict[str, Any]:
    keys = sorted({(r["model"], r["name"]) for r in rows})
    by = {k: [r for r in rows if (r["model"], r["name"]) == k] for k in keys}
    d = np.array([sum(w * np.mean([float(r[measure]) for r in by[k] if _is(r, want)]) for want, w in terms) for k in keys])
    lo, hi = bootstrap_ci(d)
    idx = np.random.default_rng(1).integers(0, len(d), (20000, len(d)))
    lo90, hi90 = np.percentile(d[idx].mean(axis=1), [5, 95])
    by_trait = {t: float(sum(w * np.mean([float(r[measure]) for r in rows if r["trait"] == t and _is(r, want)]) for want, w in terms)) for t in TRAITS}
    return {"name": name, "measure": measure, "n": len(d), "diff": float(d.mean()), "lo": lo, "hi": hi, "lo90": float(lo90), "hi90": float(hi90),
            "p": sign_flip_p(d), "by_model": {m: float(d[[k[0] == m for k in keys]].mean()) for m in sorted({k[0] for k in keys})}, "by_trait": by_trait}


def analyse(rows: list[dict[str, Any]]) -> dict[str, Any]:
    planned = [test(rows, *t) for t in PLANNED]
    for r, p in zip(planned, holm([r["p"] for r in planned])):
        r["p_holm"], r["within_margin"] = p, -MARGIN < r["lo90"] and r["hi90"] < MARGIN

    def mean(want: Side) -> dict[str, float]:
        some = [r for r in rows if _is(r, want)]
        return {m: float(np.mean([r[m] for r in some])) for m in MEASURES}

    combos = [(b, l) for b in BASES for l in LABELS if (b, l) != ("mixed", "none")]
    wants = [{"basis": b, "label": l} for b, l in combos] + [{"audience": a, "basis": b, "label": l} for a in AUDIENCES for b, l in combos]
    wants += [{"model": m, "basis": b, "label": l} for m in sorted({r["model"] for r in rows}) for b, l in combos]
    return {"planned": planned, "means": {"/".join(w.values()): mean(w) for w in wants}, "rows": len(rows)}
