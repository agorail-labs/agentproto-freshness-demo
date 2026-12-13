# Limits

What this demo does **not** show, and must not be read as showing:

- **The authority is simulated.** It is an in-process state holder with a
  counter. There is no real authorization system, no credential, no
  signature, no network. Nothing here is deployable.
- **A matching generation does not prove validity.** In WITH-ROWS mode a
  generation match only shows that the authority's state has not changed
  since the request was issued. It says nothing about whether the
  authorization itself is genuine, was granted by someone entitled to
  grant it, or applies to this action. As CMN-14 itself states, none of
  the verification statuses establishes that an authorization is
  currently valid.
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
- **The baseline is the adopted draft, not a strawman (v0.2).** The
  BASELINE mode implements what draft-ietf-agentproto-usecases-
  requirements-01 already requires: revocation notification along the
  chain (CMN-10), verification at acting time with a failed/incomplete
  distinction (CMN-12, B1-8), a not-revoked check on resumption (B1-7),
  checkpoint responses bound to the specific operation they answer
  (B2-1 to B2-4), and verification against the authorization in force
  including its current limits. Nothing in this demo should be read as
  claiming the adopted draft lacks any of those — v0.1's baseline
  understated them, and v0.2 corrects that. The demo's claims for the
  proposed rows are confined to the two scenarios where they change
  the outcome (F3b, C1) and to signal precision elsewhere (notably
  `stale` in F2).
- **Only limb (3) of B1-7 is exercised.** The demo checks, on a
  request's arrival after an interruption in its travel, that the
  authorization has not been revoked. It does not model verifying the
  resuming party's identity (limb 1) or the dialog context's currency
  (limb 2).
- **Notification timing in F3a/F3b is modelled, not measured.** CMN-10
  notification is delivered synchronously in-process. F3a and F3b are
  the two orderings that matter for the claim (notice before the
  request arrives; revocation and re-grant both while the request is
  in flight). A deployment where a revocation notice itself is delayed
  past the acting agent's check is a third ordering; in that ordering
  the baseline's time-of-use check is the only protection, and it
  passes in F3b's end state for the reason stated in EXPECTED.md.
