#!/usr/bin/env bash
# Run from the lab root. Supply KIBANA_URL and KIBANA_API_KEY.
set -euo pipefail
source scripts/read-dashboard.sh
id="${1:?dashboard ID required}"
SPACE="${2:-${SPACE:-default}}"
[[ "$id" =~ ^[a-zA-Z0-9_-]+$ ]] || exit 2
raw="$(read_dashboard "$id")"
tmp="$(mktemp dashboards/.export.XXXXXX)"
trap 'rm -f "$tmp"' EXIT
jq -eS '.data' <<<"$raw" > "$tmp"
mv "$tmp" "dashboards/$id.json"
echo "saved dashboards/$id.json"
