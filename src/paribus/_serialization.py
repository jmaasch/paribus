"""Model convenience methods with lazy imports to avoid circular dependencies."""


class JSONSerializable:
    """Delegate JSON conversion to the shared codecs."""

    __slots__ = ()

    def to_dict(self, *, metadata=None):
        """Return a versioned JSON-compatible document."""
        from .io import to_dict

        return to_dict(self, metadata=metadata)

    def to_json(self, indent=2, *, metadata=None):
        """Return a JSON string. Use indent=None for compact text."""
        from .io import to_json

        return to_json(self, indent=indent, metadata=metadata)

    def write_json(self, path, indent=2, *, metadata=None):
        """Save a new UTF-8 JSON file."""
        from .io import write_json

        return write_json(self, path, indent=indent, metadata=metadata)

    @classmethod
    def from_dict(cls, document):
        """Reconstruct an object of this class from a versioned document."""
        from .io import from_dict

        obj = from_dict(document)
        if not isinstance(obj, cls):
            raise TypeError(f"expected {cls.__name__}, got {type(obj).__name__}")
        return obj

    @classmethod
    def from_json(cls, text):
        """Load a JSON string and verify the object type."""
        from .io.json import _parse

        return cls.from_dict(_parse(text))

    @classmethod
    def read_json(cls, path):
        """Load a JSON file and verify the object type."""
        from pathlib import Path

        return cls.from_json(Path(path).read_text(encoding="utf-8"))
