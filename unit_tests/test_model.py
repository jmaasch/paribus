from itertools import product
import random
from unittest import TestCase
from xml.etree import ElementTree as ET

from paribus import CPNet, ConditionalPreferenceNetwork, Outcome
from paribus.analysis.dominance import compare
from paribus.analysis.rank import optimal_outcomes, ordering_layers
from paribus.builder import PreferenceStatement, build_cpnet, generate_random_cpts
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


class RandomCPTs(TestCase):
    def test_samples_variables_and_builds_complete_tables_in_parent_order(self):
        domains = {"child": [1, 2, 3], "first": ["a", "b"], "second": ["c", "d"]}
        parents = {"child": ["second", "first"]}
        sample_sizes = set()
        retained_parent_counts = set()
        for seed in range(40):
            result = generate_random_cpts(seed, domains, parents)
            cpts, sampled_parents, sampled_domains = result
            self.assertEqual(result, generate_random_cpts(seed, domains, parents))
            self.assertTrue(cpts.keys() <= domains.keys())
            self.assertEqual(sampled_domains, {variable: tuple(domains[variable]) for variable in cpts})
            sample_sizes.add(len(cpts))
            expected_parents = {
                variable: tuple(parent for parent in parents.get(variable, ()) if parent in cpts)
                for variable in cpts
            }
            self.assertEqual(sampled_parents, expected_parents)
            for variable, table in cpts.items():
                parent_domains = [domains[parent] for parent in sampled_parents[variable]]
                self.assertEqual(list(table), list(product(*parent_domains)))
                for ranking in table.values():
                    self.assertCountEqual(ranking, domains[variable])
            if "child" in cpts:
                retained_parent_counts.add(len(sampled_parents["child"]))
            CPNet(sampled_domains, sampled_parents, cpts)
        self.assertEqual(sample_sizes, {1, 2, 3})
        self.assertEqual(retained_parent_counts, {0, 1, 2})
        self.assertEqual(domains["child"], [1, 2, 3])
        self.assertEqual(parents, {"child": ["second", "first"]})

    def test_defaults_apply_independently(self):
        default_result = generate_random_cpts(seed=9)
        default_cpts, default_parents, default_domains = default_result
        self.assertEqual(default_result, generate_random_cpts(seed=9))
        self.assertTrue(default_cpts)
        CPNet(default_domains, default_parents, default_cpts)
        root_cpts, root_parents, root_domains = generate_random_cpts(seed=9, parents={})
        self.assertEqual(root_parents, dict.fromkeys(root_cpts, ()))
        self.assertEqual(root_domains, default_domains)
        for table in root_cpts.values():
            self.assertEqual(list(table), [()])
        cpts, sampled_parents, sampled_domains = generate_random_cpts(
            seed=9, domains={"arrival_time": ["morning"]}
        )
        self.assertEqual(cpts, {"arrival_time": {(): ("morning",)}})
        self.assertEqual(sampled_parents, {"arrival_time": ()})
        self.assertEqual(sampled_domains, {"arrival_time": ("morning",)})

    def test_unseeded_generation_leaves_global_random_state_unchanged(self):
        original_state = random.getstate()
        generate_random_cpts(domains={"a": [1, 2], "b": [3, 4]}, parents={})
        self.assertEqual(random.getstate(), original_state)

    def test_exact_sample_size_and_all_variables(self):
        domains = {"weather": ("sun", "rain"), "travel": ("walk", "bus"), "day": (1, 2)}
        parents = {"travel": ("day", "weather")}
        for size in range(len(domains) + 1):
            with self.subTest(size=size):
                cpts, sampled_parents, sampled_domains = generate_random_cpts(
                    4, domains, parents, n_domains=size
                )
                self.assertEqual(len(cpts), size)
                self.assertTrue(cpts.keys() <= domains.keys())
                self.assertEqual(sampled_parents.keys(), cpts.keys())
                self.assertEqual(tuple(sampled_domains), tuple(cpts))
                for variable, table in cpts.items():
                    parent_domains = [domains[p] for p in parents.get(variable, ()) if p in cpts]
                    self.assertEqual(list(table), list(product(*parent_domains)))
                    for ranking in table.values():
                        self.assertCountEqual(ranking, domains[variable])

        all_result = generate_random_cpts(4, domains, parents, n_domains="all")
        all_cpts, all_parents, all_domains = all_result
        self.assertEqual(tuple(all_cpts), tuple(domains))
        self.assertEqual(
            all_result, generate_random_cpts(4, domains, parents, n_domains=len(domains))
        )
        self.assertEqual(all_parents, {"weather": (), "travel": ("day", "weather"), "day": ()})
        self.assertEqual(all_domains, domains)
        CPNet(all_domains, all_parents, all_cpts)

    def test_invalid_sample_sizes(self):
        for size in (-1, 3, "two"):
            with self.subTest(size=size), self.assertRaisesRegex(ValueError, "n_domains"):
                generate_random_cpts(domains={"a": (1,), "b": (2,)}, parents={}, n_domains=size)
        for size in (1.5, True):
            with self.subTest(size=size), self.assertRaisesRegex(TypeError, "n_domains"):
                generate_random_cpts(domains={"a": (1,), "b": (2,)}, parents={}, n_domains=size)

    def test_population_ranks_by_second_integer_and_city_type(self):
        small, medium, large, tied = (20, 40), (10, 100), (0, 500), (0, 100)
        domains = {
            "season": ("winter", "summer"),
            "city_type": ("urban", "suburban", "rural"),
            "population": (medium, large, small, tied),
        }
        parents = {"population": ("season", "city_type")}
        expected = {
            "urban": (large, medium, tied, small),
            "suburban": (small, medium, tied, large),
            "rural": (small, medium, tied, large),
        }
        expected_table = {
            (season, city): expected[city]
            for season, city in product(domains["season"], domains["city_type"])
        }
        for seed in (1, 5):
            cpts, sampled_parents, sampled_domains = generate_random_cpts(
                seed, domains, parents, n_domains="all"
            )
            self.assertEqual(cpts["population"], expected_table)
            CPNet(sampled_domains, sampled_parents, cpts)

    def test_population_handles_default_labels_and_missing_city_type(self):
        lower_first = ("pop <= 100k", "100k < pop <= 500k", "500k < pop <= 1M", "pop > 1M")
        all_cpts, _, _ = generate_random_cpts(seed=1, n_domains="all")
        population_cpt = all_cpts["population"]
        self.assertEqual(population_cpt[("urban",)], lower_first[::-1])
        self.assertEqual(population_cpt[("rural",)], lower_first)

        domains = {"city_type": ("urban",), "population": ((100, 200), (10, 20))}
        parents = {"population": ("city_type",)}
        cpts, sampled_parents, sampled_domains = generate_random_cpts(0, domains, parents, n_domains=1)
        self.assertEqual(cpts, {"population": {(): ((100, 200), (10, 20))}})
        self.assertEqual(sampled_parents, {"population": ()})
        self.assertEqual(sampled_domains, {"population": domains["population"]})

    def test_spaces_and_underscores_match_custom_and_default_parents(self):
        small, large = (10, 20), (100, 200)
        domains = {
            "city type": ("urban", "suburban"),
            "population": (small, large),
            "arrival_time": ("morning", "night"),
            "season": ("summer", "winter"),
        }
        parents = {"population": ("city_type",), "arrival time": ("season",)}
        result = generate_random_cpts(1, domains, parents, n_domains="all")
        cpts, sampled_parents, sampled_domains = result
        self.assertEqual(tuple(cpts), tuple(domains))
        self.assertEqual(cpts["population"], {("urban",): (large, small), ("suburban",): (small, large)})
        self.assertEqual(tuple(cpts["arrival_time"]), (("summer",), ("winter",)))
        self.assertEqual(sampled_parents["population"], ("city type",))
        self.assertEqual(sampled_parents["arrival_time"], ("season",))
        self.assertEqual(result, generate_random_cpts(1, domains, n_domains="all"))
        CPNet(sampled_domains, sampled_parents, cpts)

    def test_conflicting_variable_aliases_are_rejected(self):
        domains = {"city type": ("urban",), "city_type": ("rural",)}
        with self.assertRaisesRegex(ValueError, "ambiguous variable names"):
            generate_random_cpts(seed=1, domains=domains)

        domains = {"city type": ("urban",)}
        with self.assertRaisesRegex(ValueError, "parent list specified more than once"):
            generate_random_cpts(1, domains, parents={"city type": (), "city_type": ()})
