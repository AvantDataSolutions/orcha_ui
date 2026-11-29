from types import SimpleNamespace

import pandas as pd
from orcha_ui.services.formatting import summarise_run_times
from orcha_ui.services.queries import (
    apply_lineage_focus,
    build_lineage_flow,
    build_lineage_model,
    build_lineage_path_rows,
)
from sqlalchemy import Column, Integer, MetaData, Table

from orcha.core import module_base
from orcha.core.module_base import (
    DatabaseEntity,
    DatabaseSink,
    PythonEntity,
    PythonSource,
)


def _node(node_id: int, label: str, subtype: str) -> dict:
    return {
        "id": node_id,
        "label": label,
        "kind": "module" if subtype != "entity" else "entity",
        "subtype": subtype,
        "groups": ["7"],
    }


def test_lineage_path_rows_join_edges_into_complete_routes() -> None:
    path_rows, path_count = build_lineage_path_rows(
        [
            {"source": 1, "target": 2, "task": "7", "tasks": ["7"]},
            {"source": 2, "target": 3, "task": "7", "tasks": ["7"]},
            {"source": 3, "target": 4, "task": "7", "tasks": ["7"]},
        ],
        {1: "warehouse", 2: "read", 3: "transform", 4: "write"},
        {"7": "Sync web events"},
        {"7": "#2563eb"},
    )

    assert path_count == 1
    assert path_rows == [
        {
            "task_id": "7",
            "task_label": "Sync web events",
            "color": "#2563eb",
            "path_label": "warehouse → read → transform → write",
        }
    ]


def test_lineage_path_rows_keep_branches_and_shared_task_edges() -> None:
    path_rows, path_count = build_lineage_path_rows(
        [
            {"source": 1, "target": 2, "task": "7", "tasks": ["7", "8"]},
            {"source": 2, "target": 3, "task": "7", "tasks": ["7", "8"]},
            {"source": 2, "target": 4, "task": "7", "tasks": ["7", "8"]},
        ],
        {1: "source", 2: "transform", 3: "sink A", 4: "sink B"},
        {"7": "First task", "8": "Second task"},
        {"7": "#2563eb", "8": "#16a34a"},
        max_rows=3,
    )

    assert path_count == 4
    assert [(row["task_label"], row["path_label"]) for row in path_rows] == [
        ("First task", "source → transform → sink A"),
        ("First task", "source → transform → sink B"),
        ("Second task", "source → transform → sink A"),
    ]


def test_long_lineage_jump_routes_outside_real_nodes() -> None:
    model = {
        "nodes": [
            {"id": 0, "label": "root"},
            _node(1, "warehouse", "entity"),
            _node(2, "read", "source"),
            _node(3, "transform-a", "mid"),
            _node(4, "transform-b", "mid"),
            _node(5, "write", "sink"),
        ],
        "task_links": [
            {"source": 1, "target": 2, "task": "7", "tasks": ["7"]},
            {"source": 2, "target": 3, "task": "7", "tasks": ["7"]},
            {"source": 3, "target": 4, "task": "7", "tasks": ["7"]},
            {"source": 4, "target": 5, "task": "7", "tasks": ["7"]},
            {"source": 2, "target": 5, "task": "7", "tasks": ["7"]},
        ],
        "task_order": ["7"],
        "palette": ["#ec4899"],
    }

    nodes, edges = build_lineage_flow(model)

    route_nodes = [node for node in nodes if node["data"].get("routing")]
    route_edges = [edge for edge in edges if "-route-" in edge["id"]]
    assert len(route_nodes) == 2
    assert len(route_edges) == 3
    assert all(node["position"]["y"] < 0 for node in route_nodes)
    assert sum("markerEnd" in edge for edge in route_edges) == 1

    focused_nodes, focused_edges = apply_lineage_focus(nodes, edges, "7")
    assert all(node["style"]["opacity"] == 0 for node in focused_nodes if node["data"].get("routing"))
    assert sum("markerEnd" in edge for edge in focused_edges if "-route-" in edge["id"]) == 1


def test_tableless_entity_edges_skip_table_nodes_and_routing_nodes() -> None:
    model = {
        "nodes": [
            {"id": 0, "label": "root"},
            _node(1, "tableless-entity", "entity"),
            _node(2, "tabular-entity", "entity"),
            {**_node(3, "orders", "table"), "kind": "table"},
            _node(4, "shared-read", "source"),
        ],
        "task_links": [
            {"source": 1, "target": 4, "task": "7", "tasks": ["7"]},
            {"source": 2, "target": 3, "task": "8", "tasks": ["8"]},
            {"source": 3, "target": 4, "task": "8", "tasks": ["8"]},
        ],
        "task_order": ["7", "8"],
        "palette": ["#0ea5e9", "#ec4899"],
    }

    nodes, edges = build_lineage_flow(model)

    assert any(node["data"]["label"] == "orders" for node in nodes)
    assert not any(
        node["data"].get("routing")
        and {"7"} <= set(node["data"].get("tasks", []))
        for node in nodes
    )
    assert sum(edge["id"].startswith("e1-4") for edge in edges) == 1


def test_source_and_sink_tables_have_dedicated_columns() -> None:
    model = {
        "nodes": [
            {"id": 0, "label": "root"},
            _node(1, "source-entity", "entity"),
            {**_node(2, "source-table", "table"), "kind": "table"},
            _node(3, "read", "source"),
            _node(4, "transform", "mid"),
            _node(5, "write", "sink"),
            {**_node(6, "sink-table", "table"), "kind": "table"},
            _node(7, "sink-entity", "entity"),
        ],
        "task_links": [
            {"source": 1, "target": 2, "task": "7", "tasks": ["7"]},
            {"source": 2, "target": 3, "task": "7", "tasks": ["7"]},
            {"source": 3, "target": 4, "task": "7", "tasks": ["7"]},
            {"source": 4, "target": 5, "task": "7", "tasks": ["7"]},
            {"source": 5, "target": 6, "task": "7", "tasks": ["7"]},
            {"source": 6, "target": 7, "task": "7", "tasks": ["7"]},
        ],
        "task_order": ["7"],
        "palette": ["#0ea5e9"],
    }

    nodes, _edges = build_lineage_flow(model)
    x_by_label = {
        node["data"]["label"]: node["position"]["x"]
        for node in nodes
        if not node["data"].get("routing")
    }

    assert x_by_label["source-entity"] < x_by_label["source-table"]
    assert x_by_label["source-table"] < x_by_label["read"]
    assert x_by_label["read"] < x_by_label["transform"]
    assert x_by_label["transform"] < x_by_label["write"]
    assert x_by_label["write"] < x_by_label["sink-table"]
    assert x_by_label["sink-table"] < x_by_label["sink-entity"]


def test_task_edges_stagger_target_nodes_by_the_same_offset() -> None:
    model = {
        "nodes": [
            {"id": 0, "label": "root"},
            {**_node(1, "shared-source", "source"), "groups": ["7", "8"]},
            {**_node(2, "first-target", "sink"), "groups": ["7"]},
            {**_node(3, "second-target", "sink"), "groups": ["8"]},
        ],
        "task_links": [
            {"source": 1, "target": 2, "task": "7", "tasks": ["7"]},
            {"source": 1, "target": 3, "task": "8", "tasks": ["8"]},
        ],
        "task_order": ["7", "8"],
        "palette": ["#ec4899", "#0ea5e9"],
    }

    nodes, edges = build_lineage_flow(model)

    positions = {node["id"]: node["position"] for node in nodes}
    assert positions["3"]["x"] - positions["2"]["x"] == 12
    offsets = {edge["id"]: edge["pathOptions"]["offset"] for edge in edges}
    assert offsets["e1-2"] == 20
    assert offsets["e1-3"] == 25


def test_high_rank_edge_never_bends_back() -> None:
    task_order = [str(index) for index in range(12)]
    model = {
        "nodes": [
            {"id": 0, "label": "root"},
            {**_node(1, "low-source", "source"), "groups": ["0"]},
            {**_node(2, "high-source", "source"), "groups": ["11"]},
            {**_node(3, "low-target", "sink"), "groups": ["0"]},
            {**_node(4, "high-target", "sink"), "groups": ["11"]},
        ],
        "task_links": [
            {"source": 1, "target": 3, "task": "0", "tasks": ["0"]},
            {"source": 2, "target": 4, "task": "11", "tasks": ["11"]},
        ],
        "task_order": task_order,
        "palette": ["#0ea5e9"] * len(task_order),
    }

    nodes, edges = build_lineage_flow(model)
    positions = {node["id"]: node["position"]["x"] for node in nodes}
    offsets = {edge["id"]: edge["pathOptions"]["offset"] for edge in edges}

    # The React Flow source bend is at source-right + offset and the target bend
    # at target-left - offset. It must remain strictly forward.
    assert positions["2"] + 180 + offsets["e2-4"] < positions["4"] - offsets["e2-4"]


def test_single_link_entity_matches_its_neighbour_y() -> None:
    model = {
        "nodes": [
            {"id": 0, "label": "root"},
            _node(1, "warehouse", "entity"),
            _node(2, "extract", "source"),
            _node(3, "transform", "mid"),
        ],
        "task_links": [
            {"source": 1, "target": 2, "task": "7", "tasks": ["7"]},
            {"source": 2, "target": 3, "task": "7", "tasks": ["7"]},
        ],
        "task_order": ["7"],
        "palette": ["#0ea5e9"],
    }

    nodes, _edges = build_lineage_flow(model)
    positions = {node["id"]: node["position"] for node in nodes}

    assert positions["1"]["y"] == positions["2"]["y"]


def test_entities_at_the_same_y_are_separated_symmetrically() -> None:
    model = {
        "nodes": [
            {"id": 0, "label": "root"},
            _node(1, "warehouse-a", "entity"),
            _node(2, "warehouse-b", "entity"),
            _node(3, "extract", "source"),
        ],
        "task_links": [
            {"source": 1, "target": 3, "task": "7", "tasks": ["7"]},
            {"source": 2, "target": 3, "task": "7", "tasks": ["7"]},
        ],
        "task_order": ["7"],
        "palette": ["#0ea5e9"],
    }

    nodes, _edges = build_lineage_flow(model)
    positions = {node["id"]: node["position"] for node in nodes}
    target_y = positions["3"]["y"]

    assert positions["1"]["y"] == target_y - 50
    assert positions["2"]["y"] == target_y + 50


def test_entity_y_is_the_barycentre_of_multiple_neighbours() -> None:
    model = {
        "nodes": [
            {"id": 0, "label": "root"},
            _node(1, "warehouse", "entity"),
            _node(2, "extract-a", "source"),
            _node(3, "extract-b", "source"),
        ],
        "task_links": [
            {"source": 1, "target": 2, "task": "7", "tasks": ["7"]},
            {"source": 1, "target": 3, "task": "8", "tasks": ["8"]},
        ],
        "task_order": ["7", "8"],
        "palette": ["#0ea5e9", "#ec4899"],
    }

    nodes, _edges = build_lineage_flow(model)
    positions = {node["id"]: node["position"] for node in nodes}

    expected = (positions["2"]["y"] + positions["3"]["y"]) / 2
    assert positions["1"]["y"] == expected


def test_deep_lineage_chain_does_not_recurse() -> None:
    node_count = 2_500
    model = {
        "nodes": [{"id": 0, "label": "root"}]
        + [_node(node_id, str(node_id), "mid") for node_id in range(1, node_count + 1)],
        "task_links": [
            {"source": node_id, "target": node_id + 1, "task": "7", "tasks": ["7"]}
            for node_id in range(1, node_count)
        ],
        "task_order": ["7"],
        "palette": ["#64748b"],
    }

    nodes, edges = build_lineage_flow(model)

    assert len(nodes) == node_count
    assert len(edges) == node_count - 1
    assert nodes[-1]["position"]["x"] > nodes[0]["position"]["x"]


def test_module_table_references_are_written_to_successful_run_timing(monkeypatch) -> None:
    orders = Table("orders", MetaData(schema="app"), Column("id", Integer))
    order_items = Table("order_items", MetaData(schema="app"), Column("id", Integer))
    entity = PythonEntity(
        module_idk="source_app",
        description="source",
        user_name="",
        password="",
    )
    source = PythonSource(
        module_idk="extract_orders:read",
        description="read",
        data_entity=entity,
        function=lambda _entity: pd.DataFrame({"id": [1]}),
        tables=[orders, order_items],
    )
    stored = []
    monkeypatch.setattr(module_base.kvdb, "get", lambda **_kwargs: [])
    monkeypatch.setattr(
        module_base.kvdb,
        "store",
        lambda **kwargs: stored.append(kwargs["value"]),
    )

    source.get()

    assert stored[-1][-1]["module_tables"] == [
        {"schema": "app", "name": "orders"},
        {"schema": "app", "name": "order_items"},
    ]


def test_sink_table_reference_is_serialised() -> None:
    table = Table("fct_orders", MetaData(schema="analytics"), Column("id", Integer))
    sink = DatabaseSink(
        module_idk="extract_orders:write",
        description="write",
        data_entity=DatabaseEntity(
            module_idk="warehouse",
            description="warehouse",
            user_name="",
            password="",
            host="localhost",
            port=5432,
            database_name="warehouse",
        ),
        table=table,
    )

    assert module_base._module_table_references(sink) == [
        {"schema": "analytics", "name": "fct_orders"}
    ]


def test_run_time_summary_preserves_union_of_module_tables() -> None:
    summary = summarise_run_times(
        [
            {
                "module_idk": "read",
                "module_type": "SourceBase",
                "module_entity": "source",
                "module_tables": [{"schema": "app", "name": "orders"}],
                "start_time_posix": 1,
                "end_time_posix": 2,
                "duration_seconds": 1,
            },
            {
                "module_idk": "read",
                "module_type": "SourceBase",
                "module_entity": "source",
                "module_tables": [{"schema": "app", "name": "order_items"}],
                "start_time_posix": 2,
                "end_time_posix": 3,
                "duration_seconds": 1,
            },
        ]
    )

    assert summary[0]["module_tables"] == [
        {"schema": "app", "name": "order_items"},
        {"schema": "app", "name": "orders"},
    ]


def test_lineage_model_places_many_source_tables_and_one_sink_table(monkeypatch) -> None:
    task = SimpleNamespace(task_idk="7", name="Sync orders")
    latest_run = SimpleNamespace(
        output={
            "run_times": [
                {
                    "module_idk": "extract",
                    "module_type": "SourceBase",
                    "module_entity": "source_app",
                    "module_tables": [
                        {"schema": "app", "name": "orders"},
                        {"schema": "app", "name": "order_items"},
                    ],
                    "start_time_posix": 1,
                    "end_time_posix": 2,
                    "duration_seconds": 1,
                },
                {
                    "module_idk": "transform",
                    "module_type": "TransformBase",
                    "module_entity": None,
                    "module_tables": [],
                    "start_time_posix": 2,
                    "end_time_posix": 3,
                    "duration_seconds": 1,
                },
                {
                    "module_idk": "write",
                    "module_type": "SinkBase",
                    "module_entity": "warehouse",
                    "module_tables": [
                        {"schema": "analytics", "name": "fct_orders"}
                    ],
                    "start_time_posix": 3,
                    "end_time_posix": 4,
                    "duration_seconds": 1,
                },
            ]
        }
    )
    monkeypatch.setattr(
        "orcha_ui.services.queries.tasks.TaskItem.get_all",
        lambda: [task],
    )
    monkeypatch.setattr(
        "orcha_ui.services.queries.tasks.RunItem.get_latest",
        lambda *, task, status: latest_run,
    )

    model = build_lineage_model()
    labels = {node["id"]: node["label"] for node in model["nodes"]}
    edge_labels = {
        (labels[link["source"]], labels[link["target"]])
        for link in model["task_links"]
    }

    assert sum(node["subtype"] == "table" for node in model["nodes"]) == 3
    assert ("source_app", "app.orders") in edge_labels
    assert ("source_app", "app.order_items") in edge_labels
    assert ("app.orders", "extract") in edge_labels
    assert ("app.order_items", "extract") in edge_labels
    assert ("write", "analytics.fct_orders") in edge_labels
    assert ("analytics.fct_orders", "warehouse") in edge_labels
    assert ("source_app", "extract") not in edge_labels
    assert ("write", "warehouse") not in edge_labels


def test_lineage_model_keeps_old_entity_fallback_without_table_metadata(monkeypatch) -> None:
    task = SimpleNamespace(task_idk="8", name="Legacy sync")
    latest_run = SimpleNamespace(
        output={
            "run_times_summary": [
                {
                    "module_idk": "read",
                    "module_type": "SourceBase",
                    "module_entity": "source_app",
                },
                {
                    "module_idk": "write",
                    "module_type": "SinkBase",
                    "module_entity": "warehouse",
                },
            ]
        }
    )
    monkeypatch.setattr(
        "orcha_ui.services.queries.tasks.TaskItem.get_all",
        lambda: [task],
    )
    monkeypatch.setattr(
        "orcha_ui.services.queries.tasks.RunItem.get_latest",
        lambda *, task, status: latest_run,
    )

    model = build_lineage_model()
    labels = {node["id"]: node["label"] for node in model["nodes"]}
    edge_labels = {
        (labels[link["source"]], labels[link["target"]])
        for link in model["task_links"]
    }

    assert not any(node["subtype"] == "table" for node in model["nodes"])
    assert ("source_app", "read") in edge_labels
    assert ("write", "warehouse") in edge_labels


def test_lineage_model_omits_explicit_empty_table_lists(monkeypatch) -> None:
    task = SimpleNamespace(task_idk="9", name="Tableless source")
    latest_run = SimpleNamespace(
        output={
            "run_times_summary": [
                {
                    "module_idk": "read",
                    "module_type": "SourceBase",
                    "module_entity": "web_api",
                    "module_tables": [],
                },
                {
                    "module_idk": "write",
                    "module_type": "SinkBase",
                    "module_entity": "warehouse",
                    "module_tables": [],
                },
            ]
        }
    )
    monkeypatch.setattr(
        "orcha_ui.services.queries.tasks.TaskItem.get_all",
        lambda: [task],
    )
    monkeypatch.setattr(
        "orcha_ui.services.queries.tasks.RunItem.get_latest",
        lambda *, task, status: latest_run,
    )

    model = build_lineage_model()

    assert not any(node["subtype"] == "table" for node in model["nodes"])
    nodes, flow_nodes = build_lineage_flow(model)
    assert not any(node["data"].get("routing") for node in nodes)
    assert all("route-" not in edge["id"] for edge in flow_nodes)
