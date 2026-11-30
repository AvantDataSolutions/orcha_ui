from __future__ import annotations

import reflex as rx

from orcha_ui.components.common import (
    empty_state,
    filter_chip,
    legend_chip,
    section_card,
)
from orcha_ui.components.layout import app_shell
from orcha_ui.components.react_flow import background, controls, mini_map, react_flow
from orcha_ui.services.queries import LINEAGE_NODE_LEGEND
from orcha_ui.state import LineageState


def _node_kind_legend() -> rx.Component:
    return rx.box(
        *[
            rx.box(
                legend_chip(item["label"], item["color"]),
                rx.text(item["hint"], color="#94a3b8", size="1", margin="0"),
                display="flex",
                flex_direction="row",
                align_items="center",
                gap="0.5rem",
            )
            for item in LINEAGE_NODE_LEGEND
        ],
        display="flex",
        flex_wrap="wrap",
        gap="0.75rem",
        width="100%",
    )


def _task_legend_chip(item: dict) -> rx.Component:
    """A task-colour swatch that highlights its task path on hover and pins on click."""
    pinned = LineageState.pinned_task == item["task_id"]
    return rx.box(
        rx.box(
            rx.box(
                width="14px",
                height="14px",
                background_color=item["color"],
                border_radius="4px",
                border="1px solid rgba(15,23,42,0.15)",
                flex_shrink="0",
            ),
            rx.text(item["label"], size="2", white_space="nowrap", line_height="1", margin="0"),
            display="flex",
            flex_direction="row",
            align_items="center",
            gap="0.4rem",
            cursor="pointer",
            on_click=LineageState.toggle_pin_task(item["task_id"]),
        ),
        rx.cond(
            pinned,
            rx.button(
                rx.icon("pin", size=12, color="#475569", pointer_events="none"),
                on_click=LineageState.clear_focus,
                title="Unpin task",
                aria_label="Unpin task",
                size="1",
                variant="ghost",
                padding="0",
                min_width="1.5rem",
                width="1.5rem",
                height="1.5rem",
                display="flex",
                align_items="center",
                justify_content="center",
                cursor="pointer",
            ),
            rx.fragment(),
        ),
        display="flex",
        flex_direction="row",
        align_items="center",
        gap="0.4rem",
        padding="0.2rem 0.55rem",
        border_radius="999px",
        cursor="pointer",
        border=rx.cond(pinned, f"1.5px solid {item['color']}", "1.5px solid transparent"),
        background_color=rx.cond(pinned, "rgba(255,255,255,0.95)", "rgba(255,255,255,0.55)"),
        box_shadow=rx.cond(pinned, "0 1px 6px rgba(15,23,42,0.12)", "none"),
        on_mouse_enter=LineageState.hover_task(item["task_id"]),
        on_mouse_leave=LineageState.unhover_task,
    )


def _diagram() -> rx.Component:
    return rx.box(
        react_flow(
            background(color="#e2e8f0", gap=18),
            controls(show_interactive=False),
            rx.cond(
                LineageState.node_count > 200,
                rx.fragment(),
                mini_map(pannable=True, zoomable=True),
            ),
            nodes=LineageState.flow_nodes,
            edges=LineageState.flow_edges,
            fit_view=True,
            nodes_draggable=LineageState.node_count <= 200,
            nodes_connectable=False,
            elements_selectable=True,
            only_render_visible_elements=True,
            min_zoom=0.04,
            max_zoom=2.0,
            pro_options={"hideAttribution": True},
            on_pane_click=LineageState.clear_focus,
            width="100%",
            height="100%",
        ),
        width="100%",
        height="46rem",
        border="1px solid rgba(148, 163, 184, 0.25)",
        border_radius="18px",
        overflow="hidden",
        background_color="rgba(248, 250, 252, 0.6)",
    )


def _link_row(row: dict) -> rx.Component:
    return rx.box(
        rx.box(
            legend_chip(row["task_label"], row["color"]),
            rx.text(row["path_label"], color="#0f172a", weight="medium", white_space="nowrap", margin="0"),
            display="flex",
            flex_direction="row",
            align_items="center",
            gap="0.75rem",
            width="100%",
        ),
        border="1px solid rgba(148, 163, 184, 0.18)",
        border_radius="18px",
        background_color="rgba(255,255,255,0.9)",
        padding="0.9rem 1rem",
        width="100%",
        overflow_x="auto",
    )


def lineage_page() -> rx.Component:
    content = rx.vstack(
        section_card(
            rx.hstack(
                rx.button("Select All", on_click=LineageState.select_all, color_scheme="cyan"),
                rx.button("Select None", on_click=LineageState.clear_all, variant="soft", color_scheme="gray"),
                spacing="3",
            ),
            rx.cond(
                LineageState.available_workspaces,
                rx.hstack(
                    rx.text("Workspace:", color="#64748b", size="2", flex_shrink="0"),
                    rx.flex(
                        rx.foreach(
                            LineageState.available_workspaces,
                            lambda workspace: rx.button(
                                workspace,
                                on_click=LineageState.select_workspace(workspace),
                                size="1",
                                variant="soft",
                                color_scheme="cyan",
                            ),
                        ),
                        wrap="wrap",
                        gap="0.5rem",
                        width="100%",
                    ),
                    align="center",
                    spacing="3",
                    width="100%",
                ),
                rx.fragment(),
            ),
            rx.flex(
                rx.foreach(
                    LineageState.task_filters,
                    lambda item: filter_chip(item["label"], item["active"], LineageState.toggle_task(item["value"])),
                ),
                wrap="wrap",
                gap="0.65rem",
                width="100%",
            ),
            title="Task Filter",
            subtitle="Filter the lineage map to the tasks you want to compare. Use Workspace to jump to one group of tasks.",
        ),
        section_card(
            _node_kind_legend(),
            rx.box(height="1px", background_color="rgba(148,163,184,0.18)", width="100%"),
            rx.hstack(
                rx.text("Highlight a task:", color="#64748b", size="2"),
                rx.spacer(),
                rx.cond(
                    LineageState.pinned_task != "",
                    rx.button(
                        "Clear highlight",
                        on_click=LineageState.clear_focus,
                        size="1",
                        variant="soft",
                        color_scheme="gray",
                    ),
                    rx.fragment(),
                ),
                width="100%",
                align="center",
            ),
            rx.flex(
                rx.foreach(LineageState.legend, _task_legend_chip),
                wrap="wrap",
                gap="0.6rem",
                width="100%",
            ),
            rx.text(
                "Hover a task to spotlight its path; click to pin it. Click the pin or empty canvas to release.",
                color="#94a3b8",
                size="1",
            ),
            rx.text(
                LineageState.graph_summary,
                color="#64748b",
                size="1",
            ),
            rx.cond(
                LineageState.render_limit_message != "",
                rx.box(
                    rx.text(LineageState.render_limit_message, color="#92400e", size="2"),
                    width="100%",
                    padding="0.75rem 1rem",
                    border="1px solid #fbbf24",
                    border_radius="12px",
                    background_color="#fffbeb",
                ),
                rx.fragment(),
            ),
            rx.cond(
                LineageState.has_flow,
                _diagram(),
                rx.cond(
                    LineageState.render_limit_message != "",
                    empty_state(
                        "Diagram Paused for Browser Safety",
                        "Narrow the selection using a workspace or task filter, then the diagram will load automatically.",
                    ),
                    empty_state(
                        "No Lineage Diagram",
                        "No successful-run lineage edges are available for the selected task set.",
                    ),
                ),
            ),
            title="Lineage Diagram",
            subtitle="Drag nodes, scroll to zoom, and pan to explore.",
        ),
        section_card(
            rx.cond(
                LineageState.path_rows,
                rx.box(
                    rx.vstack(
                        rx.foreach(LineageState.path_rows, _link_row),
                        spacing="3",
                        width="100%",
                        align_items="stretch",
                    ),
                    max_height="28rem",
                    overflow="auto",
                    width="100%",
                ),
                empty_state("No Lineage Links", "No successful-run lineage edges are available for the selected task set."),
            ),
            rx.cond(
                LineageState.path_limit_message != "",
                rx.text(
                    LineageState.path_limit_message,
                    color="#92400e",
                    size="2",
                ),
                rx.fragment(),
            ),
            title="Lineage Paths",
            subtitle="Each row traces a complete source-to-sink path; branching tasks appear as multiple paths.",
        ),
        spacing="3",
        width="100%",
        align_items="stretch",
    )
    return app_shell(
        active_route="/lineage",
        page_title="Lineage",
        page_description="Visualise task dependencies, shared sources, and downstream sinks across successful runs.",
        content=content,
    )


__all__ = ["lineage_page"]
