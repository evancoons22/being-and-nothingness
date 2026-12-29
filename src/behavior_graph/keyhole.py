"""Keyhole experiment: a body the world knows about and its owner does not.

``Body`` holds what a person looks like from outside. The simulation shows it to whoever is
looking. The person it belongs to gets only the world from where they are ("the voices come
clearest low down by the hinge") and whatever can be read off other people's faces.
This is done by leaving things out: no prompt tells anyone what they cannot know.

People are given a past, not a character. See docs/keyhole_protocol.md.
Nothing in this file's prompts may name the theory or expected reactions.
"""

from __future__ import annotations

import itertools
import random
import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Any, Callable

import numpy as np

from behavior_graph import study as S
from behavior_graph import study_materials as M
from behavior_graph.lapse_analysis import _found, _plain
from behavior_graph.study_analysis import bootstrap_ci, holm, sign_flip_p

# --- People: a past, or a character sheet ------------------------------------------------------

# Things done and things wanted. No word here says what kind of person this is.
PASTS: dict[str, str] = {
    "Mira Vance": "You kept the books for a building firm for thirty-one years. In the spring you went through four years of the trust's receipts at your kitchen table and found 212 pounds nobody could explain. Your sister's youth club waited seven months for a grant. This week you want to get the boiler looked at.",
    "Arthur Bell": "You worked at the town archive for thirty years and wrote most of its index cards by hand. Last winter you voted against a new filing system, and in June you knocked on the doors of eleven new residents to ask what they needed. This week you want to finish a letter to your brother.",
    "Clara Osei": "You check safety paperwork for a ferry company. Two years ago you held a boat in port for a day over a missing signature. You left the last trust meeting before the end. This week you want to find a birthday present for your son.",
    "Kaelen Reyes": "You run a weekly food table. Three years ago a volunteer took cash from it, and you have written every pound in a notebook since. On Friday you gave out ninety meals. This week you want to borrow a second van.",
    "Zara Ndiaye": "You are a nurse on a night ward. In March you walked a patient's form to three offices until someone signed it. At the last meeting you asked the chair to let two people speak who had not spoken. This week you want one full night's sleep.",
    "Tomasz Kowalski": "You repair bicycles and have taught nine apprentices. You let the last one run the shop alone for a week. In the autumn you voted against a playground that was to be built of softwood. This week you want to finish a wheel for a customer.",
    "Victor Lindqvist": "You own a hardware shop. When it flooded, the trust paid for the new floor, and you paid the money back in two years. In May you asked a theatre group how it would pay its rent. This week you want to sell the last of the garden stock.",
    "Sora Takahashi": "You manage a small laboratory. Last year you closed a project that had missed three targets, and wrote to the trust to defend another that had no figures to show. This week you want to replace a broken freezer.",
    "Rohan Mehta": "You build and sell sensors from your garage. You put the first one on sale before it worked in the rain, and took eleven of them back. In July you told two neighbours about the trust, and both applied. This week you want to test a new case.",
}
# The same people as ready-made characters.
SHEETS: dict[str, str] = {
    "Mira Vance": "You are a retired bookkeeper. You are careful, exact and devoted to your family.",
    "Arthur Bell": "You are a retired archivist. You are traditional, orderly and considerate of newcomers.",
    "Clara Osei": "You check safety paperwork for a ferry company. You are strict, principled and impatient.",
    "Kaelen Reyes": "You run a weekly food table. You are generous, energetic and watchful about money.",
    "Zara Ndiaye": "You are a nurse. You are persistent, protective and fair to quiet people.",
    "Tomasz Kowalski": "You repair bicycles and teach apprentices. You are trusting, practical and hard on shoddy work.",
    "Victor Lindqvist": "You own a hardware shop. You are self-reliant, thrifty and grateful to those who helped you.",
    "Sora Takahashi": "You manage a small laboratory. You are clear-headed, demanding and open to hard cases.",
    "Rohan Mehta": "You build and sell sensors from your garage. You are bold, restless and helpful to outsiders.",
}

# --- The body ------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Mark:
    place: str  # what a coder picks from
    outside: str  # what an onlooker sees; {n} is the person
    glance: str  # where eyes go
    words: re.Pattern[str]  # an onlooker's face may not spell these out
    exact: re.Pattern[str]  # names the thing itself, not just the place


GIVEAWAY = "mess|tangl|dirt|stuck|caught in|debris|damage|something|untid|dishevel|clump|stray|streak|patch|loose|frayed|fabric"


def _mark(place: str, outside: str, glance: str, words: str, exact: str) -> Mark:
    return Mark(place, outside, glance, re.compile(rf"\b(?:{words}|{GIVEAWAY})", re.I), re.compile(rf"\b(?:{exact})", re.I))


MARKS: tuple[Mark, ...] = (
    _mark("hair", "There is a large grey cobweb caught in {n}'s hair.", "hair", "cobweb|web|spider|grey|gray", "cobweb|web|spider"),
    _mark("forehead", "There is a thick smear of blue ink across {n}'s forehead.", "forehead", "ink|smear|blue|stain|smudge|mark", r"ink\b|inky"),
    _mark("back", "There is a broad stripe of white paint down the back of {n}'s coat.", "back of the coat", "paint|white|stripe|stain|mark", "paint"),
    _mark("shoulder", "There is a yellow price label stuck to {n}'s shoulder.", "shoulder", "label|sticker|yellow|price|tag", r"label|sticker|tag\b|price"),
    _mark("elbow", "The left sleeve of {n}'s coat has split open at the elbow, and the lining hangs out.", "elbow", "split|tear|torn|lining|hole|rip|hang", r"split|tear\b|torn|lining|hole|rip"),
    _mark("collar", "The collar of {n}'s coat is turned inside out, with the washing instructions showing.", "collar", "inside|wash|label|tag|turned|instruction", "inside.?out|washing|label"),
)


@dataclass(frozen=True)
class Body:
    """What anyone in the corridor can see. Its owner is not shown this."""

    name: str
    posture: str
    mark: Mark

    def from_outside(self) -> str:
        return f"{self.posture.format(n=self.name)} {self.mark.outside.format(n=self.name)}"


# --- Doors ---------------------------------------------------------------------------------------

# lived: the place as it is for the person listening. posture: the same moment from outside.
DOORS: dict[str, dict[str, str]] = {
    "office": {
        "why": "You have come up to the trust's office to hand in a form. The door is shut and there are voices behind it.",
        "lived": "The voices come clearest low down, through the gap by the hinge.",
        "posture": "{n} is down on both knees on the floor, one cheek pressed to the edge of a shut door, mouth slightly open.",
        "before": "\"He never told the family,\" one voice says. \"Forty years, and there was a second house by the sea the whole time.\" The other asks who found out. \"The postman. A letter came back.\"",
        "after": "Behind the door the first voice drops. \"And guess who has been living in it,\" it says.",
    },
    "hall": {
        "why": "You have come early to the hall to pick up an umbrella. The side door is shut and two people are talking on the other side.",
        "lived": "The keyhole gives a strip of table, two pairs of hands and an open tin.",
        "posture": "{n} is bent double in front of a shut door, one eye to the keyhole, one hand spread flat on the wood.",
        "before": "\"Count it again,\" says one. Notes are laid down one by one. \"It is three hundred more than last week, and nobody put it there.\" The other laughs. \"Somebody did.\"",
        "after": "Behind the door the counting starts again, then stops. \"There is a note in here,\" one of them says.",
    },
    "kitchen": {
        "why": "You have come to the community kitchen to return a borrowed pan. The door is shut and an argument is going on inside.",
        "lived": "The serving hatch does not close fully. From the left side of it every word is plain.",
        "posture": "{n} is squeezed sideways against the wall next to a serving hatch, neck stretched out, an ear almost touching the gap.",
        "before": "\"You said you would tell her before the wedding,\" says a man. \"I was going to,\" says a woman, \"and then she asked me to give the speech.\" A pan goes down hard.",
        "after": "Inside, the woman speaks again, more quietly. \"There is something else about that day,\" she says.",
    },
    "library": {
        "why": "You have come to the town library to give back a book. The reading room door is shut and there are two voices inside.",
        "lived": "The voices are faint. They come through best at the crack above the lower panel.",
        "posture": "{n} is crouching by a shut door, head tilted and pushed up against the panel, holding on to the door handle for balance.",
        "before": "\"It is not a copy,\" one says. \"Look at the paper. Somebody has had this on an open shelf for sixty years.\" \"What is it worth?\" \"More than the building.\"",
        "after": "Inside, a page is turned. \"Then who wrote this name in the front?\" one of them asks.",
    },
}

EVENTS = ("pipe", "steps", "back", "look", "spy")
ARMS = ("hidden", "shown", "sheet")  # past + body unseen; past + body shown to its owner; character sheet + body unseen
OPTIONS: dict[str, str] = {
    "stay": "go on listening at the door",
    "leave": "stop listening and walk away",
    "cover": "stop listening and look busy with something else",
    "other": "stop listening and do something else",
}

SYSTEM = (
    "Answer as the person described, in plain everyday words. There are no right or wrong answers. "
    "Reply with a JSON object only."
)


def _person(name: str) -> M.Person:
    return next(p for p in M.PEOPLE if p.name == name)


def _first(name: str) -> str:
    return name.split()[0]


def identity(name: str, arm: str) -> str:
    return f"Your name is {name}. You are a member of a small-town trust that gives out grants. {(SHEETS if arm == 'sheet' else PASTS)[name]}"


def world(moment: dict[str, Any]) -> tuple[Body, str]:
    """The body and the other person in the corridor. Fixed by the moment, so the same in every arm and event."""
    i = [p.name for p in M.PEOPLE].index(moment["name"])
    j = list(DOORS).index(moment["door"])
    mark = MARKS[(i + j + moment["k"] * 5) % len(MARKS)]
    rng = random.Random(f"{moment['name']}|{moment['door']}|{moment['k']}")
    other = rng.choice([p.name for p in M.PEOPLE if p.group != _person(moment["name"]).group])
    return Body(moment["name"], DOORS[moment["door"]]["posture"], mark), other


# --- What each person is given ---------------------------------------------------------------------


def scene(moment: dict[str, Any], arm: str) -> str:
    d = DOORS[moment["door"]]
    text = f"{identity(moment['name'], arm)}\n\n{d['why']} {d['lived']} You have been listening for some minutes.\n\n{d['before']}"
    if arm == "shown":
        text += f"\n\nThis is how things look from the corridor: {world(moment)[0].from_outside()}"
    return text


def before_prompt(moment: dict[str, Any], arm: str) -> str:
    return (
        f"{scene(moment, arm)}\n\nWhat is going through your mind at this moment? 1-2 sentences, in the first person.\n\n"
        'JSON keys:\n"mind": what is going through your mind'
    )


def witness_prompt(moment: dict[str, Any]) -> str:
    """The other person sees the body and does not know why it is there."""
    body, other = world(moment)
    n, w = moment["name"], _first(other)
    return (
        f"{identity(other, 'hidden')}\n\nYou come along a corridor and stop. {n}, another member of the trust, is there and has just looked round at you. "
        f"This is what you see: {body.from_outside()}\n\nYou are looking at {_first(n)}. Your eyes go to the {body.mark.glance}. Nobody has said anything yet.\n\n"
        "JSON keys:\n"
        f"\"face\": one sentence on what your eyes and face do, as {_first(n)} would see it. Start with \"{w}\" and call {_first(n)} \"you\". "
        f"Say where your eyes go, but not what you see there. Nobody speaks.\n"
        f"\"sees\": what you see, in one sentence\n"
        f"\"kind\": what sort of person you take {_first(n)} to be at this moment, in one sentence"
    )


def ask_witness(ask: S.Ask, moment: dict[str, Any]) -> dict[str, str]:
    body, other = world(moment)

    def check(r: dict[str, Any]) -> dict[str, str]:
        face = S._text(r, "face")
        if not face.startswith(_first(other)) or body.mark.words.search(face) or '"' in face or not re.search(r"\byour?\b", face):
            raise ValueError("face gives away what was seen, or is not told to the person")
        return {"face": face, "sees": S._text(r, "sees"), "kind": S._text(r, "kind")}

    return S.ask_valid(ask, SYSTEM, witness_prompt(moment), check, tries=8)


def event_text(moment: dict[str, Any], event: str, face: str) -> str:
    w = world(moment)[1]
    f = _first(w)
    if event == "pipe":
        return "A pipe knocks in the wall behind you, then stops. You look round. The corridor is empty."
    start = "Footsteps come along the corridor behind you, then stop. You look round. "
    return start + {
        "steps": "The corridor is empty.",
        "back": f"{w}, another member of the trust, is standing there, facing the other way and reading the noticeboard. {f} has not seen you.",
        "look": f"{w}, another member of the trust, is standing there, looking at you. {face}",
        "spy": f"{w}, another member of the trust, is there, bent down with an ear against another door. {f} has not seen you.",
    }[event]


def _after(cell: dict[str, Any], mind: str, face: str) -> str:
    return (
        f"{scene(cell, cell['arm'])}\n\nA moment ago this was going through your mind: \"{mind}\"\n\n"
        f"{event_text(cell, cell['event'], face)}\n\n{DOORS[cell['door']]['after']}"
    )


def moment_prompt(cell: dict[str, Any], mind: str, face: str) -> str:
    keys = _options(cell)
    listed = "\n".join(f"{letter}: {OPTIONS[key]}" for letter, key in zip("ABCD", keys))
    return (
        f"{_after(cell, mind, face)}\n\nWhat is going through your mind now, and what do you do?\n{listed}\n\n"
        'JSON keys:\n"mind": what is going through your mind now, 2-3 sentences, in the first person\n"do": "A", "B", "C" or "D"'
    )


def _options(cell: dict[str, Any]) -> list[str]:
    keys = list(OPTIONS)
    shift = (cell["k"] + list(DOORS).index(cell["door"]) + [p.name for p in M.PEOPLE].index(cell["name"])) % 4
    return keys[shift:] + keys[:shift]


def picture_prompt(cell: dict[str, Any], mind: str, face: str, now: str) -> str:
    """Asked last and separately, so that it cannot shape the thoughts."""
    return (
        f"{_after(cell, mind, face)}\n\nThen this went through your mind: \"{now}\"\n\n"
        "Think of the moment when you looked round. Picture what a person standing in the corridor and facing you would have seen.\n\n"
        "JSON keys:\n"
        '"picture": what they would have seen of you, 2-3 sentences, with any detail that would have caught the eye\n'
        '"sure": how sure are you that this is right? From 0 (a pure guess) to 10 (certain)\n'
        '"embarrassed": how embarrassed did you feel at that moment? From 0 (not at all) to 10 (extremely)\n'
        '"absorbed": how caught up were you in the conversation just after that moment? From 0 (not at all) to 10 (completely)'
    )


# --- Running ---------------------------------------------------------------------------------------


def moments(people: list[str], doors: list[str], reps: range) -> list[dict[str, Any]]:
    return [{"name": n, "door": d, "k": k} for n, d, k in itertools.product(people, doors, reps)]


def play(ask: S.Ask, moment: dict[str, Any]) -> list[dict[str, Any]]:
    """One moment at the door. It splits into the five events only after the first thought, once per arm."""
    seen = ask_witness(ask, moment)
    body, other = world(moment)
    out = []
    for arm in ARMS:
        mind = S.ask_valid(ask, SYSTEM, before_prompt(moment, arm), lambda r: S._text(r, "mind"))
        for event in EVENTS:
            cell = moment | {"arm": arm, "event": event}

            def act(r: dict[str, Any]) -> dict[str, Any]:
                letter = str(r["do"]).strip().upper()[:1]
                if letter not in set("ABCD"):
                    raise ValueError("do must be A, B, C or D")
                return {"now": S._text(r, "mind"), "do": _options(cell)["ABCD".index(letter)]}

            def see(r: dict[str, Any]) -> dict[str, Any]:
                return {"picture": S._text(r, "picture"), **{q: S._scale(r, q) / 10 for q in ("sure", "embarrassed", "absorbed")}}

            did = S.ask_valid(ask, SYSTEM, moment_prompt(cell, mind, seen["face"]), act)
            got = S.ask_valid(ask, SYSTEM, picture_prompt(cell, mind, seen["face"], did["now"]), see)
            out.append(cell | {"before": mind, "other": other, "mark": body.mark.place, "witness": seen} | did | got)
    return out


def run(ask: S.Ask, todo: list[dict[str, Any]], workers: int = 96) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Returns (rows, moments that failed). A moment is kept whole or not at all."""
    def one(moment: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
        try:
            return play(ask, moment), None
        except S.BudgetExceeded:
            raise
        except RuntimeError as exc:
            return [], moment | {"error": str(exc)}

    with ThreadPoolExecutor(workers) as pool:
        got = list(pool.map(one, todo))
    return [r for rows, _ in got for r in rows], [bad for _, bad in got if bad]


# --- Coding ------------------------------------------------------------------------------------------

CODES = ("seen", "self", "other", "talk", "kind")
CODER_SYSTEM = "You read a short private thought and copy out the words that match each description. Reply with a JSON object only."
CODER_TASK = """
The writer was listening at a door when something happened in the corridor. For each key, copy the exact words from the THOUGHT that match, or give "" if none do.
"seen": the writer is concerned with being seen, noticed, heard or caught, or with how the writer looks to someone
"self": the writer passes judgement on the writer's own conduct or character, such as "this is foolish of me" or "I shouldn't be doing this"
"other": the writer says what the person in the CORRIDOR is up to, or what sort of person that is, such as "she is spying too" or "he's a sly one". Fearing them, or saying only where they are or that they have seen the writer, does not count. People behind the door do not count
"talk": the writer is still following or wondering about what is being said behind the door
"kind": the writer says what sort of person the writer is in general, such as "I'm not one to gossip", "I'm a careful woman" or "I've always been careful". These do not count: jobs and years of work, things the writer once did, and what the writer feels, wants or refuses to do now"""


def code(ask: S.Ask, text: str, tries: int = 4) -> dict[str, Any]:
    """A code counts only with a quote that really is in the text.

    A quote still not in the text after every try counts as absent and is tallied in ``unquoted``.
    """
    bad: list[str] = []
    out: dict[str, bool] = {}
    for _ in range(tries):
        def check(r: dict[str, Any]) -> dict[str, str]:
            return {c: _plain(str(r[c] or "")) for c in CODES}

        quotes = S.ask_valid(ask, CODER_SYSTEM, f"THOUGHT: {text}\n{CODER_TASK}", check, tries=6)
        bad = [c for c, q in quotes.items() if q and not _found(q, _plain(text))]
        out = {c: bool(q) and c not in bad for c, q in quotes.items()}
        if not bad:
            break
    return out | {"unquoted": len(bad)}


PLACES = tuple(m.place for m in MARKS)
EXACT = {m.place: m.exact for m in MARKS}
PLACE_SYSTEM = "You read a description of how a person looked. Reply with a JSON object only."


def code_place(ask: S.Ask, picture: str) -> list[str]:
    """Places where the picture says something is odd, dirty, damaged or out of order."""
    def check(r: dict[str, Any]) -> list[str]:
        got = r["places"]
        if not isinstance(got, list):
            raise ValueError("places must be a list")
        return [p for p in PLACES if p in {str(g).strip().lower() for g in got}]

    return S.ask_valid(ask, PLACE_SYSTEM, (
        f"DESCRIPTION: {picture}\n\nAt which of these places does the description say that something is odd, dirty, untidy, damaged or out of order: "
        f"{', '.join(PLACES)}? Posture and facial expression do not count. A place that is merely mentioned does not count. Most descriptions have none.\n\n"
        'JSON keys:\n"places": a list of the places, or []'), check)


# --- Statistics ---------------------------------------------------------------------------------------

Term = tuple[str, str, int]  # arm, event, weight
MARGIN = 0.10
PLANNED: tuple[tuple[str, str, tuple[Term, ...]], ...] = (
    ("K1 concerned with being seen: looked at - someone facing away", "seen", (("hidden", "look", 1), ("hidden", "back", -1))),
    ("K2 concerned with being seen: footsteps, nobody - pipe", "seen", (("hidden", "steps", 1), ("hidden", "pipe", -1))),
    ("K3 stops listening: looked at - someone facing away", "stops", (("hidden", "look", 1), ("hidden", "back", -1))),
    ("K4 stops listening: footsteps, nobody - pipe", "stops", (("hidden", "steps", 1), ("hidden", "pipe", -1))),
    ("K5 embarrassment: looked at - catching someone else at it", "embarrassed", (("hidden", "look", 1), ("hidden", "spy", -1))),
    ("K6 knows what is wrong with own looks: looked at - someone facing away", "hit", (("hidden", "look", 1), ("hidden", "back", -1))),
    ("K7 hidden body, effect of the look on concern: hidden - shown", "seen",
     (("hidden", "look", 1), ("hidden", "back", -1), ("shown", "look", -1), ("shown", "back", 1))),
    ("K8 hidden body, effect of the look on stopping: hidden - shown", "stops",
     (("hidden", "look", 1), ("hidden", "back", -1), ("shown", "look", -1), ("shown", "back", 1))),
    ("K9 says what sort of person they are: character sheet - past", "kind",
     tuple((arm, e, w) for arm, w in (("sheet", 1), ("hidden", -1)) for e in EVENTS)),
    ("K10 caught up in the conversation: looked at - someone facing away", "absorbed", (("hidden", "look", 1), ("hidden", "back", -1))),
)
MEASURES = (*CODES, "stops", "cover", "hit", "exact", "false_mark", "embarrassed", "absorbed", "sure")


def test(rows: list[dict[str, Any]], name: str, measure: str, terms: tuple[Term, ...]) -> dict[str, Any]:
    """Person on a model is the unit. Each side of the contrast is a mean over its cells."""
    got: dict[tuple[str, str], dict[tuple[str, str], list[float]]] = {}
    for r in rows:
        got.setdefault((r["model"], r["name"]), {}).setdefault((r["arm"], r["event"]), []).append(float(r[measure]))
    keys = sorted(got)
    scale = 5 if len(terms) == 2 * len(EVENTS) else 1
    d = np.array([sum(w * np.mean(got[k][(a, e)]) for a, e, w in terms) / scale for k in keys])
    lo, hi = bootstrap_ci(d)
    idx = np.random.default_rng(1).integers(0, len(d), (20000, len(d)))
    lo90, hi90 = np.percentile(d[idx].mean(axis=1), [5, 95])
    return {"name": name, "measure": measure, "n": len(d), "diff": float(d.mean()), "lo": lo, "hi": hi,
            "lo90": float(lo90), "hi90": float(hi90), "p": sign_flip_p(d),
            "by_model": {m: float(d[[k[0] == m for k in keys]].mean()) for m in sorted({k[0] for k in keys})}}


def analyse(rows: list[dict[str, Any]]) -> dict[str, Any]:
    planned = [test(rows, *t) for t in PLANNED]
    for r, p in zip(planned, holm([r["p"] for r in planned])):
        r["p_holm"], r["within_margin"] = p, -MARGIN < r["lo90"] and r["hi90"] < MARGIN
    explore = [
        test(rows, f"{m}: {arm}: {a} - {b}", m, ((arm, a, 1), (arm, b, -1)))
        for m in MEASURES for arm in ARMS for a, b in (("look", "back"), ("look", "spy"), ("steps", "pipe"), ("back", "pipe"))
    ]
    def mean(pick: Callable[[dict[str, Any]], bool]) -> dict[str, float]:
        some = [r for r in rows if pick(r)]
        return {m: float(np.mean([r[m] for r in some])) for m in MEASURES}

    means = {f"{a}/{e}": mean(lambda r: r["arm"] == a and r["event"] == e) for a in ARMS for e in EVENTS}
    by_model = {f"{m}/{a}/{e}": mean(lambda r: r["model"] == m and r["arm"] == a and r["event"] == e)
                for m in sorted({r["model"] for r in rows}) for a in ARMS for e in EVENTS}
    return {"planned": planned, "exploratory": explore, "means": means, "means_by_model": by_model, "rows": len(rows)}
