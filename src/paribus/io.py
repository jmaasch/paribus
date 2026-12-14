"""Convert outcomes to tables and export CP-nets and queries in CRISNER XML.

Based on the GenCPnet XML writers, copyright (c) 2015 Thomas E. Allen
and Cory Siler.
SPDX-License-Identifier: GPL-3.0-or-later
"""

from collections.abc import Iterable
from itertools import product
from pathlib import Path
from xml.etree import ElementTree as ET

from pandas import DataFrame

from .model import CPNet, DominanceQuery, Outcome

__all__ = [
    "outcomes_to_dataframe",
    "preference_xml",
    "query_xml",
    "write_preference_xml",
    "write_query_xml",
]


def outcomes_to_dataframe(outcomes: Iterable[Outcome]) -> DataFrame:
    """Return a DataFrame with one row per outcome and one column per variable.

    Rows follow the input iteration order, which is unspecified for sets.
    Columns follow the first outcome's variable order, and values in each
    row are aligned by variable name. Empty input produces an empty DataFrame
    with no columns.

    Raises
    ------
    ValueError
        If the outcomes assign different sets of variables.
    """
    iterator = iter(outcomes)
    first = next(iterator, None)
    if first is None:
        return DataFrame()

    columns = first.variables
    variables = set(columns)
    rows = [first.values]
    for outcome in iterator:
        assignment = dict(zip(outcome.variables, outcome.values))
        if assignment.keys() != variables:
            raise ValueError("all outcomes must assign the same variables")
        rows.append(tuple(assignment[variable] for variable in columns))

    return DataFrame(rows, columns=columns)


def _element(parent, tag, value):
    ET.SubElement(parent, tag).text = str(value)


def _xml_string(root):
    ET.indent(root)
    return ET.tostring(root, encoding="unicode") + "\n"


def _write_xml(path, xml):
    path = Path(path)
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(xml)
    return path


def preference_xml(net: CPNet) -> str:
    """Return a CRISNER preference specification."""
    root = ET.Element("PREFERENCE-SPECIFICATION")
    for variable, domain in net.domains.items():
        node = ET.SubElement(root, "PREFERENCE-VARIABLE")
        _element(node, "VARIABLE-NAME", variable)
        for value in domain:
            _element(node, "DOMAIN-VALUE", value)

    for variable_number, variable in enumerate(net.variables, start=1):
        parents = net.parents[variable]
        rows = net.cpts[variable]
        assignments = product(*(net.domains[parent] for parent in parents))
        for row_number, assignment in enumerate(assignments, start=1):
            if assignment not in rows:
                continue
            statement = ET.SubElement(root, "PREFERENCE-STATEMENT")
            _element(statement, "STATEMENT-ID", f"p{variable_number}_{row_number}")
            _element(statement, "PREFERENCE-VARIABLE", variable)
            for parent, value in zip(parents, assignment):
                _element(statement, "CONDITION", f"{parent}={value}")
            ranking = rows[assignment]
            for better, worse in zip(ranking, ranking[1:]):
                _element(statement, "PREFERENCE", f"{better}:{worse}")
    return _xml_string(root)


def write_preference_xml(net: CPNet, path: str | Path) -> Path:
    """Write a CRISNER preference specification to a new file."""
    return _write_xml(path, preference_xml(net))


def query_xml(query: DominanceQuery, cpnet_filename: str | Path) -> str:
    """Return a CRISNER dominance query referencing a CP-net basename."""
    root = ET.Element("PREFERENCE-QUERY")
    _element(root, "PREFERENCE-SPECIFICATION-FILENAME", Path(cpnet_filename).name)
    _element(root, "QUERY-TYPE", "DOMINANCE")
    for label, values in (("BETTER", query.better), ("WORSE", query.worse)):
        outcome = ET.SubElement(root, "OUTCOME")
        _element(outcome, "LABEL", label)
        for variable, value in zip(query.variables, values):
            assignment = ET.SubElement(outcome, "ASSIGNMENT")
            _element(assignment, "PREFERENCE-VARIABLE", variable)
            _element(assignment, "VALUATION", value)
    return _xml_string(root)


def write_query_xml(query: DominanceQuery, path: str | Path, cpnet_filename: str | Path) -> Path:
    """Write a CRISNER dominance query to a new file."""
    return _write_xml(path, query_xml(query, cpnet_filename))
