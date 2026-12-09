"""Interfaces for ranking outcomes under the CP-net dominance relation."""

from collections.abc import Iterable

from ..model import CPNet, Outcome

__all__ = ["linear_extension", "optimal_outcomes", "ordering_layers"]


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
