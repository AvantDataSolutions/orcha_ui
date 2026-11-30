from __future__ import annotations

import reflex as rx

from orcha_ui.components.common import (
    empty_state,
    filter_chip,
    metric,
    section_card,
    tone_badge,
)
from orcha_ui.components.layout import app_shell
from orcha_ui.state import LogsState


def _control(label: str, component: rx.Component) -> rx.Component:
    return rx.vstack(
        rx.text(label, size="2", color="#64748b", text_transform="uppercase", letter_spacing="0.06em"),
        component,
        spacing="2",
        align_items="start",
        min_width="12rem",
    )


def _log_entry(entry: dict) -> rx.Component:
    return rx.el.details(
        rx.el.summary(
            rx.box(
                rx.text(
                    entry["created"],
                    size="1",
                    color="#64748b",
                    white_space="nowrap",
                    line_height="1",
                    margin="0",
                    flex_shrink="0",
                    align_self="center",
                ),
                rx.box(
                    tone_badge(entry["source"], "slate"),
                    display="flex",
                    align_items="center",
                    align_self="center",
                    width="100%",
                    min_width="0",
                    overflow="hidden",
                ),
                rx.text(
                    entry["text"],
                    color="#0f172a",
                    size="2",
                    line_height="1.2",
                    margin="0",
                    flex="1",
                    min_width="0",
                    overflow="hidden",
                    white_space="nowrap",
                    text_overflow="ellipsis",
                    custom_attrs={"title": entry["text"]},
                    align_self="center",
                ),
                rx.hstack(
                    tone_badge(entry["category"], "blue"),
                    tone_badge(entry["actor"], "purple"),
                    spacing="1",
                    align="center",
                    flex_shrink="0",
                ),
                rx.hstack(
                    rx.text(
                        "Payload",
                        size="1",
                        color="#64748b",
                        weight="medium",
                        line_height="1",
                        margin="0",
                    ),
                    rx.icon("chevron_right", size=15, color="#64748b", class_name="log-entry-chevron"),
                    spacing="1",
                    align="center",
                    justify="center",
                    flex_shrink="0",
                    align_self="center",
                ),
                display="grid",
                grid_template_columns="9rem 8rem minmax(0, 1fr) auto auto",
                width="100%",
                align_items="center",
                gap="0.6rem",
                min_height="2rem",
            ),
            cursor="pointer",
            padding="0.65rem 0.75rem",
            width="100%",
        ),
        rx.box(
            rx.text(
                entry["json"],
                margin="0",
                white_space="pre-wrap",
                font_family="'IBM Plex Mono', monospace",
                font_size="0.76rem",
                line_height="1.45",
            ),
            border_top="1px solid #cbd5e1",
            background_color="#f1f5f9",
            padding="0.65rem 0.75rem",
            width="100%",
            max_height="14rem",
            overflow="auto",
        ),
        class_name="log-entry",
        width="100%",
        border_radius="10px",
        border="1px solid #cbd5e1",
        background_color="#ffffff",
        overflow="hidden",
        box_shadow="0 1px 2px rgba(15, 23, 42, 0.05)",
    )


def logs_page() -> rx.Component:
    content = rx.vstack(
        section_card(
            rx.flex(
                _control(
                    "Start",
                    rx.input(
                        value=LogsState.start_time_text,
                        on_change=LogsState.set_start_time_text,
                        type="datetime-local",
                        width="100%",
                    ),
                ),
                _control(
                    "End",
                    rx.input(
                        value=LogsState.end_time_text,
                        on_change=LogsState.set_end_time_text,
                        type="datetime-local",
                        width="100%",
                    ),
                ),
                _control(
                    "Limit",
                    rx.input(
                        value=LogsState.limit_text,
                        on_change=LogsState.set_limit_text,
                        type="number",
                        width="8rem",
                    ),
                ),
                wrap="wrap",
                gap="1rem",
                width="100%",
            ),
            rx.flex(
                metric("Last Refreshed", LogsState.last_refreshed, "slate"),
                metric("Refresh Mode", rx.cond(LogsState.refresh_disabled, "Static End Time", "Live Window"), rx.cond(LogsState.refresh_disabled, "amber", "green")),
                wrap="wrap",
                gap="1rem",
                width="100%",
            ),
            rx.vstack(
                rx.text("Sources", size="2", color="#64748b", text_transform="uppercase", letter_spacing="0.06em"),
                rx.flex(
                    rx.foreach(
                        LogsState.source_filters,
                        lambda item: filter_chip(item["label"], item["active"], LogsState.toggle_source(item["label"])),
                    ),
                    wrap="wrap",
                    gap="0.65rem",
                    width="100%",
                ),
                spacing="2",
                align_items="stretch",
                width="100%",
            ),
            title="Log Filters",
            subtitle="Filter the operational log stream by time window, source, and record count.",
        ),
        rx.cond(
            LogsState.has_entries,
            section_card(
                rx.box(
                    rx.vstack(
                        rx.foreach(LogsState.entries, _log_entry),
                        spacing="1",
                        width="100%",
                        align_items="stretch",
                    ),
                    max_height="42rem",
                    overflow="auto",
                    padding="0.55rem",
                    border="1px solid #cbd5e1",
                    border_radius="12px",
                    background_color="#eaf0f7",
                    width="100%",
                ),
                title="Entries",
                subtitle="Recent log records matching the current filters.",
            ),
            empty_state("No Logs Found", "No log records matched the selected time range and source filters."),
        ),
        spacing="3",
        width="100%",
        align_items="stretch",
    )
    actions = rx.hstack(
        rx.button("Now", on_click=LogsState.set_now, color_scheme="cyan", size="2"),
        rx.button("Refresh", on_click=LogsState.refresh, variant="soft", color_scheme="gray", size="2"),
        spacing="2",
    )
    return app_shell(
        active_route="/logs",
        page_title="Logs",
        page_description="Operational log explorer with source filtering and explicit time-window control.",
        content=content,
        actions=actions,
    )


__all__ = ["logs_page"]