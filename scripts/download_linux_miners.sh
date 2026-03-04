#!/usr/bin/env bash
# Скачивание и распаковка Linux-майнеров в miners_linux/
# Запускать из корня проекта: bash scripts/download_linux_miners.sh

set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
mkdir -p miners_linux/trex miners_linux/gminer miners_linux/lolminer miners_linux/SRBMiner-Multi miners_linux/xmrig
TMP="${TMPDIR:-/tmp}/mining_dispatch_dl_$$"
mkdir -p "$TMP"
trap 'rm -rf "$TMP"' EXIT

echo "=== T-Rex ==="
wget -q -O "$TMP/t-rex-linux.tar.gz" "https://github.com/trexminer/T-Rex/releases/download/0.26.8/t-rex-0.26.8-linux.tar.gz"
tar -xzf "$TMP/t-rex-linux.tar.gz" -C "$TMP" --no-same-owner
cp -f "$TMP/t-rex" miners_linux/trex/t-rex
chmod +x miners_linux/trex/t-rex
echo "OK: miners_linux/trex/t-rex"

echo "=== GMiner ==="
wget -q -O "$TMP/gminer.tar.xz" "https://github.com/develsoftware/GMinerRelease/releases/download/3.44/gminer_3_44_linux64.tar.xz"
tar -xJf "$TMP/gminer.tar.xz" -C "$TMP" --no-same-owner
# архив может содержать файл miner или папку с miner
if [ -f "$TMP/miner" ]; then
  cp -f "$TMP/miner" miners_linux/gminer/miner
elif [ -f "$TMP/gminer" ]; then
  cp -f "$TMP/gminer" miners_linux/gminer/miner
else
  cp -f "$TMP"/*/miner "$TMP"/*/gminer 2>/dev/null || cp -f "$TMP"/*/miner miners_linux/gminer/miner 2>/dev/null || ( find "$TMP" -name "miner" -o -name "gminer" | head -1 | xargs -I{} cp -f {} miners_linux/gminer/miner )
fi
chmod +x miners_linux/gminer/miner
echo "OK: miners_linux/gminer/miner"

echo "=== lolMiner ==="
wget -q -O "$TMP/lolminer.tar.gz" "https://github.com/Lolliedieb/lolMiner-releases/releases/download/1.98a/lolMiner_v1.98a_Lin64.tar.gz"
tar -xzf "$TMP/lolminer.tar.gz" -C "$TMP" --no-same-owner
# распаковывается в 1.98a/lolMiner или подобное
LOL=$(find "$TMP" -maxdepth 2 -type f -name "lolMiner" 2>/dev/null | head -1)
if [ -n "$LOL" ]; then
  cp -f "$LOL" miners_linux/lolminer/lolMiner
else
  cp -f "$TMP"/1.98a/lolMiner miners_linux/lolminer/lolMiner 2>/dev/null || cp -f "$TMP"/lolMiner* miners_linux/lolminer/lolMiner 2>/dev/null || true
fi
chmod +x miners_linux/lolminer/lolMiner
echo "OK: miners_linux/lolminer/lolMiner"

echo "=== SRBMiner-Multi ==="
wget -q -O "$TMP/srbminer.tar.gz" "https://github.com/doktor83/SRBMiner-Multi/releases/download/3.1.8/SRBMiner-Multi-3-1-8-Linux.tar.gz"
tar -xzf "$TMP/srbminer.tar.gz" -C "$TMP" --no-same-owner
SRB=$(find "$TMP" -maxdepth 2 -type f -name "SRBMiner-MULTI" 2>/dev/null | head -1)
if [ -n "$SRB" ]; then
  cp -f "$SRB" miners_linux/SRBMiner-Multi/SRBMiner-MULTI
else
  cp -f "$TMP"/SRBMiner-Multi-3-1-8/SRBMiner-MULTI miners_linux/SRBMiner-Multi/SRBMiner-MULTI
fi
chmod +x miners_linux/SRBMiner-Multi/SRBMiner-MULTI
echo "OK: miners_linux/SRBMiner-Multi/SRBMiner-MULTI"

echo "=== XMRig ==="
wget -q -O "$TMP/xmrig.tar.gz" "https://github.com/xmrig/xmrig/releases/download/v6.25.0/xmrig-6.25.0-linux-static-x64.tar.gz"
tar -xzf "$TMP/xmrig.tar.gz" -C "$TMP" --no-same-owner
XMR=$(find "$TMP" -maxdepth 2 -type f -name "xmrig" 2>/dev/null | head -1)
if [ -n "$XMR" ]; then
  cp -f "$XMR" miners_linux/xmrig/xmrig
else
  cp -f "$TMP"/xmrig-6.25.0/xmrig miners_linux/xmrig/xmrig 2>/dev/null || cp -f "$TMP"/*/xmrig miners_linux/xmrig/xmrig
fi
chmod +x miners_linux/xmrig/xmrig
echo "OK: miners_linux/xmrig/xmrig"

echo "=== Все майнеры установлены в miners_linux/ ==="
