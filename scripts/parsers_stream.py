"""Xray streamSettings builder shared by all protocols."""
from __future__ import annotations

import json

from parsers_common import SkipConfig, _is_true

def build_stream(params: dict, fallback_sni: str = "", force_tls: bool = False):
    net = (params.get("type") or "tcp").strip().lower() or "tcp"
    if net in ("raw", "none"):
        net = "tcp"
    if net == "splithttp":
        net = "xhttp"
    if net == "websocket":
        net = "ws"

    security = (params.get("security") or ("tls" if force_tls else "none")).strip().lower()
    if security in ("", "none", "auto"):
        security = "none"
    elif security not in ("tls", "reality"):
        security = "tls"

    sni = params.get("sni") or params.get("peer") or fallback_sni
    fp = params.get("fp") or params.get("fingerprint") or ""
    alpn = [a.strip() for a in (params.get("alpn") or "").split(",") if a.strip()]
    insecure = _is_true(params.get("allowinsecure") or params.get("insecure"))
    host = params.get("host") or ""
    path = params.get("path") or ""

    stream: dict = {"network": net}

    if net in ("http", "h2", "h3", "quic"):
        # removed from Xray-core: old links using these transports cannot load
        raise SkipConfig(f"removed transport {net}")
    if security == "reality" and net not in ("tcp", "xhttp", "grpc"):
        raise SkipConfig(f"reality incompatible with {net}")

    if security == "tls":
        tls: dict = {}
        if sni or host:
            tls["serverName"] = sni or host
        if insecure:
            tls["allowInsecure"] = True
        if alpn:
            tls["alpn"] = alpn
        if fp:
            tls["fingerprint"] = fp
        stream["security"] = "tls"
        stream["tlsSettings"] = tls
    elif security == "reality":
        pbk = params.get("pbk") or params.get("publickey") or ""
        sid = params.get("sid") or params.get("shortid") or ""
        spx = params.get("spx") or "/"
        if not pbk:
            raise SkipConfig("reality without pbk")
        if not (sni or host):
            raise SkipConfig("reality without sni")
        stream["security"] = "reality"
        stream["realitySettings"] = {
            "show": False,
            "serverName": sni or host,
            "fingerprint": fp or "chrome",
            "publicKey": pbk,
            "shortId": sid,
            "spiderX": spx,
        }

    header_type = (params.get("headertype") or "none").strip().lower()

    if net == "tcp":
        if header_type == "http":
            req = {"path": [path or "/"]}
            if host:
                req["headers"] = {"Host": [host]}
            stream["tcpSettings"] = {"header": {"type": "http", "request": req}}
    elif net == "ws":
        ws = {"path": path or "/"}
        if host:
            ws["headers"] = {"Host": host}
        stream["wsSettings"] = ws
    elif net == "grpc":
        svc = params.get("servicename") or params.get("service") or path.lstrip("/")
        g = {"serviceName": svc}
        if (params.get("mode") or "").lower() == "multi":
            g["multiMode"] = True
        stream["grpcSettings"] = g
    elif net == "xhttp":
        x = {"path": path or "/"}
        if host:
            x["host"] = host
        if params.get("mode"):
            x["mode"] = params["mode"]
        extra = params.get("extra")
        if extra:
            try:
                parsed = json.loads(extra)
                if isinstance(parsed, dict):
                    x["extra"] = parsed
            except Exception:
                pass
        stream["xhttpSettings"] = x
    elif net == "kcp":
        stream["kcpSettings"] = {
            "header": {"type": header_type or "none"},
            "seed": params.get("seed") or "",
        }
    elif net == "httpupgrade":
        hu = {"path": path or "/"}
        if host:
            hu["host"] = host
        stream["httpupgradeSettings"] = hu
    else:
        raise SkipConfig(f"unsupported network {net}")

    return stream
