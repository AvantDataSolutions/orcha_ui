from __future__ import annotations

NAV_ITEMS = [
    {
        "name": "Overview",
        "route": "/overview",
        "icon": "layout_dashboard",
        "title": "Overview | Orcha",
        "description": "Overview of current Orcha tasks and runs.",
    },
    {
        "name": "Run Details",
        "route": "/run_details",
        "icon": "circle_play",
        "title": "Run Details | Orcha",
        "description": "View the details of a specific run.",
    },
    {
        "name": "Task Details",
        "route": "/task_details",
        "icon": "list_checks",
        "title": "Task Details | Orcha",
        "description": "View the details of a specific task.",
    },
    {
        "name": "Logs",
        "route": "/logs",
        "icon": "scroll_text",
        "title": "Logs | Orcha",
        "description": "Explore application logs with date range and source filters.",
    },
    {
        "name": "Threads",
        "route": "/threads",
        "icon": "activity",
        "title": "Threads | Orcha",
        "description": "Health and lifecycle of supervised background threads.",
    },
    {
        "name": "Lineage",
        "route": "/lineage",
        "icon": "workflow",
        "title": "Lineage | Orcha",
        "description": "Explore data lineage and workflow dependencies within Orcha.",
    },
    {
        "name": "KVDB Explorer",
        "route": "/kvdb",
        "icon": "database",
        "title": "KVDB Explorer | Orcha",
        "description": "Inspect and edit KVDB entries.",
    },
]

USER_LABEL = "User: user@orcha"

APP_VERSION = "v2"
APP_VERSION_TONE = "beta"  # shown next to APP_VERSION; set to "" to hide the tag

RUN_STATUS_COLORS = {
    "success": "#16a34a",
    "failed": "#dc2626",
    "warn": "#f59e0b",
    "warning": "#f59e0b",
    "queued": "#2563eb",
    "running": "#7c3aed",
    "cancelled": "#64748b",
    "unstarted": "#2563eb",
    "unknown": "#94a3b8",
}

NODE_KIND_COLORS = {
    "root": "#e2e8f0",
    "module": "#0f172a",
    "entity": "#0ea5e9",
    "table": "#0891b2",
    "source": "#06b6d4",
    "sink": "#14b8a6",
    "mid": "#334155",
}
# Windows the Recent Runs navigator on the task page offers: label -> (hours, how
# the card's subtitle names it).
TASK_TIMELINE_WINDOWS: dict[str, tuple[int, str]] = {
    "2h": (2, "2 hours"),
    "6h": (6, "6 hours"),
    "12h": (12, "12 hours"),
    "1d": (24, "day"),
    "2d": (48, "2 days"),
    "7d": (168, "7 days"),
}
TASK_TIMELINE_DEFAULT_WINDOW = "2d"
