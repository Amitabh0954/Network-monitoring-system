import uuid

from app.correlation.topology import build_topology_graph, find_root_cause

SWITCH = uuid.uuid4()
SERVER_1 = uuid.uuid4()
SERVER_2 = uuid.uuid4()
AP = uuid.uuid4()
ISOLATED = uuid.uuid4()

# switch
#  ├── server_1
#  ├── server_2
#  └── ap
# isolated (no parent)
TOPOLOGY = [
    (SWITCH, None),
    (SERVER_1, SWITCH),
    (SERVER_2, SWITCH),
    (AP, SWITCH),
    (ISOLATED, None),
]


def test_no_failures_means_no_root_cause():
    graph = build_topology_graph(TOPOLOGY)
    assert find_root_cause(graph, SERVER_1, failing_ids=set()) is None


def test_device_failing_alone_is_its_own_root_cause():
    graph = build_topology_graph(TOPOLOGY)
    assert find_root_cause(graph, SERVER_1, failing_ids={SERVER_1}) is None


def test_child_failure_attributed_to_failing_parent():
    graph = build_topology_graph(TOPOLOGY)
    failing = {SWITCH, SERVER_1}
    assert find_root_cause(graph, SERVER_1, failing) == SWITCH


def test_cascade_all_children_attributed_to_same_root():
    graph = build_topology_graph(TOPOLOGY)
    failing = {SWITCH, SERVER_1, SERVER_2, AP}
    assert find_root_cause(graph, SERVER_1, failing) == SWITCH
    assert find_root_cause(graph, SERVER_2, failing) == SWITCH
    assert find_root_cause(graph, AP, failing) == SWITCH


def test_switch_itself_has_no_root_cause_even_if_children_also_failing():
    graph = build_topology_graph(TOPOLOGY)
    failing = {SWITCH, SERVER_1, SERVER_2, AP}
    assert find_root_cause(graph, SWITCH, failing) is None


def test_sibling_failure_does_not_attribute_to_sibling():
    graph = build_topology_graph(TOPOLOGY)
    # server_2 failing shouldn't make server_1 "caused by" server_2 — they're
    # siblings, not ancestor/descendant
    failing = {SERVER_1, SERVER_2}
    assert find_root_cause(graph, SERVER_1, failing) is None


def test_unrelated_device_failure_ignored():
    graph = build_topology_graph(TOPOLOGY)
    failing = {SWITCH, ISOLATED}
    # isolated has no parent and is unrelated to the switch subtree
    assert find_root_cause(graph, ISOLATED, failing) is None


def test_device_not_in_graph_returns_none():
    graph = build_topology_graph(TOPOLOGY)
    assert find_root_cause(graph, uuid.uuid4(), failing_ids={SWITCH}) is None


def test_three_level_chain_attributes_to_topmost():
    # root -> mid -> leaf, all three failing -> leaf's root cause is `root`, not `mid`
    root, mid, leaf = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    graph = build_topology_graph([(root, None), (mid, root), (leaf, mid)])
    failing = {root, mid, leaf}
    assert find_root_cause(graph, leaf, failing) == root
    assert find_root_cause(graph, mid, failing) == root


def test_three_level_chain_mid_ok_only_root_and_leaf_failing():
    # if the middle node recovered but root and leaf are (coincidentally)
    # both down, leaf has no *failing* ancestor directly above it other than
    # root itself, which is still correctly attributed
    root, mid, leaf = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    graph = build_topology_graph([(root, None), (mid, root), (leaf, mid)])
    failing = {root, leaf}
    assert find_root_cause(graph, leaf, failing) == root
