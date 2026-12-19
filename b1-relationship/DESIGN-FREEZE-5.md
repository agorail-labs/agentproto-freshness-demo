# Design freeze 5 — recovered evidence and holder reachability;
# reliance permitted vs. status known through

Frozen 2026-12-19, before any evaluator change for this round. Baseline
under correction: commit 2fce15e1e46f975e32e2c4ec03357dfbe66b71c2
(49 cases, frozen in DESIGN-FREEZE.md / EXPECTED_RESULTS.md,
DESIGN-FREEZE-2.md / EXPECTED_RESULTS-2.md, DESIGN-FREEZE-3.md /
EXPECTED_RESULTS-3.md and DESIGN-FREEZE-4.md / EXPECTED_RESULTS-4.md,
which are preserved unchanged).

Source feedback, verified against the Gmail originals (private
thread, 19 December 2026):

- Kayode Elekula, 2026-12-19 13:26:58 UTC (Gmail 1a28e7c2b7a138ae):
  a previously recovered relationship assertion should remain usable
  when its holder becomes unreachable, subject to the assertion's own
  validity and authorization requirements. "Holder reachability
  governs the acquisition of evidence; it is not a continuing
  validity condition for evidence already recovered." The successor
  must validate the recovered assertion's source, integrity,
  authority, application scope, operation references and validity
  period, and must apply any authenticated retraction or
  supersession that is known and effective. Unreachability alone
  does not invalidate the assertion; equally, inability to obtain an
  updated status does not establish that no retraction or
  supersession exists. This resolves the round-4 open question (the
  previously-recovered exception, modeled in round 4 for the
  operation reference only) in favour of applying it to both.
- Ise (Shuichi Kumon), 2026-12-19 14:49:00 UTC (Gmail
  1a28ec714776e2cf, AI-assisted, as he states): a matched pair of
  histories. In both, the successor has recovered the same retry-of
  assertion and the holder subsequently becomes unreachable. In one
  history the assertion remains in force; in the other the issuer
  retracts it after recovery, but the successor never learns of the
  retraction. With the same available evidence, policy and
  evaluation time, the successor should reach the same finding in
  both histories. Ise asks whether the finding could record
  separately (i) whether policy permits reliance on the assertion
  and (ii) the latest time through which its status is known, if
  any — keeping "no known retraction" distinct from "confirmed not
  retracted as of a given time".
- Kayode Elekula, 2026-12-19 15:25:00 UTC (Gmail
  1a28ee83598a637d, final clarification): yes — the finding should
  record two separate results: (1) **reliance permitted** — whether
  policy permits the successor to rely on the recovered assertion,
  based on its authorization, validity and applicable policy; and
  (2) **status known through** — the latest time through which
  authoritative evidence establishes the assertion's status. "No
  known retraction" must be distinguished from "confirmed not
  retracted through T"; the latter requires authoritative evidence
  covering the period through T, and the time of the last retrieval
  alone does not establish it. Absent such evidence the limitation
  remains explicit: it neither invalidates the recovered assertion
  automatically nor establishes that it remains in force. Under the
  two-history test, identical available evidence, policy and
  evaluation time produce the same finding, without inferring an
  unseen retraction.

## Frozen model changes

### Reachability governs acquisition, for assertions too (Kayode)

- New optional holder input `assertions_previously_recovered`
  (default false): the successor recovered the holder-carried
  assertions before the holder became unreachable, and holds them.
- In the holder-carried assertion gate (DESIGN-FREEZE-4), the
  reachability step is excused when
  `assertions_previously_recovered` is true: an unreachable holder
  no longer makes a previously recovered assertion insufficient
  evidence (reason `holder-unreachable` is not recorded for it).
  Every other step is unchanged and still applies to a recovered
  assertion, in the same order: the assertion's own permission; the
  reference permission (disclosure exposes the reference); reference
  resolution; and that the operation reference was established.
  The assertion's own checks are likewise unchanged: source,
  integrity, authority/scope, subject/object references, direction,
  type, disclosure, resolvability, expiry, not-yet-issued, and
  known effective authenticated retractions (a retraction known to
  the successor applies to a recovered assertion exactly as to any
  other — recovery is not immunity).
- The operation-reference path is unchanged: round 4 already excused
  reachability for a previously recovered reference
  (`reference_previously_recovered`). Round 5 therefore applies one
  rule to both evidence kinds: **reachability gates acquisition;
  it is not a continuing validity condition for evidence already
  recovered.**
- Nothing else about acquisition changes: an assertion that was
  *not* previously recovered still cannot be obtained from an
  unreachable holder (B1-NC26; B1-NC23 reaffirmed).

### Reliance permitted vs. status known through (Ise; Kayode)

Two new optional case inputs, both experiment-local evidence
conditions in the style of the holder fields (their own
authentication is out of scope for this round, as it is for the
other declared evidence conditions):

- `assertion_status_evidence` — the successor's authoritative
  status evidence for the relationship assertion(s) under
  evaluation:
  - `authoritative_through`: the latest time through which
    authoritative evidence (e.g. an issuer status response covering
    the assertion) establishes the assertion's status. This is the
    only field that can establish status coverage.
  - `last_retrieved_at`: when the successor last retrieved the
    assertion or last checked for updates. Recorded in the
    findings for transparency; **never** used as coverage.
    Retrieval time alone establishes no status coverage, however
    recent it is.
- `reliance_policy` — the policy under which reliance is recorded:
  `permit` (policy permits reliance on a valid recovered assertion
  whether or not its status is confirmed) or
  `require-confirmed-status` (policy permits reliance only where
  the assertion's status is confirmed not-retracted through the
  evaluation time). Absent → reliance is not recorded (the
  evaluator does not decide reliance; that remains a policy /
  application matter).

Five new finding fields, appended to every findings record (the
only finding-shape change this round, following the round-2/3/4
precedent; every pre-existing finding value on the 49 earlier cases
is expected to be identical):

- `status_known_through`: the `authoritative_through` value when
  status evidence was supplied, else null. Recorded whether or not
  a reliance policy is stated.
- `status_last_retrieved_at`: the `last_retrieved_at` value when
  supplied, else null. Never a coverage value.
- `status_characterization`, describing the status of the
  assertion(s) the relationship finding rests on:
  - `confirmed-not-retracted` — authoritative evidence establishes
    status through a time at or after the evaluation time
    (`status_known_through >= evaluation_time`), and no known
    effective retraction applies;
  - `no-known-retraction` — a valid assertion stands and no known
    retraction applies, but authoritative coverage does not reach
    the evaluation time (coverage absent, or through an earlier
    time). This is the honest characterization of every earlier
    round's valid-assertion findings, which never claimed confirmed
    status; on the 49 earlier cases the new field takes this value
    wherever a valid assertion determines the relationship, and
    `status_known_through` is null (no status evidence was
    supplied in those cases);
  - `retracted` — no valid assertion stands and a known,
    authenticated, effective retraction withdrew the assertion(s);
  - null — no valid or retracted assertion to characterize (e.g.
    no assertion, or only invalid/insufficient evidence).
- `reliance_permitted`: null when no `reliance_policy` is stated
  (all 49 earlier cases). When a policy is stated:
  - no valid assertion → false, reason
    `no-valid-assertion-to-rely-on` (a permissive policy cannot
    create reliance on a retracted, expired or otherwise
    non-standing assertion);
  - policy `permit` and a valid assertion → true; reasons record
    `policy-permits-reliance`, plus
    `reliance-without-confirmed-status` when the characterization
    is `no-known-retraction` — reliance then rests on the absence
    of a known retraction, not on confirmation;
  - policy `require-confirmed-status` → true exactly when the
    characterization is `confirmed-not-retracted` (reason
    `status-confirmed-through-evaluation-time`); otherwise false
    (reason `status-not-confirmed-through-evaluation-time`).
- `reliance_reasons`: the reasons above; empty when no policy is
  stated.

The relationship finding itself does not depend on the reliance
policy or the status evidence: reliance is a separately recorded
result, and what an application does with a finding remains an
application decision. **Absence of a known retraction is never
recorded as confirmation that no retraction occurred**, and
**retrieval time is never recorded as status coverage**.

### The matched pair (Ise's two-history test)

B1-R25 and B1-NC25 carry byte-identical verifier-visible inputs
(same recovered assertion, same holder state, same status evidence,
same policy, same evaluation time). Their ground truths differ:
in B1-R25 the assertion remains in force; in B1-NC25 the issuer
retracted it after recovery and the successor never learns of the
retraction. The evaluator must produce **identical findings** for
both — relationship `retry-of`, characterization
`no-known-retraction`, `status_known_through` null, reliance
permitted under the stated `permit` policy with the
`reliance-without-confirmed-status` reason. The pair is scored on
the findings, and a dedicated test asserts full findings equality
and input byte-identity. This is the round-5 analogue of the
round-1 evidence-removal pair (B1-ER1/B1-ER2).

### Preservation

All 49 existing cases, fixtures and expected relationships are
unchanged, and every pre-existing finding value on them is expected
to be identical (verified programmatically against the round-4
results, not by sampling). No protocol values are introduced: the
new inputs are experiment-local evidence conditions, as the earlier
holder fields were. If implementation shows a pre-existing finding
value cannot be preserved, that is a semantic change to document
here explicitly — not an expectation to adjust silently. None is
anticipated: the reachability excuse is gated on a new input that
defaults to false, and the status/reliance fields are additive.

## New cases (see EXPECTED_RESULTS-5.md)

B1-R24 (previously recovered assertion, holder unreachable: usable),
B1-R25 / B1-NC25 (the matched pair), B1-R26 (authoritative status
coverage through the evaluation time; confirmed; reliance permitted
under a require-confirmed-status policy), B1-R27 (known effective
retraction of a recovered assertion), B1-R28 (retrieval at the
evaluation time but coverage through an earlier time; reliance
permitted under a permit policy, without confirmed status),
B1-NC26 (assertion not previously recovered, holder unreachable,
direct reference: acquisition still gated), B1-NC27 (expired
recovered assertion), B1-NC28 (integrity-failing recovered
assertion), B1-NC29 (R28's evidence under a require-confirmed-status
policy: reliance refused), B1-NC30 (unreachable holder, nothing
previously recovered, reliance/status inputs present).
