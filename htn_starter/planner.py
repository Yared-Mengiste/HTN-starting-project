"""Recursive, ordered task decomposition for HTN and greedy planning."""
from .actions import ACTIONS, ActionError, apply_action
from .domain import METHODS
from .trace import Trace
from .world import State


DEFAULT_MAX_DEPTH = 128


class SearchLimitError(RuntimeError):
    """The search stopped before it could determine whether a plan exists."""


def plan(state: State, tasks: list[str], trace: Trace, *,
         max_depth: int = DEFAULT_MAX_DEPTH) -> list[str] | None:
    """Return the first successful sequence, trying alternatives after failures."""
    return _plan(state, tasks, trace, backtracking=True, max_depth=max_depth)


def greedy_plan(state: State, tasks: list[str], trace: Trace, *,
                max_depth: int = DEFAULT_MAX_DEPTH) -> list[str] | None:
    """Commit to the first applicable method at each compound task."""
    return _plan(state, tasks, trace, backtracking=False, max_depth=max_depth)


def _plan(state: State, tasks: list[str], trace: Trace, *,
          backtracking: bool, max_depth: int) -> list[str] | None:
    if type(max_depth) is not int or max_depth < 1:
        raise ValueError("max_depth must be a positive integer")

    def search(current: State, pending: list[str], depth: int) -> list[str] | None:
        if not pending:
            return []
        if depth >= max_depth:
            raise SearchLimitError(f"maximum search depth {max_depth} reached at {pending[0]!r}")

        task, *remaining = pending
        trace.record("expand", task, depth)
        if task in ACTIONS:
            try:
                updated = apply_action(current, task)
            except ActionError as exc:
                trace.record("condition_failed", str(exc), depth)
                return None
            trace.record("action", f"{task} -> {updated}", depth)
            suffix = search(updated, remaining, depth + 1)
            return None if suffix is None else [task, *suffix]

        if task not in METHODS:
            trace.record("condition_failed", f"unknown task {task!r}", depth)
            return None

        for method in METHODS[task]:
            name = method.__name__
            subtasks = method(current)
            if subtasks is None:
                trace.record("condition_failed", f"{task}: {name} is not applicable", depth)
                continue

            trace.record("method", f"{task}: {name} -> {subtasks}", depth)
            # Include the continuation so a later failure can reopen this choice.
            result = search(current, subtasks + remaining, depth + 1)
            if result is not None or not backtracking:
                return result
            trace.record("backtrack", f"{task}: {name} led to a failed continuation", depth)

        trace.record("condition_failed", f"{task}: no method produced a plan", depth)
        return None

    try:
        result = search(state, tasks, 0)
    except SearchLimitError as exc:
        trace.record("plan", f"Search stopped: {exc}")
        raise
    except RecursionError as exc:
        message = "Python recursion limit reached"
        trace.record("plan", f"Search stopped: {message}")
        raise SearchLimitError(message) from exc

    trace.record("plan", "No plan found" if result is None else str(result))
    return result
