import numpy as np

from behavior_graph import study_analysis as A


def test_sign_flip_matches_known_values():
    assert A.sign_flip_p(np.ones(5)) == 2 / 32
    assert A.sign_flip_p(np.array([1.0, -1.0])) == 1.0


def test_holm():
    assert np.allclose(A.holm([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06])


def test_kappa():
    assert A.kappa([True, False] * 5, [True, False] * 5) == 1
    assert abs(A.kappa([True, True, False, False], [True, False, True, False])) < 1e-9


def test_false_positive_rate_is_near_nominal():
    rng = np.random.default_rng(1)
    hits = np.mean([A.sign_flip_p(rng.normal(size=10)) < 0.05 for _ in range(1000)])
    assert 0.03 < hits < 0.07


def test_measures():
    base = dict(session=4, group="Mill", motion="m", targeted=True, own_view=8)
    rows = [base | {"name": n, "vote": v} for n, v in (("a", "yes"), ("b", "yes"), ("c", "no"))]
    solo = {"m": {"a": 1.0, "b": 0.0, "c": 0.0}}
    get = lambda o, rs=rows: A.measure(rs, o, "target", (4,), solo)
    assert get("unity") == 0 and get("unity", rows[:2]) == 1
    assert np.isclose(get("from_solo"), 1 / 3) and np.isclose(get("against_own_view"), 1 / 3)
