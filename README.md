# paribus

`paribus` provides a shared data model for acyclic conditional preference
networks (CP-nets). It includes the GenCPnet 0.70 port for random generation,
exact counting of DAGs and complete CP-nets, and dominance-query sampling.
CRISNER XML export and NetworkX/Matplotlib plotting work with the shared model.
The builder and analysis modules currently provide interfaces for future algorithms. [GenCPnet](https://github.com/nmattei/GenCPnet)

## Table of contents

- [CP-net concepts](#cp-net-concepts)
- [Installation](#installation)
  - [Conda](#conda)
  - [Python virtual environment](#python-virtual-environment)
- [Command line](#command-line)
  - [Generate XML datasets](#generate-xml-datasets)
  - [Count without writing files](#count-without-writing-files)
- [Python modules](#python-modules)
- [GenCPnet Python API](#gencpnet-python-api)
  - [Visualize dependencies](#visualize-dependencies)
- [GenCPnet issues and proposed improvements](#gencpnet-issues-and-proposed-improvements)
- [Tests and attribution](#tests-and-attribution)

## CP-net concepts

Boutilier, Brafman, Domshlak, Hoos, and Poole formalized CP-nets as a way to
represent qualitative preferences *ceteris paribus*, meaning all other
variables are held fixed when comparing two values of a variable.
[*CP-nets: A Tool for Representing and Reasoning with Conditional Ceteris Paribus Preference Statements*, JAIR 21 (2004), 135–191](https://jair.org/index.php/jair/article/view/10368/24811).

![Travel example. Panel A shows an arrow from arrival time to hotel location and their preference tables. Panel B shows arrows from less preferred to more preferred combinations of arrival time and hotel location.](docs/figures/cpnet-travel.png)

**Figure 1.** A travel CP-net redrawn from the supplied example. Arrival time
is morning ($A_m$) or night ($A_n$). The hotel is downtown ($H_d$) or near the
airport ($H_a$).

- A **conditional preference network (CP-net)** consists of variables and their
  domains, a directed dependency graph, and a local preference table for each
  variable. An edge points from a parent to a variable whose local preferences
  can depend on that parent. In Figure 1A, the edge from arrival time $A$ to
  hotel location $H$ indicates that the preferred hotel can depend on when
  the traveler arrives.
- A **conditional preference table (CPT)** gives the preference order over a
  variable's values for each assignment of its parents in a complete CP-net.
  A variable with no parents has one unconditional row. In Figure 1A,
  $A_m \succ A_n$ means morning is preferred to night. The table for $H$
  prefers downtown after a morning arrival and the airport after a night arrival.
- An **induced preference graph** has one vertex per complete outcome, meaning
  an assignment of a value to every variable. Each edge represents an
  *improving flip* from one outcome to another. The flip changes one variable
  to a value preferred by its CPT while keeping every other value fixed. In Figure 1B, the arrow from
  $A_n \land H_d$ to $A_n \land H_a$ changes only the hotel. Following improving
  arrows gives a dominance comparison even when the endpoints differ on more
  than one variable. [Boutilier et al., Section 5](https://jair.org/index.php/jair/article/download/10368/24811/19177#page=23).

## Installation

Use Python 3.10 or newer. Run the installation commands from the repository
root.

### Conda

With Conda installed, create a dedicated environment and install Paribus into it.

```bash
conda create --name paribus python=3.12 pip
conda activate paribus
python -m pip install -e .
paribus --version
```

Conda provides Python and pip. The pip command installs Paribus from this
checkout along with NetworkX, NumPy, and Matplotlib.

### Python virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
paribus --version
```

On Windows, activate the virtual environment with
`.\.venv\Scripts\Activate.ps1` in PowerShell or run
`.\.venv\Scripts\python.exe -m pip install -e .` directly.

In either environment, use `python -m pip install .` for a regular installation.
Both install the `paribus`, `cpnets`, and `gencpnet` commands. Run
`paribus --help` for the available options. You can also run
`python -m paribus` with the same arguments.

## Command line

### Generate XML datasets

```bash
mkdir -p examples
paribus -n 6 -c 2 -d 3 -g 2 -t 3 -h 2 --seed 42 examples
```

This creates two CP-nets, `cpnet_n6c2d3_0000.xml` and
`cpnet_n6c2d3_0001.xml`, plus three query files per network, such as
`dt_n6c2d3_0000_0000.xml`. Each query references its specification by basename.
The two outcomes differ in exactly two variables. CRISNER uses the labels
`BETTER` and `WORSE` to identify the direction of the question. Sampling a
pair leaves the dominance question open.

Set `-i 0.20` to give each proposed CPT row a 20% chance of being unspecified.
For example, `paribus -n 6 -c 2 -d 3 -i 0.20 --seed 42 examples` writes
`cpnet_n6c2d3i20_0000.xml`. Rejection of tables with irrelevant parents can
change the observed missing fraction. Missing rows are omitted from the XML.
GenCPnet's filenames use a truncated percentage, padded to two digits in query
filenames only. The output directory must already exist. Existing files are
protected against overwriting, so use a fresh directory for each repeat run.

### Count without writing files

```bash
paribus -n 3 -c 2 --countdags --count
# Number of DAGs: 25
# Number of CP-nets: 488

paribus -n 5 -c 99 --count --quiet
# 157549032992
```

Use one count flag at a time with `--quiet` for scripting. Quiet mode prints
the raw digits without a trailing newline and preserves GenCPnet's concatenation
when both flags are present. DAG counts depend on the variable count and
indegree bound. Complete CP-net counts also depend on the domain size.

| Option | Meaning |
| --- | --- |
| `-n N` | Number of variables, at least 1. Required. |
| `-c C` | Maximum indegree, default 5. Values above `N - 1` are clamped to `N - 1`. A negative value uses the default. |
| `-d D` | Common domain size, at least 1. Dominance queries require at least 2. Default 2. |
| `-g G` | Number of CP-nets to generate. Default 1. |
| `-i P` | Probability of omitting each proposed rule, in `[0, 1)`. Default 0. |
| `-t T` | Dominance queries per CP-net. Default 0. |
| `-h H` | Hamming distance for outcome pairs. Use 1 through `N` for a fixed distance or 0 for any positive distance. Default 0. |
| `--count` | Print the CP-net count. With `-i > 0`, print the experimental weighted count described below. |
| `--countdags` | Print the labeled DAG count. |
| `--seed SEED` | Seed Python's random stream. Repeat the same command in a fresh directory to reproduce the data. |
| `-q`, `--quiet` | Suppress progress and count labels. |
| `-V`, `--verbose` | Print file paths, parent sets, preference rows, and sampled outcomes to standard error. |
| `--help`, `--version` | Show help or the Python package version. |
| `DIRECTORY` | Existing output directory. Default is the current directory. |

The port uses Python's random stream, regular XML indentation, and arbitrary-size
integer counts. Its output is compatible at the XML element level. A seed
reproduces a Python run with the same options and Python version.

## Python modules

| Module | Responsibility |
| --- | --- |
| `paribus.model` | Immutable `CPNet` and `Outcome` objects, structural validation, and a derived dependency graph. |
| `paribus.gencpnet` | GenCPnet counting and random sampling, including the stateful `CPNetGenerator`. |
| `paribus.builder` | `PreferenceStatement` input records and the planned `build_cpnet` function. |
| `paribus.analysis.dominance` | Planned `dominance` and `compare` functions, with result types for witness paths, incomparability, and interrupted searches. |
| `paribus.analysis.rank` | Planned `optimal_outcomes`, `ordering_layers`, and `linear_extension` functions. |
| `paribus.io` | CRISNER preference specification and dominance-query XML export. |
| `paribus.plot` | Dependency graph layouts and Matplotlib drawing. |

The builder and analysis functions raise `NotImplementedError`. You can
construct a network with the implemented `CPNet` constructor today. Give each
variable its own domain, list parents in CPT key order, and put the most
preferred value first in each ranking.

```python
from paribus import CPNet
from paribus.io import preference_xml

net = CPNet(
    domains={"weather": ("sun", "rain"), "travel": ("walk", "bus", "bike")},
    parents={"travel": ("weather",)},
    cpts={
        "weather": {(): ("sun", "rain")},
        "travel": {
            ("sun",): ("bike", "walk", "bus"),
            ("rain",): ("bus", "walk", "bike"),
        },
    },
)
outcome = net.outcome({"travel": "bike", "weather": "sun"})
assert outcome.values == ("sun", "bike")
xml = preference_xml(net)
```

For code migrating from the GenCPnet port, the existing public names are
available under `paribus`, and `ConditionalPreferenceNetwork` is an alias
for `CPNet`. If you instantiated the old model directly with a graph and a
common domain, supply `domains`, `parents`, and `cpts` to `CPNet`. The network
derives its variable order from `domains` and its graph from `parents`. The
`domain` convenience property remains available for homogeneous networks.

Future dominance search will treat a missing CPT row as supplying no improving
flip. A search that hits its budget before deciding returns an indeterminate
result. Ranking layers preserve incomparability, and the linear extension uses
the caller's candidate order to break ties among eligible outcomes.

## GenCPnet Python API

```python
from pathlib import Path

from paribus.gencpnet import (
    CPNetGenerator,
    count_cpnets,
    count_dags,
    generate_cpnet,
    generate_dag,
    generate_outcome_pair,
)

assert count_dags(3, max_indegree=2) == 25
assert count_cpnets(3, max_indegree=2, domain_size=2) == 488

dag = generate_dag(5, max_indegree=2, seed=10)
one_net = generate_cpnet(5, max_indegree=2, domain_size=3, seed=10)
one_query = generate_outcome_pair(5, domain_size=3, hamming_distance=2, seed=11)

# Reuse the distribution and random stream across a batch.
generator = CPNetGenerator(
    n=5, max_indegree=2, domain_size=3, incompleteness=0.2, seed=42
)
net = generator.generate()
query = generator.query(hamming_distance=2)
assert query.hamming_distance == 2

print(list(net.graph.edges))       # Each edge goes from a parent to a child.
print(net.parents["x1"])           # The order used in CPT assignment tuples.
print(net.cpts["x1"])              # Each ranking is most preferred first.
print(dict(zip(query.variables, query.better)))

out = Path("api-output")
out.mkdir(exist_ok=True)
spec = net.write_xml(out / "example.xml")
query.write_xml(out / "query.xml", spec)
```

Variables are labeled `x1` through `xN` and domain values are integers from
1 through `D`. For example, if `net.parents["x3"] == ("x1", "x2")`, the key
`(2, 1)` identifies the row for `x1=2` and `x2=1`. The key for a root is
the empty tuple. An assignment missing from a table has no specified ranking.
Use `net.preference_xml()` or `query.query_xml("example.xml")` when you need an
XML string. The domains, parent lists, and tables on a `CPNet` are read-only.
`net.graph` returns a fresh NetworkX graph for inspection or independent editing.

The number of rows in a table with `k` parents is `D**k`. Large domain sizes
and high indegree bounds increase the time and memory needed for CPTs and for
the exact integer counts. Begin with a small indegree bound when scaling the
number of variables. DAG-only counting and sampling avoid CPT costs.

### Visualize dependencies

Use the Matplotlib wrapper to save a dependency diagram or draw into an existing
axis. The default hierarchical layout puts earlier generations to the left.
The spring layout accepts a seed for reproducible positions.

```python
import matplotlib.pyplot as plt
from paribus.gencpnet import generate_cpnet
from paribus.plot import draw_cpnet

net = generate_cpnet(6, max_indegree=2, seed=42)
fig, axes = plt.subplots(1, 2, figsize=(9, 4))
draw_cpnet(net, ax=axes[0], node_color="#d1e7f0")
draw_cpnet(net, ax=axes[1], layout="spring", seed=42, node_color="#d1e7f0")
fig.savefig("dependencies.png", dpi=160, bbox_inches="tight")
plt.close(fig)
```

You can also pass the graph directly to NetworkX and use its drawing options.

```python
import matplotlib.pyplot as plt
import networkx as nx
from paribus.gencpnet import generate_dag
from paribus.plot import dependency_layout

graph = generate_dag(6, max_indegree=2, seed=42)
fig, ax = plt.subplots()
nx.draw_networkx(graph, pos=dependency_layout(graph), ax=ax, arrows=True)
ax.set_axis_off()
fig.savefig("dag.svg", bbox_inches="tight")
plt.close(fig)
```

On a headless machine, set `MPLBACKEND=Agg` before running a plotting script
that saves a figure.

## GenCPnet issues and proposed improvements

The observations below refer to GenCPnet 0.70 at commit
`abadff0011c971a4190137e6cb625b54819cefb4`.

- **Incomplete-mode arithmetic.** GMP 6.3 converts both fractional multipliers in
  `gamma()` to integers before multiplication. In a reference build,
  `-n 1 --count -i 0.2` returned zero and
  `-n 2 -c 0 --count -i 0.01` terminated during distribution initialization.
  The Python implementation evaluates the intended mixture of complete and
  missing-capable CPT counts using integer numerators, applies
  inclusion-exclusion, and rounds each CPT weight down once. The result is an
  experimental weighted count. For a future revision, expose the cardinality of
  incomplete CP-nets separately and derive graph weights from the chosen
  missingness model. [Upstream counting source](https://github.com/nmattei/GenCPnet/blob/abadff0011c971a4190137e6cb625b54819cefb4/gencpnet/netcount.cc)
- **Missingness model.** The guide describes `-i 0.60` as a probability of
  specifying a rule, while the code omits proposed rules with that probability.
  Rejecting a CPT whenever any parent is irrelevant changes the distribution of
  missing rows, especially at high probabilities. Complete mode is uniform
  over complete CP-nets. Incomplete mode preserves the intended weighted graph
  selection and independent omissions in proposed CPTs. At high omission
  rates, the port skips all-missing proposals for nodes with parents by
  conditioning the first present row to fall inside the table. A direct
  sampler conditional on every parent being relevant could also eliminate
  the remaining rejections. [Upstream guide](https://github.com/nmattei/GenCPnet/blob/abadff0011c971a4190137e6cb625b54819cefb4/doc/Gencpnet_guide.tex)
  [Upstream CPT sampler](https://github.com/nmattei/GenCPnet/blob/abadff0011c971a4190137e6cb625b54819cefb4/gencpnet/degen_multi.cc)
- **Count and sampling overhead.** The CLI builds CP-net generation tables even
  for DAG-only counts. The gamma initialization calls the counting function
  without storing the result, and graph transitions are converted to
  double-precision cumulative probabilities. The port calculates CPT weights
  once, uses a DAG-only recurrence when requested, and samples transitions
  with exact integer weights. [Upstream CLI](https://github.com/nmattei/GenCPnet/blob/abadff0011c971a4190137e6cb625b54819cefb4/gencpnet/main.cc)
  [Upstream counting source](https://github.com/nmattei/GenCPnet/blob/abadff0011c971a4190137e6cb625b54819cefb4/gencpnet/netcount.cc)
- **CPT relevance checks.** The upstream code allocates a full table of
  assignments and repeatedly copies filtered rows for pairs of parent values.
  To test one parent, comparing each slice with a fixed reference slice
  suffices. The port uses that comparison on a reshaped NumPy array.
  [Upstream CPT sampler](https://github.com/nmattei/GenCPnet/blob/abadff0011c971a4190137e6cb625b54819cefb4/gencpnet/degen_multi.cc)
- **Build and input limits.** The global table named `factorial` conflicts with
  GMP 6.3's C++ function of the same name. The C++ sampler indexes that
  17-entry table and passes its result to an `int` distribution even though
  `13!` exceeds the typical signed 32-bit range. Its `n <= 63` guard comes
  from the graph bit masks. For C++ maintenance, rename the table, validate
  numeric inputs before using them, and widen or replace these representations.
  Reject requests for distinct outcomes on a one-value domain before sampling.
  The port uses Python integers for permutation ranks and sets for graph labels.
  [Upstream factorial table](https://github.com/nmattei/GenCPnet/blob/abadff0011c971a4190137e6cb625b54819cefb4/gencpnet/tables.h)
  [Upstream CLI](https://github.com/nmattei/GenCPnet/blob/abadff0011c971a4190137e6cb625b54819cefb4/gencpnet/main.cc)

## Tests and attribution

Run the regression tests from the project directory after installation.

```bash
MPLBACKEND=Agg python -m unittest discover -s tests -v
```

The DAG-code counting and sampling algorithm is from Thomas E. Allen, Judy
Goldsmith, Hayden Elizabeth Justice, Nicholas Mattei, and Kayla Raines,
*Generating CP-Nets Uniformly at Random*, AAAI 2016.
[Paper](https://doi.org/10.1609/AAAI.V30I1.10115)

The original implementation is copyright © 2015 Thomas E. Allen, with
contributions from Cory Siler. This port is distributed under the
[GNU GPL version 3 or later](LICENSE).
