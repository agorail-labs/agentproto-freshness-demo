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
from evaluator import sign_assertion  # noqa: E402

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

    c = base_input(); a1 = assertion("retry-of"); a2 = dict(a1); a2["assertion_id"] = "asrt-dup"; c["assertions"] = [a1, a2]
    add("B1-NC08", c, "retry-of", "duplicate equivalent assertions are not a conflict")

    c = base_input(); c["assertions"] = [assertion("retry-of")]; c["original_operation"]["outcome"]["available"] = False
    add("B1-NC09", c, "retry-of", "verified relationship, outcome unavailable")

    c = base_input(); c["assertions"] = [assertion("retry-of")]; c["outcome_retrieval_authorized"] = False
    add("B1-NC10", c, "retry-of", "verified relationship, no authorization to retrieve outcome")

    c = base_input(); a = assertion("retry-of"); c["assertions"] = [a]
    c["retractions"] = [{"assertion_id": a["assertion_id"], "source": APP_SOURCE}]
    add("B1-NC11", c, "unknown", "stale/superseded: assertion retracted by its own source")

    # Evidence-removal histories: intended relationships differ, assertions removed.
    c = base_input()
    add("B1-ER1", c, "unknown", "intended retry, relationship assertions removed")
    c = base_input()
    add("B1-ER2", c, "unknown", "intended independent, relationship assertions removed")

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
