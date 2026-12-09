"""Public interface for building CP-nets from user preference statements."""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass

from .model import CPNet, Value

__all__ = ["PreferenceStatement", "build_cpnet"]


@dataclass(frozen=True, slots=True)
class PreferenceStatement:
    """One local ranking for a variable under a named parent assignment."""

    variable: str
    condition: Mapping[str, Value]
    ranking: Sequence[Value]


def build_cpnet(
    domains: Mapping[str, Sequence[Value]],
    parents: Mapping[str, Sequence[str]],
    statements: Iterable[PreferenceStatement],
    *,
    allow_incomplete: bool = True,
) -> CPNet:
    """Normalize named conditions into CPT rows and validate the network.

    The builder will report duplicate or invalid rules in terms of the variable
    and its parent assignment. With allow_incomplete=False, every row must be
    supplied. This interface is a placeholder.
    """
    raise NotImplementedError("building CP-nets from preference statements is not implemented")
