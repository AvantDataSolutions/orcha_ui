from typing import Any

import reflex as rx

from orcha_ui.state import RunTooltipState

# Very short runs are widened to this so they stay visible and clickable.
_MIN_RUN_WIDTH = "6px"
_TIMELINE_RADIUS = "10px"


def compact_run_strip(data: Any) -> rx.Component:
    return rx.cond(
        data["has_segments"],
        rx.box(
            rx.foreach(data["segments"], _render_segment),
            position="relative",
            width="100%",
            height="1.85rem",
            border="1px solid rgba(148, 163, 184, 0.22)",
            border_radius="16px",
            overflow="hidden",
            background="linear-gradient(180deg, rgba(248,250,252,0.98), rgba(226,232,240,0.65))",
            box_shadow="inset 0 1px 0 rgba(255,255,255,0.85), 0 4px 12px rgba(15,23,42,0.05)",
        ),
        _empty_strip(data["empty_text"]),
    )


def timeline_strip(data: Any) -> rx.Component:
    return rx.vstack(
        rx.hstack(
            _timeline_label(data["start_label"]),
            rx.spacer(),
            _timeline_label(data["end_label"]),
            width="100%",
            align="center",
        ),
        rx.cond(
            data["has_segments"],
            rx.box(
                rx.foreach(data["segments"], _render_segment),
                position="relative",
                width="100%",
                height="2rem",
                border="1px solid rgba(15,23,42,0.12)",
                border_radius=_TIMELINE_RADIUS,
                overflow="hidden",
                # The flat first layer tints the idle time between runs.
                background=(
                    "linear-gradient(rgba(148,163,184,0.18), rgba(148,163,184,0.18)), "
                    "linear-gradient(180deg, rgba(248,250,252,0.96), rgba(226,232,240,0.58))"
                ),
                box_shadow="inset 0 1px 0 rgba(255,255,255,0.8), 0 10px 22px rgba(15,23,42,0.05)",
            ),
            _empty_strip(data["empty_text"], radius=_TIMELINE_RADIUS),
        ),
        spacing="1",
        width="100%",
    )


def _render_segment(segment: Any) -> rx.Component:
    # Each segment is absolutely positioned within its strip. The position and size
    # MUST live on the <a> the hover-card trigger renders via `as_child`, not on the
    # inner box, which just fills it.
    run_box = rx.box(
        width="100%",
        height="100%",
        background_color=segment["color"],
        border_right="1px solid rgba(255,255,255,0.32)",
        box_shadow="inset 0 1px 0 rgba(255,255,255,0.22)",
        cursor="pointer",
        transition="filter 0.15s ease",
        _hover={"filter": "brightness(1.12) saturate(1.05)"},
    )

    return rx.hover_card.root(
        rx.hover_card.trigger(
            rx.link(
                run_box,
                href=segment["href"],
                text_decoration="none",
                display="block",
                position="absolute",
                # Never start so far right that the minimum width leaves the strip.
                left=f"min({segment['left']}, calc(100% - {_MIN_RUN_WIDTH}))",
                top=segment["top"],
                width=segment["width"],
                min_width=_MIN_RUN_WIDTH,
                height=segment["height"],
            ),
            as_child=True,
        ),
        rx.hover_card.content(
            run_tooltip_body(run_id=segment["run_id"]),
            side="top",
            side_offset=7,
            background_color="white",
            border="1px solid rgba(148,163,184,0.22)",
            border_radius="14px",
            box_shadow="0 16px 40px rgba(15,23,42,0.13), 0 2px 8px rgba(15,23,42,0.06)",
            padding="0.65rem 0.85rem",
            min_width="20rem",
            max_width="26rem",
        ),
        on_open_change=RunTooltipState.load(segment["run_id"]),
    )


# Memoised so that only the open tooltip subscribes to RunTooltipState. Inlined,
# every load would re-render the whole list of strips.
@rx.memo
def run_tooltip_body(run_id: rx.Var[str]) -> rx.Component:
    # Until this run's details arrive, the state still holds another run's.
    return rx.cond(
        RunTooltipState.run_id == run_id,
        rx.vstack(
            rx.foreach(RunTooltipState.fields, _render_tooltip_field),
            spacing="0",
            width="100%",
        ),
        rx.text("Loading…", size="1", color="#64748b", margin="0"),
    )


def _render_tooltip_field(field: Any) -> rx.Component:
    return rx.box(
        rx.text(
            field["label"],
            size="1",
            color="#64748b",
            weight="bold",
            line_height="1.25",
            margin="0",
        ),
        rx.text(
            field["value"],
            size="1",
            color="#1e293b",
            white_space="pre-wrap",
            font_family="'IBM Plex Mono', monospace",
            line_height="1.25",
            word_break="break-word",
            margin="0",
        ),
        display="grid",
        grid_template_columns="5rem minmax(0, 1fr)",
        gap="0.5rem",
        width="100%",
    )


def _empty_strip(text: str | rx.Var, radius: str = "14px") -> rx.Component:
    return rx.box(
        rx.hstack(
            rx.box(
                width="0.45rem",
                height="0.45rem",
                border_radius="999px",
                background="linear-gradient(180deg, #cbd5e1, #94a3b8)",
                flex_shrink="0",
            ),
            rx.text(text, color="#94a3b8", size="2", margin="0"),
            spacing="2",
            align="center",
        ),
        width="100%",
        padding="0.35rem 0.55rem",
        border="1px dashed rgba(148, 163, 184, 0.32)",
        border_radius=radius,
        background="linear-gradient(180deg, rgba(248,250,252,0.92), rgba(241,245,249,0.78))",
    )


def _timeline_label(text: str | rx.Var) -> rx.Component:
    return rx.box(
        rx.text(text, size="1", color="#475569", margin="0"),
        padding="0.12rem 0.45rem",
        border_radius="999px",
        background_color="rgba(255,255,255,0.75)",
        border="1px solid rgba(148,163,184,0.2)",
        box_shadow="0 2px 10px rgba(15,23,42,0.04)",
    )
