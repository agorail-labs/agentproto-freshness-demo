# Design freeze — B1 relationship verification experiment

Frozen: 2026-12-17T06:05:16Z (recorded before any evaluator code was written;
this file and EXPECTED_RESULTS.md are committed before the implementation).

## Purpose

An executable, experimental evaluation of Kayode Elekula's proposed
AgentProto operation-level relationship semantics: typed, directional
Task-level relationship assertions (`retry-of`, `independent-of`) carried as
DMS Correlation Metadata, building on the Task relationship model in §6.4 of
the context-management architecture draft and assertion propagation in §8.8,
aligned with the relationship taxonomy under discussion in §6.1.2.

This module is an experimental model. It invents no mandatory AgentProto
wire format. The freshness demo previously lacked any DMS/Task-correlation
model; this module is that model, clearly isolated in `b1-relationship/`.

## Scenario held constant (Ise's hotel-booking handoff)

- Original operation: one hotel room booked by the original participant;
  its outcome (booking confirmed) is recoverable in the base case.
- A subsequent, authorized task is presented to a successor participant
  after a handoff.
- Dialog history, participant identities and authorization context are
  held constant across the primary matched cases.
- Only the relationship evidence varies.

## Four findings, kept distinct

The evaluator reports four separate findings and never merges them:

1. `original_operation_identified` — an operation record with a
   namespaced reference is present.
2. `original_outcome_recovered` — the outcome is present, available, and
   the evaluator's principal is authorized to retrieve it.
3. `subsequent_task_authorized` — an authorization record for the
   subsequent task is present and in force.
4. `relationship` — `retry-of`, `independent-of`, or `unknown`.

The evaluator never decides whether the application should execute,
suppress, resend or compensate an operation (Tiru's scope clarification:
retry decisions are application logic).

## Trust and evidence model (assumptions frozen in advance)

- References are namespaced: `{namespace, local_id}`. Equality is on the
  full pair; a shared `local_id` in a different namespace is a collision,
  not a match. A shared identifier alone establishes no relationship.
- A relationship assertion is a record: type (`retry-of` /
  `independent-of`), subject (subsequent Task reference), object
  (original operation reference), direction (`task-to-operation`),
  source, scope (application context), issue/expiry times, disclosure
  flag, resolvability at the receiver, and an HMAC-SHA256 integrity value
  over its canonical form, keyed by the source's demo key.
- The evaluator is configured with authorized sources: for each source,
  its demo key and the scopes it may assert for. An assertion is
  *valid evidence* only if: integrity verifies; the source is authorized
  for the asserted scope; it is unexpired at evaluation time; it is
  disclosed to the receiver; it is resolvable at the receiver; it has
  not been retracted by its own source; its subject and object match
  the case's subsequent Task and original operation references exactly;
  and its direction is `task-to-operation`.
- Findings distinguish, internally, *invalid* evidence (integrity
  failure, wrong references, reversed direction, unauthorized source,
  out-of-scope, retracted) from *insufficient* evidence (absent,
  expired, undisclosed, unresolvable). Both can yield `unknown`, with
  different reason codes.
- Duplicate equivalent assertions (same type, source, subject, object)
  do not conflict. Two valid assertions of different types are a
  conflict and yield `unknown`.
- Participant replacement: an assertion survives replacement only if it
  is carried over and remains resolvable at the receiver; a lost
  association yields `unknown`.
- Canonical representation for byte-identity claims: JSON with sorted
  keys, no insignificant whitespace (`json.dumps(obj, sort_keys=True,
  separators=(",", ":"))`, UTF-8).

## Evidence-removal experiment (the primary result sought)

Two histories, one with an intended retry relationship and one with an
intended independent relationship, are constructed over an identical
base. Removing the relationship assertions from both must produce
byte-identical verifier-visible evidence, `unknown` in both, with the
outcome and authorization findings unchanged; restoring the assertions
must distinguish the histories. An absent `retry-of` assertion never
establishes `independent-of`.

## Deliberately inadequate baseline

A baseline evaluator that infers the relationship from a shared dialog /
local identifier (retry-of if shared, independent-of otherwise) is
included so the test suite can demonstrate it failing matched cases.

## Expectations needing Kayode's confirmation

- That `unknown` is the right finding for expired, undisclosed and
  unresolvable assertions (rather than a distinct stale state).
- That duplicate equivalent assertions from one source are equivalent,
  not conflicting.
- That a retraction by the asserting source supersedes its assertion.
These are experimental assumptions of this module, not published
specification requirements.
