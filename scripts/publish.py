"""Write subscription files, status json, the docs page and SUBSCRIPTION.md."""
from __future__ import annotations

import base64
import html
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

BRAND = "The Lobby | لابی"
RAW_BASE = "https://raw.githubusercontent.com/miravyndev/lobby-configs/main"
PAGES_URL = "https://miravyndev.github.io/lobby-configs/"
SUB_URL = f"{RAW_BASE}/sub/lobby.txt"
PLAIN_URL = f"{RAW_BASE}/sub/lobby-plain.txt"

TEHRAN = timezone(timedelta(hours=3, minutes=30))


def _fmt_tehran(dt_utc: datetime) -> str:
    return dt_utc.astimezone(TEHRAN).strftime("%Y-%m-%d %H:%M")


def publish(root: Path, published: list[dict], stats: dict, protocol_counts: dict, country_counts: dict) -> dict:
    """Write everything and return the status payload."""
    now_utc = datetime.now(timezone.utc)
    now_iso = now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
    tehran_str = _fmt_tehran(now_utc)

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

    (root / "docs" / "index.html").write_text(_render_html(status, published), encoding="utf-8")
    (root / "SUBSCRIPTION.md").write_text(_render_subscription_md(status), encoding="utf-8")
    return status


# --------------------------------------------------------------------------
# docs/index.html
# --------------------------------------------------------------------------

def _render_html(status: dict, published: list[dict]) -> str:
    st = status["stats"]
    counts = status["countries"]
    top_countries = ", ".join(f"{cc} ({n})" for cc, n in list(counts.items())[:8])
    rows = []
    for p in published[:60]:
        rows.append(
            "<tr>"
            f"<td>{html.escape(p['name'])}</td>"
            f"<td>{html.escape(str(p['protocol']))}</td>"
            f"<td>{int(p['latency_ms'])} ms</td>"
            f"<td>{html.escape(str(p.get('channel', '')))}</td>"
            "</tr>"
        )
    rows_html = "\n".join(rows)
    return f"""<!doctype html>
<html lang="fa" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(BRAND)} — اشتراک کانفیگ‌های رایگان</title>
<meta name="description" content="The Lobby | لابی — tested free proxy configs, refreshed every 30 minutes.">
<style>
  :root {{
    --bg: #0a0c14; --card: #121624; --line: #232a42; --text: #e8ecff;
    --muted: #8f98bd; --accent: #7c5cff; --accent2: #22d3ee; --ok: #34d399;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; background: radial-gradient(1200px 600px at 80% -10%, #1a1f4d 0%, var(--bg) 55%);
    color: var(--text); font-family: ui-sans-serif, system-ui, "Segoe UI", Tahoma, sans-serif; line-height: 1.8;
  }}
  .wrap {{ max-width: 920px; margin: 0 auto; padding: 36px 20px 64px; }}
  header {{ text-align: center; margin-bottom: 28px; }}
  h1 {{ font-size: 34px; margin: 0 0 6px; letter-spacing: .5px;
        background: linear-gradient(90deg, var(--accent2), var(--accent));
        -webkit-background-clip: text; background-clip: text; color: transparent; }}
  .sub {{ color: var(--muted); font-size: 15px; }}
  .card {{ background: var(--card); border: 1px solid var(--line); border-radius: 18px; padding: 20px 22px; margin: 16px 0; }}
  .url {{ direction: ltr; text-align: left; background: #0b0f1c; border: 1px solid var(--line);
         border-radius: 12px; padding: 12px 14px; font-family: ui-monospace, Menlo, Consolas, monospace;
         font-size: 14px; word-break: break-all; margin: 10px 0; }}
  button.copy {{ background: var(--accent); color: white; border: 0; border-radius: 10px; padding: 10px 18px;
                font-size: 14px; cursor: pointer; font-family: inherit; }}
  button.copy:hover {{ filter: brightness(1.15); }}
  .note {{ border-inline-start: 4px solid var(--accent2); background: rgba(34, 211, 238, .08);
          border-radius: 10px; padding: 14px 16px; margin: 12px 0; font-weight: 600; }}
  .stats {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap: 12px; margin-top: 8px; }}
  .stat {{ background: #0d1120; border: 1px solid var(--line); border-radius: 12px; padding: 12px; text-align: center; }}
  .stat b {{ display: block; font-size: 24px; color: var(--accent2); }}
  .stat span {{ color: var(--muted); font-size: 13px; }}
  ol {{ padding-inline-start: 20px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
  th, td {{ border-bottom: 1px solid var(--line); padding: 8px 6px; text-align: start; }}
  th {{ color: var(--muted); font-weight: 600; }}
  code {{ direction: ltr; unicode-bidi: embed; background: #0b0f1c; padding: 2px 6px; border-radius: 6px; font-size: 13px; }}
  footer {{ text-align: center; color: var(--muted); margin-top: 34px; font-size: 14px; }}
  .ltr {{ direction: ltr; text-align: left; }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <h1>{html.escape(BRAND)}</h1>
    <div class="sub">اشتراک کانفیگ‌های تست‌شده — هر ۳۰ دقیقه به‌روز می‌شود · refreshed every 30 minutes</div>
  </header>

  <div class="card">
    <div class="note">این لینک به‌صورت خودکار به‌روز می‌شود. بعد از اضافه کردن، در برنامه‌تان گزینه‌ی «به‌روزرسانی ساب‌سکریپشن / Update subscription» را بزنید تا کانفیگ‌های تازه بیاید — هر بار که می‌خواهید، فقط آپدیت کنید.</div>
    <div class="note ltr" style="border-color: var(--accent); background: rgba(124,92,255,.10);">This link updates automatically every 30 minutes. After adding it, hit <b>Update / Refresh subscription</b> in your client to pull the latest working configs.</div>
    <h3>لینک اشتراک (Base64)</h3>
    <div class="url" id="sub-url">{html.escape(SUB_URL)}</div>
    <button class="copy" onclick="navigator.clipboard.writeText('{html.escape(SUB_URL)}')">کپی لینک / Copy link</button>
    <h3>لینک لیست ساده (Plain)</h3>
    <div class="url">{html.escape(PLAIN_URL)}</div>
  </div>

  <div class="card">
    <h3>وضعیت آخرین اجرا / Last run</h3>
    <div class="sub">Tehran time: {html.escape(status['generated_at_tehran'])} · UTC: {html.escape(status['generated_at'])}</div>
    <div class="stats">
      <div class="stat"><b>{st.get('published', 0)}</b><span>Published configs</span></div>
      <div class="stat"><b>{st.get('alive', 0)}</b><span>Alive</span></div>
      <div class="stat"><b>{st.get('tested', 0)}</b><span>Tested</span></div>
      <div class="stat"><b>{st.get('channels_ok', 0)}/{st.get('channels_total', 0)}</b><span>Telegram channels</span></div>
    </div>
    <p class="sub">Countries: {html.escape(top_countries or )—')}</p>
  </div>

  <div class="card">
    <h3>افزودن به کلاینت / Add to your client</h3>
    <ol>
      <li><b>v2rayNG</b> (Android): منوی + → «اشتراک جدید / New Subscription» → لینک را بچسبانید → ذخیره → منوی سه‌نقطه → «به‌روزرسانی اشتراک / Update subscription». <span class="sub">(+ → New Subscription → paste URL → Save → Update subscription)</span></li>
      <li><b>Nekoray / NekoBox</b> (Desktop): Server → New Profile → Subscription → paste URL → OK → right-click → Update subscription.</li>
      <li><b>sing-box</b> (SFA/SFM/SFI): Profiles → New Profile → Remote → paste URL → Save → pull to refresh / Update.</li>
      <li><b>Clash / Mihomo</b>: Clash reads YAML profiles. Either use a client build that imports v2ray links, or run this URL through your v2ray→Clash converter (subconverter) and import the resulting YAML.</li>
    </ol>
  </div>

  <div class="card">
    <h3>کانفیگ‌های فعال / Active configs (top 60)</h3>
    <table>
      <thead><tr><th>Name</th><th>Protocol</th><th>Latency</th><th>Source</th></tr></thead>
      <tbody>
{rows_html}
      </tbody>
    </table>
  </div>

  <footer>Made with ❤️ · {html.escape(BRAND)} · @TheLobbyMedia</footer>
</div>
</body>
</html>
"""


# --------------------------------------------------------------------------
# SUBSCRIPTION.md
# --------------------------------------------------------------------------

def _render_subscription_md(status: dict) -> str:
    st = status["stats"]
    protocols = status.get("protocols", {})
    countries = status.get("countries", {})
    proto_line = ", ".join(f"{k}: {v}" for k, v in protocols.items()) or "—"
    country_line = ", ".join(f"{k}: {v}" for k, v in countries.items()) or "—"
    return f"""# {BRAND} — Subscription

**این لینک به‌طور خودکار هر ۳۰ دقیقه به‌روز می‌شود. بعد از اضافه کردن آن به برنامه، گزینه «به‌روزرسانی اشتراک / Update subscription» را بزنید تا کانفیگ‌های تازه دریافت شود.**

**This subscription updates automatically every 30 minutes. After adding it, tap/refresh "Update subscription" in your client to pull the latest working configs.**

| | Link |
|---|---|
| Subscription (Base64) | `{SUB_URL}` |
| Plain list (one link per line) | `{PLAIN_URL}` |
| Web page | {PAGES_URL} |
| Run status (JSON) | `{RAW_BASE}/sub/status.json` |

Last run: **{status['generated_at_tehran']}** (Tehran) · {status['generated_at']} (UTC)
Published configs: **{st.get('published', 0)}** · Alive: {st.get('alive', 0)} · Tested: {st.get('tested', 0)} · Channels: {st.get('channels_ok', 0)}/{st.get('channels_total', 0)}
Protocols: {proto_line}
Countries: {country_line}

## How to use

1. Copy the Base64 subscription link above.
2. **v2rayNG** (Android): `+` → New Subscription → paste → Save → menu → Update subscription.
3. **Nekoray / NekoBox** (Desktop): Server → New Profile → Subscription → paste → OK → Update subscription.
4. **sing-box** (SFA / SFM / SFI): Profiles → New Profile → Remote → paste → Save → Update.
5. **Clash / Mihomo**: Clash needs a YAML profile. Use a client build that imports v2ray links directly, or convert this link with a v2ray→Clash converter (e.g. subconverter) and import the YAML.

## Naming

Every link is renamed to the same format so you can tell them apart at a glance:

`The Lobby | لابی | 🇩🇪 DE | 203.0.113.7`

flag + country code + exit IP of the served connection.

## Notes

- Configs come from public Telegram channels, are tested with Xray-core / sing-box for real HTTP traffic, and only working ones are published.
- Links rotate constantly. If a config stops working, update the subscription again.
- For personal / community use of publicly posted configs.

Made with ❤️ · The Lobby | لابی
"""
