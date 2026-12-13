# Limits

What this demo does **not** show, and must not be read as showing:

- **The authority is simulated.** It is an in-process state holder with a
  counter. There is no real authorization system, no credential, no
  signature, no network. Nothing here is deployable.
- **A matching generation does not prove validity.** In WITH-ROWS mode,
  in this simulated authority, a generation match indicates no counter change since the reference was recorded; it does not independently establish current authorization or authenticity. It says nothing about whether the
  authorization itself is genuine, was granted by someone entitled to
  grant it, or applies to this action. As CMN-14 itself states, none of
  the verification statuses establishes that an authorization is
  currently valid. Responder and decision-source fields are asserted simulation values, not independently authenticated identities or proof of an invoker decision. No end-to-end authentication, replay-protected transport, real payment or atomic check-and-act guarantee is exercised.
- **No authorization mechanism is defined.** Consistent with the rows
  themselves, this demo defines no authorization, freshness, revocation
  or audit mechanism. It shows only what a dialog layer gains or loses
  depending on what it carries: a state reference, a distinguished
  verification status, and checkpoint correlation/source.
- **The messages are not a protocol.** They are a plain stand-in for a
  dialog, labelled as such in every message. They are not A2A or any
  other protocol, and no wire format is proposed.
- **Blocking on `stale` is a demo policy, not a requirement.** The rows
  require the distinction to be *carried*, not any particular reaction
  to it. This demo's acting agent blocks on stale evidence rather than
  silently re-basing the request, because silently re-basing would hide
  exactly the event the rows make visible. A real system could instead
  re-verify and proceed — visibly, as a new decision.
- **Synthetic data only.** Amounts, limits and participant names are
  invented for the demo. No real authorization, account or person is
  represented.
- **Detection is not prevention.** Even in WITH-ROWS mode, F2 and F3b are
  detected at the acting agent, at decision time. A change that happens
  after the acting agent's check is outside what any of the three rows,
  as worded, makes detectable.
- **The baseline is a selected-behaviour model, not a conformance implementation.** It models relevant scope checks, revocation notification, the failed/incomplete distinction and operation binding. CMN-12 concerns dialog changes and B1-7/B1-8 concern resumption; the general authorization check is modeled under §5. The original F3b and C1 action differences depend on the model's authorization and decision-source assumptions. A baseline using other authenticated evidence, retaining revoked-grant identity, or refusing when invoker provenance is unknown can also block. The proposed rows do not prescribe enforcement policy; their contribution here is explicit metadata and status.
- **No complete B1-7 resumption check is exercised.** The simulation checks authorization state before acting; it does not implement dialog resumption, participant authentication, dialog-context currency or termination checks. B1-7/B1-8 are relevant analogues only where resumption is actually modeled.
- **Notification timing in F3a/F3b is modelled, not measured.** CMN-10
  notification is delivered synchronously in-process. F3a and F3b are
  the two orderings that matter for the claim (notice before the
  request arrives; revocation and re-grant both while the request is
  in flight). A deployment where a revocation notice itself is delayed
  past the acting agent's check is a third ordering; in that ordering
  a current-grant-only check could pass in F3b's end state, but a check of the specific authorization relied on, or a conservative revocation policy, may still prevent proceeding. No notification latency or real authority behavior is measured.
