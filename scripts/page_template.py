"""HTML landing page for the Lobby subscription (docs/index.html)."""
from __future__ import annotations

import html

from publish_config import BRAND, PAGES_URL, PLAIN_URL, SUB_URL


# --------------------------------------------------------------------------

def render_html(status: dict, published: list[dict]) -> str:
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
    <p class="sub">Countries: {html.escape(top_countries or '—')}</p>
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
