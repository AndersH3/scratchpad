#!/bin/bash
# Observe and terminate the expected Scratchpad process on a disposable display.
set -euo pipefail

config_dir=$1; expected=$2; shift 2
"$@" dex --autostart --environment MATE --search-paths "$config_dir/autostart" >&2
window=$(timeout 25 xdotool search --sync --onlyvisible --name "^Scratchpad$")
pid=$(xdotool getwindowpid "$window")
# Match the complete archive argument before touching the launched process.
grep -Fxzq -- "$expected" "/proc/$pid/cmdline"
xdotool getwindowname "$window"
kill -TERM "$pid"
