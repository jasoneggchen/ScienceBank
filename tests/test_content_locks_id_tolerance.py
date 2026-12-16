"""Regression tests for tolerating model-copied formula reference ids.

A model may change the case of the random hexadecimal scope or the TEX_/MD_
prefix while copying ``MBM_...`` references, or keep the full locked tag with
the visible formula but corrupt only its id.  Both previously produced
"无法识别的公式来源" and silently lost an otherwise intact formula.  These
tests lock in the recovery while keeping unknown ids reviewable.
"""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from mathbank.content_locks import lock_visible_math, reconcile_visible_math


SOURCE = r"1. 计算 $\frac{1}{2}+\frac{3}{4}$。"


def _locks():
    return lock_visible_math(SOURCE, "TEX_a1b2c3d4e5f6a7b8")


def test_exact_id_restores_formula_without_review():
    _, locks = _locks()
    questions = [{"content": f"计算 [[{locks[0].lock_id}]]。"}]
    report = reconcile_visible_math(questions, locks, SOURCE)
    assert locks[0].original in questions[0]["content"]
    assert not questions[0].get("source_review")
    assert report["source_review_count"] == 0


def test_case_corrupted_id_restores_formula_without_review():
    _, locks = _locks()
    questions = [{"content": f"计算 [[{locks[0].lock_id.upper()}]]。"}]
    report = reconcile_visible_math(questions, locks, SOURCE)
    assert locks[0].original in questions[0]["content"]
    assert "无法识别的公式来源" not in questions[0]["content"]
    assert not questions[0].get("source_review")
    assert report["source_review_count"] == 0


def test_corrupted_id_with_full_tag_keeps_tag_body_formula():
    _, locks = _locks()
    tag = f'<mathbank-math id="{locks[0].lock_id.upper()}">{locks[0].original}</mathbank-math>'
    questions = [{"content": f"计算 {tag}。"}]
    reconcile_visible_math(questions, locks, SOURCE)
    assert locks[0].original in questions[0]["content"]
    assert "无法识别的公式来源" not in questions[0]["content"]


def test_genuinely_unknown_id_still_flagged_without_source_formula():
    _, locks = _locks()
    questions = [{"content": "计算 [[MBM_unknown_0001]]。"}]
    reconcile_visible_math(questions, locks, SOURCE)
    assert "无法识别的公式来源" in questions[0]["content"]
    assert "MBM_" not in questions[0]["content"]
    assert questions[0].get("source_review")


if __name__ == "__main__":
    tests = [value for name, value in sorted(globals().items()) if name.startswith("test_")]
    for test in tests:
        test()
        print(f"PASS {test.__name__}")
    print(f"All {len(tests)} tests passed")
