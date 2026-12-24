import re
from datetime import datetime, timedelta

CLOCK_PATTERN = re.compile(r"(\d{1,2})(?::(\d{2}))?\s*(am|pm)?")
DURATION_PATTERN = re.compile(r"(?:(\d+(?:\.\d+)?)\s*h)?\s*(?:(\d+)\s*m)?")


def parse_ready_time(text, now=None):
    if now is None:
        now = datetime.now()
    text = text.strip().lower()

    clock = CLOCK_PATTERN.fullmatch(text)
    if clock and (clock.group(2) or clock.group(3)):
        return _parse_clock(clock, now)

    duration = DURATION_PATTERN.fullmatch(text)
    if duration and (duration.group(1) or duration.group(2)):
        hours = float(duration.group(1) or 0)
        minutes = int(duration.group(2) or 0)
        return now + timedelta(hours=hours, minutes=minutes)

    return None


def _parse_clock(match, now):
    hour = int(match.group(1))
    minute = int(match.group(2) or 0)
    ampm = match.group(3)

    if ampm:
        if not 1 <= hour <= 12:
            return None
        if ampm == "pm" and hour != 12:
            hour += 12
        elif ampm == "am" and hour == 12:
            hour = 0
    elif not 0 <= hour <= 23:
        return None

    if not 0 <= minute <= 59:
        return None

    ready_at = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if ready_at <= now:
        ready_at += timedelta(days=1)
    return ready_at


if __name__ == "__main__":
    fixed_now = datetime(2026, 12, 20, 14, 0)
    samples = ["2h 30m", "90m", "1.5h", "3pm", "3:30 pm", "15:30", "1:00", "12am", "banana", "25:00", "5"]
    for sample in samples:
        print(f"{sample!r:>10} -> {parse_ready_time(sample, fixed_now)}")