"""VMess parsing and dedupe keys."""
from __future__ import annotations

import hashlib
import json
from urllib.parse import unquote

from parsers_common import SkipConfig, _safe_int, b64decode_loose, scheme_of, qdict, split_host_port, split_uri
from parsers_stream import build_stream

def canonical_key(uri: str) -> str:
    scheme = scheme_of(uri)
    body = uri.split("://", 1)[1].split("#", 1)[0].strip()
    try:
        if scheme == "vmess":
            d = parse_vmess_json(uri)
            if d:
                keep = {k: str(d.get(k, "")) for k in ("add", "port", "id", "aid", "net", "type", "host", "path", "tls", "sni")}
                body = json.dumps(keep, sort_keys=True)
    except Exception:
        pass
    return hashlib.sha256(f"{scheme}:{body}".encode("utf-8", "ignore")).hexdigest()[:32]

def parse_vmess_json(uri: str):
    """Decode a vmess:// link into the classic dict (add/port/id/...), or None."""
    rest = uri.split("://", 1)[1]
    if "#" in rest:
        rest = rest.split("#", 1)[0]
    if "?" in rest and "@" in rest.split("?", 1)[0]:
        # v2rayN style vmess://uuid@host:port?params
        return None
    try:
        raw = b64decode_loose(rest).decode("utf-8", "ignore")
        d = json.loads(raw)
        if isinstance(d, dict) and d.get("add") and d.get("id"):
            return d
    except Exception:
        return None
    return None

def build_vmess(uri: str):
    d = parse_vmess_json(uri)
    if d is not None:
        add = str(d.get("add") or "").strip()
        port = _safe_int(d.get("port"), 443)
        uid = str(d.get("id") or "").strip()
        aid = _safe_int(d.get("aid"), 0)
        scy = str(d.get("scy") or d.get("security") or "auto")
        net = str(d.get("net") or "tcp")
        header_type = str(d.get("type") or "none")
        host = str(d.get("host") or "")
        path = str(d.get("path") or "")
        tls_flag = str(d.get("tls") or "").strip().lower()
        params = {
            "type": net,
            "headertype": header_type,
            "host": host,
            "path": path,
            "sni": str(d.get("sni") or ""),
            "fp": str(d.get("fp") or ""),
            "alpn": str(d.get("alpn") or ""),
        }
        if tls_flag in ("tls", "reality"):
            params["security"] = tls_flag
        if tls_flag == "reality":
            params["pbk"] = str(d.get("pbk") or "")
            params["sid"] = str(d.get("sid") or "")
            params["spx"] = str(d.get("spx") or "/")
        if not add or not uid:
            raise SkipConfig("vmess: missing fields")
        stream = build_stream(params, fallback_sni=add)
        return "xray", {
            "protocol": "vmess",
            "settings": {
                "vnext": [{
                    "address": add,
                    "port": port,
                    "users": [{"id": uid, "alterId": aid, "security": scy}],
                }]
            },
            "streamSettings": stream,
        }

    # URI-style vmess://uuid@host:port?...
    _, body, query, _ = split_uri(uri)
    userinfo, sep, hostport = body.rpartition("@")
    if not sep:
        raise SkipConfig("vmess: cannot decode")
    uid = unquote(userinfo).strip()
    host, port = split_host_port(hostport)
    params = qdict(query)
    stream = build_stream(params, fallback_sni=host)
    return "xray", {
        "protocol": "vmess",
        "settings": {
            "vnext": [{
                "address": host,
                "port": port,
                "users": [{"id": uid, "alterId": _safe_int(params.get("aid"), 0), "security": params.get("scy") or "auto"}],
            }]
        },
        "streamSettings": stream,
    }
