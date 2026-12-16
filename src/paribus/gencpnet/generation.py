"""Count and sample labeled DAGs and CP-nets using the GenCPnet DAG codes.

Adapted from GenCPnet, copyright (c) 2015 Thomas E. Allen.
SPDX-License-Identifier: GPL-3.0-or-later
"""

from itertools import product
from math import comb, expm1, factorial, log, log1p
from operator import index
from random import Random

import networkx as nx
import numpy as np

from .._serialization import JSONSerializable
from ..model import CPNet, DominanceQuery


def variable_names(n):
    return tuple(f"x{i}" for i in range(1, n + 1))


def _bounds(n, max_indegree):
    n = index(n)
    if n < 1:
        raise ValueError("n must be at least 1")
    bound = 5 if max_indegree is None else index(max_indegree)
    return n, min(5 if bound < 0 else bound, n - 1)


def _domain_size(domain_size):
    domain_size = index(domain_size)
    if domain_size < 1:
        raise ValueError("domain size must be at least 1")
    return domain_size


def _incompleteness(incompleteness):
    incompleteness = float(incompleteness)
    if not 0 <= incompleteness < 1:
        raise ValueError("incompleteness must be in [0, 1)")
    return incompleteness


def _table_counts(bound, domain_size, incompleteness):
    """Compute the nondegenerate CPT weights by inclusion-exclusion."""
    rankings = factorial(domain_size)
    powers = [domain_size**k for k in range(bound + 1)]
    complete = [rankings**power for power in powers]
    numerator, denominator = incompleteness.as_integer_ratio()
    if numerator:
        # Scale the intended upstream mixture before applying inclusion-exclusion.
        # Dividing after the sum avoids truncating both probability coefficients.
        counts = [
            (denominator - numerator) * count + numerator * (rankings + 1)**power
            for count, power in zip(complete, powers)
        ]
    else:
        counts = complete
    return tuple(
        sum((-1)**(k - r) * comb(k, r) * counts[r] for r in range(k + 1)) // denominator
        for k in range(bound + 1)
    )


class _DAGCodes:
    """Count suffixes of codes whose previous parent sets use q labels."""

    def __init__(self, n, weights):
        self.n = n
        self.weights = weights
        self.bound = len(weights) - 1
        self._binomials = [
            [comb(m, k) for k in range(min(m, self.bound) + 1)]
            for m in range(n + 1)
        ]
        self._suffixes = [[] for _ in range(n + 1)]
        self._suffixes[n] = [1] * n
        for j in range(n - 1, 0, -1):
            self._suffixes[j] = [
                sum(weight for _, _, weight in self._transitions(j, q))
                for q in range(j)
            ]

    @property
    def count(self):
        return self.weights[0] * self._suffixes[1][0]

    def _transitions(self, j, q):
        for s in range(min(q, self.bound) + 1):
            for t in range(min(j - q, self.bound - s) + 1):
                # s labels come from earlier sets, t from their complement.
                choices = self._binomials[q][s] * self._binomials[self.n - q][t]
                yield s, t, self.weights[s + t] * choices * self._suffixes[j + 1][q + t]

    def sample(self, rng):
        prefix_unions = [set()]
        parent_sets = [()]
        labels = set(range(self.n))
        seen = set()
        for j in range(1, self.n):
            q = len(seen)
            ticket = rng.randrange(self._suffixes[j][q])
            for s, t, weight in self._transitions(j, q):
                if ticket < weight:
                    break
                ticket -= weight
            parents = rng.sample(sorted(seen), s) + rng.sample(sorted(labels - seen), t)
            parent_sets.append(tuple(sorted(parents)))
            seen = seen.union(parents)
            prefix_unions.append(seen)

        # Decode from right to left by removing the greatest available sink.
        remaining = labels.copy()
        nodes = [()] * self.n
        for parents, used in zip(reversed(parent_sets), reversed(prefix_unions)):
            sink = max(remaining - used)
            nodes[sink] = parents
            remaining.remove(sink)
        return nodes


def count_dags(n: int, max_indegree: int | None = None) -> int:
    """Count labeled acyclic directed graphs with the given indegree bound."""
    n, bound = _bounds(n, max_indegree)
    return _DAGCodes(n, (1,) * (bound + 1)).count


def count_cpnets(
    n: int,
    max_indegree: int | None = None,
    domain_size: int = 2,
    incompleteness: float = 0.0,
) -> int:
    """Count complete CP-nets or return the upstream experimental weighted count."""
    n, bound = _bounds(n, max_indegree)
    domain_size = _domain_size(domain_size)
    incompleteness = _incompleteness(incompleteness)
    return _DAGCodes(n, _table_counts(bound, domain_size, incompleteness)).count


def _graph(nodes, variables):
    graph = nx.DiGraph()
    graph.add_nodes_from(variables)
    graph.add_edges_from(
        (variables[parent], child)
        for child, parents in zip(variables, nodes)
        for parent in parents
    )
    return graph


def generate_dag(
    n: int, max_indegree: int | None = None, *, seed: int | None = None
) -> nx.DiGraph:
    """Sample a labeled DAG uniformly under the given indegree bound."""
    n, bound = _bounds(n, max_indegree)
    codes = _DAGCodes(n, (1,) * (bound + 1))
    return _graph(codes.sample(Random(seed)), variable_names(n))


def _ranking(code, domain):
    """Convert a zero-based permutation rank into a preference order."""
    digits = []
    for divisor in range(1, len(domain) + 1):
        code, digit = divmod(code, divisor)
        digits.append(digit)
    remaining = list(domain)
    return tuple(remaining.pop(digit) for digit in reversed(digits))


def _nondegenerate(rows, domain_size, parent_count):
    if not parent_count:
        return True
    # Keep arbitrary-size permutation ranks exact even when mixed with -1.
    dtype = np.int64 if factorial(domain_size) <= np.iinfo(np.int64).max else object
    table = np.asarray(rows, dtype=dtype).reshape((domain_size,) * parent_count)
    for axis in range(parent_count):
        by_parent_value = np.moveaxis(table, axis, 0)
        if not np.any(by_parent_value[1:] != by_parent_value[0]):
            return False
    return True


class CPNetGenerator(JSONSerializable):
    """Reuse one distribution and random stream to generate nets and queries."""

    def __init__(
        self,
        n: int,
        max_indegree: int | None = None,
        domain_size: int = 2,
        incompleteness: float = 0.0,
        *,
        seed: int | None = None,
    ):
        self.n, self.max_indegree = _bounds(n, max_indegree)
        self.domain_size = _domain_size(domain_size)
        self.incompleteness = _incompleteness(incompleteness)
        self.variables = variable_names(self.n)
        self.domain = tuple(range(1, self.domain_size + 1))
        self._ranking_count = factorial(self.domain_size)
        self.seed = seed
        self._rng = Random(seed)
        self._codes = _DAGCodes(
            self.n, _table_counts(self.max_indegree, self.domain_size, self.incompleteness)
        )
        self._rankings = {}

    def _sample_table(self, parent_count):
        rng = self._rng
        row_count = self.domain_size**parent_count
        missing = self.incompleteness
        log_missing = log(missing) if missing and parent_count else 0.0
        present_mass = -expm1(row_count * log_missing) if log_missing else 1.0
        while True:
            rows = []
            if present_mass < 0.5:
                # An all-missing table cannot depend on a parent. Draw the first
                # present row from a geometric distribution conditioned on it
                # being inside the table, then draw the subsequent rows normally.
                first = int(log1p(-rng.random() * present_mass) / log_missing)
                rows = [-1] * min(first, row_count - 1)
                rows.append(rng.randrange(self._ranking_count))
            rows.extend(
                -1 if missing and rng.random() < missing else rng.randrange(self._ranking_count)
                for _ in range(row_count - len(rows))
            )
            if _nondegenerate(rows, self.domain_size, parent_count):
                break
        table = {}
        for assignment, code in zip(product(self.domain, repeat=parent_count), rows):
            if code >= 0:
                if code not in self._rankings:
                    self._rankings[code] = _ranking(code, self.domain)
                table[assignment] = self._rankings[code]
        return table

    def generate(self) -> CPNet:
        """Sample a CP-net with a nondegenerate table for each node."""
        nodes = self._codes.sample(self._rng)
        return CPNet(
            domains=dict.fromkeys(self.variables, self.domain),
            parents={
                child: tuple(self.variables[parent] for parent in parents)
                for child, parents in zip(self.variables, nodes)
            },
            cpts={
                child: self._sample_table(len(parents))
                for child, parents in zip(self.variables, nodes)
            },
        )

    def query(self, hamming_distance: int = 0) -> DominanceQuery:
        """Sample a pair of distinct outcomes."""
        return _sample_query(self.variables, self.domain_size, hamming_distance, self._rng)


def generate_cpnet(
    n: int,
    max_indegree: int | None = None,
    domain_size: int = 2,
    incompleteness: float = 0.0,
    *,
    seed: int | None = None,
) -> CPNet:
    """Sample one CP-net. Reuse CPNetGenerator for multiple samples."""
    return CPNetGenerator(n, max_indegree, domain_size, incompleteness, seed=seed).generate()


def _sample_query(variables, domain_size, hamming_distance, rng):
    n = len(variables)
    distance = index(hamming_distance)
    if not 0 <= distance <= n:
        raise ValueError("Hamming distance must be in 0..n")
    if domain_size == 1:
        raise ValueError("distinct outcomes require a domain size of at least 2")
    better = tuple(rng.randint(1, domain_size) for _ in variables)
    if distance:
        worse = list(better)
        for i in rng.sample(range(n), distance):
            value = rng.randrange(1, domain_size)
            worse[i] = value + (value >= better[i])
        return DominanceQuery(variables, better, tuple(worse))
    worse = better
    while worse == better:
        worse = tuple(rng.randint(1, domain_size) for _ in variables)
    return DominanceQuery(variables, better, worse)


def generate_outcome_pair(
    n: int, domain_size: int = 2, hamming_distance: int = 0, *, seed: int | None = None
) -> DominanceQuery:
    """Sample a dominance query, with distance 0 meaning unconstrained."""
    n, _ = _bounds(n, None)
    return _sample_query(variable_names(n), _domain_size(domain_size), hamming_distance, Random(seed))
