"""Parse proxy share links and turn them into Xray-core / sing-box configs."""
from __future__ import annotations

import base64
import json
from urllib.parse import quote

from parsers_alt import build_hysteria2, build_tuic, build_wireguard
from parsers_common import BRAND, SkipConfig, protocol_name, scheme_of
from parsers_vless import build_ss, build_trojan, build_vless
from parsers_vmess import build_vmess, canonical_key, parse_vmess_json

_BUILDERS = {
    "vless": build_vless,
    "vmess": build_vmess,
    "trojan": build_trojan,
    "ss": build_ss,
    "hysteria2": build_hysteria2,
    "hy2": build_hysteria2,
    "tuic": build_tuic,
    "wireguard": build_wireguard,
    "wg": build_wireguard,
}

def build_outbound(uri: str):
    scheme = scheme_of(uri)
    fn = _BUILDERS.get(scheme)
    if fn is None:
        raise SkipConfig(f"unsupported scheme {scheme or '?'}")
    return fn(uri)

def flag_emoji(country_code: str) -> str:
    cc = (country_code or "").strip().upper()
    if len(cc) == 2 and all("A" <= c <= "Z" for c in cc):
        return chr(0x1F1E6 + ord(cc[0]) - 65) + chr(0x1F1E6 + ord(cc[1]) - 65)
    return "🌐"

def brand_name(country_code: str, exit_ip: str) -> str:
    cc = (country_code or "XX").strip().upper()
    if len(cc) != 2 or not all("A" <= c <= "Z" for c in cc):
        cc = "XX"
    flag = flag_emoji(cc) if cc != "XX" else "🌐"
    return f"{BRAND} | {flag} {cc} | {exit_ip}"

def rename(uri: str, new_name: str) -> str:
    """Return the link with its remark (fragment / vmess ps) set to new_name."""
    scheme = scheme_of(uri)
    if scheme == "vmess":
        d = parse_vmess_json(uri)
        if d is not None:
            d["ps"] = new_name
            payload = json.dumps(d, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            return "vmess://" + base64.b64encode(payload).decode("ascii")
    base = uri.split("#", 1)[0]
    return base + "#" + quote(new_name, safe="")
