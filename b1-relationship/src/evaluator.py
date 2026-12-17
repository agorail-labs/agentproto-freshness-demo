"""Experimental evaluator for proposed AgentProto B1 relationship semantics.

Implements the frozen model in ../DESIGN-FREEZE.md. The evaluator derives
four distinct findings from verifier-visible evidence only:

  1. original_operation_identified
  2. original_outcome_recovered
  3. subsequent_task_authorized
  4. relationship  ("retry-of" | "independent-of" | "unknown")

It never decides whether an application should execute, suppress, resend
or compensate an operation. It reads no fixture names, expectations or
ground truth. Python standard library only.
"""

import hashlib
import hmac
import json

RETRY_OF = "retry-of"
INDEPENDENT_OF = "independent-of"
UNKNOWN = "unknown"


def canonical(obj):
    """Documented canonical representation: sorted keys, no whitespace."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")


def canonical_digest(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def sign_assertion(assertion_without_integrity, key):
    mac = hmac.new(key.encode("utf-8"), canonical(assertion_without_integrity),
                   hashlib.sha256)
    return mac.hexdigest()


def _ref_equal(a, b):
    return (
        isinstance(a, dict)
        and isinstance(b, dict)
        and a.get("namespace") == b.get("namespace")
        and a.get("local_id") == b.get("local_id")
    )


class Evaluator:
    """authorized_sources: {source_id: {"key": str, "scopes": [str, ...]}}"""

    def __init__(self, authorized_sources):
        self.authorized_sources = authorized_sources

    def evaluate(self, case_input, evaluation_time):
        findings = {
            "original_operation_identified": False,
            "original_outcome_recovered": False,
            "subsequent_task_authorized": False,
            "relationship": UNKNOWN,
            "relationship_reasons": [],
            "invalid_evidence": [],
            "insufficient_evidence": [],
        }
        if not isinstance(case_input, dict):
            findings["relationship_reasons"] = ["malformed-input"]
            findings["invalid_evidence"] = ["malformed-input"]
            return findings

        operation = case_input.get("original_operation") or {}
        op_ref = operation.get("ref")
        findings["original_operation_identified"] = bool(
            isinstance(op_ref, dict) and op_ref.get("namespace") and op_ref.get("local_id")
        )
        outcome = operation.get("outcome") or {}
        findings["original_outcome_recovered"] = bool(
            findings["original_operation_identified"]
            and outcome.get("status") == "confirmed"
            and outcome.get("available") is True
            and case_input.get("outcome_retrieval_authorized") is True
        )

        task = case_input.get("subsequent_task") or {}
        task_ref = task.get("ref")
        auth = case_input.get("authorization") or {}
        findings["subsequent_task_authorized"] = bool(
            auth.get("authorized") is True and auth.get("in_force") is True
        )

        scope = case_input.get("application_context")
        valid_types = []
        retracted_ids = {
            r.get("assertion_id")
            for r in case_input.get("retractions", [])
            if self._retraction_valid(r, case_input)
        }
        for assertion in case_input.get("assertions", []):
            verdict, reason = self._validate_assertion(
                assertion, task_ref, op_ref, scope, evaluation_time, retracted_ids
            )
            if verdict == "valid":
                if assertion["type"] not in valid_types:
                    valid_types.append(assertion["type"])
            elif verdict == "invalid":
                findings["invalid_evidence"].append(reason)
            else:
                findings["insufficient_evidence"].append(reason)

        if len(valid_types) == 1:
            findings["relationship"] = valid_types[0]
            findings["relationship_reasons"] = ["valid-assertion"]
        elif len(valid_types) > 1:
            findings["relationship"] = UNKNOWN
            findings["relationship_reasons"] = ["conflicting-assertions"]
        else:
            findings["relationship"] = UNKNOWN
            if findings["invalid_evidence"]:
                findings["relationship_reasons"] = ["no-valid-assertion-invalid-evidence"]
            elif findings["insufficient_evidence"]:
                findings["relationship_reasons"] = ["no-valid-assertion-insufficient-evidence"]
            else:
                findings["relationship_reasons"] = ["no-assertion-present"]
        return findings

    def _retraction_valid(self, retraction, case_input):
        # A retraction counts only from the source that made the assertion.
        for assertion in case_input.get("assertions", []):
            if assertion.get("assertion_id") == retraction.get("assertion_id"):
                return retraction.get("source") == assertion.get("source")
        return False

    def _validate_assertion(self, a, task_ref, op_ref, scope, evaluation_time, retracted_ids):
        """Return (verdict, reason): verdict in valid|invalid|insufficient."""
        if not isinstance(a, dict):
            return "invalid", "malformed-assertion"
        if a.get("assertion_id") in retracted_ids:
            return "invalid", "superseded-retracted"
        source = a.get("source")
        source_cfg = self.authorized_sources.get(source)
        if source_cfg is None:
            return "invalid", "unauthorized-source"
        # Integrity over the assertion without its integrity field.
        body = {k: v for k, v in a.items() if k != "integrity"}
        expected = sign_assertion(body, source_cfg["key"])
        if not hmac.compare_digest(str(a.get("integrity", "")), expected):
            return "invalid", "integrity-failure"
        if a.get("scope") not in source_cfg.get("scopes", []) or a.get("scope") != scope:
            return "invalid", "outside-authorized-scope"
        if a.get("direction") != "task-to-operation":
            return "invalid", "reversed-direction"
        if not _ref_equal(a.get("subject"), task_ref):
            return "invalid", "wrong-subsequent-task-reference"
        if not _ref_equal(a.get("object"), op_ref):
            return "invalid", "wrong-original-operation-reference"
        if a.get("type") not in (RETRY_OF, INDEPENDENT_OF):
            return "invalid", "unknown-assertion-type"
        if a.get("disclosed") is not True:
            return "insufficient", "undisclosed"
        if a.get("resolvable_at_receiver") is not True:
            return "insufficient", "unresolvable-at-receiver"
        if evaluation_time > a.get("expires_at", ""):
            return "insufficient", "expired"
        if evaluation_time < a.get("issued_at", ""):
            return "insufficient", "not-yet-issued"
        return "valid", "valid"


def baseline_shared_identifier_evaluator(case_input, evaluation_time):
    """Deliberately inadequate baseline, included so tests can show it fail.

    Infers the relationship from a shared dialog/local identifier between
    the subsequent Task and the original operation: retry-of if a local
    identifier is shared, independent-of otherwise. It ignores all
    relationship assertions.
    """
    task = case_input.get("subsequent_task") or {}
    operation = case_input.get("original_operation") or {}
    shared = (
        (task.get("ref") or {}).get("local_id") == (operation.get("ref") or {}).get("local_id")
        or task.get("dialog_local_id") is not None
        and task.get("dialog_local_id") == operation.get("dialog_local_id")
    )
    return {"relationship": RETRY_OF if shared else INDEPENDENT_OF}
