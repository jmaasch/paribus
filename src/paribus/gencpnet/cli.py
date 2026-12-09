"""Command-line interface compatible with GenCPnet generation jobs."""

from argparse import ArgumentParser
from decimal import Decimal
from itertools import product
from pathlib import Path
import sys

from .. import __version__
from ..io import write_preference_xml, write_query_xml
from .generation import (
    CPNetGenerator,
    _bounds,
    _domain_size,
    _incompleteness,
    count_cpnets,
    count_dags,
)


def _parser():
    parser = ArgumentParser(
        description="Generate and count acyclic conditional preference networks.",
        add_help=False,
        allow_abbrev=False,
    )
    parser.add_argument("--help", action="help", help="show this help message and exit")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("-n", required=True, type=int, metavar="N", help="number of variables")
    parser.add_argument("-c", type=int, default=5, metavar="C", help="maximum indegree (default 5)")
    parser.add_argument("-d", type=int, default=2, metavar="D", help="common domain size (default 2)")
    parser.add_argument("-g", type=int, default=1, metavar="G", help="number of CP-nets (default 1)")
    parser.add_argument("-i", type=float, default=0.0, metavar="P",
                        help="probability a proposed CPT rule is missing (default 0)")
    parser.add_argument("-t", type=int, default=0, metavar="T",
                        help="number of dominance queries per CP-net (default 0)")
    parser.add_argument("-h", type=int, default=0, metavar="H",
                        help="Hamming distance of query outcomes (default 0 for unconstrained)")
    parser.add_argument("--count", action="store_true", help="print the number of CP-nets")
    parser.add_argument("--countdags", action="store_true", help="print the number of DAGs")
    parser.add_argument("-q", "--quiet", action="store_true", help="suppress progress and count labels")
    parser.add_argument("-V", "--verbose", action="store_true", help="print CPT and outcome details")
    parser.add_argument("--seed", type=int, metavar="SEED", help="seed the Python random stream")
    parser.add_argument("directory", nargs="?", type=Path, default=Path("."),
                        help="existing output directory (default current directory)")
    return parser


def _generate(args, bound):
    directory = args.directory
    if not directory.is_dir():
        raise NotADirectoryError(f"output directory does not exist or is not a directory: {directory}")
    dimensions = f"n{args.n}c{bound}d{args.d}"
    percent = int(100 * args.i)
    net_suffix = f"i{percent}" if args.i else ""
    query_suffix = f"i{percent:02d}" if args.i else ""

    if not args.quiet:
        print(f"Generating {args.g} random CP-nets.", file=sys.stderr)
    generator = CPNetGenerator(args.n, bound, args.d, args.i, seed=args.seed)
    for i in range(args.g):
        network = generator.generate()
        net_path = directory / f"cpnet_{dimensions}{net_suffix}_{i:04d}.xml"
        write_preference_xml(network, net_path)
        if args.verbose:
            print(net_path, file=sys.stderr)
            for variable in network.variables:
                parents = network.parents[variable]
                table = network.cpts[variable]
                rows = (
                    ":".join(map(str, table[key])) if key in table else "*"
                    for key in product(network.domain, repeat=len(parents))
                )
                print(f"  {variable} ({', '.join(parents)}) [ {' '.join(rows)} ]", file=sys.stderr)

        for j in range(args.t):
            query = generator.query(args.h)
            query_path = directory / f"dt_{dimensions}{query_suffix}_{i:04d}_{j:04d}.xml"
            write_query_xml(query, query_path, net_path.name)
            if args.verbose:
                print(f"{query_path}  {query.better}  {query.worse}", file=sys.stderr)
    if not args.quiet:
        print("Generation complete.", file=sys.stderr)


def _print_count(label, count, quiet):
    # Converting through Decimal supports counts above Python's int-to-str limit.
    digits = str(Decimal(count))
    if quiet:
        print(digits, end="")
    else:
        print(f"Number of {label}: {digits}")


def main(argv=None):
    parser = _parser()
    args = parser.parse_args(argv)
    try:
        _, bound = _bounds(args.n, args.c)
        _domain_size(args.d)
        _incompleteness(args.i)
        if not 0 <= args.h <= args.n:
            raise ValueError("Hamming distance must be in 0..n")
        if args.g < 0 or args.t < 0:
            raise ValueError("generation and query counts must be nonnegative")
        if args.d == 1 and args.g and args.t and not (args.count or args.countdags):
            raise ValueError("distinct outcomes require a domain size of at least 2")
    except ValueError as exc:
        parser.error(str(exc))

    if not args.quiet:
        print(f"Variables: {args.n}, maximum indegree: {bound}, domain size: {args.d}, "
              f"incompleteness: {args.i}", file=sys.stderr)
    try:
        if args.countdags:
            _print_count("DAGs", count_dags(args.n, bound), args.quiet)
        if args.count:
            _print_count("CP-nets", count_cpnets(args.n, bound, args.d, args.i), args.quiet)
        if not (args.countdags or args.count):
            _generate(args, bound)
    except (OSError, MemoryError, OverflowError) as exc:
        print(f"{parser.prog}: {exc or 'insufficient resources'}", file=sys.stderr)
        return 1
    return 0
