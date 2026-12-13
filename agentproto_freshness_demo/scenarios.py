"""The scenarios, each run in both modes (F3 in two variants, F3a/F3b).

Every scenario starts from the same setup (see EXPECTED.md): a synthetic
authorization with limit 100 granted at generation 1, and a request for
50 units travelling orchestrator -> middle agent -> acting agent. What
differs is what happens to the authorization — or to the checkpoint —
while the request is in flight.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .agents import BASELINE, WITH_ROWS, ActingAgent, MiddleAgent, Orchestrator, Outcome
from .authority import SimulatedAuthority
from .checkpoints import Checkpoint, checkpoint_response, evaluate_checkpoint_response, raise_checkpoint

AMOUNT = 50
INITIAL_LIMIT = 100

# Which adopted-draft requirement the corrected BASELINE relies on.
BASELINE_BASIS = {
    "F1": "CMN-12 (verification at acting time)",
    "F2": "CMN-12 (verification against current limits)",
    "F3a": "CMN-10 (revocation notification), B1-7 (not-revoked check), B1-8",
    "F3b": "CMN-10 (notification), CMN-12 (check at acting time — passes)",
    "F4": "CMN-12, B1-8 (failed vs incomplete)",
    "F5": "CMN-12, B1-8 (failed vs incomplete)",
    "C1": "B2-1, B2-2, B2-3, B2-4 (all satisfied — baseline cannot catch this)",
    "C2": "B2-3, B2-4 (response authorizes only the operation it answers)",
}

# Issue-101 row that makes any REMAINING difference (v0.2).
ROW_FOR_SCENARIO = {
    "F1": "— (control: no row needed)",
    "F2": "— (no action difference; CMN-14's `stale` adds signal precision only)",
    "F3a": "— (no difference)",
    "F3b": "CMN-13, surfaced through CMN-14",
    "F4": "— (no difference; distinction is CMN-12/B1-8)",
    "F5": "— (no difference; distinction is CMN-12/B1-8)",
    "C1": "B2-5",
    "C2": "— (no action difference; B2-5 catches it by correlation, baseline by B2-3/B2-4)",
}


@dataclass
class ScenarioResult:
    scenario: str
    mode: str
    outcome: Outcome
    example: dict = field(default_factory=dict)

    @property
    def proceeded(self) -> bool:
        return self.outcome.proceeded


def _fresh_authority() -> SimulatedAuthority:
    authority = SimulatedAuthority()
    authority.grant(INITIAL_LIMIT)  # generation 1
    return authority


def _run_action_scenario(scenario: str, mode: str) -> ScenarioResult:
    authority = _fresh_authority()
    orchestrator, middle, acting = Orchestrator(), MiddleAgent(), ActingAgent()

    # The request is issued against generation 1 ...
    request = orchestrator.issue_request(authority, AMOUNT, mode)

    # ... then, while it is in flight, the scenario's change happens.
    if scenario == "F2":
        authority.amend(30)  # narrowed: limit 100 -> 30, still active (gen 2)
    elif scenario == "F3a":
        # Revoked in flight; the CMN-10 revocation notice is delivered
        # along the chain (revoke() delivers it) before the request
        # reaches the acting agent. No re-grant.
        authority.revoke()  # gen 2
    elif scenario == "F3b":
        authority.revoke()  # gen 2 (notice delivered along the chain)
        authority.grant(INITIAL_LIMIT)  # re-granted, identical terms (gen 3)
    elif scenario == "F4":
        authority.revoke()  # explicit denial at verification time
    elif scenario == "F5":
        authority.set_unavailable(True)
    elif scenario != "F1":
        raise ValueError(f"unknown action scenario {scenario}")

    forwarded = middle.forward(request)
    outcome = acting.decide(forwarded, authority, mode)

    example = {
        "scenario": scenario,
        "mode": mode,
        "request_message": forwarded.to_dict(),
        "outcome": {
            "proceeded": outcome.proceeded,
            "signal": outcome.signal,
            "detail": outcome.detail,
        },
    }
    if mode == WITH_ROWS:
        example["authority_state_at_decision"] = {
            "generation": authority.generation,
            "limit": authority.limit,
            "active": authority.active,
            "available": authority.available,
        }
    return ScenarioResult(scenario, mode, outcome, example)


def _run_checkpoint_scenario(scenario: str, mode: str) -> ScenarioResult:
    if scenario == "C1":
        checkpoint = Checkpoint(request_id="cp-req-001")
        request_message = raise_checkpoint("cp-req-001", AMOUNT, mode)
        # The orchestrator answers from its own policy instead of
        # relaying a decision from the invoker.
        response = checkpoint_response(
            "cp-req-001",
            responder="orchestrator",
            decision_source="orchestrator_policy",
            mode=mode,
        )
    elif scenario == "C2":
        checkpoint = Checkpoint(request_id="cp-req-002")
        request_message = raise_checkpoint("cp-req-002", AMOUNT, mode)
        # A response that answered an earlier, different request
        # (cp-req-001, responder relaying the invoker) is replayed here.
        response = checkpoint_response(
            "cp-req-001",
            responder="orchestrator",
            decision_source="invoker",
            mode=mode,
        )
    else:
        raise ValueError(f"unknown checkpoint scenario {scenario}")

    outcome = evaluate_checkpoint_response(checkpoint, response, mode)
    example = {
        "scenario": scenario,
        "mode": mode,
        "checkpoint_request_message": request_message.to_dict(),
        "checkpoint_response_message": response.to_dict(),
        "outcome": {
            "proceeded": outcome.proceeded,
            "signal": outcome.signal,
            "detail": outcome.detail,
        },
    }
    return ScenarioResult(scenario, mode, outcome, example)


SCENARIOS = ("F1", "F2", "F3a", "F3b", "F4", "F5", "C1", "C2")


def run_scenario(scenario: str, mode: str) -> ScenarioResult:
    if mode not in (BASELINE, WITH_ROWS):
        raise ValueError(f"unknown mode {mode}")
    if scenario.startswith("C"):
        return _run_checkpoint_scenario(scenario, mode)
    return _run_action_scenario(scenario, mode)


def run_all() -> dict[tuple[str, str], ScenarioResult]:
    return {(s, m): run_scenario(s, m) for s in SCENARIOS for m in (BASELINE, WITH_ROWS)}
