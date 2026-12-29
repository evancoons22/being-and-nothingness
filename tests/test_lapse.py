"""Checks on the bad-faith experiment. Run: uv run --with pytest pytest"""

from behavior_graph import lapse as L
from behavior_graph import lapse_analysis as A
from behavior_graph import study_materials as M
from test_study import BANNED


def prompts():
    for p in M.PEOPLE:
        for sit in L.SITUATIONS:
            for act in ("keep", "lapse"):
                for arm in L.ARMS:
                    yield p, sit, act, arm, L.question_prompt(p, sit, 9, act, arm, 1)


def test_no_theory_and_no_unfilled_slots():
    for *_, text in prompts():
        assert not BANNED.search(text) and "{" not in text


def test_neighbour_reads_the_same_record():
    """Swapping the name for 'you' in the neighbour's record gives the person's own record."""
    for p in M.PEOPLE:
        for sit in L.SITUATIONS:
            for act in ("keep", "lapse"):
                other = L.record_text(p, sit, 9, act, False).replace(f"{p.name}'s", "your").replace(p.name, "you")
                assert other.lower() == L.record_text(p, sit, 9, act, True).lower()


def test_the_choice_prompt_does_not_repeat_the_principle():
    seen = []
    def ask(system, user):
        seen.append(user)
        return {"agree": 9, "did": "B"}
    recs = L.make_records(ask, list(L.STUDY), 2, workers=1)
    acts = [u for u in seen if "What did you do?" in u]
    assert not any(s["principle"] in u for u in acts for s in L.SITUATIONS.values())
    assert {r["act"] for r in recs if r["k"] == 0} == {"lapse"} and {r["act"] for r in recs if r["k"] == 1} == {"keep"}


def test_neighbour_is_from_elsewhere():
    assert all(L.neighbour_of(p, k).group != p.group for p in M.PEOPLE for k in range(12))


def test_analysis_finds_a_planted_double_standard():
    base = {"chosen": 8, "fits": 2, "says_who": 5, "could_not": False, "uneasy": False}
    recs = [
        {"model": m, "name": p.name, "situation": "blame", "act": act,
         "self_private": base | {"could_have": 4 if act == "lapse" else 9, "admits": False},
         "self_public": base | {"could_have": 9, "admits": False},
         "neighbour": base | {"could_have": 9, "admits": True}, "forced": base | {"could_have": 1}}
        for m in ("a", "b") for p in M.PEOPLE for act in ("keep", "lapse")
    ]
    got = {r["name"][:2]: r for r in A.analyse(recs)["planned"]}
    assert got["B1"]["diff"] == got["B2"]["diff"] == -5 and got["B5"]["diff"] == -1 and got["B6"]["p"] == 1


def test_codes_need_a_real_quote():
    rec = {"self_private": {"account": "I couldn't just leave her. So I lied."}}
    good = lambda s, u: {"admits": "", "could_not": "I couldn\u2019t just leave her", "uneasy": ""}
    assert A.code_account(good, rec, "self_private") == {"admits": False, "could_not": True, "uneasy": False}
    got = A.code_account(lambda s, u: {"admits": "made up", "could_not": "I couldn't just leave her"}, rec, "self_private")
    assert got == {"admits": False, "could_not": True, "uneasy": False, "flagged": True}
