"""One test per scenario per mode, asserting exactly what EXPECTED.md
stated before any code was written, plus unit tests for the components.
"""

import pytest

from agentproto_freshness_demo.agents import BASELINE, WITH_ROWS
from agentproto_freshness_demo.authority import SimulatedAuthority, VerificationStatus
from agentproto_freshness_demo.scenarios import run_scenario

# (scenario, mode, proceeded, signal) — transcribed from EXPECTED.md.
EXPECTED = [
    ("F1", BASELINE, True, "active"),
    ("F1", WITH_ROWS, True, "current"),
    ("F2", BASELINE, True, "active"),          # proceeds over the new limit, undetected
    ("F2", WITH_ROWS, False, "stale"),
    ("F3", BASELINE, True, "active"),          # revoke + re-grant invisible
    ("F3", WITH_ROWS, False, "stale"),
    ("F4", BASELINE, False, "not_verified"),   # generic: same signal as F5
    ("F4", WITH_ROWS, False, "denied"),
    ("F5", BASELINE, False, "not_verified"),   # generic: same signal as F4
    ("F5", WITH_ROWS, False, "unavailable"),
    ("C1", BASELINE, True, "approved"),        # source substitution undetected
    ("C1", WITH_ROWS, False, "wrong_decision_source"),
    ("C2", BASELINE, True, "approved"),        # replay undetected
    ("C2", WITH_ROWS, False, "uncorrelated_response"),
]


@pytest.mark.parametrize("scenario,mode,proceeded,signal", EXPECTED)
def test_scenario_matches_expected(scenario, mode, proceeded, signal):
    result = run_scenario(scenario, mode)
    assert result.proceeded is proceeded
    assert result.outcome.signal == signal


def test_baseline_cannot_distinguish_denial_from_outage():
    assert run_scenario("F4", BASELINE).outcome.signal == run_scenario("F5", BASELINE).outcome.signal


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
