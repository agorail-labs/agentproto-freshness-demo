# Design freeze 4 — separate permissions; authorization, availability,
# resolution and holder reachability as distinct conditions

Frozen 2026-12-18, before any evaluator change for this round. Baseline
under correction: commit 0e0f76eba18902460b5c67a129b2b0932b1aa2d8
(43 cases, frozen in DESIGN-FREEZE.md / EXPECTED_RESULTS.md,
DESIGN-FREEZE-2.md / EXPECTED_RESULTS-2.md and DESIGN-FREEZE-3.md /
EXPECTED_RESULTS-3.md, which are preserved unchanged).

Source feedback, verified against the Gmail originals:

- Ise (Shuichi Kumon), 2026-12-18 13:50 UTC (Gmail 1a2896b17d7d2b51,
  AI-assisted, as he states): at 0e0f76e an AI assistant reproduced
  all 43 expected findings and the 65 b1-relationship tests passed;
  both earlier probes now give the intended results. Two observations:
  (1) reading a full assertion reveals the operation reference in its
  object, so denying the reference while allowing assertions may not
  be a meaningful combination, while allowing reference access and
  withholding assertions could give the R12 finding shape (O
  identified, relationship Unknown); (2) `successor_resolves` makes
  sense if it establishes which operation the reference uniquely
  denotes within scope; if resolution instead meant reaching a
  service, reachability should be recorded separately. Outcome
  retrieval still requires its own authorization.
- Kayode Elekula, 2026-12-18 14:04 UTC (Gmail 1a28977eec16733b) and
  2026-12-18 14:11 UTC (Gmail 1a2897ef9cd9d190), confirming the
  intended semantics quoted in EXPECTED_RESULTS-4.md. The second
  message refines the first and governs where they differ.

## Frozen model changes

### Separate permissions (Kayode point 1; Ise observation 1)

- Operation-reference access and relationship-assertion access are
  **separate permissions, evaluated independently**. The holder record
  gains two optional inputs:
  - `successor_reference_authorized` — permission to obtain/disclose
    the operation reference;
  - `successor_assertion_authorized` — permission to obtain/disclose
    holder-carried relationship assertions.
- **Compatibility rule (no earlier finding changes):** when a separate
  permission is absent, the legacy `successor_authorized` flag
  supplies it — the single flag governed both disclosures in rounds
  2–3, so deriving both permissions from it preserves every earlier
  case byte-for-byte and finding-for-finding. When a separate
  permission is present, it governs its own disclosure.
- Because a relationship assertion names the operation by its
  reference (the assertion's object), **disclosing an assertion
  discloses the reference**. Assertion disclosure therefore requires
  *both* permissions: if reference access is denied, a holder-carried
  assertion is not disclosed to the successor even when assertion
  access is granted (insufficient evidence, reason
  `successor-reference-access-denied`). The assertion's own permission
  is checked first, so when both are denied the reported reason
  remains `successor-not-authorized`, as in rounds 2–3.
- The three permission cases (Kayode):
  - reference denied → neither the reference nor an assertion
    exposing it is disclosed;
  - reference granted, assertion denied → O may be identified (if the
    successor obtains and resolves the reference), relationship
    Unknown;
  - both granted → reference and assertion may be disclosed, subject
    to the assertion's own validation (source, integrity, authority,
    scope, validity).
- Outcome retrieval remains a separate authorization
  (`outcome_retrieval_authorized`), evaluated against the
  authorization context under which O was executed. Reference access
  does not authorize it; assertion access does not authorize it.

### Four distinct successor conditions (Kayode point 2; Ise obs. 2)

For holder-sourced evidence the evaluator now distinguishes, as
inputs and as recorded findings:

- **Authorization** — whether the successor is permitted to obtain
  the reference (and, separately, the assertions), above.
- **Reference availability** — whether the reference is available to
  the successor. New optional holder input `reference_available`
  (default true when the holder preserves the reference). Failing to
  *resolve* a reference does not by itself establish that it is
  unavailable; the two are recorded independently.
- **Reference resolution** — `successor_resolves` is **redefined** to
  Kayode's formulation: whether the successor can determine which
  specific original operation O the reference denotes, uniquely and
  within the successor's authorized scope. It is *not* a test of
  whether the successor can reach the persistent holder or an
  outcome-retrieval service. (Round 3 applied the same gate under a
  looser description; the gate's position and its reason string
  `successor-cannot-resolve` are unchanged, so no earlier finding
  value changes — only the documented meaning is narrowed to
  Kayode's.)
- **Holder reachability** — whether the persistent holder can
  currently be contacted. New optional holder input
  `holder_reachable` (default true). Reachability is distinct from
  resolution: a holder may be unreachable while a previously
  recovered reference remains resolvable.

Holder-only reference path (successor perspective), in order:

1. Reference permission denied → not disclosed; reason
   `holder-reference-access-denied-successor-not-authorized`
   (unchanged from round 3).
2. Not obtainable now — holder unreachable and the reference was not
   previously recovered (new optional input
   `reference_previously_recovered`, default false) → reason
   `holder-reference-unavailable-holder-unreachable`; or
   `reference_available` is false → reason
   `holder-reference-unavailable`. A previously recovered reference
   *is* available to the successor: reachability and the
   availability flag no longer block it, and it remains resolvable
   locally (reason `holder-reference-previously-recovered`).
3. Resolution fails (`successor_resolves` not true) → reason
   `holder-reference-unresolvable-successor-cannot-resolve`
   (unchanged).
4. Otherwise the reference is disclosed; reason
   `holder-reference-authorized` (or
   `holder-reference-previously-recovered` under step 2's recovery).

`original_operation_identified` continues to reflect what the
successor can establish, not what the holder retains internally;
`holder_retains_operation_reference` is unchanged.

Holder-carried assertion gate, in order (each failure is
insufficient evidence, never invalid evidence):

1. assertion permission denied → `successor-not-authorized`
   (unchanged);
2. reference permission denied → `successor-reference-access-denied`
   (new; disclosure of the assertion would disclose the reference);
3. holder unreachable → `holder-unreachable` (new; holder-carried
   assertions cannot be obtained from an unreachable holder — the
   previously-recovered exception is modeled for the reference only,
   as in Kayode's text);
4. resolution fails → `successor-cannot-resolve` (unchanged);
5. the operation reference was not established for the successor
   (availability failure under step 2 above) →
   `operation-reference-not-established` (new; the assertion's object
   cannot be tied to an operation the successor could obtain).

A directly available reference and direct (non-holder) assertions are
not gated by the successor permissions, as in rounds 2–3 (R11
unchanged); direct assertions carry their own `disclosed` flag.

### New finding field

`successor_conditions`: for cases with a persistent holder, a record
of the distinct conditions as evaluated — `reference_authorized`,
`assertion_authorized` (after the compatibility rule),
`reference_available` (the availability input), `reference_resolved`
(the `successor_resolves` input), `holder_reachable` — each true or
false; all null when no persistent holder is present. Following the
round-2/3 precedent, this is the only finding-shape change; every
pre-existing finding value on the 43 earlier cases is expected to be
identical.

### Preservation

All 43 existing cases, fixtures and expected relationships are
unchanged, and every pre-existing finding value on them is expected
to be byte-identical. No protocol values are introduced: the new
inputs are experiment-local evidence conditions, as the earlier
holder fields were.

## New cases (see EXPECTED_RESULTS-4.md)

B1-R21 (both separate permissions granted), B1-R22 (reference
granted, assertion denied: O identified, relationship Unknown),
B1-NC22 (assertion granted, reference denied: assertion not
disclosed), B1-R23 (holder unreachable, reference previously
recovered: still identified and resolvable), B1-NC23 (holder
unreachable, nothing previously recovered), B1-NC24 (authorized and
resolvable but reference unavailable).
