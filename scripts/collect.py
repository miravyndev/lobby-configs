"""Collect proxy share links from public Telegram channel previews (t.me/s/<channel>)."""
from __future__ import annotations

import concurrent.futures
import html
import re
import time
import urllib.error
import urllib.request

from parsers import canonical_key

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)

LINK_RE = re.compile(
    r"(?:vless|vmess|trojan|ssr|ss|hysteria2|hy2|tuic|wireguard|wg)://[^\s<>\"'`\u200c\u200b]+",
    re.IGNORECASE,
)

TRAILING_JUNK = ".,;:!?)]}>»،؛۔'\"`"


def _clean_text(block_html: str) -> str:
    text = re.sub(r"(?i)<br\s*/?>", "\n", block_html)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    text = text.replace("\u200b", "").replace("\ufeff", "")
    return text


def _extract_links(text: str) -> list[str]:
    out = []
    for m in LINK_RE.finditer(text):
        link = m.group(0).strip().rstrip(TRAILING_JUNK)
        if len(link) > 16:
            out.append(link)
    return out


def fetch_channel(channel: str, timeout: float = 20.0) -> dict:
    """Return {'links': [...newest first], 'error': str|None} for one channel."""
    channel = channel.strip().lstrip("@").strip("/")
    url = f"https://t.me/s/{channel}"
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en,fa;q=0.8"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            final_url = resp.geturl() or url
            body = resp.read().decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        return {"links": [], "error": f"http {e.code}"}
    except Exception as e:  # noqa: BLE001
        return {"links": [], "error": f"{type(e).__name__}"}

    if f"/s/{channel}" not in final_url:
        # preview disabled or not a public channel
        return {"links": [], "error": "no-preview"}

    blocks = re.split(r'data-post="', body)
    messages: list[str] = []
    for block in blocks[1:]:
        m = re.search(
            r'<div class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>',
            block,
            re.DOTALL,
        )
        if not m:
            continue
        messages.append(_clean_text(m.group(1)))

    messages.reverse()  # page is oldest -> newest; we want freshest first

    links: list[str] = []
    for text in messages:
        links.extend(_extract_links(text))
    return {"links": links, "error": None}


def collect(channels: list[str], max_candidates: int = 150, max_workers: int = 8):
    """Fetch channels in parallel and return (candidates, channel_stats).

    Round-robins across channels, freshest first, deduped by canonical key,
    capped at max_candidates.
    """
    results: dict[str, dict] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
        futs = {pool.submit(fetch_channel, ch): ch for ch in channels}
        for fut in concurrent.futures.as_completed(futs):
            ch = futs[fut]
            try:
                results[ch] = fut.result()
            except Exception as e:  # noqa: BLE001
                results[ch] = {"links": [], "error": type(e).__name__}

    stats = {}
    queues: list[list[str]] = []
    for ch in channels:
        r = results.get(ch, {"links": [], "error": "missing"})
        links = r["links"]
        stats[ch] = {"found": len(links), "error": r.get("error")}
        queues.append(list(links))

    candidates: list[dict] = []
    seen: set[str] = set()
    while len(candidates) < max_candidates and any(queues):
        for idx, q in enumerate(queues):
            if not q:
                continue
            uri = q.pop(0)
            try:
                key = canonical_key(uri)
            except Exception:  # noqa: BLE001
                key = uri
            if key in seen:
                continue
            seen.add(key)
            candidates.append({"uri": uri, "channel": channels[idx]})
            if len(candidates) >= max_candidates:
                break
    return candidates, stats
