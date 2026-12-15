"""Delegation provenance: which mandate a grant derives from.

Local extension prepared for the Architecture Q1 discussion (December
2026 interim). It models the case Andrii Akhtanin raised on the
agentproto list on 15 December 2026: a buyer lets a gateway delegate a
50-unit payment under either of two independent, current mandates --
A, specific to this payment, and B, a standing mandate that also
covers it. Nothing is revoked or amended. A bank that requires a
grant derived from A receives a local grant from the gateway. The
issuer and scope it can verify are the same whether the gateway used
A or B.

The existing scenarios cannot express this case: SimulatedAuthority
holds a single grant lineage, so grants differ only by generation
(revocation, amendment, re-grant). Here the two mandates coexist, the
authority state does not change between the two runs, and the
CMN-13-style generation reference, the ADID chain (167 -> 293, the
handoff in Section 6.2.1 of draft-manyfolks-agentproto-arch-00) and
the original principal are identical in both. What differs is only
which mandate the gateway in fact used -- its delegation provenance.

The bank's question is the one Section 7.4 of the architecture draft
leaves open: when policy requires a particular delegation, can the
receiver verify that the authority presented derives from it? The
runs below show three receiver reports, matching the three cases
Sumit Ahuja described on the same thread:

* derived_from_required_mandate -- derivation evidence names A and
  the authority confirms the grant was issued under A;
* derived_from_other_mandate -- derivation evidence names B and the
  authority confirms issuance under B (a verified fresh issuance
  under an alternative authority, not a continuation of A);
* provenance_unknown -- no derivation evidence: the grant validates,
  but which mandate it derives from cannot be told.

This is a simulation only, like the rest of the demo: the values are
asserted in-process stand-ins, not authenticated wire evidence, and
nothing here is an adopted requirement. See LIMITS.md.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .messages import DIALOG_LABEL

BUYER = "buyer"
GATEWAY = "gateway"
BANK = "bank"

ACTION = "synthetic_payment"
AMOUNT = 50

#: The dialog handoff from Section 6.2.1 of the architecture draft:
#: dialog 167 (principal <-> delegating agent) and dialog 293
#: (delegating agent <-> delegated agent). The chain and the original
#: principal are the same in every run below.
ADID_CHAIN = [167, 293]
ORIGINAL_PRINCIPAL = BUYER


@dataclass(frozen=True)
class Mandate:
    """An authorization the buyer has given the gateway.

    A is specific to this payment; B is a standing mandate that also
    covers it. Both are current throughout: nothing in these runs is
    revoked, amended or re-granted, so the authority generation never
    changes and no freshness signal distinguishes the runs.
    """

    mandate_id: str
    kind: str  # "payment_specific" or "standing"
    max_amount: int


MANDATE_A = Mandate("mandate-A", "payment_specific", 50)
MANDATE_B = Mandate("mandate-B", "standing", 100)


class ProvenanceAuthority:
    """Holds both mandates and records which one each grant used.

    The issuance record is the authority's own state. The bank can
    consult it only through the derivation evidence the grant carries:
    possession of the dialog chain or the state reference does not by
    itself disclose which mandate a grant derives from.
    """

    def __init__(self) -> None:
        self.mandates = {m.mandate_id: m for m in (MANDATE_A, MANDATE_B)}
        #: One state for both mandates; no state change occurs in
        #: these runs, so the generation is the same in every run.
        self.generation = 1
        self._issuance: dict[str, str] = {}
        self._grant_counter = 0

    def issue_grant(self, mandate: Mandate) -> str:
        self._grant_counter += 1
        grant_id = f"local-grant-{self._grant_counter}"
        self._issuance[grant_id] = mandate.mandate_id
        return grant_id

    def confirm_issuance(self, grant_id: str, mandate_id: str) -> bool:
        """Confirm, for a grant that names its basis, that it was in
        fact issued under that mandate and that the mandate is
        current."""
        return self._issuance.get(grant_id) == mandate_id and mandate_id in self.mandates


@dataclass
class ProvenanceResult:
    verdict: str
    payment_released: bool
    detail: str
    #: Everything the bank receives, in order. Two runs whose traces
    #: are equal give the bank no basis for different verdicts.
    bank_trace: list = field(default_factory=list)


def run_provenance_case(basis: Mandate, disclose_basis: bool) -> ProvenanceResult:
    """Run one case.

    basis: the mandate the gateway in fact issues the grant under.
    disclose_basis: whether the grant carries derivation evidence
    naming that mandate (a basis reference the bank can have the
    authority confirm). The bank's policy requires derivation from
    mandate-A (a first payment to a new payee, in Andrii's example).
    """
    authority = ProvenanceAuthority()
    grant_id = authority.issue_grant(basis)

    # What the gateway presents to the bank. Issuer, scope, amount,
    # the authority-state generation relied on, the ADID chain and
    # the original principal are identical whichever mandate was
    # used: the mandates differ in provenance, not in anything the
    # grant shows. Only the optional basis reference differs, and
    # only when disclosed.
    grant_message = {
        "sender": GATEWAY,
        "recipient": BANK,
        "kind": "local_grant",
        "payload": {
            "grant_id": grant_id,
            "action": ACTION,
            "amount": AMOUNT,
        },
        "metadata": {
            "dialog": DIALOG_LABEL,
            "issuer": GATEWAY,
            "original_principal": ORIGINAL_PRINCIPAL,
            "adid_chain": list(ADID_CHAIN),
            "authorization_state_ref": {"generation": authority.generation},
        },
    }
    if disclose_basis:
        grant_message["metadata"]["basis_ref"] = basis.mandate_id

    bank_trace = [grant_message]
    basis_ref = grant_message["metadata"].get("basis_ref")

    if basis_ref is None:
        return ProvenanceResult(
            verdict="provenance_unknown",
            payment_released=False,
            detail=(
                "the grant validates (issuer, scope and amount check "
                "against a current mandate), and the state reference, "
                "ADID chain and original principal are all in order, "
                "but nothing the bank received says which mandate the "
                "grant derives from; a policy requiring derivation "
                "from mandate-A is neither satisfied nor shown to "
                "fail, so the payment is withheld and the provenance "
                "is reported unknown"
            ),
            bank_trace=bank_trace,
        )

    if not authority.confirm_issuance(grant_id, basis_ref):
        return ProvenanceResult(
            verdict="provenance_unknown",
            payment_released=False,
            detail=(
                "the grant names a basis the authority cannot confirm "
                "for this grant; an unconfirmable derivation claim is "
                "not evidence of derivation, so the provenance is "
                "reported unknown"
            ),
            bank_trace=bank_trace,
        )

    if basis_ref == MANDATE_A.mandate_id:
        return ProvenanceResult(
            verdict="derived_from_required_mandate",
            payment_released=True,
            detail=(
                "the authority confirms this grant was issued under "
                "mandate-A, the delegation the bank's policy requires; "
                "the derivation check is satisfied and the payment is "
                "released"
            ),
            bank_trace=bank_trace,
        )

    return ProvenanceResult(
        verdict="derived_from_other_mandate",
        payment_released=False,
        detail=(
            "the authority confirms this grant was issued under "
            "mandate-B: a verified issuance under an alternative "
            "authority, not a continuation of mandate-A. The grant "
            "is valid, but it does not satisfy a policy requiring "
            "derivation from mandate-A, so the payment is withheld "
            "-- on established facts, not on missing evidence"
        ),
        bank_trace=bank_trace,
    )
