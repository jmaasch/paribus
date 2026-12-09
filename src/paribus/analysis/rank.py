"""Optimize and consistently order CP-net outcomes."""

from collections.abc import Iterable, Mapping
from functools import cache
from graphlib import TopologicalSorter
from itertools import combinations
from math import prod

import networkx as nx

from ..model import CPNet, Outcome, Value
from ._common import outcome_values, topological_indices

__all__ = ["forward_sweep", "get_rank", "linear_extension", "optimal_outcomes", "ordering_layers"]


def forward_sweep(net: CPNet, evidence: Mapping[str, Value] | None = None) -> Outcome:
    """Return the best outcome consistent with a partial assignment.

    Apply Boutilier et al. (2004), Section 3.1, to a complete acyclic CP-net
    with strict local rankings. Keep evidence fixed and choose the first
    value in each remaining variable's CPT row in topological order.
    The returned outcome uses the network's declared variable order.

    Raise ValueError for an incomplete CPT or evidence outside the network's
    variables or domains.
    """
    assignment = {} if evidence is None else dict(evidence)
    for variable, value in assignment.items():
        if variable not in net.domains:
            raise ValueError(f"unknown evidence variable {variable!r}")
        if value not in net.domains[variable]:
            raise ValueError(f"{variable}: evidence value {value!r} is outside its domain")

    for variable in TopologicalSorter(net.parents).static_order():
        parents = net.parents[variable]
        _require_complete_cpt(net, variable, "forward sweep")
        if variable not in assignment:
            condition = tuple(assignment[parent] for parent in parents)
            assignment[variable] = net.cpts[variable][condition][0]

    variables = net.variables
    return Outcome(variables, tuple(assignment[variable] for variable in variables))


def _require_complete_cpt(net: CPNet, variable: str, operation: str) -> None:
    # CPNet validates every row key, so the row count suffices to check completeness.
    expected = prod(len(net.domains[parent]) for parent in net.parents[variable])
    actual = len(net.cpts[variable])
    if actual != expected:
        raise ValueError(
            f"{variable}: {operation} requires a complete CPT (has {actual} of {expected} rows)"
        )


def get_rank(net: CPNet, candidates: Iterable[Outcome]) -> tuple[Outcome, ...]:
    """Order supplied outcomes from most to least preferred consistently with net.

    Apply the paired ordering queries of Boutilier et al., Section 4.1,
    Theorems 5–6, to a complete acyclic CP-net with strict local rankings.
    Among candidates eligible for the next position, choose the earliest one
    in input order. The result is a linear extension of strict dominance.
    """
    variables = net.variables
    for variable in variables:
        _require_complete_cpt(net, variable, "ranking")
    outcomes = tuple(outcome_values(net, candidate) for candidate in candidates)
    ordered = topological_indices(net)

    @cache
    def positions(variable, context):
        return {value: rank for rank, value in enumerate(net.cpts[variables[variable]][context])}

    constraints = nx.DiGraph()
    constraints.add_nodes_from(range(len(outcomes)))
    for i, j in combinations(range(len(outcomes)), 2):
        left, right = outcomes[i], outcomes[j]
        # Only differing variables whose ancestors all agree can certify an order.
        differing_subgraph = set()
        preferred = None
        for variable, parents in ordered:
            if any(parent in differing_subgraph for parent in parents):
                differing_subgraph.add(variable)
                continue
            if left[variable] == right[variable]:
                continue
            differing_subgraph.add(variable)
            context = tuple(left[parent] for parent in parents)
            rank = positions(variable, context)
            winner = i if rank[left[variable]] < rank[right[variable]] else j
            if preferred is not None and preferred != winner:
                break  # The two directions are both consistent with the CP-net.
            preferred = winner
        else:
            if preferred is not None:
                other = j if preferred == i else i
                constraints.add_edge(preferred, other)

    order = nx.lexicographical_topological_sort(constraints)
    return tuple(Outcome(variables, outcomes[i]) for i in order)


linear_extension = get_rank


def optimal_outcomes(
    net: CPNet,
    candidates: Iterable[Outcome] | None = None,
) -> tuple[Outcome, ...]:
    """Return the outcomes with no strict dominator among the candidates.

    With no candidates, a complete acyclic net can use a topological sweep.
    Incomplete nets require an explicit candidate collection. This interface is
    a placeholder.
    """
    raise NotImplementedError("optimal outcome search is not implemented")


def ordering_layers(
    net: CPNet,
    candidates: Iterable[Outcome],
) -> tuple[tuple[Outcome, ...], ...]:
    """Return successive sets of undominated candidates.

    An earlier layer can contain outcomes incomparable with ones in a later
    layer. This interface is a placeholder.
    """
    raise NotImplementedError("ordering candidates into layers is not implemented")
