# Tutorials

Use the examples below to build, analyze, and export CP-nets. Read the executed notebooks here or download them to run in a local Jupyter environment. Install Paribus in the Python environment selected as your notebook kernel.

## Build a custom travel CP-net

Define nine travel variables and their preference tables by hand. Draw the dependency graph and a slice of the induced preference graph, then use ranking, dominance queries, and forward sweep on the same network.

{doc}`Read the custom travel tutorial <custom_travel_cpnet>` · {download}`Download custom_travel_cpnet.ipynb <custom_travel_cpnet.ipynb>`

## Forward sweep

Find the optimal outcome of a complete acyclic CP-net, then see how fixed evidence changes the result in three generated networks.

{doc}`Read the forward sweep tutorial <forward_sweep>` · {download}`Download forward_sweep.ipynb <forward_sweep.ipynb>`

## Dominance and ranking

Follow an improving-flip witness in the travel example, exercise a bounded search, and rank candidates whose preferences can be incomparable.

{doc}`Read the dominance and ranking tutorial <dominance_and_rank>` · {download}`Download dominance_and_rank.ipynb <dominance_and_rank.ipynb>`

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
forward_sweep
dominance_and_rank
```
