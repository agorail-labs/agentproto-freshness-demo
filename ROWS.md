# The three proposed rows

v0.2 note: this file's three verbatim quotations are unchanged. What
changed in v0.2 is the mapping commentary: the baseline now models selected relevant behaviours from the adopted draft (CMN-10, CMN-12, B1-7, B1-8, B2-1 to
B2-4 — quoted in EXPECTED.md), so several mappings that v0.1 credited
to these rows alone are now credited correctly.

v0.3 note: the quotations are still unchanged. The commentary was
corrected again after review: the original F3b and C1 action
differences are limited-model results, and the v0.3 conservative and
positive controls (F3b-cons, F3b-reauth, C1-cons, C1-pos) show both
modes blocking or proceeding together when the same policy is
enforced in the baseline.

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
generation. The BASELINE carries no such reference in dialog metadata:
this current-state-only model does not carry the relied-on generation; other authorization mechanisms or retained state can still distinguish the grants (and the v0.3 conservative F3b baseline does exactly that, through the grant-specific revocation notice).

Mapped scenarios: **F3b** (the scenario where the reference exposes a generation mismatch and the demo's policy changes the recorded action outcome), **F3b-cons** (where the reference reports the mismatch while a conservative baseline blocks on the same facts), **F2** (where it is the precondition for the `stale` signal,
although the baseline blocks F2 anyway by checking current limits).

## CMN-14 — verification status

> "Where a participant verifies an authorization, the protocol is required to support distinguishing, in the verification status it signals, at least: an explicit denial; stale authorization evidence; and a verification that is unavailable or could not be completed (compare CMN-12 and B1-8). None of these statuses itself establishes that an authorization is currently valid."

In this demo: `verify()` returns one of `denied`, `stale`, `unavailable`
(or `current`, the remaining case).

Note, as the row's own text says ("compare CMN-12 and B1-8"): the
distinction between a failed check and a check that could not be
completed is already required by the adopted draft (CMN-12, B1-8), and
the corrected BASELINE signals it as `check_failed` vs
`check_incomplete`. CMN-14 proposes interoperable distinctions among denial, stale evidence and unavailable/incomplete verification. It does not prescribe these exact enum names or rule out equivalent signals in existing systems.

Mapped scenarios: **F3b** (the simulated stale-evidence policy changes the recorded outcome), **F3b-cons** (the mismatch is reported while both modes block), **F2**
(`stale` adds signal precision only), **F4** (`denied`), **F5**
(`unavailable`).

## B2-5 — checkpoint response correlation and decision source

> "The protocol is required to support correlating an authorization checkpoint response with the request it answers, identifying the authenticated participant that returned the response, and carrying or referencing the source of the decision, so that a decision relayed from the invoker can be distinguished from the responding participant's own policy decision, where that distinction is needed."

In this demo: the WITH-ROWS checkpoint response metadata carries
`checkpoint_request_id` (correlation), `responder_id` (the responding
participant) and `decision_source`.

Mapped scenarios: **C1** (decision source: a decision relayed from the
invoker distinguished from the responder's own policy — the scenario illustrating the proposed source attribution; the recorded action difference depends on the demo's policy and absent baseline source evidence), **C1-cons** (WITH-ROWS identifies the decision as a policy decision while a conservative baseline blocks on the unestablished source), **C1-pos** (a verified invoker decision proceeds in both modes), **C2** (correlation: a response
replayed against a different request is also rejected in WITH-ROWS by
correlation — but the baseline rejects the same replay without B2-5,
because B2-3/B2-4 already bind a checkpoint response to the specific
operation it answers).

The example identifiers are asserted values in an in-process simulation; no authentication or proof of source is performed. B2-5 does not require an invoker decision for all checkpoints.
