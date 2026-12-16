"""Shared immutable data model for acyclic conditional preference networks."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
from types import MappingProxyType

import networkx as nx

from ._serialization import JSONSerializable

Value = str | int | tuple[int, int]
Assignment = tuple[Value, ...]
Ranking = tuple[Value, ...]


@dataclass(frozen=True, slots=True)
class Outcome(JSONSerializable):
    """A full assignment in the supplied variable order."""

    variables: tuple[str, ...]
    values: Assignment

    def __post_init__(self):
        variables, values = tuple(self.variables), tuple(self.values)
        if len(variables) != len(values) or len(set(variables)) != len(variables):
            raise ValueError("an outcome requires one value per distinct variable")
        object.__setattr__(self, "variables", variables)
        object.__setattr__(self, "values", values)


@dataclass(frozen=True, slots=True)
class CPNet(JSONSerializable):
    """An acyclic CP-net with ordered domains, parents, and local preferences.

    An explicit domain mapping defines the variable and domain order. If
    domains is omitted or None, the CPT mapping defines variable order and
    the first row of each table supplies its domain. Supply domains explicitly
    for variables with no specified row.

    CPT keys give parent values in the variable's declared parent order, with
    () used for a root. Each specified row must rank all of its variable's
    values, most preferred first. A missing row is unspecified.

    Every declared variable is included in the network. The model validates
    and stores read-only copies of CPTs, with an empty table for each
    declared variable whose CPT was omitted. Forward sweep requires complete
    CPTs for all declared variables. When building a sampled network from
    `generate_random_cpts`, pass the returned CPTs, parents, and domains together.
    """

    domains: Mapping[str, Sequence[Value]] | None = None
    parents: Mapping[str, Sequence[str]] = field(default_factory=dict)
    cpts: Mapping[str, Mapping[Assignment, Ranking]] = field(default_factory=dict)

    __hash__ = None

    def __post_init__(self):
        if self.domains is None:
            domains = {}
            for variable, rows in self.cpts.items():
                if not rows:
                    raise ValueError(
                        f"{variable}: cannot infer a domain from an empty CPT; provide domains"
                    )
                domains[variable] = tuple(next(iter(rows.values())))
        else:
            domains = {variable: tuple(values) for variable, values in self.domains.items()}
        if not domains:
            raise ValueError("a CP-net requires at least one variable")
        for variable, values in domains.items():
            if not isinstance(variable, str) or not variable:
                raise ValueError("variable names must be nonempty strings")
            if not values or len(set(values)) != len(values):
                raise ValueError(f"{variable}: domain values must be nonempty and distinct")

        for variable in self.parents.keys() | self.cpts.keys():
            if variable not in domains:
                raise ValueError(f"unknown variable {variable!r}")
        parents = {variable: tuple(self.parents.get(variable, ())) for variable in domains}
        for variable, ordered_parents in parents.items():
            if len(set(ordered_parents)) != len(ordered_parents):
                raise ValueError(
                    f"{variable}: duplicate parents or other misspecification; ensure that dictionary keys are tuples of strings"
                )
            for parent in ordered_parents:
                if parent not in domains:
                    raise ValueError(f"{variable}: unknown parent {parent!r}")
        try:
            TopologicalSorter(parents).prepare()
        except CycleError as exc:
            cycle = " -> ".join(exc.args[1])
            raise ValueError(f"dependencies must be acyclic ({cycle})") from exc

        cpts = {}
        domain_sets = {variable: set(values) for variable, values in domains.items()}
        for variable in domains:
            table = {}
            for assignment, ranking in self.cpts.get(variable, {}).items():
                assignment, ranking = tuple(assignment), tuple(ranking)
                ordered_parents = parents[variable]
                if len(assignment) != len(ordered_parents) or any(
                    value not in domain_sets[parent]
                    for parent, value in zip(ordered_parents, assignment)
                ):
                    raise ValueError(f"{variable}: invalid parent assignment {assignment!r}")
                if len(ranking) != len(domains[variable]) or set(ranking) != domain_sets[variable]:
                    raise ValueError(f"{variable} at {assignment!r}: ranking must order its domain")
                table[assignment] = ranking
            cpts[variable] = MappingProxyType(table)

        object.__setattr__(self, "domains", MappingProxyType(domains))
        object.__setattr__(self, "parents", MappingProxyType(parents))
        object.__setattr__(self, "cpts", MappingProxyType(cpts))

    @property
    def variables(self) -> tuple[str, ...]:
        return tuple(self.domains)

    @property
    def domain(self) -> tuple[Value, ...]:
        """Return the common domain of a homogeneous network."""
        common = next(iter(self.domains.values()))
        if any(values != common for values in self.domains.values()):
            raise ValueError("this CP-net has per-variable domains; use .domains")
        return common

    @property
    def graph(self) -> nx.DiGraph:
        """Return an independent NetworkX graph with parent-to-child edges."""
        graph = nx.DiGraph()
        graph.add_nodes_from(self.domains)
        graph.add_edges_from(
            (parent, child) for child, parents in self.parents.items() for parent in parents
        )
        return graph

    def outcome(self, assignments: Mapping[str, Value]) -> Outcome:
        """Validate an assignment and put its values into network order."""
        if assignments.keys() != self.domains.keys():
            raise ValueError("an outcome must assign exactly the variables in the CP-net")
        for variable, value in assignments.items():
            if value not in self.domains[variable]:
                raise ValueError(f"{variable}: outcome value {value!r} is outside its domain")
        return Outcome(self.variables, tuple(assignments[variable] for variable in self.variables))

    def preference_xml(self) -> str:
        """Return this network as a CRISNER preference specification."""
        from .io import preference_xml

        return preference_xml(self)

    def write_xml(self, path: str | Path) -> Path:
        """Write the CRISNER preference specification to a new file."""
        from .io import write_preference_xml

        return write_preference_xml(self, path)


ConditionalPreferenceNetwork = CPNet


@dataclass(frozen=True, slots=True)
class DominanceQuery(JSONSerializable):
    """An ordered pair of proposed outcomes. It does not assert dominance."""

    variables: tuple[str, ...]
    better: Assignment
    worse: Assignment

    def __post_init__(self):
        better = Outcome(self.variables, self.better)
        worse = Outcome(better.variables, self.worse)
        object.__setattr__(self, "variables", better.variables)
        object.__setattr__(self, "better", better.values)
        object.__setattr__(self, "worse", worse.values)

    @property
    def better_outcome(self) -> Outcome:
        return Outcome(self.variables, self.better)

    @property
    def worse_outcome(self) -> Outcome:
        return Outcome(self.variables, self.worse)

    @property
    def hamming_distance(self) -> int:
        return sum(a != b for a, b in zip(self.better, self.worse))

    def query_xml(self, cpnet_filename: str | Path) -> str:
        """Return a CRISNER dominance query referencing a CP-net basename."""
        from .io import query_xml

        return query_xml(self, cpnet_filename)

    def write_xml(self, path: str | Path, cpnet_filename: str | Path) -> Path:
        """Write the CRISNER dominance query to a new file."""
        from .io import write_query_xml

        return write_query_xml(self, path, cpnet_filename)
