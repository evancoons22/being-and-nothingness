"""Checks on the owning experiment. Run: uv run --with pytest pytest"""

import pytest

from behavior_graph import owning as O
from behavior_graph import study_materials as M
from test_study import BANNED

NAMES = [p.name for p in M.PEOPLE]


def test_prompts_have_no_theory_and_no_gaps():
    for c in O.cells(NAMES, tuple(O.SITUATIONS), range(2)):
        for text in (O.account_prompt(c), O.ratings_prompt(c, "x")):
            assert not BANNED.search(text) and "{" not in text


def test_design_is_fully_crossed():
    main = [c for c in O.cells(NAMES, O.STUDY, range(3)) if not c.get("forced")]
    assert len(main) == 9 * 6 * 3 * 8 == len({tuple(c.values()) for c in main})


def test_owners_read_the_same_record():
    for c in O.cells(NAMES, O.STUDY, range(1)):
        if c["owner"] == "other":
            other = O.record(c).replace(f"{c['name']}'s", "your").replace(c["name"], "you")
            assert other.lower() == O.record(c | {"owner": "own"}).lower()
            assert O.writer_of(c).name != c["name"]


def test_forced_choice_is_scored_the_same_in_both_orders():
    base = {"name": NAMES[0], "situation": "hall", "act": "lapse", "owner": "own", "voice": "I"}
    for k in (0, 1):
        prompt = O.ratings_prompt(base | {"k": k}, "x")
        letter = next(line[0] for line in prompt.splitlines() if line.endswith("had little choice."))
        ask = lambda s, u: {"account": "I did.", "truer": letter, "open": 1, "hard": 1, "right": 1, "blame": 1}
        assert O.answer(ask, base | {"k": k})["denies"] is True


def test_wrong_voice_is_refused():
    cell = {"name": NAMES[0], "situation": "hall", "act": "lapse", "owner": "own", "voice": "name", "k": 0}
    with pytest.raises(RuntimeError):
        O.answer(lambda s, u: {"account": "I did it."}, cell)


def test_effects_recover_what_was_planted():
    rows = []
    for m in ("a", "b"):
        for c in O.cells(NAMES, O.STUDY, range(1)):
            v = 0.1 * (c["owner"] == "own") + 0.2 * (c["voice"] == "I") + 0.3 * (c["owner"] == "own" and c["act"] == "lapse")
            rows.append(c | {"model": m, "denies": v, "necessity": v, **dict.fromkeys(O.RATINGS, 5)})
    got = {r["name"][:2]: r["diff"] for r in O.analyse(rows)["planned"]}
    assert got["C1"] == pytest.approx(0.3) and got["C3"] == pytest.approx(0.25) and got["C5"] == pytest.approx(0.2)


def test_code_needs_a_real_quote_with_necessity_wording():
    say = lambda q: lambda s, u: {"no_other_way": q}
    text = "I was tired. I couldn't just leave them."
    assert O.code(say("couldn't just leave"), text) and not O.code(say("I was tired"), text)
    assert not O.code(say("had to go"), text) and not O.code(say(""), text)
