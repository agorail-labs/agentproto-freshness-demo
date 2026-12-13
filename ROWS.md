# The three proposed rows

v0.2 note: this file's three verbatim quotations are unchanged. What
changed in v0.2 is the mapping commentary: the baseline now implements
the adopted draft's requirements (CMN-10, CMN-12, B1-7, B1-8, B2-1 to
B2-4 — quoted in EXPECTED.md), so several mappings that v0.1 credited
to these rows alone are now credited correctly.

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
generation. The BASELINE carries no such reference — which is why, in
F3b, the baseline cannot tell a replacement grant from the grant the
request relied on.

Mapped scenarios: **F3b** (the scenario where CMN-13 changes the action
outcome), **F2** (where it is the precondition for the `stale` signal,
although the baseline blocks F2 anyway by checking current limits).

## CMN-14 — verification status

> "Where a participant verifies an authorization, the protocol is required to support distinguishing, in the verification status it signals, at least: an explicit denial; stale authorization evidence; and a verification that is unavailable or could not be completed (compare CMN-12 and B1-8). None of these statuses itself establishes that an authorization is currently valid."

In this demo: `verify()` returns one of `denied`, `stale`, `unavailable`
(or `current`, the remaining case).

Note, as the row's own text says ("compare CMN-12 and B1-8"): the
distinction between a failed check and a check that could not be
completed is already required by the adopted draft (CMN-12, B1-8), and
the corrected BASELINE signals it as `check_failed` vs
`check_incomplete`. CMN-14's addition is the named verification-status
set in the dialog signal — including `stale`, for which the baseline
has no equivalent.

Mapped scenarios: **F3b** (`stale` changes the outcome), **F2**
(`stale` adds signal precision only), **F4** (`denied`), **F5**
(`unavailable`).

## B2-5 — checkpoint response correlation and decision source

> "The protocol is required to support correlating an authorization checkpoint response with the request it answers, identifying the authenticated participant that returned the response, and carrying or referencing the source of the decision, so that a decision relayed from the invoker can be distinguished from the responding participant's own policy decision, where that distinction is needed."

In this demo: the WITH-ROWS checkpoint response metadata carries
`checkpoint_request_id` (correlation), `responder_id` (the responding
participant) and `decision_source`.

Mapped scenarios: **C1** (decision source: a decision relayed from the
invoker distinguished from the responder's own policy — the scenario
where B2-5 changes the action outcome), **C2** (correlation: a response
replayed against a different request is also rejected in WITH-ROWS by
correlation — but the baseline rejects the same replay without B2-5,
because B2-3/B2-4 already bind a checkpoint response to the specific
operation it answers).
