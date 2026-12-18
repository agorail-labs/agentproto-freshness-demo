# Design freeze 3 — retraction timing and operation-reference access

Frozen 2026-12-18, before any evaluator change for this round. Baseline
under correction: commit 0acaaa27dc1abcd49b230b41a356d53d4f767535
(36 cases, frozen in DESIGN-FREEZE.md / EXPECTED_RESULTS.md and
DESIGN-FREEZE-2.md / EXPECTED_RESULTS-2.md, which are preserved
unchanged).

Source feedback, verified against the Gmail originals:

- Ise (Shuichi Kumon), 2026-12-17 12:49 CET: at 0acaaa2 an
  AI-assisted reproduction matched all 36 expected findings and all 53
  b1-relationship tests passed; both earlier issues are resolved. Two
  further observations: (1) in NC13, re-signing the retraction with
  `issued_at` after the evaluation time still yields `independent-of`,
  whereas without the retraction the assertions conflict and the
  finding is Unknown; (2) in R12, where the holder is the only source
  of the operation reference, setting `successor_authorized` to false
  still yields `original_operation_identified = true`.
- Kayode Elekula, 2026-12-17 13:06 UTC (Gmail message
  1a2841cc7997c42e), confirming the intended semantics quoted in
  EXPECTED_RESULTS-3.md.

Defect reproductions against the unchanged 0acaaa2 baseline (recorded
in the closeout package, baseline-defect-reproductions.txt):

1. NC13 with the retraction re-signed at
   `issued_at = 2026-12-18T00:00:00Z` (after the 2026-12-17 evaluation
   time) still yields `independent-of` with A's assertion listed
   retracted — identical to the baseline NC13 finding. The no-
   retraction control yields Unknown (`conflicting-assertions`).
2. R12 with `successor_authorized = false` still yields
   `original_operation_identified = true` and
   `original_outcome_recovered = true` — identical to baseline R12.

## Frozen model changes

### Retraction timing (NC13 observation)

- A retraction must not take effect before its `issued_at` time.
- Validation order is unchanged up to effectiveness: an authenticated,
  integrity-valid, own-assertion retraction naming an existing
  (source, assertion_id) target whose `issued_at` is after the
  evaluation time is **pending**, not effective and not invalid
  evidence. Before its issue time the original assertion remains
  effective (subject to its own validity rules) and the retraction is
  recorded in a new finding field, `pending_retractions`
  (source, assertion_id, issued_at, reason
  `retraction-pending-not-yet-issued`), so the reason is retained
  without polluting `invalid_evidence` or `insufficient_evidence`.
- At or after `issued_at`, an authenticated valid retraction withdraws
  only the assertion identified by (source, assertion_id); assertions
  from other sources remain unaffected (NC13/NC14 unchanged). If no
  remaining valid assertion establishes the relationship, the result
  is Unknown, never the opposite relationship.
- A retraction that fails the existing checks (unauthorized source,
  integrity failure, not-own-assertion, target-not-found, ambiguous)
  is invalid evidence as before, whatever its `issued_at`; timing
  does not rehabilitate it. A retraction with no usable `issued_at`
  cannot establish an effective time and is `retraction-ambiguous`.
- Times are compared as ISO-8601 UTC strings, as the existing
  issued/expires checks already do; no new time format is proposed.

### Operation-reference access (R12 observation)

- Authorization governs access to the operation reference as well as
  relationship assertions when the persistent holder is their only
  source. In this model `successor_authorized` is the single flag
  governing both; the separate-permissions variant Kayode mentioned
  is not modeled (no new protocol values are invented) and remains a
  question for him.
- Where the operation reference is available only from the holder
  (`original_operation.ref` absent, holder preserves the reference)
  and `successor_authorized` is not true, the reference is not
  disclosed to the successor: `original_operation_identified` is
  false from the successor's perspective, even though the holder
  retains the reference. Retention and disclosure are distinguished
  in the findings: new field `holder_retains_operation_reference`
  (true whenever the holder preserves a well-formed reference,
  regardless of disclosure) and new field
  `operation_reference_reasons`, one of `direct-reference`,
  `holder-reference-authorized`,
  `holder-reference-access-denied-successor-not-authorized`,
  `holder-reference-unresolvable-successor-cannot-resolve`, or
  `no-reference`.
- The `successor_resolves` gate is applied to a holder-only reference
  on the same terms as to holder-carried assertions: a successor who
  cannot resolve holder evidence cannot identify the operation from
  it. This extends the existing gate consistently; it is flagged
  here as an assumption for Kayode's confirmation, since his message
  addressed authorization.
- A directly available operation reference is not gated by
  `successor_authorized`: R11 (direct reference present, holder
  assertion gated) keeps `original_operation_identified = true`.
  Only holder-sourced disclosure is governed by the flag.
- Reference access, outcome retrieval and relationship resolution
  remain distinct checks. Access to the operation reference does not
  authorize outcome retrieval (`outcome_retrieval_authorized` is
  checked separately, against the authorization context under which
  the operation was executed); recovering the reference or the
  outcome does not establish `retry-of` or `independent-of`; without
  a valid, authorized and resolvable relationship assertion the
  relationship is Unknown. Where the successor cannot identify the
  operation at all, `original_outcome_recovered` is false from the
  successor's perspective (the existing dependency of finding 2 on
  finding 1); this is not a claim that a later revocation removes
  the original principal's own entitlement to the outcome, which
  this evaluator does not model.

### Preservation

All 36 existing cases, fixtures and expected relationships are
unchanged. The only finding-shape change is the three added fields
above (`pending_retractions`, `holder_retains_operation_reference`,
`operation_reference_reasons`), following the round-2 precedent of
adding provenance/reason fields; every pre-existing finding value on
the 36 cases is expected to be byte-identical.

## New cases (see EXPECTED_RESULTS-3.md)

B1-NC19 (future-dated retraction in the NC13 conflict), B1-NC20
(future-dated retraction of the only assertion), B1-NC21 (retraction
issued exactly at evaluation time), B1-R17 (holder-only reference,
successor not authorized), B1-R18 (same, holder also preserves an
assertion — the flag governs both), B1-R19 (holder-only reference and
assertion authorized, outcome retrieval not authorized), B1-R20
(holder-only reference, successor authorized but cannot resolve).
