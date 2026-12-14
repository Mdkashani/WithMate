"""Detect fatal Android crashes belonging to one target application only."""
from __future__ import annotations

import re


def has_app_crash(log: str, package: str) -> bool:
    """Return True only when a Java or native fatal record names package."""
    escaped = re.escape(package)

    # AndroidRuntime exceptions identify the owning process on a nearby
    # Process: <package>, PID: ... line. Scope matching to that exception block.
    java_blocks = re.finditer(
        r"FATAL EXCEPTION[^\n]*(?:\n(?![^\n]*FATAL EXCEPTION)[^\n]*){0,16}",
        log,
    )
    process_line = re.compile(rf"\bProcess:\s*{escaped}(?:\s*,|\s|$)")
    if any(process_line.search(match.group(0)) for match in java_blocks):
        return True

    # Native tombstones include the process name in parentheses after pid.
    native_crash = re.compile(
        rf"Fatal signal[^\n]*\bpid\s+\d+\s+\({escaped}\)"
    )
    return native_crash.search(log) is not None


if __name__ == "__main__":
    import argparse
    from pathlib import Path

    parser = argparse.ArgumentParser(description="Fail only when the target Android app crashed.")
    parser.add_argument("logcat", help="Path to captured logcat text")
    parser.add_argument("package", help="Application package name")
    args = parser.parse_args()
    contents = Path(args.logcat).read_text(encoding="utf-8", errors="replace")
    if has_app_crash(contents, args.package):
        print(f"::error::Fatal crash detected for {args.package}")
        raise SystemExit(1)
    print(f"No fatal crash detected for {args.package}; unrelated system crashes ignored.")
