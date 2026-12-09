from itertools import permutations, product
from unittest import TestCase

import networkx as nx

from paribus import CPNet, Outcome
from paribus.analysis import forward_sweep, get_dominance, get_rank
from paribus.analysis.dominance import DominanceStatus, dominance
from paribus.analysis.rank import linear_extension
from paribus.gencpnet import generate_cpnet


def induced_graph(net):
    """Build the small exhaustive reference graph without the search pruning."""
    graph = nx.DiGraph()
    variables = net.variables
    for values in product(*net.domains.values()):
        graph.add_node(values)
        assignment = dict(zip(variables, values))
        for i, variable in enumerate(variables):
            context = tuple(assignment[parent] for parent in net.parents[variable])
            ranking = net.cpts[variable].get(context)
            if ranking is not None:
                for value in ranking[:ranking.index(values[i])]:
                    graph.add_edge(values, values[:i] + (value,) + values[i + 1 :])
    return graph


class PreferenceAnalysis(TestCase):
    def setUp(self):
        self.travel = CPNet(
            domains={"hotel": ("downtown", "airport"), "arrival": ("morning", "night")},
            parents={"hotel": ("arrival",)},
            cpts={
                "arrival": {(): ("morning", "night")},
                "hotel": {
                    ("morning",): ("downtown", "airport"),
                    ("night",): ("airport", "downtown"),
                },
            },
        )
        self.start = self.travel.outcome({"arrival": "night", "hotel": "downtown"})
        self.target = self.travel.outcome({"arrival": "morning", "hotel": "airport"})

    def test_multistep_witness_and_limits(self):
        result = get_dominance(self.travel, self.target, self.start, return_witness=True)
        self.assertEqual(result.status, DominanceStatus.DOMINATES)
        self.assertEqual(
            tuple(outcome.values for outcome in result.witness),
            (("downtown", "night"), ("airport", "night"), ("airport", "morning")),
        )
        for limit in (0, 1):
            with self.subTest(limit=limit):
                self.assertEqual(
                    get_dominance(self.travel, self.target, self.start, max_expansions=limit).status,
                    DominanceStatus.INDETERMINATE,
                )
        self.assertEqual(
            get_dominance(self.travel, self.start, self.target).status,
            DominanceStatus.DOES_NOT_DOMINATE,
        )
        self.assertEqual(
            get_dominance(self.travel, self.start, self.start, max_expansions=0).status,
            DominanceStatus.DOES_NOT_DOMINATE,
        )
        with self.assertRaisesRegex(ValueError, "nonnegative"):
            get_dominance(self.travel, self.target, self.start, max_expansions=-1)

    def test_missing_rule_blocks_flips_and_ranking_requires_complete_tables(self):
        incomplete = CPNet(
            self.travel.domains,
            self.travel.parents,
            {
                "arrival": self.travel.cpts["arrival"],
                "hotel": {("morning",): ("downtown", "airport")},
            },
        )
        self.assertEqual(
            get_dominance(incomplete, self.target, self.start).status,
            DominanceStatus.DOES_NOT_DOMINATE,
        )
        with self.assertRaisesRegex(ValueError, "hotel: ranking requires a complete CPT"):
            get_rank(incomplete, [self.start, self.target])

    def test_normalizes_outcomes_and_validates_domains(self):
        reversed_target = Outcome(("arrival", "hotel"), ("morning", "airport"))
        self.assertEqual(get_rank(self.travel, [self.start, reversed_target]), (self.target, self.start))
        self.assertEqual(get_dominance(self.travel, reversed_target, self.start).status,
                         DominanceStatus.DOMINATES)
        invalid = Outcome(("arrival", "hotel"), ("morning", "cabin"))
        for operation in (
            lambda: get_rank(self.travel, [invalid]),
            lambda: get_dominance(self.travel, invalid, self.start),
        ):
            with self.assertRaisesRegex(ValueError, "outside its domain"):
                operation()
        self.assertIs(dominance, get_dominance)
        self.assertIs(linear_extension, get_rank)

    def test_rank_respects_input_order_for_eligible_incomparable_candidates(self):
        net = CPNet({"a": (0, 1), "b": (0, 1)}, cpts={"a": {(): (1, 0)}, "b": {(): (1, 0)}})
        bottom, left, right, top = (Outcome(net.variables, values) for values in product((0, 1), repeat=2))
        self.assertEqual(get_rank(net, iter([bottom, right, left, top])), (top, right, left, bottom))
        self.assertEqual(get_rank(net, [bottom, left, right, top]), (top, left, right, bottom))
        self.assertEqual(get_rank(net, []), ())

    def test_search_and_ranking_against_exhaustive_outcome_graphs(self):
        for n, domain_size, seed in ((4, 2, 42), (4, 2, 23), (3, 3, 17)):
            with self.subTest(n=n, domain_size=domain_size, seed=seed):
                net = generate_cpnet(n=n, max_indegree=2, domain_size=domain_size, seed=seed)
                graph = induced_graph(net)
                outcomes = [Outcome(net.variables, values) for values in graph]
                ranked = get_rank(net, reversed(outcomes))
                positions = {outcome: i for i, outcome in enumerate(ranked)}
                self.assertEqual(ranked[0], forward_sweep(net))
                self.assertEqual(set(ranked), set(outcomes))
                for better, worse in permutations(outcomes, 2):
                    expected = nx.has_path(graph, worse.values, better.values)
                    actual = get_dominance(net, better, worse).status
                    self.assertIs(
                        actual,
                        DominanceStatus.DOMINATES if expected else DominanceStatus.DOES_NOT_DOMINATE,
                    )
                    if expected:
                        self.assertLess(positions[better], positions[worse])
