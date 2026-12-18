"""Hysteria2, TUIC and WireGuard link builders (sing-box)."""
from __future__ import annotations

from urllib.parse import unquote

from parsers_common import SkipConfig, _is_true, _safe_int, qdict, split_host_port, split_uri

def build_hysteria2(uri: str):
    _, body, query, _ = split_uri(uri)
    params = qdict(query)
    userinfo, sep, hostport = body.rpartition("@")
    if sep:
        password = unquote(userinfo)
    else:
        password = params.get("auth") or ""
        hostport = body
    password = password.strip()
    hostport = hostport.split(",")[0]
    host, port = split_host_port(hostport)
    if not host or not password:
        raise SkipConfig("hy2: missing fields")
    sni = params.get("sni") or params.get("peer") or host
    insecure = _is_true(params.get("insecure") or params.get("allowinsecure"))
    alpn = [a.strip() for a in (params.get("alpn") or "").split(",") if a.strip()]
    tls = {"enabled": True, "server_name": sni, "insecure": insecure}
    if alpn:
        tls["alpn"] = alpn
    out = {
        "type": "hysteria2",
        "tag": "proxy",
        "server": host,
        "server_port": port,
        "password": password,
        "tls": tls,
    }
    obfs = (params.get("obfs") or "").strip().lower()
    if obfs and obfs != "none":
        out["obfs"] = {"type": obfs, "password": params.get("obfs-password") or params.get("obfspassword") or ""}
    return "sing-box", out

def build_tuic(uri: str):
    _, body, query, _ = split_uri(uri)
    params = qdict(query)
    userinfo, sep, hostport = body.rpartition("@")
    if not sep:
        raise SkipConfig("tuic: missing @")
    cred = unquote(userinfo)
    if ":" not in cred:
        raise SkipConfig("tuic: missing password")
    uid, _, password = cred.partition(":")
    host, port = split_host_port(hostport)
    if not host:
        raise SkipConfig("tuic: missing host")
    sni = params.get("sni") or params.get("peer") or host
    insecure = _is_true(params.get("insecure") or params.get("allow_insecure") or params.get("allowinsecure"))
    alpn = [a.strip() for a in (params.get("alpn") or "").split(",") if a.strip()] or ["h3"]
    out = {
        "type": "tuic",
        "tag": "proxy",
        "server": host,
        "server_port": port,
        "uuid": uid,
        "password": password,
        "congestion_control": params.get("congestion_control") or params.get("congestion") or "bbr",
        "udp_relay_mode": params.get("udp_relay_mode") or "native",
        "tls": {"enabled": True, "server_name": sni, "alpn": alpn, "insecure": insecure},
    }
    return "sing-box", out

def build_wireguard(uri: str):
    _, body, query, _ = split_uri(uri)
    params = qdict(query)
    userinfo, sep, hostport = body.rpartition("@")
    if not sep:
        raise SkipConfig("wg: missing @")
    private_key = unquote(userinfo).strip()
    host, port = split_host_port(hostport, default_port=51820)
    peer_pub = (
        params.get("publickey")
        or params.get("public_key")
        or params.get("peer_public_key")
        or params.get("pubkey")
        or ""
    ).strip()
    address = (params.get("address") or params.get("ip") or "").strip()
    if not private_key or not peer_pub or not host or not address:
        raise SkipConfig("wg: missing fields")
    addrs = [a.strip() for a in address.split(",") if a.strip()]
    if addrs and "/" not in addrs[0]:
        addrs[0] = addrs[0] + "/32"
    out = {
        "type": "wireguard",
        "tag": "proxy",
        "server": host,
        "server_port": port,
        "local_address": addrs,
        "private_key": private_key,
        "peer_public_key": peer_pub,
        "mtu": _safe_int(params.get("mtu"), 1280),
    }
    psk = params.get("presharedkey") or params.get("psk") or ""
    if psk:
        out["pre_shared_key"] = psk
    reserved = params.get("reserved") or ""
    if reserved:
        try:
            nums = [int(x.strip()) for x in reserved.split(",") if x.strip() != ""]
            if len(nums) == 3:
                out["reserved"] = nums
        except ValueError:
            pass
    return "sing-box", out
