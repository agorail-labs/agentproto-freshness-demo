# Delegation-provenance experiment (Architecture Q1)

This note documents the provenance extension added after v0.3.0:
`agentproto_freshness_demo/provenance.py`, `tests/test_provenance.py`,
and the four traces `examples/p1a_under_A_*.json` and
`examples/p1b_under_B_*.json`. It is an experimental harness prepared
for the Architecture Q1 discussion on the agentproto list (the
December 2026 interim). It is not a release, not a proposed
requirement, and not independent validation of anything. The demo's
general limits in [LIMITS.md](LIMITS.md) apply in full.

## The question

Andrii Akhtanin's example (agentproto list, 15 December 2026): a
buyer lets a gateway delegate a 50-unit payment under either of two
independent, current mandates —

- **A** (`mandate-A`), specific to this payment, maximum 50;
- **B** (`mandate-B`), a standing mandate that also covers it,
  maximum 100.

Nothing is revoked, amended or re-granted, so no freshness or
generation signal changes between runs. A bank whose policy requires
a grant derived from A receives a local grant from the gateway. Can
the bank verify that the grant derives from A? This is the question
Section 7.4 of draft-manyfolks-agentproto-arch-00 leaves open.

The pre-existing scenarios cannot express the case:
`SimulatedAuthority` holds a single grant lineage, so its grants
differ only by generation (revocation, amendment, re-grant). Here
the two mandates coexist and the authority state never changes.

## Assumptions

- **Synthetic, in-process harness.** Mandates, grants and the
  authority are local Python objects. Values in the traces are
  asserted stand-ins, not authenticated wire evidence. There is no
  network, no signing, and no real OAuth or A2A protocol involved;
  the "local grant" is modelled, not an issued token.
- **Single authority.** One `ProvenanceAuthority` holds both
  mandates, records which mandate each grant was issued under, and
  is the party the bank's confirmation query goes to. Multi-authority
  or cross-domain derivation is out of scope.
- **Each run is a separate world.** `run_provenance_case` constructs
  a fresh authority per run, so the grant identifier is
  `local-grant-1` in every run. The byte-identity of the undisclosed
  traces is a statement inside this model: given the same presented
  fields, the bank's view does not depend on which mandate the
  gateway used. It is not a claim about identifier allocation in any
  real system.
- **The bank's policy is fixed**: derivation from mandate-A is
  required (a first payment to a new payee, in the original example).
- **Confirmation is by the authority's own record.** A disclosed
  basis reference counts as evidence only because
  `confirm_issuance` checks the authority's issuance record; the
  reference alone, unconfirmed, establishes nothing.

## Cases and expected outcomes

The runner `run_provenance_case(basis, disclose_basis)` varies which
mandate the gateway in fact used and whether the grant carries a
basis reference naming that mandate, confirmable with the authority.

| Case | Basis used | Basis disclosed | Verdict | Payment |
|---|---|---|---|---|
| `p1a_under_A_undisclosed` | A | no | `provenance_unknown` | withheld |
| `p1b_under_B_undisclosed` | B | no | `provenance_unknown` | withheld |
| `p1a_under_A_disclosed` | A | yes | `derived_from_required_mandate` | released |
| `p1b_under_B_disclosed` | B | yes | `derived_from_other_mandate` | withheld |

Expected outcomes, and what the tests assert:

1. **Undisclosed runs are indistinguishable to the bank.** The two
   undisclosed bank traces are byte-identical (issuer, scope, amount,
   authority-state generation, ADID chain 167 → 293 and original
   principal are all the same). Any verdict difference between them
   would be invented, not verified. This is the finding reported on
   the Q1 thread.
2. **Undisclosed provenance is unknown in both runs.** The grant
   validates, but derivation from A is neither satisfied nor shown to
   fail, so the payment is withheld in both — including the run where
   the gateway in fact used A.
3. **Disclosed basis under A satisfies the check.** The authority
   confirms issuance under A; the payment is released.
4. **Disclosed basis under B is a verified alternative, not
   "unknown".** The authority confirms issuance under B: a verified
   fresh issuance under an alternative authority, not a continuation
   of A. The payment is still withheld (the policy requires A), but
   on established facts.
5. **The basis reference is the only trace difference.** Across all
   four runs, every other bank-visible field is identical; the
   disclosed `basis_ref` is the single addition that separates the
   three verdicts. A CMN-13-style generation reference cannot
   substitute: the generation is 1 in every run because the authority
   state never changes.

The three verdicts match the three receiver reports Sumit Ahuja
described on the same thread.

## Limitations

- **Experimental harness, not a specification.** Nothing here is an
  adopted or proposed requirement; the verdict names are local to
  this demo. The architecture draft's own text is the authority for
  what the architecture does or does not carry.
- **Not independent validation.** The harness, the cases and the
  verdicts were all written by the same author for the discussion;
  no third party has run or reviewed them as conformance tests.
- **Confirmation is modelled, not authenticated.** In a real system
  the basis reference and the authority's confirmation would need
  authentication, integrity and replay properties that this harness
  does not model.
- **One defensive branch is untested.** `run_provenance_case`
  returns `provenance_unknown` if a grant names a basis the authority
  cannot confirm (a misrepresenting gateway). The runner as written
  only ever discloses the true basis, so that branch is not exercised
  by the tests; it is a statement of the intended semantics, not a
  tested behaviour.
- **Scope.** Two mandates, one payment, one hop of delegation, no
  revocation or expiry. The freshness scenarios in the rest of the
  demo cover revocation; this extension deliberately holds freshness
  constant to isolate provenance.

## Reproduce

Requires Python 3.11+.

```sh
git clone ssh://git@ssh.github.com:443/agorail-labs/agentproto-freshness-demo.git
cd agentproto-freshness-demo
git checkout <commit>          # the commit that adds this file
python3 -m venv .venv
.venv/bin/pip install pytest
.venv/bin/python -m pytest     # full suite: 46 tests (41 pre-existing + 5 provenance)
```

The four `examples/p1*.json` files are the recorded outputs of the
four cases above (verdict, payment outcome, detail text and the full
bank trace); they are generated by the same code the tests exercise
and are preserved as traces, not regenerated by `run_demo.py` (which
covers only the pre-existing scenarios).
