"""Authorization checkpoints (scenarios C1 and C2).

The middle agent raises a checkpoint for a specific operation (adopted
draft B2-1, B2-4). In BOTH modes a checkpoint response states the
specific operation it authorizes, and authorizes only that operation
(adopted draft B2-3) -- so a response replayed against a different
operation is rejected in BASELINE too. What only WITH-ROWS adds
(issue 101, row B2-5) is dialog-metadata correlation with the request,
the identity of the responding participant, and the decision source.
"""

from __future__ import annotations

from dataclasses import dataclass

from .agents import BASELINE, WITH_ROWS, Outcome
from .messages import Message, base_metadata


@dataclass
class Checkpoint:
    request_id: str
    required_decision_source: str = "invoker"
    #: "limited" (the v0.2 model: the baseline does not establish
    #: decision source) or "conservative" (the v0.3 controls: the
    #: baseline enforces the same invoker-only policy, using
    #: authenticated underlying evidence where it has it, and blocks
    #: where the decision source is unestablished).
    policy: str = "limited"
    #: Whether a verified decision relayed from the invoker is
    #: available to the baseline as authenticated underlying evidence
    #: (the v0.3 C1 positive control).
    invoker_evidence: bool = False

    @property
    def operation_id(self) -> str:
        """The specific operation this checkpoint asks about (B2-4)."""
        return f"op-{self.request_id}"


def raise_checkpoint(request_id: str, amount: int, mode: str) -> Message:
    return Message(
        sender="middle_agent",
        recipient="orchestrator",
        kind="checkpoint_request",
        payload={
            "action": "synthetic_action",
            "amount": amount,
            "operation_id": f"op-{request_id}",
            "checkpoint_request_id": request_id,
            "required_decision_source": "invoker",
        },
        metadata=base_metadata(mode),
    )


def checkpoint_response(
    request_id: str, responder: str, decision_source: str, mode: str
) -> Message:
    """Build a checkpoint response.

    BOTH modes: the response states the specific operation it
    authorizes (adopted draft B2-3, B2-4). BASELINE: nothing more --
    no dialog-metadata correlation, no responder identity, no decision
    source. WITH-ROWS (B2-5): the response metadata is also correlated
    with the request it answers, names the authenticated responding
    participant, and carries the source of the decision.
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
        payload={"decision": "approved", "authorized_operation": f"op-{request_id}"},
        metadata=metadata,
    )


def evaluate_checkpoint_response(
    checkpoint: Checkpoint, response: Message, mode: str
) -> Outcome:
    """The middle agent decides whether a checkpoint response can be used."""
    if mode == BASELINE:
        if response.payload.get("decision") != "approved":
            return Outcome(False, "not_approved", "checkpoint response did not approve")
        # Adopted draft B2-3/B2-4: a checkpoint response authorizes only
        # the specific operation in the request it answers.
        if response.payload.get("authorized_operation") != checkpoint.operation_id:
            return Outcome(
                False,
                "different_action",
                f"response authorizes {response.payload.get('authorized_operation')}, "
                f"not the operation in this request ({checkpoint.operation_id}); "
                "a checkpoint response authorizes only the action in the request "
                "it answers (B2-3, B2-4), so the replay does not authorize this action",
            )
        if checkpoint.policy == "conservative":
            # The v0.3 conservative baseline enforces the same
            # invoker-only policy as WITH-ROWS. It can use authenticated
            # underlying evidence of an invoker decision where it has
            # it; where the decision source is unknown — no such
            # evidence — an approval whose source is unknown does not
            # satisfy a policy requiring the invoker's decision.
            if checkpoint.invoker_evidence:
                return Outcome(
                    True,
                    "approved",
                    "response authorizes the operation in this request (B2-3), "
                    "and a verified decision relayed from the invoker is "
                    "available as authenticated underlying evidence, so the "
                    "invoker-only policy is satisfied",
                )
            return Outcome(
                False,
                "source_unestablished",
                "response authorizes the operation in this request (B2-3), but "
                "its decision source is unknown: no authenticated evidence "
                "establishes that the decision was relayed from the invoker, "
                "and an approval whose source is unknown does not satisfy "
                "this checkpoint's invoker-only policy, so the action does "
                "not proceed",
                reason="decision_source_unestablished",
            )
        return Outcome(
            True,
            "approved",
            "response authorizes the operation in this request (B2-3); it carries "
            "no responder identity or decision source in dialog metadata, so "
            "nothing distinguishes its decision source from the invoker decision "
            "the checkpoint required",
        )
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
            f"the response identifies the decision as a policy decision: "
            f"decision source is {info['decision_source']} (responder "
            f"{info['responder_id']}), not a decision relayed from the "
            f"{checkpoint.required_decision_source} as this checkpoint "
            "required; rejected",
        )
    if response.payload.get("authorized_operation") != checkpoint.operation_id:
        return Outcome(
            False,
            "different_action",
            f"response authorizes {response.payload.get('authorized_operation')}, "
            f"not the operation in this request ({checkpoint.operation_id}) (B2-3, B2-4)",
        )
    return Outcome(
        True,
        "approved",
        f"response is correlated with {checkpoint.request_id}, returned by "
        f"{info['responder_id']}, decision source {info['decision_source']}",
    )
