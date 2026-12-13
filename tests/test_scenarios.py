"""One test per scenario per mode, asserting exactly what EXPECTED.md
states (v0.2 expectations committed before the v0.2 code; v0.3 control
expectations committed before the v0.3 code), plus unit tests.
"""

import pytest

from agentproto_freshness_demo.agents import BASELINE, WITH_ROWS
from agentproto_freshness_demo.authority import SimulatedAuthority, VerificationStatus
from agentproto_freshness_demo.scenarios import run_scenario

# (scenario, mode, proceeded, signal) — transcribed from EXPECTED.md (v0.2).
# v0.2 corrects the baseline: it implements the adopted draft (CMN-10,
# CMN-12, B1-7, B1-8, B2-1 to B2-4, verification against current limits).
EXPECTED = [
    ("F1", BASELINE, True, "active"),
    ("F1", WITH_ROWS, True, "current"),
    ("F2", BASELINE, False, "check_failed"),   # blocked against the current limit (CMN-12)
    ("F2", WITH_ROWS, False, "stale"),
    ("F3a", BASELINE, False, "check_failed"),  # notice received (CMN-10), not-revoked check fails (B1-7)
    ("F3a", WITH_ROWS, False, "denied"),
    ("F3b", BASELINE, True, "active"),         # re-grant in flight: discontinuity invisible without CMN-13
    ("F3b", WITH_ROWS, False, "stale"),
    ("F4", BASELINE, False, "check_failed"),   # distinguishable from F5 in baseline (CMN-12, B1-8)
    ("F4", WITH_ROWS, False, "denied"),
    ("F5", BASELINE, False, "check_incomplete"),  # distinguishable from F4 in baseline (CMN-12, B1-8)
    ("F5", WITH_ROWS, False, "unavailable"),
    ("C1", BASELINE, True, "approved"),        # source substitution undetected (B2-5 only)
    ("C1", WITH_ROWS, False, "wrong_decision_source"),
    ("C2", BASELINE, False, "different_action"),  # replay rejected in baseline too (B2-3, B2-4)
    ("C2", WITH_ROWS, False, "uncorrelated_response"),
    # v0.3 controls (EXPECTED.md v0.3 section, committed before the code).
    ("F3b-cons", BASELINE, False, "check_failed"),   # pending op not authorized under replacement grant
    ("F3b-cons", WITH_ROWS, False, "stale"),         # generation mismatch reported explicitly
    ("F3b-reauth", BASELINE, True, "active"),        # fresh authorization under the replacement grant
    ("F3b-reauth", WITH_ROWS, True, "current"),
    ("C1-cons", BASELINE, False, "source_unestablished"),  # unknown source does not satisfy invoker-only policy
    ("C1-cons", WITH_ROWS, False, "wrong_decision_source"),  # identifies a policy decision
    ("C1-pos", BASELINE, True, "approved"),          # verified invoker decision (underlying evidence)
    ("C1-pos", WITH_ROWS, True, "approved"),
]


@pytest.mark.parametrize("scenario,mode,proceeded,signal", EXPECTED)
def test_scenario_matches_expected(scenario, mode, proceeded, signal):
    result = run_scenario(scenario, mode)
    assert result.proceeded is proceeded
    assert result.outcome.signal == signal


def test_baseline_distinguishes_failed_from_incomplete():
    # Adopted draft CMN-12 / B1-8, not CMN-14: a failed check and a
    # check that could not be completed are distinguishable in BASELINE.
    assert run_scenario("F4", BASELINE).outcome.signal == "check_failed"
    assert run_scenario("F5", BASELINE).outcome.signal == "check_incomplete"
    assert run_scenario("F4", BASELINE).outcome.signal != run_scenario("F5", BASELINE).outcome.signal


def test_revocation_is_notified_to_each_agent_along_the_chain():
    # Adopted draft CMN-10.
    from agentproto_freshness_demo.authority import SimulatedAuthority

    authority = SimulatedAuthority()
    authority.grant(100)
    authority.revoke()
    assert {n["to"] for n in authority.notifications} == {
        "orchestrator",
        "middle_agent",
        "acting_agent",
    }


def test_baseline_rejects_checkpoint_replay_by_action_binding():
    # Adopted draft B2-3 / B2-4, not B2-5.
    assert run_scenario("C2", BASELINE).proceeded is False


def test_only_f3b_and_c1_differ_in_action_outcome():
    # The original v0.2 limited-model comparison (kept, so labelled).
    for scenario in ("F1", "F2", "F3a", "F4", "F5", "C2"):
        assert run_scenario(scenario, BASELINE).proceeded == run_scenario(scenario, WITH_ROWS).proceeded
    for scenario in ("F3b", "C1"):
        assert run_scenario(scenario, BASELINE).proceeded != run_scenario(scenario, WITH_ROWS).proceeded


def test_v03_controls_do_not_differ_in_action_outcome():
    # In the v0.3 conservative and positive controls the same policy
    # applies in both modes, so the action outcomes agree; the rows add
    # explicitness, not a different outcome.
    for scenario in ("F3b-cons", "F3b-reauth", "C1-cons", "C1-pos"):
        assert run_scenario(scenario, BASELINE).proceeded == run_scenario(scenario, WITH_ROWS).proceeded


def test_f2_baseline_reports_scope_violation_as_its_reason():
    # CMN-4 / CMN-5: a scope violation is distinguishable from other
    # authorization failures in the baseline's reason.
    result = run_scenario("F2", BASELINE)
    assert result.proceeded is False
    assert result.outcome.reason == "scope_violation"
    assert "scope violation" in result.outcome.detail


def test_f2_with_rows_detail_does_not_suggest_rebasing_alone_permits():
    detail = run_scenario("F2", WITH_ROWS).outcome.detail
    assert "re-basing alone would not permit" in detail


def test_f3b_conservative_with_rows_reports_generation_mismatch():
    result = run_scenario("F3b-cons", WITH_ROWS)
    assert result.proceeded is False
    assert result.outcome.reason == "generation_mismatch"
    assert "generation mismatch" in result.outcome.detail
    assert "grant-1" in result.outcome.detail
    assert "grant-2" in result.outcome.detail


def test_c1_conservative_with_rows_identifies_a_policy_decision():
    result = run_scenario("C1-cons", WITH_ROWS)
    assert result.proceeded is False
    assert "policy decision" in result.outcome.detail


def test_f5_detail_states_no_automatic_retry():
    for mode in (BASELINE, WITH_ROWS):
        detail = run_scenario("F5", mode).outcome.detail
        assert "retryable" not in detail
    detail = run_scenario("F5", WITH_ROWS).outcome.detail
    assert "this action does not proceed" in detail
    assert "any later retry is governed by the applicable policy" in detail


def test_traces_recorded_in_both_modes():
    # v0.3: baseline traces as well as WITH-ROWS traces, including the
    # grant-specific revocation (F3b) and decision-source evidence (C1).
    for mode in (BASELINE, WITH_ROWS):
        f3b = run_scenario("F3b-cons", mode).example
        assert f3b["trace"]["relied_on_grant_id"] == "grant-1"
        assert f3b["trace"]["grant_in_force_at_decision"] == "grant-2"
        assert {n["grant_id"] for n in f3b["trace"]["revocation_notifications"]} == {"grant-1"}
        assert f3b["trace"]["pending_operation_authorized_under_grant_in_force"] is False
        c1 = run_scenario("C1-cons", mode).example
        assert c1["trace"]["required_decision_source"] == "invoker"
        assert c1["trace"]["decision_source_evidence"]
    reauth = run_scenario("F3b-reauth", BASELINE).example
    assert reauth["trace"]["pending_operation_authorized_under_grant_in_force"] is True


def test_with_rows_distinguishes_denial_from_outage():
    assert run_scenario("F4", WITH_ROWS).outcome.signal != run_scenario("F5", WITH_ROWS).outcome.signal


def test_baseline_message_carries_no_authorization_state_reference():
    example = run_scenario("F1", BASELINE).example
    assert "authorization_state_ref" not in example["request_message"]["metadata"]


def test_with_rows_message_carries_generation_it_relied_on():
    example = run_scenario("F1", WITH_ROWS).example
    ref = example["request_message"]["metadata"]["authorization_state_ref"]
    assert ref["generation"] == 1


def test_messages_are_labelled_as_not_a_protocol():
    example = run_scenario("F1", WITH_ROWS).example
    assert "not A2A" in example["request_message"]["metadata"]["dialog"]


def test_authority_generation_increments_on_every_change():
    authority = SimulatedAuthority()
    assert authority.grant(100) == 1
    assert authority.amend(30) == 2
    assert authority.revoke() == 3
    assert authority.grant(100) == 4


def test_authority_verify_statuses():
    authority = SimulatedAuthority()
    authority.grant(100)
    assert authority.verify(1).status is VerificationStatus.CURRENT
    assert authority.verify(99).status is VerificationStatus.STALE
    authority.revoke()
    assert authority.verify(1).status is VerificationStatus.DENIED
    authority.set_unavailable(True)
    assert authority.verify(1).status is VerificationStatus.UNAVAILABLE
