"""Parse proxy share links and turn them into Xray-core / sing-box configs.

Used by the Lobby configs pipeline. Pure standard library, no third-party deps.

build_outbound(uri) returns (core, outbound_dict):
  core is "xray" for vless / vmess / trojan / shadowsocks,
  core is "sing-box" for hysteria2 / tuic / wireguard.
"""
from __future__ import annotations

import base64
import hashlib
import json
from urllib.parse import parse_qsl, quote, unquote

BRAND = "The Lobby | لابی"

SCHEMES = ("vless", "vmess", "trojan", "ssr", "ss", "hysteria2", "hy2", "tuic", "wireguard", "wg")

# Shadowsocks ciphers Xray-core can speak.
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


# --------------------------------------------------------------------------
# small helpers
# --------------------------------------------------------------------------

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


# --------------------------------------------------------------------------
# canonical key (for dedupe)
# --------------------------------------------------------------------------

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


# --------------------------------------------------------------------------
# shared streamSettings builder (Xray)
# --------------------------------------------------------------------------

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


# --------------------------------------------------------------------------
# VLESS
# --------------------------------------------------------------------------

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


# --------------------------------------------------------------------------
# VMESS
# --------------------------------------------------------------------------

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


# --------------------------------------------------------------------------
# TROJAN
# --------------------------------------------------------------------------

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


# --------------------------------------------------------------------------
# SHADOWSOCKS
# --------------------------------------------------------------------------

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


# --------------------------------------------------------------------------
# HYSTERIA2 (sing-box)
# --------------------------------------------------------------------------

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


# --------------------------------------------------------------------------
# TUIC (sing-box)
# --------------------------------------------------------------------------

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


# --------------------------------------------------------------------------
# WIREGUARD (sing-box, best effort)
# --------------------------------------------------------------------------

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


# --------------------------------------------------------------------------
# entry points
# --------------------------------------------------------------------------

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
        raise SkipConfig(f'unsupported scheme {scheme or '?'}")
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
