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


