#!/bin/bash
# Install Scratchpad for this user and start it at graphical login.
set -euo pipefail
umask 077

case "${1:-}" in
    '') mode=install ;;
    --uninstall) mode=uninstall ;;
    *) echo "Usage: $0 [--uninstall]" >&2; exit 2 ;;
esac
(( $# <= 1 )) || { echo "Usage: $0 [--uninstall]" >&2; exit 2; }
(( EUID != 0 )) || { echo "Run this as your desktop user, without sudo." >&2; exit 1; }

src=$(dirname -- "$(realpath -- "$0")")
desktop_id=io.github.AndersH3.Scratchpad.desktop
bin_dir=$HOME/.local/bin
program=$bin_dir/scratchpad
# XDG base directories must be absolute. Use the specified defaults otherwise.
case ${XDG_DATA_HOME:-} in /*) data_dir=$XDG_DATA_HOME ;; *) data_dir=$HOME/.local/share ;; esac
case ${XDG_CONFIG_HOME:-} in /*) config_dir=$XDG_CONFIG_HOME ;; *) config_dir=$HOME/.config ;; esac
menu=$data_dir/applications/$desktop_id
login=$config_dir/autostart/$desktop_id

# Serialize installs and removals without leaving a lock file on disk.
mkdir -p -- "$bin_dir"
exec 9<"$bin_dir"
flock --exclusive 9

# Refuse to overwrite or remove another program or an unrelated desktop entry.
for entry in "$menu" "$login"; do
    if [[ -e $entry || -L $entry ]]; then
        if [[ -L $entry || ! -f $entry ]] || ! grep -Fxq 'X-Scratchpad-Installer=AndersH3/scratchpad' "$entry"; then
            echo "Unmanaged desktop entry at $entry. Left it in place." >&2
            exit 1
        fi
    fi
done
if [[ -e $program || -L $program ]]; then
    if [[ -L $program || ! -f $program ]] || ! /usr/bin/python3 -I -c '
import sys, zipfile
if not zipfile.is_zipfile(sys.argv[1]):
    sys.exit(1)
with zipfile.ZipFile(sys.argv[1]) as archive:
    sys.exit(not {"__main__.py", "scratchpad.py", sys.argv[2]} <= set(archive.namelist()))
' "$program" "$desktop_id"; then
        echo "Unmanaged executable at $program. Left it in place." >&2
        exit 1
    fi
fi

if [[ $mode == uninstall ]]; then
    rm -f -- "$login" "$menu" "$program"
    echo "Removed Scratchpad and its login and menu entries for this user."
    exit 0
fi

work=$(mktemp -d)
pending=''
# Remove the private build directory and any unfinished publication on exit.
cleanup() {
    if [[ -n $pending ]]; then rm -f -- "$pending"; fi
    rm -rf -- "$work"
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM

# Use the checkout's build environment only if it uses the distribution Python.
# Its location and packages are never referenced when the installed app starts.
builder=$src/.venv/bin/python
if [[ ! $builder -ef /usr/bin/python3 ]] || ! "$builder" -m pip --version >/dev/null 2>&1; then
    /usr/bin/python3 -m venv "$work/venv"
    builder=$work/venv/bin/python
fi
mkdir -- "$work/app"
"$builder" -m pip --disable-pip-version-check install --only-binary=:all: --no-compile \
    --target "$work/app" -r "$src/requirements.txt"
cp -- "$src"/scratchpad*.py "$src/LICENSE" "$src/CREDITS.md" \
    "$src/AI_DISCLOSURE.md" "$src/packaging/linux/$desktop_id" "$work/app/"
cat > "$work/app/__main__.py" <<'PY'
# Run the installed application through the same entry point as the checkout.
from scratchpad import main

raise SystemExit(main())
PY
/usr/bin/python3 -m zipapp "$work/app" --compress --python '/usr/bin/python3 -I' -o "$work/scratchpad"

# Check the actual archive and native bindings before changing a working install.
/usr/bin/python3 -I -c '
import sys
sys.path.insert(0, sys.argv[1])
import scratchpad
from scratchpad_qt import Qsci
print("Verified", Qsci.__name__, Qsci.QSCINTILLA_VERSION_STR)
' "$work/scratchpad"

# Rename within each destination filesystem so readers always see complete files.
publish() {
    local source=$1 destination=$2 permissions=$3 parent
    parent=$(dirname -- "$destination")
    mkdir -p -- "$parent"
    pending=$(mktemp --tmpdir="$parent" .scratchpad-install.XXXXXXXX)
    install -m "$permissions" -- "$source" "$pending"
    mv -fT -- "$pending" "$destination"
    pending=''
}
publish "$work/scratchpad" "$program" 755
publish "$src/packaging/linux/$desktop_id" "$menu" 644
publish "$src/packaging/linux/$desktop_id" "$login" 644
printf 'Installed: %s\nStarts at graphical login via: %s\n' "$program" "$login"
