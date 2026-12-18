# Expected results 4 — frozen 2026-12-18, before implementation

Companion to DESIGN-FREEZE-4.md. These are proposed experimental
expectations for Kayode Elekula's proposed relationship semantics, as
clarified by his and Ise's review of the 0e0f76e baseline. They are
not published specification requirements. Baseline expectations in
EXPECTED_RESULTS.md, EXPECTED_RESULTS-2.md and EXPECTED_RESULTS-3.md
remain in force for every case not listed here; all 43 existing cases
keep their expected relationships and every pre-existing finding
value.

Kayode's clarified semantics (2026-12-18, two messages; the second
governs): operation-reference access and relationship-assertion
access are separate permissions, evaluated independently. Access to
the reference does not automatically grant access to the assertion.
Because the assertion exposes the operation reference linking C to O,
disclosing the assertion must also be authorized by the
reference-access permission. Reference denied → neither disclosed.
Reference granted, assertion denied → O may be identified if the
successor obtains and resolves the reference, but the relationship
remains Unknown. Both granted → both may be disclosed, subject to
validation of the assertion's source, integrity, authority, scope and
validity. Outcome retrieval remains a separate authorization check,
evaluated against the authorization context under which O was
executed.

`successor_resolves` establishes whether the successor can determine
which specific original operation O the reference denotes, uniquely
and within the successor's authorized scope. It must not represent
whether the successor can reach the persistent holder or an
outcome-retrieval service. Authorization, reference availability,
reference resolution and holder reachability are distinct conditions.
If the holder retains the reference but the successor is not
authorized to obtain it, O is not identified from the successor's
perspective. If the successor is authorized but cannot obtain or
resolve the reference, identification has not been established; that
does not by itself establish that the reference is unavailable. If
the successor obtains and resolves the reference, O is identifiable
even if the relationship assertion is unavailable; a previously
recovered reference may remain resolvable even when the holder is
unreachable. `original_operation_identified` reflects what the
successor can establish, not what the holder retains internally.
Reference identification, outcome retrieval and relationship
resolution are independent checks; none establishes either of the
others. The application determines whether C is a retry or
independent work.

Evaluation time for every case: 2026-12-17T00:00:00Z. Unless stated,
each new case is a holder case in which the holder is the only
source of the operation reference (`original_operation.ref` absent)
and preserves a valid retry-of assertion, with outcome retrieval
authorized.

| Case | Variation | Expected |
|---|---|---|
| B1-R21 (new) | Separate permissions: successor_reference_authorized=true, successor_assertion_authorized=true (no legacy flag); successor_resolves=true | original_operation_identified true (holder-reference-authorized); relationship retry-of; original_outcome_recovered true; successor_conditions records both permissions true |
| B1-R22 (new) | successor_reference_authorized=true, successor_assertion_authorized=false; successor_resolves=true | original_operation_identified true; relationship unknown (successor-not-authorized retained in unavailability_reasons); original_outcome_recovered true — reference access and outcome authorization do not depend on assertion access |
| B1-NC22 (new) | successor_reference_authorized=false, successor_assertion_authorized=true; successor_resolves=true | original_operation_identified false (holder-reference-access-denied-successor-not-authorized); holder_retains_operation_reference true; relationship unknown (successor-reference-access-denied retained: the assertion is not disclosed, because disclosing it would disclose the reference); original_outcome_recovered false |
| B1-R23 (new) | Holder-only reference; holder_reachable=false; reference_previously_recovered=true; both permissions granted (separate fields); successor_resolves=true; the valid retry-of assertion is direct (not holder-carried) | original_operation_identified true (holder-reference-previously-recovered); relationship retry-of; original_outcome_recovered true; successor_conditions records holder_reachable false alongside reference_resolved true — reachability and resolution are distinct |
| B1-NC23 (new) | Holder-only reference and holder-carried assertion; holder_reachable=false; reference_previously_recovered=false; both permissions granted (separate fields); successor_resolves=true | original_operation_identified false (holder-reference-unavailable-holder-unreachable); holder_retains_operation_reference true; relationship unknown (holder-unreachable retained); original_outcome_recovered false |
| B1-NC24 (new) | Holder-only reference and holder-carried assertion; both permissions granted (separate fields); holder_reachable=true; reference_available=false; successor_resolves=true | original_operation_identified false (holder-reference-unavailable); relationship unknown (operation-reference-not-established retained); original_outcome_recovered false; successor_conditions records reference_available false alongside reference_resolved true — failing to obtain the reference is recorded separately from resolution |

Reaffirmed separations on existing cases: B1-R11 keeps
original_operation_identified true with relationship unknown (a
direct reference is not gated by the successor permissions; the
legacy flag still supplies both permissions when the separate fields
are absent); B1-R12 keeps O identified with relationship unknown;
B1-R17/R18 keep the access-denied reason and findings (legacy flag
false denies both permissions); B1-R20 keeps
holder-reference-unresolvable-successor-cannot-resolve with
reference_available true in successor_conditions — resolution failure
does not record the reference as unavailable.

Positive controls unchanged: B1-R01, B1-R02, B1-R10, B1-R19, B1-R21.
Deliberately inadequate baseline: unchanged; still expected to fail
B1-ER1, B1-ER2, B1-R02.
