"""Shared constants and helpers for share-link parsers."""
from __future__ import annotations

import base64
from urllib.parse import parse_qsl, unquote

BRAND = "The Lobby | لابی"

SCHEMES = ("vless", "vmess", "trojan", "ssr", "ss", "hysteria2", "hy2", "tuic", "wireguard", "wg")

XRAY_SS_METHODS = {
    "aes-128-gcm",
    "aes-256-gcm",
    "chacha20-poly1305",
    "chacha20-ietf-poly1305",
    "xchacha20-ietf-poly1305",
    "xchacha20-poly1305",
    "2022-blake3-aes-128-gcm",
    "2022-blake3-aes-256-gcm",
    "2022-blake3-chacha20-poly1305",
    "none",
    "plain",
}

class SkipConfig(Exception):
    """The link cannot be turned into a testable config."""

def scheme_of(uri: str) -> str:
    return uri.split("://", 1)[0].strip().lower()

def protocol_name(uri: str) -> str:
    s = scheme_of(uri)
    return {"hy2": "hysteria2", "wg": "wireguard"}.get(s, s)

def b64decode_loose(data: str) -> bytes:
    s = "".join(data.split())
    s += "=" * (-len(s) % 4)
    try:
        return base64.urlsafe_b64decode(s.encode("ascii", "ignore"))
    except Exception:
        s2 = s.replace("-", "+").replace("_", "/")
        s2 += "=" * (-len(s2) % 4)
        return base64.b64decode(s2.encode("ascii", "ignore"))

def split_uri(uri: str):
    """(scheme, body_without_fragment_and_query, query, fragment_name)."""
    scheme, rest = uri.split("://", 1)
    name = ""
    if "#" in rest:
        rest, frag = rest.split("#", 1)
        name = unquote(frag).strip()
    query = ""
    if "?" in rest:
        rest, query = rest.split("?", 1)
    return scheme.lower(), rest, query, name

def qdict(query: str) -> dict:
    """Lower-cased query parameter map; first value wins."""
    out: dict = {}
    for k, v in parse_qsl(query, keep_blank_values=True):
        lk = k.lower()
        if lk not in out:
            out[lk] = v
    return out

def split_host_port(hostport: str, default_port: int = 443):
    hostport = hostport.strip().strip("/")
    if hostport.startswith("["):
        host, _, rest = hostport[1:].partition("]")
        port = default_port
        if rest.startswith(":"):
            try:
                port = int(rest[1:])
            except ValueError:
                raise SkipConfig("bad port")
        return host, port
    if ":" in hostport:
        host, _, port_s = hostport.rpartition(":")
        try:
            port = int(port_s)
        except ValueError:
            raise SkipConfig("bad port")
        return host, port
    return hostport, default_port

def _is_true(v: str) -> bool:
    return str(v or "").strip().lower() in ("1", "true", "yes", "on")

def _safe_int(v, default=0) -> int:
    try:
        return int(str(v).strip())
    except (TypeError, ValueError):
        return default


# canonical key (for dedupe)
