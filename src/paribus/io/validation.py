"""Schema access and structural validation for version 1 documents."""

import json
import math
from importlib.resources import files

VERSION = "1.0.0"
SCHEMAS = files(__package__).joinpath("schemas", "v1")
TYPES = frozenset(
    p.name.removesuffix(".schema.json")
    for p in SCHEMAS.iterdir()
    if p.name.endswith(".schema.json")
)


def json_schema(object_type: str) -> dict:
    """Return a fresh copy of a bundled JSON Schema for an object type."""
    if object_type not in TYPES:
        raise ValueError(f"unsupported object_type {object_type!r}")
    return json.loads(SCHEMAS.joinpath(f"{object_type}.schema.json").read_text(encoding="utf-8"))


def validate_json(document: dict) -> None:
    """Check a document against its JSON Schema and the model's semantic rules.

    Install the validation extra for this explicit schema check. The ordinary
    readers perform model validation with the base installation.
    """
    from jsonschema import Draft202012Validator

    from .json import from_dict

    kind = envelope(document)
    validator = Draft202012Validator(json_schema(kind))
    error = next(validator.iter_errors(document), None)
    if error:
        raise ValueError(f"{error.json_path}: {error.message}")
    if kind == "outcome_stream":
        from .jsonl import _record_outcome

        _record_outcome(document)
    else:
        from_dict(document)


def fields(obj, required, optional=()):
    if not isinstance(obj, dict):
        raise TypeError("expected a JSON object")
    missing = set(required) - obj.keys()
    extra = obj.keys() - set(required) - set(optional)
    if missing or extra:
        raise ValueError(f"missing fields {sorted(missing)}, unexpected fields {sorted(extra)}")


def check_json(value):
    """Reject implicit conversions that would lose metadata or graph attributes."""
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str):
                raise TypeError("JSON object keys must be strings")
            check_json(item)
    elif isinstance(value, list):
        for item in value:
            check_json(item)
    elif isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("expected finite JSON numbers")
    elif value is not None and not isinstance(value, (str, int, bool)):
        raise ValueError(f"unsupported JSON value {value!r}")


def envelope(document):
    fields(document, ("schema_version", "object_type", "data"), ("metadata",))
    if document["schema_version"] != VERSION:
        raise ValueError(f"unsupported schema_version {document['schema_version']!r}")
    kind = document["object_type"]
    if not isinstance(kind, str) or kind not in TYPES:
        raise ValueError(f"unsupported object_type {kind!r}")
    if not isinstance(document.get("metadata", {}), dict) or not isinstance(document["data"], dict):
        raise TypeError("metadata and data must be JSON objects")
    check_json(document)
    return kind
