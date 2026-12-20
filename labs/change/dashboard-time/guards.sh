#!/usr/bin/env bash
# Replay real GET bodies locally. The warning, missing input and edits are synthetic.
set -euo pipefail
cd "$(dirname "$0")"
base="$PWD"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
for trial in 1 2; do
  mkdir -p "$tmp/$trial"/{dashboards,released,scripts,environments,bin}
  cd "$tmp/$trial"
  cp "$base"/../dashboards-as-code/scripts/*.sh scripts/
  echo "SPACE=default" > environments/test.env
  export KIBANA_API_KEY=dummy KIBANA_URL=http://example.invalid
  printf '%s\n' '#!/bin/bash' 'cat response.json' >bin/curl
  chmod +x bin/curl
  export PATH="$PWD/bin:$PATH"
  jq -c 'select(.step=="saved-get")|.result' "$base/raw/run$trial.jsonl" >original.json
  cp original.json response.json
  expect() {
    local want="$1" code=0
    shift
    bash "$@" >/dev/null 2>&1 || code=$?
    echo "$trial $* expected=$want observed=$code"
    [[ "$code" == "$want" ]]
  }
  file=dashboards/order-check.json
  expect 0 scripts/export.sh order-check
  cp "$file" released/
  expect 0 scripts/verify.sh test
  jq '.title="approved"' released/order-check.json >"$file"
  expect 1 scripts/drift.sh test
  expect 0 scripts/drift.sh test released
  jq '.data.title="unsaved UI edit"' original.json >response.json
  expect 1 scripts/drift.sh test released
  jq '.warnings=[{"type":"dropped_panel"}]' original.json >response.json
  cp "$file" before
  expect 2 scripts/export.sh order-check
  cmp before "$file"
  expect 2 scripts/verify.sh test
  expect 2 scripts/drift.sh test released
  : >response.json
  expect 2 scripts/export.sh order-check
  cmp before "$file"
done
