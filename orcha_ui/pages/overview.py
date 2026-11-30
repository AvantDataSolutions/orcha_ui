import reflex as rx

from orcha_ui.components.common import (
    empty_state,
    filter_chip,
    metric,
    section_card,
    tone_badge,
)
from orcha_ui.components.layout import app_shell
from orcha_ui.components.run_slices import compact_run_strip
from orcha_ui.state import OverviewState


def _control(
    label: str,
    component: rx.Component,
    *,
    flex: str = "1 1 0",
) -> rx.Component:
    return rx.vstack(
        rx.text(label, size="2", color="#64748b", text_transform="uppercase", letter_spacing="0.06em"),
        component,
        spacing="1",
        align_items="start",
        min_width="0",
        flex=flex,
    )


def _scheduler_card() -> rx.Component:
    metrics = (
        metric("Started", OverviewState.scheduler["started"], OverviewState.scheduler["started_tone"]),
        metric("Last Active", OverviewState.scheduler["last_active"], OverviewState.scheduler["last_active_tone"]),
        metric("Last Refreshed", OverviewState.last_refreshed, "slate"),
    )
    return section_card(
        # A wrapping flex row rather than an equal-column grid: each metric takes
        # the width its content needs (the timestamp is much wider than the
        # others), sitting side by side where they fit and wrapping where not.
        rx.box(
            *[rx.box(item, flex="1 1 auto") for item in metrics],
            display="flex",
            flex_wrap="wrap",
            gap="0.65rem 1rem",
            width="100%",
        ),
        title="Scheduler",
        subtitle="Process heartbeat and refresh status.",
    )


def _task_summary_card() -> rx.Component:
    summary = OverviewState.overview_summary
    return section_card(
        rx.box(
            metric("Active", summary["active"], rx.cond(summary["active"] > 0, "green", "slate")),
            metric("Latest Run Failed", summary["failing"], rx.cond(summary["failing"] > 0, "alert", "slate")),
            metric("In Error", summary["error"], rx.cond(summary["error"] > 0, "alert", "slate")),
            display="grid",
            grid_template_columns="repeat(auto-fit, minmax(6.5rem, 1fr))",
            gap="0.65rem",
            width="100%",
        ),
        metric(
            "Failed Runs (Last 24h)",
            summary["failed_24h"],
            rx.cond(summary["failed_24h"] > 0, "alert", "slate"),
        ),
        title="Task Summary",
        subtitle="Task state and latest run outcome.",
    )


def _filters_card() -> rx.Component:
    return section_card(
        rx.flex(
            _control(
                "Task Types",
                rx.flex(
                    rx.foreach(
                        OverviewState.tag_filters,
                        lambda item: filter_chip(item["label"], item["active"], OverviewState.toggle_tag(item["label"])),
                    ),
                    wrap="wrap",
                    gap="0.45rem",
                    width="100%",
                ),
            ),
            _control(
                "Workspaces",
                rx.flex(
                    rx.foreach(
                        OverviewState.workspace_filters,
                        lambda item: filter_chip(item["label"], item["active"], OverviewState.toggle_workspace(item["label"])),
                    ),
                    wrap="wrap",
                    gap="0.45rem",
                    width="100%",
                ),
            ),
            _control(
                "Flags",
                rx.vstack(
                    rx.checkbox(
                        "Failures only",
                        checked=OverviewState.failures_only,
                        on_change=OverviewState.toggle_failures_only,
                    ),
                    rx.checkbox(
                        "Show disabled tasks",
                        checked=OverviewState.show_disabled,
                        on_change=OverviewState.toggle_show_disabled,
                    ),
                    spacing="1",
                    align_items="start",
                ),
                flex="0 0 auto",
            ),
            rx.button(
                "Refresh",
                on_click=OverviewState.refresh,
                color_scheme="cyan",
                size="2",
                align_self="start",
                flex="0 0 auto",
                flex_shrink="0",
            ),
            wrap="wrap",
            gap="0.9rem",
            width="100%",
            align_items="start",
        ),
        title="Filters",
        subtitle="Task types, workspaces, and operational flags.",
    )


def _task_strip(label: str, content: rx.Component) -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.text(
                label,
                size="2",
                color="#64748b",
                line_height="1.1",
                margin="0 0 3px 0",
            ),
            rx.box(content, width="100%"),
            spacing="0",
            width="100%",
            align_items="stretch",
        ),
        width="100%",
    )


def _status_badge(card: dict) -> rx.Component:
    return tone_badge(
        card["status"],
        card["status_tone"],
        quiet_neutral=False,
    )


def _task_fact(
    label: str,
    value: str | rx.Var,
    *,
    color: str | rx.Var = "#0f172a",
) -> rx.Component:
    return rx.vstack(
        rx.text(
            label,
            size="1",
            color="#64748b",
            text_transform="uppercase",
            letter_spacing="0.06em",
            line_height="1.1",
            margin="0 0 3px 0",
        ),
        rx.text(value, size="2", color=color, weight="medium", line_height="1.35"),
        spacing="1",
        width="100%",
        align_items="start",
    )


def _task_card(card: dict) -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.hstack(
                rx.link(
                    rx.heading(card["name"], size="4", color="#0f172a"),
                    href=card["task_href"],
                    text_decoration="none",
                ),
                rx.spacer(),
                _status_badge(card),
                width="100%",
                align="center",
                spacing="2",
            ),
            rx.text(card["description"], color="#475569", size="2"),
            rx.box(
                _task_fact(
                    "Last Active",
                    card["last_active"],
                    color=rx.cond(card["last_active_tone"] == "red", "#b91c1c", "#166534"),
                ),
                _task_fact("Last Run", card["last_run"]),
                _task_fact("Next Scheduled", card["next_scheduled"]),
                display="grid",
                grid_template_columns="repeat(auto-fit, minmax(9.5rem, 1fr))",
                gap="0.75rem",
                width="100%",
            ),
            _task_strip("Recent Runs", compact_run_strip(card["recent_runs"])),
            spacing="1",
            align_items="stretch",
            width="100%",
        ),
        width="100%",
        padding="0.75rem 0.85rem",
        border_radius="14px",
        border=rx.cond(
            card["highlight_error"],
            "1px solid rgba(220, 38, 38, 0.55)",
            rx.cond(card["highlight_disabled"], "1px solid rgba(100, 116, 139, 0.55)", "1px solid rgba(148, 163, 184, 0.28)"),
        ),
        border_left=rx.cond(
            card["highlight_error"],
            "4px solid #dc2626",
            rx.cond(card["highlight_disabled"], "4px solid #475569", "4px solid transparent"),
        ),
        background_color=rx.cond(
            card["highlight_error"],
            "rgba(254, 226, 226, 0.85)",
            rx.cond(card["highlight_disabled"], "rgba(241, 245, 249, 0.9)", "#ffffff"),
        ),
        box_shadow="0 2px 8px rgba(15, 23, 42, 0.08)",
        opacity=rx.cond(card["highlight_disabled"], "0.75", "1"),
    )


def _workspace_group(group: dict) -> rx.Component:
    # No white panel wrapper here — task cards are white and sit directly on the
    # blue page background so each card reads as a distinct, elevated card.
    return rx.vstack(
        rx.heading(group["workspace"], size="4", color="#0f172a"),
        rx.box(
            rx.foreach(group["task_cards"], _task_card),
            display="grid",
            grid_template_columns="repeat(auto-fill, minmax(32rem, 1fr))",
            gap="0.9rem",
            width="100%",
        ),
        spacing="2",
        width="100%",
        align_items="stretch",
    )


def overview_page() -> rx.Component:
    content = rx.vstack(
        rx.box(
            rx.box(
                _filters_card(),
                grid_column=rx.breakpoints(initial="1 / -1", xl="span 2"),
                min_width="0",
                width="100%",
            ),
            rx.box(_scheduler_card(), min_width="0", width="100%"),
            rx.box(_task_summary_card(), min_width="0", width="100%"),
            display="grid",
            grid_template_columns=rx.breakpoints(
                initial="repeat(2, minmax(0, 1fr))",
                xl="repeat(4, minmax(0, 1fr))",
            ),
            gap="0.9rem",
            width="100%",
            align_items="stretch",
        ),
        rx.cond(
            OverviewState.is_loading,
            rx.center(
                rx.spinner(size="3"),
                width="100%",
                min_height="8rem",
                padding="2rem",
            ),
            rx.cond(
                OverviewState.has_workspace_groups,
                rx.vstack(
                    rx.foreach(OverviewState.workspace_groups, _workspace_group),
                    spacing="3",
                    width="100%",
                    align_items="stretch",
                ),
                empty_state("No Tasks Found", "No tasks matched the current overview filters."),
            ),
        ),
        spacing="3",
        width="100%",
        align_items="stretch",
    )
    return app_shell(
        active_route="/overview",
        page_title="Overview",
        page_description="Operational snapshot of scheduler health, task activity, and recent run timelines.",
        content=content,
    )


__all__ = ["overview_page"]