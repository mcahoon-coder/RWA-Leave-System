from datetime import date, timedelta
from flask import current_app
import os

def read_holidays_file():
    holidays = set()
    try:
        base_dir = os.path.abspath(os.path.dirname(current_app.root_path))
    except Exception:
        base_dir = os.getcwd()
    candidates = [
        os.path.join(os.getcwd(), "holidays.txt"),
        os.path.join(base_dir, "holidays.txt"),
        "holidays.txt"
    ]
    path = None
    for p in candidates:
        if os.path.exists(p):
            path = p
            break
    if not path:
        return holidays
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            s = s.split("#", 1)[0].strip()
            try:
                y,m,d = map(int, s.split("-"))
                holidays.add(date(y,m,d))
            except Exception:
                continue
    return holidays

def workdays_between(start: date, end: date) -> int:
    if end < start:
        start, end = end, start
    holidays = read_holidays_file()
    day = start
    total = 0
    while day <= end:
        if day.weekday() < 5 and day not in holidays:
            total += 1
        day += timedelta(days=1)
    return total

def get_holidays_list():
    return sorted(list(read_holidays_file()))
