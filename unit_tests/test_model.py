from unittest import TestCase
from xml.etree import ElementTree as ET

from paribus import CPNet, ConditionalPreferenceNetwork, Outcome
from paribus.analysis.dominance import compare
from paribus.analysis.rank import optimal_outcomes, ordering_layers
from paribus.builder import PreferenceStatement, build_cpnet
from paribus.gencpnet import generate_cpnet, generate_outcome_pair
from paribus.io import outcomes_to_dataframe, preference_xml, query_xml
from paribus.plot import dependency_layout


class SharedModel(TestCase):
    def setUp(self):
        self.domains = {"weather": ("sun", "rain"), "travel": ("walk", "bus", "bike")}
        self.parents = {"travel": ("weather",)}
        self.cpts = {
            "weather": {(): ("sun", "rain")},
            "travel": {("sun",): ("bike", "walk", "bus")},
        }
        self.net = CPNet(self.domains, self.parents, self.cpts)

    def test_infers_domains_and_order_from_cpts(self):
        cpts = {"travel": self.cpts["travel"], "weather": self.cpts["weather"]}
        for kwargs in ({}, {"domains": None}):
            with self.subTest(kwargs=kwargs):
                net = CPNet(parents=self.parents, cpts=cpts, **kwargs)
                self.assertEqual(net.variables, ("travel", "weather"))
                self.assertEqual(net.domains["travel"], ("bike", "walk", "bus"))
                self.assertEqual(net.domains["weather"], ("sun", "rain"))
                self.assertEqual(
                    net.outcome({"travel": "bus", "weather": "rain"}).values,
                    ("bus", "rain"),
                )

    def test_inferred_domains_validate_other_rows_and_parent_values(self):
        cpts = {
            "weather": self.cpts["weather"],
            "travel": {
                ("sun",): ("bike", "walk", "bus"),
                ("rain",): ("walk", "bus"),
            },
        }
        with self.assertRaisesRegex(ValueError, "travel.*ranking must order its domain"):
            CPNet(parents=self.parents, cpts=cpts)
        cpts["travel"] = {("snow",): ("bike", "walk", "bus")}
        with self.assertRaisesRegex(ValueError, "travel: invalid parent assignment"):
            CPNet(parents=self.parents, cpts=cpts)

    def test_empty_cpt_requires_an_explicit_domain(self):
        cpts = {"weather": self.cpts["weather"], "travel": {}}
        with self.assertRaisesRegex(ValueError, "travel: cannot infer a domain"):
            CPNet(parents=self.parents, cpts=cpts)
        net = CPNet(domains=self.domains, parents=self.parents, cpts=cpts)
        self.assertEqual(net.cpts["travel"], {})
        self.assertEqual(net.domains["travel"], ("walk", "bus", "bike"))

    def test_explicit_domain_rejects_values_omitted_from_every_ranking(self):
        cpts = {**self.cpts, "travel": {("sun",): ("bike", "bus")}}
        with self.assertRaisesRegex(ValueError, "travel.*ranking must order its domain"):
            CPNet(domains=self.domains, parents=self.parents, cpts=cpts)
        with self.assertRaisesRegex(ValueError, "requires at least one variable"):
            CPNet(domains={}, cpts=cpts)

    def test_network_uses_one_immutable_source_of_truth(self):
        self.cpts["travel"].clear()
        self.domains["weather"] = ("rain",)
        self.parents.clear()
        graph = self.net.graph
        graph.remove_edge("weather", "travel")
        self.assertTrue(self.net.graph.has_edge("weather", "travel"))
        self.assertEqual(self.net.parents["travel"], ("weather",))
        self.assertEqual(self.net.cpts["travel"][("sun",)], ("bike", "walk", "bus"))
        with self.assertRaises(TypeError):
            self.net.cpts["travel"][("rain",)] = ("bus", "walk", "bike")
        self.assertEqual(set(dependency_layout(self.net)), {"weather", "travel"})

    def test_validation_reports_the_invalid_rule_or_dependency(self):
        with self.assertRaisesRegex(ValueError, "acyclic"):
            CPNet(self.domains, {"travel": ("weather",), "weather": ("travel",)})
        with self.assertRaisesRegex(ValueError, "travel: invalid parent assignment"):
            CPNet(self.domains, self.parents, {"travel": {("snow",): ("bus", "walk", "bike")}})
        with self.assertRaisesRegex(ValueError, "travel.*ranking"):
            CPNet(self.domains, self.parents, {"travel": {("sun",): ("walk", "bus", "bus")}})
        with self.assertRaisesRegex(ValueError, "outside its domain"):
            self.net.outcome({"weather": "rain", "travel": "car"})

    def test_io_and_generator_use_the_shared_model(self):
        outcome = self.net.outcome({"travel": "bike", "weather": "sun"})
        self.assertEqual(outcome.variables, ("weather", "travel"))
        self.assertEqual(outcome.values, ("sun", "bike"))
        xml = ET.fromstring(preference_xml(self.net))
        self.assertEqual(xml.findtext(".//CONDITION"), "weather=sun")
        self.assertEqual(xml.findall("PREFERENCE-STATEMENT")[1].findtext("PREFERENCE"), "bike:walk")
        generated = generate_cpnet(3, seed=12)
        self.assertIs(type(generated), CPNet)
        self.assertIs(ConditionalPreferenceNetwork, CPNet)
        query = generate_outcome_pair(3, hamming_distance=1, seed=12)
        self.assertEqual(query_xml(query, "net.xml"), query.query_xml("net.xml"))
        self.assertEqual(query.better_outcome.values, query.better)

    def test_planned_operations_have_explicit_placeholders(self):
        better = self.net.outcome({"weather": "sun", "travel": "bike"})
        worse = self.net.outcome({"weather": "sun", "travel": "bus"})
        statement = PreferenceStatement("weather", {}, ("sun", "rain"))
        with self.assertRaises(NotImplementedError):
            build_cpnet(self.domains, self.parents, [statement])
        with self.assertRaises(NotImplementedError):
            compare(self.net, better, worse)
        for operation in (optimal_outcomes, ordering_layers):
            with self.subTest(operation=operation.__name__), self.assertRaises(NotImplementedError):
                operation(self.net, [better, worse])


class OutcomeDataFrame(TestCase):
    def test_set_outcomes_align_values_by_variable_name(self):
        outcomes = {
            Outcome(("weather", "distance"), ("sun", 4)),
            Outcome(("distance", "weather"), (2, "rain")),
        }
        frame = outcomes_to_dataframe(outcomes)
        self.assertEqual(tuple(frame.columns), next(iter(outcomes)).variables)
        self.assertEqual(
            frame.sort_values("distance").to_dict("records"),
            [{"weather": "rain", "distance": 2}, {"weather": "sun", "distance": 4}],
        )

    def test_empty_outcomes_and_inconsistent_variables(self):
        self.assertEqual(outcomes_to_dataframe(set()).shape, (0, 0))
        with self.assertRaisesRegex(ValueError, "same variables"):
            outcomes_to_dataframe({Outcome(("weather",), ("sun",)), Outcome(("distance",), (2,))})
