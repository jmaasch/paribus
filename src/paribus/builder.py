"""Build CP-net components from user-supplied variables and preferences."""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from itertools import product
from numbers import Integral
from random import Random
from typing import Literal

from .model import Assignment, CPNet, Ranking, Value

__all__ = ["PreferenceStatement", "build_cpnet", "generate_random_cpts"]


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


def generate_random_cpts(
    seed: int | None = None,
    domains: Mapping[str, Sequence[Value]] | None = None,
    parents: Mapping[str, Sequence[str]] | None = None,
    n_domains: int | Literal["all"] | None = None,
) -> dict[str, dict[Assignment, Ranking]]:
    """Sample variables and generate a complete CPT for each sampled variable.

    A missing domain or parent mapping uses the corresponding mapping from
    the custom travel tutorial. Default dependencies are restricted to the
    supplied domains when using a custom domain mapping.

    With `n_domains=None`, the sample size is uniform from one through the
    number of variables. Use `n_domains="all"` to keep every variable and its
    parents, or pass an integer from zero through the number of variables
    to sample exactly that many without replacement. Zero returns an empty
    CPT dictionary.

    Only dependencies between sampled variables are retained, in the original
    parent order. For each retained parent assignment, independently shuffle
    the variable's full domain to obtain its ranking. A variable with no
    retained parents has a single row keyed by `()`.

    An integer seed makes results reproducible for the same ordered inputs.
    With `seed=None`, Python initializes an independent random stream without
    a fixed seed. The input mappings and global random state are unchanged.
    """
    if domains is None:
        domains = {
            "climate": ("tropical", "temperate", "desert"),
            "season": ("fall", "winter", "spring", "summer"),
            "gdp": ("high income", "middle income", "low income"),
            "usd_strength": ("high", "medium", "low"),
            "language": ("english", "non-english"),
            "city_type": ("urban", "suburban", "rural"),
            "population": ("pop > 1M", "500k < pop <= 1M", "100k < pop <= 500k", "pop <= 100k"),
            "arrival_time": ("morning", "midday", "evening", "night"),
            "nature": ("beach", "mountains", "forest", "desert", "lakes", "none"),
        }
    if parents is None:
        travel_parents = {
            "usd_strength": ("gdp",),
            "population": ("city_type",),
            "arrival_time": ("season",),
            "nature": ("climate", "season"),
        }
        parents = {
            variable: tuple(parent for parent in ordered_parents if parent in domains)
            for variable, ordered_parents in travel_parents.items()
            if variable in domains
        }

    net = CPNet(domains=domains, parents=parents)
    rng = Random(seed)
    variables = net.variables
    total = len(variables)
    if n_domains is None:
        size = rng.randint(1, total)
    elif isinstance(n_domains, str):
        if n_domains != "all":
            raise ValueError('n_domains must be an integer, "all", or None')
        size = total
    elif isinstance(n_domains, Integral) and not isinstance(n_domains, bool):
        size = int(n_domains)
        if not 0 <= size <= total:
            raise ValueError(f"n_domains must be between 0 and {total}; got {size}")
    else:
        raise TypeError('n_domains must be an integer, "all", or None')

    if n_domains is not None and size == total:
        sampled = set(variables)
    else:
        sampled = set(rng.sample(variables, size))

    cpts = {}
    for variable in variables:
        if variable not in sampled:
            continue
        parent_domains = (net.domains[parent] for parent in net.parents[variable] if parent in sampled)
        table = {}
        for assignment in product(*parent_domains):
            ranking = list(net.domains[variable])
            rng.shuffle(ranking)
            table[assignment] = tuple(ranking)
        cpts[variable] = table
    return cpts
