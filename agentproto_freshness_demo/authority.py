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
    current_grant_id: str | None = None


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
    #: Why a completed check failed, where the adopted draft requires
    #: the reason to be distinguishable: "scope_violation" (CMN-4 /
    #: CMN-5: the request exceeds or contradicts the delegated scope),
    #: "not_in_force", or "not_authorized_under_replacement_grant"
    #: (the conservative F3b control). None when the check passes or
    #: could not be completed.
    reason: str | None = None
    current_grant_id: str | None = None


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
        #: Identity of the grant currently in force. Each grant() is a
        #: distinct grant ("grant-1", "grant-2", ...), so a re-grant
        #: after a revocation is a replacement grant, not a continuation
        #: of the revoked one. The dialog baseline carries no reference
        #: to it; it is the authority's own state, and a baseline that
        #: retains revoked-grant identity (the v0.3 conservative
        #: controls) can use the revocation notices below, which are
        #: grant-specific.
        self._grant_counter = 0
        self.grant_id: str | None = None
        #: Revocation notices delivered, one per agent along the chain
        #: (adopted draft CMN-10). Each notice names the grant revoked.
        self.notifications: list[dict] = []
        #: Operations explicitly authorized under the grant currently in
        #: force, as (grant_id, action, amount). Used by the v0.3
        #: reauthorized control: a pending operation proceeds after a
        #: re-grant only if it was explicitly authorized under the
        #: replacement grant.
        self.pending_authorizations: set[tuple[str, str, int]] = set()

    # -- state changes -----------------------------------------------------

    def grant(self, limit: int) -> int:
        self.generation += 1
        self._grant_counter += 1
        self.grant_id = f"grant-{self._grant_counter}"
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
        # affected agents stop using the authorization. The notice is
        # grant-specific: it names the grant that was revoked.
        for agent in self.CHAIN_AGENTS:
            self.notifications.append(
                {
                    "event": "revocation_notice",
                    "to": agent,
                    "generation": self.generation,
                    "grant_id": self.grant_id,
                }
            )
        return self.generation

    def authorize_pending_operation(self, action: str, amount: int) -> None:
        """Explicitly authorize a specific pending operation under the
        grant currently in force (the v0.3 F3b reauthorized control).

        This is a fresh authorization decision under the current grant;
        it does not revive or continue a revoked grant.
        """
        if self.grant_id is not None:
            self.pending_authorizations.add((self.grant_id, action, amount))

    def pending_operation_authorized(self, action: str, amount: int) -> bool:
        """Whether this specific operation has been explicitly
        authorized under the grant currently in force."""
        return (self.grant_id, action, amount) in self.pending_authorizations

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
                BaselineCheckStatus.INCOMPLETE,
                None,
                None,
                self.revocation_notified,
                current_grant_id=self.grant_id,
            )
        if not self.active:
            return BaselineCheck(
                BaselineCheckStatus.FAILED,
                False,
                self.limit,
                self.revocation_notified,
                reason="not_in_force",
                current_grant_id=self.grant_id,
            )
        if self.limit is not None and amount > self.limit:
            # CMN-4 / CMN-5: a request exceeding the delegated scope is
            # rejected with a scope-violation reason, distinct from
            # other authorization failures.
            return BaselineCheck(
                BaselineCheckStatus.FAILED,
                True,
                self.limit,
                self.revocation_notified,
                reason="scope_violation",
                current_grant_id=self.grant_id,
            )
        return BaselineCheck(
            BaselineCheckStatus.OK,
            True,
            self.limit,
            self.revocation_notified,
            current_grant_id=self.grant_id,
        )

    def check_at_acting_conservative(
        self, amount: int, action: str, relied_grant_id: str | None
    ) -> BaselineCheck:
        """The v0.3 conservative BASELINE query (F3b controls).

        Like check_at_acting, plus the conservative revocation policy
        the review requires the fair baseline to model: when the grant
        the pending operation relied on was revoked and replaced, the
        pending operation is not usable under the replacement grant
        unless it has been explicitly authorized under that grant
        (CMN-10: affected agents stop using the revoked authorization;
        a replacement grant does not itself reauthorize the pending
        operation). A baseline can know this without any dialog
        metadata: the CMN-10 revocation notice is grant-specific, and
        the acting agent can retain which grant its pending operation
        was issued under.
        """
        check = self.check_at_acting(amount)
        if check.status is not BaselineCheckStatus.OK:
            return check
        if (
            relied_grant_id is not None
            and self.grant_id is not None
            and relied_grant_id != self.grant_id
            and not self.pending_operation_authorized(action, amount)
        ):
            return BaselineCheck(
                BaselineCheckStatus.FAILED,
                True,
                self.limit,
                self.revocation_notified,
                reason="not_authorized_under_replacement_grant",
                current_grant_id=self.grant_id,
            )
        return check

    def verify(self, relied_generation: int) -> VerificationResult:
        """The WITH-ROWS query: distinguish denied, stale and unavailable."""
        if not self.available:
            return VerificationResult(
                VerificationStatus.UNAVAILABLE, None, None, None, self.grant_id
            )
        if not self.active:
            return VerificationResult(
                VerificationStatus.DENIED, self.generation, self.limit, False, self.grant_id
            )
        if relied_generation != self.generation:
            return VerificationResult(
                VerificationStatus.STALE, self.generation, self.limit, True, self.grant_id
            )
        return VerificationResult(
            VerificationStatus.CURRENT, self.generation, self.limit, True, self.grant_id
        )
