#!/usr/bin/env python3
"""Run all scenarios in both modes, print the outcome table, and write
the WITH-ROWS example message metadata (from the actual runs) to
examples/<scenario>.json.
"""

import json
from pathlib import Path

from agentproto_freshness_demo.agents import BASELINE, WITH_ROWS
from agentproto_freshness_demo.scenarios import ROW_FOR_SCENARIO, SCENARIOS, run_scenario

DESCRIPTIONS = {
    "F1": "Nothing changes",
    "F2": "Narrowed in flight (limit 100 -> 30, still active)",
    "F3": "Revoked and re-granted in flight (still active)",
    "F4": "Explicit denial",
    "F5": "Authority unreachable",
    "C1": "Checkpoint answered by orchestrator's own policy, invoker decision required",
    "C2": "Checkpoint response for request A replayed against request B",
}


def fmt(result) -> str:
    verdict = "proceeds" if result.proceeded else "blocked"
    return f"{verdict} ({result.outcome.signal})"


def main() -> None:
    examples_dir = Path(__file__).parent / "examples"
    examples_dir.mkdir(exist_ok=True)
    print("| Scenario | BASELINE | WITH-ROWS | Row that makes the difference |")
    print("|---|---|---|---|")
    for scenario in SCENARIOS:
        baseline = run_scenario(scenario, BASELINE)
        with_rows = run_scenario(scenario, WITH_ROWS)
        print(
            f"| {scenario} — {DESCRIPTIONS[scenario]} | {fmt(baseline)} | "
            f"{fmt(with_rows)} | {ROW_FOR_SCENARIO[scenario]} |"
        )
        (examples_dir / f"{scenario.lower()}_with_rows.json").write_text(
            json.dumps(with_rows.example, indent=2) + "\n"
        )
    print(f"\nWrote WITH-ROWS examples to {examples_dir}/")


if __name__ == "__main__":
    main()
