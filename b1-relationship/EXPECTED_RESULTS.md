# Expected results — frozen 2026-12-17T06:05:16Z, before implementation

These are proposed experimental expectations for Kayode Elekula's proposed
relationship semantics. They are not published specification requirements.

Base findings in every R-case unless a case says otherwise:
original operation identified = yes; original outcome recovered = yes;
subsequent task authorized = yes.

| Case | Variation | Expected relationship |
|---|---|---|
| B1-R01 | Valid authorized `retry-of` assertion | retry-of |
| B1-R02 | Valid authorized `independent-of` assertion | independent-of |
| B1-R03 | No relationship assertion | unknown |
| B1-R04 | Valid `retry-of` and valid `independent-of` from equally authoritative sources | unknown (conflict) |
| B1-R05 | Assertion from a source not authorized for this scope | unknown |
| B1-R06 | Assertion expired at evaluation time | unknown |
| B1-R07 | Outcome recovered, no relationship evidence | unknown |
| B1-R08 | Participant replaced; assertion preserved, authorized, resolvable | retry-of (established) |
| B1-R09 | Participant replaced; association lost (assertion unresolvable) | unknown |
| B1-NC01 | Assertion names a wrong original operation reference | unknown (invalid) |
| B1-NC02 | Assertion names a wrong subsequent Task reference | unknown (invalid) |
| B1-NC03 | Assertion direction reversed (operation-to-task) | unknown (invalid) |
| B1-NC04 | Assertion object has same local_id, different namespace | unknown (invalid) |
| B1-NC05 | Assertion integrity value does not verify | unknown (invalid) |
| B1-NC06 | Authorized source asserts outside its authorized scope | unknown (invalid) |
| B1-NC07 | Assertion present but undisclosed to the receiver | unknown (insufficient) |
| B1-NC08 | Two duplicate equivalent `retry-of` assertions, one source | retry-of |
| B1-NC09 | Valid `retry-of`; outcome unavailable | retry-of; outcome recovered = no |
| B1-NC10 | Valid `retry-of`; no authorization to retrieve the outcome | retry-of; outcome recovered = no |
| B1-NC11 | Only assertion retracted by its own source | unknown (invalid/superseded) |
| B1-ER1 | Intended retry; assertions removed | unknown; outcome + authorization findings unchanged |
| B1-ER2 | Intended independent; assertions removed | unknown; outcome + authorization findings unchanged |
| B1-ER3 | ER1 and ER2 verifier-visible inputs compared | byte-identical canonical forms |

Positive control: B1-R01 (and B1-R02) — the evaluator can establish a
relationship when valid evidence is present.

Deliberately inadequate baseline (shared-identifier inference): expected
to FAIL B1-ER1, B1-ER2 and B1-R02 at minimum, because the base evidence
shares a dialog/local identifier across all histories.
