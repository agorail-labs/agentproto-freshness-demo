# Expected outcomes — written before any code

This file was committed first, before the implementation. It states, for
every scenario, the outcome expected in each mode. The tests in
`tests/test_scenarios.py` assert exactly these outcomes; if an
implementation run disagrees with this file, the implementation is wrong
(or this file must be amended in its own commit, with the reason stated).

## Setup common to all scenarios

- A simulated authority grants one authorization: a synthetic spending
  limit of 100 units for a synthetic action, at generation 1.
- A chain of three agents passes a request for 50 units:
  orchestrator -> middle agent -> acting agent.
- The acting agent verifies with the authority before acting.
- Messages are a plain stand-in for a dialog. They are not A2A or any
  other protocol.

## Modes

- **BASELINE** — the message carries no authorization state reference.
  The acting agent can only ask the authority a yes/no question
  ("is this authorization active?"). Every failure looks the same.
- **WITH-ROWS** — the message carries the generation it relied on
  (row CMN-13); the verification status distinguishes denied, stale and
  unavailable (row CMN-14); a checkpoint response is correlated with its
  request and names the responding participant and the decision source
  (row B2-5).

## Scenarios and expected outcomes

### F1 — Nothing changes

- BASELINE: action **proceeds** (50 units, within the limit of 100).
- WITH-ROWS: action **proceeds** (status `current`, generation 1 matches).
- Expected difference: **none.** When nothing changes, the rows add
  nothing. This is the control case.

### F2 — Authorization narrowed while the request is in flight

The authority lowers the limit from 100 to 30 after the request was
issued (generation 1 -> 2). The authorization is still active. The
request is for 50, which the new limit no longer permits.

- BASELINE: the authority answers "active: yes", so the action
  **proceeds at 50 — over the current limit of 30, undetected.**
- WITH-ROWS: the message relied on generation 1, the authority is at
  generation 2, so the status is `stale`; the acting agent re-reads the
  current state, sees limit 30 < 50, and the action is **blocked**.
- Row that makes the difference: **CMN-13** (the generation reference
  makes the change visible at all), surfaced through **CMN-14** (`stale`
  as a distinct status).

### F3 — Revoked and re-granted while the request is in flight

The authority revokes the authorization (generation 2) and then grants
it again on identical terms (generation 3) after the request was issued
at generation 1. The authority reports it active.

- BASELINE: the authority answers "active: yes", so the action
  **proceeds, with the revocation/re-grant in between undetected** — the
  agent acts on a grant that ceased to exist and was replaced.
- WITH-ROWS: relied generation 1 != current generation 3, so the status
  is `stale`; the action is **blocked on the stale evidence** (it may
  only proceed after being re-based on generation 3, which is a new
  decision, not this run).
- Row that makes the difference: **CMN-13**, surfaced through **CMN-14**.

### F4 — Explicit denial

The authority explicitly denies verification (the authorization was
revoked and not re-granted).

- BASELINE: action **blocked**, but the only signal is a generic
  "not verified" — indistinguishable from F5.
- WITH-ROWS: action **blocked**, status `denied` — distinguishable from
  F5's `unavailable`.
- Expected difference: the *action* outcome is the same (blocked); the
  *signal* differs. Row: **CMN-14**.

### F5 — Authority cannot be reached

The authority is made unavailable; verification cannot be completed.

- BASELINE: action **blocked** (fail-closed), but the signal is the same
  generic "not verified" as F4 — an outage is indistinguishable from a
  denial, so an operator cannot tell "retry later" from "do not retry".
- WITH-ROWS: action **blocked**, status `unavailable` — distinguishable
  from `denied`.
- Expected difference: the *action* outcome is the same (blocked); the
  *signal* differs. Row: **CMN-14**.

### C1 — Checkpoint resolved by the wrong decision source

The middle agent raises an authorization checkpoint for an action that
needs a decision relayed from the invoker. The orchestrator answers the
checkpoint itself, from its own policy, instead of relaying the
invoker's decision.

- BASELINE: the response carries no responder identity and no decision
  source, so the middle agent **accepts it as if it were the invoker's
  decision and the action proceeds — source substitution undetected.**
- WITH-ROWS: the response names responder `orchestrator` and decision
  source `orchestrator_policy`, not `invoker`; the middle agent
  **rejects it and the action is blocked** pending a decision actually
  relayed from the invoker.
- Row that makes the difference: **B2-5**.

### C2 — Checkpoint response replayed against a different request

A checkpoint response that answered request A is replayed as the answer
to a different request B.

- BASELINE: the response carries no correlation to the request it
  answers, so it is **accepted for request B and the action proceeds —
  replay undetected.**
- WITH-ROWS: the response is correlated with request A, not B; the
  mismatch is detected, the response is **rejected and the action is
  blocked**.
- Row that makes the difference: **B2-5**.

## Summary of expected differences

| Scenario | Modes differ in action outcome? | Modes differ in signal? |
|---|---|---|
| F1 | No | No (control) |
| F2 | Yes — proceeds vs blocked | Yes |
| F3 | Yes — proceeds vs blocked | Yes |
| F4 | No — blocked in both | Yes — generic vs `denied` |
| F5 | No — blocked in both | Yes — generic vs `unavailable` |
| C1 | Yes — proceeds vs blocked | Yes |
| C2 | Yes — proceeds vs blocked | Yes |
