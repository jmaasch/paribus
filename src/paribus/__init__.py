"""Model, generate, and visualize conditional preference networks."""

from .builder import generate_random_cpts
from .model import CPNet, ConditionalPreferenceNetwork, DominanceQuery, Outcome
from .plot import dependency_layout, draw_cpnet

__version__ = "0.1.0"

_GENERATOR_EXPORTS = (
    "CPNetGenerator",
    "count_cpnets",
    "count_dags",
    "generate_cpnet",
    "generate_dag",
    "generate_outcome_pair",
)

__all__ = [
    "CPNet",
    "ConditionalPreferenceNetwork",
    "DominanceQuery",
    "Outcome",
    "dependency_layout",
    "draw_cpnet",
    "generate_random_cpts",
    *_GENERATOR_EXPORTS,
]


def __getattr__(name):
    if name in _GENERATOR_EXPORTS:
        from . import gencpnet

        return getattr(gencpnet, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
