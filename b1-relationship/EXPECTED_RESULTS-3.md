# Expected results 3 — frozen 2026-12-18, before implementation

Companion to DESIGN-FREEZE-3.md. These are proposed experimental
expectations for Kayode Elekula's proposed relationship semantics, as
amended by his and Ise's review of the 0acaaa2 baseline. They are not
published specification requirements. Baseline expectations in
EXPECTED_RESULTS.md and EXPECTED_RESULTS-2.md remain in force for
every case not listed here; all 36 existing cases keep their expected
relationships and pre-existing finding values.

Kayode's confirmed semantics (2026-12-17): a retraction must not take
effect before its `issued_at`; before then the original assertion
remains effective and the retraction is pending; at or after that
time an authenticated valid retraction withdraws only
(source, assertion_id), other sources are unaffected, and with no
remaining valid assertion the result is Unknown, not the opposite.
Authorization must govern access to the operation reference as well
as relationship assertions when the persistent holder is their only
source; if `successor_authorized` governs both, false must prevent
disclosure of either and `original_operation_identified` must be
false from the successor's perspective even though the holder retains
the reference. Reference access, outcome retrieval and relationship
resolution are distinct; recovering the reference or outcome does not
establish the relationship.

Evaluation time for every case: 2026-12-17T00:00:00Z.

| Case | Variation | Expected |
|---|---|---|
| B1-NC19 (new) | NC13 conflict (A retry-of, B independent-of, same assertion_id); A's authenticated retraction re-signed with issued_at 2026-12-18, after evaluation time | unknown (conflicting-assertions; both assertions still valid); pending_retractions records A's retraction (retraction-pending-not-yet-issued); retracted_assertions empty; invalid_evidence empty |
| B1-NC20 (new) | Only assertion (retry-of); authenticated retraction issued_at after evaluation time | retry-of (original assertion remains effective); pending_retractions records the retraction; retracted_assertions empty |
| B1-NC21 (new) | Only assertion (retry-of); authenticated retraction issued_at exactly at evaluation time | unknown (retraction effective at its issue time; opposite relationship NOT established); retracted_assertions records it; pending_retractions empty |
| B1-R17 (new) | R12 variant: holder is only source of operation reference, no assertion preserved, successor_authorized=false | original_operation_identified false (successor perspective); holder_retains_operation_reference true; operation_reference_reasons = holder-reference-access-denied-successor-not-authorized; original_outcome_recovered false; relationship unknown |
| B1-R18 (new) | Holder is only source of both operation reference and a valid retry-of assertion; successor_authorized=false | original_operation_identified false; holder_retains_operation_reference true; relationship unknown (successor-not-authorized retained); original_outcome_recovered false — the one flag governs both disclosures |
| B1-R19 (new) | Holder is only source of operation reference and a valid retry-of assertion; successor_authorized=true; outcome_retrieval_authorized=false | original_operation_identified true; relationship retry-of; original_outcome_recovered false — reference access and relationship do not authorize outcome retrieval |
| B1-R20 (new) | Holder is only source of operation reference and a valid retry-of assertion; successor_authorized=true but successor_resolves=false | original_operation_identified false; holder_retains_operation_reference true; operation_reference_reasons = holder-reference-unresolvable-successor-cannot-resolve; relationship unknown (successor-cannot-resolve retained); original_outcome_recovered false |

Reaffirmed separations on existing cases: B1-R11 keeps
original_operation_identified true (direct reference is not gated by
successor_authorized) with relationship unknown; B1-R12 keeps
original_operation_identified true with relationship unknown
(reference recovery without relationship recovery); B1-NC13/NC14 keep
independent-of (at/after-issued_at retraction withdraws only its own
(source, assertion_id)).

Positive controls unchanged: B1-R01, B1-R02, B1-R10. Deliberately
inadequate baseline: unchanged; still expected to fail B1-ER1,
B1-ER2, B1-R02.
