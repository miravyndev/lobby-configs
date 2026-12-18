"""Test proxy configs for real traffic with Xray-core / sing-box + curl."""
from __future__ import annotations

import concurrent.futures
import ipaddress
import json
import os
import shutil
import socket
import subprocess
import tempfile
import threading
import time
from pathlib import Path

from parsers import SkipConfig, build_outbound

CHECK_URLS = (
    "http://www.gstatic.com/generate_204",
    "http://cp.cloudflare.com/generate_204",
)
IP_URLS = (
    "http://api.ipify.org",
    "http://icanhazip.com",
)

_port_lock = threading.Lock()
_used_ports: set[int] = set()


def _free_port() -> int:
    with _port_lock:
        for _ in range(100):
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            try:
                s.bind(("127.0.0.1", 0))
                port = s.getsockname()[1]
            finally:
                s.close()
            if port not in _used_ports:
                _used_ports.add(port)
                return port
    raise RuntimeError("no free port")


def make_xray_config(outbound: dict, port: int) -> dict:
    return {
        "log": {"loglevel": "error"},
        "inbounds": [{
            "tag": "socks-in",
            "listen": "127.0.0.1",
            "port": port,
            "protocol": "socks",
            "settings": {"auth": "noauth", "udp": False},
        }],
        "outbounds": [outbound],
    }


def make_singbox_config(outbound: dict, port: int) -> dict:
    # sing-box 1.13+ has no wireguard outbound; it lives in "endpoints" instead.
    if outbound.get("type") == "wireguard":
        return {
            "log": {"level": "error"},
            "inbounds": [{
                "type": "mixed",
                "tag": "mixed-in",
                "listen": "127.0.0.1",
                "listen_port": port,
            }],
            "endpoints": [outbound],
            "route": {"final": outbound.get("tag", "proxy")},
        }
    return {
        "log": {"level": "error"},
        "inbounds": [{
            "type": "mixed",
            "tag": "mixed-in",
            "listen": "127.0.0.1",
            "listen_port": port,
        }],
        "outbounds": [outbound],
        "route": {"final": outbound.get("tag", "proxy")},
    }


def _curl(port: int, url: str, max_time: float, write_out: bool = True):
    """Run curl through the local socks proxy. Returns (rc, stdout, stderr)."""
    cmd = [
        "curl", "-sS",
        "--socks5-hostname", f"127.0.0.1:{port}",
        "--max-time", f"{max_time:.1f}",
        "--connect-timeout", f"{min(max_time, 5.0):.1f}",
        "--no-keepalive",
    ]
    if write_out:
        cmd += ["-o", "/dev/null", "-w", "%{http_code} %{time_total}"]
    cmd.append(url)
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=max_time + 4)
        return r.returncode, r.stdout.strip(), r.stderr.strip()[:200]
    except subprocess.TimeoutExpired:
        return 124, "", "curl timeout"
    except Exception as e:  # noqa: BLE001
        return 1, "", type(e).__name__


def test_one(item: dict, bin_dir: Path, per_config_timeout: float, tmp_root: Path, deadline: float | None = None) -> dict:
    uri = item["uri"]
    res = {
        "uri": uri,
        "channel": item.get("channel", ""),
        "ok": False,
        "reason": "",
        "latency_ms": None,
        "exit_ip": None,
        "protocol": None,
    }
    if deadline is not None and time.time() > deadline:
        res["reason"] = "deadline"
        return res
    try:
        core, outbound = build_outbound(uri)
    except SkipConfig as e:
        res["reason"] = f"skip:{e}"
        return res
    except Exception as e:  # noqa: BLE001
        res["reason"] = f"parse:{type(e).__name__}"
        return res

    res["protocol"] = uri.split("://", 1)[0].lower()

    port = _free_port()
    workdir = Path(tempfile.mkdtemp(prefix="cfg-", dir=str(tmp_root)))
    cfg_path = workdir / "config.json"
    proc = None
    try:
        if core == "xray":
            cfg = make_xray_config(outbound, port)
            binary = bin_dir / "xray"
            args = [str(binary), "run", "-c", str(cfg_path)]
        else:
            cfg = make_singbox_config(outbound, port)
            binary = bin_dir / "sing-box"
            args = [str(binary), "run", "-c", str(cfg_path)]

        cfg_path.write_text(json.dumps(cfg), encoding="utf-8")
        proc = subprocess.Popen(
            args,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL,
        )

        # wait until the local proxy listens (or the core dies)
        up = False
        wait_until = time.time() + 4.0
        while time.time() < wait_until:
            if proc.poll() is not None:
                break
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=0.25):
                    up = True
                    break
            except OSError:
                time.sleep(0.05)
        if not up:
            res["reason"] = "core-exit" if proc.poll() is not None else "no-listen"
            return res

        # real traffic check: HTTP 204 through the proxy
        latency_ms = None
        for idx, url in enumerate(CHECK_URLS):
            max_t = per_config_timeout if idx == 0 else max(3.0, per_config_timeout - 1.0)
            rc, out, _err = _curl(port, url, max_t, write_out=True)
            parts = out.split()
            if rc == 0 and len(parts) >= 2 and parts[0] == "204":
                try:
                    latency_ms = int(float(parts[1]) * 1000)
                except ValueError:
                    latency_ms = 0
                break
            if idx == 0:
                # only retry the second endpoint when the failure was quick
                quick = True
                if len(parts) >= 2:
                    try:
                        quick = float(parts[1]) < 2.0
                    except ValueError:
                        quick = True
                if not quick:
                    break
        if latency_ms is None:
            res["reason"] = "unreachable"
            return res

        # exit IP through the proxy
        exit_ip = None
        for ip_url in IP_URLS:
            rc, out, _err = _curl(port, ip_url, 6.0, write_out=False)
            cand = out.splitlines()[0].strip() if rc == 0 and out else ""
            try:
                ipaddress.ip_address(cand)
                exit_ip = cand
                break
            except ValueError:
                continue
        if not exit_ip:
            res["reason"] = "no-exit-ip"
            return res

        res.update({"ok": True, "reason": "", "latency_ms": latency_ms, "exit_ip": exit_ip})
        return res
    finally:
        if proc is not None:
            try:
                proc.terminate()
                try:
                    proc.wait(timeout=1.0)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=1.0)
            except Exception:  # noqa: BLE001
                pass
        shutil.rmtree(workdir, ignore_errors=True)


def test_all(candidates: list[dict], bin_dir: Path, workers: int = 16, per_config_timeout: float = 6.0,
             deadline: float | None = None, progress_every: int = 25) -> list[dict]:
    bin_dir = Path(bin_dir)
    tmp_root = Path(tempfile.mkdtemp(prefix="lobby-test-"))
    results: list[dict] = []
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
            futs = {
                pool.submit(test_one, item, bin_dir, per_config_timeout, tmp_root, deadline): item
                for item in candidates
            }
            done = 0
            for fut in concurrent.futures.as_completed(futs):
                done += 1
                try:
                    results.append(fut.result())
                except Exception as e:  # noqa: BLE001
                    item = futs[fut]
                    results.append({
                        "uri": item["uri"], "channel": item.get("channel", ""), "ok": False,
                        "reason": f"crash:{type(e).__name__}", "latency_ms": None, "exit_ip": None, "protocol": None,
                    })
                if progress_every and done % progress_every == 0:
                    alive = sum(1 for r in results if r["ok"])
                    print(f"[test] {done}/{len(candidates)} tested, {alive} alive", flush=True)
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)
    return results
