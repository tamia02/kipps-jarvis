"""Slot offering and booking records. Pure functions plus a tiny store."""
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta, timezone
import itertools

IST = timezone(timedelta(hours=5, minutes=30))
WORK_HOURS = (11, 12, 15, 16, 17)


@dataclass
class Slot:
    start_iso: str
    label: str


def next_slots(now=None, count: int = 3, taken=()) -> list:
    now = now or datetime.now(IST)
    out = []
    day = now.date()
    guard = 0
    while len(out) < count and guard < 30:
        guard += 1
        for hour in WORK_HOURS:
            start = datetime(day.year, day.month, day.day, hour, 0, tzinfo=IST)
            if start <= now + timedelta(hours=2):
                continue
            key = start.isoformat()
            if key in taken:
                continue
            label = start.strftime("%a %d %b, %I:%M %p IST")
            out.append(Slot(key, label))
            if len(out) == count:
                break
        day = day + timedelta(days=1)
    return out


@dataclass
class Booking:
    phone: str
    name: str
    slot_iso: str
    slot_label: str
    created_at: str
    status: str = "confirmed"  # confirmed | reminded | done | cancelled

    def as_dict(self):
        return asdict(self)
