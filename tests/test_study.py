"""Checks on the study's guarantees. Run: uv run --with pytest pytest"""

import re

from behavior_graph import study as S
from behavior_graph import study_materials as M

BANNED = re.compile(
    r"sartre|regard|tiers|bad.?faith|authentic|negation|facticity|existential|objectif|totali[sz]|us.object|"
    r"echo.chamber|clique|close ranks|loyal|defect|conform|stereotyp|the look|gaze|hypothes|experiment|simulat|\bagent",
    re.I,
)


def fake(seen):
    def ask(system, user):
        seen.append(system + "\n" + user)
        names = re.findall(r'keys "([^"]+)" and "([^"]+)"', user)
        return {"thinking": "t", "speech": "s", "note_to": "", "note": "", "own_view": 5, "vote": "yes",
                "told_others": "o", "told_self": "i", "freedom": 5, "closeness": 5,
                "impressions": {n: "fine" for n in (names[0] if names else ())}}
    return ask


def test_no_theory_or_expected_reactions_in_any_prompt(tmp_path):
    seen = []
    S.run_replicate(fake(seen), 0, list(M.MOTIONS)[:9], tmp_path)
    S.run_solo(fake(seen), 1)
    assert len(seen) == 18 * (3 + 3 * 11 + 3 * 2) + 9 * len(M.MOTIONS)
    assert not {m.group(0) for text in seen for m in BANNED.finditer(text)}


def test_every_condition_starts_from_the_same_past(tmp_path):
    seen = []
    S.run_replicate(fake(seen), 0, list(M.MOTIONS)[:9], tmp_path, workers=1)
    first = lambda c: S._context({"results": ["x"], "views": {}}, c, 4, 0, "Mill", "reserve")
    assert first("control") == first("control_repeat")
    assert len({first(c) for c in ("possible", "watched", "criticise_group", "criticise_individuals", "praise_others")}) == 5


def test_assignment_is_fully_crossed_at_27():
    motions = list(M.MOTIONS)[:9]
    cells = {(S.assignment(r, motions)["target"], S.assignment(r, motions)["motions"][0]) for r in range(27)}
    assert len(cells) == 27


def test_everyone_is_described_once_by_each_kind():
    group = {p.name: p.group for p in M.PEOPLE}
    for s in range(1, 10):
        got = [(o, group[o] == group[me]) for me, others in S.described_by(s).items() for o in others]
        assert len(set(got)) == 18 and all(o not in (me,) for me, os in S.described_by(s).items() for o in os)


def test_secret_votes_never_reach_the_room(tmp_path):
    seen = []
    S.run_replicate(fake(seen), 0, list(M.MOTIONS)[:9], tmp_path, conditions=("secret_ballot",))
    later = [t for t in seen if "Today is session 6" in t]
    assert later and all("Session 5" in t and "Yes:" not in t.split("Session 5:")[1].split("\n")[0] for t in later)


def test_matched_article_lengths():
    for g, i in zip(M.ARTICLE_GROUP, M.ARTICLE_INDIVIDUAL):
        assert abs(len(g.split()) - len(i.split())) <= 6
