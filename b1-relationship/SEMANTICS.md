# Experimental semantics under evaluation

These semantics are Kayode Elekula's proposal, as stated on the
AgentProto mailing list (14–17 December 2026), expressed as executable
expectations. They are **proposed**, not published specification
requirements. The architecture draft today specifies Dialog-level
correlation; §6.1.2 lists relationship types as under discussion, §6.4
provides the Task relationship model, and §8.8 covers assertion
propagation. What Kayode proposes, and what remains an experimental
assumption here, is stated at the end.

## Assertions

A relationship assertion is typed and directional: `retry-of` or
`independent-of`, from a subsequent Task reference (subject) to an
original operation reference (object), direction `task-to-operation`.
Each assertion identifies its authorized application source and scope
and is integrity-protected. Assertions establish correlation only — not
authorization, and not access to the original operation's outcome,
which remains separately authorized.

## Findings

The evaluator reports four distinct findings:

1. Original operation identified.
2. Original outcome recovered (requires the outcome to be available
   *and* retrieval to be authorized).
3. Subsequent task authorized.
4. Relationship: `retry-of`, `independent-of`, or `unknown`.

No finding implies another. In particular, a verified relationship
does not recover the outcome (B1-NC09, B1-NC10), and a recovered
outcome with an authorized task does not establish a relationship
(B1-R07).

## When the relationship is Unknown

Absent, unverifiable or conflicting assertions leave the relationship
Unknown. Internally the evaluator distinguishes *invalid* evidence
(integrity failure, wrong references, reversed direction, unauthorized
source, out-of-scope, retracted) from *insufficient* evidence (absent,
expired, undisclosed, unresolvable at the receiver); both yield
Unknown, with different reason codes. Absence of a `retry-of`
assertion is never evidence of independence. Duplicate equivalent
assertions from one source do not conflict; two valid assertions of
different types do. The operation reference must remain resolvable
across authorized Dialog replacement; where the association is lost,
the relationship is Unknown (B1-R09). Unknown is a resolution state at
the receiving participant, not a third assertion type, and not an
instruction to do anything.

## Experimental assumptions needing Kayode's confirmation

- Expired, undisclosed and unresolvable assertions yield Unknown
  (rather than a distinct stale state).
- Duplicate equivalent assertions are equivalent, not conflicting.
- A retraction by the asserting source supersedes its assertion.
- HMAC-SHA256 over a canonical JSON form is this module's stand-in for
  integrity protection; no wire encoding is proposed.

## Round 2 — retractions, duplicates, persistent holders (DESIGN-FREEZE-2)

Added after Kayode Elekula's and Ise's review of the d293ef3 baseline;
expectations frozen in DESIGN-FREEZE-2.md / EXPECTED_RESULTS-2.md before
implementation. Baseline semantics above are unchanged except where
this section says so.

**Retractions are authenticated records, not labels.** A retraction
identifies its target by the source-scoped pair (target_source,
assertion_id), is integrity-protected under the retracting source's
key, and is effective only for the source's own assertion. Ineffective
retractions (unauthorized source, integrity failure, another source's
assertion, missing target, ambiguous) are recorded as invalid evidence
and change nothing. Assertion and retraction history are preserved;
findings list retracted assertions separately. A retraction is distinct
from supersession (a newer assertion) and from propagation revocation
(withdrawal of distribution), and it never establishes the opposite
relationship: after retraction, absent other valid evidence, the
relationship is Unknown. This answers Ise's question directly: the
authenticity of a retraction is established by the evaluator, not
assumed before evaluation.

**Equivalent duplicates.** Assertions equivalent in type, endpoints,
direction, scope and validity, each individually integrity-valid, are
equivalent — they preserve the finding, retain both provenances in
`valid_assertions`, and are not a conflict. A copy with a new
assertion_id but a stale integrity value is not a duplicate; it is
invalid evidence (B1-NC12, the original B1-NC08 construction).

**Unavailability reasons are retained.** When the relationship is
Unknown for insufficient evidence, `unavailability_reasons` carries the
reasons (expired, undisclosed, unresolvable, successor-not-authorized,
...). Expiry establishes neither that the original operation did not
occur nor that retry is safe.

**Persistent holders.** Relationship assertions may be carried by a
persistent holder across participant replacement. Holder-carried
assertions face the same validity rules plus two gates: the successor
must be authorized to resolve holder evidence, and able to resolve it;
otherwise they are insufficient, with the reason retained. A holder may
preserve the operation reference without preserving any assertion:
operation-reference recovery without relationship recovery (B1-R12).
Relationship evidence without sufficient outcome evidence still leaves
finding 2 false (B1-R13).

## Round 3 — retraction timing, operation-reference access (DESIGN-FREEZE-3)

Added after Ise's re-evaluation of the 0acaaa2 baseline (36/36 findings
and 53 module tests reproduced, AI-assisted as he stated; both earlier
issues resolved) and Kayode's confirmation of the intended semantics
for the two observations Ise raised; expectations frozen in
DESIGN-FREEZE-3.md / EXPECTED_RESULTS-3.md before implementation.

**Retractions take effect at their issue time, not before.** An
authenticated, integrity-valid, own-assertion retraction whose
`issued_at` is after the evaluation time is pending: the original
assertion remains effective, and the pending retraction is recorded in
`pending_retractions` with its reason, neither effective nor invalid
evidence (B1-NC19, B1-NC20). At or after `issued_at` it withdraws only
its own (source, assertion_id) (B1-NC21, B1-NC13/NC14); with no
remaining valid assertion the relationship is Unknown, never the
opposite.

**Authorization governs holder-sourced reference access too.** Where
the persistent holder is the only source of the operation reference,
`successor_authorized` governs disclosure of the reference as well as
of holder-carried assertions: false means
`original_operation_identified` is false from the successor's
perspective even though the holder retains the reference, with
retention and the access reason recorded separately
(`holder_retains_operation_reference`, `operation_reference_reasons`;
B1-R17, B1-R18). A directly available reference is not gated by the
flag (B1-R11). Whether reference access and assertion access should
be separate permissions, rather than the single flag modeled here,
remains open for Kayode. Reference access, outcome retrieval and
relationship resolution remain distinct: authorized reference access
and a verified relationship do not authorize outcome retrieval
(B1-R19), and recovering the reference or outcome establishes no
relationship (B1-R12). The `successor_resolves` gate is applied to a
holder-only reference on the same terms as to holder assertions
(B1-R20), flagged in DESIGN-FREEZE-3 as an assumption for confirmation.

**Round 4 (DESIGN-FREEZE-4): separate permissions; four distinct
conditions.** Kayode has since confirmed that operation-reference
access and relationship-assertion access are separate permissions,
evaluated independently (`successor_reference_authorized`,
`successor_assertion_authorized`; the legacy `successor_authorized`
flag still supplies both where the separate fields are absent, so
rounds 2–3 cases evaluate identically). Because an assertion names
the operation by its reference, disclosing an assertion discloses
the reference: reference denial blocks assertion disclosure too
(B1-NC22), while reference access without assertion access leaves O
identified and the relationship Unknown (B1-R22). Authorization,
reference availability, reference resolution and holder reachability
are distinct conditions, recorded in `successor_conditions`.
`successor_resolves` now carries Kayode's narrower meaning — whether
the successor can determine which specific operation the reference
denotes, uniquely within its authorized scope — not holder or
service reachability: a previously recovered reference remains
resolvable while the holder is unreachable (B1-R23), an unreachable
holder with nothing recovered makes holder evidence unobtainable
(B1-NC23), and an unavailable reference is recorded separately from
resolution (B1-NC24; contrast B1-R20).

## Round 5 — recovered evidence; reliance vs. status (DESIGN-FREEZE-5)

Added after Kayode's answer to the round-4 open question and Ise's
matched-pair construction (19 December 2026); expectations frozen in
DESIGN-FREEZE-5.md / EXPECTED_RESULTS-5.md before implementation.

**Reachability governs acquisition, not validity of recovered
evidence.** Kayode confirmed the previously-recovered exception
applies to relationship assertions as it already did to the
operation reference: a successor that recovered an assertion before
its holder became unreachable may still use it, subject to the
assertion's own checks — source, integrity, authority, scope,
references, validity period, and any known effective authenticated
retraction (recovery is not immunity: B1-R27; the own checks still
apply: B1-NC27, B1-NC28). An assertion that was *not* recovered
still cannot be obtained from an unreachable holder (B1-NC26;
B1-NC23 reaffirmed).

**Reliance permitted is distinct from status known through.** The
findings now record two further results (Kayode's formulation of
Ise's question). `status_known_through` is the latest time through
which *authoritative* evidence establishes the assertion's status;
`status_characterization` is `confirmed-not-retracted` only when
that coverage reaches the evaluation time, and otherwise
`no-known-retraction` — the absence of a known retraction is never
recorded as confirmation that none occurred. The last retrieval
time is recorded (`status_last_retrieved_at`) but never establishes
coverage, however recent it is (B1-R28). Where a reliance policy is
stated, `reliance_permitted` records whether policy permits reliance
on the assertion: a `permit` policy may permit reliance on a valid
assertion whose status is unconfirmed (recorded with the reason
`reliance-without-confirmed-status`); a `require-confirmed-status`
policy permits it only on confirmed status (B1-R26, B1-NC29 — the
same evidence as B1-R28 under the other policy). Reliance is a
separate recorded result: it does not change the relationship
finding, and what an application does with either remains an
application decision.

**The matched pair.** B1-R25 and B1-NC25 have byte-identical
verifier-visible inputs; in one hidden history the recovered
assertion remains in force, in the other the issuer retracted it
after recovery and the successor never learns of it. The findings
are identical in every field — `retry-of`, `no-known-retraction`,
no status coverage, reliance permitted under the stated policy —
which is the executable form of the rule that a finding records the
policy decision and the status the available evidence establishes,
without inferring an unseen retraction.
