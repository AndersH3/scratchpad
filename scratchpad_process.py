# Shared checked execution of trusted Python developer and test modules.
"""Capture Python child-process results without a platform shell."""

import subprocess
import sys
from collections.abc import Callable
from operator import is_
from pathlib import Path
from typing import NamedTuple, TypedDict, cast

import scratchpad_contracts as deal

# Share the native timeout type without adding another subprocess import.
ProcessTimeout = subprocess.TimeoutExpired

# Only this application's configured tools and its isolated startup tests
# need a separate interpreter. This is not a general-purpose shell runner.
DEVELOPMENT_MODULES = frozenset({
    "pylint", "prospector", "basedpyright", "ruff", "flake8", "radon",
    "vulture", "bandit", "pyflakes", "tests.test_startup",
})


class ProcessResult(NamedTuple):
    """Exact executed argument vector, exit status and captured text."""

    argv: tuple[str, ...]
    returncode: int
    stdout: str
    stderr: str


class _InvocationSpec(TypedDict):
    """Arguments and observed child-process evidence."""

    module: str
    args: tuple[str, ...]
    cwd: Path
    env: dict[str, str] | None
    timeout: int | None
    result: ProcessResult


_INVOCATION_CHECKS: tuple[Callable[[_InvocationSpec], bool], ...] = (
    # Only named developer tools or the isolated startup module run.
    lambda _: isinstance(cast(object, _["module"]), str)
    and _["module"] in DEVELOPMENT_MODULES,
    # Arguments form an immutable vector, not shell command text.
    lambda _: isinstance(cast(object, _["args"]), tuple),
    # Each vector entry is a string argument.
    lambda _: all(isinstance(cast(object, arg), str) for arg in _["args"]),
    # Operating-system argument vectors cannot carry NUL characters.
    lambda _: all("\x00" not in arg for arg in _["args"]),
    # Explicit working directory is a concrete filesystem path.
    lambda _: isinstance(cast(object, _["cwd"]), Path),
    # Working directory must not depend on the caller's relative location.
    lambda _: _["cwd"].is_absolute(),
    # Environment overlay is an explicit mapping or inherited environment.
    lambda _: _["env"] is None or isinstance(cast(object, _["env"]), dict),
    # The environment keys must be text.
    lambda _: _["env"] is None or all(
        isinstance(cast(object, key), str) for key in _["env"]
    ),
    # The environment values must be text.
    lambda _: _["env"] is None or all(
        isinstance(cast(object, val), str) for val in _["env"].values()
    ),
    # No NUL byte may occur in an environment name.
    lambda _: _["env"] is None or all("\x00" not in k for k in _["env"]),
    # No NUL byte may occur in an environment value.
    lambda _: _["env"] is None or all(
        "\x00" not in v for v in _["env"].values()
    ),
    # An explicit timeout is a positive number of whole seconds.
    lambda _: _["timeout"] is None or (
        is_(type(_["timeout"]), int) and _["timeout"] > 0
    ),
    # Installed analyzers run in isolated Python; the local startup test
    # ignores Python environment variables but retains the project import path.
    lambda _: _["result"].argv == (
        sys.executable,
        "-E" if _["module"] == "tests.test_startup" else "-I",
        "-m", _["module"], *_["args"]
    ),
    # Return status is the native integer rather than a truth value.
    lambda _: is_(type(_["result"].returncode), int),
    # Capture standard output as text even on a failed child.
    lambda _: isinstance(cast(object, _["result"].stdout), str),
    # Capture standard error independently as text.
    lambda _: isinstance(cast(object, _["result"].stderr), str),
)


# Permit subprocess creation and captured I/O.
@deal.has("io", "global", "syscall")
# Record the actual child arguments without interpreting them as shell text.
@deal.ensure(_INVOCATION_CHECKS[12], message="exact executed argv")
# Propagate the native process status without Boolean coercion.
@deal.ensure(_INVOCATION_CHECKS[13], message="native integer status")
# Preserve captured diagnostic output as text.
@deal.ensure(_INVOCATION_CHECKS[14], message="captured standard output")
# Preserve captured error output as text.
@deal.ensure(_INVOCATION_CHECKS[15], message="captured standard error")
# Require a positive explicit timeout when requested.
@deal.pre(_INVOCATION_CHECKS[11], message="positive whole-second timeout")
# Reject NUL bytes in environment values.
@deal.pre(_INVOCATION_CHECKS[10], message="environment values contain no NUL")
# Reject NUL bytes in environment names.
@deal.pre(_INVOCATION_CHECKS[9], message="environment names contain no NUL")
# Require text environment values.
@deal.pre(_INVOCATION_CHECKS[8], message="environment values are text")
# Require text environment names.
@deal.pre(_INVOCATION_CHECKS[7], message="environment names are text")
# Permit an explicit environment or ordinary inheritance.
@deal.pre(_INVOCATION_CHECKS[6], message="environment mapping or inherited")
# Keep the invocation independent of the caller's relative directory.
@deal.pre(_INVOCATION_CHECKS[5], message="absolute working directory")
# Accept a filesystem path, not arbitrary working directory input.
@deal.pre(_INVOCATION_CHECKS[4], message="concrete working directory")
# Reject NUL characters before entering the operating system.
@deal.pre(_INVOCATION_CHECKS[3], message="arguments contain no NUL")
# Require text entries in the argument vector.
@deal.pre(_INVOCATION_CHECKS[2], message="arguments are text")
# Require an immutable argument tuple.
@deal.pre(_INVOCATION_CHECKS[1], message="immutable argument vector")
# Restrict execution to the application's trusted module roster.
@deal.pre(_INVOCATION_CHECKS[0], message="known development module")
# Invoke Python directly for both analyzer and isolated startup subprocesses.
def run_python_module(
    module: str, args: tuple[str, ...], cwd: Path,
    env: dict[str, str] | None = None, timeout: int | None = None,
) -> ProcessResult:
    """Launch one known module and retain its independent process results."""
    # Enforce the trusted roster even when runtime Deal checks are disabled.
    if module not in DEVELOPMENT_MODULES:
        raise ValueError("Unsupported development module")
    # Never resolve a relative executable via the child directory or PATH.
    # An embedded interpreter may provide an empty executable name.
    if not Path(sys.executable).is_absolute():
        raise OSError("Python executable must be an absolute path")
    # Do not allow a same-named module in the analyzed directory or
    # PYTHONPATH to shadow an installed analyzer. The isolated startup test
    # intentionally imports local project code, but ignores PYTHON* settings.
    isolation = "-E" if module == "tests.test_startup" else "-I"
    child = subprocess.run(
        [sys.executable, isolation, "-m", module, *args],
        cwd=cwd,
        env=env,
        timeout=timeout,
        capture_output=True,
        text=True,
        check=False,
        shell=False,
    )
    return ProcessResult(
        tuple(cast(list[str], child.args)),
        child.returncode, child.stdout, child.stderr,
    )
