"""Interfaces for testing strict dominance by improving flips."""

from dataclasses import dataclass
from enum import Enum

from ..model import CPNet, Outcome

__all__ = ["Comparison", "DominanceResult", "DominanceStatus", "compare", "dominance"]


class DominanceStatus(str, Enum):
    DOMINATES = "dominates"
    DOES_NOT_DOMINATE = "does_not_dominate"
    INDETERMINATE = "indeterminate"


@dataclass(frozen=True, slots=True)
class DominanceResult:
    """A directional result with an optional path from worse to better."""

    status: DominanceStatus
    witness: tuple[Outcome, ...] | None = None


class Comparison(str, Enum):
    BETTER = "better"
    WORSE = "worse"
    EQUAL = "equal"
    INCOMPARABLE = "incomparable"
    INDETERMINATE = "indeterminate"


def dominance(
    net: CPNet,
    better: Outcome,
    worse: Outcome,
    *,
    return_witness: bool = False,
    max_expansions: int | None = None,
) -> DominanceResult:
    """Test strict dominance using improving flips from worse to better.

    A missing CPT row supplies no improving flip. Reaching the expansion limit
    before deciding the query is indeterminate. This interface is a placeholder.
    """
    raise NotImplementedError("dominance testing is not implemented")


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
