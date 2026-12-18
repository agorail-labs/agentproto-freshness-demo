# Q1 cross-suite comparison — VLC-1 / OCTA reconcile vectors vs the Q1 regression

This package publishes the cross-suite evaluation first run on
2026-12-17, at the request of the vectors' author (Matthew Moore,
email 2026-12-17: "Yes please on publishing the adapter, controlled
cases and comparison matrix alongside your regression... Once it's up
I'll link it from the vectors' README"). It sits alongside the Q1
lookup-verification regression on this branch
(`tests/test_lookup_verification.py`, commit caf1661).

## External artifact pinned

- Repository: https://github.com/MattyIceMatrix/vlc-1,
  `examples/octa-reconcile-vectors`, pinned at commit
  **5766a2ec27d792514d685101f06744a0a7196aff** (as cloned 2026-12-17).
- `fixtures/journal-2026-01-07.jsonl` SHA-256
  `49f79defd4032b4ffbb4c01be1858ae86f33ccb017828b5334110888f7e101a5`
  — matches the value pinned inside both vector files.
- `fixtures/witness-2026-01-07.jsonl` SHA-256
  `e62b186cf250ab4561af61299b1524c978de3b4621953b54082f0bbbb3feece3`
  — matches the pinned value.
- The author's `verify_reconcile.py` (SHA-256
  `4029a83a95cd9f5b78bb480ce0b2eb2b549f928e1aebc3f7464a12da307c66f2`)
  was read as text only and was **not executed**. The reconcile rule
  was re-implemented independently in `cross_suite_adapter.py` from
  the vectors' README (octa-chain.v2 chain construction; join on
  `seq == decision_seq` with agreement on actor, verb, resource,
  allowed, args_sha256) and run over copies of the fixture bytes.

## The mapping (the only translation between the suites)

The two suites grade different objects, and the findings agree only
subject to this mapping:

- VLC-1 grades individual **journal decisions against a witness
  day-log** with hash-chain integrity.
- The Q1 regression is a reporting-rule model over **retained
  reports**: what a verifier may legitimately conclude from a report
  alone.

Adapter mapping: a witness REQUEST record that is present, chain-valid
and field-agreeing with the journal decision maps to the Q1 model's
`independent_lookup_evidence = {"lookup_occurred": True, "result":
"witnessed"}`; absence, mismatch or ambiguity maps to `None`. Under
that mapping: xq-2 (decision seq 0) → `lookup_verified`; xq-1
(decision seq 1) → `lookup_not_verified`; `none_attempted` is never
produced by either suite.

## Contents

- `cross_suite_adapter.py` — the independent reconcile implementation
  plus four controlled cases: binding mismatch (chain re-sealed),
  duplicate/ambiguous witnesses, missing witness records, and an
  invalid (tampered) journal chain. It distinguishes integrity
  failure from insufficient evidence and asserts every expected
  finding; exit 0 means all behaved as expected.
- `q1_verify_lookup.py` — the Q1 regression's test-local verifier,
  copied so the package is self-contained.
- `fixtures/` — Matthew's fixture bytes, unmodified (hashes above).
- `VERIFICATION-MATRIX.md` — the full comparison matrix: expected vs
  observed findings, shared semantics, divergences, limitations.

## Reproduce (deterministic, stdlib only)

```
cd q1-cross-suite
sha256sum fixtures/journal-2026-01-07.jsonl fixtures/witness-2026-01-07.jsonl
python3 cross_suite_adapter.py
```

Expected: both hashes as pinned above; the adapter prints the six
case results and "CROSS-SUITE: all controlled cases behaved as
expected; none_attempted never produced".

## Applicability limitations

The agreement establishes that the two suites give the same findings
on these cases under the documented mapping. It does not establish
interoperability between implementations, nor conformance of either
suite to any specification. His fixtures are synthetic first-party
data, by his own statement; no production bytes were evaluated. His
vectors are marked "Proposed. Not a conformance claim, and not
frozen"; this evaluation inherits that status.
