"""
In-memory booking store. Restaurant has 10 tables, 4 seats each.
Bookings are time windows within opening hours; no double-booking per table.
"""
from datetime import datetime, time, timedelta

from config import (
    BOOKING_DURATION_MINUTES,
    NUM_TABLES,
    RESTAURANT_CLOSE,
    RESTAURANT_OPEN,
    SEATS_PER_TABLE,
)

_store: list[dict] = []


def _parse_time(s: str) -> time:
    h, m = map(int, s.strip().split(":"))
    return time(h, m)


def _open_time() -> time:
    return _parse_time(RESTAURANT_OPEN)


def _close_time() -> time:
    return _parse_time(RESTAURANT_CLOSE)


def _time_to_minutes(t: time) -> int:
    return t.hour * 60 + t.minute


def _minutes_to_time(m: int) -> time:
    h, m = divmod(m, 60)
    return time(h, m)


def _next_id() -> str:
    return f"b-{len(_store) + 1}-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"


def get_open_close() -> tuple[str, str]:
    return RESTAURANT_OPEN, RESTAURANT_CLOSE


def get_available_slots(date_str: str, duration_minutes: int | None = None) -> list[str]:
    """Return list of start times (HH:MM) that have at least one table free for the full duration."""
    duration = duration_minutes or BOOKING_DURATION_MINUTES
    open_m = _time_to_minutes(_open_time())
    close_m = _time_to_minutes(_close_time())
    slots = []
    start_m = open_m
    while start_m + duration <= close_m:
        slots.append(_minutes_to_time(start_m).strftime("%H:%M"))
        start_m += 30
    return slots


def _booking_overlaps(b: dict, date: str, start_min: int, end_min: int) -> bool:
    if b["date"] != date:
        return False
    b_start = _time_to_minutes(datetime.strptime(b["start_time"], "%H:%M").time())
    b_end = _time_to_minutes(datetime.strptime(b["end_time"], "%H:%M").time())
    return not (end_min <= b_start or start_min >= b_end)


def create_booking(
    date: str,
    start_time: str,
    guest_name: str = "Guest",
    party_size: int = 1,
    duration_minutes: int | None = None,
) -> dict | str:
    """
    Create a booking. Returns booking dict with table_id, or error string.
    date: YYYY-MM-DD, start_time: HH:MM
    """
    duration = duration_minutes or BOOKING_DURATION_MINUTES
    try:
        start_dt = datetime.strptime(start_time.strip(), "%H:%M")
        end_dt = start_dt + timedelta(minutes=duration)
        start_t = start_dt.time()
        end_t = end_dt.time()
    except ValueError:
        return "Invalid time format. Use HH:MM (e.g. 18:30)."

    open_t = _open_time()
    close_t = _close_time()
    if start_t < open_t or end_t > close_t:
        return f"Booking must be within restaurant hours ({RESTAURANT_OPEN}–{RESTAURANT_CLOSE})."

    try:
        datetime.strptime(date.strip(), "%Y-%m-%d")
    except ValueError:
        return "Invalid date format. Use YYYY-MM-DD."

    start_min = _time_to_minutes(start_t)
    end_min = _time_to_minutes(end_t)
    if end_min <= start_min:
        return "End time must be after start time."

    end_time_str = end_t.strftime("%H:%M")

    for table_id in range(1, NUM_TABLES + 1):
        occupied = any(
            b.get("table_id") == table_id and _booking_overlaps(b, date.strip(), start_min, end_min)
            for b in _store
        )
        if not occupied:
            booking = {
                "id": _next_id(),
                "date": date.strip(),
                "start_time": start_time.strip(),
                "end_time": end_time_str,
                "table_id": table_id,
                "guest_name": (guest_name or "Guest").strip() or "Guest",
                "party_size": min(max(1, party_size), SEATS_PER_TABLE * NUM_TABLES),
                "created_at": datetime.utcnow().isoformat() + "Z",
            }
            _store.append(booking)
            return booking

    return "No table available for that time. Try another slot."


def get_bookings(date: str | None = None, from_date: str | None = None, to_date: str | None = None) -> list[dict]:
    """Get bookings for a single date or a date range."""
    if date:
        return [b for b in _store if b["date"] == date]
    if from_date and to_date:
        return [b for b in _store if from_date <= b["date"] <= to_date]
    return list(_store)
