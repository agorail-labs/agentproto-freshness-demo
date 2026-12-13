"""A simulated authorization authority.

This is a simulation only. It defines no authorization mechanism: it is a
stand-in state holder whose only job is to change state (grant, amend,
revoke, re-grant) and to answer questions about that state, so the demo
can show what a dialog layer can or cannot detect about those changes.

See LIMITS.md.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class VerificationStatus(Enum):
    """The statuses row CMN-14 requires a verification signal to distinguish.

    CURRENT is the remaining case: the evidence matches the authority's
    present state. As CMN-14 states, none of these statuses itself
    establishes that an authorization is currently valid.
    """

    CURRENT = "current"
    DENIED = "denied"
    STALE = "stale"
    UNAVAILABLE = "unavailable"


@dataclass(frozen=True)
class VerificationResult:
    status: VerificationStatus
    current_generation: int | None
    current_limit: int | None
    active: bool | None


class BaselineCheckStatus(Enum):
    """The corrected BASELINE check (adopted draft CMN-12 / B1-8).

    A check that completes and fails is distinguishable from a check
    that could not be completed -- that distinction is required by the
    adopted draft (CMN-12, B1-8), not introduced by issue 101.
    """

    OK = "ok"
    FAILED = "failed"
    INCOMPLETE = "incomplete"


@dataclass(frozen=True)
class BaselineCheck:
    status: BaselineCheckStatus
    active: bool | None
    current_limit: int | None
    revocation_notified: bool


class SimulatedAuthority:
    """Holds one synthetic authorization and a generation number.

    Every state change (grant, amend, revoke) increments the generation,
    mirroring the authority-maintained generation/epoch form of reference
    that CMN-13 gives as one possible form of an authorization state
    reference.
    """

    #: The delegation chain, for CMN-10 revocation notification.
    CHAIN_AGENTS = ("orchestrator", "middle_agent", "acting_agent")

    def __init__(self) -> None:
        self.generation = 0
        self.limit: int | None = None
        self.active = False
        self.available = True
        #: Revocation notices delivered, one per agent along the chain
        #: (adopted draft CMN-10).
        self.notifications: list[dict] = []

    # -- state changes -----------------------------------------------------

    def grant(self, limit: int) -> int:
        self.generation += 1
        self.limit = limit
        self.active = True
        return self.generation

    def amend(self, new_limit: int) -> int:
        """Change the terms (here: narrow the limit) without revoking."""
        self.generation += 1
        self.limit = new_limit
        return self.generation

    def revoke(self) -> int:
        self.generation += 1
        self.active = False
        # CMN-10: notify each agent along the delegation chain, so that
        # affected agents stop using the authorization.
        for agent in self.CHAIN_AGENTS:
            self.notifications.append(
                {"event": "revocation_notice", "to": agent, "generation": self.generation}
            )
        return self.generation

    @property
    def revocation_notified(self) -> bool:
        return bool(self.notifications)

    def set_unavailable(self, unavailable: bool = True) -> None:
        self.available = not unavailable

    # -- queries ------------------------------------------------------------

    def check_at_acting(self, amount: int) -> BaselineCheck:
        """The corrected BASELINE query (adopted draft, not issue 101).

        Verifies the action against the authorization in force at the
        time of acting, including its current limits (CMN-12), after a
        not-revoked check (B1-7), and distinguishes a failed check from
        one that could not be completed (CMN-12, B1-8). It carries no
        authorization state reference, so it cannot tell whether the
        grant in force is the same grant the request relied on.
        """
        if not self.available:
            return BaselineCheck(
                BaselineCheckStatus.INCOMPLETE, None, None, self.revocation_notified
            )
        if not self.active:
            return BaselineCheck(
                BaselineCheckStatus.FAILED, False, self.limit, self.revocation_notified
            )
        if self.limit is not None and amount > self.limit:
            return BaselineCheck(
                BaselineCheckStatus.FAILED, True, self.limit, self.revocation_notified
            )
        return BaselineCheck(
            BaselineCheckStatus.OK, True, self.limit, self.revocation_notified
        )

    def verify(self, relied_generation: int) -> VerificationResult:
        """The WITH-ROWS query: distinguish denied, stale and unavailable."""
        if not self.available:
            return VerificationResult(
                VerificationStatus.UNAVAILABLE, None, None, None
            )
        if not self.active:
            return VerificationResult(
                VerificationStatus.DENIED, self.generation, self.limit, False
            )
        if relied_generation != self.generation:
            return VerificationResult(
                VerificationStatus.STALE, self.generation, self.limit, True
            )
        return VerificationResult(
            VerificationStatus.CURRENT, self.generation, self.limit, True
        )
