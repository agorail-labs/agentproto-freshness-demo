# Expected outcomes — v0.2 (baseline corrected to the adopted draft)

> **v0.3 note (2026-12-13).** The v0.2 expectations and results below
> are kept, labelled as the **limited-model comparison**: the v0.2
> baseline is a deliberately limited current-state authorization check
> (for F3b) and a limited checkpoint model that does not establish
> decision source (for C1). The v0.3 expectations — conservative and
> positive controls for F3b and C1, and a scope-violation reason for
> F2 — are stated at the end of this file, in the section "v0.3 —
> conservative and positive controls", and were written and committed
> before any v0.3 code change.

This revision was written and committed before any v0.2 code change, in
its own commit, following the same expected-outcomes-first discipline as
v0.1. It corrects an error in v0.1: the v0.1 BASELINE was weaker than
what the adopted working-group draft already requires. v0.1 modelled
the baseline as a bare yes/no "is it active?" query with every failure
looking the same, no revocation notification, no binding of a
checkpoint response to the action it answers, and no verification
against the authorization in force at the time of acting. The adopted
draft requires all of those. In v0.2 the BASELINE models selected relevant behaviours of the adopted requirements, and WITH-ROWS adds only what issue 101
proposes (CMN-13, CMN-14, B2-5).

Source of the adopted requirements:
draft-ietf-agentproto-usecases-requirements-01, "Agentic AI Use Cases
and Requirements", 9 December 2026 (the adopted agentproto working
group draft). The quotations below are the requirement table text of
that draft, with table line-wrapping removed.

## The adopted requirements the corrected BASELINE implements

### CMN-10 — revocation notification along the chain

> "When a previously granted authorization is revoked, the protocol is required to notify each agent along the delegation chain, so that affected agents stop using it."

In this demo: when the authority revokes, a revocation notice is
delivered to each agent along the chain (orchestrator, middle agent,
acting agent); affected agents stop using the revoked grant; the limited current-state-only model checks whether a replacement grant is in force, while the conservative control also requires that the pending operation be authorized under that replacement grant.

### CMN-12 — verify at the time; distinguish failed from incomplete

> "Before accepting a change to a dialog, a participant is required to be able to verify that the change is authorized at that time. If this check fails or cannot be completed, the participant is required to reject the change and signal the reason. It is required to be able to determine which of the two cases occurred."

### B1-7 — on resumption, check the authorization has not been revoked

> "On resumption, the protocol is required to enable the receiving participant to verify that (1) the party resuming the dialog is the participant whose exchange was interrupted, (2) the dialog context presented is the current state of that dialog, and (3) the dialog has not been terminated and its authorization has not been revoked."

No complete B1-7 resumption check is exercised in this demo: the
simulation checks authorization state before acting; it does not
implement dialog resumption, participant authentication, dialog-context
currency or termination checks. B1-7 is a relevant analogue only where
resumption is actually modeled.

### B1-8 — failed vs could-not-be-completed, signalled

> "If any check in B1-7 fails or cannot be completed, the dialog is not resumed and the protocol is required to signal the reason. The receiving participant is required to be able to determine whether the check failed or could not be completed."

In this demo: BASELINE signals `check_failed` when the check completes
and fails (denied / revoked / over the current limit) and
`check_incomplete` when the check cannot be completed (authority
unreachable). The two are distinguishable in BASELINE — that
distinction is CMN-12/B1-8, not CMN-14.

### B2-1 to B2-4 — checkpoint responses bind to the action they answer

> B2-1: "Before performing a sensitive action, an agent is required to be able to ask the orchestrator for authorization, stating what it would like to do (for example, transferring the remaining balance to a named account), so that the orchestrator can decide whether to authorize it. The agent does not perform the action until it is authorized."

> B2-2: "The orchestrator is required to be able to approve the action, deny it, or approve it with changes."

> B2-3: "An authorization checkpoint response is required to authorize only the action in the request it answers, including any approved modification to that action, and not any different or later action."

> B2-4: "The protocol is required to support authorization requested and granted at the granularity of a specific operation, so that a sensitive action is authorized individually rather than covered by a broad, pre-existing authorization."

In this demo: a checkpoint request states the specific operation it
asks about (B2-1, B2-4), and a checkpoint response states the specific
operation it authorizes (B2-3). In BASELINE as in WITH-ROWS, a response
that authorizes a different operation does not authorize this one.

### Verification against the authorization in force at the time of acting

Both modes model a time-of-use authorization check under §5 and scope rejection under CMN-4/CMN-5. CMN-12 and B1-7/B1-8 govern dialog changes and resumptions respectively, not arbitrary action execution. A new grant of identical scope does not establish that a pending request issued under a revoked grant has been reauthorized.

## Setup common to all scenarios

- A simulated authority grants one authorization: a synthetic spending
  limit of 100 units for a synthetic action, at generation 1.
- A chain of three agents passes a request for 50 units:
  orchestrator -> middle agent -> acting agent.
- The acting agent verifies with the authority before acting.
- Messages are a plain stand-in for a dialog. They are not A2A or any
  other protocol.

## Modes

- **BASELINE** — models selected relevant behaviours of the adopted requirements (quoted above),
  and nothing from issue 101: no authorization state reference is
  carried in the message, the verification status does not include a
  `stale` case, and a checkpoint response does not carry dialog-metadata
  correlation, responder identity, or decision source. It does carry
  revocation notification (CMN-10), a failed/incomplete distinction
  (CMN-12, B1-8), a not-revoked check on arrival/resumption (B1-7),
  checkpoint binding to the specific operation (B2-1 to B2-4), and
  verification against the authorization in force, including current
  limits, at the time of acting.
- **WITH-ROWS** — BASELINE plus only the three rows proposed in issue
  101: the message carries the generation it relied on (CMN-13); the
  verification status distinguishes denied, stale and unavailable
  (CMN-14); a checkpoint response is correlated in dialog metadata with
  its request and names the responding participant and the decision
  source (B2-5).

## Scenarios and expected outcomes

### F1 — Nothing changes

- BASELINE: action **proceeds** (50 within the current limit of 100).
- WITH-ROWS: action **proceeds** (status `current`).
- Difference: **none.** Control case.
- Adopted requirement the baseline relies on: CMN-4 and §5 (scope
  rejection; time-of-use verification assigned to the underlying
  security building blocks). Do not describe `current` or a matching
  generation alone as authorization.

### F2 — Authorization narrowed while the request is in flight

Limit lowered 100 -> 30 after the request was issued (generation 1 ->
2); authorization still active; request is for 50.

- BASELINE: the acting agent verifies against the authorization in
  force at acting time; the current limit is 30 < 50, so the action is
  **blocked** (`check_failed`), with a scope violation as the
  underlying reason (CMN-4, CMN-5; see the v0.3 section). The v0.1 baseline outcome (proceeds over
  the new limit, undetected) was wrong: it ignored verification against
  current limits.
- WITH-ROWS: **blocked** (`stale`): relied generation 1 != current
  generation 2. Any re-evaluation must still fail against limit 30; an
  epoch difference alone does not establish what changed or that it
  was a narrowing.
- Difference: **no difference in action outcome — blocked in both.**
  The signals differ in what they say: `stale` (CMN-14) states that the
  state changed since the request was issued; `check_failed` states
  only that the action fails against current terms. The simulated relied-on generation makes a change in authority state observable; a scope-violation error alone does not identify that change. Other security mechanisms could expose it, and the generation alone does not identify the particular change.
- Adopted requirement the baseline relies on: verification against the
  authorization in force, including current limits (CMN-4, CMN-5, §5).

### F3a — Revocation notice reaches the acting agent before the request

The authorization is revoked after the request was issued, the
revocation notice (CMN-10) is delivered to the acting agent, and only
then does the request arrive. No re-grant.

- BASELINE: **blocked** (`check_failed`). The acting agent was notified
  of the revocation and stops using the revoked authorization; the
  time-of-use authorization check (§5) finds no authorization in force.
  (B1-7/B1-8 would also apply if an interrupted dialog were actually
  resumed here, not merely delayed.)
- WITH-ROWS: **blocked** (`denied`).
- Difference: **none in action outcome.**
- Adopted requirements the baseline relies on: CMN-10, CMN-9 (where a
  revoked credential is presented), and §5, with the failed/incomplete
  distinction of CMN-12/B1-8 in the relevant lifecycle checks.

### F3b — Request already in flight when the authorization is granted again

The authorization is revoked (generation 2) and then granted again on
identical terms (generation 3) while the request (issued at generation
1) is in flight — the original v0.1 F3 timing.

- BASELINE (limited model): **proceeds** (`active`). The recorded current-state-only baseline proceeds when the authority has an active replacement grant on identical terms; the WITH-ROWS model exposes the generation mismatch and blocks under its stale-evidence policy. A conservative baseline can also stop the old request following the revocation, unless the replacement authority independently covers that request. The reference makes the relationship to the previously relied-on grant explicit.
- WITH-ROWS: **blocked** (`stale`): relied generation 1 != current
  generation 3.
- Conservative control (v0.3, see the v0.3 section below): the pending
  operation is not reauthorized under the replacement grant, so both
  modes block; WITH-ROWS exposes the relied-on/current mismatch. A
  reauthorized control, in which the pending operation is explicitly
  authorized under the replacement grant, proceeds in both modes.
- Difference: **yes, in this limited model only** — attributable to
  CMN-13/14 metadata plus the model's policy. CMN-10 does not permit
  reuse of the revoked grant simply because a new grant has equal
  terms; the recorded difference is not a universal conforming-baseline
  result.
- Adopted requirements the baseline relies on: CMN-10 (notification;
  stop using the revoked grant), §5 (time-of-use check — passes in the
  limited model).

### F4 — Explicit denial

The authority explicitly denies verification (authorization revoked
and not re-granted).

- BASELINE: **blocked** (`check_failed`) — distinguishable from F5 in
  BASELINE, per CMN-12/B1-8.
- WITH-ROWS: **blocked** (`denied`).
- Difference: **none in action outcome, and no difference in
  distinguishability.** The v0.1 claim that only CMN-14 makes a denial
  distinguishable from an outage was wrong; CMN-12/B1-8 already require
  that distinction. CMN-14 names the statuses in the verification
  signal, including `stale`, which the baseline has no equivalent for.
- Adopted requirements the baseline relies on: CMN-12, B1-8.

### F5 — Authority cannot be reached

- BASELINE: **blocked** (`check_incomplete`) — distinguishable from
  F4's `check_failed`, per CMN-12/B1-8.
- WITH-ROWS: **blocked** (`unavailable`).
- Difference: **none in action outcome or distinguishability** (see
  F4).
- Adopted requirements the baseline relies on: CMN-12, B1-8.

### C1 — Checkpoint resolved by the wrong decision source

The middle agent raises an authorization checkpoint for a specific
operation; the decision must be relayed from the invoker. The
orchestrator answers the checkpoint itself, from its own policy. The
response does authorize the operation in the request it answers
(B2-3 is satisfied).

- BASELINE (limited model): **proceeds** (`approved`). The recorded limited baseline accepts an approval for the correct operation without establishing decision source. WITH-ROWS reports an orchestrator policy decision rather than the invoker decision required by this example, and blocks under that policy. A baseline enforcing the same invoker-only rule may also withhold execution when it lacks reliable source evidence. The added source field makes the distinction explicit; in this simulation the asserted source is trusted by construction.
- WITH-ROWS: **blocked** (`wrong_decision_source`): the response names
  responder `orchestrator` and decision source `orchestrator_policy`,
  not `invoker` (B2-5).
- Conservative and positive controls (v0.3, see the v0.3 section
  below): with the decision source unknown, both modes block, and
  WITH-ROWS identifies the wrong source; with a verified invoker
  decision, both modes proceed. B2-5 supports attribution, not a
  universal invoker-only rule.
- Difference: **yes, in this limited model only**, attributable to
  B2-5 metadata plus the invoker-only model policy.
- Adopted requirements the baseline relies on: B2-1, B2-2, B2-3, B2-4
  (operation binding modeled; decision-source policy not established
  by the limited baseline).

### C2 — Checkpoint response replayed against a different request

A checkpoint response that answered request A (authorizing operation A)
is replayed as the answer to request B (a different operation).

- BASELINE: **blocked** (`different_action`). B2-3: a checkpoint
  response authorizes only the action in the request it answers; B2-4:
  authorization is at the granularity of a specific operation. The
  replayed response authorizes operation A, not operation B, so it
  does not authorize B. The v0.1 baseline outcome (replay accepted) was
  wrong.
- WITH-ROWS: **blocked** (`uncorrelated_response`): the response is
  correlated in dialog metadata with request A, not B (B2-5).
- Difference: **none in action outcome — blocked in both.** Both modes
  reject the replay; they catch it by different means (content binding
  to the operation vs dialog-metadata correlation).
- Adopted requirements the baseline relies on: B2-3, B2-4.

## Summary — v0.2 limited-model comparison

| Scenario | BASELINE | WITH-ROWS | Modes differ in action outcome? |
|---|---|---|---|
| F1 | proceeds | proceeds | No |
| F2 | blocked (check_failed) | blocked (stale) | **No** |
| F3a | blocked (check_failed) | blocked (denied) | **No** |
| F3b | proceeds (active) | blocked (stale) | **Yes — in the original model (CMN-13/CMN-14)** |
| F4 | blocked (check_failed) | blocked (denied) | No |
| F5 | blocked (check_incomplete) | blocked (unavailable) | No |
| C1 | proceeds (approved) | blocked (wrong_decision_source) | **Yes — in the original model (B2-5)** |
| C2 | blocked (different_action) | blocked (uncorrelated_response) | **No** |

The original v0.2 run has two different action outcomes (F3b and C1) under its limited assumptions. Both scenarios illustrate explicit dialog metadata and its use by local policy; neither demonstrates a mandatory action-outcome difference between all conforming implementations. In conservative controls, withholding execution can occur in both modes for different evidentiary reasons.

## v0.3 — conservative and positive controls

Written and committed before any v0.3 code change, following the
review of v0.2 (Review result 14, Track 2). The v0.2 results above are
kept as the limited-model comparison. v0.3 adds controls in which the
baseline enforces the same authorization policy as WITH-ROWS, so that
the added dialog metadata is distinguished from the enforcement
policy. A baseline that already establishes the relevant authorization
— or refuses when it cannot — need not produce a different action
outcome from WITH-ROWS; where the controls below block or proceed in
both modes, that is the expected result, not a failure of the rows.

### F2 — scope violation as the baseline's reason (both modes blocked, as in v0.2)

- BASELINE: **blocked** (`check_failed`), and the baseline's reason is
  a **scope violation**: the request for 50 exceeds the current limit
  of 30, and a request exceeding or contradicting delegated
  authorization scope is rejected with a scope-violation reason,
  distinct from other authorization failures (CMN-4, CMN-5).
- WITH-ROWS: **blocked** (`stale`), as in v0.2. The generated detail
  must not suggest that re-basing alone permits the 50-unit request
  against the 30-unit limit: any re-evaluation must still fail against
  limit 30.
- Difference: **none in action outcome** (as in v0.2).

### F3b conservative control (F3b-cons) — pending operation not reauthorized under the replacement grant

Same in-flight history as F3b: the request was issued under grant
generation 1; that grant is revoked (generation 2, revocation notified
to each agent along the chain, grant-specifically) and replaced by a
new grant on identical terms (generation 3). Unlike the limited model,
the conservative baseline marks the revoked grant's pending operation
unusable: CMN-10 requires affected agents to stop using the revoked
authorization, and the replacement grant does not itself authorize the
pending operation. The pending operation is **not** reauthorized under
the replacement grant.

- BASELINE: **blocked** (`check_failed`, reason: the pending operation
  is not authorized under the replacement grant).
- WITH-ROWS: **blocked** (`stale`): WITH-ROWS reports the generation
  mismatch — relied-on generation 1 against current generation 3, the
  current grant being a replacement for the revoked grant the request
  relied on.
- Difference: **none in action outcome.** The modes differ in what
  they report: WITH-ROWS exposes the relied-on/current mismatch
  explicitly; the conservative baseline blocks because the pending
  operation has no authorization under the grant in force.

### F3b reauthorized control (F3b-reauth) — pending operation explicitly authorized under the replacement grant

Same in-flight history as F3b-cons, except that after the re-grant the
pending operation is **explicitly authorized under the replacement
grant** (a fresh authorization of this specific operation under
generation 3, before the acting agent acts).

- BASELINE: **proceeds** (`active`) — under the fresh authorization
  under the replacement grant, not under the revoked grant.
- WITH-ROWS: **proceeds** (`current`) — the acting agent proceeds on
  the fresh authorization under the current generation, as a new
  decision, not by re-basing the revoked grant's request silently.
- Difference: **none in action outcome.** Both modes can proceed after
  fresh authorization under the same policy.

### C1 conservative control (C1-cons) — decision source unknown to the baseline

The checkpoint is as in C1: a specific operation, and the example's
policy requires a decision relayed from the invoker. The orchestrator
answers from its own policy. The conservative baseline enforces the
same invoker-only policy: from the evidence available to it, the
decision source is unknown — it cannot establish that the decision was
relayed from the invoker — so it does not deem the policy satisfied.

- BASELINE: **blocked** (`source_unestablished`): decision source
  unknown; an approval whose source is unknown does not satisfy a
  policy requiring the invoker's decision.
- WITH-ROWS: **blocked** (`wrong_decision_source`): WITH-ROWS
  identifies the decision as a **policy decision** — the response names
  responder `orchestrator` and decision source `orchestrator_policy`,
  not a decision relayed from the invoker (B2-5).
- Difference: **none in action outcome.** WITH-ROWS identifies the
  policy decision explicitly; the conservative baseline blocks because
  the required source is unestablished.

### C1 positive control (C1-pos) — verified decision relayed from the invoker

The checkpoint is as in C1, and the response carries a **verified
decision relayed from the invoker**: in WITH-ROWS the response names
decision source `invoker`; in BASELINE the same verified invoker
decision is available as authenticated underlying evidence (the
baseline is not asked to accept an unattributed approval).

- BASELINE: **proceeds** (`approved`).
- WITH-ROWS: **proceeds** (`approved`).
- Difference: **none.** A verified invoker decision proceeds in both
  modes.

### Traces (both modes)

For every scenario, the recorded examples include a BASELINE trace as
well as a WITH-ROWS trace. The F3b traces (limited, conservative and
reauthorized) record the grant-specific revocation — which grant was
revoked, notified to each agent along the chain — and whether the
pending operation is authorized under the grant in force. The C1
traces record the required decision source and the evidence of that
source, or its absence.

### v0.3 summary

| Scenario | BASELINE | WITH-ROWS | Modes differ in action outcome? |
|---|---|---|---|
| F2 | blocked (check_failed, scope violation) | blocked (stale) | No |
| F3b-cons | blocked (check_failed) | blocked (stale) | **No** |
| F3b-reauth | proceeds (active) | proceeds (current) | **No** |
| C1-cons | blocked (source_unestablished) | blocked (wrong_decision_source) | **No** |
| C1-pos | proceeds (approved) | proceeds (approved) | **No** |

In the v0.3 controls the action outcomes do not differ. What the
proposed rows add in these controls is explicitness: the generation
mismatch in F3b-cons, and the identification of a policy decision in
C1-cons. The only different action outcomes remain those of the
original limited-model comparison (F3b and C1 in v0.2), which are
conditional on that model's assumptions.
