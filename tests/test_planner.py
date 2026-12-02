"""Test planner results with independent replay and inspect key decisions."""
from dataclasses import asdict
from pathlib import Path
import unittest
from unittest.mock import patch

from htn_starter.domain import METHODS
from htn_starter.planner import SearchLimitError, greedy_plan, plan
from htn_starter.scenarios import load_scenario
from htn_starter.trace import Trace
from htn_starter.validation import PlanValidationError, validate_plan
from htn_starter.world import State, bridge_repair_success, mission_success

SCENARIOS = Path(__file__).resolve().parents[1] / "scenarios"
RETRIEVE = ["retrieve_supplies"]
REPAIR = ["repair_bridge_and_return"]


class PlannerTests(unittest.TestCase):
    def test_public_scenarios(self):
        greedy_solves = [True, False, True, False, False, False, True]
        paths = sorted(SCENARIOS.glob("*.json"))
        self.assertEqual(len(paths), len(greedy_solves))
        for path, greedy_expected in zip(paths, greedy_solves):
            scenario = load_scenario(path)
            for planner, expected in ((plan, scenario.expected_solvable),
                                      (greedy_plan, greedy_expected)):
                with self.subTest(scenario=scenario.name, planner=planner.__name__):
                    result = planner(scenario.state, RETRIEVE, Trace())
                    self.assertEqual(result is not None, expected)
                    if result is not None:
                        final = validate_plan(scenario.state, result)
                        self.assertEqual(final.location, "camp")
                        self.assertTrue(final.supplies_collected)

    def test_backtracking_trace(self):
        start = load_scenario(SCENARIOS / "02_bridge_repair.json").state
        snapshot = asdict(start)
        trace = Trace()
        result = plan(start, RETRIEVE, trace)
        self.assertEqual(result, ["move_to_riverbank", "repair_bridge", "cross_bridge",
                                  "collect_supplies", "cross_bridge", "move_to_camp"])
        final = validate_plan(start, result)
        self.assertEqual(final.rope, 1)
        self.assertEqual(asdict(start), snapshot)

        rendered = trace.render()
        decisions = [
            "[method] cross_river: build_and_use_raft",
            "[action] build_raft -> State(location='riverbank', wood=1, rope=0",
            "[condition_failed] collect_supplies: need at least one rope",
            "[backtrack] cross_river: build_and_use_raft",
            "[method] cross_river: repair_and_use_bridge",
            "[plan] ['move_to_riverbank', 'repair_bridge'",
        ]
        positions = [rendered.index(decision) for decision in decisions]
        self.assertEqual(positions, sorted(positions))

    def test_planner_contract(self):
        start = State()
        snapshot = asdict(start)
        for planner in (plan, greedy_plan):
            with self.subTest(planner=planner.__name__):
                self.assertEqual(planner(start, [], Trace()), [])
                with self.assertRaises(PlanValidationError):
                    validate_plan(start, [])
                self.assertIsNone(planner(start, ["collect_supplies"], Trace()))
                trace = Trace()
                tasks = ["move_to_riverbank", "missing_task"]
                self.assertIsNone(planner(start, tasks, trace))
                self.assertIn("unknown task 'missing_task'", trace.render())
                self.assertEqual(tasks, ["move_to_riverbank", "missing_task"])
                self.assertEqual(asdict(start), snapshot)

    def test_search_limit_is_distinct_from_failure(self):
        def repeat(state):
            return ["recursive_task"]

        with patch.dict(METHODS, {"recursive_task": [repeat]}):
            for planner in (plan, greedy_plan):
                with self.subTest(planner=planner.__name__):
                    trace = Trace()
                    with self.assertRaisesRegex(SearchLimitError, "maximum search depth 4"):
                        planner(State(), ["recursive_task"], trace, max_depth=4)
                    self.assertIn("[plan] Search stopped:", trace.render())
                    self.assertEqual(planner(State(), ["move_to_riverbank"], Trace(),
                                             max_depth=1), ["move_to_riverbank"])

    def test_greedy_comparison(self):
        start = load_scenario(SCENARIOS / "02_bridge_repair.json").state
        trace = Trace()
        self.assertIsNone(greedy_plan(start, RETRIEVE, trace))
        rendered = trace.render()
        self.assertIn("[method] cross_river: build_and_use_raft", rendered)
        self.assertIn("[condition_failed] collect_supplies: need at least one rope", rendered)
        self.assertIn("[plan] No plan found", rendered)
        self.assertNotIn("[backtrack]", rendered)
        self.assertNotIn("repair_and_use_bridge", rendered)

    def test_second_mission(self):
        cases = [
            (State(bridge_usable=True), []),
            (State(location="island", bridge_usable=True), ["cross_bridge", "move_to_camp"]),
            (State(store_wood=2), ["gather_materials", "move_to_riverbank",
                                   "repair_bridge", "move_to_camp"]),
            (State(wood=1), None),
        ]
        for start, expected in cases:
            with self.subTest(state=start):
                result = plan(start, REPAIR, Trace())
                self.assertEqual(result, expected)
                if result is not None:
                    final = validate_plan(start, result, goal=bridge_repair_success)
                    self.assertTrue(bridge_repair_success(final))
                    self.assertFalse(mission_success(final))

    def test_bonus_scenarios(self):
        cases = {
            "08_already_complete.json": ([], []),
            "09_island_needs_rope.json": (
                ["cross_bridge", "move_to_camp", "gather_materials", "move_to_riverbank",
                 "cross_bridge", "collect_supplies", "cross_bridge", "move_to_camp"], None),
            "10_stranded_with_supplies.json": (None, None),
            "11_island_raft_return.json": (["collect_supplies", "cross_raft", "move_to_camp"],
                                          ["collect_supplies", "cross_raft", "move_to_camp"]),
        }
        self.assertEqual(set(cases), {path.name for path in (SCENARIOS / "bonus").glob("*.json")})
        for name, (htn_expected, greedy_expected) in cases.items():
            scenario = load_scenario(SCENARIOS / "bonus" / name)
            self.assertEqual(scenario.expected_solvable, htn_expected is not None)
            for planner, expected in ((plan, htn_expected), (greedy_plan, greedy_expected)):
                with self.subTest(scenario=scenario.name, planner=planner.__name__):
                    result = planner(scenario.state, RETRIEVE, Trace())
                    self.assertEqual(result, expected)
                    if result is not None:
                        self.assertTrue(mission_success(validate_plan(scenario.state, result)))
