# Design freeze 2 — corrections from Kayode Elekula's and Ise's review

Frozen 2026-12-17, before any evaluator change for this round. Baseline
under correction: commit d293ef3b6db9a994b73890fdb7c37c571a14a401
(22 cases, frozen in DESIGN-FREEZE.md / EXPECTED_RESULTS.md, which are
preserved unchanged). Defect reproductions against that baseline are
recorded in the closeout package (baseline-defect-reproductions.txt):

1. B1-NC08's "duplicate" carried a new assertion_id with the first
   assertion's integrity value, so it was integrity-invalid; the
   retry-of finding came from the first assertion alone and
   invalid_evidence was non-empty.
2. Retractions carried no integrity protection at all; authenticity
   was assumed, not established (Ise's question).
3. Retractions were keyed by bare assertion_id. In Ise's counterexample
   (A: retry-of, B: independent-of, same assertion_id, only A
   retracts) the baseline yielded Unknown in both input orders — both
   assertions retracted in one order, neither in the other — instead
   of B remaining effective.

## Frozen model changes

### Retractions (authenticated, source-scoped)
- A retraction is a record {source, assertion_id, target_source,
  issued_at, integrity}. target_source defaults to source.
- Identifiers are source-scoped: a retraction identifies its target by
  (target_source, assertion_id).
- A retraction is effective only if: the retracting source is an
  authorized source; its integrity verifies under that source's key
  over the retraction body (canonical form, integrity field excluded);
  the retracting source equals target_source (a source retracts only
  its own assertion); and an assertion with that (source, assertion_id)
  exists.
- Ineffective retractions are recorded as invalid evidence with
  distinct reasons: retraction-unauthorized-source,
  retraction-integrity-failure, retraction-not-own-assertion,
  retraction-target-not-found, retraction-ambiguous (missing source or
  assertion_id). They change no assertion's status.
- An effective retraction marks its assertion retracted. Assertion and
  retraction history are preserved (inputs are never mutated; findings
  list retracted assertions and valid assertions with provenance).
- A retraction is not supersession (a newer assertion replacing an
  older one) and not propagation revocation (withdrawal of an
  assertion's distribution). A retraction never establishes the
  opposite relationship: after retraction, with no other valid
  assertion, the relationship is Unknown.
- Findings gain three fields: valid_assertions (provenance:
  source + assertion_id + type for each valid assertion),
  retracted_assertions (source + assertion_id), and
  unavailability_reasons (the insufficient-evidence reasons, retained
  when the relationship is Unknown).

### Equivalent duplicates (NC08 corrected)
- Assertions equivalent in type, subject, object, direction, scope and
  validity, each individually integrity-valid, are equivalent: they
  preserve the finding, retain both provenances, and produce no
  invalid-evidence or conflict finding.
- The original malformed duplicate (new ID, stale integrity) is
  preserved as a separate negative control, B1-NC12: the invalid copy
  is recorded as invalid evidence; the finding still comes from the
  one valid assertion.

### Expiry / unavailability (R06)
- Unknown when no remaining current, verifiable assertion establishes
  the relationship; the reason (expired, undisclosed, unresolvable,
  successor-not-authorized, ...) is retained in unavailability_reasons.
- Expiry establishes neither non-occurrence of the original operation
  (finding 1 unchanged) nor retry safety (no action is ever output).

### Persistent holder / participant replacement (R08/R09 extension)
Assertions may be carried by a persistent holder record:
{holder_id, operation_ref, preserves_operation_ref, assertions,
successor_authorized, successor_resolves}.
- Holder-carried assertions are evaluated with the same validity rules.
- If the successor is not authorized to resolve holder evidence, those
  assertions are insufficient (successor-not-authorized); if the
  successor cannot resolve them, insufficient
  (successor-cannot-resolve).
- Operation identification may rest on the holder-preserved operation
  reference even where no assertion survives: operation-reference
  recovery without relationship recovery.
- Relationship evidence without sufficient outcome evidence leaves
  finding 2 false while the relationship may still be established.
- Findings 1–4 and the application's retry decision remain separate.

## New / changed cases (see EXPECTED_RESULTS-2.md)
Changed fixtures: B1-NC08 (duplicate independently re-signed),
B1-NC11 (retraction now authenticated). New fixtures: B1-NC12
(malformed duplicate, preserved), B1-NC13/NC14 (Ise counterexample,
both orders), B1-NC15 (unauthorized retraction), B1-NC16 (tampered
retraction), B1-NC17 (missing-target retraction), B1-NC18 (ambiguous
retraction), B1-R10–B1-R16 (persistent holder / successor extension).
All other baseline fixtures and their expected findings are unchanged.
