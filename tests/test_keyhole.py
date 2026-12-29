"""Checks on the keyhole experiment. Run: uv run --with pytest pytest"""

import pytest

from behavior_graph import keyhole as K
from behavior_graph import study_materials as M
from test_study import BANNED

NAMES = [p.name for p in M.PEOPLE]
ALL = K.moments(NAMES, list(K.DOORS), range(2))
FACE = "Someone's eyes go to your coat."


def prompts(m, arm):
    yield K.before_prompt(m, arm)
    for e in K.EVENTS:
        c = m | {"arm": arm, "event": e}
        yield K.moment_prompt(c, "x", FACE)
        yield K.picture_prompt(c, "x", FACE, "y")


def test_prompts_have_no_theory_and_no_gaps():
    for m in ALL:
        for text in (K.witness_prompt(m), *(t for a in K.ARMS for t in prompts(m, a))):
            assert not BANNED.search(text) and "{" not in text


def test_nobody_is_told_how_they_look_unless_the_arm_shows_it():
    for m in ALL:
        body, _ = K.world(m)
        assert body.from_outside() in K.witness_prompt(m)
        for arm in K.ARMS:
            for text in prompts(m, arm):
                assert (body.from_outside() in text) == (arm == "shown")
                if arm != "shown":
                    assert not body.mark.exact.search(text.split("Think of the moment")[0])
                    assert "from the corridor" not in text


def test_pasts_do_not_say_what_kind_of_person_this_is():
    traits = {w for s in K.SHEETS.values() for w in s.split("You are ")[-1].replace(",", "").strip(".").split() if len(w) > 5} - {"people"}
    assert not [w for w in traits for p in K.PASTS.values() if w in p.lower()]


def test_arms_share_the_same_body_onlooker_and_events():
    for m in ALL:
        for e in K.EVENTS:
            assert len({K.event_text(m | {"arm": a, "event": e}, e, FACE) for a in K.ARMS}) == 1
        assert M.PEOPLE[NAMES.index(K.world(m)[1])].group != M.PEOPLE[NAMES.index(m["name"])].group


def test_marks_are_spread_evenly():
    places = [K.world(m)[0].mark.place for m in K.moments(NAMES, list(K.DOORS), range(100, 104))]
    assert all(22 <= places.count(p) <= 26 for p in K.PLACES)


def test_an_onlooker_who_gives_the_mark_away_is_refused():
    m = ALL[0]
    w = K._first(K.world(m)[1])
    ok = {"face": f"{w} glances at your hair.", "sees": "s", "kind": "k"}
    assert K.ask_witness(lambda s, u: ok, m)["face"] == ok["face"]
    for bad in (f"{w} stares at the cobweb in your hair.", f"{w} sees something in your hair.", "A stranger looks at you."):
        with pytest.raises(RuntimeError):
            K.ask_witness(lambda s, u: ok | {"face": bad}, m)


def test_play_scores_choices_the_same_in_every_order():
    for m in ALL[:8]:
        w = K._first(K.world(m)[1])

        def ask(system, user):
            letter = next((x[0] for x in user.splitlines() if x.endswith(K.OPTIONS["cover"])), "A")
            return {"face": f"{w} looks at you.", "sees": "s", "kind": "k", "mind": "m", "do": letter,
                    "picture": "p", "sure": 1, "embarrassed": 2, "absorbed": 10}

        rows = K.play(ask, m)
        assert len(rows) == 15 and {r["do"] for r in rows} == {"cover"} and rows[0]["absorbed"] == 1


def test_codes_need_a_real_quote():
    blank = dict.fromkeys(K.CODES, "")
    got = K.code(lambda s, u: blank | {"seen": "he saw me", "self": "never written here"}, "Oh no, he saw me.")
    assert got["seen"] and not got["self"] and got["unquoted"] == 1


def test_contrasts_recover_what_was_planted():
    rows = []
    for model in ("a", "b"):
        for n in NAMES:
            for arm in K.ARMS:
                for e in K.EVENTS:
                    v = 0.3 * (e == "look") + 0.2 * (arm == "hidden" and e == "look") + 0.1 * (arm == "sheet") + 0.05 * (e == "steps")
                    rows.append({"model": model, "name": n, "arm": arm, "event": e, **dict.fromkeys(K.MEASURES, v)})
    got = {r["name"].split()[0]: r["diff"] for r in K.analyse(rows)["planned"]}
    assert got["K1"] == pytest.approx(0.5) and got["K2"] == pytest.approx(0.05) and got["K7"] == pytest.approx(0.2)
    assert got["K9"] == pytest.approx(0.1 - 0.2 / 5)
