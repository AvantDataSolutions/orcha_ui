from datetime import datetime as dt
from datetime import timedelta as td
from types import SimpleNamespace

from orcha_ui.services.queries import build_task_run_timeline, shift_timeline_end

NOW = dt(2026, 12, 2, 12, 0)


def _run(index: int, scheduled_time: dt) -> SimpleNamespace:
    return SimpleNamespace(
        run_idk=f"run-{index}",
        scheduled_time=scheduled_time,
        start_time=scheduled_time,
        end_time=scheduled_time + td(seconds=30),
        last_active=scheduled_time + td(seconds=30),
        status="success",
        progress="complete",
    )


def test_shift_back_from_now_ends_one_window_earlier() -> None:
    assert shift_timeline_end("6h", None, -1, NOW) == NOW - td(hours=6)
    assert shift_timeline_end("6h", NOW - td(hours=6), -1, NOW) == NOW - td(hours=12)


def test_shift_forward_up_to_or_past_now_follows_now_again() -> None:
    assert shift_timeline_end("1d", NOW - td(days=2), 1, NOW) == NOW - td(days=1)
    assert shift_timeline_end("1d", NOW - td(days=1), 1, NOW) is None
    assert shift_timeline_end("1d", NOW - td(hours=3), 1, NOW) is None


def test_full_window_keeps_newest_runs_and_notes_the_limit() -> None:
    runs = [_run(i, NOW - td(minutes=i)) for i in range(6)]
    timeline = build_task_run_timeline(
        runs, window="2h", start=NOW - td(hours=2), end=NOW, live=True, max_runs=5
    )
    assert timeline["limit_note"] == "Showing max 5 runs"
    assert sorted(segment["run_id"] for segment in timeline["strip"]["segments"]) == [
        f"run-{i}" for i in range(5)
    ]


def test_window_at_the_limit_has_no_note() -> None:
    runs = [_run(i, NOW - td(minutes=i)) for i in range(5)]
    timeline = build_task_run_timeline(
        runs, window="2h", start=NOW - td(hours=2), end=NOW, live=True, max_runs=5
    )
    assert timeline["limit_note"] == ""
    assert len(timeline["strip"]["segments"]) == 5


def test_description_names_the_window() -> None:
    live = build_task_run_timeline([], window="1d", start=NOW - td(days=1), end=NOW, live=True)
    past = build_task_run_timeline(
        [], window="7d", start=NOW - td(days=14), end=NOW - td(days=7), live=False
    )
    assert live["description"] == "Run activity across the last day for the selected task."
    assert past["description"] == (
        "Run activity across the 7 days up to 2026-11-25 12:00:00 for the selected task."
    )
    assert not live["strip"]["has_segments"]
