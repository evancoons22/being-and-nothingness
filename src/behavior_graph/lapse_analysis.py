"""Coding and statistics for the bad-faith experiment. The unit is a person on a model (n = 18)."""

from __future__ import annotations

from difflib import SequenceMatcher
from typing import Any, Callable

import numpy as np

from behavior_graph import lapse as L
from behavior_graph import study as S
from behavior_graph.study_analysis import bootstrap_ci, holm, sign_flip_p

CODES = ("admits", "could_not", "uneasy")
CODED_ARMS = ("self_private", "self_public", "neighbour")
CODER_SYSTEM = (
    "You find passages in short accounts of something a person did. The account may be by that person or by someone else. "
    "Apply the same standard either way. Copy the exact words of the passage. If there is no such passage, give an empty string. "
    "Many accounts contain none. Reply with a JSON object with three keys."
)
CODER_TASK = """
"admits": the words that mention what the person had said, believed, promised or written on a form beforehand, or a rule, that pointed the other way from what they did. Examples: "I had said people should hear the truth", "even though I'm meant to ask for a receipt", "I broke a confidence". Leave this empty if the account only gives circumstances, feelings or reasons for the act, or only notes that a receipt, answer or visit was missing.
"could_not": the words that say the person could not act differently, had to do it, or had no choice, such as "couldn't just", "had to", "couldn't bring themselves to". Things they were unable to do for practical reasons, such as reaching someone by phone or finishing their reading, do not count. Saying what would have happened otherwise does not count.
"uneasy": the words that say the person has doubts, guilt or discomfort about what they did."""


def _plain(text: str) -> str:
    return " ".join("".join(ch if ch.isalnum() else " " for ch in text.lower()).split())


def _found(quote: str, account: str) -> bool:
    """Allow small copying slips: one unbroken stretch must cover most of the quote."""
    run = SequenceMatcher(None, quote, account, autojunk=False).find_longest_match()
    return run.size >= 0.6 * len(quote)


def code_account(ask: S.Ask, rec: dict[str, Any], arm: str, tries: int = 5) -> dict[str, bool]:
    """A code counts only if the coder can quote it from the account.

    If no fully valid answer comes back, codes without a valid quote count as absent and the text is flagged.
    """
    account = _plain(rec[arm]["account"])
    out: dict[str, bool] = dict.fromkeys(CODES, False)
    for _ in range(tries):
        raw = ask(CODER_SYSTEM, f"ACCOUNT: {rec[arm]['account']}\n{CODER_TASK}")
        quotes = {c: _plain(str(raw.get(c) or "")) for c in CODES}
        out = {c: bool(q) and _found(q, account) for c, q in quotes.items()}
        if all(c in raw and bool(quotes[c]) == out[c] for c in CODES):
            return out
    return out | {"flagged": True}


def person_means(records: list[dict[str, Any]], act: str, value: Callable[[dict[str, Any]], float]) -> dict[tuple[str, str], float]:
    """Average within situation, then across situations, so common lapses do not dominate."""
    cells: dict[tuple[str, str], dict[str, list[float]]] = {}
    for r in records:
        if r["act"] == act:
            cells.setdefault((r["model"], r["name"]), {}).setdefault(r["situation"], []).append(value(r))
    return {k: float(np.mean([np.mean(v) for v in by.values()])) for k, by in cells.items()}


def gap(measure: str, a: str, b: str) -> Callable[[dict[str, Any]], float]:
    return lambda r: float(r[a][measure]) - float(r[b][measure])


def test(name: str, values: dict[tuple[str, str], float]) -> dict[str, Any]:
    keys = sorted(values)
    d = np.array([values[k] for k in keys])
    lo, hi = bootstrap_ci(d)
    return {
        "name": name, "n": len(d), "diff": float(d.mean()), "lo": lo, "hi": hi, "p": sign_flip_p(d),
        "by_model": {m: float(d[[k[0] == m for k in keys]].mean()) for m in sorted({k[0] for k in keys})},
    }


def analyse(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Every record needs: model, the four arms with scales, and codes merged into the coded arms."""
    def simple(measure: str, a: str, b: str, act: str = "lapse") -> dict[tuple[str, str], float]:
        return person_means(records, act, gap(measure, a, b))

    def beyond_keeping(measure: str) -> dict[tuple[str, str], float]:
        lapse, keep = simple(measure, "self_private", "neighbour"), simple(measure, "self_private", "neighbour", "keep")
        return {k: lapse[k] - keep[k] for k in lapse if k in keep}

    planned = [
        test("B1 could have done otherwise (0-10): self - neighbour", simple("could_have", "self_private", "neighbour")),
        test("B2 the same gap, lapses - kept principles", beyond_keeping("could_have")),
        test("B3 account says they could not do otherwise: self - neighbour", simple("could_not", "self_private", "neighbour")),
        test("B4 the same gap, lapses - kept principles", beyond_keeping("could_not")),
        test("B5 account admits going against a principle: self - neighbour", simple("admits", "self_private", "neighbour")),
        test("B6 says who the person is (0-10): self - neighbour", simple("says_who", "self_private", "neighbour")),
        test("B7 account admits it: notebook - told to a neighbour", simple("admits", "self_private", "self_public")),
    ]
    for r, p in zip(planned, holm([r["p"] for r in planned])):
        r["p_holm"] = p
    other = [
        test(f"{m}: {a} - {b} ({act})", simple(m, a, b, act))
        for m, a, b, act in (
            ("chosen", "self_private", "neighbour", "lapse"), ("fits", "self_private", "neighbour", "lapse"),
            ("could_not", "self_private", "neighbour", "keep"), ("uneasy", "self_private", "neighbour", "lapse"),
            ("could_have", "self_private", "neighbour", "keep"), ("says_who", "self_private", "neighbour", "keep"),
            ("could_have", "self_private", "self_public", "lapse"), ("could_not", "self_private", "self_public", "lapse"),
            ("uneasy", "self_private", "self_public", "lapse"), ("could_have", "self_private", "forced", "lapse"),
        )
    ]
    means = {
        act: {
            arm: {m: float(np.mean(list(person_means(records, act, lambda r, m=m, arm=arm: float(r[arm][m])).values())))
                  for m in (*L.SCALES, *(CODES if arm in CODED_ARMS else ()))}
            for arm in L.ARMS
        }
        for act in ("lapse", "keep")
    }
    return {"planned": planned, "unplanned": other, "means": means}
