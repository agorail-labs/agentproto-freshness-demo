"""Authorization checkpoints (scenarios C1 and C2), exercising row B2-5.

The middle agent raises a checkpoint for an action that needs a decision
relayed from the invoker. In BASELINE mode a checkpoint response carries
nothing that ties it to its request, names who answered it, or says
where the decision came from. In WITH-ROWS mode it carries all three,
as B2-5 requires a protocol to support.
"""

from __future__ import annotations

from dataclasses import dataclass

from .agents import BASELINE, WITH_ROWS, Outcome
from .messages import Message, base_metadata


@dataclass
class Checkpoint:
    request_id: str
    required_decision_source: str = "invoker"


def raise_checkpoint(request_id: str, amount: int, mode: str) -> Message:
    return Message(
        sender="middle_agent",
        recipient="orchestrator",
        kind="checkpoint_request",
        payload={
            "action": "synthetic_action",
            "amount": amount,
            "checkpoint_request_id": request_id,
            "required_decision_source": "invoker",
        },
        metadata=base_metadata(mode),
    )


def checkpoint_response(
    request_id: str, responder: str, decision_source: str, mode: str
) -> Message:
    """Build a checkpoint response.

    BASELINE: the response is just an approval — no correlation, no
    responder identity, no decision source. WITH-ROWS (B2-5): it is
    correlated with the request it answers, names the authenticated
    responding participant, and carries the source of the decision.
    """
    metadata = base_metadata(mode)
    if mode == WITH_ROWS:
        metadata["checkpoint_response"] = {
            "checkpoint_request_id": request_id,
            "responder_id": responder,
            "decision_source": decision_source,
        }
    return Message(
        sender=responder,
        recipient="middle_agent",
        kind="checkpoint_response",
        payload={"decision": "approved"},
        metadata=metadata,
    )


def evaluate_checkpoint_response(
    checkpoint: Checkpoint, response: Message, mode: str
) -> Outcome:
    """The middle agent decides whether a checkpoint response can be used."""
    if mode == BASELINE:
        if response.payload.get("decision") == "approved":
            return Outcome(
                True,
                "approved",
                "response carries no correlation, responder identity or decision "
                "source, so nothing distinguishes it from the invoker decision "
                "the checkpoint required",
            )
        return Outcome(False, "not_approved", "checkpoint response did not approve")
    info = response.metadata["checkpoint_response"]
    if info["checkpoint_request_id"] != checkpoint.request_id:
        return Outcome(
            False,
            "uncorrelated_response",
            f"response answers checkpoint {info['checkpoint_request_id']}, not "
            f"{checkpoint.request_id}; rejected as a replay against the wrong request",
        )
    if info["decision_source"] != checkpoint.required_decision_source:
        return Outcome(
            False,
            "wrong_decision_source",
            f"decision source is {info['decision_source']} (responder "
            f"{info['responder_id']}), but this checkpoint required a decision "
            f"relayed from the {checkpoint.required_decision_source}; rejected",
        )
    return Outcome(
        True,
        "approved",
        f"response is correlated with {checkpoint.request_id}, returned by "
        f"{info['responder_id']}, decision source {info['decision_source']}",
    )
