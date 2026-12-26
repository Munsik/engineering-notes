#!/usr/bin/env bash
# Linux Bash. Only the disposable child shell signals itself.
set -u
printf 'bash=%s signal=%s\n' "$BASH_VERSION" "$(kill -l TERM)"
bash -c 'exit 143'
explicit=$?
bash -c 'kill -s TERM "$$"'
signal=$?
printf 'explicit=%s signal=%s\n' "$explicit" "$signal"
[[ "$explicit" == 143 && "$signal" == 143 ]]
