import base64
import json
import sys
import unittest
from urllib.parse import unquote

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent / "scripts"))

import parsers  # noqa: E402


class ParserTests(unittest.TestCase):
    def test_vless_reality(self):
        uri = "vless://5e310fae-5cf6-4643-b6a2-953717cd35e8@144.31.63.56:8444?flow=xtls-rprx-vision&security=reality&sni=anima.ragnarok-it.ru&fp=edge&pbk=aV7fW5RmH-i6HzOiqnFlMwV_ZgfuutMpeWWfEaJBsTM&sid=565fe1#filembad-232"
        core, out = parsers.build_outbound(uri)
        self.assertEqual(core, "xray")
        self.assertEqual(out["protocol"], "vless")
        vnext = out["settings"]["vnext"][0]
        self.assertEqual(vnext["address"], "144.31.63.56")
        self.assertEqual(vnext["port"], 8444)
        self.assertEqual(vnext["users"][0]["id"], "5e310fae-5cf6-4643-b6a2-953717cd35e8")
        self.assertEqual(vnext["users"][0]["flow"], "xtls-rprx-vision")
        self.assertEqual(vnext["users"][0]["encryption"], "none")
        ss = out["streamSettings"]
        self.assertEqual(ss["network"], "tcp")
        self.assertEqual(ss["security"], "reality")
        r = ss["realitySettings"]
        self.assertEqual(r["serverName"], "anima.ragnarok-it.ru")
        self.assertEqual(r["publicKey"], "aV7fW5RmH-i6HzOiqnFlMwV_ZgfuutMpeWWfEaJBsTM")
        self.assertEqual(r["shortId"], "565fe1")
        self.assertEqual(r["fingerprint"], "edge")

    def test_vless_ws_tls(self):
        uri = "vless://f621895a-4944-4511-ac38-056842a706fc@azer.aghanami.ir:443?path=%2Flive%2Fstream&security=tls&alpn=http%2F1.1&encryption=none&insecure=0&host=tl.ketabkhan24.ir&fp=safari&type=ws&allowInsecure=0&sni=tl.ketabkhan24.ir#filembad-439"
        _, out = parsers.build_outbound(uri)
        ss = out["streamSettings"]
        self.assertEqual(ss["network"], "ws")
        self.assertEqual(ss["security"], "tls")
        self.assertEqual(ss["wsSettings"]["path"], "/live/stream")
        self.assertEqual(ss["wsSettings"]["headers"]["Host"], "tl.ketabkhan24.ir")
        self.assertEqual(ss["tlsSettings"]["serverName"], "tl.ketabkhan24.ir")
        self.assertEqual(ss["tlsSettings"]["fingerprint"], "safari")

    def test_vless_xhttp(self):
        uri = "vless://a49614e8-458f-4569-b78f-84b57b1ccfa1@130.78.25.122:443?mode=stream-one&path=%2Fapi%2Fv1%2F3cdf722c&security=reality&encryption=none&pbk=ZJYLjvTwmkcCN3Hof-lp9YwF-OieEXX7UQxZvcHn8jQ&host=oakvalley.frd21.ru&fp=firefox&spx=%2F&type=xhttp&sni=oakvalley.frd21.ru&sid=87ff95f248dee4a8#filembad-329"
        _, out = parsers.build_outbound(uri)
        ss = out["streamSettings"]
        self.assertEqual(ss["network"], "xhttp")
        self.assertEqual(ss["xhttpSettings"]["path"], "/api/v1/3cdf722c")
        self.assertEqual(ss["xhttpSettings"]["mode"], "stream-one")
        self.assertEqual(ss["xhttpSettings"]["host"], "oakvalley.frd21.ru")
        self.assertEqual(ss["security"], "reality")

    def test_vless_encryption_passthrough(self):
        uri = "vless://2efe2063-3b5c-4d38-a9cb-4ecf3f7e0dfc@login.arakphone.ir:8547?security=reality&encryption=mlkem768x25519plus.native.0rtt.SncqTa8wSYn_1uP_-B5yuZsqgOkSabfQSilWroEI5nE&pbk=DTa5gT2IhPihuppmXCeEOjwJ9-rukvpZvL5ocj7b0Wg&type=tcp&sni=aparat.com&sid=7ae4a56aa135b02e#x"
        _, out = parsers.build_outbound(uri)
        u = out["settings"]["vnext"][0]["users"][0]
        self.assertTrue(u["encryption"].startswith("mlkem768x25519plus"))

    def test_vless_tcp_http_header(self):
        uri = "vless://T@ELEGRAM-ID-conf0088@img.tworiverssoftware.com:3320?encryption=none&security=none&type=tcp&headerType=http&host=freshcrawl.com#filembad-326"
        _, out = parsers.build_outbound(uri)
        ss = out["streamSettings"]
        self.assertEqual(ss["tcpSettings"]["header"]["type"], "http")
        self.assertEqual(ss["tcpSettings"]["header"]["request"]["headers"]["Host"], ["freshcrawl.com"])

    def test_ss_base64_userinfo(self):
        uri = "ss://YWVzLTI1Ni1nY206WlJwZ2FCZUd4dEVOSVhndmhwa1pCS3o5R25XUlMyZFljeDlPK2EyaXdOND0=@38.109.228.210:19999#filembad-63"
        _, out = parsers.build_outbound(uri)
        self.assertEqual(out["protocol"], "shadowsocks")
        srv = out["settings"]["servers"][0]
        self.assertEqual(srv["address"], "38.109.228.210")
        self.assertEqual(srv["port"], 19999)
        self.assertEqual(srv["method"], "aes-256-gcm")
        self.assertTrue(len(srv["password"]) > 10)

    def test_ss_legacy_whole_base64(self):
        cred = base64.urlsafe_b64encode(b"aes-128-gcm:secret@1.2.3.4:8388").decode()
        uri = f"ss://{cred}#name"
        _, out = parsers.build_outbound(uri)
        srv = out["settings"]["servers"][0]
        self.assertEqual(srv["method"], "aes-128-gcm")
        self.assertEqual(srv["password"], "secret")
        self.assertEqual(srv["address"], "1.2.3.4")
        self.assertEqual(srv["port"], 8388)

    def test_ss_2022_raw_userinfo(self):
        uri = "ss://2022-blake3-aes-128-gcm:AAAAAAAAAAAAAAAAAAAAAA==@1.2.3.4:443#x"
        _, out = parsers.build_outbound(uri)
        srv = out["settings"]["servers"][0]
        self.assertEqual(srv["method"], "2022-blake3-aes-128-gcm")

    def test_vmess_json(self):
        payload = {
            "v": "2", "ps": "canfingV2rayNG-498", "add": "149.88.23.202", "port": "18000",
            "id": "f8c8dc3d-0d37-46b0-8b34-a7232882fcfe", "aid": "0", "scy": "auto",
            "net": "tcp", "type": "none", "host": "", "path": "", "tls": "", "sni": "",
        }
        uri = "vmess://" + base64.b64encode(json.dumps(payload).encode()).decode()
        _, out = parsers.build_outbound(uri)
        self.assertEqual(out["protocol"], "vmess")
        vnext = out["settings"]["vnext"][0]
        self.assertEqual(vnext["address"], "149.88.23.202")
        self.assertEqual(vnext["port"], 18000)
        self.assertEqual(vnext["users"][0]["id"], "f8c8dc3d-0d37-46b0-8b34-a7232882fcfe")
        self.assertEqual(out["streamSettings"]["network"], "tcp")

    def test_vmess_ws_tls(self):
        payload = {
            "v": "2", "ps": "x", "add": "example.com", "port": 443, "id": "f8c8dc3d-0d37-46b0-8b34-a7232882fcfe",
            "aid": 0, "scy": "auto", "net": "ws", "type": "none", "host": "cdn.example.com",
            "path": "/ws", "tls": "tls", "sni": "cdn.example.com", "fp": "chrome",
        }
        uri = "vmess://" + base64.b64encode(json.dumps(payload).encode()).decode()
        _, out = parsers.build_outbound(uri)
        ss = out["streamSettings"]
        self.assertEqual(ss["network"], "ws")
        self.assertEqual(ss["wsSettings"]["path"], "/ws")
        self.assertEqual(ss["wsSettings"]["headers"]["Host"], "cdn.example.com")
        self.assertEqual(ss["security"], "tls")

    def test_trojan(self):
        uri = "trojan://pass123@example.com:443?security=tls&sni=example.com&type=ws&path=/t#name"
        _, out = parsers.build_outbound(uri)
        self.assertEqual(out["protocol"], "trojan")
        self.assertEqual(out["settings"]["servers"][0]["password"], "pass123")
        self.assertEqual(out["streamSettings"]["network"], "ws")
        self.assertEqual(out["streamSettings"]["security"], "tls")

    def test_hysteria2(self):
        uri = "hysteria2://my-password@1.2.3.4:8443?insecure=1&sni=example.com&obfs=salamander&obfs-password=obfspw#name"
        core, out = parsers.build_outbound(uri)
        self.assertEqual(core, "sing-box")
        self.assertEqual(out["type"], "hysteria2")
        self.assertEqual(out["server"], "1.2.3.4")
        self.assertEqual(out["server_port"], 8443)
        self.assertEqual(out["password"], "my-password")
        self.assertTrue(out["tls"]["insecure"])
        self.assertEqual(out["tls"]["server_name"], "example.com")
        self.assertEqual(out["obfs"]["type"], "salamander")

    def test_hy2_alias(self):
        uri = "hy2://pw@1.2.3.4:443?sni=a.com#n"
        core, out = parsers.build_outbound(uri)
        self.assertEqual(core, "sing-box")
        self.assertEqual(out["type"], "hysteria2")

    def test_tuic(self):
        uri = "tuic://11111111-2222-3333-4444-555555555555:mypw@1.2.3.4:443?congestion_control=bbr&alpn=h3&sni=example.com#name"
        core, out = parsers.build_outbound(uri)
        self.assertEqual(core, "sing-box")
        self.assertEqual(out["type"], "tuic")
        self.assertEqual(out["uuid"], "11111111-2222-3333-4444-555555555555")
        self.assertEqual(out["password"], "mypw")
        self.assertEqual(out["tls"]["alpn"], ["h3"])

    def test_wireguard(self):
        uri = "wireguard://cHJpdmF0ZQ@1.2.3.4:51820?publickey=cHVibGlj&address=172.16.0.2&mtu=1280#n"
        core, out = parsers.build_outbound(uri)
        self.assertEqual(core, "sing-box")
        self.assertEqual(out["type"], "wireguard")
        self.assertEqual(out["server_port"], 51820)
        self.assertEqual(out["local_address"], ["172.16.0.2/32"])

    def test_rename_roundtrip(self):
        name = "The Lobby | لابی | 🇩🇪 DE | 203.0.113.7"
        uri = "vless://5e310fae-5cf6-4643-b6a2-953717cd35e8@144.31.63.56:8444?security=none&type=tcp#old"
        new = parsers.rename(uri, name)
        self.assertTrue(new.endswith("#" + parsers.quote(name, safe="")))
        self.assertEqual(unquote(new.split("#", 1)[1]), name)
        self.assertNotIn("#old", new)

        payload = {"v": "2", "ps": "old", "add": "1.2.3.4", "port": "443", "id": "abc", "net": "tcp"}
        vm = "vmess://" + base64.b64encode(json.dumps(payload).encode()).decode()
        renamed = parsers.rename(vm, name)
        decoded = json.loads(base64.b64decode(renamed.split("://", 1)[1]).decode())
        self.assertEqual(decoded["ps"], name)

    def test_skip_cases(self):
        with self.assertRaises(parsers.SkipConfig):
            parsers.build_outbound("ssr://something")
        with self.assertRaises(parsers.SkipConfig):
            parsers.build_outbound("vless://broken")

    def test_brand_name(self):
        self.assertEqual(parsers.brand_name("de", "1.2.3.4"), "The Lobby | لابی | 🇩🇪 DE | 1.2.3.4")
        self.assertIn("🌐", parsers.brand_name("", "1.2.3.4"))

    def test_canonical_key_ignores_fragment(self):
        a = "vless://abc@1.2.3.4:443?type=tcp#one"
        b = "vless://abc@1.2.3.4:443?type=tcp#two"
        self.assertEqual(parsers.canonical_key(a), parsers.canonical_key(b))


if __name__ == "__main__":
    unittest.main()
