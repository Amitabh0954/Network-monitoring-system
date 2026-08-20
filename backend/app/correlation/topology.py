import uuid

import networkx as nx


def build_topology_graph(devices: list[tuple[uuid.UUID, uuid.UUID | None]]) -> nx.DiGraph:
    """Build a dependency graph from (device_id, parent_id) pairs.
    Edge direction is parent -> child: "the parent must be up for the
    child to be reachable through it"."""
    graph = nx.DiGraph()
    for device_id, _ in devices:
        graph.add_node(device_id)
    for device_id, parent_id in devices:
        if parent_id is not None:
            graph.add_edge(parent_id, device_id)
    return graph


def find_root_cause(graph: nx.DiGraph, device_id: uuid.UUID, failing_ids: set[uuid.UUID]) -> uuid.UUID | None:
    """Given the topology and the set of devices currently failing, decide
    whether `device_id`'s failure is caused by a failing ancestor.

    Returns the id of the topmost failing ancestor (the root cause) if one
    exists, or None if `device_id` itself is the root cause (no failing
    device sits between it and the top of its dependency chain)."""
    if device_id not in graph:
        return None

    failing_ancestors = nx.ancestors(graph, device_id) & failing_ids
    if not failing_ancestors:
        return None

    # the root cause is whichever failing ancestor has no failing ancestor
    # of its own (closest to the top of the tree)
    for ancestor_id in failing_ancestors:
        if not (nx.ancestors(graph, ancestor_id) & failing_ids):
            return ancestor_id

    # defensive fallback (only reachable with a cycle among failing nodes)
    return next(iter(failing_ancestors))
