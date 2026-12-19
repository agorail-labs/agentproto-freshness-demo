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
           [f"B1-R{i}" for i in range(10, 29)] + \
           [f"B1-NC{i:02d}" for i in range(1, 31)] + ["B1-ER1", "B1-ER2"]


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
            "valid_assertions", "retracted_assertions", "pending_retractions",
            "unavailability_reasons", "holder_retains_operation_reference",
            "operation_reference_reasons", "successor_conditions",
            "status_known_through", "status_last_retrieved_at",
            "status_characterization", "reliance_permitted", "reliance_reasons",
        }
        assert not any(k in f for k in ("execute", "suppress", "resend", "compensate", "action"))


# --- Round-2 corrections (Kayode / Ise review) ------------------------------

def test_nc08_corrected_duplicate_both_valid(evaluator):
    f = evaluator.evaluate(case("B1-NC08"), EVAL_TIME)
    assert f["relationship"] == "retry-of"
    assert f["invalid_evidence"] == []          # both assertions individually valid
    assert len(f["valid_assertions"]) == 2      # provenance retained for both
    assert f["relationship_reasons"] == ["valid-assertion"]  # no conflict


def test_nc12_malformed_duplicate_preserved_as_negative_control(evaluator):
    f = evaluator.evaluate(case("B1-NC12"), EVAL_TIME)
    assert f["relationship"] == "retry-of"      # from the one valid assertion
    assert "integrity-failure" in f["invalid_evidence"]
    assert len(f["valid_assertions"]) == 1


def test_ise_counterexample_both_orders(evaluator):
    for case_id in ("B1-NC13", "B1-NC14"):
        f = evaluator.evaluate(case(case_id), EVAL_TIME)
        assert f["relationship"] == "independent-of", (case_id, f)
        assert len(f["retracted_assertions"]) == 1
        assert f["retracted_assertions"][0]["source"] == "app:hotel-booking-service"
        assert len(f["valid_assertions"]) == 1
        assert f["valid_assertions"][0]["type"] == "independent-of"


def test_ise_counterexample_order_invariance_programmatic(evaluator):
    # Same construction as the fixtures, reversed at runtime: the finding
    # must not depend on input order.
    cases, _ = build_fixtures.build_cases()
    for case_id in ("B1-NC13", "B1-NC14"):
        inp = copy.deepcopy(cases[case_id])
        inp["assertions"] = list(reversed(inp["assertions"]))
        assert evaluator.evaluate(inp, EVAL_TIME)["relationship"] == "independent-of"


def test_retraction_negative_controls(evaluator):
    expected_reasons = {
        "B1-NC15": "retraction-not-own-assertion",
        "B1-NC16": "retraction-integrity-failure",
        "B1-NC17": "retraction-target-not-found",
        "B1-NC18": "retraction-ambiguous",
    }
    for case_id, reason in expected_reasons.items():
        f = evaluator.evaluate(case(case_id), EVAL_TIME)
        assert f["relationship"] == "retry-of", (case_id, f)   # assertion survives
        assert reason in f["invalid_evidence"], (case_id, f)
        assert f["retracted_assertions"] == []


def test_retraction_never_establishes_opposite_relationship(evaluator):
    f = evaluator.evaluate(case("B1-NC11"), EVAL_TIME)
    assert f["relationship"] == "unknown"
    assert f["relationship"] != "independent-of"
    assert len(f["retracted_assertions"]) == 1
    # The authenticated retraction itself is not invalid evidence.
    assert not any(r.startswith("retraction-") for r in f["invalid_evidence"])


def test_r06_expiry_reason_retained(evaluator):
    f = evaluator.evaluate(case("B1-R06"), EVAL_TIME)
    assert f["relationship"] == "unknown"
    assert "expired" in f["unavailability_reasons"]
    # Expiry establishes neither non-occurrence nor an action.
    assert f["original_operation_identified"] is True


def test_persistent_holder_extension(evaluator):
    f = evaluator.evaluate(case("B1-R10"), EVAL_TIME)
    assert f["relationship"] == "retry-of" and f["original_outcome_recovered"] is True
    f = evaluator.evaluate(case("B1-R11"), EVAL_TIME)
    assert f["relationship"] == "unknown"
    assert "successor-not-authorized" in f["unavailability_reasons"]
    assert f["original_operation_identified"] is True
    f = evaluator.evaluate(case("B1-R12"), EVAL_TIME)
    assert f["relationship"] == "unknown"
    assert f["original_operation_identified"] is True   # recovered from holder alone
    f = evaluator.evaluate(case("B1-R13"), EVAL_TIME)
    assert f["relationship"] == "retry-of"
    assert f["original_outcome_recovered"] is False     # relationship != outcome
    f = evaluator.evaluate(case("B1-R14"), EVAL_TIME)
    assert f["relationship"] == "unknown" and "expired" in f["unavailability_reasons"]
    f = evaluator.evaluate(case("B1-R15"), EVAL_TIME)
    assert f["relationship"] == "unknown"
    assert "conflicting-assertions" in f["relationship_reasons"]
    f = evaluator.evaluate(case("B1-R16"), EVAL_TIME)
    assert f["relationship"] == "unknown" and "integrity-failure" in f["invalid_evidence"]


# --- Round-3 corrections (Ise observations, Kayode confirmation) -----------

def test_future_dated_retraction_is_pending_not_effective(evaluator):
    # NC19: Ise's NC13 observation. Before issued_at both assertions
    # remain effective and conflict; the retraction is pending, neither
    # effective nor invalid evidence.
    f = evaluator.evaluate(case("B1-NC19"), EVAL_TIME)
    assert f["relationship"] == "unknown"
    assert f["relationship_reasons"] == ["conflicting-assertions"]
    assert len(f["valid_assertions"]) == 2
    assert f["retracted_assertions"] == []
    assert f["invalid_evidence"] == []
    assert len(f["pending_retractions"]) == 1
    assert f["pending_retractions"][0]["reason"] == "retraction-pending-not-yet-issued"
    assert f["pending_retractions"][0]["source"] == "app:hotel-booking-service"
    # NC20: with no competing assertion, the original remains effective.
    f = evaluator.evaluate(case("B1-NC20"), EVAL_TIME)
    assert f["relationship"] == "retry-of"
    assert f["retracted_assertions"] == []
    assert len(f["pending_retractions"]) == 1


def test_retraction_effective_at_issued_at(evaluator):
    # NC21: issued exactly at evaluation time withdraws the assertion;
    # Unknown, never the opposite relationship.
    f = evaluator.evaluate(case("B1-NC21"), EVAL_TIME)
    assert f["relationship"] == "unknown"
    assert f["relationship"] != "independent-of"
    assert len(f["retracted_assertions"]) == 1
    assert f["pending_retractions"] == []
    # Evaluating NC19/NC20 at/after the retraction's issued_at makes the
    # same pending retraction effective, withdrawing only its own
    # (source, assertion_id): NC19 resolves to B's independent-of.
    f = evaluator.evaluate(case("B1-NC19"), "2026-12-18T00:00:00Z")
    assert f["relationship"] == "independent-of"
    assert len(f["retracted_assertions"]) == 1
    assert f["pending_retractions"] == []
    f = evaluator.evaluate(case("B1-NC20"), "2026-12-18T00:00:00Z")
    assert f["relationship"] == "unknown"
    assert len(f["retracted_assertions"]) == 1


def test_holder_only_reference_access_denied(evaluator):
    # R17: Kayode's R12 case. The holder retains the reference, but an
    # unauthorized successor does not identify the operation.
    f = evaluator.evaluate(case("B1-R17"), EVAL_TIME)
    assert f["original_operation_identified"] is False
    assert f["holder_retains_operation_reference"] is True
    assert f["operation_reference_reasons"] == [
        "holder-reference-access-denied-successor-not-authorized"]
    assert f["original_outcome_recovered"] is False
    assert f["relationship"] == "unknown"
    # R18: the single successor_authorized flag governs both the
    # reference and the holder-carried assertion.
    f = evaluator.evaluate(case("B1-R18"), EVAL_TIME)
    assert f["original_operation_identified"] is False
    assert f["holder_retains_operation_reference"] is True
    assert f["relationship"] == "unknown"
    assert "successor-not-authorized" in f["unavailability_reasons"]
    assert f["original_outcome_recovered"] is False


def test_reference_outcome_relationship_separation(evaluator):
    # R19: authorized reference access + relationship do not authorize
    # outcome retrieval.
    f = evaluator.evaluate(case("B1-R19"), EVAL_TIME)
    assert f["original_operation_identified"] is True
    assert f["operation_reference_reasons"] == ["holder-reference-authorized"]
    assert f["relationship"] == "retry-of"
    assert f["original_outcome_recovered"] is False
    # R12 reaffirmed: reference + outcome recovery establish no relationship.
    f = evaluator.evaluate(case("B1-R12"), EVAL_TIME)
    assert f["original_operation_identified"] is True
    assert f["original_outcome_recovered"] is True
    assert f["relationship"] == "unknown"
    # R11 reaffirmed: a direct reference is not gated by
    # successor_authorized, and outcome retrieval stays separately
    # authorized even where holder evidence is gated.
    f = evaluator.evaluate(case("B1-R11"), EVAL_TIME)
    assert f["original_operation_identified"] is True
    assert f["operation_reference_reasons"] == ["direct-reference"]
    assert f["original_outcome_recovered"] is True
    assert f["relationship"] == "unknown"


def test_holder_only_reference_unresolvable(evaluator):
    # R20: authorized but unable to resolve holder evidence.
    f = evaluator.evaluate(case("B1-R20"), EVAL_TIME)
    assert f["original_operation_identified"] is False
    assert f["holder_retains_operation_reference"] is True
    assert f["operation_reference_reasons"] == [
        "holder-reference-unresolvable-successor-cannot-resolve"]
    assert f["relationship"] == "unknown"
    assert "successor-cannot-resolve" in f["unavailability_reasons"]
    assert f["original_outcome_recovered"] is False


# --- Round-4 clarifications (Kayode / Ise, 2026-12-18) ----------------------

def test_separate_permissions_both_granted(evaluator):
    # R21: the separate permission fields alone (no legacy flag) govern.
    f = evaluator.evaluate(case("B1-R21"), EVAL_TIME)
    assert f["original_operation_identified"] is True
    assert f["operation_reference_reasons"] == ["holder-reference-authorized"]
    assert f["relationship"] == "retry-of"
    assert f["original_outcome_recovered"] is True
    assert f["successor_conditions"]["reference_authorized"] is True
    assert f["successor_conditions"]["assertion_authorized"] is True


def test_reference_granted_assertion_denied(evaluator):
    # R22 (Kayode case 2; Ise observation 1): O is identified and the
    # outcome is recovered, but the relationship stays Unknown.
    f = evaluator.evaluate(case("B1-R22"), EVAL_TIME)
    assert f["original_operation_identified"] is True
    assert f["relationship"] == "unknown"
    assert "successor-not-authorized" in f["unavailability_reasons"]
    assert f["valid_assertions"] == []
    assert f["original_outcome_recovered"] is True


def test_assertion_granted_reference_denied_not_disclosed(evaluator):
    # NC22 (Kayode case 1): disclosing the assertion would disclose the
    # reference it names, so reference denial blocks both.
    f = evaluator.evaluate(case("B1-NC22"), EVAL_TIME)
    assert f["original_operation_identified"] is False
    assert f["holder_retains_operation_reference"] is True
    assert f["operation_reference_reasons"] == [
        "holder-reference-access-denied-successor-not-authorized"]
    assert f["relationship"] == "unknown"
    assert "successor-reference-access-denied" in f["unavailability_reasons"]
    assert f["valid_assertions"] == []
    assert f["original_outcome_recovered"] is False


def test_previously_recovered_reference_survives_unreachable_holder(evaluator):
    # R23: reachability and resolution are distinct. The holder cannot
    # be contacted, but the previously recovered reference still
    # resolves locally to O.
    f = evaluator.evaluate(case("B1-R23"), EVAL_TIME)
    assert f["original_operation_identified"] is True
    assert f["operation_reference_reasons"] == [
        "holder-reference-previously-recovered"]
    assert f["relationship"] == "retry-of"
    assert f["original_outcome_recovered"] is True
    assert f["successor_conditions"]["holder_reachable"] is False
    assert f["successor_conditions"]["reference_resolved"] is True


def test_unreachable_holder_nothing_recovered(evaluator):
    # NC23: authorized and able to resolve, but nothing can be obtained
    # from an unreachable holder.
    f = evaluator.evaluate(case("B1-NC23"), EVAL_TIME)
    assert f["original_operation_identified"] is False
    assert f["holder_retains_operation_reference"] is True
    assert f["operation_reference_reasons"] == [
        "holder-reference-unavailable-holder-unreachable"]
    assert f["relationship"] == "unknown"
    assert "holder-unreachable" in f["unavailability_reasons"]
    assert f["original_outcome_recovered"] is False


def test_reference_unavailable_recorded_separately_from_resolution(evaluator):
    # NC24: the reference cannot be obtained, yet resolution is
    # recorded as its own (satisfied) condition — an obtain failure is
    # not a resolution failure, and vice versa (R20).
    f = evaluator.evaluate(case("B1-NC24"), EVAL_TIME)
    assert f["original_operation_identified"] is False
    assert f["operation_reference_reasons"] == ["holder-reference-unavailable"]
    assert f["relationship"] == "unknown"
    assert "operation-reference-not-established" in f["unavailability_reasons"]
    assert f["successor_conditions"]["reference_available"] is False
    assert f["successor_conditions"]["reference_resolved"] is True
    f = evaluator.evaluate(case("B1-R20"), EVAL_TIME)
    assert f["successor_conditions"]["reference_available"] is True
    assert f["successor_conditions"]["reference_resolved"] is False


def test_legacy_flag_still_supplies_both_permissions(evaluator):
    # Compatibility rule (DESIGN-FREEZE-4): rounds 2-3 cases carry only
    # successor_authorized; it still governs both disclosures.
    f = evaluator.evaluate(case("B1-R18"), EVAL_TIME)
    assert f["successor_conditions"]["reference_authorized"] is False
    assert f["successor_conditions"]["assertion_authorized"] is False
    f = evaluator.evaluate(case("B1-R19"), EVAL_TIME)
    assert f["successor_conditions"]["reference_authorized"] is True
    assert f["successor_conditions"]["assertion_authorized"] is True
    # No holder at all: every condition is null, not false.
    f = evaluator.evaluate(case("B1-R01"), EVAL_TIME)
    assert all(v is None for v in f["successor_conditions"].values())


# --- Round-5 clarifications (Kayode / Ise, 2026-12-19) ----------------------

def test_recovered_assertion_usable_when_holder_unreachable(evaluator):
    # R24 (Kayode): reachability governs acquisition, not the validity
    # of evidence already recovered — for assertions, as round 4
    # established for the reference.
    f = evaluator.evaluate(case("B1-R24"), EVAL_TIME)
    assert f["original_operation_identified"] is True
    assert f["operation_reference_reasons"] == [
        "holder-reference-previously-recovered"]
    assert f["relationship"] == "retry-of"
    assert f["original_outcome_recovered"] is True
    assert "holder-unreachable" not in f["unavailability_reasons"]
    assert f["successor_conditions"]["holder_reachable"] is False


def test_matched_pair_unseen_retraction_identical_findings(evaluator):
    # R25 / NC25 (Ise's two-history test): byte-identical inputs whose
    # hidden histories differ — in NC25 the issuer retracted the
    # assertion after recovery and the successor never learns of it.
    # The findings must be identical in every field, and must record
    # no-known-retraction rather than confirmation.
    r25, nc25 = case("B1-R25"), case("B1-NC25")
    assert canonical(r25) == canonical(nc25)
    f_a = evaluator.evaluate(r25, EVAL_TIME)
    f_b = evaluator.evaluate(nc25, EVAL_TIME)
    assert f_a == f_b
    assert f_a["relationship"] == "retry-of"
    assert f_a["status_characterization"] == "no-known-retraction"
    assert f_a["status_known_through"] is None
    assert f_a["status_last_retrieved_at"] == "2026-12-16T18:00:00Z"
    assert f_a["reliance_permitted"] is True
    assert "reliance-without-confirmed-status" in f_a["reliance_reasons"]


def test_known_retraction_of_recovered_assertion(evaluator):
    # R27: recovery is not immunity — a known, authenticated, effective
    # retraction withdraws a recovered assertion, and no policy permits
    # reliance on it.
    f = evaluator.evaluate(case("B1-R27"), EVAL_TIME)
    assert f["relationship"] == "unknown"
    assert len(f["retracted_assertions"]) == 1
    assert f["status_characterization"] == "retracted"
    assert f["reliance_permitted"] is False
    assert f["reliance_reasons"] == ["no-valid-assertion-to-rely-on"]


def test_recovered_assertion_own_checks_still_apply(evaluator):
    # NC27 / NC28: a recovered assertion still faces its own expiry and
    # integrity checks even though the holder is unreachable.
    f = evaluator.evaluate(case("B1-NC27"), EVAL_TIME)
    assert f["relationship"] == "unknown"
    assert "expired" in f["unavailability_reasons"]
    assert f["original_operation_identified"] is True
    assert f["status_characterization"] is None
    f = evaluator.evaluate(case("B1-NC28"), EVAL_TIME)
    assert f["relationship"] == "unknown"
    assert "integrity-failure" in f["invalid_evidence"]
    assert f["original_operation_identified"] is True
    assert f["status_characterization"] is None


def test_status_coverage_requires_authoritative_evidence(evaluator):
    # R26: authoritative evidence through the evaluation time confirms
    # status; a require-confirmed-status policy then permits reliance.
    f = evaluator.evaluate(case("B1-R26"), EVAL_TIME)
    assert f["relationship"] == "retry-of"
    assert f["status_characterization"] == "confirmed-not-retracted"
    assert f["status_known_through"] == EVAL_TIME
    assert f["reliance_permitted"] is True
    assert f["reliance_reasons"] == ["status-confirmed-through-evaluation-time"]
    # R28: retrieval AT the evaluation time does not extend coverage
    # past the authoritative through-time a day earlier.
    f = evaluator.evaluate(case("B1-R28"), EVAL_TIME)
    assert f["status_characterization"] == "no-known-retraction"
    assert f["status_known_through"] == "2026-12-16T00:00:00Z"
    assert f["status_last_retrieved_at"] == EVAL_TIME


def test_reliance_is_a_separate_recorded_result(evaluator):
    # R28 vs NC29: identical status evidence, different policy. The
    # relationship finding and the status fields agree; only the
    # recorded reliance differs.
    f_permit = evaluator.evaluate(case("B1-R28"), EVAL_TIME)
    f_require = evaluator.evaluate(case("B1-NC29"), EVAL_TIME)
    assert f_permit["relationship"] == f_require["relationship"] == "retry-of"
    assert f_permit["status_characterization"] == \
        f_require["status_characterization"] == "no-known-retraction"
    assert f_permit["status_known_through"] == f_require["status_known_through"]
    assert f_permit["reliance_permitted"] is True
    assert "reliance-without-confirmed-status" in f_permit["reliance_reasons"]
    assert f_require["reliance_permitted"] is False
    assert f_require["reliance_reasons"] == [
        "status-not-confirmed-through-evaluation-time"]


def test_acquisition_still_gated_when_nothing_recovered(evaluator):
    # NC26: only the assertion is holder-carried and it was not
    # recovered — the unreachable holder still gates its acquisition,
    # while the direct reference path is unaffected.
    f = evaluator.evaluate(case("B1-NC26"), EVAL_TIME)
    assert f["original_operation_identified"] is True
    assert f["operation_reference_reasons"] == ["direct-reference"]
    assert f["original_outcome_recovered"] is True
    assert f["relationship"] == "unknown"
    assert "holder-unreachable" in f["unavailability_reasons"]
    # NC30: nothing recovered at all; retrieval alone establishes no
    # coverage and there is nothing to characterize or rely on.
    f = evaluator.evaluate(case("B1-NC30"), EVAL_TIME)
    assert f["original_operation_identified"] is False
    assert f["holder_retains_operation_reference"] is True
    assert f["operation_reference_reasons"] == [
        "holder-reference-unavailable-holder-unreachable"]
    assert f["relationship"] == "unknown"
    assert f["reliance_permitted"] is False
    assert f["status_characterization"] is None
    assert f["status_known_through"] is None
    assert f["status_last_retrieved_at"] == EVAL_TIME


def test_round5_fields_neutral_on_earlier_cases(evaluator):
    # No earlier case states a reliance policy or supplies status
    # evidence: reliance stays unrecorded, coverage stays null, and a
    # valid assertion is characterized honestly as no-known-retraction
    # (the earlier rounds never claimed confirmed status).
    f = evaluator.evaluate(case("B1-R01"), EVAL_TIME)
    assert f["reliance_permitted"] is None and f["reliance_reasons"] == []
    assert f["status_known_through"] is None
    assert f["status_last_retrieved_at"] is None
    assert f["status_characterization"] == "no-known-retraction"
    f = evaluator.evaluate(case("B1-NC11"), EVAL_TIME)
    assert f["status_characterization"] == "retracted"
    assert f["reliance_permitted"] is None
    f = evaluator.evaluate(case("B1-R03"), EVAL_TIME)
    assert f["status_characterization"] is None
