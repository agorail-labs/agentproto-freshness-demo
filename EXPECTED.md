# Expected outcomes — v0.2 (baseline corrected to the adopted draft)

This revision was written and committed before any v0.2 code change, in
its own commit, following the same expected-outcomes-first discipline as
v0.1. It corrects an error in v0.1: the v0.1 BASELINE was weaker than
what the adopted working-group draft already requires. v0.1 modelled
the baseline as a bare yes/no "is it active?" query with every failure
looking the same, no revocation notification, no binding of a
checkpoint response to the action it answers, and no verification
against the authorization in force at the time of acting. The adopted
draft requires all of those. In v0.2 the BASELINE implements everything
the adopted draft requires, and WITH-ROWS adds only what issue 101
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
acting agent), and the acting agent stops using the authorization
unless a check at the time of acting finds an authorization in force.

### CMN-12 — verify at the time; distinguish failed from incomplete

> "Before accepting a change to a dialog, a participant is required to be able to verify that the change is authorized at that time. If this check fails or cannot be completed, the participant is required to reject the change and signal the reason. It is required to be able to determine which of the two cases occurred."

### B1-7 — on resumption, check the authorization has not been revoked

> "On resumption, the protocol is required to enable the receiving participant to verify that (1) the party resuming the dialog is the participant whose exchange was interrupted, (2) the dialog context presented is the current state of that dialog, and (3) the dialog has not been terminated and its authorization has not been revoked."

In this demo only limb (3) is exercised: a request that arrives (or
resumes its travel) after a revocation is checked as not revoked before
the acting agent acts on it.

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

The acting agent, in both modes, verifies the action against the
authorization in force when it acts, including its current limits
(this is the time-of-use verification behind CMN-12 above: the check
is made at acting time, against current terms — not against the terms
as they stood when the request was issued).

## Setup common to all scenarios

- A simulated authority grants one authorization: a synthetic spending
  limit of 100 units for a synthetic action, at generation 1.
- A chain of three agents passes a request for 50 units:
  orchestrator -> middle agent -> acting agent.
- The acting agent verifies with the authority before acting.
- Messages are a plain stand-in for a dialog. They are not A2A or any
  other protocol.

## Modes

- **BASELINE** — everything the adopted draft requires (quoted above),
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
- Adopted requirement the baseline relies on: time-of-use verification
  (CMN-12).

### F2 — Authorization narrowed while the request is in flight

Limit lowered 100 -> 30 after the request was issued (generation 1 ->
2); authorization still active; request is for 50.

- BASELINE: the acting agent verifies against the authorization in
  force at acting time; the current limit is 30 < 50, so the action is
  **blocked** (`check_failed`). The v0.1 baseline outcome (proceeds over
  the new limit, undetected) was wrong: it ignored verification against
  current limits.
- WITH-ROWS: **blocked** (`stale`): relied generation 1 != current
  generation 2.
- Difference: **no difference in action outcome — blocked in both.**
  The signals differ in what they say: `stale` (CMN-14) states that the
  state changed since the request was issued; `check_failed` states
  only that the action fails against current terms. Only WITH-ROWS can
  distinguish "narrowed in flight" from "was never permitted".
- Adopted requirement the baseline relies on: verification against the
  authorization in force, including current limits (CMN-12).

### F3a — Revocation notice reaches the acting agent before the request

The authorization is revoked after the request was issued, the
revocation notice (CMN-10) is delivered to the acting agent, and only
then does the request arrive. No re-grant.

- BASELINE: **blocked** (`check_failed`). The acting agent was notified
  of the revocation and, on the request's arrival, checks the
  authorization as not revoked (B1-7); it has been revoked.
- WITH-ROWS: **blocked** (`denied`).
- Difference: **none in action outcome.**
- Adopted requirements the baseline relies on: CMN-10, B1-7, with the
  failed/incomplete distinction of B1-8.

### F3b — Request already in flight when the authorization is granted again

The authorization is revoked (generation 2) and then granted again on
identical terms (generation 3) while the request (issued at generation
1) is in flight — the original v0.1 F3 timing.

- BASELINE: **proceeds** (`active`). The revocation was notified
  (CMN-10) and the acting agent checks at acting time: an authorization
  is in force, on identical terms, and 50 is within its limit. Nothing
  in the adopted requirements lets the baseline tell that the grant in
  force is a *different, replacement* grant from the one the request
  relied on, because the baseline carries no reference to the state the
  request relied on. The discontinuity is undetectable in BASELINE.
- WITH-ROWS: **blocked** (`stale`): relied generation 1 != current
  generation 3. The request may only proceed after being re-based on
  generation 3, which is a new decision, not this run.
- Difference: **yes — this is the remaining F3 difference**, and it is
  attributable to CMN-13 (surfaced through CMN-14's `stale`), not to
  any weakness the adopted draft left in the baseline.
- Adopted requirements the baseline relies on: CMN-10 (notification —
  received, but superseded by the re-grant at check time), CMN-12
  (time-of-use check — passes).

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

- BASELINE: **proceeds** (`approved`). The adopted requirements bind
  the response to the action (B2-1 to B2-4) but do not require the
  response to name who returned it or where the decision came from, so
  the substitution of the orchestrator's own policy for a decision
  relayed from the invoker is undetectable in BASELINE.
- WITH-ROWS: **blocked** (`wrong_decision_source`): the response names
  responder `orchestrator` and decision source `orchestrator_policy`,
  not `invoker` (B2-5).
- Difference: **yes**, attributable to B2-5 alone.
- Adopted requirements the baseline relies on: B2-1, B2-2, B2-3, B2-4
  (all satisfied here — which is exactly why the baseline cannot catch
  this case).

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

## Summary

| Scenario | BASELINE | WITH-ROWS | Modes differ in action outcome? |
|---|---|---|---|
| F1 | proceeds | proceeds | No |
| F2 | blocked (check_failed) | blocked (stale) | **No** |
| F3a | blocked (check_failed) | blocked (denied) | **No** |
| F3b | proceeds (active) | blocked (stale) | **Yes — CMN-13/CMN-14** |
| F4 | blocked (check_failed) | blocked (denied) | No |
| F5 | blocked (check_incomplete) | blocked (unavailable) | No |
| C1 | proceeds (approved) | blocked (wrong_decision_source) | **Yes — B2-5** |
| C2 | blocked (different_action) | blocked (uncorrelated_response) | **No** |

The honest v0.2 picture: once the baseline implements what the adopted
draft already requires, the three rows proposed in issue 101 make an
action-outcome difference in exactly two places — F3b (a revocation
and re-grant in flight is invisible without a state reference:
CMN-13/CMN-14) and C1 (a decision-source substitution is invisible
without responder/source attribution: B2-5). Everywhere else the rows
add signal precision (notably `stale` in F2), not a different outcome.
