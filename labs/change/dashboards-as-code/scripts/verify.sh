#!/usr/bin/env bash
set -euo pipefail
source "environments/$1.env"
source scripts/read-dashboard.sh
rc=0
for f in dashboards/*.json; do
  id="$(basename "$f" .json)"
  live="$(read_dashboard "$id")"
  expected="$(jq -eS . "$f")"
  actual="$(jq -eS '.data' <<<"$live")"
  if [[ "$expected" != "$actual" ]]; then
    echo "MISMATCH $id"; rc=1
  else
    echo "MATCH    $id"
  fi
done
exit "$rc"
