# NOTICE

This project collects share links that are posted publicly on Telegram, tests them, and republishes the working ones organized under one name. It does not own, host or operate any of the servers behind those configs.

## Source channels

Configs are collected from the public Telegram channels listed in [`channels.txt`](channels.txt). All credit for the servers and for posting the links goes to those channel owners. Channels currently in the list:

- @allproconf
- @canfingv2rayng
- @filembad
- @v2ray_configs_pool
- @v2ray_configs_pools
- @planb_net
- @pirozi_argap
- @v2ray_free_conf
- @vpnfail_v2ray
- @ConfigV2rayNG
- @V2rayConfigList
- @v2rayNG_Configs
- @Daily_Configs
- @abc_vpn_configs
- @Alpha_V2ray_Iran
- @Farah_VPN
- @iMTProto
- @ZibaNabz
- @vaddress
- @Letiranbreath
- @mitivpn
- @xgvpn
- @v2ray_alpha
- @DailyV2RY
- @proxystore11
- @iranvpnet
- @configv2rayforfree
- @freeland8
- @eliv2ray
- @shadow_vpn
- @hopev2ray
- @v2all
- @v2rayng_fast
- @v2rayngvpn
- @nap_v2ray
- @metivip
- @vpn_mafia
- @bigavpn
- @raydikalx
- @v2rayng3
- @V2Ray_FreedomIran
- @MsV2ray
- @ServerNett
- @v2rayng_org
- @V2rayN_Free
- @vmessiran

If you run one of these channels and want it removed from the harvest list, open an issue in this repository.

## Core binaries

The test step runs official, unmodified release binaries downloaded in CI and checked by SHA-256:

- **Xray-core** — © XTLS, MPL-2.0 — https://github.com/XTLS/Xray-core (tested: v26.11.9)
- **sing-box** — © SagerNet, GPL-3.0 with additional terms — https://github.com/SagerNet/sing-box (tested: 1.14.10)

## Data sources used at runtime

- Telegram public channel previews (`https://t.me/s/<channel>`)
- `generate_204` connectivity endpoints (Google / Cloudflare) for the live traffic check
- `api.ipify.org`, `icanhazip.com` for the exit IP check
- `ip-api.com` (batch), with `ipinfo.io` and `api.country.is` as fallbacks, for country code lookup

## What this repository is not

Not a VPN service, not a reseller, not an endorsement of any server or provider in the list. Free public configs are short-lived and shared by many people; use them accordingly.

Made with ❤️ · The Lobby | لابی
