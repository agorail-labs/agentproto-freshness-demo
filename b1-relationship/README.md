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
  `DESIGN-FREEZE-2.md` / `DESIGN-FREEZE-3.md` / `DESIGN-FREEZE-4.md` /
  `DESIGN-FREEZE-5.md`
  freeze the round-2, round-3, round-4 and round-5 corrections (Kayode/Ise
  review) the same way.
- `EXPECTED_RESULTS.md` — expected outcomes, frozen at the same time
  (`EXPECTED_RESULTS-2.md` / `-3.md` / `-4.md` / `-5.md` for rounds 2–5).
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
python3 src/run_evaluation.py     # 60/60 cases match expected; ER byte-identical: True
python3 -m pytest tests/ -q       # module tests (97) plus the repository suite; see README reproduction section
sha256sum -c SHA256SUMS
```

## Attribution

(Expanded 2026-12-19, at Kayode Elekula's request, to record the
contributions across all five evaluation rounds.)

- **Kayode Elekula** — originator of the proposal this module
  evaluates, and of its refinements across all five rounds:
  - the original operation-level relationship proposal (14–17
    December 2026): an application-scoped operation reference in
    Dialog Management State, preserved across authorized Dialog
    replacement; typed, directional Task-level assertions (`retry-of`,
    `independent-of`) carried in DMS Correlation Metadata (§6.4 model,
    §8.8 propagation, §6.1.2 taxonomy); Unknown for absent,
    unverifiable or conflicting assertions; the relationship kept
    separate from outcome recovery and from authorization;
  - round 2: endorsement of these cases as accompanying evaluation
    material for the proposal, and the persistent-holder /
    authorized-successor extension (R10–R16);
  - round 3: confirmation of the intended semantics for retraction
    timing (a retraction takes effect only at or after its
    `issued_at`) and for authorization governing holder-sourced
    operation-reference access;
  - round 4: the clarification that operation-reference access and
    relationship-assertion access are separate permissions, evaluated
    independently, and the narrower meaning of reference resolution
    recorded in DESIGN-FREEZE-4;
  - round 5: the clarification that holder reachability governs the
    acquisition of evidence, not the continuing validity of evidence
    already recovered — applying the previously-recovered exception
    to relationship assertions as well as operation references — and
    the two recorded results, reliance permitted and status known
    through, recorded in DESIGN-FREEZE-5.
- **Ise (Shuichi Kumon)** — the hotel-booking handoff example and his
  public support for the proposal; independent reproductions of the
  round-1, round-2 and round-3 results (AI-assisted, as he states);
  and the defect findings and observations the corrections rest on:
  the invalid NC08 duplicate and the unauthenticated NC11 retraction
  construction, the two-source same-identifier counterexample
  (NC13/NC14), and the round-3 observations on retraction timing
  (NC13) and holder-only reference access (R12); and, in round 5,
  the matched pair of histories differing only in an unseen
  retraction (R25/NC25) and the question that produced the
  reliance / status-known-through distinction.
- **Arjun Garg** — experimental design, implementation and
  evaluation: the frozen design and expectation records, the
  evaluator, the evidence-removal analysis, and the corrections
  across rounds 2–5.
- **Tiru (Tirumal Reddy)** — scope clarification that retry decisions
  are application logic, reflected in the evaluator's limits.
- Sascha Witaseck, Darren Wright and other B1 thread participants —
  points recorded in Arjun's 13 December summary of the discussion.

Arjun Garg's contribution is independent research; no employer
affiliation is expressed or implied.
