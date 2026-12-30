#!/bin/bash
# Exercise per-user installation and XDG autostart on a disposable X display.
set -euo pipefail

root=$(realpath -- "$(dirname -- "$0")/..")
temp=$(mktemp -d)
trap 'rm -rf -- "$temp"' EXIT
test_home="$temp/home with \$ spaces"
config="$temp/user config"
data="$temp/user data"
mkdir -p -- "$test_home" "$temp/runtime"
chmod 700 "$temp/runtime"
desktop_id=io.github.AndersH3.Scratchpad.desktop
menu=$data/applications/$desktop_id
login=$config/autostart/$desktop_id
program=$test_home/.local/bin/scratchpad
test_env=(env HOME="$test_home" XDG_CONFIG_HOME="$config" XDG_DATA_HOME="$data"
    XDG_RUNTIME_DIR="$temp/runtime" QT_QPA_PLATFORM=xcb)
cd "$temp"

# Exercise both builder paths: the CI checkout has a venv, this copy does not.
"${test_env[@]}" "$root/install-linux.sh"
clean_copy="$temp/source tree"
mkdir -- "$clean_copy"
git -C "$root" ls-files -z | tar -C "$root" -cf - --null -T - | tar -C "$clean_copy" -xf -
"${test_env[@]}" "$clean_copy/install-linux.sh"
rm -rf -- "$clean_copy"
test -x "$program"
desktop-file-validate "$menu" "$login"
cmp "$menu" "$login"

# In a fresh virtual X server, discover only this user's login entry and
# wait for the real installed Scratchpad window to become visible.
view=$(xvfb-run -a bash -euo pipefail -c '
    config_dir=$1; expected=$2; shift 2
    "$@" dex --autostart --environment MATE --search-paths "$config_dir/autostart" >&2
    window=$(timeout 25 xdotool search --sync --onlyvisible --name "^Scratchpad$")
    pid=$(xdotool getwindowpid "$window")
    # Match the complete archive argument before touching the launched process.
    grep -Fxzq -- "$expected" "/proc/$pid/cmdline"
    xdotool getwindowname "$window"
    kill -TERM "$pid"
' bash "$config" "$program" "${test_env[@]}")
test "$view" = Scratchpad

# Removing the per-user files is repeatable and leaves a neighboring file.
touch "$test_home/.local/bin/keep-me"
"${test_env[@]}" "$root/install-linux.sh" --uninstall
"${test_env[@]}" "$root/install-linux.sh" --uninstall
test ! -e "$program"
test ! -e "$login"
test ! -e "$menu"
test -f "$test_home/.local/bin/keep-me"

# A pre-existing command with the same name must survive both operations.
printf 'unrelated program\n' > "$program"
for option in '' --uninstall; do
    if "${test_env[@]}" "$root/install-linux.sh" ${option:+"$option"}; then
        echo "Expected existing command protection" >&2
        exit 1
    fi
done
grep -Fxq 'unrelated program' "$program"
test ! -e "$login"
test ! -e "$menu"
echo "Per-user installation, visible autostart, removal and collision checks passed."
