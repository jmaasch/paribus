"""Repeat the expanded reference-graph check outside unittest discovery."""

from itertools import permutations

import networkx as nx

from paribus import Outcome
from paribus.analysis import get_dominance, get_rank
from paribus.analysis.dominance import DominanceStatus
from paribus.gencpnet import generate_cpnet

from test_preference_analysis import induced_graph


def check_exhaustive_analysis():
    configurations = (
        (5, 3, 2, 0.0),
        (3, 2, 3, 0.0),
        (4, 2, 2, 0.4),
    )
    count = 0
    for seed in range(5):
        for n, bound, size, missing in configurations:
            net = generate_cpnet(n, bound, size, missing, seed=seed)
            graph = induced_graph(net)
            outcomes = [Outcome(net.variables, values) for values in graph]
            reachable = {
                outcome.values: nx.descendants(graph, outcome.values) for outcome in outcomes
            }
            positions = (
                {outcome: i for i, outcome in enumerate(get_rank(net, reversed(outcomes)))}
                if not missing else None
            )
            for better, worse in permutations(outcomes, 2):
                expected = better.values in reachable[worse.values]
                status = get_dominance(net, better, worse).status
                assert (status is DominanceStatus.DOMINATES) == expected, (
                    n, bound, size, missing, seed, better, worse, status
                )
                if positions is not None and expected:
                    assert positions[better] < positions[worse], (
                        n, bound, size, seed, better, worse
                    )
                count += 1
    print(f"Verified {count:,} directional queries across 15 exhaustive reference graphs.")


if __name__ == "__main__":
    check_exhaustive_analysis()
