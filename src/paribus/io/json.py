"""Versioned codecs for CP-nets and their analysis results."""

import json
import os
import re
from collections.abc import Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from decimal import Decimal
from numbers import Integral
from pathlib import Path
from tempfile import TemporaryDirectory
from types import MappingProxyType

import networkx as nx

from .._serialization import JSONSerializable
from ..analysis.dominance import DominanceResult, DominanceStatus
from ..builder import PreferenceStatement
from ..gencpnet import CPNetGenerator
from ..model import Assignment, CPNet, DominanceQuery, Outcome, Ranking, Value
from .validation import VERSION, check_json, envelope, fields


@dataclass(frozen=True, slots=True)
class CPT(JSONSerializable):
    """A standalone conditional preference table with its ordered parent domains."""

    variable: str
    domain: tuple[Value, ...]
    parent_domains: Mapping[str, tuple[Value, ...]]
    rows: Mapping[Assignment, Ranking]

    def __post_init__(self):
        if self.variable in self.parent_domains:
            raise ValueError("a variable cannot be its own parent")
        net = CPNet(
            {**self.parent_domains, self.variable: self.domain},
            {self.variable: tuple(self.parent_domains)},
            {self.variable: self.rows},
        )
        object.__setattr__(self, "domain", net.domains[self.variable])
        parent_domains = {p: net.domains[p] for p in self.parent_domains}
        object.__setattr__(self, "parent_domains", MappingProxyType(parent_domains))
        object.__setattr__(self, "rows", net.cpts[self.variable])

    @classmethod
    def from_cpnet(cls, net: CPNet, variable: str):
        """Extract a single table and the domains needed to interpret it."""
        parents = {p: net.domains[p] for p in net.parents[variable]}
        return cls(variable, net.domains[variable], parents, net.cpts[variable])


def _integer(value):
    return isinstance(value, Integral) and not isinstance(value, bool)


def _encode(value):
    if isinstance(value, str):
        return value
    if _integer(value):
        return int(value)
    if isinstance(value, tuple) and len(value) == 2 and all(map(_integer, value)):
        return {"type": "int_pair", "value": list(map(int, value))}
    raise ValueError(f"invalid domain value {value!r}")


def _decode(value):
    if isinstance(value, dict):
        fields(value, ("type", "value"))
        pair = value["value"]
        if (
            value["type"] == "int_pair"
            and isinstance(pair, list)
            and len(pair) == 2
            and all(map(_integer, pair))
        ):
            return tuple(pair)
    elif isinstance(value, str) or _integer(value):
        return value
    raise ValueError(f"invalid encoded domain value {value!r}")


def _array(items):
    if not isinstance(items, list):
        raise TypeError("expected a JSON array")
    return items


def _names(names):
    names = tuple(_array(names))
    if not all(isinstance(name, str) and name for name in names) or len(set(names)) != len(names):
        raise ValueError("expected distinct nonempty variable names")
    return names


def _assignment(names, values):
    return dict(zip(names, map(_encode, values), strict=True))


def _values(names, assignment):
    fields(assignment, names)
    return tuple(_decode(assignment[name]) for name in names)


def _rows(parents, table):
    return [
        {"condition": _assignment(parents, context), "ranking": list(map(_encode, ranking))}
        for context, ranking in table.items()
    ]


def _table(parents, rows):
    result = {}
    for row in _array(rows):
        fields(row, ("condition", "ranking"))
        context = _values(parents, row["condition"])
        if context in result:
            raise ValueError(f"duplicate CPT condition {context!r}")
        result[context] = tuple(map(_decode, _array(row["ranking"])))
    return result


def _domains(domains):
    return {name: list(map(_encode, values)) for name, values in domains.items()}


def _read_domains(names, domains):
    fields(domains, names)
    return {name: tuple(map(_decode, _array(domains[name]))) for name in names}


def _outcome_rows(outcomes):
    if isinstance(outcomes, (set, frozenset)):
        outcomes = sorted(outcomes, key=lambda o: (o.variables, repr(o.values)))
    variables = list(outcomes[0].variables) if outcomes else []
    rows = []
    for outcome in outcomes:
        if list(outcome.variables) != variables:
            raise ValueError("outcome rows must share a common variable order")
        rows.append(list(map(_encode, outcome.values)))
    return variables, rows


def _read_outcomes(names, rows):
    return tuple(Outcome(names, tuple(map(_decode, _array(row)))) for row in _array(rows))


def _graph_data(graph, kind):
    if graph.is_multigraph() or not graph.is_directed():
        raise ValueError("expected a simple directed graph")
    induced = kind == "induced_preference_graph"
    if not induced and not nx.is_directed_acyclic_graph(graph):
        raise ValueError("dependency graph must be acyclic")
    ids = {}
    nodes = []
    for index, (node, attrs) in enumerate(graph.nodes(data=True)):
        if induced:
            if not isinstance(node, Outcome):
                raise ValueError("induced preference graph nodes must be outcomes")
            record = {
                "id": index,
                "variables": list(node.variables),
                "assignment": _assignment(node.variables, node.values),
            }
        else:
            if not isinstance(node, str) and not _integer(node):
                raise ValueError("dependency node IDs must be strings or integers")
            record = {"id": node if isinstance(node, str) else int(node)}
        ids[node] = record["id"]
        nodes.append({**record, "attributes": dict(attrs)})
    edges = [
        {"source": ids[u], "target": ids[v], "attributes": dict(attrs)}
        for u, v, attrs in graph.edges(data=True)
    ]
    data = {
        "directed": True,
        "multigraph": False,
        "graph": dict(graph.graph),
        "nodes": nodes,
        "edges": edges,
    }
    if induced:
        data["edge_direction"] = "worse_to_better"
    return data


def _read_graph(data, induced):
    required = ["directed", "multigraph", "graph", "nodes", "edges"]
    if induced:
        required.append("edge_direction")
    fields(data, required)
    if data["directed"] is not True or data["multigraph"] is not False:
        raise ValueError("expected a simple directed graph")
    if induced and data["edge_direction"] != "worse_to_better":
        raise ValueError("invalid preference graph edge direction")
    graph = nx.DiGraph()
    if not isinstance(data["graph"], dict):
        raise TypeError("expected graph attributes")
    graph.graph.update(data["graph"])
    ids = {}
    for record in _array(data["nodes"]):
        fields(record, ("id", "variables", "assignment") if induced else ("id",), ("attributes",))
        key = record["id"]
        if not isinstance(key, str) and not _integer(key):
            raise ValueError("invalid graph node ID")
        node = key
        if induced:
            names = _names(record["variables"])
            node = Outcome(names, _values(names, record["assignment"]))
        if key in ids or node in graph:
            raise ValueError("duplicate graph node")
        ids[key] = node
        graph.add_node(node)
        attributes = record.get("attributes", {})
        if not isinstance(attributes, dict):
            raise TypeError("expected a node attribute object")
        graph.nodes[node].update(attributes)
    for edge in _array(data["edges"]):
        fields(edge, ("source", "target"), ("attributes",))
        for key in (edge["source"], edge["target"]):
            if type(key) not in (str, int) or key not in ids:
                raise ValueError(f"unknown edge endpoint {key!r}")
        u, v = ids[edge["source"]], ids[edge["target"]]
        if graph.has_edge(u, v):
            raise ValueError("duplicate edge")
        graph.add_edge(u, v)
        attributes = edge.get("attributes", {})
        if not isinstance(attributes, dict):
            raise TypeError("expected an edge attribute object")
        graph.edges[u, v].update(attributes)
    if not induced and not nx.is_directed_acyclic_graph(graph):
        raise ValueError("dependency graph must be acyclic")
    return graph


def _count(value):
    if not _integer(value) or value < 0:
        raise ValueError("expected a nonnegative count")
    return format(Decimal(int(value)), "f")


def _read_count(text):
    if not isinstance(text, str) or not re.fullmatch("0|[1-9][0-9]*", text):
        raise ValueError("expected a decimal count string")
    return int(Decimal(text))


def _encode_object(obj, kind):
    if isinstance(obj, CPNet):
        return "cpnet", {
            "variables": list(obj.variables),
            "domains": _domains(obj.domains),
            "parents": {name: list(parents) for name, parents in obj.parents.items()},
            "cpts": {name: _rows(obj.parents[name], obj.cpts[name]) for name in obj.variables},
        }
    if isinstance(obj, CPT):
        return "cpt", {
            "variable": obj.variable,
            "domain": list(map(_encode, obj.domain)),
            "parents": list(obj.parent_domains),
            "parent_domains": _domains(obj.parent_domains),
            "rows": _rows(obj.parent_domains, obj.rows),
        }
    if isinstance(obj, PreferenceStatement):
        return "preference_statement", {
            "variable": obj.variable,
            "condition": _assignment(obj.condition, obj.condition.values()),
            "ranking": list(map(_encode, obj.ranking)),
        }
    if isinstance(obj, Outcome):
        return "outcome", {
            "variables": list(obj.variables),
            "assignment": _assignment(obj.variables, obj.values),
        }
    if isinstance(obj, DominanceQuery):
        return "dominance_query", {
            "variables": list(obj.variables),
            "better": _assignment(obj.variables, obj.better),
            "worse": _assignment(obj.variables, obj.worse),
        }
    if isinstance(obj, DominanceResult):
        names, rows = _outcome_rows(obj.witness or ())
        return "dominance_result", {
            "status": obj.status.value,
            "variables": names,
            "witness": rows if obj.witness is not None else None,
        }
    if isinstance(obj, CPNetGenerator):
        return "generator_config", {
            "n": obj.n,
            "max_indegree": obj.max_indegree,
            "domain_size": obj.domain_size,
            "incompleteness": obj.incompleteness,
            "seed": obj.seed,
        }
    if isinstance(obj, nx.Graph):
        if kind is None:
            kind = (
                "induced_preference_graph"
                if isinstance(next(iter(obj), None), Outcome)
                else "dependency_graph"
            )
        if kind not in ("dependency_graph", "induced_preference_graph"):
            raise ValueError("invalid graph object_type")
        return kind, _graph_data(obj, kind)
    if _integer(obj):
        if kind not in ("cpnet_count", "dag_count"):
            raise ValueError("specify object_type='cpnet_count' or 'dag_count' for integer counts")
        return kind, {"count": _count(obj)}
    if isinstance(obj, tuple) and len(obj) == 2 and all(map(_integer, obj)):
        return "outcome_counts", {"outcomes": _count(obj[0]), "pair_checks": _count(obj[1])}
    if isinstance(obj, tuple) and len(obj) == 3 and all(isinstance(item, Mapping) for item in obj):
        cpts, parents, domains = obj
        return _encode_object(CPNet(domains, parents, cpts), kind)
    if isinstance(obj, (set, frozenset, tuple, list)) and all(isinstance(o, Outcome) for o in obj):
        names, rows = _outcome_rows(obj)
        order = "unordered" if isinstance(obj, (set, frozenset)) else "best_first"
        return "outcomes", {"variables": names, "ordering": order, "outcomes": rows}
    raise TypeError(f"unsupported JSON export type {type(obj).__name__}")


def to_dict(obj, *, object_type=None, metadata=None) -> dict:
    """Build a version 1 document. Supply object_type for integer counts.

    A tuple from generate_random_cpts becomes a CP-net. Sets of outcomes
    are unordered and sequences represent best-first rankings. A generator
    exports its initial settings, including the seed.
    """
    kind, data = _encode_object(obj, object_type)
    if object_type is not None and kind != object_type:
        raise ValueError(f"expected {object_type}, got {kind}")
    document = {"schema_version": VERSION, "object_type": kind, "data": data}
    if metadata is not None:
        if not isinstance(metadata, Mapping):
            raise ValueError("metadata must be a mapping")
        document["metadata"] = dict(metadata)
    check_json(document)
    return document


def _decode_object(kind, data):
    if kind == "cpnet":
        fields(data, ("variables", "domains", "parents", "cpts"))
        names = _names(data["variables"])
        domains = _read_domains(names, data["domains"])
        fields(data["parents"], names)
        fields(data["cpts"], names)
        parents = {name: _names(data["parents"][name]) for name in names}
        tables = {name: _table(parents[name], data["cpts"][name]) for name in names}
        return CPNet(domains, parents, tables)
    if kind == "cpt":
        fields(data, ("variable", "domain", "parents", "parent_domains", "rows"))
        parents = _names(data["parents"])
        return CPT(
            data["variable"],
            tuple(map(_decode, _array(data["domain"]))),
            _read_domains(parents, data["parent_domains"]),
            _table(parents, data["rows"]),
        )
    if kind == "preference_statement":
        fields(data, ("variable", "condition", "ranking"))
        names = _names([data["variable"], *data["condition"]])
        ranking = tuple(map(_decode, _array(data["ranking"])))
        if not ranking or len(set(ranking)) != len(ranking):
            raise ValueError("expected a nonempty ranking of distinct values")
        return PreferenceStatement(
            names[0], dict(zip(names[1:], _values(names[1:], data["condition"]))), ranking
        )
    if kind == "outcome":
        fields(data, ("variables", "assignment"))
        names = _names(data["variables"])
        return Outcome(names, _values(names, data["assignment"]))
    if kind == "dominance_query":
        fields(data, ("variables", "better", "worse"))
        names = _names(data["variables"])
        return DominanceQuery(names, _values(names, data["better"]), _values(names, data["worse"]))
    if kind == "dominance_result":
        fields(data, ("status", "variables", "witness"))
        status = DominanceStatus(data["status"])
        names = _names(data["variables"])
        witness = data["witness"]
        if witness is not None:
            witness = _read_outcomes(names, witness)
            if status != DominanceStatus.DOMINATES or len(witness) < 2:
                raise ValueError("a witness requires dominance and at least two outcomes")
        return DominanceResult(status, witness)
    if kind == "outcomes":
        fields(data, ("variables", "ordering", "outcomes"))
        outcomes = _read_outcomes(_names(data["variables"]), data["outcomes"])
        if data["ordering"] == "best_first":
            return outcomes
        if data["ordering"] != "unordered" or len(set(outcomes)) != len(outcomes):
            raise ValueError("expected best_first or distinct unordered outcomes")
        return set(outcomes)
    if kind == "generator_config":
        fields(data, ("n", "domain_size", "max_indegree", "incompleteness", "seed"))
        if not all(_integer(data[key]) for key in ("n", "domain_size", "max_indegree")):
            raise ValueError("generator dimensions must be integers")
        if data["seed"] is not None and not _integer(data["seed"]):
            raise ValueError("seed must be an integer or null")
        if type(data["incompleteness"]) not in (float, int):
            raise ValueError("incompleteness must be a number")
        return CPNetGenerator(**data)
    if kind in ("dependency_graph", "induced_preference_graph"):
        return _read_graph(data, kind == "induced_preference_graph")
    if kind in ("cpnet_count", "dag_count"):
        fields(data, ("count",))
        return _read_count(data["count"])
    if kind == "outcome_counts":
        fields(data, ("outcomes", "pair_checks"))
        return _read_count(data["outcomes"]), _read_count(data["pair_checks"])
    raise ValueError("use read_jsonl for outcome_stream documents")


def from_dict(document: dict, *, with_metadata=False):
    """Rebuild a model or result. Use with_metadata=True to return (object, metadata)."""
    kind = envelope(document)
    try:
        obj = _decode_object(kind, document["data"])
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        raise ValueError(f"invalid {kind} data: {exc}") from exc
    if with_metadata:
        return obj, document.get("metadata", {})
    return obj


def to_json(obj, indent=2, *, object_type=None, metadata=None) -> str:
    """Serialize an object to Unicode JSON. Use indent=None for compact output."""
    document = to_dict(obj, object_type=object_type, metadata=metadata)
    return json.dumps(
        document,
        ensure_ascii=False,
        allow_nan=False,
        indent=indent,
        separators=(",", ":") if indent is None else None,
    )


def _unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def _parse(text):
    return json.loads(text, object_pairs_hook=_unique_keys)


def from_json(text: str, *, with_metadata=False):
    """Decode a document, rejecting duplicate keys and unsupported versions."""
    return from_dict(_parse(text), with_metadata=with_metadata)


@contextmanager
def _new_file(path):
    # Publish only after a successful write, without replacing an existing file.
    with TemporaryDirectory(dir=path.parent) as directory:
        pending = Path(directory) / "pending"
        with pending.open("x", encoding="utf-8", newline="\n") as stream:
            yield stream
        os.link(pending, path)


def write_json(obj, path, indent=2, *, object_type=None, metadata=None) -> Path:
    """Write a new UTF-8 JSON file. Existing paths raise FileExistsError."""
    path = Path(path)
    text = to_json(obj, indent, object_type=object_type, metadata=metadata)
    with _new_file(path) as stream:
        stream.write(text + "\n")
    return path


def read_json(path, *, with_metadata=False):
    """Load a UTF-8 document. Optionally return the object and its metadata."""
    return from_json(Path(path).read_text(encoding="utf-8"), with_metadata=with_metadata)


def write_cpt_json(net: CPNet, variable: str, path, indent=2, *, metadata=None) -> Path:
    """Write one standalone CPT including the ordered parent domains."""
    return write_json(CPT.from_cpnet(net, variable), path, indent, metadata=metadata)
