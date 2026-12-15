"""Optimize and consistently order CP-net outcomes."""

from collections.abc import Iterable, Iterator, Mapping
from decimal import Decimal
from functools import cache
from graphlib import TopologicalSorter
from itertools import combinations, product
from math import comb, prod
from random import shuffle
from warnings import warn

import networkx as nx

from ..model import CPNet, Outcome, Value
from ._common import outcome_values, topological_indices

__all__ = [
    "count_enumerate_outcomes",
    "enumerate_outcomes",
    "enumerate_outcomes_lazy",
    "forward_sweep",
    "get_rank",
    "linear_extension",
    "optimal_outcomes",
    "ordering_layers",
]


def forward_sweep(net: CPNet, evidence: Mapping[str, Value] | None = None) -> Outcome:
    """Return the best outcome consistent with a partial assignment.

    Apply Boutilier et al. (2004), Section 3.1, to a complete acyclic CP-net
    with strict local rankings. Keep evidence fixed and choose the first
    value in each remaining variable's CPT row in topological order.
    The returned outcome uses the network's declared variable order.

    Raise ValueError for an incomplete CPT or evidence outside the network's
    variables or domains.

    Every variable declared in the network needs a complete CPT. When using
    `generate_random_cpts`, construct the network with the returned CPTs,
    sampled parents, and sampled domains.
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


def count_enumerate_outcomes(net: CPNet, verbose: bool = True) -> tuple[int, int]:
    r"""Return the numbers of complete outcomes and unordered outcome pairs.

    For a CP-net with variables :math:`X_1,\ldots,X_n`, let :math:`d_i` be the
    number of values in :math:`X_i`’s domain. ``count_enumerate_outcomes``
    returns ``(N, P)``, where:

    .. math::

        N=\prod_{i=1}^{n}d_i

    is the number of complete outcomes, since each outcome chooses one value
    per variable, and

    .. math::

        P=\binom{N}{2}=\frac{N(N-1)}{2}

    is the number of unordered pairs of distinct outcomes, one pair check
    per pair.

    For four binary variables, the function returns :math:`(16,120)`.

    Print both counts with thousands separators when verbose is true.
    """
    outcome_count = prod(len(domain) for domain in net.domains.values())
    pair_checks = comb(outcome_count, 2)
    if verbose:
        print(f"Total possible outcomes: {Decimal(outcome_count):,f}")
        print(f"Total pair checks: {Decimal(pair_checks):,f}")
    return outcome_count, pair_checks


def enumerate_outcomes(net: CPNet, rank: bool = False) -> set[Outcome] | tuple[Outcome, ...] | None:
    """Enumerate complete outcomes, optionally returning them in ranked order.

    Return a set by default or a best-first tuple with randomly ordered inputs
    for tie-breaking when rank is true. Ranking requires complete CPTs.

    If the number of unordered pairs exceeds 10,000, issue a UserWarning
    and return None before enumerating, even when rank is false. See
    :func:`count_enumerate_outcomes <paribus.analysis.count_enumerate_outcomes>`
    for the outcome and pair-count formulas.
    """
    _, pair_checks = count_enumerate_outcomes(net, verbose=False)
    if pair_checks > 10_000:
        warn(
            f"Enumeration skipped because {Decimal(pair_checks):,f} pair checks exceed the 10,000 limit.",
            UserWarning,
            stacklevel=2,
        )
        return None

    variables = net.variables
    outcomes = (Outcome(variables, values) for values in product(*net.domains.values()))
    if not rank:
        return set(outcomes)

    candidates = list(outcomes)
    shuffle(candidates)
    return get_rank(net, candidates)


def enumerate_outcomes_lazy(net: CPNet) -> Iterator[Outcome]:
    """Yield one dominance-consistent ordering of a complete CP-net.

    Traverse variables in topological order and try their values in preference
    order for the current parent assignment. The first outcome equals
    forward_sweep(net). Outcomes use the network's declared variable order.

    The iterator holds one branch of the traversal at a time. It raises
    ValueError on iteration if any CPT is incomplete. To estimate the size
    of the outcome space, see
    :func:`count_enumerate_outcomes <paribus.analysis.count_enumerate_outcomes>`.
    """
    variables = net.variables
    for variable in variables:
        _require_complete_cpt(net, variable, "lazy enumeration")

    order = tuple(TopologicalSorter(net.parents).static_order())
    assignment: dict[str, Value] = {}
    stack = [iter(net.cpts[order[0]][()])]
    while stack:
        depth = len(stack) - 1
        variable = order[depth]
        try:
            assignment[variable] = next(stack[-1])
        except StopIteration:
            stack.pop()
            del assignment[variable]
            continue

        if len(stack) == len(order):
            yield Outcome(variables, tuple(assignment[name] for name in variables))
        else:
            child = order[depth + 1]
            context = tuple(assignment[parent] for parent in net.parents[child])
            stack.append(iter(net.cpts[child][context]))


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
