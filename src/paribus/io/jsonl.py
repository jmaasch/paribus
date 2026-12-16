"""Stream ordered outcomes with one self-contained record per line."""

import json
from collections.abc import Iterable, Iterator
from pathlib import Path

from ..model import Outcome
from .json import _assignment, _names, _new_file, _parse, _values
from .validation import VERSION, envelope, fields


def write_jsonl(outcomes: Iterable[Outcome], path) -> Path:
    """Stream outcomes to a new JSON Lines file in input order, starting at rank 1."""
    path = Path(path)
    if path.exists():
        raise FileExistsError(path)
    with _new_file(path) as stream:
        for rank, outcome in enumerate(outcomes, 1):
            data = {
                "rank": rank,
                "variables": list(outcome.variables),
                "assignment": _assignment(outcome.variables, outcome.values),
            }
            record = {"schema_version": VERSION, "object_type": "outcome_stream", "data": data}
            stream.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")
    return path


def _record_outcome(record):
    if envelope(record) != "outcome_stream":
        raise ValueError("expected an outcome_stream record")
    data = record["data"]
    fields(data, ("rank", "variables", "assignment"))
    if type(data["rank"]) is not int or data["rank"] < 1:
        raise ValueError("expected a positive integer rank")
    names = _names(data["variables"])
    return Outcome(names, _values(names, data["assignment"]))


def read_jsonl(path) -> Iterator[Outcome]:
    """Yield outcomes lazily, checking sequential ranks and reporting the failing line."""
    with Path(path).open(encoding="utf-8") as stream:
        for line_number, text in enumerate(stream, 1):
            try:
                record = _parse(text)
                outcome = _record_outcome(record)
                if record["data"]["rank"] != line_number:
                    raise ValueError("unexpected rank")
            except (ValueError, TypeError) as exc:
                raise ValueError(f"line {line_number}: {exc}") from exc
            yield outcome
