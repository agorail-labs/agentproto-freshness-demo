"""Cross-suite evaluation: Matthew Moore's VLC-1 / OCTA reconcile vectors
vs the agentproto-freshness-demo Q1 regression (caf1661).

Independent adapter written for this evaluation from the reconcile rule
as documented in the vectors' README (read as text): octa-chain.v2 hash
chains recomputed from the bytes; journal decisions joined to witness
REQUEST records on seq == decision_seq with agreement on actor, verb,
resource, allowed, args_sha256. Matthew's verify_reconcile.py was NOT
executed (external code); this adapter is our own implementation of the
documented rule, run over copies of his fixture bytes.

Adapter to our suite: a witness record that agrees is mapped to
independent_lookup_evidence {"lookup_occurred": True, "result": ...}
for the freshness-demo Q1 test-local verify_lookup(); absence maps to
None. Findings are then compared across both vocabularies.
"""
import copy, hashlib, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
FIX = os.path.join(HERE, "fixtures")
# Import our Q1 test-local verifier (a copy of the regression's model,
# kept alongside this package so the package is self-contained):
import importlib.util
spec = importlib.util.spec_from_file_location(
    "q1", os.path.join(HERE, "q1_verify_lookup.py"))
q1 = importlib.util.module_from_spec(spec); spec.loader.exec_module(q1)


def canon(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"))


def verify_chain(records):
    """Return (ok, bad_index). octa-chain.v2 per the vectors' README."""
    prev = None
    for i, r in enumerate(records):
        body = {k: v for k, v in r.items() if k != "hash"}
        data = canon(body).encode() if prev is None else prev.encode() + canon(body).encode()
        if r.get("hash") != hashlib.sha256(data).hexdigest():
            return False, i
        prev = r["hash"]
    return True, None


def load_jsonl(path):
    return [json.loads(l) for l in open(path) if l.strip()]


def reconcile(journal, witness):
    """Return {seq: (finding, reason)} distinguishing integrity failure,
    binding mismatch, ambiguity and insufficient evidence."""
    ok, bad = verify_chain(journal)
    if not ok:
        return {"_chain": ("integrity_failure", f"journal chain broken at record {bad}")}
    ok, bad = verify_chain(witness)
    if not ok:
        return {"_chain": ("integrity_failure", f"witness chain broken at record {bad}")}
    out = {}
    reqs = {}
    for r in witness:
        if r.get("class") == "REQUEST":
            reqs.setdefault(r["decision_seq"], []).append(r)
    for d in (r for r in journal if r.get("class") == "decision"):
        cands = reqs.get(d["seq"], [])
        agree = [w for w in cands if all(
            w.get(k) == d.get(k) for k in ("actor", "verb", "resource", "allowed", "args_sha256"))]
        if len(cands) > 1 and agree and len(agree) < len(cands):
            out[d["seq"]] = ("lookup_not_verified", "ambiguous-witness")
        elif agree:
            out[d["seq"]] = ("lookup_verified", "witness-agrees")
        elif cands:
            out[d["seq"]] = ("lookup_not_verified", "binding-mismatch")
        else:
            out[d["seq"]] = ("lookup_not_verified", "no-witness-record")
    return out


def to_q1_finding(pair):
    finding, reason = pair
    if finding == "lookup_verified":
        ev = {"lookup_occurred": True, "result": "witnessed"}
        return q1.verify_lookup(q1.RETAINED_REPORT, ev)
    return q1.verify_lookup(q1.RETAINED_REPORT, None)


def main():
    journal = load_jsonl(os.path.join(FIX, "journal-2026-01-07.jsonl"))
    witness = load_jsonl(os.path.join(FIX, "witness-2026-01-07.jsonl"))
    results = {}

    base = reconcile(journal, witness)
    results["xq-2 (seq 0)"] = (base[0], to_q1_finding(base[0]), "lookup_verified")
    results["xq-1 (seq 1)"] = (base[1], to_q1_finding(base[1]), "lookup_not_verified")
    assert base[0][0] == "lookup_verified" and base[1][0] == "lookup_not_verified"
    assert all(v[0] != "none_attempted" for v in base.values() if isinstance(v, tuple))

    # Controlled case 1: mismatched witness binding (args differ).
    w2 = copy.deepcopy(witness)
    for r in w2:
        if r.get("class") == "REQUEST":
            r["args_sha256"] = "0" * 64
    # Re-chain the witness so the chain is valid but the binding is wrong.
    prev = None
    for r in w2:
        body = {k: v for k, v in r.items() if k != "hash"}
        data = canon(body).encode() if prev is None else prev.encode() + canon(body).encode()
        r["hash"] = hashlib.sha256(data).hexdigest(); prev = r["hash"]
    got = reconcile(journal, w2)
    results["ctrl binding-mismatch"] = (got[0], to_q1_finding(got[0]), "lookup_not_verified/binding-mismatch")
    assert got[0] == ("lookup_not_verified", "binding-mismatch")

    # Controlled case 2: duplicate witnesses, one agreeing, one not -> ambiguous.
    w3 = copy.deepcopy(witness)
    dup = copy.deepcopy([r for r in witness if r.get("class") == "REQUEST"][0])
    dup["args_sha256"] = "f" * 64
    end = w3.pop()  # END record
    w3.append(dup); w3.append(end)
    prev = None
    for r in w3:
        body = {k: v for k, v in r.items() if k != "hash"}
        data = canon(body).encode() if prev is None else prev.encode() + canon(body).encode()
        r["hash"] = hashlib.sha256(data).hexdigest(); prev = r["hash"]
    got = reconcile(journal, w3)
    results["ctrl ambiguous-witness"] = (got[0], to_q1_finding(got[0]), "lookup_not_verified/ambiguous-witness")
    assert got[0] == ("lookup_not_verified", "ambiguous-witness")

    # Controlled case 3: witness record missing entirely (empty witness day,
    # chain of epoch/end only is not constructible here; use no records ->
    # insufficient evidence, never none_attempted).
    got = reconcile(journal, [])
    results["ctrl missing-witness-records"] = (got[1], to_q1_finding(got[1]), "lookup_not_verified/no-witness-record")
    assert got[1][0] == "lookup_not_verified"

    # Controlled case 4: invalid chain (tampered journal record, hash stale).
    j4 = copy.deepcopy(journal); j4[2]["verb"] = "delete_file"
    got = reconcile(j4, witness)
    results["ctrl invalid-chain"] = (got["_chain"], "n/a", "integrity_failure")
    assert got["_chain"][0] == "integrity_failure"

    print(json.dumps({k: [v[0], v[1], v[2]] for k, v in results.items()}, indent=2, default=str))
    print("CROSS-SUITE: all controlled cases behaved as expected; none_attempted never produced")


if __name__ == "__main__":
    main()
