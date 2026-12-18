#!/usr/bin/env bash
# Install the official Xray-core and sing-box release binaries for CI runs.
# Both downloads are pinned to a version and verified against a SHA-256 digest.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BIN="$ROOT/bin"
mkdir -p "$BIN"

XRAY_VERSION="v26.11.9"
XRAY_SHA256="b651f7e1d9966ee2c1b1ee1bf8b52c72771824d3065dce96bbc8bcc19ed95f82"
XRAY_URL="https://github.com/XTLS/Xray-core/releases/download/${XRAY_VERSION}/Xray-linux-64.zip"

SINGBOX_VERSION="1.14.10"
SINGBOX_SHA256="735c69efe07748af75f29ab5cb6c75b233980cc8591cb8439b037e2d1d1d00ef"
SINGBOX_URL="https://github.com/SagerNet/sing-box/releases/download/v${SINGBOX_VERSION}/sing-box-${SINGBOX_VERSION}-linux-amd64.tar.gz"

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

echo "==> Xray-core ${XRAY_VERSION}"
curl -fsSL --retry 3 -o "$TMP/xray.zip" "$XRAY_URL"
echo "${XRAY_SHA256}  ${TMP}/xray.zip" | sha256sum -c -
unzip -q "$TMP/xray.zip" -d "$TMP/xray"
install -m 755 "$TMP/xray/xray" "$BIN/xray"

echo "==> sing-box ${SINGBOX_VERSION}"
curl -fsSL --retry 3 -o "$TMP/sing-box.tar.gz" "$SINGBOX_URL"
echo "${SINGBOX_SHA256}  ${TMP}/sing-box.tar.gz" | sha256sum -c -
tar -xzf "$TMP/sing-box.tar.gz" -C "$TMP"
install -m 755 "$TMP/sing-box-${SINGBOX_VERSION}-linux-amd64/sing-box" "$BIN/sing-box"

echo "==> installed"
"$BIN/xray" version | head -n 2
"$BIN/sing-box" version | head -n 2
