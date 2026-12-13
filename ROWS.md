# The three proposed rows

Source: issue #101, "Proposed requirements from the 12 December list
discussion: authorization state reference (CMN-13), verification status
(CMN-14), checkpoint decision source (B2-5)", in
ietf-wg-agentproto/agentic-ai-usecases-requirements —
https://github.com/ietf-wg-agentproto/agentic-ai-usecases-requirements/issues/101

The three rows below are quoted **verbatim** from that issue (retrieved
from the issue page on 2026-12-13; identical text appears in the
accompanying draft PR #102's diff). The identifiers CMN-13, CMN-14 and
B2-5 are the identifiers used in the issue.

## CMN-13 — authorization state reference

> "Where a request depends on an authorization granted earlier or elsewhere in a delegation chain, the protocol is required to support carrying or referencing, in dialog metadata, the authorization state the request relies on, so that a receiving participant can relate the request to that state. An authority-maintained generation or epoch is one possible form of such a reference. The mechanism by which the authorization system maintains or checks the freshness of that state is outside the scope of the dialog protocol."

In this demo: the WITH-ROWS message metadata carries
`authorization_state_ref.generation` — the generation the request relied
on — and the acting agent compares it with the authority's current
generation.

Mapped scenarios: **F2, F3** (and it is the precondition for the `stale`
status in both).

## CMN-14 — verification status

> "Where a participant verifies an authorization, the protocol is required to support distinguishing, in the verification status it signals, at least: an explicit denial; stale authorization evidence; and a verification that is unavailable or could not be completed (compare CMN-12 and B1-8). None of these statuses itself establishes that an authorization is currently valid."

In this demo: `verify()` returns one of `denied`, `stale`, `unavailable`
(or `current`, the remaining case), where BASELINE mode gets a single
undifferentiated yes/no.

Mapped scenarios: **F2, F3** (`stale`), **F4** (`denied`), **F5**
(`unavailable`).

## B2-5 — checkpoint response correlation and decision source

> "The protocol is required to support correlating an authorization checkpoint response with the request it answers, identifying the authenticated participant that returned the response, and carrying or referencing the source of the decision, so that a decision relayed from the invoker can be distinguished from the responding participant's own policy decision, where that distinction is needed."

In this demo: the WITH-ROWS checkpoint response metadata carries
`checkpoint_request_id` (correlation), `responder_id` (the responding
participant) and `decision_source`.

Mapped scenarios: **C1** (decision source: a decision relayed from the
invoker distinguished from the responder's own policy), **C2**
(correlation: a response replayed against a different request).
