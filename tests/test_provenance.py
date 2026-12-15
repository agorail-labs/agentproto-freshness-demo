"""Tests for the delegation-provenance extension (provenance.py).

The case is Andrii Akhtanin's Architecture Q1 example of 15 December
2026: two independent, current mandates (A payment-specific, B
standing), a local grant issued under one of them, and a bank whose
policy requires derivation from A. Nothing is revoked, so no
freshness or generation signal distinguishes the runs.
"""

import json

from agentproto_freshness_demo.provenance import (
    MANDATE_A,
    MANDATE_B,
    run_provenance_case,
)


def _trace_json(result) -> str:
    return json.dumps(result.bank_trace, sort_keys=True)


def test_undisclosed_runs_are_indistinguishable_to_the_bank():
    # The core of the example: with no derivation evidence, what the
    # bank receives is byte-identical whether the gateway used the
    # payment-specific mandate A or the standing mandate B. Any
    # verdict difference between these runs would be invented, not
    # verified.
    a = run_provenance_case(MANDATE_A, disclose_basis=False)
    b = run_provenance_case(MANDATE_B, disclose_basis=False)
    assert _trace_json(a) == _trace_json(b)


def test_undisclosed_provenance_is_unknown_in_both_runs():
    # The grant validates in both runs, but the derivation policy
    # cannot be shown satisfied, so the payment is withheld and the
    # provenance reported unknown -- not "continuation verified" in
    # the A run and not "alternative authority" in the B run.
    for mandate in (MANDATE_A, MANDATE_B):
        result = run_provenance_case(mandate, disclose_basis=False)
        assert result.verdict == "provenance_unknown"
        assert result.payment_released is False


def test_disclosed_basis_under_required_mandate_satisfies_the_check():
    result = run_provenance_case(MANDATE_A, disclose_basis=True)
    assert result.verdict == "derived_from_required_mandate"
    assert result.payment_released is True


def test_disclosed_basis_under_other_mandate_is_verified_alternative():
    # Distinct from unknown: the bank establishes that the grant
    # derives from B. The payment is still withheld (the policy
    # requires A), but on established facts, and no further evidence
    # about this grant could change the answer.
    result = run_provenance_case(MANDATE_B, disclose_basis=True)
    assert result.verdict == "derived_from_other_mandate"
    assert result.payment_released is False


def test_the_only_trace_difference_is_the_disclosed_basis_reference():
    # Issuer, scope, amount, state generation, ADID chain and
    # original principal -- everything PR #26's typed relationships
    # and PR #27's cascaded-dialog metadata carry -- are the same in
    # all four runs. The basis reference is the single addition that
    # separates the three verdicts.
    traces = {
        (m.mandate_id, d): run_provenance_case(m, disclose_basis=d).bank_trace
        for m in (MANDATE_A, MANDATE_B)
        for d in (False, True)
    }
    for trace in traces.values():
        msg = trace[0]
        assert msg["metadata"]["issuer"] == "gateway"
        assert msg["metadata"]["original_principal"] == "buyer"
        assert msg["metadata"]["adid_chain"] == [167, 293]
        assert msg["metadata"]["authorization_state_ref"] == {"generation": 1}
        assert msg["payload"]["amount"] == 50
    assert "basis_ref" not in traces[("mandate-A", False)][0]["metadata"]
    assert traces[("mandate-A", True)][0]["metadata"]["basis_ref"] == "mandate-A"
    assert traces[("mandate-B", True)][0]["metadata"]["basis_ref"] == "mandate-B"
