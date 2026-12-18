"""Shared constants for the Lobby subscription publisher."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

BRAND = "The Lobby | لابی"
RAW_BASE = "https://raw.githubusercontent.com/miravyndev/lobby-configs/main"
PAGES_URL = "https://miravyndev.github.io/lobby-configs/"
SUB_URL = f"{RAW_BASE}/sub/lobby.txt"
PLAIN_URL = f"{RAW_BASE}/sub/lobby-plain.txt"

TEHRAN = timezone(timedelta(hours=3, minutes=30))


def fmt_tehran(dt_utc: datetime) -> str:
    return dt_utc.astimezone(TEHRAN).strftime("%Y-%m-%d %H:%M")
