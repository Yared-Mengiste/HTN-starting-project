"""Ordered methods for the island supply and bridge repair missions."""
from typing import Callable

from .world import State

Method = Callable[[State], list[str] | None]


def bring_collected_supplies_home(state: State) -> list[str] | None:
    if state.supplies_collected:
        return ["return_to_camp"]
    return None


def collect_and_return(state: State) -> list[str] | None:
    if not state.supplies_collected:
        return ["prepare_resources", "reach_island", "collect_supplies", "return_to_camp"]
    return None


def prepare_on_site(state: State) -> list[str]:
    if state.location == "camp" and (state.store_wood or state.store_rope):
        return ["gather_materials"]
    return []


def resupply_from_camp(state: State) -> list[str] | None:
    if state.location != "camp" and (state.store_wood or state.store_rope):
        return ["return_to_camp", "gather_materials"]
    return None


def already_on_island(state: State) -> list[str] | None:
    if state.location == "island":
        return []
    return None


def travel_to_island(state: State) -> list[str] | None:
    if state.location != "island":
        return ["reach_riverbank", "cross_river"]
    return None


def use_bridge(state: State) -> list[str] | None:
    if state.location != "camp" and state.bridge_usable:
        return ["cross_bridge"]
    return None


def use_existing_raft(state: State) -> list[str] | None:
    if state.raft_location == state.location:
        return ["cross_raft"]
    return None


def build_and_use_raft(state: State) -> list[str] | None:
    if (state.location == "riverbank" and state.raft_location is None
            and state.wood >= 1 and state.rope >= 1):
        return ["build_raft", "cross_raft"]
    return None


def repair_and_use_bridge(state: State) -> list[str] | None:
    if state.location == "riverbank" and not state.bridge_usable and state.wood >= 2:
        return ["repair_bridge", "cross_bridge"]
    return None


def already_at_riverbank(state: State) -> list[str] | None:
    if state.location == "riverbank":
        return []
    return None


def leave_camp(state: State) -> list[str] | None:
    if state.location == "camp":
        return ["move_to_riverbank"]
    return None


def leave_island(state: State) -> list[str] | None:
    if state.location == "island":
        return ["cross_river"]
    return None


def go_home(state: State) -> list[str]:
    if state.location == "camp":
        return []
    return ["reach_riverbank", "move_to_camp"]


def bridge_already_usable(state: State) -> list[str] | None:
    if state.bridge_usable:
        return ["return_to_camp"]
    return None


def fix_bridge(state: State) -> list[str] | None:
    if not state.bridge_usable:
        return ["prepare_resources", "reach_riverbank", "repair_bridge", "return_to_camp"]
    return None


METHODS: dict[str, list[Method]] = {
    "retrieve_supplies": [bring_collected_supplies_home, collect_and_return],
    "prepare_resources": [prepare_on_site, resupply_from_camp],
    "reach_island": [already_on_island, travel_to_island],
    # Prefer existing crossings. A new raft can use the rope needed for collection.
    "cross_river": [use_bridge, use_existing_raft, build_and_use_raft, repair_and_use_bridge],
    "reach_riverbank": [already_at_riverbank, leave_camp, leave_island],
    "return_to_camp": [go_home],
    "repair_bridge_and_return": [bridge_already_usable, fix_bridge],
}
