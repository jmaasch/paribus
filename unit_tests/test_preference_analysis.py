from contextlib import redirect_stdout
from io import StringIO
from itertools import islice, permutations, product
from unittest import TestCase
from unittest.mock import patch

import networkx as nx

from paribus import CPNet, Outcome
from paribus.analysis import (
    count_enumerate_outcomes,
    enumerate_outcomes,
    enumerate_outcomes_lazy,
    forward_sweep,
    get_dominance,
    get_rank,
)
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


class OutcomeEnumeration(TestCase):
    def test_count_prints_exact_totals_without_enumerating(self):
        sizes = (3, 4, 3, 3, 2, 3, 4, 4, 6)
        net = CPNet({f"v{i}": tuple(range(size)) for i, size in enumerate(sizes)})
        output = StringIO()
        with (
            redirect_stdout(output),
            patch("paribus.analysis.rank.product", side_effect=AssertionError),
            patch("paribus.analysis.rank.combinations", side_effect=AssertionError),
        ):
            self.assertEqual(count_enumerate_outcomes(net, verbose=False), (62_208, 1_934_886_528))
            self.assertEqual(output.getvalue(), "")
            self.assertEqual(count_enumerate_outcomes(net), (62_208, 1_934_886_528))
        self.assertIn("62,208", output.getvalue())
        self.assertIn("1,934,886,528", output.getvalue())
        self.assertEqual(count_enumerate_outcomes(CPNet({"v": (1,)}), False), (1, 0))

    def test_enumerates_all_assignments_even_with_incomplete_tables(self):
        net = CPNet({"hotel": ("a", "b"), "arrival": (1, 2, 3)})
        expected = {
            Outcome(("hotel", "arrival"), (hotel, arrival))
            for hotel in ("a", "b")
            for arrival in (1, 2, 3)
        }
        self.assertEqual(enumerate_outcomes(net), expected)
        with self.assertRaisesRegex(ValueError, "requires a complete CPT"):
            enumerate_outcomes(net, rank=True)

    def test_ranking_shuffles_ties_without_reordering_dominators(self):
        net = CPNet({"a": (0, 1), "b": (0, 1)}, cpts={"a": {(): (1, 0)}, "b": {(): (1, 0)}})
        with patch("paribus.analysis.rank.shuffle") as shuffle:
            first_order = enumerate_outcomes(net, rank=True)
            shuffle.assert_called_once()
        with patch("paribus.analysis.rank.shuffle", side_effect=list.reverse):
            reversed_order = enumerate_outcomes(net, rank=True)

        self.assertEqual(tuple(outcome.values for outcome in first_order),
                         ((1, 1), (0, 1), (1, 0), (0, 0)))
        self.assertEqual(tuple(outcome.values for outcome in reversed_order),
                         ((1, 1), (1, 0), (0, 1), (0, 0)))

    def test_pair_check_limit_stops_both_modes_before_enumerating(self):
        below_limit = CPNet({"v": tuple(range(141))})
        self.assertEqual(len(enumerate_outcomes(below_limit)), 141)

        above_limit = CPNet({"v": tuple(range(142))})
        with patch("paribus.analysis.rank.product", side_effect=AssertionError):
            for rank in (False, True):
                with self.subTest(rank=rank), self.assertWarnsRegex(UserWarning, "10,011.*10,000"):
                    self.assertIsNone(enumerate_outcomes(above_limit, rank=rank))


class LazyEnumeration(TestCase):
    def test_uses_cpt_order_in_each_parent_context_and_respects_dominance(self):
        net = CPNet(
            domains={"hotel": ("downtown", "airport"), "arrival": ("night", "morning")},
            parents={"hotel": ("arrival",)},
            cpts={
                "arrival": {(): ("morning", "night")},
                "hotel": {
                    ("morning",): ("downtown", "airport"),
                    ("night",): ("airport", "downtown"),
                },
            },
        )
        ordered = list(enumerate_outcomes_lazy(net))
        self.assertEqual(ordered[0], forward_sweep(net))
        self.assertEqual([outcome.values for outcome in ordered], [
            ("downtown", "morning"), ("airport", "morning"),
            ("airport", "night"), ("downtown", "night"),
        ])
        self.assertTrue(all(outcome.variables == net.variables for outcome in ordered))

        dependent = generate_cpnet(n=3, max_indegree=2, domain_size=3, seed=17)
        positions = {outcome.values: i for i, outcome in enumerate(enumerate_outcomes_lazy(dependent))}
        graph = induced_graph(dependent)
        self.assertEqual(positions.keys(), graph.nodes.keys())
        self.assertTrue(all(positions[better] < positions[worse] for worse, better in graph.edges))

    def test_can_take_a_prefix_of_an_enormous_outcome_space(self):
        net = CPNet(cpts={f"x{i}": {(): (1, 0)} for i in range(1_100)})
        best, second = islice(enumerate_outcomes_lazy(net), 2)
        self.assertEqual(best, forward_sweep(net))
        self.assertEqual(best.values, (1,) * 1_100)
        self.assertEqual(second.values, (1,) * 1_099 + (0,))

    def test_incomplete_cpt_is_rejected_before_yielding(self):
        net = CPNet(
            domains={"arrival": ("morning", "night"), "hotel": ("a", "b")},
            parents={"hotel": ("arrival",)},
            cpts={"arrival": {(): ("morning", "night")}, "hotel": {("morning",): ("a", "b")}},
        )
        with self.assertRaisesRegex(ValueError, "hotel: lazy enumeration requires a complete CPT"):
            next(enumerate_outcomes_lazy(net))
