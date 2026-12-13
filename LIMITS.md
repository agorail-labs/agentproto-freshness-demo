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
- **Detection is not prevention.** Even in WITH-ROWS mode, F2 and F3 are
  detected at the acting agent, at decision time. A change that happens
  after the acting agent's check is outside what any of the three rows,
  as worded, makes detectable.
