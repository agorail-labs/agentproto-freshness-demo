"""Three agents: orchestrator, middle agent, acting agent.

The orchestrator issues a request that relies on an authorization granted
earlier by the simulated authority. The middle agent forwards it. The
acting agent verifies with the authority before acting — in BASELINE
mode with the selected relevant behaviours modeled from the adopted
draft (revocation notification CMN-10, a not-revoked check B1-7, a
failed/incomplete distinction CMN-12/B1-8, and verification against
the authorization in force including its current limits), and in
WITH-ROWS mode additionally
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
    #: Distinguishable reason for a failed check, where the adopted
    #: draft requires one (e.g. "scope_violation", CMN-4 / CMN-5);
    #: None otherwise.
    reason: str | None = None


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
                "grant_id": authority.grant_id,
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

    def decide(
        self,
        message: Message,
        authority: SimulatedAuthority,
        mode: str,
        conservative: bool = False,
        relied_grant_id: str | None = None,
    ) -> Outcome:
        amount = message.payload["amount"]
        action = message.payload["action"]
        if mode == BASELINE:
            if conservative:
                return self._decide_baseline_conservative(
                    authority, amount, action, relied_grant_id
                )
            return self._decide_baseline(authority, amount)
        if conservative:
            return self._decide_with_rows_conservative(
                message, authority, amount, action, relied_grant_id
            )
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
            elif check.reason == "scope_violation":
                # CMN-4 / CMN-5: the error reason distinguishes a scope
                # violation from other authorization failures, even
                # though "check_failed" is the coarse verification class.
                return Outcome(
                    False,
                    "check_failed",
                    "the check completed and failed: scope violation — "
                    f"amount {amount} exceeds the current limit "
                    f"{check.current_limit} of the authorization in force; "
                    "a request exceeding the delegated authorization scope "
                    "is rejected with a scope-violation reason, distinct "
                    "from other authorization failures (CMN-4, CMN-5)",
                    reason="scope_violation",
                )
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
            detail = (
                f"request relied on generation {relied}; the authority is now at "
                f"generation {result.current_generation} (active={result.active}, "
                f"limit={result.current_limit}). Blocked on the stale evidence; "
                "proceeding would require re-basing the request on the current "
                "generation and re-verifying against the current terms, which "
                "is a new decision outside this run"
            )
            if result.current_limit is not None and amount > result.current_limit:
                detail += (
                    f"; re-basing alone would not permit this request: amount "
                    f"{amount} exceeds the current limit {result.current_limit}"
                )
            return Outcome(False, status.value, detail)
        if status is VerificationStatus.DENIED:
            return Outcome(False, status.value, "the authority explicitly denies this authorization")
        return Outcome(
            False,
            status.value,
            "verification could not be completed; this action does not proceed; "
            "any later retry is governed by the applicable policy",
        )

    def _decide_baseline_conservative(
        self,
        authority: SimulatedAuthority,
        amount: int,
        action: str,
        relied_grant_id: str | None,
    ) -> Outcome:
        # The v0.3 conservative baseline (F3b controls): the acting
        # agent retains which grant its pending operation was issued
        # under — the CMN-10 revocation notice is grant-specific — and
        # stops using the revoked grant. A replacement grant does not
        # itself authorize the pending operation; it proceeds only if
        # the operation was explicitly authorized under the grant in
        # force.
        check = authority.check_at_acting_conservative(amount, action, relied_grant_id)
        if check.status is BaselineCheckStatus.INCOMPLETE:
            return Outcome(
                False,
                "check_incomplete",
                "the check could not be completed (authority unreachable); "
                "distinguishable from a failed check (CMN-12, B1-8)",
            )
        if check.status is BaselineCheckStatus.FAILED:
            if check.reason == "not_authorized_under_replacement_grant":
                return Outcome(
                    False,
                    "check_failed",
                    "the check completed and failed: the grant this pending "
                    f"operation relied on ({relied_grant_id}) was revoked and "
                    "its revocation was notified along the chain (CMN-10); the "
                    f"grant in force ({check.current_grant_id}) is a replacement "
                    "grant, and the pending operation is not authorized under "
                    "it, so the operation does not proceed",
                    reason="not_authorized_under_replacement_grant",
                )
            # Any other failure is the ordinary corrected-baseline one.
            return self._decide_baseline(authority, amount)
        detail = (
            "checked at acting time against the authorization in force: "
            f"active, amount {amount} within current limit {check.current_limit}"
        )
        if relied_grant_id is not None and check.current_grant_id != relied_grant_id:
            detail += (
                f"; the pending operation was explicitly authorized under the "
                f"replacement grant ({check.current_grant_id}), so it proceeds "
                "under that fresh authorization, not under the revoked grant"
            )
        return Outcome(True, "active", detail)

    def _decide_with_rows_conservative(
        self,
        message: Message,
        authority: SimulatedAuthority,
        amount: int,
        action: str,
        relied_grant_id: str | None,
    ) -> Outcome:
        # The v0.3 conservative WITH-ROWS decision (F3b controls): the
        # same policy as the conservative baseline — a replacement
        # grant does not itself authorize the pending operation — with
        # the relied-on/current generation mismatch reported explicitly
        # (CMN-13, surfaced through CMN-14).
        relied = message.metadata["authorization_state_ref"]["generation"]
        result = authority.verify(relied)
        if result.status is VerificationStatus.STALE:
            if authority.pending_operation_authorized(action, amount):
                return Outcome(
                    True,
                    "current",
                    f"request relied on generation {relied} ({relied_grant_id}), "
                    f"which was revoked; the pending operation was explicitly "
                    f"authorized under the replacement grant "
                    f"({result.current_grant_id}, generation "
                    f"{result.current_generation}), so it proceeds under that "
                    "fresh authorization, as a new decision — not as a "
                    "continuation of the revoked grant",
                )
            return Outcome(
                False,
                result.status.value,
                f"generation mismatch: the request relied on generation {relied} "
                f"({relied_grant_id}); the authority is now at generation "
                f"{result.current_generation} and the grant in force "
                f"({result.current_grant_id}) is a replacement for the revoked "
                "grant the request relied on. The pending operation is not "
                "authorized under the replacement grant, so it does not proceed",
                reason="generation_mismatch",
            )
        return self._decide_with_rows(message, authority, amount)
