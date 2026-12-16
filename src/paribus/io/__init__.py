"""Read and write preference data, graphs, and analysis results."""

from .dataframe import outcomes_to_dataframe
from .json import (
    CPT,
    from_dict,
    from_json,
    read_json,
    to_dict,
    to_json,
    write_cpt_json,
    write_json,
)
from .jsonl import read_jsonl, write_jsonl
from .validation import json_schema, validate_json
from .xml import preference_xml, query_xml, write_preference_xml, write_query_xml

__all__ = [
    "CPT",
    "from_dict",
    "from_json",
    "json_schema",
    "outcomes_to_dataframe",
    "preference_xml",
    "query_xml",
    "read_json",
    "read_jsonl",
    "to_dict",
    "to_json",
    "validate_json",
    "write_cpt_json",
    "write_json",
    "write_jsonl",
    "write_preference_xml",
    "write_query_xml",
]
