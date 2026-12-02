"""Run and compare planners on JSON scenarios, with independent plan validation."""
import argparse
from pathlib import Path

from .planner import DEFAULT_MAX_DEPTH, SearchLimitError, greedy_plan, plan
from .scenarios import Scenario, load_scenario
from .trace import Trace
from .validation import PlanValidationError, validate_plan
from .world import bridge_repair_success, display, mission_success

DEFAULT = Path(__file__).resolve().parent.parent / "scenarios/02_bridge_repair.json"
PLANNERS = {"htn": plan, "greedy": greedy_plan}
MISSIONS = {"retrieve_supplies": mission_success, "repair_bridge_and_return": bridge_repair_success}


def run_planner(scenario: Scenario, mission: str, planner: str, max_depth: int,
                *, comparison: bool) -> int:
    trace = Trace()
    try:
        result = PLANNERS[planner](scenario.state, [mission], trace, max_depth=max_depth)
    except SearchLimitError as exc:
        print(f"\nSearch limit reached: {exc}")
        return 2
    finally:
        print(f"\n{planner.upper()} planning trace:\n{trace.render()}")
    if result is None:
        print("Planner reported failure (None).")
        if scenario.expected_solvable:
            print("The scenario is expected to be solvable.")
            return 0 if comparison and planner == "greedy" else 1
        return 0
    try:
        final = validate_plan(scenario.state, result, goal=MISSIONS[mission])
    except PlanValidationError as exc:
        print(f"Invalid plan: {exc}")
        return 1
    print(f"Validated plan: {result}\n{display(final)}")
    if not scenario.expected_solvable:
        print("Unexpected success: inspect the scenario's expected result.")
        return 1
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenarios", nargs="*", type=Path, metavar="scenario")
    parser.add_argument("--planner", choices=[*PLANNERS, "both"], default="htn")
    parser.add_argument("--mission", choices=MISSIONS, default="retrieve_supplies")
    parser.add_argument("--max-depth", type=int, default=DEFAULT_MAX_DEPTH)
    args = parser.parse_args()
    if args.max_depth < 1:
        parser.error("--max-depth must be a positive integer")

    comparison = args.planner == "both"
    planners = PLANNERS if comparison else (args.planner,)
    status = 0
    for path in args.scenarios or [DEFAULT]:
        try:
            scenario = load_scenario(path)
        except (OSError, ValueError, TypeError) as exc:
            print(f"Scenario error ({path}): {exc}")
            status = max(status, 1)
            continue
        print(f"\nScenario: {scenario.name} (expected solvable: {scenario.expected_solvable})")
        print(f"Mission: {args.mission}\n{display(scenario.state)}")
        for planner in planners:
            result = run_planner(scenario, args.mission, planner, args.max_depth,
                                 comparison=comparison)
            status = max(status, result)
    return status


if __name__ == "__main__":
    raise SystemExit(main())
