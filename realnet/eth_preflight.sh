#!/bin/bash
# Ethernet preflight (read-only): exit 0 only if COS and LAN traffic leave through the wired interface IF, no proxy/TUN detour.
IF=${1:?usage: eth_preflight.sh <wired-interface e.g. enP2p1s0 or mgbe0_0>}; ok=1
echo "== link"; ip -br link show "$IF"; ip -br addr show "$IF"; [ "$(cat /sys/class/net/$IF/operstate 2>/dev/null)" = up ] || { echo "FAIL $IF not up"; ok=0; }
ethtool "$IF" 2>/dev/null | grep -E "Speed|Duplex|Link detected"
echo "== default routes"; ip route show default
COSIP=$(getent ahostsv4 CLOUD-BUCKET.example.com | awk 'NR==1{print $1}')
for dst in "$COSIP" LAN-HOST; do r=$(ip route get "$dst" | head -1); echo "$dst -> $r"; echo "$r" | grep -q "dev $IF " || { echo "FAIL $dst does not leave via $IF"; ok=0; }; done
echo "== policy rules"; ip rule
echo "== proxy env (names only)"; env | cut -d= -f1 | grep -i proxy || echo none
echo "== tun/tailscale"; ip -br link | grep -Ei "tun|tailscale|wg" || echo none
echo "== Range 206 (no proxy)"
for u in https://CLOUD-BUCKET.example.com/cozy-spaceship_2-lod.rad https://LAN-HOST:8080/models/rac4/cozy-spaceship_2-lod.rad; do h=$(env -u HTTPS_PROXY -u HTTP_PROXY -u https_proxy -u http_proxy curl -sk -m 20 -o /dev/null -D - -r 0-99 --interface "$IF" "$u" | tr -d '\r' | grep -iE "^HTTP|content-range"); echo "$u: $h"; echo "$h" | grep -q " 206" || { echo "FAIL no 206 via $IF"; ok=0; }; done
[ $ok = 1 ] && echo ETH_PREFLIGHT_PASS || { echo ETH_PREFLIGHT_FAIL; exit 1; }
