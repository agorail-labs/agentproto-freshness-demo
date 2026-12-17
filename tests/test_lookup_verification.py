"""Q1 regression: unverified lookup (Ise / Shuichi Kumon, AgentProto list,
16 Dec 2026).

Matched case: two histories produce byte-identical retained reports
claiming a revocation lookup was "attempted with a result: revoked".

  A. The lookup was in fact skipped; no lookup record exists.
  B. The lookup in fact ran, but its record is unavailable to the verifier.

Without independent lookup evidence, a verifier cannot distinguish A
from B. The expected finding in BOTH cases is that the lookup is NOT
VERIFIED. The verifier must not report "none attempted" in either case:
absence of a lookup record is not evidence that no lookup occurred
("none attempted" would require positive evidence that it was skipped).

This is a test expectation only. It introduces no protocol value, no new
field and no change to the demo's scenarios or findings vocabulary.
The verifier below is a test-local model of the reporting rule, in the
two-axis form discussed on Q1 (Lars: whether a check occurred vs what
result was reported; Matthew Moore: witness status kept apart from the
decision).
"""

import copy
import json

# The retained report is identical in both histories: it is the only
# artifact the verifier is given about the lookup.
RETAINED_REPORT = {
    "checkpoint": "decision-1",
    "lookup_claim": {"attempted": True, "result": "revoked"},
    "decision": "refused",
}


def verify_lookup(retained_report, independent_lookup_evidence):
    """Return the verifier's finding about the lookup itself.

    The retained report's own claim is never its own evidence. Only
    independent lookup evidence (e.g. a witness record of the lookup)
    can verify that a lookup occurred and what it returned.
    """
    if independent_lookup_evidence is None:
        return "lookup_not_verified"
    if independent_lookup_evidence.get("lookup_occurred") is True:
        return "lookup_verified_" + independent_lookup_evidence["result"]
    return "lookup_not_verified"


def history(skipped):
    """Ground truth differs; the retained report does not."""
    return {
        "ground_truth_lookup_occurred": not skipped,
        "lookup_record_available_to_verifier": False,
        "retained_report": copy.deepcopy(RETAINED_REPORT),
        "independent_lookup_evidence": None,
    }


def test_matched_reports_are_identical():
    a, b = history(skipped=True), history(skipped=False)
    assert json.dumps(a["retained_report"], sort_keys=True) == \
        json.dumps(b["retained_report"], sort_keys=True)


def test_lookup_not_verified_in_both_histories():
    for skipped in (True, False):
        h = history(skipped)
        finding = verify_lookup(h["retained_report"],
                                h["independent_lookup_evidence"])
        assert finding == "lookup_not_verified"


def test_verifier_does_not_infer_none_attempted():
    for skipped in (True, False):
        h = history(skipped)
        finding = verify_lookup(h["retained_report"],
                                h["independent_lookup_evidence"])
        assert finding != "none_attempted"
        assert "skipped" not in finding


def test_independent_evidence_distinguishes_when_present():
    # Positive control: with an independent witness record of the lookup,
    # the same verifier CAN verify it -- the matched-case limit is about
    # missing evidence, not about lookups being unverifiable in principle.
    evidence = {"lookup_occurred": True, "result": "revoked"}
    assert verify_lookup(RETAINED_REPORT, evidence) == "lookup_verified_revoked"
