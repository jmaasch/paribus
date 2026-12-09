"""Draw CP-net dependency graphs with NetworkX and Matplotlib."""

import networkx as nx

from .model import CPNet


def _graph(network):
    return network.graph if isinstance(network, CPNet) else network


def dependency_layout(network, *, layout="hierarchical", seed=None):
    """Return positions for a CP-net or a NetworkX DiGraph."""
    graph = _graph(network)
    if layout == "spring":
        return nx.spring_layout(graph, seed=seed)
    if layout != "hierarchical":
        raise ValueError("layout must be 'hierarchical' or 'spring'")
    layered = graph.copy()
    for depth, nodes in enumerate(nx.topological_generations(graph)):
        for node in nodes:
            layered.nodes[node]["layer"] = depth
    return nx.multipartite_layout(layered, subset_key="layer")


def draw_cpnet(network, *, ax=None, layout="hierarchical", seed=None, **draw_options):
    """Draw a CP-net or DiGraph and return its Matplotlib Axes."""
    from matplotlib import pyplot as plt

    if ax is None:
        _, ax = plt.subplots()
    graph = _graph(network)
    positions = draw_options.pop("pos", None)
    if positions is None:
        positions = dependency_layout(graph, layout=layout, seed=seed)
    nx.draw_networkx(graph, pos=positions, ax=ax, **draw_options)
    ax.set_axis_off()
    return ax
