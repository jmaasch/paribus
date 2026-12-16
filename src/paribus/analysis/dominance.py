"""Test strict dominance by searching for improving flips."""

from collections import deque
from dataclasses import dataclass
from enum import Enum
from operator import index

from .._serialization import JSONSerializable
from ..model import Assignment, CPNet, Outcome
from ._common import outcome_values, topological_indices

__all__ = ["Comparison", "DominanceResult", "DominanceStatus", "compare", "dominance", "get_dominance"]


class DominanceStatus(str, Enum):
    DOMINATES = "dominates"
    DOES_NOT_DOMINATE = "does_not_dominate"
    INDETERMINATE = "indeterminate"


@dataclass(frozen=True, slots=True)
class DominanceResult(JSONSerializable):
    """A directional result with an optional path from worse to better."""

    status: DominanceStatus
    witness: tuple[Outcome, ...] | None = None


class Comparison(str, Enum):
    BETTER = "better"
    WORSE = "worse"
    EQUAL = "equal"
    INCOMPARABLE = "incomparable"
    INDETERMINATE = "indeterminate"


def get_dominance(
    net: CPNet,
    better: Outcome,
    worse: Outcome,
    *,
    return_witness: bool = False,
    max_expansions: int | None = None,
) -> DominanceResult:
    """Test whether better strictly dominates worse in the acyclic CP-net.

    Search breadth-first over improving flips (Boutilier et al., Sections 4.2
    and 5.1). A missing CPT row supplies no improving flip. If requested, the
    witness includes both endpoints in order from worse to better.

    The optional nonnegative expansion limit counts states whose successors are
    explored. Running out of expansions with states still to explore returns
    INDETERMINATE. An exhausted search or an equal pair gives DOES_NOT_DOMINATE.
    """
    if max_expansions is not None:
        max_expansions = index(max_expansions)
        if max_expansions < 0:
            raise ValueError("max_expansions must be nonnegative")

    target = outcome_values(net, better)
    start = outcome_values(net, worse)
    if target == start:
        return DominanceResult(DominanceStatus.DOES_NOT_DOMINATE)

    variables = net.variables
    tables = tuple(net.cpts[variable] for variable in variables)
    ordered = topological_indices(net)
    frontier = deque([start])
    predecessors: dict[Assignment, Assignment | None] = {start: None}
    remaining = max_expansions

    while frontier:
        if remaining == 0:
            return DominanceResult(DominanceStatus.INDETERMINATE)
        if remaining is not None:
            remaining -= 1
        state = frontier.popleft()

        # Suffix fixing leaves a matching suffix in topological order in place.
        end = len(ordered)
        while state[ordered[end - 1][0]] == target[ordered[end - 1][0]]:
            end -= 1
        for variable, parents in ordered[:end]:
            context = tuple(state[parent] for parent in parents)
            ranking = tables[variable].get(context)
            if ranking is None:
                continue
            for value in ranking[:ranking.index(state[variable])]:
                neighbor = state[:variable] + (value,) + state[variable + 1:]
                if neighbor in predecessors:
                    continue
                predecessors[neighbor] = state if return_witness else None
                if neighbor == target:
                    if not return_witness:
                        return DominanceResult(DominanceStatus.DOMINATES)
                    path = []
                    step: Assignment | None = neighbor
                    while step is not None:
                        path.append(Outcome(variables, step))
                        step = predecessors[step]
                    return DominanceResult(DominanceStatus.DOMINATES, tuple(reversed(path)))
                frontier.append(neighbor)

    return DominanceResult(DominanceStatus.DOES_NOT_DOMINATE)


dominance = get_dominance


def compare(
    net: CPNet,
    left: Outcome,
    right: Outcome,
    *,
    max_expansions: int | None = None,
) -> Comparison:
    """Compare outcomes in both directions and distinguish equality and incomparability.

    Each direction uses the given expansion limit. Incomparability requires
    both directions to be decided. This interface is a placeholder.
    """
    raise NotImplementedError("outcome comparison is not implemented")
