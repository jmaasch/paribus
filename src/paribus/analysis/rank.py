"""Optimize outcomes and define ranking interfaces for CP-nets."""

from collections.abc import Iterable, Mapping
from graphlib import TopologicalSorter
from math import prod

from ..model import CPNet, Outcome, Value

__all__ = ["forward_sweep", "linear_extension", "optimal_outcomes", "ordering_layers"]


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
        table = net.cpts[variable]
        # CPNet validates every row key, so the row count suffices to check completeness.
        expected_rows = prod(len(net.domains[parent]) for parent in parents)
        if len(table) != expected_rows:
            raise ValueError(
                f"{variable}: forward sweep requires a complete CPT "
                f"(has {len(table)} of {expected_rows} rows)"
            )
        if variable not in assignment:
            condition = tuple(assignment[parent] for parent in parents)
            assignment[variable] = table[condition][0]

    variables = net.variables
    return Outcome(variables, tuple(assignment[variable] for variable in variables))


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


def linear_extension(net: CPNet, candidates: Iterable[Outcome]) -> tuple[Outcome, ...]:
    """Return a total ordering consistent with strict dominance.

    Among candidates eligible for the next position, choose the earliest one
    in input order. This interface is a placeholder.
    """
    raise NotImplementedError("computing a linear extension is not implemented")
