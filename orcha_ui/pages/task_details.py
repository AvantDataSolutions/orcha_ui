from __future__ import annotations

from typing import Any

import reflex as rx

from orcha_ui.components.common import (
    detail_field,
    empty_state,
    overlay_panel,
    pre_block,
    section_card,
    tone_badge,
    workspace_selector,
)
from orcha_ui.components.layout import app_shell
from orcha_ui.components.run_slices import timeline_strip
from orcha_ui.constants import TASK_TIMELINE_WINDOWS
from orcha_ui.state import TaskDetailState


def _task_field(field: dict) -> rx.Component:
    return rx.box(
        detail_field(field["label"], field["value"], field["tone"], field["code"]),
        grid_column=rx.breakpoints(
            initial="span 12",
            md="span 6",
            xl=field["column_span"],
        ),
        width="100%",
        max_width="100%",
        min_width="0",
        overflow_wrap="anywhere",
    )


def _schedule_card(card: dict) -> rx.Component:
    return rx.box(
        rx.box(
            rx.vstack(
                rx.text(
                    "Frequency",
                    size="1",
                    color="#64748b",
                    text_transform="uppercase",
                    letter_spacing="0.06em",
                ),
                tone_badge(card["frequency"], "blue"),
                spacing="1",
                align_items="start",
            ),
            rx.vstack(
                rx.text(
                    "Trigger Runs",
                    size="1",
                    color="#64748b",
                    text_transform="uppercase",
                    letter_spacing="0.06em",
                ),
                rx.flex(
                    rx.foreach(card["trigger_runs"], lambda item: tone_badge(item, "slate")),
                    wrap="wrap",
                    gap="0.35rem",
                    width="100%",
                ),
                spacing="1",
                align_items="start",
            ),
            rx.vstack(
                rx.text(
                    "Config",
                    size="1",
                    color="#64748b",
                    text_transform="uppercase",
                    letter_spacing="0.06em",
                ),
                pre_block(card["config_text"], min_height="0", max_height="8rem"),
                spacing="1",
                align_items="stretch",
                min_width="0",
            ),
            display="grid",
            grid_template_columns=rx.breakpoints(
                initial="minmax(0, 1fr)",
                md="minmax(9rem, 0.45fr) minmax(12rem, 0.75fr) minmax(0, 2fr)",
            ),
            gap="0.75rem",
            align_items="start",
            width="100%",
        ),
        padding="0.65rem 0.8rem",
        border_radius="10px",
        border="1px solid rgba(148, 163, 184, 0.28)",
        border_left="3px solid #38bdf8",
        background_color="#f8fafc",
        min_width="0",
        width="100%",
    )


def _timeline_step_button(
    icon: str,
    hint: str,
    on_click: Any,
    disabled: bool | rx.Var[bool] = False,
) -> rx.Component:
    return rx.tooltip(
        rx.icon_button(
            rx.icon(icon, size=16),
            on_click=on_click,
            disabled=disabled,
            size="1",
            variant="soft",
            color_scheme="gray",
            cursor="pointer",
            aria_label=hint,
        ),
        content=hint,
    )


def _timeline_navigator() -> rx.Component:
    return rx.flex(
        rx.cond(
            TaskDetailState.timeline["limit_note"],
            rx.tooltip(
                rx.box(tone_badge(TaskDetailState.timeline["limit_note"], "amber")),
                content="Only the newest runs in this window are drawn. Pick a shorter window to see the rest.",
            ),
        ),
        _timeline_step_button("chevron_left", "Earlier window", TaskDetailState.shift_timeline(-1)),
        rx.segmented_control.root(
            *[rx.segmented_control.item(window, value=window) for window in TASK_TIMELINE_WINDOWS],
            value=TaskDetailState.timeline_window,
            on_change=TaskDetailState.set_timeline_window,
            size="1",
        ),
        _timeline_step_button(
            "chevron_right",
            "Later window",
            TaskDetailState.shift_timeline(1),
            disabled=TaskDetailState.timeline_is_live,
        ),
        _timeline_step_button(
            "chevrons_right",
            "Jump to now",
            TaskDetailState.show_latest_timeline,
            disabled=TaskDetailState.timeline_is_live,
        ),
        align="center",
        justify="end",
        wrap="wrap",
        gap="0.4rem",
    )


def _history_header_cell(label: str) -> rx.Component:
    # Sticky so the column headers stay visible while the history list scrolls.
    return rx.table.column_header_cell(
        label,
        position="sticky",
        top="0",
        background_color="#f1f5f9",
        z_index="1",
    )


def _history_row(row: dict) -> rx.Component:
    return rx.table.row(
        rx.table.cell(rx.text(row["run_id"], weight="medium", color="#0f172a", size="1")),
        rx.table.cell(rx.text(row["schedule"], size="1", color="#64748b")),
        rx.table.cell(tone_badge(row["status"], row["status_tone"])),
        rx.table.cell(rx.text(row["scheduled_time"], size="1", color="#475569")),
        rx.table.cell(rx.text(row["start_time"], size="1", color="#475569")),
        rx.table.cell(rx.text(row["end_time"], size="1", color="#475569")),
        on_click=rx.redirect(row["href"]),
        cursor="pointer",
        _hover={"background_color": "rgba(148, 163, 184, 0.12)"},
    )


def task_details_page() -> rx.Component:
    picker = section_card(
        rx.box(
            workspace_selector(
                TaskDetailState.workspace_picker_items,
                TaskDetailState.selected_workspace,
                TaskDetailState.select_workspace,
            ),
            rx.box(
                rx.text("Task", size="2", color="#64748b", text_transform="uppercase", letter_spacing="0.06em"),
                rx.select(
                    TaskDetailState.task_picker_items,
                    value=TaskDetailState.selected_task_label,
                    on_change=TaskDetailState.select_task_label,
                    placeholder="Select a task",
                    width="100%",
                    min_width="0",
                    max_width="100%",
                    overflow="hidden",
                ),
                min_width="0",
                width="100%",
            ),
            display="grid",
            grid_template_columns=rx.breakpoints(
                initial="minmax(0, 1fr)",
                lg="minmax(8rem, 0.6fr) minmax(0, 1.6fr)",
            ),
            gap="1rem",
            width="100%",
            min_width="0",
        ),
        title="Task Picker",
        subtitle="Choose the task to inspect and manage.",
    )

    details = rx.cond(
        TaskDetailState.has_task,
        rx.vstack(
            section_card(
                rx.box(
                    rx.foreach(TaskDetailState.task["fields"], _task_field),
                    display="grid",
                    grid_template_columns="repeat(12, minmax(0, 1fr))",
                    gap="0.9rem 1rem",
                    width="100%",
                ),
                title="Task Details",
                actions=rx.flex(
                    rx.button(TaskDetailState.task["toggle_label"], on_click=TaskDetailState.toggle_task, color_scheme="cyan"),
                    rx.button(
                        "Cancel Unstarted",
                        on_click=TaskDetailState.ask_cancel_unstarted,
                        variant="solid",
                        color_scheme="amber",
                    ),
                    rx.button("Delete Task", on_click=TaskDetailState.ask_delete_task, color_scheme="red"),
                    wrap="wrap",
                    spacing="3",
                ),
            ),
            section_card(
                timeline_strip(TaskDetailState.timeline["strip"]),
                title="Recent Runs",
                subtitle=TaskDetailState.timeline["description"],
                actions=_timeline_navigator(),
            ),
            section_card(
                rx.flex(
                    rx.box(
                        rx.text("Schedule", size="2", color="#64748b", text_transform="uppercase", letter_spacing="0.06em"),
                        rx.select(
                            TaskDetailState.schedule_picker_items,
                            value=TaskDetailState.selected_schedule_label,
                            on_change=TaskDetailState.select_schedule_label,
                            placeholder="Select a schedule",
                            width="100%",
                        ),
                        flex="1",
                        min_width="20rem",
                    ),
                    rx.box(
                        rx.text("Actions", size="2", color="#64748b", text_transform="uppercase", letter_spacing="0.06em"),
                        rx.hstack(
                            rx.button("Create Manual Run", on_click=TaskDetailState.create_manual_run, color_scheme="cyan"),
                            spacing="3",
                        ),
                    ),
                    wrap="wrap",
                    gap="1rem",
                    width="100%",
                ),
                rx.text_area(
                    value=TaskDetailState.manual_config_text,
                    on_change=TaskDetailState.set_manual_config_text,
                    min_height="12rem",
                    resize="vertical",
                    width="100%",
                ),
                title="Manual Run",
                subtitle="Review or override the schedule config before creating a manual run.",
            ),
            section_card(
                rx.cond(
                    TaskDetailState.task["schedule_cards"],
                    rx.vstack(
                        rx.foreach(TaskDetailState.task["schedule_cards"], _schedule_card),
                        spacing="2",
                        align_items="stretch",
                        width="100%",
                    ),
                    empty_state("No Schedules", "This task only supports manual or trigger-based runs."),
                ),
                title="Schedules",
                subtitle="Configured schedules and trigger dependencies for the selected task.",
            ),
            section_card(
                rx.box(
                    rx.table.root(
                        rx.table.header(
                            rx.table.row(
                                _history_header_cell("Run ID"),
                                _history_header_cell("Schedule"),
                                _history_header_cell("Status"),
                                _history_header_cell("Scheduled"),
                                _history_header_cell("Start"),
                                _history_header_cell("End"),
                            ),
                        ),
                        rx.table.body(
                            rx.foreach(TaskDetailState.task["run_history_rows"], _history_row),
                        ),
                        variant="surface",
                        size="1",
                        width="100%",
                    ),
                    max_height="34rem",
                    overflow="auto",
                    width="100%",
                ),
                title="Run History",
                subtitle="Recent run records with direct navigation into run details.",
            ),
            spacing="3",
            width="100%",
            align_items="stretch",
        ),
        empty_state("No Task Selected", "Choose a task from the picker to inspect its configuration and run history."),
    )

    content = rx.vstack(
        overlay_panel(
            is_open=TaskDetailState.show_cancel_modal,
            title="Cancel Unstarted Runs",
            body=rx.text("Cancel every queued run for the currently selected task?", color="#475569"),
            confirm_label="Cancel Runs",
            confirm_color="amber",
            on_confirm=TaskDetailState.confirm_cancel_unstarted,
            on_cancel=TaskDetailState.close_cancel_unstarted,
        ),
        overlay_panel(
            is_open=TaskDetailState.show_delete_modal,
            title="Delete Task",
            body=rx.vstack(
                rx.text("This permanently deletes the selected task and its run data.", color="#475569"),
                rx.text("Log records remain intact.", color="#64748b", size="2"),
                spacing="2",
                align_items="start",
            ),
            confirm_label="Delete Task",
            confirm_color="red",
            on_confirm=TaskDetailState.confirm_delete_task,
            on_cancel=TaskDetailState.close_delete_task,
        ),
        picker,
        details,
        spacing="3",
        width="100%",
        align_items="stretch",
    )
    return app_shell(
        active_route="/task_details",
        page_title="Task Details",
        page_description="Inspect task configuration, schedules, run history, and task-level operational actions.",
        content=content,
    )


__all__ = ["task_details_page"]