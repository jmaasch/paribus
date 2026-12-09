"""Outcome normalization and dependency order shared by the solvers."""

from graphlib import TopologicalSorter

from ..model import Assignment, CPNet, Outcome


def outcome_values(net: CPNet, outcome: Outcome) -> Assignment:
    return net.outcome(dict(zip(outcome.variables, outcome.values))).values


def topological_indices(net: CPNet) -> tuple[tuple[int, tuple[int, ...]], ...]:
    indices = {variable: i for i, variable in enumerate(net.variables)}
    return tuple(
        (indices[variable], tuple(indices[parent] for parent in net.parents[variable]))
        for variable in TopologicalSorter(net.parents).static_order()
    )
