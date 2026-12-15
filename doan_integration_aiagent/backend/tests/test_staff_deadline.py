from datetime import date, time as dt_time

from app.services.staff_service import (
    get_next_monday,
    python_weekday_to_dow,
    DeadlineService,
)


class _DummyShift:
    """Minimal dummy shift object for DeadlineService tests."""

    def __init__(self, registration_deadline_day: int = 5, registration_deadline_time: dt_time | None = None):
        self.registration_deadline_day = registration_deadline_day
        self.registration_deadline_time = registration_deadline_time or dt_time(22, 0)


def test_python_weekday_to_dow_roundtrip():
    """python_weekday_to_dow should invert day_of_week_to_python."""
    # Monday (0) -> 1, Sunday (6) -> 0
    assert python_weekday_to_dow(0) == 1
    assert python_weekday_to_dow(6) == 0


def test_get_next_monday_always_future():
    today = date(2026, 3, 6)  # Friday
    next_monday = get_next_monday(today)
    # Next Monday should be after today and be Monday (weekday=0)
    assert next_monday > today
    assert next_monday.weekday() == 0


def test_deadline_status_structure():
    """DeadlineService.get_deadline_status returns expected keys and types."""
    shifts = [_DummyShift()]
    status = DeadlineService.get_deadline_status(shifts)

    assert "deadline_day" in status
    assert "deadline_time" in status
    assert "is_open" in status
    assert "days_until_deadline" in status
    assert "notification" in status
    assert "next_week_start" in status

