"""Experimental evaluator for proposed AgentProto B1 relationship semantics.

Implements the frozen model in ../DESIGN-FREEZE.md, as amended by
../DESIGN-FREEZE-2.md, ../DESIGN-FREEZE-3.md,
../DESIGN-FREEZE-4.md and ../DESIGN-FREEZE-5.md. The evaluator derives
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


# Retractions use the same integrity stand-in as assertions (HMAC-SHA256
# over the canonical body, integrity field excluded). A retraction record
# is {source, assertion_id, target_source, issued_at, integrity}.
sign_retraction = sign_assertion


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
            "valid_assertions": [],
            "retracted_assertions": [],
            "pending_retractions": [],
            "unavailability_reasons": [],
            "holder_retains_operation_reference": False,
            "operation_reference_reasons": [],
            "successor_conditions": {
                "reference_authorized": None,
                "assertion_authorized": None,
                "reference_available": None,
                "reference_resolved": None,
                "holder_reachable": None,
            },
            "status_known_through": None,
            "status_last_retrieved_at": None,
            "status_characterization": None,
            "reliance_permitted": None,
            "reliance_reasons": [],
        }
        if not isinstance(case_input, dict):
            findings["relationship_reasons"] = ["malformed-input"]
            findings["invalid_evidence"] = ["malformed-input"]
            return findings

        holder = case_input.get("persistent_holder") or {}
        holder_present = isinstance(case_input.get("persistent_holder"), dict)
        operation = case_input.get("original_operation") or {}
        op_ref = operation.get("ref")
        holder_ref = holder.get("operation_ref") if holder.get("preserves_operation_ref") else None
        # Retention is not disclosure (DESIGN-FREEZE-3): record whether
        # the holder retains a well-formed reference separately from
        # whether the successor may access it.
        findings["holder_retains_operation_reference"] = bool(
            isinstance(holder_ref, dict)
            and holder_ref.get("namespace") and holder_ref.get("local_id")
        )
        # Distinct successor conditions (DESIGN-FREEZE-4): reference
        # access and assertion access are separate permissions. When a
        # separate permission is absent, the legacy successor_authorized
        # flag supplies it (its rounds 2-3 meaning), so earlier cases
        # evaluate identically. Authorization, reference availability,
        # reference resolution and holder reachability are recorded
        # independently; none is derived from another.
        def _permission(specific):
            if not holder_present:
                return None
            if holder.get(specific) is not None:
                return holder.get(specific) is True
            return holder.get("successor_authorized") is True

        reference_authorized = _permission("successor_reference_authorized")
        assertion_authorized = _permission("successor_assertion_authorized")
        holder_reachable = (holder.get("holder_reachable") is not False) if holder_present else None
        reference_available = (holder.get("reference_available") is not False) if holder_present else None
        findings["successor_conditions"] = {
            "reference_authorized": reference_authorized,
            "assertion_authorized": assertion_authorized,
            "reference_available": reference_available,
            "reference_resolved": (holder.get("successor_resolves") is True) if holder_present else None,
            "holder_reachable": holder_reachable,
        }
        holder_ctx = {
            "reference_authorized": reference_authorized,
            "assertion_authorized": assertion_authorized,
            "holder_reachable": holder_reachable,
            "successor_resolves": holder.get("successor_resolves") is True,
            # Round 5 (DESIGN-FREEZE-5): reachability governs the
            # acquisition of evidence, not the continuing validity of
            # evidence already recovered — for assertions, as round 4
            # established for the operation reference.
            "assertions_previously_recovered":
                holder.get("assertions_previously_recovered") is True,
        }
        if op_ref:
            # A directly available reference is not gated by the
            # successor permissions; only holder-sourced disclosure is.
            findings["operation_reference_reasons"] = ["direct-reference"]
        elif findings["holder_retains_operation_reference"]:
            # Operation-reference recovery from a persistent holder, even
            # where no relationship assertion survives (DESIGN-FREEZE-2),
            # gated from the successor's perspective (DESIGN-FREEZE-3/-4):
            # authorization, then obtainability (availability and holder
            # reachability, excused by a previously recovered reference),
            # then resolution — whether the successor can determine which
            # specific operation the reference denotes within its scope.
            previously_recovered = holder.get("reference_previously_recovered") is True
            if reference_authorized is not True:
                op_ref = None
                findings["operation_reference_reasons"] = [
                    "holder-reference-access-denied-successor-not-authorized"]
            elif not previously_recovered and holder_reachable is not True:
                op_ref = None
                findings["operation_reference_reasons"] = [
                    "holder-reference-unavailable-holder-unreachable"]
            elif not previously_recovered and holder.get("reference_available") is False:
                op_ref = None
                findings["operation_reference_reasons"] = [
                    "holder-reference-unavailable"]
            elif holder.get("successor_resolves") is not True:
                op_ref = None
                findings["operation_reference_reasons"] = [
                    "holder-reference-unresolvable-successor-cannot-resolve"]
            else:
                op_ref = holder_ref
                findings["operation_reference_reasons"] = [
                    "holder-reference-previously-recovered" if previously_recovered
                    else "holder-reference-authorized"]
        else:
            findings["operation_reference_reasons"] = ["no-reference"]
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

        # Collect assertions: top-level, plus any carried by a persistent
        # holder. Holder-carried assertions carry a channel marker so the
        # successor-authorization/resolution gates can be applied.
        collected = [(a, "direct") for a in case_input.get("assertions", [])]
        for a in holder.get("assertions", []) or []:
            collected.append((a, "holder"))

        all_assertions = [a for a, _ in collected]
        retracted_keys = set()
        for r in case_input.get("retractions", []):
            status, reason, key = self._retraction_check(r, all_assertions, evaluation_time)
            if status == "effective":
                retracted_keys.add(key)
            elif status == "pending":
                # Authenticated and valid, but not yet in effect: the
                # original assertion remains effective and the pending
                # reason is retained (DESIGN-FREEZE-3).
                findings["pending_retractions"].append({
                    "source": r.get("source"),
                    "assertion_id": r.get("assertion_id"),
                    "issued_at": r.get("issued_at"),
                    "reason": reason,
                })
            else:
                findings["invalid_evidence"].append(reason)

        valid_types = []
        for assertion, channel in collected:
            verdict, reason = self._validate_assertion(
                assertion, task_ref, op_ref, scope, evaluation_time,
                retracted_keys, channel, holder_ctx,
            )
            if verdict == "valid":
                if assertion["type"] not in valid_types:
                    valid_types.append(assertion["type"])
                findings["valid_assertions"].append({
                    "source": assertion.get("source"),
                    "assertion_id": assertion.get("assertion_id"),
                    "type": assertion.get("type"),
                })
            elif verdict == "retracted":
                findings["retracted_assertions"].append({
                    "source": assertion.get("source"),
                    "assertion_id": assertion.get("assertion_id"),
                })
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
        # Retain why the relationship is unavailable, where known (R06 /
        # Kayode: the reason for unavailability should be retained).
        findings["unavailability_reasons"] = list(findings["insufficient_evidence"])

        # Reliance permitted vs. status known through (DESIGN-FREEZE-5;
        # Ise's matched-pair question, Kayode's two recorded results).
        # Status coverage comes only from authoritative status evidence:
        # the latest retrieval time is recorded but never establishes
        # coverage, and the absence of a known retraction is never
        # recorded as confirmation that no retraction occurred.
        status_evidence = case_input.get("assertion_status_evidence") or {}
        if isinstance(status_evidence, dict):
            coverage = status_evidence.get("authoritative_through")
            retrieved = status_evidence.get("last_retrieved_at")
        else:
            coverage = retrieved = None
        findings["status_known_through"] = coverage if isinstance(coverage, str) else None
        findings["status_last_retrieved_at"] = retrieved if isinstance(retrieved, str) else None
        if findings["valid_assertions"]:
            if (findings["status_known_through"] is not None
                    and findings["status_known_through"] >= evaluation_time):
                findings["status_characterization"] = "confirmed-not-retracted"
            else:
                findings["status_characterization"] = "no-known-retraction"
        elif findings["retracted_assertions"]:
            findings["status_characterization"] = "retracted"
        policy = case_input.get("reliance_policy")
        if policy in ("permit", "require-confirmed-status"):
            if not findings["valid_assertions"]:
                findings["reliance_permitted"] = False
                findings["reliance_reasons"] = ["no-valid-assertion-to-rely-on"]
            elif policy == "permit":
                findings["reliance_permitted"] = True
                findings["reliance_reasons"] = ["policy-permits-reliance"]
                if findings["status_characterization"] == "no-known-retraction":
                    findings["reliance_reasons"].append(
                        "reliance-without-confirmed-status")
            elif findings["status_characterization"] == "confirmed-not-retracted":
                findings["reliance_permitted"] = True
                findings["reliance_reasons"] = [
                    "status-confirmed-through-evaluation-time"]
            else:
                findings["reliance_permitted"] = False
                findings["reliance_reasons"] = [
                    "status-not-confirmed-through-evaluation-time"]
        return findings

    def _retraction_check(self, r, all_assertions, evaluation_time):
        """Validate an authenticated retraction (DESIGN-FREEZE-2/-3).

        Return (status, reason, key): status is "effective", "pending"
        or "invalid"; key is the source-scoped (target_source,
        assertion_id) the retraction withdraws. A retraction is
        distinct from supersession and from propagation revocation,
        and never establishes the opposite relationship. It must not
        take effect before its issued_at: an otherwise valid
        future-dated retraction is pending, and the original assertion
        remains effective until the issue time is reached.
        """
        if (not isinstance(r, dict) or not r.get("source")
                or not r.get("assertion_id")
                or not isinstance(r.get("issued_at"), str) or not r.get("issued_at")):
            return "invalid", "retraction-ambiguous", None
        source = r.get("source")
        source_cfg = self.authorized_sources.get(source)
        if source_cfg is None:
            return "invalid", "retraction-unauthorized-source", None
        body = {k: v for k, v in r.items() if k != "integrity"}
        expected = sign_assertion(body, source_cfg["key"])
        if not hmac.compare_digest(str(r.get("integrity", "")), expected):
            return "invalid", "retraction-integrity-failure", None
        target_source = r.get("target_source", source)
        if target_source != source:
            return "invalid", "retraction-not-own-assertion", None
        key = (target_source, r.get("assertion_id"))
        if not any(
            isinstance(a, dict)
            and a.get("source") == key[0]
            and a.get("assertion_id") == key[1]
            for a in all_assertions
        ):
            return "invalid", "retraction-target-not-found", None
        if evaluation_time < r["issued_at"]:
            return "pending", "retraction-pending-not-yet-issued", key
        return "effective", "retraction-effective", key

    def _validate_assertion(self, a, task_ref, op_ref, scope, evaluation_time,
                            retracted_keys, channel="direct", holder_ctx=None):
        """Return (verdict, reason): verdict in valid|invalid|insufficient|retracted."""
        if not isinstance(a, dict):
            return "invalid", "malformed-assertion"
        if (a.get("source"), a.get("assertion_id")) in retracted_keys:
            return "retracted", "retracted-by-source"
        source = a.get("source")
        source_cfg = self.authorized_sources.get(source)
        if source_cfg is None:
            return "invalid", "unauthorized-source"
        # Integrity over the assertion without its integrity field.
        body = {k: v for k, v in a.items() if k != "integrity"}
        expected = sign_assertion(body, source_cfg["key"])
        if not hmac.compare_digest(str(a.get("integrity", "")), expected):
            return "invalid", "integrity-failure"
        if channel == "holder":
            # Successor-perspective gates for holder-carried assertions
            # (DESIGN-FREEZE-4), each insufficient evidence, in order:
            # the assertion's own permission; the reference permission
            # (disclosing the assertion discloses the reference it
            # names); holder reachability; reference resolution; and
            # that the operation reference was established at all.
            ctx = holder_ctx or {}
            if ctx.get("assertion_authorized") is not True:
                return "insufficient", "successor-not-authorized"
            if ctx.get("reference_authorized") is not True:
                return "insufficient", "successor-reference-access-denied"
            if (ctx.get("holder_reachable") is not True
                    and not ctx.get("assertions_previously_recovered")):
                # Reachability gates acquisition only (DESIGN-FREEZE-5):
                # a previously recovered assertion is already held by
                # the successor, so an unreachable holder does not make
                # it insufficient. Every other check still applies.
                return "insufficient", "holder-unreachable"
            if ctx.get("successor_resolves") is not True:
                return "insufficient", "successor-cannot-resolve"
            if op_ref is None:
                return "insufficient", "operation-reference-not-established"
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
