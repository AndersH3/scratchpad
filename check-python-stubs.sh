#!/bin/bash
# Run all nine pinned analyzers on the repository's type-only declarations.
set -euo pipefail
cd -- "$(dirname -- "$(realpath -- "$0")")"
python=$(realpath -s -- "${1:-.venv/bin/python}")
manifest=$(mktemp)
trap 'rm -f -- "$manifest"' EXIT

git ls-files --cached --others --exclude-standard -z -- '*.pyi' > "$manifest"
mapfile -d '' -t stubs < "$manifest"
if (( ${#stubs[@]} == 0 )); then
    echo "No type declaration files found; refusing an empty check." >&2
    exit 1
fi
# Vulture needs the actual consumers as well as the declaration files.
git ls-files --cached --others --exclude-standard -z -- '*.py' '*.pyi' > "$manifest"
mapfile -d '' -t all_python < "$manifest"

# Match the pinned gate's native Qt introspection policy.
qt_modules=PyQt5.QtCore,PyQt5.QtGui,PyQt5.QtWidgets,PyQt5.Qsci,PyQt5.sip,PyQt5.QtTest,PyQt6.QtCore,PyQt6.QtGui,PyQt6.QtWidgets,PyQt6.Qsci,PyQt6.sip,PyQt6.QtTest
status=0
for tool in pylint prospector basedpyright ruff flake8 radon vulture bandit pyflakes; do
    args=()
    files=("${stubs[@]}")
    case "$tool" in
        pylint) args=(--output-format=json2 "--extension-pkg-allow-list=$qt_modules") ;;
        prospector) args=(--profile prospector-native-qt.yaml --no-blending --die-on-tool-error --output-format=json --show-profile) ;;
        basedpyright) args=(--pythonpath "$python" --pythonversion 3.13 --outputjson) ;;
        ruff) args=(check --output-format=json) ;;
        flake8) args=('--format=%(path)s:%(row)d:%(col)d: %(code)s %(text)s') ;;
        radon) args=(cc -s -j) ;;
        vulture) files=("${all_python[@]}") ;;
        bandit) args=(-q -f json) ;;
        pyflakes) ;;
    esac
    printf '\n--- %s: type declaration checks ---\n' "$tool"
    printf 'Source arguments: %s\n' "${#files[@]}"
    if "$python" -I -m "$tool" "${args[@]}" "${files[@]}"; then
        printf '\n%s stub lint exit: 0\n' "$tool"
    else
        printf '\n%s stub lint exit: %s\n' "$tool" "$?"
        status=1
    fi
done
printf '\nType declaration files: %s\nStub gate exit: %s\n' "${#stubs[@]}" "$status"
exit "$status"
