"""Markdown subscription page (SUBSCRIPTION.md)."""
from __future__ import annotations

from publish_config import BRAND, PAGES_URL, PLAIN_URL, RAW_BASE, SUB_URL


# --------------------------------------------------------------------------

def render_subscription_md(status: dict) -> str:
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
