"""Deterministic fixture builder for the B1 relationship experiment.

Builds verifier-visible case inputs (fixtures/<case>.json) and a separate
ground-truth file (ground_truth.json) that the evaluator never reads.
Run:  python3 src/build_fixtures.py
Deterministic: fixed identifiers, times and demo keys only.
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from evaluator import sign_assertion, sign_retraction  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURES_DIR = os.path.join(HERE, "..", "fixtures")

APP_SOURCE = "app:hotel-booking-service"
SECOND_SOURCE = "app:hotel-booking-service-peer"
UNAUTHORIZED_SOURCE = "app:unrelated-service"
DEMO_KEYS = {
    APP_SOURCE: "demo-key-hotel-booking-service",
    SECOND_SOURCE: "demo-key-hotel-booking-service-peer",
    UNAUTHORIZED_SOURCE: "demo-key-unrelated-service",
}
AUTHORIZED_SOURCES = {
    APP_SOURCE: {"key": DEMO_KEYS[APP_SOURCE], "scopes": ["hotel-booking"]},
    SECOND_SOURCE: {"key": DEMO_KEYS[SECOND_SOURCE], "scopes": ["hotel-booking"]},
}

OP_REF = {"namespace": "hotel.example/operations", "local_id": "book-room-001"}
TASK_REF = {"namespace": "hotel.example/tasks", "local_id": "task-002"}
EVAL_TIME = "2026-12-17T00:00:00Z"
_counter = [0]


def base_input():
    """The held-constant base: Ise's hotel-booking handoff.

    Note the shared dialog_local_id across the operation and the
    subsequent task: a shared identifier alone establishes nothing.
    """
    return {
        "application_context": "hotel-booking",
        "dialog_local_id": "dialog-77",
        "original_operation": {
            "ref": dict(OP_REF),
            "dialog_local_id": "dialog-77",
            "outcome": {"status": "confirmed", "available": True,
                        "detail": "one hotel room booked"},
        },
        "outcome_retrieval_authorized": True,
        "subsequent_task": {
            "ref": dict(TASK_REF),
            "dialog_local_id": "dialog-77",
            "description": "subsequent task presented to the successor after handoff",
        },
        "authorization": {"authorized": True, "in_force": True},
        "assertions": [],
        "retractions": [],
    }


def assertion(type_, **overrides):
    _counter[0] += 1
    a = {
        "assertion_id": f"asrt-{_counter[0]:03d}",
        "type": type_,
        "subject": dict(TASK_REF),
        "object": dict(OP_REF),
        "direction": "task-to-operation",
        "source": APP_SOURCE,
        "scope": "hotel-booking",
        "issued_at": "2026-12-16T00:00:00Z",
        "expires_at": "2027-01-16T00:00:00Z",
        "disclosed": True,
        "resolvable_at_receiver": True,
    }
    a.update(overrides)
    a["integrity"] = sign_assertion(a, DEMO_KEYS[a["source"]])
    return a


def resign(a):
    a = {k: v for k, v in a.items() if k != "integrity"}
    a["integrity"] = sign_assertion(a, DEMO_KEYS[a["source"]])
    return a


def retraction(assertion, **overrides):
    """An authenticated, integrity-protected retraction (DESIGN-FREEZE-2)."""
    r = {
        "source": assertion["source"],
        "assertion_id": assertion["assertion_id"],
        "target_source": assertion["source"],
        "issued_at": "2026-12-16T12:00:00Z",
    }
    r.update(overrides)
    r["integrity"] = sign_retraction(
        {k: v for k, v in r.items() if k != "integrity"}, DEMO_KEYS[r["source"]])
    return r


def build_cases():
    cases = {}   # case_id -> verifier-visible input
    truth = {}   # case_id -> intended relationship + note

    def add(case_id, inp, intended, note):
        cases[case_id] = inp
        truth[case_id] = {"intended_relationship": intended, "note": note}

    c = base_input(); c["assertions"] = [assertion("retry-of")]
    add("B1-R01", c, "retry-of", "valid authorized retry assertion (positive control)")

    c = base_input(); c["assertions"] = [assertion("independent-of")]
    add("B1-R02", c, "independent-of", "valid authorized independence assertion (positive control)")

    c = base_input()
    add("B1-R03", c, "unknown", "missing relationship assertion")

    c = base_input(); c["assertions"] = [
        assertion("retry-of"),
        assertion("independent-of", source=SECOND_SOURCE),
    ]
    add("B1-R04", c, "unknown", "conflicting equally authoritative assertions")

    c = base_input(); c["assertions"] = [assertion("retry-of", source=UNAUTHORIZED_SOURCE)]
    add("B1-R05", c, "unknown", "unauthorized assertion source")

    c = base_input(); c["assertions"] = [assertion("retry-of", expires_at="2026-12-16T23:59:59Z")]
    add("B1-R06", c, "unknown", "expired assertion")

    c = base_input()  # outcome recovered, no relationship evidence at all
    add("B1-R07", c, "unknown", "recovered outcome without relationship evidence")

    c = base_input(); c["assertions"] = [assertion("retry-of")]
    c["participant_replacement"] = {"occurred": True, "association_preserved": True}
    add("B1-R08", c, "retry-of", "participant replacement, evidence preserved/authorized/resolvable")

    c = base_input(); c["assertions"] = [assertion("retry-of", resolvable_at_receiver=False)]
    c["participant_replacement"] = {"occurred": True, "association_preserved": False}
    add("B1-R09", c, "unknown", "participant replacement, association lost")

    c = base_input(); a = assertion("retry-of"); a["object"] = {"namespace": "hotel.example/operations", "local_id": "book-room-999"}; a = resign(a); c["assertions"] = [a]
    add("B1-NC01", c, "unknown", "wrong original operation reference")

    c = base_input(); a = assertion("retry-of"); a["subject"] = {"namespace": "hotel.example/tasks", "local_id": "task-999"}; a = resign(a); c["assertions"] = [a]
    add("B1-NC02", c, "unknown", "wrong subsequent task reference")

    c = base_input(); a = assertion("retry-of"); a["direction"] = "operation-to-task"; a["subject"] = dict(OP_REF); a["object"] = dict(TASK_REF); a = resign(a); c["assertions"] = [a]
    add("B1-NC03", c, "unknown", "reversed relationship direction")

    c = base_input(); a = assertion("retry-of"); a["object"] = {"namespace": "other.example/operations", "local_id": "book-room-001"}; a = resign(a); c["assertions"] = [a]
    add("B1-NC04", c, "unknown", "cross-domain local identifier collision")

    c = base_input(); a = assertion("retry-of"); a["integrity"] = "0" * 64; c["assertions"] = [a]
    add("B1-NC05", c, "unknown", "invalid integrity protection")

    c = base_input(); a = assertion("retry-of", scope="restaurant-booking"); c["assertions"] = [a]
    add("B1-NC06", c, "unknown", "assertion outside authorized scope")

    c = base_input(); c["assertions"] = [assertion("retry-of", disclosed=False)]
    add("B1-NC07", c, "unknown", "undisclosed relationship evidence")

    # NC08 corrected (Kayode/Ise): the duplicate gets a new assertion_id
    # AND is independently re-signed, so both assertions are valid.
    c = base_input(); a1 = assertion("retry-of"); a2 = dict(a1); a2["assertion_id"] = "asrt-dup"; a2 = resign(a2); c["assertions"] = [a1, a2]
    add("B1-NC08", c, "retry-of", "duplicate equivalent assertions, both valid, are not a conflict")

    c = base_input(); c["assertions"] = [assertion("retry-of")]; c["original_operation"]["outcome"]["available"] = False
    add("B1-NC09", c, "retry-of", "verified relationship, outcome unavailable")

    c = base_input(); c["assertions"] = [assertion("retry-of")]; c["outcome_retrieval_authorized"] = False
    add("B1-NC10", c, "retry-of", "verified relationship, no authorization to retrieve outcome")

    # NC11 corrected: the retraction is now authenticated and
    # integrity-protected, keyed by (source, assertion_id).
    c = base_input(); a = assertion("retry-of"); c["assertions"] = [a]
    c["retractions"] = [retraction(a)]
    add("B1-NC11", c, "unknown", "assertion retracted by its own source (authenticated retraction); opposite relationship not established")

    # NC12: the original malformed NC08 duplicate, preserved as a negative
    # control — new assertion_id, stale integrity value from the first.
    # (Built after the baseline cases so their fixture bytes are unchanged.)
    c = base_input(); a1 = assertion("retry-of"); a2 = dict(a1); a2["assertion_id"] = "asrt-dup"; c["assertions"] = [a1, a2]
    add("B1-NC12", c, "retry-of", "malformed duplicate (stale integrity): finding from the one valid assertion; invalid copy recorded")

    # Ise counterexample: A and B assert different relationships under the
    # SAME source-scoped assertion_id; only A retracts. B stays effective.
    for cid, order in (("B1-NC13", "AB"), ("B1-NC14", "BA")):
        aA = assertion("retry-of", assertion_id="shared-001", source=APP_SOURCE)
        aB = assertion("independent-of", assertion_id="shared-001", source=SECOND_SOURCE)
        c = base_input(); c["assertions"] = [aA, aB] if order == "AB" else [aB, aA]
        c["retractions"] = [retraction(aA)]
        add(cid, c, "independent-of", f"Ise counterexample order {order}: source-scoped retraction leaves B effective")

    c = base_input(); a = assertion("retry-of"); c["assertions"] = [a]
    c["retractions"] = [retraction(a, source=SECOND_SOURCE, target_source=APP_SOURCE)]
    add("B1-NC15", c, "retry-of", "retraction by a different source: not its own assertion, ineffective")

    c = base_input(); a = assertion("retry-of"); c["assertions"] = [a]
    r = retraction(a); r["issued_at"] = "2026-12-16T13:00:00Z"  # tampered after signing
    c["retractions"] = [r]
    add("B1-NC16", c, "retry-of", "tampered retraction: integrity no longer verifies, ineffective")

    c = base_input(); a = assertion("retry-of"); c["assertions"] = [a]
    ghost = dict(a); ghost["assertion_id"] = "asrt-does-not-exist"
    c["retractions"] = [retraction(ghost)]
    add("B1-NC17", c, "retry-of", "retraction naming a non-existent assertion: target not found, ineffective")

    c = base_input(); a = assertion("retry-of"); c["assertions"] = [a]
    c["retractions"] = [{"assertion_id": a["assertion_id"]}]  # no source: ambiguous
    add("B1-NC18", c, "retry-of", "ambiguous retraction (no source): ineffective")

    # --- Persistent holder / participant replacement (Kayode extension) ---
    def holder_case(assertions, **holder_over):
        c = base_input()
        h = {
            "holder_id": "holder:persistent-store",
            "operation_ref": dict(OP_REF),
            "preserves_operation_ref": True,
            "assertions": assertions,
            "successor_authorized": True,
            "successor_resolves": True,
        }
        h.update(holder_over)
        c["persistent_holder"] = h
        c["participant_replacement"] = {"occurred": True, "association_preserved": True}
        return c

    add("B1-R10", holder_case([assertion("retry-of")]), "retry-of",
        "persistent holder preserves op ref + assertion; authorized successor resolves")
    add("B1-R11", holder_case([assertion("retry-of")], successor_authorized=False), "unknown",
        "holder preserves both; successor not authorized to resolve holder evidence")
    c = holder_case([], preserves_operation_ref=True)
    c["original_operation"]["ref"] = None  # only the holder still carries the reference
    add("B1-R12", c, "unknown",
        "holder preserves operation reference only: op identified via holder, relationship not recovered")
    c = holder_case([assertion("retry-of")]); c["original_operation"]["outcome"]["available"] = False
    add("B1-R13", c, "retry-of",
        "holder preserves relationship evidence; outcome evidence insufficient")
    add("B1-R14", holder_case([assertion("retry-of", expires_at="2026-12-16T23:59:59Z")]), "unknown",
        "holder-preserved assertion expired; reason retained")
    add("B1-R15", holder_case([assertion("retry-of"),
                               assertion("independent-of", source=SECOND_SOURCE)]), "unknown",
        "holder preserves conflicting valid assertions")
    a = assertion("retry-of"); a["integrity"] = "0" * 64
    add("B1-R16", holder_case([a]), "unknown",
        "holder-preserved assertion integrity does not verify after transfer")

    # Evidence-removal histories: intended relationships differ, assertions removed.
    c = base_input()
    add("B1-ER1", c, "unknown", "intended retry, relationship assertions removed")
    c = base_input()
    add("B1-ER2", c, "unknown", "intended independent, relationship assertions removed")

    # --- Round 3 (DESIGN-FREEZE-3): retraction timing + reference access ---
    # Built after every earlier case so their fixture bytes are unchanged.
    # NC19 is Ise's exact observation: NC13 with the retraction re-signed
    # to an issued_at after the evaluation time. It is pending, so both
    # assertions remain effective and conflict.
    aA = assertion("retry-of", assertion_id="shared-001", source=APP_SOURCE)
    aB = assertion("independent-of", assertion_id="shared-001", source=SECOND_SOURCE)
    c = base_input(); c["assertions"] = [aA, aB]
    c["retractions"] = [retraction(aA, issued_at="2026-12-18T00:00:00Z")]
    add("B1-NC19", c, "unknown",
        "future-dated retraction pending: NC13 assertions still conflict")

    c = base_input(); a = assertion("retry-of"); c["assertions"] = [a]
    c["retractions"] = [retraction(a, issued_at="2026-12-18T00:00:00Z")]
    add("B1-NC20", c, "retry-of",
        "future-dated retraction pending: only assertion remains effective")

    c = base_input(); a = assertion("retry-of"); c["assertions"] = [a]
    c["retractions"] = [retraction(a, issued_at=EVAL_TIME)]
    add("B1-NC21", c, "unknown",
        "retraction issued exactly at evaluation time: effective, opposite not established")

    # R17 is Kayode's R12 case: the holder retains the only operation
    # reference, but the successor is not authorized to access it.
    c = holder_case([], successor_authorized=False)
    c["original_operation"]["ref"] = None  # only the holder carries the reference
    add("B1-R17", c, "unknown",
        "holder-only operation reference, successor not authorized: not identified to successor")
    c = holder_case([assertion("retry-of")], successor_authorized=False)
    c["original_operation"]["ref"] = None
    add("B1-R18", c, "unknown",
        "holder-only reference + assertion, successor not authorized: flag governs both")
    c = holder_case([assertion("retry-of")])
    c["original_operation"]["ref"] = None
    c["outcome_retrieval_authorized"] = False
    add("B1-R19", c, "retry-of",
        "holder reference + relationship authorized; outcome retrieval not authorized")
    c = holder_case([assertion("retry-of")], successor_resolves=False)
    c["original_operation"]["ref"] = None
    add("B1-R20", c, "unknown",
        "holder-only reference, successor authorized but cannot resolve holder evidence")

    # --- Round 4 (DESIGN-FREEZE-4): separate permissions; authorization,
    # availability, resolution and reachability as distinct conditions ---
    # Built after every earlier case so their fixture bytes are unchanged.
    # These cases use the separate permission fields only (no legacy
    # successor_authorized key); the holder is the only source of the
    # operation reference unless stated.
    def holder_case4(assertions, direct_assertions=None, **holder_over):
        c = base_input()
        h = {
            "holder_id": "holder:persistent-store",
            "operation_ref": dict(OP_REF),
            "preserves_operation_ref": True,
            "assertions": assertions,
            "successor_resolves": True,
        }
        h.update(holder_over)
        c["persistent_holder"] = h
        c["participant_replacement"] = {"occurred": True, "association_preserved": True}
        if direct_assertions is not None:
            c["assertions"] = direct_assertions
        return c

    c = holder_case4([assertion("retry-of")],
                     successor_reference_authorized=True,
                     successor_assertion_authorized=True)
    c["original_operation"]["ref"] = None
    add("B1-R21", c, "retry-of",
        "separate permissions both granted: reference and assertion disclosed")

    c = holder_case4([assertion("retry-of")],
                     successor_reference_authorized=True,
                     successor_assertion_authorized=False)
    c["original_operation"]["ref"] = None
    add("B1-R22", c, "unknown",
        "reference access granted, assertion access denied: O identified, relationship unknown")

    c = holder_case4([assertion("retry-of")],
                     successor_reference_authorized=False,
                     successor_assertion_authorized=True)
    c["original_operation"]["ref"] = None
    add("B1-NC22", c, "unknown",
        "assertion access granted but reference access denied: assertion not disclosed (it exposes the reference)")

    # The valid assertion here is direct; only the reference is
    # holder-sourced, previously recovered, and the holder is now
    # unreachable. Resolution is successor-local and still succeeds.
    c = holder_case4([], direct_assertions=[assertion("retry-of")],
                     holder_reachable=False,
                     reference_previously_recovered=True,
                     successor_reference_authorized=True,
                     successor_assertion_authorized=True)
    c["original_operation"]["ref"] = None
    add("B1-R23", c, "retry-of",
        "holder unreachable but reference previously recovered: still identified and resolvable")

    c = holder_case4([assertion("retry-of")],
                     holder_reachable=False,
                     successor_reference_authorized=True,
                     successor_assertion_authorized=True)
    c["original_operation"]["ref"] = None
    add("B1-NC23", c, "unknown",
        "holder unreachable, nothing previously recovered: reference unobtainable, holder assertions unobtainable")

    c = holder_case4([assertion("retry-of")],
                     reference_available=False,
                     successor_reference_authorized=True,
                     successor_assertion_authorized=True)
    c["original_operation"]["ref"] = None
    add("B1-NC24", c, "unknown",
        "authorized and resolvable but reference unavailable: not identified; unavailability recorded separately from resolution")

    # --- Round 5 (DESIGN-FREEZE-5): recovered evidence and holder
    # reachability; reliance permitted vs. status known through ---
    # Built after every earlier case so their fixture bytes are unchanged.
    # Base construction: the successor previously recovered both the
    # operation reference and the holder-carried assertion; the holder
    # is now unreachable. Reachability governs acquisition only.
    def holder_case5(assertion_list, **over):
        c = holder_case4(assertion_list,
                         holder_reachable=False,
                         reference_previously_recovered=True,
                         assertions_previously_recovered=True,
                         successor_reference_authorized=True,
                         successor_assertion_authorized=True)
        c["original_operation"]["ref"] = None
        for k, v in over.items():
            if k in ("reliance_policy", "assertion_status_evidence"):
                c[k] = v
            else:
                c["persistent_holder"][k] = v
        return c

    add("B1-R24", holder_case5([assertion("retry-of")]), "retry-of",
        "previously recovered assertion, holder now unreachable: still usable (reachability governs acquisition, not validity of recovered evidence)")

    # The matched pair (Ise): byte-identical verifier-visible inputs,
    # different hidden histories. The assertion object is built once and
    # deep-copied so the two fixtures are identical in every byte.
    import copy as _copy
    _pair_assertion = assertion("retry-of")
    _pair_status = {"last_retrieved_at": "2026-12-16T18:00:00Z",
                    "authoritative_through": None}
    c = holder_case5([_copy.deepcopy(_pair_assertion)],
                     reliance_policy="permit",
                     assertion_status_evidence=dict(_pair_status))
    add("B1-R25", c, "retry-of",
        "matched pair, history A: recovered assertion remains in force; finding records no-known-retraction, not confirmation")
    c = holder_case5([_copy.deepcopy(_pair_assertion)],
                     reliance_policy="permit",
                     assertion_status_evidence=dict(_pair_status))
    add("B1-NC25", c, "retry-of",
        "matched pair, history B: issuer retracted the assertion after recovery and the successor never learns of it; identical evidence, policy and evaluation time must produce findings identical to B1-R25")

    c = holder_case5([assertion("retry-of")],
                     reliance_policy="require-confirmed-status",
                     assertion_status_evidence={
                         "authoritative_through": EVAL_TIME,
                         "last_retrieved_at": "2026-12-16T18:00:00Z"})
    add("B1-R26", c, "retry-of",
        "authoritative status evidence covers the period through the evaluation time: confirmed not retracted; reliance permitted under a require-confirmed-status policy")

    a = assertion("retry-of")
    c = holder_case5([a], reliance_policy="permit")
    c["retractions"] = [retraction(a)]
    add("B1-R27", c, "unknown",
        "known authenticated effective retraction of a previously recovered assertion: recovery is not immunity; no reliance on a retracted assertion")

    c = holder_case5([assertion("retry-of")],
                     reliance_policy="permit",
                     assertion_status_evidence={
                         "authoritative_through": "2026-12-16T00:00:00Z",
                         "last_retrieved_at": EVAL_TIME})
    add("B1-R28", c, "retry-of",
        "retrieval at the evaluation time does not extend status coverage beyond the authoritative through-time; reliance permitted by policy without confirmed status")

    # NC26: the reference is direct, so identification and outcome
    # recovery succeed; only the (non-recovered) holder-carried
    # assertion is unobtainable from the unreachable holder.
    c = holder_case4([assertion("retry-of")],
                     holder_reachable=False,
                     successor_reference_authorized=True,
                     successor_assertion_authorized=True)
    add("B1-NC26", c, "unknown",
        "assertion not previously recovered and holder unreachable: acquisition still gated, isolated from the direct reference path")

    add("B1-NC27", holder_case5([assertion("retry-of", expires_at="2026-12-16T23:59:59Z")]),
        "unknown",
        "previously recovered assertion expired: recovery does not excuse the assertion's own expiry check")

    a = assertion("retry-of"); a["integrity"] = "0" * 64
    add("B1-NC28", holder_case5([a]), "unknown",
        "previously recovered assertion integrity does not verify: recovery does not excuse the assertion's own integrity check")

    c = holder_case5([assertion("retry-of")],
                     reliance_policy="require-confirmed-status",
                     assertion_status_evidence={
                         "authoritative_through": "2026-12-16T00:00:00Z",
                         "last_retrieved_at": EVAL_TIME})
    add("B1-NC29", c, "retry-of",
        "B1-R28's evidence under a require-confirmed-status policy: relationship finding unchanged, reliance refused — reliance is a separate recorded result")

    c = holder_case5([assertion("retry-of")],
                     reference_previously_recovered=False,
                     assertions_previously_recovered=False,
                     reliance_policy="require-confirmed-status",
                     assertion_status_evidence={
                         "authoritative_through": None,
                         "last_retrieved_at": EVAL_TIME})
    add("B1-NC30", c, "unknown",
        "unreachable holder, nothing previously recovered: nothing obtainable, nothing to characterize; retrieval alone establishes no status coverage")

    return cases, truth


def main():
    os.makedirs(FIXTURES_DIR, exist_ok=True)
    cases, truth = build_cases()
    for case_id, inp in sorted(cases.items()):
        with open(os.path.join(FIXTURES_DIR, f"{case_id}.json"), "w") as f:
            json.dump(inp, f, indent=2, sort_keys=True)
            f.write("\n")
    with open(os.path.join(HERE, "..", "ground_truth.json"), "w") as f:
        json.dump(truth, f, indent=2, sort_keys=True)
        f.write("\n")
    with open(os.path.join(HERE, "..", "authorized_sources.json"), "w") as f:
        json.dump(AUTHORIZED_SOURCES, f, indent=2, sort_keys=True)
        f.write("\n")
    print(f"built {len(cases)} cases")


if __name__ == "__main__":
    main()
