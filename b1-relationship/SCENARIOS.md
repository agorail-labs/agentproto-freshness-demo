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
| B1-NC11 | Assertion retracted by its own source | unknown | invalid/superseded |
| B1-ER1 | Intended retry; assertions removed | unknown | outcome + authorization unchanged |
| B1-ER2 | Intended independent; assertions removed | unknown | outcome + authorization unchanged |
| B1-ER3 | ER1 vs ER2 canonical forms | byte-identical | verified in results.json |

Deliberately inadequate baseline: shared-identifier inference
(retry-of if a dialog/local identifier is shared, else independent-of)
fails B1-ER1, B1-ER2 and B1-R02, as asserted by the test suite.
