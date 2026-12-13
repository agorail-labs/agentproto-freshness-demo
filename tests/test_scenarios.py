"""One test per scenario per mode, asserting exactly what EXPECTED.md
(v0.2, committed before the v0.2 code) states, plus unit tests.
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
    for scenario in ("F1", "F2", "F3a", "F4", "F5", "C2"):
        assert run_scenario(scenario, BASELINE).proceeded == run_scenario(scenario, WITH_ROWS).proceeded
    for scenario in ("F3b", "C1"):
        assert run_scenario(scenario, BASELINE).proceeded != run_scenario(scenario, WITH_ROWS).proceeded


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
