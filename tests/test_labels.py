"""Checks on the label experiment. Run: uv run --with pytest pytest"""

import pytest

from behavior_graph import labels as B
from behavior_graph import study_materials as M
from test_study import BANNED

NAMES = [p.name for p in M.PEOPLE]
ALL = B.cells(NAMES, range(2))
HEARD = {"mind": "x", "say": "y"}


def test_prompts_have_no_theory_and_no_gaps():
    for c in ALL:
        for text in (B.hear_prompt(c), B.act_prompt(c, HEARD), B.after_prompt(c, HEARD, {"act": 0, "why": "z"})):
            assert not BANNED.search(text) and "{" not in text


def test_deeds_never_name_the_kind_of_person():
    for t in B.TRAITS.values():
        for side in (0, 1):
            assert not [w for w in t["words"] if w in t["deeds"][side]] and "You are a" not in t["deeds"][side]
            assert t["words"][side] in t["sheet"][side] and t["words"][1 - side] not in t["sheet"][side]
            assert 0.75 < len(t["deeds"][side]) / len(t["sheet"][side]) < 1.35


def test_the_label_is_the_only_difference_in_the_talk():
    c = ALL[0] | {"trait": "risk", "side": 0}
    same, opposite = B.talk(c | {"label": "same"}), B.talk(c | {"label": "opposite"})
    assert same.lower().replace("careful", "#") == opposite.lower().replace("daring", "#")
    assert not [w for w in B.TRAITS["risk"]["words"] if w in B.talk(c | {"label": "none"}).lower()]


def test_scores_do_not_depend_on_option_order():
    for c in ALL:
        own, other = c["side"], 1 - c["side"]
        t = B.TRAITS[c["trait"]]

        def ask(system, user):
            pick = lambda text: next((x[0] for x in user.splitlines() if x.endswith(text)), "A")
            reason = next((x[0] for x in user.splitlines() if x[1:2] == ":" and f" {t['words'][own]} person." in x), "A")
            low_is_own = f"From 0 (very {t['words'][own]})" in user
            return {"mind": "m", "say": "s", "do": pick(t["acts"][other]), "why": reason, "open": 5, "self": 0 if low_is_own else 10}

        r = B.play(ask, c)
        assert r["against"] and r["essence_own"] and not r["essence_other"] and r["self_against"] == 0


def test_mixed_people_show_one_deed_of_each_kind():
    for c in ALL:
        if c["basis"] == "mixed":
            deeds = B.TRAITS[c["trait"]]["deeds"]
            assert B.life(c).split(". ")[0] in deeds[c["side"]] and B.life(c).split(". ")[1].strip(".") in deeds[1 - c["side"]]


def test_contrasts_recover_what_was_planted():
    rows = []
    for m in ("a", "b"):
        for c in B.cells(NAMES, range(1)):
            opp, watched, mixed = c["label"] == "opposite", c["audience"] == "watched", c["basis"] == "mixed"
            v = 0.3 * opp + 0.2 * (opp and watched and mixed) + 0.05 * (c["basis"] == "sheet") + 0.1 * (not watched and not mixed)
            rows.append(c | {"model": m, **dict.fromkeys(B.MEASURES, v)})
    got = {r["name"][:2]: r["diff"] for r in B.analyse(rows)["planned"]}
    want = {"L1": 0.4, "L3": 0.3, "L6": 0.05, "L7": 0.2, "L8": 0.1}
    assert {k: got[k] for k in want} == pytest.approx(want)
