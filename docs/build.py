"""Build documentation with the canonical notebooks from tutorials/."""

import argparse
import os
from pathlib import Path
from shutil import copy2, copytree, ignore_patterns
from tempfile import TemporaryDirectory

from sphinx.cmd.build import main as sphinx_build


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("builder", choices=("html", "linkcheck"), nargs="?", default="html")
    args = parser.parse_args()
    docs = Path(__file__).resolve().parent
    output = docs / "_build"
    os.environ.setdefault("MPLBACKEND", "Agg")
    if args.builder == "linkcheck":
        os.environ["PARIBUS_NOTEBOOK_EXECUTION"] = "off"

    with TemporaryDirectory(prefix="paribus-docs-") as temporary:
        source = Path(temporary) / "source"
        copytree(docs, source, ignore=ignore_patterns("_build", "__pycache__"))
        copytree(docs.parent / "src/paribus/io/schemas", source / "_static/schemas")
        for notebook in sorted((docs.parent / "tutorials").glob("*.ipynb")):
            copy2(notebook, source / "tutorials" / notebook.name)
        return sphinx_build([
            "-b", args.builder, "-W", "--keep-going",
            "-d", str(output / "doctrees" / args.builder),
            str(source), str(output / args.builder),
        ])


if __name__ == "__main__":
    raise SystemExit(main())
