# Review note for Kayode Elekula

Kayode — this note accompanies the executable cases in this directory,
contributed for your proposed operation-level relationship semantics
and written to be implementation-neutral: any evaluator implementing
your stated rules should reach the same findings on these inputs.

What the cases test is the separation your proposal draws. The
original operation, its confirmed outcome, and a subsequent authorized
task are held constant; only the relationship evidence varies. On that
base, the relationship finding is `retry-of` with a valid authorized
retry-of assertion, `independent-of` with a valid independence
assertion, and Unknown when the assertion is absent, expired,
undisclosed, unresolvable after participant replacement, from an
unauthorized source, integrity-failing, mis-scoped, mis-referenced,
reversed, retracted, or in conflict with an equally authoritative
assertion of the other type. A verified relationship does not recover
an unavailable or unauthorized outcome, and a recovered outcome does
not establish a relationship.

The evidence-removal pair is the result I would draw your attention
to: two histories with different intended relationships are
byte-identical to a verifier once the assertions are removed, and
Unknown in both — which is the executable form of your point that an
absent retry assertion does not establish independence, and that the
relationship cannot be read off dialog lineage, shared identifiers,
or outcome status.

Three expectations are my experimental assumptions, flagged in
SEMANTICS.md, and I would value your view on them: expired/undisclosed/
unresolvable assertions yielding Unknown rather than a distinct stale
state; duplicate equivalent assertions not counting as a conflict; and
a source's retraction superseding its own assertion.

— Arjun Garg

## Round 2 — corrections after Kayode's and Ise's review (2026-12-17)

Kayode confirmed these cases would be useful accompanying evaluation
material for the proposal, and both reviewers found defects in the
first version; the corrections are on this branch. NC08's duplicate
was not in fact valid (new assertion_id, stale integrity value) — it
is now independently re-signed, with the original malformed
construction preserved as NC12. Retractions are now authenticated,
integrity-protected records keyed by the source-scoped
(source, assertion_id) pair — Ise's two-source counterexample
(NC13/NC14) passes in both input orders — with negative controls
NC15–NC18. Unavailability reasons are retained (R06), and R10–R16 add
Kayode's persistent-holder / authorized-successor extension.
Expectations were frozen in DESIGN-FREEZE-2.md / EXPECTED_RESULTS-2.md
before implementation; the d293ef3 baseline and its results are
preserved in git history. 36/36 cases match; the module suite and the
full repository suite pass from a clean checkout.

## Round 3 — retraction timing and reference access (2026-12-18)

Ise reproduced all 36 findings and 53 module tests at 0acaaa2
(AI-assisted, as he stated) and raised two further observations;
Kayode confirmed the intended semantics for both. A retraction now
takes effect only at or after its `issued_at`: before then it is
pending, the original assertion remains effective, and the pending
reason is retained (NC19–NC21). Where the persistent holder is the
only source of the operation reference, `successor_authorized` now
governs disclosure of the reference as well as of holder-carried
assertions: false leaves the operation unidentified from the
successor's perspective while the holder's retention is recorded
separately (R17, R18); reference access, outcome retrieval and
relationship resolution are tested independently (R19, R20).
Expectations were frozen in DESIGN-FREEZE-3.md /
EXPECTED_RESULTS-3.md before implementation; all 36 earlier cases and
their finding values are unchanged. 43/43 cases match; the module
suite (65 tests) and the full repository suite (111 tests) pass.

## Round 4 — separate permissions; four distinct conditions (2026-12-18)

Kayode clarified, in two messages, that operation-reference access and
relationship-assertion access are separate permissions, evaluated
independently, and gave `successor_resolves` its narrower meaning:
whether the successor can determine which specific operation the
reference denotes, uniquely within its authorized scope — not holder
or service reachability. Ise reproduced round 3 in full (43/43
findings and 65 module tests at 0e0f76e; AI-assisted, as he stated).
Authorization, reference availability, reference resolution and
holder reachability are now distinct inputs, recorded separately in
`successor_conditions`. Because an assertion names the operation by
its reference, reference denial also blocks assertion disclosure
(NC22), while reference access without assertion access leaves the
operation identified and the relationship Unknown (R22).
Expectations were frozen in DESIGN-FREEZE-4.md /
EXPECTED_RESULTS-4.md before implementation; all 43 earlier cases
keep every pre-existing finding value. 49/49 cases match; the module
suite (78 tests) and the full repository suite (124 tests) pass from
a clean checkout.

## Round 5 — recovered evidence; reliance vs. status (2026-12-19)

Kayode answered the round-4 open question: the previously-recovered
exception applies to relationship assertions as well as to the
operation reference — holder reachability governs the acquisition of
evidence, not the continuing validity of evidence already recovered.
A recovered assertion remains subject to its own checks, including a
known effective authenticated retraction (R24, R27; NC27, NC28), and
an assertion that was not recovered still cannot be obtained from an
unreachable holder (NC26). Ise contributed the matched pair: two
histories with byte-identical evidence, policy and evaluation time,
differing only in a retraction the successor never learns of — the
findings are identical (R25/NC25). The findings now also record, as
two separate results in Kayode's formulation, whether policy permits
reliance on the assertion and the latest time through which
authoritative evidence establishes its status: no known retraction
is not confirmation of non-retraction, and retrieval time alone
establishes no coverage (R26, R28, NC29). Expectations were frozen
in DESIGN-FREEZE-5.md / EXPECTED_RESULTS-5.md before implementation;
all 49 earlier cases keep every pre-existing finding value. 60/60
cases match; the module suite (97 tests) and the full repository
suite (143 tests) pass from a clean checkout.

## Attribution across the five rounds (corrected 2026-12-19)

The README's Attribution section now records the contributions round
by round, at Kayode's request: the operation-level relationship
proposal and its refinements — including the persistent-holder
extension and the round-3, round-4 and round-5 clarifications — are
Kayode's; the hotel-booking scenario, the independent reproductions,
the defect findings and the round-5 matched pair are Ise's; the
experimental design, implementation and evaluation are Arjun's.
