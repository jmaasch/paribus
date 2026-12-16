"""Round trips and invalid input at the public JSON API."""

import json
from importlib.util import find_spec
from itertools import islice
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless

import networkx as nx

from paribus import CPNet, CPNetGenerator, DominanceQuery, Outcome
from paribus.analysis import (
    enumerate_outcomes,
    enumerate_outcomes_lazy,
    forward_sweep,
    get_dominance,
)
from paribus.analysis.dominance import DominanceResult, DominanceStatus
from paribus.builder import PreferenceStatement, generate_random_cpts
from paribus.io import (
    CPT,
    from_dict,
    from_json,
    json_schema,
    read_json,
    read_jsonl,
    to_dict,
    to_json,
    validate_json,
    write_cpt_json,
    write_json,
    write_jsonl,
)


class JSONTests(TestCase):
    def setUp(self):
        self.net = CPNet(
            {"city type": ("urban", "rural"), "population": ((0, 100), (100, 300))},
            {"population": ("city type",)},
            {
                "city type": {(): ("urban", "rural")},
                "population": {
                    ("urban",): ((100, 300), (0, 100)),
                    ("rural",): ((0, 100), (100, 300)),
                },
            },
        )

    def test_network_roundtrip_and_sample(self):
        net = self.net
        restored = CPNet.from_json(net.to_json())
        self.assertEqual(restored, net)
        self.assertEqual(restored.variables, net.variables)
        self.assertEqual(forward_sweep(restored), forward_sweep(net))
        sample = generate_random_cpts(seed=4)
        cpts, parents, domains = sample
        self.assertEqual(from_json(to_json(sample)), CPNet(domains, parents, cpts))

    def test_missing_rows_parent_order_and_standalone_table(self):
        net = CPNet(
            {"city": ("Łódź", "東京"), "season": (1, "1"), "hotel": (0, 1)},
            {"hotel": ("season", "city")},
            {"hotel": {("1", "東京"): (1, 0)}},
        )
        document = net.to_dict()
        self.assertEqual(document["data"]["cpts"]["season"], [])
        condition = document["data"]["cpts"]["hotel"][0]["condition"]
        self.assertEqual(condition, {"season": "1", "city": "東京"})
        self.assertEqual(from_json(json.dumps(document, sort_keys=True)), net)
        with TemporaryDirectory() as directory:
            path = write_cpt_json(net, "hotel", Path(directory) / "hotel.json")
            table = CPT.read_json(path)
            self.assertEqual(tuple(table.parent_domains), net.parents["hotel"])
            self.assertEqual(table.rows, net.cpts["hotel"])
            self.assertEqual(table, CPT.from_dict(table.to_dict()))

    def test_file_metadata_and_class_checks(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "net.json"
            self.net.write_json(path, metadata={"name": "東京"})
            self.assertEqual(read_json(path, with_metadata=True), (self.net, {"name": "東京"}))
            with self.assertRaises(FileExistsError):
                write_json(self.net, path)
            with self.assertRaises(TypeError):
                Outcome.read_json(path)

    def test_analysis_roundtrips(self):
        best = forward_sweep(self.net)
        worst = Outcome(best.variables, ("rural", (100, 300)))
        query = DominanceQuery(best.variables, best.values, worst.values)
        result = get_dominance(self.net, best, worst, return_witness=True)
        self.assertEqual(result.witness[0], worst)
        self.assertEqual(result.witness[-1], best)
        for obj in (
            best,
            query,
            result,
            DominanceResult(DominanceStatus.INDETERMINATE),
            PreferenceStatement("population", {"city type": "rural"}, ((0, 100), (100, 300))),
            enumerate_outcomes(self.net),
            enumerate_outcomes(self.net, rank=True),
            set(),
            (),
        ):
            with self.subTest(obj=obj):
                self.assertEqual(from_json(to_json(obj)), obj)
        self.assertEqual(to_json({best, worst}), to_json({worst, best}))

    def test_stream_is_lazy_and_atomic(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "outcomes.jsonl"
            outcomes = enumerate_outcomes_lazy(self.net)
            write_jsonl(islice(outcomes, 2), path)
            expected = list(islice(enumerate_outcomes_lazy(self.net), 2))
            self.assertEqual(list(read_jsonl(path)), expected)
            with path.open("a") as stream:
                stream.write("invalid\n")
            reader = read_jsonl(path)
            self.assertEqual(list(islice(reader, 2)), expected)
            with self.assertRaisesRegex(ValueError, "line 3"):
                next(reader)

            def failing():
                yield expected[0]
                raise RuntimeError("interrupted")

            other = path.with_name("interrupted.jsonl")
            with self.assertRaises(RuntimeError):
                write_jsonl(failing(), other)
            self.assertFalse(other.exists())

    def test_graphs(self):
        graph = self.net.graph
        graph.graph["title"] = "cities"
        graph.nodes["population"]["label"] = "population"
        outcomes = list(enumerate_outcomes_lazy(self.net))
        preferences = nx.DiGraph()
        preferences.add_edge(outcomes[1], outcomes[0], variable="population")
        for original in (graph, preferences):
            restored = from_json(to_json(original))
            self.assertTrue(nx.utils.graphs_equal(original, restored))

    def test_generator_and_counts(self):
        generator = CPNetGenerator(4, max_indegree=2, seed=5)
        restored = CPNetGenerator.from_json(generator.to_json())
        self.assertEqual(restored.generate(), generator.generate())
        for kind in ("dag_count", "cpnet_count"):
            number = 10**5000
            doc = to_dict(number, object_type=kind)
            self.assertIsInstance(doc["data"]["count"], str)
            self.assertEqual(from_dict(doc), number)
        self.assertEqual(from_json(to_json((8, 28))), (8, 28))
        with self.assertRaises(ValueError):
            to_json(12)

    def test_invalid_documents(self):
        doc = self.net.to_dict()
        with self.assertRaisesRegex(ValueError, "schema_version"):
            from_dict({**doc, "schema_version": "99"})
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            from_json('{"data": {}, "data": {}}')
        rows = doc["data"]["cpts"]["population"]
        rows.append(rows[0])
        with self.assertRaisesRegex(ValueError, "duplicate CPT condition"):
            from_dict(doc)
        rows.pop()
        rows[0]["ranking"] = ["invalid"]
        with self.assertRaisesRegex(ValueError, "domain"):
            from_dict(doc)
        with self.assertRaises(ValueError):
            to_json(self.net, metadata={"test": float("nan")})

    @skipUnless(find_spec("jsonschema"), "requires validation extra")
    def test_published_schemas(self):
        from jsonschema import Draft202012Validator

        for obj in (
            self.net,
            CPT.from_cpnet(self.net, "population"),
            self.net.graph,
            enumerate_outcomes(self.net),
            forward_sweep(self.net),
            (8, 28),
        ):
            doc = to_dict(obj)
            Draft202012Validator.check_schema(json_schema(doc["object_type"]))
            validate_json(doc)
        with self.assertRaises(ValueError):
            validate_json({**self.net.to_dict(), "data": {}})
