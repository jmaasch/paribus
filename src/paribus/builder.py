"""Build CP-net components from user-supplied variables and preferences."""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from itertools import product
from numbers import Integral
from random import Random
from typing import Literal

from ._serialization import JSONSerializable
from .model import Assignment, CPNet, Ranking, Value

__all__ = ["PreferenceStatement", "build_cpnet", "generate_random_cpts"]

_TRAVEL_POPULATION_UPPER_BOUNDS = {
    "pop > 1M": float("inf"),
    "500k < pop <= 1M": 1_000_000,
    "100k < pop <= 500k": 500_000,
    "pop <= 100k": 100_000,
}


@dataclass(frozen=True, slots=True)
class PreferenceStatement(JSONSerializable):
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


def _population_upper_bound(value: Value) -> int | float:
    if isinstance(value, tuple) and len(value) == 2 and all(
        isinstance(bound, Integral) and not isinstance(bound, bool) for bound in value
    ):
        return int(value[1])
    if isinstance(value, Integral) and not isinstance(value, bool):
        return int(value)
    if isinstance(value, str) and value in _TRAVEL_POPULATION_UPPER_BOUNDS:
        return _TRAVEL_POPULATION_UPPER_BOUNDS[value]
    raise ValueError(
        f"population: expected an integer, a pair of integers, or a built-in travel label; got {value!r}"
    )


def _variable_alias(name: str) -> str:
    if not isinstance(name, str) or not name:
        raise ValueError("variable names must be nonempty strings")
    return name.replace(" ", "_")


def generate_random_cpts(
    seed: int | None = None,
    domains: Mapping[str, Sequence[Value]] | None = None,
    parents: Mapping[str, Sequence[str]] | None = None,
    n_domains: int | Literal["all"] | None = None,
) -> tuple[
    dict[str, dict[Assignment, Ranking]],
    dict[str, tuple[str, ...]],
    dict[str, tuple[Value, ...]],
]:
    """Return the CPTs, parent mapping, and domains for a sample of variables.

    A missing domain or parent mapping uses the corresponding mapping from
    the custom travel tutorial. Default dependencies are restricted to the
    supplied domains when using a custom domain mapping.

    Spaces and underscores are interchangeable when matching names in
    `parents` to `domains`. All returned mappings use the original names from
    `domains`. Declare each variable with a single spelling.

    With `n_domains=None`, the sample size is uniform from one through the
    number of variables. Use `n_domains="all"` to keep every variable and its
    parents, or pass an integer from zero through the number of variables
    to sample exactly that many without replacement. Zero returns three empty
    dictionaries.

    Only dependencies between sampled variables are retained, in the original
    parent order. A variable with no retained parents has a single row keyed
    by `()`. Each row ranks the variable's full domain.

    Population rankings use the second integer of each population pair,
    the value itself for an integer, or the upper bound of a built-in travel
    label. Urban rows and rows without a retained `city_type` parent rank
    larger bounds first. Other city types rank smaller bounds first.
    Equal bounds follow the supplied domain order. For every
    other variable, each row's ranking is shuffled independently.

    An integer seed makes results reproducible for the same ordered inputs.
    With `seed=None`, Python initializes an independent random stream without
    a fixed seed. The input mappings and global random state are unchanged.

    Returns
    -------
    tuple
        `(cpts, sampled_parents, sampled_domains)`. The mappings contain
        the same variables. Each parent tuple preserves the retained parents'
        order. Each domain tuple preserves the original order of values.

    Notes
    -----
    Build the sampled network with
    `CPNet(domains=sampled_domains, parents=sampled_parents, cpts=cpts)`.
    Passing the full input domains declares unsampled variables as well.
    Their CPTs are empty, so forward sweep on that network raises an
    incomplete-CPT error. Use `n_domains="all"` to generate tables for every
    input variable.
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
    domain_names = {}
    for name in domains:
        alias = _variable_alias(name)
        if alias in domain_names:
            raise ValueError(f"ambiguous variable names {domain_names[alias]!r} and {name!r}")
        domain_names[alias] = name

    use_default_parents = parents is None
    if parents is None:
        parents = {
            "usd_strength": ("gdp",),
            "population": ("city_type",),
            "arrival_time": ("season",),
            "nature": ("climate", "season"),
        }

    resolved_parents = {}
    for child, ordered_parents in parents.items():
        variable = domain_names.get(_variable_alias(child), child)
        if use_default_parents and variable not in domains:
            continue
        if variable in resolved_parents:
            raise ValueError(f"{variable}: parent list specified more than once")
        declared_parents = tuple(
            domain_names.get(_variable_alias(parent), parent) for parent in ordered_parents
        )
        if use_default_parents:
            declared_parents = tuple(parent for parent in declared_parents if parent in domains)
        resolved_parents[variable] = declared_parents

    net = CPNet(domains=domains, parents=resolved_parents)
    city_type = domain_names.get("city_type")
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
    sampled_parents = {}
    for variable in variables:
        if variable not in sampled:
            continue
        retained_parents = tuple(parent for parent in net.parents[variable] if parent in sampled)
        sampled_parents[variable] = retained_parents
        assignments = product(*(net.domains[parent] for parent in retained_parents))
        if variable == "population":
            values = net.domains[variable]
            lower_first = tuple(sorted(values, key=_population_upper_bound))
            higher_first = tuple(sorted(values, key=_population_upper_bound, reverse=True))
            city_type_index = (
                retained_parents.index(city_type) if city_type in retained_parents else None
            )
            cpts[variable] = {
                assignment: higher_first
                if city_type_index is None or assignment[city_type_index] == "urban"
                else lower_first
                for assignment in assignments
            }
            continue

        table = {}
        for assignment in assignments:
            ranking = list(net.domains[variable])
            rng.shuffle(ranking)
            table[assignment] = tuple(ranking)
        cpts[variable] = table
    sampled_domains = {variable: net.domains[variable] for variable in cpts}
    return cpts, sampled_parents, sampled_domains
