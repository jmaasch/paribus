from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from xml.etree import ElementTree as ET

import networkx as nx

from paribus import (
    CPNetGenerator,
    count_cpnets,
    count_dags,
    dependency_layout,
    draw_cpnet,
    generate_dag,
    generate_outcome_pair,
)
from paribus.gencpnet.cli import main


class Counts(TestCase):
    def test_known_complete_counts(self):
        self.assertEqual([count_dags(n, 99) for n in range(1, 6)], [1, 3, 25, 543, 29281])
        self.assertEqual([count_cpnets(n, 99) for n in range(1, 5)], [2, 12, 488, 481776])
        self.assertEqual(count_dags(70, 0), 1)
        self.assertEqual(count_cpnets(4, 0, 3), 6**4)

    def test_bounded_counts_against_small_enumeration(self):
        possible_edges = [(u, v) for u in range(3) for v in range(3) if u != v]
        dags = 0
        nets = 0
        for present in product((False, True), repeat=len(possible_edges)):
            graph = nx.DiGraph()
            graph.add_nodes_from(range(3))
            graph.add_edges_from(edge for edge, include in zip(possible_edges, present) if include)
            if nx.is_directed_acyclic_graph(graph) and max(dict(graph.in_degree()).values()) <= 1:
                dags += 1
                # Binary CPTs have two rankings at a root, or two relevant
                # CPTs at a child (its two rankings have to differ).
                nets += 2**3
        self.assertEqual(count_dags(3, 1), dags)
        self.assertEqual(count_cpnets(3, 1), nets)

    def test_incomplete_weights_do_not_truncate_the_probability_to_zero(self):
        self.assertEqual(count_cpnets(1, incompleteness=0.2), 2)
        self.assertEqual(count_cpnets(2, 1, 2, 0.5), 20)


class Sampling(TestCase):
    def test_single_value_domains_only_have_one_outcome(self):
        self.assertEqual(count_cpnets(4, domain_size=1), 1)
        generator = CPNetGenerator(4, domain_size=1, seed=7)
        net = generator.generate()
        self.assertEqual(net.graph.number_of_edges(), 0)
        self.assertEqual(net.cpts["x1"], {(): (1,)})
        with self.assertRaisesRegex(ValueError, "distinct outcomes"):
            generator.query()

    def test_seeded_multivalued_incomplete_tables(self):
        generator = CPNetGenerator(7, max_indegree=2, domain_size=3, incompleteness=0.5, seed=14)
        samples = [generator.generate() for _ in range(3)]
        repeated = CPNetGenerator(7, 2, 3, 0.5, seed=14)
        saw_missing = False
        for net in samples:
            self.assertEqual(net.preference_xml(), repeated.generate().preference_xml())
            self.assertTrue(nx.is_directed_acyclic_graph(net.graph))
            for child, parents in net.parents.items():
                self.assertEqual(set(parents), set(net.graph.predecessors(child)))
                self.assertLessEqual(len(parents), 2)
                rows = net.cpts[child]
                for ranking in rows.values():
                    self.assertEqual(set(ranking), set(net.domain))
                assignments = list(product(net.domain, repeat=len(parents)))
                saw_missing |= len(rows) < len(assignments)
                for axis in range(len(parents)):
                    self.assertTrue(any(
                        rows.get(values) != rows.get(values[:axis] + (1,) + values[axis + 1:])
                        for values in assignments
                    ))
        self.assertTrue(saw_missing)

    def test_incompleteness_just_below_one(self):
        net = CPNetGenerator(4, 2, 3, 0.9999999999999999, seed=12).generate()
        self.assertGreater(net.graph.number_of_edges(), 0)
        for node in net.graph:
            if net.parents[node]:
                self.assertEqual(len(net.cpts[node]), 1)

    def test_large_domain_ranks_and_hamming_distance(self):
        net = CPNetGenerator(3, 1, 25, seed=1).generate()
        for rows in net.cpts.values():
            self.assertTrue(all(sorted(ranking) == list(range(1, 26)) for ranking in rows.values()))
        for distance in range(5):
            query = generate_outcome_pair(4, 3, distance, seed=12)
            if distance:
                self.assertEqual(query.hamming_distance, distance)
            else:
                self.assertGreater(query.hamming_distance, 0)


class Outputs(TestCase):
    def test_cli_counts_and_dataset(self):
        output = StringIO()
        with redirect_stdout(output):
            self.assertEqual(main(["-n", "3", "--count", "-q"]), 0)
        self.assertEqual(output.getvalue(), "488")

        with TemporaryDirectory() as out:
            argv = ["-g", "2", out, "-n", "3", "-t", "2", "-h", "3", "-i", ".05", "--seed", "3", "-q"]
            self.assertEqual(main(argv), 0)
            files = sorted(Path(out).glob("*.xml"))
            self.assertEqual(len(files), 6)
            net = Path(out, "cpnet_n3c2d2i5_0000.xml")
            spec = ET.parse(net).getroot()
            self.assertEqual(spec.tag, "PREFERENCE-SPECIFICATION")
            self.assertEqual(len(spec.findall("PREFERENCE-VARIABLE")), 3)

            query = ET.parse(Path(out, "dt_n3c2d2i05_0000_0000.xml")).getroot()
            self.assertEqual(query.findtext("PREFERENCE-SPECIFICATION-FILENAME"), net.name)
            self.assertEqual(query.findtext("QUERY-TYPE"), "DOMINANCE")
            outcomes = []
            for outcome in query.findall("OUTCOME"):
                outcomes.append([row.findtext("VALUATION") for row in outcome.findall("ASSIGNMENT")])
            self.assertEqual(list(map(len, outcomes)), [3, 3])
            self.assertTrue(all(a != b for a, b in zip(*outcomes)))
            original = net.read_bytes()
            with redirect_stderr(StringIO()):
                self.assertEqual(main(argv), 1)
            self.assertEqual(net.read_bytes(), original)

    def test_plotting_layouts_and_networkx_interop(self):
        from matplotlib import pyplot as plt

        graph = generate_dag(8, 2, seed=17)
        fig, axes = plt.subplots(1, 2)
        try:
            positions = dependency_layout(graph)
            self.assertTrue(all(positions[u][0] < positions[v][0] for u, v in graph.edges))
            nx.draw_networkx(graph, pos=positions, ax=axes[0])
            self.assertIs(draw_cpnet(graph, ax=axes[1], layout="spring", seed=42), axes[1])
            with TemporaryDirectory() as out:
                path = Path(out, "graph.png")
                fig.savefig(path)
                self.assertGreater(path.stat().st_size, 0)
        finally:
            plt.close(fig)
