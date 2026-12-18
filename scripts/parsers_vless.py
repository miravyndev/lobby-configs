"""VLESS, Trojan and Shadowsocks link builders (Xray-core)."""
from __future__ import annotations

from urllib.parse import unquote

from parsers_common import (
    XRAY_SS_METHODS,
    SkipConfig,
    b64decode_loose,
    qdict,
    split_host_port,
    split_uri,
)
from parsers_stream import build_stream

def build_vless(uri: str):
    _, body, query, _ = split_uri(uri)
    userinfo, sep, hostport = body.rpartition("@")
    if not sep:
        raise SkipConfig("vless: missing @")
    uid = unquote(userinfo).strip()
    if not uid or len(uid) < 8:
        raise SkipConfig("vless: bad uuid")
    host, port = split_host_port(hostport)
    if not host:
        raise SkipConfig("vless: missing host")
    params = qdict(query)
    stream = build_stream(params, fallback_sni=host)
    user = {"id": uid, "encryption": params.get("encryption") or "none"}
    flow = params.get("flow") or ""
    if flow:
        user["flow"] = flow
    return "xray", {
        "protocol": "vless",
        "settings": {"vnext": [{"address": host, "port": port, "users": [user]}]},
        "streamSettings": stream,
    }

def build_trojan(uri: str):
    _, body, query, _ = split_uri(uri)
    pw, sep, hostport = body.rpartition("@")
    if not sep:
        raise SkipConfig("trojan: missing @")
    password = unquote(pw)
    host, port = split_host_port(hostport)
    if not host or not password:
        raise SkipConfig("trojan: missing fields")
    params = qdict(query)
    stream = build_stream(params, fallback_sni=host, force_tls=True)
    return "xray", {
        "protocol": "trojan",
        "settings": {"servers": [{"address": host, "port": port, "password": password}]},
        "streamSettings": stream,
    }

def build_ss(uri: str):
    _, body, query, _ = split_uri(uri)
    params = qdict(query)
    if params.get("plugin"):
        raise SkipConfig("ss: plugin unsupported")
    if "@" in body:
        userinfo, _, hostport = body.rpartition("@")
        cred = ""
        if ":" in unquote(userinfo):
            cred = unquote(userinfo)
        else:
            try:
                cred = b64decode_loose(userinfo).decode("utf-8", "ignore")
            except Exception:
                cred = ""
        if ":" not in cred:
            raise SkipConfig("ss: bad userinfo")
    else:
        try:
            decoded = b64decode_loose(body).decode("utf-8", "ignore")
        except Exception:
            raise SkipConfig("ss: bad base64")
        if "@" not in decoded:
            raise SkipConfig("ss: malformed")
        cred, _, hostport = decoded.rpartition("@")
        if ":" not in cred:
            raise SkipConfig("ss: bad cred")
    method, _, password = cred.partition(":")
    method = method.strip().lower()
    if method not in XRAY_SS_METHODS:
        raise SkipConfig(f"ss: method {method}")
    host, port = split_host_port(hostport)
    if not host:
        raise SkipConfig("ss: missing host")
    return "xray", {
        "protocol": "shadowsocks",
        "settings": {"servers": [{"address": host, "port": port, "method": method, "password": password}]},
        "streamSettings": {"network": "tcp"},
    }
