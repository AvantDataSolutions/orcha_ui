"""Page states.

Reflex runs sync event handlers on the event loop, so anything that touches the
database is called through ``asyncio.to_thread`` from an async handler. State is
read before the call and applied after it, back on the loop.
"""

from __future__ import annotations

import asyncio
from datetime import datetime as dt
from datetime import timedelta as td

import reflex as rx

from orcha_ui.constants import TASK_TIMELINE_DEFAULT_WINDOW, TASK_TIMELINE_WINDOWS
from orcha_ui.services import queries
from orcha_ui.services.formatting import to_datetime_local
from orcha_ui.services.types import (
    KvEntry,
    KvEntryResult,
    KvListingResult,
    LabelValueItem,
    LineageLegendItem,
    LineagePathRow,
    LineageQueryResult,
    LineageTaskFilter,
    LogEntry,
    LogsQueryResult,
    OverviewQueryResult,
    OverviewSummary,
    RunDetailPayload,
    RunDetailQueryResult,
    RunTooltipField,
    SchedulerSummary,
    TaskDetailPayload,
    TaskDetailQueryResult,
    TaskRunTimeline,
    ThreadInstanceGroup,
    ThreadsQueryResult,
    ToggleFilter,
    WorkspaceGroup,
)


def _empty_task_detail_payload() -> TaskDetailPayload:
    return {
        "task_id": "",
        "task_href": "",
        "name": "",
        "description": "",
        "status": "",
        "status_tone": "slate",
        "toggle_label": "Enable Task",
        "toggle_tone": "blue",
        "fields": [],
        "schedule_cards": [],
        "schedule_options": [],
        "default_schedule_value": "",
        "manual_config_text": "{}",
        "run_history_rows": [],
    }


def _empty_task_run_timeline() -> TaskRunTimeline:
    return {
        "strip": {
            "has_segments": False,
            "segments": [],
            "empty_text": "No runs in this window",
            "start_label": "",
            "end_label": "",
        },
        "description": "",
        "limit_note": "",
    }


def _empty_run_detail_payload() -> RunDetailPayload:
    return {
        "run_id": "",
        "task_id": "",
        "task_href": "",
        "task_name": "",
        "task_description": "",
        "task_status": "",
        "task_status_tone": "slate",
        "task_fields": [],
        "fields": [],
        "config_text": "{}",
        "full_output": "No output",
        "summarised_output": "No output",
        "triggered_run_id": "",
        "triggered_run_href": "",
        "can_cancel": False,
    }


def _parse_int(value: str | int | None, default: int) -> int:
    try:
        parsed = int(value) if value not in (None, "") else default
    except (TypeError, ValueError):
        return default
    return parsed


def _build_picker(
    options: list[LabelValueItem],
    selected_value: str | None,
) -> tuple[list[str], dict[str, str], dict[str, str], str]:
    items: list[str] = []
    lookup: dict[str, str] = {}
    reverse_lookup: dict[str, str] = {}
    selected_label = ""
    selected_text = str(selected_value or "")
    for option in options:
        label = option["label"]
        value = option["value"]
        items.append(label)
        lookup[label] = value
        reverse_lookup[value] = label
        if value == selected_text:
            selected_label = label
    if not selected_label and items:
        selected_label = items[0]
    return items, lookup, reverse_lookup, selected_label


def _result_toast(ok: bool, message: str):
    """Feedback that surfaces where the user is looking, regardless of scroll."""
    return rx.toast.success(message) if ok else rx.toast.error(message)


def _route_param(state: rx.State, name: str) -> str:
    """Read a dynamic route arg (e.g. ``[task_id]``), or "" if it is not set."""
    # Reflex adds a var to the state for each arg when the route is registered.
    return str(getattr(state, name, "") or "")


class RunTooltipState(rx.State):
    """The run strip tooltip that is currently loaded. Only one is open at a time."""

    run_id: str = ""
    fields: list[RunTooltipField] = []

    @rx.event
    async def load(self, run_id: str, is_open: bool):
        if not is_open:
            return
        fields = await asyncio.to_thread(queries.get_run_tooltip, run_id)
        self.run_id = run_id
        self.fields = fields


class OverviewState(rx.State):
    show_disabled: bool = False
    failures_only: bool = False
    last_refreshed: str = ""
    scheduler: SchedulerSummary = {
        "started": "Not Active",
        "started_tone": "red",
        "last_active": "Not Active",
        "last_active_tone": "red",
    }
    overview_summary: OverviewSummary = {
        "active": 0,
        "failing": 0,
        "error": 0,
        "failed_24h": 0,
    }
    workspace_groups: list[WorkspaceGroup] = []
    is_loading: bool = True
    tag_filters: list[ToggleFilter] = [{"label": "all", "active": True}]
    workspace_filters: list[ToggleFilter] = [{"label": "All Workspaces", "active": True}]
    selected_tags: list[str] = ["all"]
    selected_workspaces: list[str] = ["All Workspaces"]

    @rx.var
    def has_workspace_groups(self) -> bool:
        return len(self.workspace_groups) > 0

    def _apply_payload(self, payload: OverviewQueryResult) -> None:
        self.last_refreshed = payload["last_refreshed"]
        self.scheduler = payload["scheduler"]
        self.overview_summary = payload["overview_summary"]
        self.workspace_groups = payload["workspace_groups"]
        self.selected_tags = payload["selected_tags"]
        self.selected_workspaces = payload["selected_workspaces"]
        selected_tag_set = set(self.selected_tags)
        self.tag_filters = [
            {"label": tag, "active": tag in selected_tag_set}
            for tag in payload["available_tags"]
        ]
        selected_workspace_set = set(self.selected_workspaces)
        self.workspace_filters = [
            {"label": workspace, "active": workspace in selected_workspace_set}
            for workspace in payload["available_workspaces"]
        ]

    async def _load_payload(self) -> None:
        payload = await asyncio.to_thread(
            queries.get_overview_payload,
            selected_tags=list(self.selected_tags),
            selected_workspaces=list(self.selected_workspaces),
            show_disabled=self.show_disabled,
            failures_only=self.failures_only,
        )
        self._apply_payload(payload)

    async def _reload(self):
        # Flush `is_loading` to the client (yield) so the spinner renders before the
        # query runs, then clear it once the fresh payload is applied.
        self.is_loading = True
        yield
        try:
            await self._load_payload()
        finally:
            self.is_loading = False

    @rx.event
    async def load(self):
        async for _ in self._reload():
            yield

    @rx.event
    async def toggle_show_disabled(self, checked: bool):
        self.show_disabled = bool(checked)
        async for _ in self._reload():
            yield

    @rx.event
    async def toggle_failures_only(self, checked: bool):
        self.failures_only = bool(checked)
        async for _ in self._reload():
            yield

    @rx.event
    async def toggle_tag(self, tag: str):
        if tag == "all":
            self.selected_tags = ["all"]
        else:
            current = {value for value in self.selected_tags if value != "all"}
            if tag in current:
                current.remove(tag)
            else:
                current.add(tag)
            self.selected_tags = sorted(current) if current else ["all"]
        async for _ in self._reload():
            yield

    @rx.event
    async def toggle_workspace(self, workspace: str):
        if workspace == "All Workspaces":
            self.selected_workspaces = ["All Workspaces"]
        else:
            current = {value for value in self.selected_workspaces if value != "All Workspaces"}
            if workspace in current:
                current.remove(workspace)
            else:
                current.add(workspace)
            self.selected_workspaces = sorted(current) if current else ["All Workspaces"]
        async for _ in self._reload():
            yield

    @rx.event
    async def refresh(self):
        async for _ in self._reload():
            yield
        yield rx.toast.info("Overview refreshed")


class TaskDetailState(rx.State):
    workspace_picker_items: list[str] = []
    selected_workspace: str = "All"
    task_picker_items: list[str] = []
    task_picker_lookup: dict[str, str] = {}
    selected_task_label: str = ""
    exists: bool = False
    task: TaskDetailPayload = _empty_task_detail_payload()
    schedule_picker_items: list[str] = []
    schedule_picker_lookup: dict[str, str] = {}
    schedule_config_lookup: dict[str, str] = {}
    selected_schedule_label: str = ""
    manual_config_text: str = "{}"
    status_message: str = ""
    status_tone: str = "blue"
    show_delete_modal: bool = False
    show_cancel_modal: bool = False
    timeline_window: str = TASK_TIMELINE_DEFAULT_WINDOW
    # When the Recent Runs window ends, as an ISO timestamp; empty while it ends now.
    timeline_end: str = ""
    timeline: TaskRunTimeline = _empty_task_run_timeline()

    @rx.var
    def has_task(self) -> bool:
        return self.exists

    @rx.var
    def timeline_is_live(self) -> bool:
        return not self.timeline_end

    def _apply_payload(self, payload: TaskDetailQueryResult) -> None:
        self.workspace_picker_items = payload["workspace_options"]
        self.selected_workspace = payload["selected_workspace"]
        items, lookup, _reverse, selected_label = _build_picker(
            payload["task_options"],  # type: ignore[arg-type]
            payload["selected_task_id"],
        )
        self.task_picker_items = items
        self.task_picker_lookup = lookup
        self.selected_task_label = selected_label
        self.exists = payload["exists"]
        self.task = payload["task"] or _empty_task_detail_payload()
        if self.exists:
            schedule_options = self.task["schedule_options"]
            schedule_items, schedule_lookup, _schedule_reverse, selected_schedule_label = _build_picker(
                schedule_options,  # type: ignore[arg-type]
                self.task["default_schedule_value"],
            )
            self.schedule_picker_items = schedule_items
            self.schedule_picker_lookup = schedule_lookup
            self.selected_schedule_label = selected_schedule_label
            self.schedule_config_lookup = {
                option["label"]: option["config_text"]
                for option in schedule_options
            }
            self.manual_config_text = self.schedule_config_lookup.get(
                self.selected_schedule_label,
                self.task["manual_config_text"],
            )
        else:
            self.schedule_picker_items = []
            self.schedule_picker_lookup = {}
            self.schedule_config_lookup = {}
            self.selected_schedule_label = ""
            self.manual_config_text = "{}"

    async def _load_task(self, task_id: str | None, workspace: str | None = None) -> None:
        previous_task_id = self.task["task_id"]
        payload = await asyncio.to_thread(queries.get_task_detail_payload, task_id, workspace)
        self._apply_payload(payload)
        if self.task["task_id"] != previous_task_id:
            # A different task starts at its latest runs, in the window already picked.
            self.timeline_end = ""
        await self._load_timeline()

    async def _load_timeline(self) -> None:
        self.timeline = await asyncio.to_thread(
            queries.get_task_run_timeline,
            str(self.task["task_id"]),
            self.timeline_window,
            dt.fromisoformat(self.timeline_end) if self.timeline_end else None,
        )

    @rx.event
    async def set_timeline_window(self, window: str | list[str]) -> None:
        # The segmented control is single-select, so it always sends a string.
        if not isinstance(window, str) or window not in TASK_TIMELINE_WINDOWS:
            return
        self.timeline_window = window
        await self._load_timeline()

    @rx.event
    async def shift_timeline(self, steps: int) -> None:
        window_end = dt.fromisoformat(self.timeline_end) if self.timeline_end else None
        new_end = queries.shift_timeline_end(self.timeline_window, window_end, steps, dt.now())
        self.timeline_end = new_end.isoformat() if new_end else ""
        await self._load_timeline()

    @rx.event
    async def show_latest_timeline(self) -> None:
        self.timeline_end = ""
        await self._load_timeline()

    @rx.event
    async def load_from_route(self) -> None:
        self.status_message = "Ready."
        self.status_tone = "blue"
        await self._load_task(_route_param(self, "task_id"), self.selected_workspace)

    @rx.event
    async def select_workspace(self, workspace: str) -> rx.event.EventSpec:
        self.selected_workspace = workspace if workspace in self.workspace_picker_items else "All"
        task_options = await asyncio.to_thread(queries.list_task_options, self.selected_workspace)
        task_items, task_lookup, _task_reverse, selected_task_label = _build_picker(
            task_options,
            str(self.task["task_id"]),
        )
        self.task_picker_items = task_items
        self.task_picker_lookup = task_lookup
        self.selected_task_label = selected_task_label
        task_id = task_lookup.get(selected_task_label, "")
        await self._load_task(task_id, self.selected_workspace)
        return rx.redirect(f"/task_details/{task_id}" if task_id else "/task_details")

    @rx.event
    async def select_task_label(self, label: str) -> rx.event.EventSpec:
        task_id = self.task_picker_lookup.get(label, "")
        self.selected_task_label = label
        self.status_message = "Ready."
        self.status_tone = "blue"
        await self._load_task(task_id, self.selected_workspace)
        if task_id:
            return rx.redirect(f"/task_details/{task_id}")
        return rx.redirect("/task_details")

    @rx.event
    def select_schedule_label(self, label: str) -> None:
        self.selected_schedule_label = label
        self.manual_config_text = self.schedule_config_lookup.get(label, self.manual_config_text)

    @rx.event
    def set_manual_config_text(self, value: str) -> None:
        self.manual_config_text = value

    @rx.event
    async def toggle_task(self):
        task_id = str(self.task["task_id"])
        if not task_id:
            return rx.toast.error("Task not found")
        message = await asyncio.to_thread(queries.toggle_task_status, task_id)
        await self._load_task(task_id, self.selected_workspace)
        return rx.toast.success(message)

    @rx.event
    def ask_cancel_unstarted(self) -> None:
        self.show_cancel_modal = True

    @rx.event
    def close_cancel_unstarted(self) -> None:
        self.show_cancel_modal = False

    @rx.event
    async def confirm_cancel_unstarted(self):
        task_id = str(self.task["task_id"])
        self.show_cancel_modal = False
        message = await asyncio.to_thread(queries.cancel_unstarted_runs, task_id)
        await self._load_task(task_id, self.selected_workspace)
        return rx.toast.success(message)

    @rx.event
    async def create_manual_run(self):
        task_id = str(self.task["task_id"])
        schedule_id = self.schedule_picker_lookup.get(self.selected_schedule_label, "")
        message, _run_id = await asyncio.to_thread(
            queries.create_manual_run, task_id, schedule_id, self.manual_config_text
        )
        await self._load_task(task_id, self.selected_workspace)
        return _result_toast("created" in message.lower(), message)

    @rx.event
    def ask_delete_task(self) -> None:
        self.show_delete_modal = True

    @rx.event
    def close_delete_task(self) -> None:
        self.show_delete_modal = False

    @rx.event
    async def confirm_delete_task(self):
        task_id = str(self.task["task_id"])
        self.show_delete_modal = False
        deleted, message = await asyncio.to_thread(queries.delete_task, task_id)
        if deleted:
            await self._load_task(None, self.selected_workspace)
            return [rx.toast.success(message), rx.redirect("/overview")]
        await self._load_task(task_id, self.selected_workspace)
        return rx.toast.error(message)


class RunDetailState(rx.State):
    workspace_picker_items: list[str] = []
    selected_workspace: str = "All"
    task_picker_items: list[str] = []
    task_picker_lookup: dict[str, str] = {}
    selected_task_label: str = ""
    run_picker_items: list[str] = []
    run_picker_lookup: dict[str, str] = {}
    selected_run_label: str = ""
    exists: bool = False
    run: RunDetailPayload = _empty_run_detail_payload()
    show_full_output: bool = False
    show_cancel_modal: bool = False
    status_message: str = ""
    status_tone: str = "blue"

    @rx.var
    def has_run(self) -> bool:
        return self.exists

    def _apply_payload(self, payload: RunDetailQueryResult) -> None:
        self.workspace_picker_items = payload["workspace_options"]
        self.selected_workspace = payload["selected_workspace"]
        task_items, task_lookup, _task_reverse, selected_task_label = _build_picker(
            payload["task_options"],  # type: ignore[arg-type]
            payload["selected_task_id"],
        )
        run_items, run_lookup, _run_reverse, selected_run_label = _build_picker(
            payload["run_options"],  # type: ignore[arg-type]
            payload["selected_run_id"],
        )
        self.task_picker_items = task_items
        self.task_picker_lookup = task_lookup
        self.selected_task_label = selected_task_label
        self.run_picker_items = run_items
        self.run_picker_lookup = run_lookup
        self.selected_run_label = selected_run_label
        self.exists = payload["exists"]
        self.run = payload["run"] or _empty_run_detail_payload()
        self.show_full_output = False

    async def _load_run(self, run_id: str | None, workspace: str | None = None) -> None:
        payload = await asyncio.to_thread(queries.get_run_detail_payload, run_id, workspace)
        self._apply_payload(payload)

    @rx.event
    async def load_from_route(self) -> None:
        self.status_message = "Ready."
        self.status_tone = "blue"
        await self._load_run(_route_param(self, "run_id"), self.selected_workspace)

    @rx.event
    async def select_workspace(self, workspace: str) -> rx.event.EventSpec:
        self.selected_workspace = workspace if workspace in self.workspace_picker_items else "All"
        task_options = await asyncio.to_thread(queries.list_task_options, self.selected_workspace)
        task_items, task_lookup, _task_reverse, selected_task_label = _build_picker(
            task_options,
            str(self.run["task_id"]),
        )
        self.task_picker_items = task_items
        self.task_picker_lookup = task_lookup
        self.selected_task_label = selected_task_label
        task_id = task_lookup.get(selected_task_label, "")
        run_options = await asyncio.to_thread(queries.list_run_options, task_id)
        if not run_options:
            self.run_picker_items = []
            self.run_picker_lookup = {}
            self.selected_run_label = ""
            self.exists = False
            self.run = _empty_run_detail_payload()
            return rx.redirect("/run_details")
        next_run_id = run_options[0]["value"]
        await self._load_run(next_run_id, self.selected_workspace)
        return rx.redirect(f"/run_details/{next_run_id}")

    @rx.event
    async def select_task_label(self, label: str) -> rx.event.EventSpec:
        task_id = self.task_picker_lookup.get(label, "")
        self.selected_task_label = label
        self.status_message = "Ready."
        self.status_tone = "blue"
        run_options = await asyncio.to_thread(queries.list_run_options, task_id)
        if not run_options:
            self.run_picker_items = []
            self.run_picker_lookup = {}
            self.selected_run_label = ""
            self.exists = False
            self.run = _empty_run_detail_payload()
            return rx.redirect("/run_details")
        next_run_id = run_options[0]["value"]
        await self._load_run(next_run_id, self.selected_workspace)
        return rx.redirect(f"/run_details/{next_run_id}")

    @rx.event
    async def select_run_label(self, label: str) -> rx.event.EventSpec:
        run_id = self.run_picker_lookup.get(label, "")
        self.selected_run_label = label
        self.status_message = "Ready."
        self.status_tone = "blue"
        if run_id:
            await self._load_run(run_id, self.selected_workspace)
            return rx.redirect(f"/run_details/{run_id}")
        return rx.redirect("/run_details")

    @rx.event
    async def refresh(self):
        run_id = str(self.run["run_id"])
        await self._load_run(run_id, self.selected_workspace)
        return rx.toast.info("Run refreshed")

    @rx.event
    def toggle_output_mode(self) -> None:
        self.show_full_output = not self.show_full_output

    @rx.event
    def ask_cancel_run(self) -> None:
        self.show_cancel_modal = True

    @rx.event
    def close_cancel_run(self) -> None:
        self.show_cancel_modal = False

    @rx.event
    async def confirm_cancel_run(self):
        run_id = str(self.run["run_id"])
        self.show_cancel_modal = False
        message = await asyncio.to_thread(queries.cancel_run, run_id)
        await self._load_run(run_id)
        return rx.toast.success(message)


class LogsState(rx.State):
    start_time_text: str = to_datetime_local(dt.now() - td(hours=6))
    end_time_text: str = to_datetime_local(dt.now())
    limit_text: str = "100"
    selected_sources: list[str] = ["All Sources"]
    source_filters: list[ToggleFilter] = [{"label": "All Sources", "active": True}]
    entries: list[LogEntry] = []
    last_refreshed: str = ""
    refresh_disabled: bool = False

    @rx.var
    def has_entries(self) -> bool:
        return len(self.entries) > 0

    def _apply_payload(self, payload: LogsQueryResult) -> None:
        self.start_time_text = payload["start_time_text"]
        self.end_time_text = payload["end_time_text"]
        self.limit_text = str(payload["limit"])
        self.selected_sources = payload["selected_sources"]
        selected_set = set(self.selected_sources)
        self.source_filters = [
            {"label": source, "active": source in selected_set}
            for source in payload["all_sources"]
        ]
        self.entries = payload["entries"]
        self.last_refreshed = payload["last_refreshed"]
        self.refresh_disabled = payload["refresh_disabled"]

    async def _load_payload(self) -> None:
        payload = await asyncio.to_thread(
            queries.get_logs_payload,
            start_time_text=self.start_time_text,
            end_time_text=self.end_time_text,
            selected_sources=list(self.selected_sources),
            limit=max(_parse_int(self.limit_text, 100), 1),
        )
        self._apply_payload(payload)

    @rx.event
    async def load(self) -> None:
        now_text = to_datetime_local(dt.now())
        if not self.end_time_text:
            self.end_time_text = now_text
        if not self.start_time_text:
            self.start_time_text = now_text
        await self._load_payload()

    @rx.event
    def set_start_time_text(self, value: str) -> None:
        self.start_time_text = value

    @rx.event
    def set_end_time_text(self, value: str) -> None:
        self.end_time_text = value

    @rx.event
    def set_limit_text(self, value: str) -> None:
        self.limit_text = value

    @rx.event
    async def toggle_source(self, source: str) -> None:
        if source == "All Sources":
            self.selected_sources = ["All Sources"]
        else:
            current = {value for value in self.selected_sources if value != "All Sources"}
            if source in current:
                current.remove(source)
            else:
                current.add(source)
            self.selected_sources = sorted(current) if current else ["All Sources"]
        await self._load_payload()

    @rx.event
    async def refresh(self):
        await self._load_payload()
        return rx.toast.info("Logs refreshed")

    @rx.event
    async def set_now(self) -> None:
        self.end_time_text = to_datetime_local(dt.now())
        await self._load_payload()


class KvdbState(rx.State):
    search_text: str = ""
    limit_text: str = "100"
    include_expired: bool = False
    entries: list[KvEntry] = []
    key_items: list[str] = []
    selected_key: str = ""
    key_input: str = ""
    value_text: str = ""
    value_mode: str = "json"
    expiry_minutes_text: str = "5"
    encryption_key: str = ""
    metadata: list[LabelValueItem] = [{"label": "Status", "value": "No entry selected."}]
    status_message: str = ""
    status_tone: str = "blue"

    @rx.var
    def has_entries(self) -> bool:
        return len(self.entries) > 0

    def _apply_listing(self, payload: KvListingResult) -> None:
        self.entries = payload["entries"]
        self.key_items = [option["value"] for option in payload["key_options"]]
        self.status_message = payload["status_message"]
        self.status_tone = payload["status_tone"]
        if self.selected_key and self.selected_key not in self.key_items:
            self.selected_key = ""

    def _apply_entry_result(self, result: KvEntryResult) -> None:
        self.status_message = result["status_message"]
        self.status_tone = result["status_tone"]
        if "metadata" in result:
            self.metadata = result["metadata"]  # type: ignore[assignment]
        if "value_text" in result:
            self.value_text = str(result["value_text"])
        if "value_mode" in result:
            self.value_mode = str(result["value_mode"])
        if "expiry_minutes" in result:
            expiry = result["expiry_minutes"]
            self.expiry_minutes_text = "" if expiry in (None, "") else str(expiry)

    async def _load_listing(self) -> None:
        payload = await asyncio.to_thread(
            queries.get_kv_listing_payload,
            search_text=self.search_text,
            limit=max(_parse_int(self.limit_text, 100), 1),
            include_expired=self.include_expired,
        )
        self._apply_listing(payload)

    @rx.event
    async def load(self) -> None:
        await self._load_listing()

    @rx.event
    def set_search_text(self, value: str) -> None:
        self.search_text = value

    @rx.event
    def set_limit_text(self, value: str) -> None:
        self.limit_text = value

    @rx.event
    async def toggle_include_expired(self, checked: bool) -> None:
        self.include_expired = bool(checked)
        await self._load_listing()

    @rx.event
    def select_key(self, value: str) -> None:
        self.selected_key = value
        self.key_input = value

    @rx.event
    def set_key_input(self, value: str) -> None:
        self.key_input = value

    @rx.event
    def set_value_text(self, value: str) -> None:
        self.value_text = value

    @rx.event
    def set_value_mode(self, value: str) -> None:
        self.value_mode = value

    @rx.event
    def set_expiry_minutes_text(self, value: str) -> None:
        self.expiry_minutes_text = value

    @rx.event
    def set_encryption_key(self, value: str) -> None:
        self.encryption_key = value

    @rx.event
    async def load_entry(self):
        result = await asyncio.to_thread(queries.load_kv_entry, self.key_input, self.encryption_key)
        self._apply_entry_result(result)
        return _result_toast(result["ok"], result["status_message"])

    @rx.event
    async def save_entry(self):
        result = await asyncio.to_thread(
            queries.save_kv_entry,
            key=self.key_input,
            value_text=self.value_text,
            value_mode=self.value_mode,
            expiry_minutes=self.expiry_minutes_text,
            encryption_key=self.encryption_key,
        )
        self._apply_entry_result(result)
        await self._load_listing()
        return _result_toast(result["ok"], result["status_message"])

    @rx.event
    async def delete_entry(self):
        result = await asyncio.to_thread(queries.delete_kv_entry, self.key_input)
        self._apply_entry_result(result)
        if result["ok"]:
            self.value_text = ""
        await self._load_listing()
        return _result_toast(result["ok"], result["status_message"])


class ThreadsState(rx.State):
    instances: list[ThreadInstanceGroup] = []
    total_threads: int = 0
    unhealthy_threads: int = 0
    instance_count: int = 0
    last_refreshed: str = ""
    has_data: bool = False
    show_delete_modal: bool = False
    delete_instance_id: str = ""

    @rx.var
    def has_instances(self) -> bool:
        return len(self.instances) > 0

    @rx.var
    def health_tone(self) -> str:
        return "red" if self.unhealthy_threads > 0 else "green"

    def _apply_payload(self, payload: ThreadsQueryResult) -> None:
        self.instances = payload["instances"]
        self.total_threads = payload["total_threads"]
        self.unhealthy_threads = payload["unhealthy_threads"]
        self.instance_count = payload["instance_count"]
        self.last_refreshed = payload["last_refreshed"]
        self.has_data = payload["has_data"]

    async def _load_payload(self) -> None:
        self._apply_payload(await asyncio.to_thread(queries.get_threads_payload))

    @rx.event
    async def load(self) -> None:
        await self._load_payload()

    @rx.event
    async def refresh(self):
        await self._load_payload()
        return rx.toast.info("Thread health refreshed")

    @rx.event
    def ask_delete_instance(self, instance_id: str) -> None:
        self.delete_instance_id = instance_id
        self.show_delete_modal = True

    @rx.event
    def close_delete_instance(self) -> None:
        self.show_delete_modal = False

    @rx.event
    async def confirm_delete_instance(self):
        self.show_delete_modal = False
        deleted, message = await asyncio.to_thread(queries.delete_thread_instance, self.delete_instance_id)
        await self._load_payload()
        return _result_toast(deleted, message)


class LineageState(rx.State):
    task_filters: list[LineageTaskFilter] = []
    selected_task_ids: list[str] = []
    task_workspaces: dict[str, str] = {}
    available_workspaces: list[str] = []
    legend: list[LineageLegendItem] = []
    path_rows: list[LineagePathRow] = []
    flow_nodes: list[dict] = []
    flow_edges: list[dict] = []
    base_flow_nodes: list[dict] = []
    base_flow_edges: list[dict] = []
    node_count: int = 0
    edge_count: int = 0
    path_count: int = 0
    graph_summary: str = ""
    path_limit_message: str = ""
    render_limit_message: str = ""
    focused_task: str = ""
    pinned_task: str = ""

    @rx.var
    def has_flow(self) -> bool:
        return len(self.flow_nodes) > 0

    def _restyle(self) -> None:
        self.flow_nodes, self.flow_edges = queries.apply_lineage_focus(
            self.base_flow_nodes, self.base_flow_edges, self.focused_task
        )

    def _apply_payload(self, payload: LineageQueryResult) -> None:
        selected_ids = payload["selected_task_ids"]
        self.selected_task_ids = selected_ids
        selected_set = set(selected_ids)
        self.task_filters = [
            {
                "label": option["label"],
                "value": option["value"],
                "active": option["value"] in selected_set,
            }
            for option in payload["task_options"]
        ]
        self.task_workspaces = payload["task_workspaces"]
        self.available_workspaces = payload["available_workspaces"]
        self.legend = payload["legend"]
        self.path_rows = payload["path_rows"]
        self.node_count = payload["node_count"]
        self.edge_count = payload["edge_count"]
        self.path_count = payload["path_count"]
        self.graph_summary = f"{self.node_count:,} nodes • {self.edge_count:,} connections"
        visible_path_count = len(self.path_rows)
        self.path_limit_message = (
            f"Showing the first {visible_path_count:,} of {self.path_count:,} paths. "
            "Narrow the task selection to review the remaining connections."
            if self.path_count > visible_path_count
            else ""
        )
        self.render_limit_message = payload["render_limit_message"]
        self.base_flow_nodes = payload["flow_nodes"]
        self.base_flow_edges = payload["flow_edges"]
        # Drop any focus/pin that no longer maps to a visible task, then restyle.
        available = {item["task_id"] for item in self.legend}
        if self.pinned_task not in available:
            self.pinned_task = ""
        if self.focused_task not in available:
            self.focused_task = ""
        self._restyle()

    async def _load_payload(self, *, everything: bool = False) -> None:
        selected = None if everything else list(self.selected_task_ids)
        self._apply_payload(await asyncio.to_thread(queries.get_lineage_payload, selected))

    @rx.event
    async def load(self) -> None:
        await self._load_payload(everything=not self.selected_task_ids)

    @rx.event
    async def toggle_task(self, task_id: str) -> None:
        current = list(self.selected_task_ids)
        if task_id in current:
            current = [value for value in current if value != task_id]
        else:
            current.append(task_id)
        self.selected_task_ids = current
        await self._load_payload()

    @rx.event
    async def select_all(self) -> None:
        self.selected_task_ids = [item["value"] for item in self.task_filters]
        await self._load_payload()

    @rx.event
    async def clear_all(self) -> None:
        self.selected_task_ids = []
        await self._load_payload()

    @rx.event
    async def select_workspace(self, workspace: str) -> None:
        # Narrow the diagram to a single workspace — the quickest way to cut the
        # clutter when many tasks are selected at once.
        self.selected_task_ids = [
            task_id
            for task_id, task_workspace in self.task_workspaces.items()
            if task_workspace == workspace
        ]
        await self._load_payload()

    @rx.event
    def hover_task(self, task_id: str) -> None:
        # Hover only previews a highlight; a pinned task keeps precedence.
        if self.pinned_task:
            return
        if self.focused_task != task_id:
            self.focused_task = task_id
            self._restyle()

    @rx.event
    def unhover_task(self) -> None:
        if self.pinned_task:
            return
        if self.focused_task:
            self.focused_task = ""
            self._restyle()

    @rx.event
    def toggle_pin_task(self, task_id: str) -> None:
        # Click to lock a task's highlight on; click again (or the focused node)
        # to release it.
        if self.pinned_task == task_id:
            self.pinned_task = ""
            self.focused_task = ""
        else:
            self.pinned_task = task_id
            self.focused_task = task_id
        self._restyle()

    @rx.event
    def clear_focus(self) -> None:
        self.pinned_task = ""
        self.focused_task = ""
        self._restyle()


__all__ = [
    "KvdbState",
    "LineageState",
    "LogsState",
    "OverviewState",
    "RunDetailState",
    "TaskDetailState",
    "ThreadsState",
]
