"""Write subscription files, status json, the docs page and SUBSCRIPTION.md."""
from __future__ import annotations

import base64
import json
from datetime import datetime, timezone
from pathlib import Path

from page_template import render_html
from publish_config import BRAND, PAGES_URL, PLAIN_URL, SUB_URL, fmt_tehran
from sub_template import render_subscription_md


def publish(root: Path, published: list[dict], stats: dict, protocol_counts: dict, country_counts: dict) -> dict:
    """Write everything and return the status payload."""
    now_utc = datetime.now(timezone.utc)
    now_iso = now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
    tehran_str = fmt_tehran(now_utc)

    links = [p["link"] for p in published]
    plain = "\n".join(links) + "\n"
    b64 = base64.b64encode(plain.encode("utf-8")).decode("ascii")

    (root / "sub").mkdir(parents=True, exist_ok=True)
    (root / "docs").mkdir(parents=True, exist_ok=True)

    (root / "sub" / "lobby-plain.txt").write_text(plain, encoding="utf-8")
    (root / "sub" / "lobby.txt").write_text(b64 + "\n", encoding="utf-8")
    (root / "docs" / "lobby-plain.txt").write_text(plain, encoding="utf-8")
    (root / "docs" / "lobby.txt").write_text(b64 + "\n", encoding="utf-8")

    status = {
        "brand": BRAND,
        "generated_at": now_iso,
        "generated_at_tehran": tehran_str,
        "subscription_url": SUB_URL,
        "plain_url": PLAIN_URL,
        "pages_url": PAGES_URL,
        "stats": stats,
        "protocols": protocol_counts,
        "countries": country_counts,
        "configs": [
            {
                "name": p["name"],
                "protocol": p["protocol"],
                "latency_ms": p["latency_ms"],
                "exit_ip": p["exit_ip"],
                "country": p["country"],
                "source": p.get("channel", ""),
            }
            for p in published
        ],
    }
    (root / "sub" / "status.json").write_text(json.dumps(status, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    (root / "docs" / "index.html").write_text(render_html(status, published), encoding="utf-8")
    (root / "SUBSCRIPTION.md").write_text(render_subscription_md(status), encoding="utf-8")
    return status
