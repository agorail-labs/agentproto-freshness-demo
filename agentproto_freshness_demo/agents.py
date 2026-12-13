"""Three agents: orchestrator, middle agent, acting agent.

The orchestrator issues a request that relies on an authorization granted
earlier by the simulated authority. The middle agent forwards it. The
acting agent verifies with the authority before acting — in BASELINE
mode with everything the adopted draft already requires (revocation
notification CMN-10, a not-revoked check B1-7, a failed/incomplete
distinction CMN-12/B1-8, and verification against the authorization in
force including its current limits), and in WITH-ROWS mode additionally
with the generation the request relied on (CMN-13) and a status that
distinguishes denied, stale and unavailable (CMN-14).
"""

from __future__ import annotations

from dataclasses import dataclass

from .authority import BaselineCheckStatus, SimulatedAuthority, VerificationStatus
from .messages import AUTHORITY_ID, Message, base_metadata

BASELINE = "baseline"
WITH_ROWS = "with-rows"
MODES = (BASELINE, WITH_ROWS)


@dataclass
class Outcome:
    proceeded: bool
    signal: str
    detail: str


class Orchestrator:
    name = "orchestrator"

    def issue_request(self, authority: SimulatedAuthority, amount: int, mode: str) -> Message:
        """Issue a request relying on the authorization as it stands now.

        In WITH-ROWS mode the message carries, in its metadata, the
        generation it relied on. In BASELINE mode it carries nothing
        about the authorization state.
        """
        metadata = base_metadata(mode)
        if mode == WITH_ROWS:
            metadata["authorization_state_ref"] = {
                "authority": AUTHORITY_ID,
                "generation": authority.generation,
            }
        return Message(
            sender=self.name,
            recipient="middle_agent",
            kind="action_request",
            payload={"action": "synthetic_action", "amount": amount},
            metadata=metadata,
        )


class MiddleAgent:
    name = "middle_agent"

    def forward(self, message: Message) -> Message:
        """Forward the request unchanged, apart from the hop's addressing."""
        return Message(
            sender=self.name,
            recipient="acting_agent",
            kind=message.kind,
            payload=dict(message.payload),
            metadata=dict(message.metadata),
        )


class ActingAgent:
    name = "acting_agent"

    def decide(self, message: Message, authority: SimulatedAuthority, mode: str) -> Outcome:
        amount = message.payload["amount"]
        if mode == BASELINE:
            return self._decide_baseline(authority, amount)
        return self._decide_with_rows(message, authority, amount)

    def _decide_baseline(self, authority: SimulatedAuthority, amount: int) -> Outcome:
        # The corrected baseline (adopted draft): a revocation is
        # notified along the chain (CMN-10); on the request's arrival
        # the acting agent checks the authorization as not revoked
        # (B1-7) and verifies the action against the authorization in
        # force at acting time, including its current limits (CMN-12);
        # a failed check is distinguishable from one that could not be
        # completed (CMN-12, B1-8). What the baseline cannot do is tell
        # whether the grant in force is the same grant the request
        # relied on -- it carries no state reference (that is CMN-13).
        check = authority.check_at_acting(amount)
        if check.status is BaselineCheckStatus.INCOMPLETE:
            return Outcome(
                False,
                "check_incomplete",
                "the check could not be completed (authority unreachable); "
                "distinguishable from a failed check (CMN-12, B1-8)",
            )
        if check.status is BaselineCheckStatus.FAILED:
            if not check.active:
                reason = "the authorization is not in force (revoked or denied)"
                if check.revocation_notified:
                    reason += "; a revocation notice was delivered along the chain (CMN-10)"
            else:
                reason = (
                    f"amount {amount} exceeds the current limit "
                    f"{check.current_limit} of the authorization in force"
                )
            return Outcome(False, "check_failed", f"the check completed and failed: {reason}")
        detail = (
            "checked at acting time against the authorization in force: "
            f"active, amount {amount} within current limit {check.current_limit}"
        )
        if check.revocation_notified:
            detail += (
                "; a revocation notice was received along the chain (CMN-10), "
                "but an authorization is in force again on the terms checked -- "
                "the baseline carries no state reference, so it cannot tell "
                "whether this is the grant the request relied on or a replacement"
            )
        return Outcome(True, "active", detail)

    def _decide_with_rows(
        self, message: Message, authority: SimulatedAuthority, amount: int
    ) -> Outcome:
        relied = message.metadata["authorization_state_ref"]["generation"]
        result = authority.verify(relied)
        status = result.status
        if status is VerificationStatus.CURRENT:
            if amount <= result.current_limit:
                return Outcome(
                    True,
                    status.value,
                    f"relied generation {relied} matches the authority's current "
                    f"generation; amount {amount} is within limit {result.current_limit}",
                )
            return Outcome(
                False,
                status.value,
                f"amount {amount} exceeds current limit {result.current_limit}",
            )
        if status is VerificationStatus.STALE:
            return Outcome(
                False,
                status.value,
                f"request relied on generation {relied}; the authority is now at "
                f"generation {result.current_generation} (active={result.active}, "
                f"limit={result.current_limit}). Blocked on the stale evidence; "
                "proceeding would require re-basing the request on the current "
                "generation, which is a new decision outside this run",
            )
        if status is VerificationStatus.DENIED:
            return Outcome(False, status.value, "the authority explicitly denies this authorization")
        return Outcome(
            False,
            status.value,
            "verification could not be completed; distinguishable from a denial, "
            "so this is retryable rather than a refusal",
        )
