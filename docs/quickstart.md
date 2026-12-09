# Quickstart

Paribus works with Python 3.10 and newer. Run the following commands from a checkout of the repository.

## Install in a virtual environment

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
paribus --version
```

In PowerShell, activate the environment with `.\.venv\Scripts\Activate.ps1`. For a regular installation, use `python -m pip install .`.

## Install with Conda

```bash
conda create --name paribus python=3.12 pip
conda activate paribus
python -m pip install -e .
paribus --version
```

## Generate a network and find its best outcome

```python
from paribus.analysis import forward_sweep
from paribus.gencpnet import generate_cpnet

net = generate_cpnet(n=5, max_indegree=2, domain_size=3, seed=23)
best = forward_sweep(net)
print(dict(zip(best.variables, best.values)))
```

The returned outcome assigns a value to every variable. This example uses complete conditional preference tables, the default for `generate_cpnet`. A seed lets you repeat the example in the same Python version.

Continue with the [tutorial notebooks](tutorials/index), or see the [how-to guides](guides) for dominance queries, ranking, and XML export.
