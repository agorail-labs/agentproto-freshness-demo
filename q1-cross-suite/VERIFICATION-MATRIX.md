# Cross-suite verification — Matthew Moore's VLC-1 / OCTA reconcile vectors vs the Q1 regression

Date: 2026-12-17. Evaluator: Arjun Garg's side, using an independently
written adapter (cross_suite_adapter.py in this archive).

## External artifact pinned

- Repository: https://github.com/MattyIceMatrix/vlc-1, path
  examples/octa-reconcile-vectors, HEAD as cloned 2026-12-17:
  5766a2e ("Status page: a reconcile column, read from the committed
  artifacts (#85)"). The vectors themselves are earlier commits in
  that history; the vector files below are pinned by content hash.
- journal-2026-01-07.jsonl SHA-256 49f79defd4032b4ffbb4c01be1858ae86f33ccb017828b5334110888f7e101a5
  — matches the SHA-256 pinned inside both vector files.
- witness-2026-01-07.jsonl SHA-256 e62b186cf250ab4561af61299b1524c978de3b4621953b54082f0bbbb3feece3
  — matches the pinned value.
- verify_reconcile.py SHA-256 4029a83a95cd9f5b78bb480ce0b2eb2b549f928e1aebc3f7464a12da307c66f2 (read as text only).

Method note: the external verifier script was not executed. The
reconcile rule was re-implemented independently from the vectors'
README text (octa-chain.v2 chain construction; join on
seq == decision_seq with agreement on actor, verb, resource, allowed,
args_sha256) and run over copies of the fixture bytes. This is a
stronger cross-check than running the author's own script: the chains
and findings below were recomputed, not replayed.

## Matrix

| Case | Expected (Matthew) | Observed (adapter) | Our Q1 model (caf1661) | Agreement |
|---|---|---|---|---|
| xq-2, decision seq 0 | lookup_verified | lookup_verified (witness-agrees); both chains recompute clean | lookup_verified when independent witness evidence present (positive control) | agree |
| xq-1, decision seq 1 | lookup_not_verified, never none_attempted | lookup_not_verified (no-witness-record); both chains recompute clean | lookup_not_verified in both matched histories; none_attempted never reported | agree |
| ctrl: witness binding mismatch (args_sha256 altered, chain re-sealed) | (not in his set) | lookup_not_verified (binding-mismatch) | not_verified | agree; reason distinguishes mismatch from absence |
| ctrl: duplicate witnesses, one agreeing one not | (not in his set) | lookup_not_verified (ambiguous-witness) | not_verified | agree; ambiguity is not verification |
| ctrl: witness records missing entirely | (not in his set) | lookup_not_verified (no-witness-record) | not_verified | agree; never none_attempted |
| ctrl: journal record tampered, hash stale | chain fails loud (his exit 2) | integrity_failure (journal chain broken at record 2) | n/a (our model has no chain) | agree in kind: integrity failure is distinct from insufficient evidence |

## Shared semantics

- A producer's own record is never its own evidence for the independent
  check: journal-only → lookup_not_verified.
- Missing witness evidence never establishes none_attempted.
- A witness record verifies only when present, chain-valid and
  field-agreeing; integrity failure is a different category from
  insufficient evidence.

## Divergences and limitations

- Object of evaluation differs: his vectors grade individual journal
  decisions against a witness day-log with hash-chain integrity; our
  Q1 regression is a test-local reporting-rule model over retained
  reports (does the verifier over-claim from a report?). The adapter
  maps his witness-agreement to our independent_lookup_evidence input;
  the mapping is documented in the adapter and is the only translation.
- Finding strings differ in shape, not substance: his lookup_verified
  is bare; our positive-control finding carries a result suffix
  (lookup_verified_<result>) in the test-local model.
- His fixtures are synthetic first-party data shaped like a production
  export, by his own statement; no production bytes were evaluated.
  His vectors are marked "Proposed. Not a conformance claim, and not
  frozen" — this evaluation inherits that status.
- Applicability: the agreement establishes that the two suites give
  the same findings on these cases under the documented adapter. It
  does not establish interoperability between implementations, nor
  conformance of either suite to any specification.

## Gap determination

No genuine gap was found in our repository: the Q1 regression's
findings agree with the vectors on every shared case, and the
controlled cases exercise distinctions (binding mismatch, ambiguity,
integrity failure) that our model already separates in kind. Per the
job constraints, our implementation is left unchanged; no new branch
was created for this workstream.
