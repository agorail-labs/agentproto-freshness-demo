"""Run the evaluator over all fixtures and write machine-readable results.

The evaluator reads only fixtures/*.json and authorized_sources.json.
Expected values come from ../EXPECTED_RESULTS.md as encoded in
ground_truth.json, which is used here only to score the run, never as
evaluator input.
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from evaluator import Evaluator, canonical_digest  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
EVAL_TIME = "2026-12-17T00:00:00Z"


def main():
    with open(os.path.join(ROOT, "authorized_sources.json")) as f:
        authorized_sources = json.load(f)
    with open(os.path.join(ROOT, "ground_truth.json")) as f:
        truth = json.load(f)
    evaluator = Evaluator(authorized_sources)
    results = {}
    fixtures_dir = os.path.join(ROOT, "fixtures")
    for name in sorted(os.listdir(fixtures_dir)):
        if not name.endswith(".json"):
            continue
        case_id = name[:-5]
        with open(os.path.join(fixtures_dir, name)) as f:
            case_input = json.load(f)
        findings = evaluator.evaluate(case_input, EVAL_TIME)
        expected = truth[case_id]["intended_relationship"]
        results[case_id] = {
            "findings": findings,
            "expected_relationship": expected,
            "matches_expected": findings["relationship"] == expected,
            "input_canonical_sha256": canonical_digest(case_input),
        }
    # Evidence-removal byte-identity check (ER1 vs ER2).
    er = {
        "er1_canonical_sha256": results["B1-ER1"]["input_canonical_sha256"],
        "er2_canonical_sha256": results["B1-ER2"]["input_canonical_sha256"],
    }
    er["byte_identical"] = er["er1_canonical_sha256"] == er["er2_canonical_sha256"]
    results["_evidence_removal"] = er
    out = os.path.join(ROOT, "results.json")
    with open(out, "w") as f:
        json.dump(results, f, indent=2, sort_keys=True)
        f.write("\n")
    matched = sum(1 for k, v in results.items()
                  if not k.startswith("_") and v["matches_expected"])
    total = sum(1 for k in results if not k.startswith("_"))
    print(f"{matched}/{total} cases match expected; ER byte-identical: {er['byte_identical']}")
    return 0 if matched == total and er["byte_identical"] else 1


if __name__ == "__main__":
    sys.exit(main())
