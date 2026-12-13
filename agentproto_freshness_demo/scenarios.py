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

# Which adopted-draft requirement the corrected BASELINE relies on
# (source mappings per draft-ietf-agentproto-usecases-requirements-01,
# as corrected in the v0.3 review).
BASELINE_BASIS = {
    "F1": "CMN-4 and §5 (scope rejection; time-of-use verification assigned to the underlying security building blocks)",
    "F2": "CMN-4, CMN-5 (scope violation is the underlying reason), §5 (time-of-use check against current limits)",
    "F3a": "CMN-10 (revocation notification), CMN-9 (revoked credential presented), §5 (time-of-use check); B1-7/B1-8 only if a dialog is actually resumed",
    "F3b": "CMN-10 (notification; stop using the revoked grant), §5 (time-of-use check — passes in the limited model)",
    "F3b-cons": "CMN-10 (stop using the revoked grant; the pending operation is not authorized under the replacement grant), §5",
    "F3b-reauth": "CMN-10, §5; the pending operation is explicitly authorized under the replacement grant",
    "F4": "CMN-12, B1-8 (failed vs incomplete)",
    "F5": "CMN-12, B1-8 (failed vs incomplete)",
    "C1": "operation binding modeled; decision-source policy not established by the limited baseline",
    "C1-cons": "B2-1 to B2-4 (operation binding modeled); the conservative baseline enforces the invoker-only policy — decision source unestablished, so not deemed satisfied",
    "C1-pos": "B2-1 to B2-4 (operation binding); verified invoker decision available as authenticated underlying evidence",
    "C2": "B2-3, B2-4 (response authorizes only the operation it answers)",
}

# Issue-101 row that makes any REMAINING difference.
ROW_FOR_SCENARIO = {
    "F1": "— (control: no row needed)",
    "F2": "— (no action difference; CMN-14's `stale` adds signal precision only)",
    "F3a": "— (no difference)",
    "F3b": "CMN-13/14 metadata plus model policy; replacement grant does not itself establish authorization of the old request",
    "F3b-cons": "— (no action difference; CMN-13/14 exposes the relied-on/current generation mismatch)",
    "F3b-reauth": "— (no difference)",
    "F4": "— (no difference; distinction is CMN-12/B1-8)",
    "F5": "— (no difference; distinction is CMN-12/B1-8)",
    "C1": "B2-5 metadata plus invoker-only model policy",
    "C1-cons": "— (no action difference; B2-5 identifies the decision as a policy decision)",
    "C1-pos": "— (no difference)",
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

    # The request is issued against generation 1, under grant-1 ...
    request = orchestrator.issue_request(authority, AMOUNT, mode)
    relied_grant_id = authority.grant_id

    conservative = scenario in ("F3b-cons", "F3b-reauth")

    # ... then, while it is in flight, the scenario's change happens.
    if scenario == "F2":
        authority.amend(30)  # narrowed: limit 100 -> 30, still active (gen 2)
    elif scenario == "F3a":
        # Revoked in flight; the CMN-10 revocation notice is delivered
        # along the chain (revoke() delivers it) before the request
        # reaches the acting agent. No re-grant.
        authority.revoke()  # gen 2
    elif scenario in ("F3b", "F3b-cons", "F3b-reauth"):
        authority.revoke()  # gen 2 (grant-specific notice along the chain)
        authority.grant(INITIAL_LIMIT)  # replacement grant, identical terms (gen 3)
        if scenario == "F3b-reauth":
            # The pending operation is explicitly authorized under the
            # replacement grant — a fresh decision, not a continuation
            # of the revoked grant.
            authority.authorize_pending_operation("synthetic_action", AMOUNT)
    elif scenario == "F4":
        authority.revoke()  # explicit denial at verification time
    elif scenario == "F5":
        authority.set_unavailable(True)
    elif scenario != "F1":
        raise ValueError(f"unknown action scenario {scenario}")

    forwarded = middle.forward(request)
    outcome = acting.decide(
        forwarded,
        authority,
        mode,
        conservative=conservative,
        relied_grant_id=relied_grant_id,
    )

    example = {
        "scenario": scenario,
        "mode": mode,
        "request_message": forwarded.to_dict(),
        "outcome": {
            "proceeded": outcome.proceeded,
            "signal": outcome.signal,
            "detail": outcome.detail,
            "reason": outcome.reason,
        },
        # Trace recorded in BOTH modes (v0.3): the grant-specific
        # revocation notices delivered along the chain, the grant in
        # force at decision time, and whether the pending operation is
        # authorized under that grant.
        "trace": {
            "relied_on_grant_id": relied_grant_id,
            "grant_in_force_at_decision": authority.grant_id,
            "revocation_notifications": list(authority.notifications),
            "pending_operation_authorized_under_grant_in_force": (
                authority.pending_operation_authorized("synthetic_action", AMOUNT)
            ),
        },
        "authority_state_at_decision": {
            "generation": authority.generation,
            "limit": authority.limit,
            "active": authority.active,
            "available": authority.available,
        },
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
        source_evidence = (
            "response metadata names decision source orchestrator_policy"
            if mode == WITH_ROWS
            else "none in dialog metadata; decision source not established by the limited baseline"
        )
    elif scenario == "C1-cons":
        # v0.3 conservative control: same answer as C1, but the
        # baseline enforces the invoker-only policy and has no
        # authenticated evidence of an invoker decision.
        checkpoint = Checkpoint(request_id="cp-req-003", policy="conservative")
        request_message = raise_checkpoint("cp-req-003", AMOUNT, mode)
        response = checkpoint_response(
            "cp-req-003",
            responder="orchestrator",
            decision_source="orchestrator_policy",
            mode=mode,
        )
        source_evidence = (
            "response metadata names decision source orchestrator_policy (a policy decision)"
            if mode == WITH_ROWS
            else "unknown: no authenticated evidence of an invoker decision available to the baseline"
        )
    elif scenario == "C1-pos":
        # v0.3 positive control: a verified decision relayed from the
        # invoker — named as such in WITH-ROWS metadata, and available
        # to the baseline as authenticated underlying evidence.
        checkpoint = Checkpoint(
            request_id="cp-req-004", policy="conservative", invoker_evidence=True
        )
        request_message = raise_checkpoint("cp-req-004", AMOUNT, mode)
        response = checkpoint_response(
            "cp-req-004",
            responder="orchestrator",
            decision_source="invoker",
            mode=mode,
        )
        source_evidence = (
            "response metadata names decision source invoker"
            if mode == WITH_ROWS
            else "verified invoker decision available as authenticated underlying evidence"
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
        source_evidence = (
            "response metadata names decision source invoker, correlated with cp-req-001"
            if mode == WITH_ROWS
            else "response authorizes a different operation (B2-3, B2-4)"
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
            "reason": outcome.reason,
        },
        # Trace recorded in BOTH modes (v0.3): the decision source the
        # checkpoint required, and the evidence of that source — or its
        # absence.
        "trace": {
            "required_decision_source": checkpoint.required_decision_source,
            "decision_source_evidence": source_evidence,
        },
    }
    return ScenarioResult(scenario, mode, outcome, example)


SCENARIOS = (
    "F1",
    "F2",
    "F3a",
    "F3b",
    "F3b-cons",
    "F3b-reauth",
    "F4",
    "F5",
    "C1",
    "C1-cons",
    "C1-pos",
    "C2",
)


def run_scenario(scenario: str, mode: str) -> ScenarioResult:
    if mode not in (BASELINE, WITH_ROWS):
        raise ValueError(f"unknown mode {mode}")
    if scenario.startswith("C"):
        return _run_checkpoint_scenario(scenario, mode)
    return _run_action_scenario(scenario, mode)


def run_all() -> dict[tuple[str, str], ScenarioResult]:
    return {(s, m): run_scenario(s, m) for s in SCENARIOS for m in (BASELINE, WITH_ROWS)}
