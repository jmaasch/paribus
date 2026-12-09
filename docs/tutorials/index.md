# Tutorials

Read the executed notebooks here or download them to run in a local Jupyter environment. Install Paribus in the Python environment selected as your notebook kernel.

## Build a custom travel CP-net

Define nine travel variables and their preference tables by hand. Draw the dependency graph and a slice of the induced preference graph, then use ranking, dominance queries, and forward sweep on the same network.

{download}`Download custom_travel_cpnet.ipynb <custom_travel_cpnet.ipynb>`

## Forward sweep

Find the optimal outcome of a complete acyclic CP-net, then see how fixed evidence changes the result in three generated networks.

{download}`Download forward_sweep.ipynb <forward_sweep.ipynb>`

## Dominance and ranking

Follow an improving-flip witness in the travel example, exercise a bounded search, and rank candidates whose preferences can be incomparable.

{download}`Download dominance_and_rank.ipynb <dominance_and_rank.ipynb>`

```{toctree}
:maxdepth: 1

custom_travel_cpnet
forward_sweep
dominance_and_rank
```
