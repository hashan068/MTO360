#!/usr/bin/env bash
set -Eeuo pipefail

if [[ $EUID -ne 0 ]]; then echo "Run as root" >&2; exit 1; fi
if ! command -v tailscale >/dev/null; then
  curl -fsSL https://tailscale.com/install.sh | sh
fi
systemctl enable --now tailscaled
tailscale status >/dev/null || { echo "Authenticate this VPS with: tailscale up" >&2; exit 1; }

tailscale serve reset
tailscale serve --bg --https=443 http://127.0.0.1:8080

if command -v ufw >/dev/null; then
  ufw deny 80/tcp
  ufw deny 38100/tcp
  ufw deny 28472/tcp
fi

echo "Private HTTPS endpoint: https://$(tailscale status --json | sed -n 's/.*\"DNSName\":\"\([^\"]*\)\".*/\1/p' | head -1 | sed 's/\.$//')"
echo "Verify tailnet access before changing SSH firewall policy."
