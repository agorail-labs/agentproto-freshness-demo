# Expected results 2 — frozen 2026-12-17, before implementation

Companion to DESIGN-FREEZE-2.md. These are proposed experimental
expectations for Kayode Elekula's proposed relationship semantics, as
amended by his and Ise's review of the d293ef3 baseline. They are not
published specification requirements. Baseline expectations in
EXPECTED_RESULTS.md remain in force for every case not listed here.

| Case | Variation | Expected |
|---|---|---|
| B1-NC08 (changed) | Duplicate equivalent `retry-of`, new assertion_id, independently re-signed; both individually valid | retry-of; invalid_evidence empty; provenance retains both assertions; no conflict |
| B1-NC11 (changed) | Only assertion retracted by its own source via authenticated, integrity-protected retraction | unknown; assertion recorded retracted; retraction itself not invalid evidence; opposite relationship NOT established |
| B1-NC12 (new) | Original malformed duplicate preserved: new assertion_id, stale integrity value | retry-of (from the one valid assertion); invalid_evidence records the invalid copy |
| B1-NC13 (new) | Ise counterexample, order A,B: A retry-of and B independent-of under the same assertion_id; A retracts (authenticated) | independent-of (B remains effective) |
| B1-NC14 (new) | Same as NC13, input order B,A | independent-of (order-invariant) |
| B1-NC15 (new) | Retraction of A's assertion attempted by a different (authorized) source, integrity valid for the retractor | retry-of (assertion survives); invalid retraction recorded (not-own-assertion) |
| B1-NC16 (new) | Retraction tampered after signing (integrity no longer verifies) | retry-of (assertion survives); invalid retraction recorded (integrity-failure) |
| B1-NC17 (new) | Authenticated retraction naming a non-existent assertion_id | retry-of (assertion survives); invalid retraction recorded (target-not-found) |
| B1-NC18 (new) | Retraction with no source (ambiguous) | retry-of (assertion survives); invalid retraction recorded (ambiguous) |
| B1-R06 (reaffirmed) | Assertion expired at evaluation time | unknown; unavailability_reasons retains "expired"; operation identified stays true |
| B1-R10 (new) | Persistent holder preserves operation reference and a valid retry-of assertion; authorized successor resolves both | retry-of; operation identified; outcome recovered |
| B1-R11 (new) | Holder preserves both; successor NOT authorized to resolve holder evidence | unknown (successor-not-authorized retained); operation identified true |
| B1-R12 (new) | Holder preserves operation reference only; relationship assertion not preserved | unknown; operation identified true (operation-reference recovery without relationship recovery) |
| B1-R13 (new) | Holder preserves valid retry-of assertion; outcome evidence insufficient (outcome unavailable) | retry-of; outcome recovered false |
| B1-R14 (new) | Holder-preserved assertion expired at evaluation time | unknown; unavailability_reasons retains "expired" |
| B1-R15 (new) | Holder preserves two conflicting valid assertions (retry-of and independent-of) | unknown (conflicting-assertions) |
| B1-R16 (new) | Holder-preserved assertion's integrity does not verify after transfer | unknown; invalid evidence recorded |

Positive controls: B1-R01, B1-R02, B1-R10. Deliberately inadequate
baseline: unchanged; still expected to fail B1-ER1, B1-ER2, B1-R02.
