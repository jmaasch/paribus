# Tutorials

Use the examples below to build, analyze, and export CP-nets. Read the executed notebooks here or download them to run in a local Jupyter environment. Install paribus in the Python environment selected as your notebook kernel.

## Build a custom travel CP-net

Define nine travel variables and their preference tables by hand. Draw the dependency graph and a slice of the induced preference graph, then use ranking, dominance queries, and forward sweep on the same network.

{doc}`Read the custom travel tutorial <custom_travel_cpnet>` · {download}`Download custom_travel_cpnet.ipynb <custom_travel_cpnet.ipynb>`

## Generate random conditional preference tables

Generate CPTs, sampled parents, and sampled domains from custom inputs or the built-in travel defaults. Use all three returned mappings to build a complete sampled CP-net for forward sweep.

{doc}`Read the random CPT tutorial <generate_random_cpts>` · {download}`Download generate_random_cpts.ipynb <generate_random_cpts.ipynb>`

## Forward sweep

Find the optimal outcome of a complete acyclic CP-net, then see how fixed evidence changes the result in three generated networks.

{doc}`Read the forward sweep tutorial <forward_sweep>` · {download}`Download forward_sweep.ipynb <forward_sweep.ipynb>`

## Outcome enumeration

Count the outcomes of a seeded CP-net, list and rank a small outcome space, and use lazy enumeration to take a best-first prefix of a larger one.

{doc}`Read the outcome enumeration tutorial <enumerate_outcomes>` · {download}`Download enumerate_outcomes.ipynb <enumerate_outcomes.ipynb>`

## Dominance and ranking

Follow an improving-flip witness in the travel example, exercise a bounded search, and rank candidates whose preferences can be incomparable.

{doc}`Read the dominance and ranking tutorial <dominance_and_rank>` · {download}`Download dominance_and_rank.ipynb <dominance_and_rank.ipynb>`

## JSON and JSON Lines

Save and reload networks, tables, preferences, graphs, and analysis results.
Stream large outcome sets one row at a time and validate a document against its schema.

{doc}`Read the JSON tutorial <json>` · {download}`Download json.ipynb <json.ipynb>`

## Common tasks

### Generate reproducible CP-nets and XML queries

Use a seed to recreate a batch. The output directory must exist. Each query contains two distinct outcomes, and its filename and XML link it to the corresponding CP-net.

```bash
mkdir -p examples
paribus -n 6 -c 2 -d 3 -g 2 -t 3 -h 2 --seed 42 examples
paribus -n 6 -c 2 -d 3 --count
```

Here `-h 2` requests two differing variables per query. Use `--countdags` to count dependency graphs. The CLI refuses to overwrite existing XML.

### Find a best completion with fixed values

Pass evidence as a mapping from variable names to domain values. Forward sweep requires complete CPTs.

```python
from paribus.analysis import forward_sweep
from paribus.gencpnet import generate_cpnet

net = generate_cpnet(n=5, max_indegree=1, domain_size=3, seed=23)
best = forward_sweep(net, evidence={"x1": 1})
print(dict(zip(best.variables, best.values)))
```

### Test dominance and request a witness

The dominance query goes from the proposed worse outcome to the proposed better outcome. A positive result can include an improving-flip path. Check the returned status when you set a search limit.

```python
from paribus.analysis import forward_sweep, get_dominance
from paribus.gencpnet import generate_cpnet

net = generate_cpnet(n=4, max_indegree=1, seed=17)
better = forward_sweep(net)
assignment = dict(zip(better.variables, better.values))
variable = net.variables[0]
assignment[variable] = next(
    value for value in net.domains[variable] if value != assignment[variable]
)
worse = net.outcome(assignment)

result = get_dominance(net, better, worse, return_witness=True, max_expansions=100)
print(result.status.value, result.witness)
```

### Rank a set of candidates

Use `get_rank(net, candidates)` with an iterable of `Outcome` objects from a complete CP-net. The result orders your supplied candidates from most to least preferred, respecting dominance. Incomparable candidates can occupy either order. See the {doc}`worked dominance and ranking example <dominance_and_rank>`.

### Count and enumerate outcomes

Use `count_enumerate_outcomes(net)` to get the number of assignments and the
number of unordered pairs of distinct outcomes. Use `verbose=False` to
suppress printed totals. Enumeration warns and returns `None` before
generating any outcomes if the pair count exceeds 10,000.

```python
from paribus.analysis import count_enumerate_outcomes, enumerate_outcomes
from paribus.gencpnet import generate_cpnet

net = generate_cpnet(n=3, max_indegree=1, seed=17)
count, pairs = count_enumerate_outcomes(net)  # 8 outcomes, 28 pairs
outcomes = enumerate_outcomes(net)            # set of outcomes
ranked = enumerate_outcomes(net, rank=True)    # best-first tuple with randomized ties
```

The ranked mode requires complete CPTs. For larger complete networks, use
`enumerate_outcomes_lazy` to take just the outcomes you need. Each branch visits
parents before children and tries local values in CPT order. An improving
flip moves an outcome earlier in this ordering because that variable is
the first place where the two outcomes differ.

```python
from itertools import islice

from paribus.analysis import enumerate_outcomes_lazy
from paribus.gencpnet import generate_cpnet

large_net = generate_cpnet(n=8, max_indegree=2, seed=17)
first_three = tuple(islice(enumerate_outcomes_lazy(large_net), 3))
```

The first result is the forward-sweep optimum. The iterator uses no pair
checks, so it can stream outcomes even when the eager enumeration guard
would stop.

### Export with Python

```python
from pathlib import Path

from paribus.gencpnet import CPNetGenerator
from paribus.io import write_preference_xml, write_query_xml

out = Path("api-output")
out.mkdir(exist_ok=True)
generator = CPNetGenerator(n=5, max_indegree=2, seed=42)
specification = write_preference_xml(generator.generate(), out / "net.xml")
write_query_xml(generator.query(hamming_distance=2), out / "query.xml", specification)
```

For dependency plots, use `paribus.plot.draw_cpnet(net)` and save the returned axis's figure with `axis.figure.savefig("dependencies.png")`.

```{toctree}
:hidden:
:maxdepth: 1

custom_travel_cpnet
generate_random_cpts
forward_sweep
enumerate_outcomes
dominance_and_rank
json
```
