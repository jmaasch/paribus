from itertools import product
from unittest import TestCase

import networkx as nx

from paribus import CPNet, Outcome
from paribus.analysis.rank import forward_sweep


class ForwardSweep(TestCase):
    def setUp(self):
        # The child comes first in variable order, and its parent order is
        # opposite the declaration order of the roots.
        self.net = CPNet(
            domains={"trip": ("walk", "bus", "bike"), "light": (0, 1), "sky": ("sun", "rain")},
            parents={"trip": ("sky", "light")},
            cpts={
                "light": {(): (1, 0)},
                "sky": {(): ("sun", "rain")},
                "trip": {
                    ("sun", 0): ("walk", "bus", "bike"),
                    ("sun", 1): ("bike", "walk", "bus"),
                    ("rain", 0): ("bus", "bike", "walk"),
                    ("rain", 1): ("bus", "walk", "bike"),
                },
            },
        )

    def test_uses_parent_order_and_returns_network_order(self):
        self.assertEqual(
            forward_sweep(self.net), Outcome(("trip", "light", "sky"), ("bike", 1, "sun"))
        )

    def test_fixed_evidence_is_kept_even_when_locally_disfavored(self):
        evidence = {"sky": "rain", "trip": "walk"}
        result = forward_sweep(self.net, evidence)
        self.assertEqual(result.values, ("walk", 1, "rain"))
        self.assertEqual(evidence, {"sky": "rain", "trip": "walk"})

    def test_constrained_optimum_is_reachable_from_every_completion(self):
        result = forward_sweep(self.net, {"light": 0})
        outcomes = tuple(product(*self.net.domains.values()))
        improving = nx.DiGraph()
        completions = [outcome for outcome in outcomes if outcome[1] == 0]
        improving.add_nodes_from(completions)
        for trip, light, sky in completions:
            ranking = self.net.cpts["trip"][sky, light]
            for better_trip in ranking[:ranking.index(trip)]:
                improving.add_edge((trip, light, sky), (better_trip, light, sky))
            if sky == "rain":
                improving.add_edge((trip, light, sky), (trip, light, "sun"))
        self.assertEqual(nx.ancestors(improving, result.values), set(completions) - {result.values})

    def test_rejects_invalid_evidence(self):
        with self.assertRaisesRegex(ValueError, "unknown evidence variable"):
            forward_sweep(self.net, {"weather": "rain"})
        with self.assertRaisesRegex(ValueError, "outside its domain"):
            forward_sweep(self.net, {"trip": "car"})

    def test_rejects_incomplete_cpt_even_if_missing_row_is_off_the_sweep_path(self):
        cpts = {variable: dict(rows) for variable, rows in self.net.cpts.items()}
        del cpts["trip"]["rain", 0]
        incomplete = CPNet(self.net.domains, self.net.parents, cpts)
        with self.assertRaisesRegex(ValueError, "trip: .*complete CPT .*3 of 4"):
            forward_sweep(incomplete, {"sky": "sun"})
