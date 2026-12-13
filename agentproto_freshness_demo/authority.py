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


class AuthorityUnavailable(Exception):
    """Raised by the yes/no baseline query when the authority is unreachable."""


class SimulatedAuthority:
    """Holds one synthetic authorization and a generation number.

    Every state change (grant, amend, revoke) increments the generation,
    mirroring the authority-maintained generation/epoch form of reference
    that CMN-13 gives as one possible form of an authorization state
    reference.
    """

    def __init__(self) -> None:
        self.generation = 0
        self.limit: int | None = None
        self.active = False
        self.available = True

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
        return self.generation

    def set_unavailable(self, unavailable: bool = True) -> None:
        self.available = not unavailable

    # -- queries ------------------------------------------------------------

    def is_active(self) -> bool:
        """The only question BASELINE mode can ask: a bare yes/no.

        Every failure mode collapses into this one answer (or, when the
        authority is unreachable, into an exception the caller can only
        report as a generic failure).
        """
        if not self.available:
            raise AuthorityUnavailable("simulated authority cannot be reached")
        return self.active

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
