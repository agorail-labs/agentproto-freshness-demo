"""Three agents: orchestrator, middle agent, acting agent.

The orchestrator issues a request that relies on an authorization granted
earlier by the simulated authority. The middle agent forwards it. The
acting agent verifies with the authority before acting — in BASELINE
mode with a yes/no question only, in WITH-ROWS mode with the generation
the request relied on (CMN-13) and a status that distinguishes denied,
stale and unavailable (CMN-14).
"""

from __future__ import annotations

from dataclasses import dataclass

from .authority import AuthorityUnavailable, SimulatedAuthority, VerificationStatus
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
        # The only question available: "is it active?" Every failure —
        # denial, outage — arrives as the same generic signal, and an
        # active-but-changed authorization is invisible.
        try:
            active = authority.is_active()
        except AuthorityUnavailable:
            return Outcome(False, "not_verified", "authority could not be reached")
        if active:
            return Outcome(
                True,
                "active",
                "authority answered 'active'; no state reference was carried, "
                "so no change since the request was issued can be detected",
            )
        return Outcome(False, "not_verified", "authority did not confirm the authorization")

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
