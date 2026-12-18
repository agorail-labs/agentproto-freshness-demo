# B1 relationship verification — an executable experiment

An executable evaluation of Kayode Elekula's proposed AgentProto
operation-level relationship semantics: typed, directional Task-level
assertions (`retry-of`, `independent-of`) carried as DMS Correlation
Metadata, so a receiving participant can establish whether a subsequent
Task is a retry of an original operation or independent work — or must
report the relationship as **Unknown**.

This is an experimental model in an isolated module. It invents no
mandatory AgentProto wire format, changes no existing behavior of this
repository, and decides nothing about what an application should do with
a finding: whether to execute, suppress, resend or compensate an
operation remains an application decision (Tiru's scope clarification
on the B1 thread).

## The scenario

Ise's (Shuichi Kumon's) hotel-booking handoff: after a handoff, a
successor can confirm that one hotel room was booked and that the next
request is authorized, yet still cannot tell whether it is a retry or a
request for a second room. The experiment holds the original operation,
its confirmed outcome, the subsequent authorized task, the dialog
history and the authorization context constant, and varies only the
relationship evidence.

## Principal finding

Outcome recovery and authorization do not determine the relationship.
Across the matched cases, findings 1–3 (original operation identified,
original outcome recovered, subsequent task authorized) stay fixed while
the relationship finding moves between `retry-of`, `independent-of` and
`unknown` purely with the relationship evidence. In the
evidence-removal experiment, two histories with different intended
relationships have byte-identical verifier-visible evidence once the
assertions are removed, and the relationship is Unknown in both;
restoring the appropriate assertion distinguishes them. An absent
`retry-of` assertion never establishes independence, and a shared
identifier alone establishes no relationship.

## Layout

- `DESIGN-FREEZE.md` — the experimental design and assumptions, frozen
  and committed (aab4264) before the evaluator was implemented.
  `DESIGN-FREEZE-2.md` / `DESIGN-FREEZE-3.md` freeze the round-2 and
  round-3 corrections (Kayode/Ise review) the same way.
- `EXPECTED_RESULTS.md` — expected outcomes, frozen at the same time
  (`EXPECTED_RESULTS-2.md` / `EXPECTED_RESULTS-3.md` for rounds 2–3).
- `SEMANTICS.md` — the experimental semantics being evaluated.
- `SCENARIOS.md` — the case matrix (B1-R01…R09, B1-NC01…NC11, B1-ER1/2).
- `src/evaluator.py` — the evaluator (Python standard library only).
- `src/build_fixtures.py` — deterministic fixture builder.
- `src/run_evaluation.py` — runs the evaluator, writes `results.json`.
- `fixtures/` — verifier-visible case inputs. `ground_truth.json` holds
  the intended relationships separately; the evaluator never reads it.
- `tests/test_b1_relationship.py` — regression tests, including the
  evidence-removal experiment and a deliberately inadequate baseline
  (shared-identifier inference) that fails the matched cases.
- `results.json` — machine-readable results of the recorded run.
- `REVIEW-NOTE.md` — a short, implementation-neutral note for Kayode.
- `SHA256SUMS` — checksums of this module's files.

## Reproduce

```sh
cd b1-relationship
python3 src/build_fixtures.py     # regenerates fixtures deterministically
python3 src/run_evaluation.py     # 49/49 cases match expected; ER byte-identical: True
python3 -m pytest tests/ -q       # module tests (78) plus the repository suite; see README reproduction section
sha256sum -c SHA256SUMS
```

## Attribution

- **Kayode Elekula** — proposed relationship semantics and architectural
  direction (typed, directional Task-level assertions in DMS
  Correlation Metadata; Unknown for absent, unverifiable or conflicting
  assertions).
- **Ise (Shuichi Kumon)** — the hotel-booking handoff example.
- **Arjun Garg** — executable verification contribution: experimental
  construction, evidence-removal analysis and implementation.
- **Tiru (Tirumal Reddy)** — scope clarification that retry decisions
  are application logic, reflected in the evaluator's limits.
- Sascha Witaseck, Darren Wright and other B1 thread participants —
  points recorded in Arjun's 13 December summary of the discussion.

Arjun Garg's contribution is independent research; no employer
affiliation is expressed or implied.
