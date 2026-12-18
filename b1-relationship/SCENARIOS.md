# Scenario matrix

All cases share Ise's hotel-booking handoff base (see
DESIGN-FREEZE.md): original operation `hotel.example/operations /
book-room-001` with a confirmed outcome, subsequent task
`hotel.example/tasks / task-002`, authorized and in force, same dialog
history. Only the relationship evidence varies. Expected values were
frozen in EXPECTED_RESULTS.md before implementation; actual values are
in `results.json` and reproduced by `src/run_evaluation.py`.

| Case | Variation | Expected = Actual relationship | Other findings |
|---|---|---|---|
| B1-R01 | Valid authorized retry-of assertion | retry-of | all base findings yes (positive control) |
| B1-R02 | Valid authorized independent-of assertion | independent-of | all base findings yes (positive control) |
| B1-R03 | No assertion | unknown | base findings yes |
| B1-R04 | Valid retry-of + valid independent-of, equally authoritative | unknown | conflict |
| B1-R05 | Assertion from unauthorized source | unknown | invalid: unauthorized source |
| B1-R06 | Expired assertion | unknown | insufficient: expired |
| B1-R07 | Outcome recovered, no relationship evidence | unknown | outcome recovered = yes |
| B1-R08 | Participant replaced; assertion preserved, authorized, resolvable | retry-of | established across replacement |
| B1-R09 | Participant replaced; association lost | unknown | insufficient: unresolvable |
| B1-NC01 | Wrong original operation reference | unknown | invalid |
| B1-NC02 | Wrong subsequent Task reference | unknown | invalid |
| B1-NC03 | Reversed direction | unknown | invalid |
| B1-NC04 | Same local_id, different namespace | unknown | invalid (collision is not a match) |
| B1-NC05 | Integrity value does not verify | unknown | invalid |
| B1-NC06 | Assertion outside authorized scope | unknown | invalid |
| B1-NC07 | Undisclosed assertion | unknown | insufficient |
| B1-NC08 | Duplicate equivalent retry-of assertions | retry-of | duplicates do not conflict |
| B1-NC09 | Valid retry-of; outcome unavailable | retry-of | outcome recovered = no |
| B1-NC10 | Valid retry-of; outcome retrieval not authorized | retry-of | outcome recovered = no |
| B1-NC11 | Assertion retracted by its own source (authenticated, round 2) | unknown | retracted; see round-2 table |
| B1-ER1 | Intended retry; assertions removed | unknown | outcome + authorization unchanged |
| B1-ER2 | Intended independent; assertions removed | unknown | outcome + authorization unchanged |
| B1-ER3 | ER1 vs ER2 canonical forms | byte-identical | verified in results.json |

Deliberately inadequate baseline: shared-identifier inference
(retry-of if a dialog/local identifier is shared, else independent-of)
fails B1-ER1, B1-ER2 and B1-R02, as asserted by the test suite.

## Round 2 cases (DESIGN-FREEZE-2 / EXPECTED_RESULTS-2)

| Case | Variation | Expected relationship | Note |
|---|---|---|---|
| B1-NC08 (corrected) | Duplicate equivalent retry-of, independently re-signed | retry-of | both valid; provenance ×2; no invalid evidence |
| B1-NC12 | Original malformed duplicate (stale integrity) | retry-of | invalid copy recorded; finding from one valid assertion |
| B1-NC13 | Ise counterexample, order A,B; A retracts | independent-of | B remains effective |
| B1-NC14 | Ise counterexample, order B,A | independent-of | order-invariant |
| B1-NC15 | Retraction by a different source | retry-of | invalid: not-own-assertion |
| B1-NC16 | Tampered retraction | retry-of | invalid: integrity-failure |
| B1-NC17 | Retraction of non-existent assertion | retry-of | invalid: target-not-found |
| B1-NC18 | Ambiguous retraction (no source) | retry-of | invalid: ambiguous |
| B1-NC11 (corrected) | Authenticated retraction by own source | unknown | retracted, not opposite |
| B1-R10 | Holder preserves op ref + assertion; successor authorized | retry-of | outcome recovered |
| B1-R11 | Successor not authorized for holder evidence | unknown | successor-not-authorized |
| B1-R12 | Holder preserves op ref only | unknown | op identified via holder |
| B1-R13 | Holder relationship evidence; outcome unavailable | retry-of | outcome recovered = no |
| B1-R14 | Holder-preserved assertion expired | unknown | reason: expired |
| B1-R15 | Holder preserves conflicting assertions | unknown | conflict |
| B1-R16 | Holder-preserved assertion integrity fails | unknown | invalid |

## Round 3 cases (DESIGN-FREEZE-3 / EXPECTED_RESULTS-3)

| Case | Variation | Expected relationship | Note |
|---|---|---|---|
| B1-NC19 | NC13 conflict; A's retraction issued after evaluation time | unknown | conflict; retraction pending, reason retained |
| B1-NC20 | Only assertion; retraction issued after evaluation time | retry-of | original remains effective; retraction pending |
| B1-NC21 | Only assertion; retraction issued exactly at evaluation time | unknown | effective at issue time; opposite not established |
| B1-R17 | Holder-only operation reference; successor not authorized | unknown | op NOT identified to successor; holder retains reference |
| B1-R18 | Holder-only reference + assertion; successor not authorized | unknown | one flag governs both disclosures |
| B1-R19 | Holder reference + assertion authorized; outcome retrieval not authorized | retry-of | op identified; outcome recovered = no |
| B1-R20 | Holder-only reference; successor authorized, cannot resolve | unknown | op NOT identified; holder retains reference |
