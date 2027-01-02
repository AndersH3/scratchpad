#!/bin/bash
# Check every tracked and nonignored shell script without executing it.
set -euo pipefail
cd -- "$(dirname -- "$(realpath -- "$0")")"

manifest=$(mktemp)
trap 'rm -f -- "$manifest"' EXIT
git ls-files --cached --others --exclude-standard -z -- '*.sh' > "$manifest"
mapfile -d '' -t scripts < "$manifest"
if (( ${#scripts[@]} == 0 )); then
    echo "No shell scripts found; refusing an empty check." >&2
    exit 1
fi

status=0
for script in "${scripts[@]}"; do
    printf '\n--- ShellCheck: %s ---\n' "$script"
    if shellcheck --shell=bash -- "$script"; then
        echo 'ShellCheck exit: 0'
    else
        printf 'ShellCheck exit: %s\n' "$?"
        status=1
    fi
    printf '\n--- bash -n: %s ---\n' "$script"
    if bash -n -- "$script"; then
        echo 'Bash syntax exit: 0'
    else
        printf 'Bash syntax exit: %s\n' "$?"
        status=1
    fi
done
printf '\nShell scripts checked: %s\nShell gate exit: %s\n' "${#scripts[@]}" "$status"
exit "$status"
