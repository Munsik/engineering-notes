#!/usr/bin/env bash
# Load one complete definition. Callers must check the exit status before writing.
read_dashboard() {
  local id="$1" raw
  raw="$(curl -fsS "$KIBANA_URL/s/$SPACE/api/dashboards/$id" \
    -H "Authorization: ApiKey $KIBANA_API_KEY")" || return 2
  if ! jq -se --arg id "$id" '
     length == 1 and (.[0] | .id == $id and ((.warnings // []) == []) and
     (.data.title | type == "string") and (.data.panels | type == "array"))
  ' <<<"$raw" >/dev/null; then
    echo "STOP $id: incomplete response or warnings. Inspect GET before replacing." >&2
    return 2
  fi
  printf '%s\n' "$raw"
}
