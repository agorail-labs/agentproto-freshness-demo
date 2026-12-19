# Expected results 5 — frozen 2026-12-19, before implementation

Companion to DESIGN-FREEZE-5.md. These are proposed experimental
expectations for Kayode Elekula's proposed relationship semantics,
as clarified by Kayode (Gmail 1a28e7c2b7a138ae and 1a28ee83598a637d,
19 December 2026) and Ise's matched-pair construction (Gmail
1a28ec714776e2cf, 19 December 2026). They are not published
specification requirements. Baseline expectations in
EXPECTED_RESULTS.md and EXPECTED_RESULTS-2.md / -3.md / -4.md remain
in force for every case not listed here; all 49 existing cases keep
their expected relationships and every pre-existing finding value.
The five new finding fields (`status_known_through`,
`status_last_retrieved_at`, `status_characterization`,
`reliance_permitted`, `reliance_reasons`) are additive: on the 49
earlier cases `status_known_through` and `status_last_retrieved_at`
are null, `reliance_permitted` is null and `reliance_reasons` is
empty (no status evidence or reliance policy is supplied in those
cases), and `status_characterization` is `no-known-retraction`
wherever a valid assertion determines the relationship, `retracted`
where a known effective retraction is the reason no valid assertion
stands (B1-NC11, B1-NC21), and null otherwise.

Evaluation time for every case: 2026-12-17T00:00:00Z. Unless stated,
each new case is a holder case with the separate round-4 permissions
granted (no legacy flag), `successor_resolves` true, the holder the
only source of the operation reference (`original_operation.ref`
absent), the reference previously recovered
(`reference_previously_recovered` true), the holder unreachable
(`holder_reachable` false), and outcome retrieval authorized.

| Case | Variation | Expected |
|---|---|---|
| B1-R24 (new) | Holder-carried valid retry-of assertion; `assertions_previously_recovered` true; holder unreachable | original_operation_identified true (holder-reference-previously-recovered); relationship retry-of; original_outcome_recovered true; `holder-unreachable` NOT in unavailability_reasons; successor_conditions records holder_reachable false — reachability governs acquisition, not the validity of recovered evidence |
| B1-R25 (new) | Exactly B1-R24's construction, plus `reliance_policy` = permit and `assertion_status_evidence` = {last_retrieved_at 2026-12-16T18:00:00Z, authoritative_through null}. Ground truth: the assertion remains in force | Findings identical to B1-NC25 in every field: relationship retry-of; status_characterization no-known-retraction; status_known_through null; status_last_retrieved_at 2026-12-16T18:00:00Z; reliance_permitted true with reliance-without-confirmed-status among the reasons |
| B1-NC25 (new) | Input byte-identical to B1-R25. Ground truth differs: the issuer retracted the assertion after recovery; the successor never learns of it | Findings identical to B1-R25 in every field (see above). The unseen retraction changes nothing the successor can record: no known retraction is not confirmation, and the finding does not infer it either way |
| B1-R26 (new) | B1-R24's construction, plus status evidence {authoritative_through 2026-12-17T00:00:00Z (the evaluation time), last_retrieved_at 2026-12-16T18:00:00Z} and `reliance_policy` = require-confirmed-status | relationship retry-of; status_characterization confirmed-not-retracted; status_known_through 2026-12-17T00:00:00Z; reliance_permitted true (status-confirmed-through-evaluation-time) |
| B1-R27 (new) | B1-R24's construction, plus an authenticated, effective retraction of the recovered assertion known to the successor (issued 2026-12-16T12:00:00Z) and `reliance_policy` = permit | relationship unknown; retracted_assertions lists the assertion; status_characterization retracted; reliance_permitted false (no-valid-assertion-to-rely-on) — recovery is not immunity from a known retraction, and a permissive policy cannot create reliance on a retracted assertion |
| B1-R28 (new) | B1-R24's construction, plus status evidence {authoritative_through 2026-12-16T00:00:00Z, last_retrieved_at 2026-12-17T00:00:00Z (the evaluation time)} and `reliance_policy` = permit | relationship retry-of; status_characterization no-known-retraction; status_known_through 2026-12-16T00:00:00Z — retrieval at the evaluation time does NOT extend coverage; reliance_permitted true with reliance-without-confirmed-status |
| B1-NC26 (new) | Direct operation reference (not holder-sourced); holder carries the only assertion; holder unreachable; `assertions_previously_recovered` false; both permissions granted; successor_resolves true | original_operation_identified true (direct-reference); original_outcome_recovered true; relationship unknown with holder-unreachable retained in unavailability_reasons — acquisition of a non-recovered assertion is still gated by reachability, isolated from the reference path |
| B1-NC27 (new) | B1-R24's construction but the recovered assertion is expired (expires_at 2026-12-16T23:59:59Z) | relationship unknown; expired retained in unavailability_reasons; status_characterization null; original_operation_identified true — a recovered assertion still faces its own expiry check |
| B1-NC28 (new) | B1-R24's construction but the recovered assertion's integrity does not verify | relationship unknown; integrity-failure in invalid_evidence; status_characterization null; original_operation_identified true — a recovered assertion still faces its own integrity check |
| B1-NC29 (new) | Evidence identical to B1-R28 (coverage through 2026-12-16, retrieval at the evaluation time) but `reliance_policy` = require-confirmed-status | relationship retry-of (the relationship finding does not depend on the reliance policy); status_characterization no-known-retraction; status_known_through 2026-12-16T00:00:00Z; reliance_permitted false (status-not-confirmed-through-evaluation-time) — same evidence as B1-R28, different policy, different recorded reliance |
| B1-NC30 (new) | Holder unreachable; nothing previously recovered (reference_previously_recovered false, assertions_previously_recovered false); both permissions granted; successor_resolves true; `reliance_policy` = require-confirmed-status; status evidence {last_retrieved_at 2026-12-17T00:00:00Z, authoritative_through null} | original_operation_identified false (holder-reference-unavailable-holder-unreachable); holder_retains_operation_reference true; relationship unknown (holder-unreachable retained); reliance_permitted false (no-valid-assertion-to-rely-on); status_characterization null; status_known_through null — retrieval alone establishes no coverage and there is nothing to characterize |

Reaffirmed separations on existing cases: B1-NC23 keeps its round-4
findings (nothing previously recovered there — the new
`assertions_previously_recovered` input is absent and defaults to
false, so the reachability gate stands); B1-R23 keeps
holder-reference-previously-recovered with its direct assertion;
B1-NC11 and B1-NC21 gain only the new fields (status_characterization
retracted; reliance null — no policy stated). No earlier case gains a
reliance value: none states a reliance policy.

Positive controls unchanged: B1-R01, B1-R02, B1-R10, B1-R19, B1-R21.
Deliberately inadequate baseline: unchanged; still expected to fail
B1-ER1, B1-ER2, B1-R02.
