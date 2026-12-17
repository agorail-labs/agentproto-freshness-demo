# Experimental semantics under evaluation

These semantics are Kayode Elekula's proposal, as stated on the
AgentProto mailing list (14–17 December 2026), expressed as executable
expectations. They are **proposed**, not published specification
requirements. The architecture draft today specifies Dialog-level
correlation; §6.1.2 lists relationship types as under discussion, §6.4
provides the Task relationship model, and §8.8 covers assertion
propagation. What Kayode proposes, and what remains an experimental
assumption here, is stated at the end.

## Assertions

A relationship assertion is typed and directional: `retry-of` or
`independent-of`, from a subsequent Task reference (subject) to an
original operation reference (object), direction `task-to-operation`.
Each assertion identifies its authorized application source and scope
and is integrity-protected. Assertions establish correlation only — not
authorization, and not access to the original operation's outcome,
which remains separately authorized.

## Findings

The evaluator reports four distinct findings:

1. Original operation identified.
2. Original outcome recovered (requires the outcome to be available
   *and* retrieval to be authorized).
3. Subsequent task authorized.
4. Relationship: `retry-of`, `independent-of`, or `unknown`.

No finding implies another. In particular, a verified relationship
does not recover the outcome (B1-NC09, B1-NC10), and a recovered
outcome with an authorized task does not establish a relationship
(B1-R07).

## When the relationship is Unknown

Absent, unverifiable or conflicting assertions leave the relationship
Unknown. Internally the evaluator distinguishes *invalid* evidence
(integrity failure, wrong references, reversed direction, unauthorized
source, out-of-scope, retracted) from *insufficient* evidence (absent,
expired, undisclosed, unresolvable at the receiver); both yield
Unknown, with different reason codes. Absence of a `retry-of`
assertion is never evidence of independence. Duplicate equivalent
assertions from one source do not conflict; two valid assertions of
different types do. The operation reference must remain resolvable
across authorized Dialog replacement; where the association is lost,
the relationship is Unknown (B1-R09). Unknown is a resolution state at
the receiving participant, not a third assertion type, and not an
instruction to do anything.

## Experimental assumptions needing Kayode's confirmation

- Expired, undisclosed and unresolvable assertions yield Unknown
  (rather than a distinct stale state).
- Duplicate equivalent assertions are equivalent, not conflicting.
- A retraction by the asserting source supersedes its assertion.
- HMAC-SHA256 over a canonical JSON form is this module's stand-in for
  integrity protection; no wire encoding is proposed.
