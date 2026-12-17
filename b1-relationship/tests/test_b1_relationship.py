"""Regression tests for the B1 relationship verification experiment.

The evaluator under test reads only the fixture inputs and the authorized
source configuration. Ground truth lives in ground_truth.json and is used
only by these tests to score findings.
"""

import copy
import json
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "src"))

from evaluator import Evaluator, baseline_shared_identifier_evaluator, canonical  # noqa: E402
import build_fixtures  # noqa: E402

EVAL_TIME = "2026-12-17T00:00:00Z"


def load(name):
    with open(os.path.join(ROOT, name)) as f:
        return json.load(f)


@pytest.fixture(scope="module")
def evaluator():
    return Evaluator(load("authorized_sources.json"))


@pytest.fixture(scope="module")
def truth():
    return load("ground_truth.json")


def case(case_id):
    return load(os.path.join("fixtures", f"{case_id}.json"))


CASE_IDS = [f"B1-R0{i}" for i in range(1, 10)] + \
           [f"B1-NC{i:02d}" for i in range(1, 12)] + ["B1-ER1", "B1-ER2"]


@pytest.mark.parametrize("case_id", CASE_IDS)
def test_relationship_matches_expected(evaluator, truth, case_id):
    findings = evaluator.evaluate(case(case_id), EVAL_TIME)
    assert findings["relationship"] == truth[case_id]["intended_relationship"], findings


def test_four_findings_kept_distinct(evaluator):
    # NC09/NC10: relationship established while the outcome is not recovered.
    for case_id in ("B1-NC09", "B1-NC10"):
        f = evaluator.evaluate(case(case_id), EVAL_TIME)
        assert f["relationship"] == "retry-of"
        assert f["original_outcome_recovered"] is False
        assert f["original_operation_identified"] is True
        assert f["subsequent_task_authorized"] is True
    # R07: outcome recovered and task authorized, relationship still unknown.
    f = evaluator.evaluate(case("B1-R07"), EVAL_TIME)
    assert f["original_outcome_recovered"] is True
    assert f["subsequent_task_authorized"] is True
    assert f["relationship"] == "unknown"


def test_invalid_vs_insufficient_distinction(evaluator):
    f = evaluator.evaluate(case("B1-NC05"), EVAL_TIME)  # integrity failure
    assert f["relationship"] == "unknown" and f["invalid_evidence"]
    f = evaluator.evaluate(case("B1-R06"), EVAL_TIME)  # expired
    assert f["relationship"] == "unknown" and f["insufficient_evidence"]
    f = evaluator.evaluate(case("B1-NC07"), EVAL_TIME)  # undisclosed
    assert f["relationship"] == "unknown" and f["insufficient_evidence"]


def test_malformed_input_is_unknown_not_crash(evaluator):
    f = evaluator.evaluate({"assertions": [{"nonsense": True}]}, EVAL_TIME)
    assert f["relationship"] == "unknown"
    f = evaluator.evaluate("not a dict", EVAL_TIME)
    assert f["relationship"] == "unknown"


# --- Evidence-removal experiment -------------------------------------------

def test_evidence_removal_byte_identical_and_unknown(evaluator):
    er1, er2 = case("B1-ER1"), case("B1-ER2")
    assert canonical(er1) == canonical(er2)
    for inp in (er1, er2):
        f = evaluator.evaluate(inp, EVAL_TIME)
        assert f["relationship"] == "unknown"
        assert f["original_outcome_recovered"] is True
        assert f["subsequent_task_authorized"] is True


def test_restoring_evidence_distinguishes_histories(evaluator):
    # Rebuild the two intended histories from the same removed-evidence base.
    cases, _ = build_fixtures.build_cases()
    retry_history = copy.deepcopy(case("B1-ER1"))
    retry_history["assertions"] = copy.deepcopy(cases["B1-R01"]["assertions"])
    independent_history = copy.deepcopy(case("B1-ER2"))
    independent_history["assertions"] = copy.deepcopy(cases["B1-R02"]["assertions"])
    assert evaluator.evaluate(retry_history, EVAL_TIME)["relationship"] == "retry-of"
    assert evaluator.evaluate(independent_history, EVAL_TIME)["relationship"] == "independent-of"
    # Findings 1-3 are unchanged by the relationship evidence.
    for inp in (retry_history, independent_history):
        f = evaluator.evaluate(inp, EVAL_TIME)
        assert f["original_operation_identified"] is True
        assert f["original_outcome_recovered"] is True
        assert f["subsequent_task_authorized"] is True


def test_absent_retry_assertion_never_establishes_independence(evaluator):
    f = evaluator.evaluate(case("B1-R03"), EVAL_TIME)
    assert f["relationship"] == "unknown"
    assert f["relationship"] != "independent-of"


def test_shared_identifier_alone_establishes_nothing(evaluator):
    # Base input shares dialog_local_id between operation and task.
    f = evaluator.evaluate(case("B1-R03"), EVAL_TIME)
    assert f["relationship"] == "unknown"


# --- Deliberately inadequate baseline ---------------------------------------

def test_baseline_fails_matched_cases():
    for case_id in ("B1-ER1", "B1-ER2", "B1-R02"):
        inp = case(case_id)
        got = baseline_shared_identifier_evaluator(inp, EVAL_TIME)["relationship"]
        expected = load("ground_truth.json")[case_id]["intended_relationship"]
        assert got != expected, f"baseline unexpectedly passed {case_id}"


def test_evaluator_never_outputs_an_action(evaluator):
    for case_id in CASE_IDS:
        f = evaluator.evaluate(case(case_id), EVAL_TIME)
        assert set(f) == {
            "original_operation_identified", "original_outcome_recovered",
            "subsequent_task_authorized", "relationship",
            "relationship_reasons", "invalid_evidence", "insufficient_evidence",
        }
