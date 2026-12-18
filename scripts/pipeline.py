#!/usr/bin/env python3
"""The Lobby | لابی — collect, test, brand and publish free proxy configs."""
from __future__ import annotations

import json
import os
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from collect import collect  # noqa: E402
from geo import lookup_countries  # noqa: E402
from parsers import brand_name, protocol_name, rename  # noqa: E402
from publish import publish  # noqa: E402
from tester import test_all  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def load_channels(path: Path) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        ch = line.split("#", 1)[0].strip()
        if not ch:
            continue
        ch = ch.replace("https://t.me/s/", "").replace("https://t.me/", "").replace("t.me/s/", "").replace("t.me/", "")
        ch = ch.lstrip("@").strip("/")
        if not ch:
            continue
        if ch.lower() in seen:
            continue
        seen.add(ch.lower())
        out.append(ch)
    return out


def main() -> int:
    max_candidates = int(os.environ.get("MAX_CANDIDATES", "150"))
    workers = int(os.environ.get("WORKERS", "16"))
    per_timeout = float(os.environ.get("PER_CONFIG_TIMEOUT", "6"))
    deadline_minutes = float(os.environ.get("DEADLINE_MINUTES", "14"))
    max_published = int(os.environ.get("MAX_PUBLISHED", "100"))
    per_ip_cap = int(os.environ.get("PER_IP_CAP", "3"))
    bin_dir = Path(os.environ.get("CORES_DIR", str(ROOT / "bin")))
    channels_file = Path(os.environ.get("CHANNELS_FILE", str(ROOT / "channels.txt")))

    for name in ("xray", "sing-box"):
        if not (bin_dir / name).exists():
            print(f"[fatal] missing core binary: {bin_dir / name}", flush=True)
            return 2

    channels = load_channels(channels_file)
    if not channels:
        print("[fatal] no channels configured", flush=True)
        return 2

    started = time.time()
    print(f"[start] {len(channels)} channels, max {max_candidates} candidates, {workers} workers", flush=True)

    candidates, ch_stats = collect(channels, max_candidates=max_candidates)
    collected = sum(s["found"] for s in ch_stats.values())
    channels_ok = sum(1 for s in ch_stats.values() if s["found"] > 0)
    print(f"[collect] {channels_ok}/{len(channels)} channels returned links, {collected} links, {len(candidates)} unique candidates", flush=True)
    for ch, st in ch_stats.items():
        flag = "" if not st.get("error") else f" ({st['error']})"
        print(f"[collect]   {ch}: {st['found']}{flag}", flush=True)

    summary = {
        "channels_total": len(channels),
        "channels_ok": channels_ok,
        "collected": collected,
        "candidates": len(candidates),
        "tested": 0,
        "alive": 0,
        "published": 0,
        "duration_s": 0,
    }

    if not candidates:
        print("[fatal] no candidates collected", flush=True)
        print(json.dumps(summary, ensure_ascii=False))
        return 1

    deadline = started + deadline_minutes * 60
    results = test_all(
        candidates,
        bin_dir,
        workers=workers,
        per_config_timeout=per_timeout,
        deadline=deadline,
    )
    alive = [r for r in results if r["ok"]]
    reasons = Counter(r["reason"].split(":")[0] or "ok" for r in results)
    print(f"[test] {len(results)} tested, {len(alive)} alive; reasons: {dict(reasons)}", flush=True)
    summary["tested"] = len(results)
    summary["alive"] = len(alive)

    if not alive:
        print("[fatal] no alive configs this run; subscription left untouched", flush=True)
        summary["duration_s"] = round(time.time() - started, 1)
        print(json.dumps(summary, ensure_ascii=False))
        return 1

    cc_map = lookup_countries([r["exit_ip"] for r in alive])

    entries = []
    for r in alive:
        country = cc_map.get(r["exit_ip"], "XX")
        try:
            name = brand_name(country, r["exit_ip"])
            link = rename(r["uri"], name)
        except Exception as e:  # noqa: BLE001
            print(f"[publish] skip rename: {type(e).__name__}", flush=True)
            continue
        entries.append({
            "name": name,
            "link": link,
            "protocol": protocol_name(r["uri"]),
            "latency_ms": int(r["latency_ms"] or 0),
            "exit_ip": r["exit_ip"],
            "country": country,
            "channel": r.get("channel", ""),
        })

    entries.sort(key=lambda e: e["latency_ms"])
    selected = []
    per_ip: Counter = Counter()
    for e in entries:
        if per_ip[e["exit_ip"]] >= per_ip_cap:
            continue
        per_ip[e["exit_ip"]] += 1
        selected.append(e)
        if len(selected) >= max_published:
            break

    if not selected:
        print("[fatal] nothing left to publish", flush=True)
        return 1

    protocol_counts = dict(Counter(e["protocol"] for e in selected).most_common())
    country_counts = dict(Counter(e["country"] for e in selected).most_common())

    summary["published"] = len(selected)
    summary["duration_s"] = round(time.time() - started, 1)
    summary["protocols"] = protocol_counts
    summary["countries"] = country_counts
    summary["channels"] = {ch: st["found"] for ch, st in ch_stats.items()}

    status = publish(ROOT, selected, summary, protocol_counts, country_counts)
    print("[publish] wrote sub/lobby.txt, sub/lobby-plain.txt, sub/status.json, docs/index.html, SUBSCRIPTION.md", flush=True)
    print(json.dumps({
        "stats": summary,
        "top_configs": [
            {"name": e["name"], "protocol": e["protocol"], "latency_ms": e["latency_ms"], "source": e["channel"]}
            for e in selected[:15]
        ],
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
