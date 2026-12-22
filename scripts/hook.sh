#!/bin/sh
# Starts the gate. If Python is missing, an approval cannot be recorded in a project that is set up.
if command -v python3 >/dev/null 2>&1; then
  exec python3 -I "${0%/*}/gate.py" "$@"
fi
dir=${CLAUDE_PROJECT_DIR:-$PWD}
while [ -n "$dir" ]; do
  if [ -f "$dir/specs/config.json" ]; then
    echo "ctlpnv: python3 is not installed or not on the PATH, so the gate cannot check this." >&2
    exit 2
  fi
  dir=${dir%/*}
done
exit 0
