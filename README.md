# Island supplies HTN planning

The character must collect supplies on the island and finish at camp. The recursive HTN planner retries earlier method choices when a later task fails. The greedy planner uses the same world rules and method order and commits to the first applicable method.

## Run the project

Use Python 3.10 or newer from this directory. The project uses only the standard library.

```sh
# Compare both planners on the default scenario, 02_bridge_repair.
python3 -m htn_starter.runner --planner both

# Run all seven starter scenarios and four bonus scenarios.
python3 -m htn_starter.runner --planner both scenarios/*.json scenarios/bonus/*.json

# Run the bridge repair mission and the automated tests.
python3 -m htn_starter.runner --mission repair_bridge_and_return
python3 -m unittest discover -s tests -v
```

The runner prints the choices, simulated state changes, and final plan for each scenario. It replays every returned plan and checks the selected mission's goal. A scenario's `expected_solvable` field should describe the selected mission. Use `--help` for the planner, mission, and search-depth options.

The runner exits with `0` when the results meet the scenario expectations. In `--planner both` mode, the HTN result determines whether the solvability expectation was met, so greedy can miss a solvable scenario while the comparison succeeds. Invalid input, invalid plans, and unexpected results exit with `1`. Exceeding the search depth exits with `2`.

## World rules

Camp and riverbank are directly connected. To cross between riverbank and island, the character needs a usable bridge or a raft on their side. Materials are limited to inventory and the camp store.

| Action | Preconditions | Effects |
| --- | --- | --- |
| `gather_materials` | At camp and store contains wood or rope | Transfer all store materials to inventory and empty the store |
| `move_to_riverbank` | At camp | Move to riverbank |
| `move_to_camp` | At riverbank | Move to camp |
| `repair_bridge` | At riverbank with a broken bridge and at least 2 wood | Consume 2 wood and make the bridge usable |
| `build_raft` | At riverbank with no existing raft and at least 1 wood and 1 rope | Consume 1 wood and 1 rope and put a raft at riverbank |
| `cross_bridge` | At riverbank or island with a usable bridge | Move to the opposite side |
| `cross_raft` | At riverbank or island with the raft on the same side | Move the character and raft to the opposite side |
| `collect_supplies` | On the island with at least 1 rope and supplies still to collect | Mark supplies collected and keep the rope |

Start with the step-by-step code walkthrough if AI planning is new to you. [Beginner guide](BEGINNER_GUIDE.md)

See the task hierarchy, scenario comparison, and a worked backtracking trace in [explanation.md](explanation.md).
