#!/usr/bin/env bash
# Compare the live deployment with the last released definitions.
set -euo pipefail
source "environments/$1.env"
source scripts/read-dashboard.sh
baseline="${2:-dashboards}"
found=0
for f in dashboards/*.json; do
  [[ -f "$f" && -f "$baseline/${f##*/}" ]] || { echo "STOP check additions and baseline"; exit 2; }
done
for f in "$baseline"/*.json; do
  [[ -f "dashboards/${f##*/}" ]] || { echo "STOP review removals"; exit 2; }
  id="$(basename "$f" .json)"
  live="$(read_dashboard "$id")"
  expected="$(jq -eS . "$f")"
  actual="$(jq -eS '.data' <<<"$live")"
  if [[ "$expected" != "$actual" ]]; then
    echo "DRIFT $id updated_at=$(jq -r '.meta.updated_at' <<<"$live") updated_by=$(jq -r '.meta.updated_by' <<<"$live")"
    found=1
  fi
done
exit "$found"
