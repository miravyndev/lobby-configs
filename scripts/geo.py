"""Resolve exit IP -> country code with batch ip-api lookup and fallbacks."""
from __future__ import annotations

import concurrent.futures
import json
import time
import urllib.request


def _ip_api_batch(ips: list[str]) -> dict:
    out: dict = {}
    for i in range(0, len(ips), 100):
        chunk = ips[i:i + 100]
        if i > 0:
            time.sleep(1.5)
        try:
            req = urllib.request.Request(
                "http://ip-api.com/batch?fields=status,countryCode,query",
                data=json.dumps(chunk).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=20) as r:
                data = json.loads(r.read().decode("utf-8", "ignore"))
            if isinstance(data, list):
                for entry in data:
                    if entry.get("status") == "success" and entry.get("countryCode") and entry.get("query"):
                        out[entry["query"]] = str(entry["countryCode"]).upper()
        except Exception:  # noqa: BLE001
            continue
    return out


def _single_lookup(ip: str):
    for url, key in (
        (f"https://ipinfo.io/{ip}/json", "country"),
        (f"https://api.country.is/{ip}", "country"),
        (f"https://ipapi.co/{ip}/json/", "country_code"),
    ):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "lobby-configs/1.0"})
            with urllib.request.urlopen(req, timeout=8) as r:
                d = json.loads(r.read().decode("utf-8", "ignore"))
            cc = str(d.get(key) or "").strip().upper()
            if len(cc) == 2 and cc.isalpha():
                return ip, cc
        except Exception:  # noqa: BLE001
            continue
    return ip, None


def lookup_countries(ips: list[str]) -> dict:
    uniq = sorted({ip for ip in ips if ip})
    if not uniq:
        return {}
    res = _ip_api_batch(uniq)
    missing = [ip for ip in uniq if ip not in res]
    if missing:
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            for ip, cc in pool.map(_single_lookup, missing):
                if cc:
                    res[ip] = cc
    return res
