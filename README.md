# The Lobby | لابی — Configs

A self-updating subscription of free proxy configs, run by [The Lobby | لابی](https://t.me/TheLobbyMedia).

Every 30 minutes a GitHub Actions job pulls fresh share links out of public Telegram channels, throws them at a real client core to see which ones still pass traffic, and publishes only the survivors under one clean brand name. No sign-up, no app to install, no config that was dead three hours ago.

## Grab the subscription

| What | Link |
|---|---|
| Subscription (Base64) | `https://raw.githubusercontent.com/miravyndev/lobby-configs/main/sub/lobby.txt` |
| Plain list (one link per line) | `https://raw.githubusercontent.com/miravyndev/lobby-configs/main/sub/lobby-plain.txt` |
| Web page | https://miravyndev.github.io/lobby-configs/ |
| Last run status | `https://raw.githubusercontent.com/miravyndev/lobby-configs/main/sub/status.json` |

The Base64 link is the one you paste into your client. It is rewritten in place on every run, so the URL itself never changes.

**It updates on its own every 30 minutes — but your client has to be told to look.** After adding the subscription, hit **Update subscription / Refresh** in the app. Do that whenever you open the app after a while; that is the step that pulls today's configs instead of yesterday's.

## Add it to your client

**v2rayNG (Android)**
1. `+` (top right) → **New Subscription**.
2. Paste the Base64 link into *URL*, pick a name, save.
3. Three-dot menu → **Update subscription**. The configs land in the list ready to connect.

**Nekoray / NekoBox (Desktop)**
1. **Server** → **New Profile** → **Subscription**.
2. Paste the link, OK.
3. Right-click the profile group → **Update subscription**.

**sing-box (SFA / SFM / SFI)**
1. **Profiles** → **New Profile** → **Remote**.
2. Paste the link, save.
3. Pull to refresh (or **Update**). The app imports the base64 list as-is.

**Clash / Mihomo**
Clash reads YAML profile files, not raw v2ray share links. Either use a client build that imports v2ray subscriptions directly, or feed this link to a v2ray→Clash converter (subconverter and friends) once and import the YAML it hands back.

## What the configs look like

Every working link is renamed to the same pattern, so all you see in the client is where it exits:

```
The Lobby | لابی | 🇩🇪 DE | 203.0.113.7
```

The flag and two-letter code are the country of the exit IP, measured from the connection itself — not guessed from the server address. The last part is the exit IP the config was actually tested through.

## How it works

```
t.me/s/<channel>  →  regex share links  →  dedupe  →  test each one  →  geo lookup  →  rename  →  sub/lobby.txt
```

1. **Collect** — `scripts/collect.py` reads the web preview of each channel in [`channels.txt`](channels.txt), newest messages first, and pulls out `vless://`, `vmess://`, `trojan://`, `ss://`, `hysteria2://`, `tuic://` and `wireguard://` links. Duplicates are dropped by a hash of the link body (the remark is ignored).
2. **Test** — `scripts/tester.py` turns each link into a config for the official [Xray-core](https://github.com/XTLS/Xray-core) (vless, vmess, trojan, shadowsocks) or [sing-box](https://github.com/SagerNet/sing-box) (hysteria2, tuic, wireguard), starts it on a loopback SOCKS port, and makes a real HTTP request through it to a `generate_204` endpoint. A config counts as alive only if it returns 204. Latency is the time that request took.
3. **Identify** — the exit IP is read through the tunnel, then looked up to a country code (ip-api batch, with ipinfo and country.is as fallbacks).
4. **Publish** — alive configs are sorted by latency (at most 3 per exit IP, capped at 100), renamed, and written to `sub/lobby.txt` (base64, what clients expect), `sub/lobby-plain.txt` (readable), `sub/status.json` and the web page under `docs/`.

Both core binaries are downloaded from their official GitHub releases in CI and checked against pinned SHA-256 digests (`scripts/install_cores.sh`). Nothing else is installed — the pipeline is Python standard library plus `curl`.

A run tests up to 150 candidates with 16 parallel workers, so the whole job usually finishes in a few minutes. If a run finds nothing alive, it fails without touching the published subscription, so a bad day upstream can't wipe the list.

## Channels

The source list lives in [`channels.txt`](channels.txt) — plain text, one channel per line. Dead channels or channels with no preview just return nothing and are skipped; add new ones any time. The last run's per-channel yield is recorded in `sub/status.json`.

## Repository layout

```
.github/workflows/update.yml   the 30-minute job (+ manual workflow_dispatch)
channels.txt                   Telegram channels to harvest
scripts/collect.py             fetch + parse + dedupe
scripts/parsers.py             share-link → Xray / sing-box config, branding
scripts/tester.py              run cores, probe real traffic, measure latency
scripts/geo.py                 exit IP → country code
scripts/publish.py             subscription files, status json, docs page
scripts/pipeline.py            the orchestrator
sub/lobby.txt                  base64 subscription (generated)
sub/lobby-plain.txt            plain links (generated)
sub/status.json                last run stats (generated)
docs/index.html                GitHub Pages landing page (generated)
SUBSCRIPTION.md                subscriber-facing instructions (generated)
NOTICE.md                      credits for channels and cores
```

## Scope and fair use

This repo is for personal and community use of configs that are posted publicly on Telegram. It does not host, sell or operate any server: it only collects public links, checks whether they answer, and organizes them. Credits for every source channel and for the cores are in [`NOTICE.md`](NOTICE.md).

## License

The pipeline code in this repository is MIT. The configs themselves belong to whoever published them on Telegram.

Made with ❤️ by [The Lobby | لابی](https://t.me/TheLobbyMedia).
