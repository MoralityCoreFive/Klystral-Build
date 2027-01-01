#!/usr/bin/env python3
"""Protect standard-library max calls from the Windows max macro."""
from __future__ import annotations

import argparse
from pathlib import Path


PATCHES = (
    (
        "std::max(p - 3424.0 / 4096.0, 0.0)",
        "(std::max)(p - 3424.0 / 4096.0, 0.0)",
        "KLYSTRAL_WINDOWS_MAX_MACRO_PQ_NUMERATOR",
    ),
    (
        "std::max(2413.0 / 128.0 - 2392.0 / 128.0 * p, 1e-6)",
        "(std::max)(2413.0 / 128.0 - 2392.0 / 128.0 * p, 1e-6)",
        "KLYSTRAL_WINDOWS_MAX_MACRO_PQ_DENOMINATOR",
    ),
    (
        "std::max(value / centre, 1e-3)",
        "(std::max)(value / centre, 1e-3)",
        "KLYSTRAL_WINDOWS_MAX_MACRO_LOG_RATIO",
    ),
)


def apply(root: Path, check: bool) -> list[str]:
    relative = "include/veyra/pipeline/DoviCm4.h"
    path = root / relative
    if not path.is_file():
        return [f"missing source file: {relative}"]

    content = path.read_text(encoding="utf-8")
    errors: list[str] = []
    for old, new, marker in PATCHES:
        if content.count(new) == 1 and old not in content:
            continue
        if check:
            errors.append(f"Windows max-macro protection is missing: {marker}")
            continue
        if content.count(old) != 1:
            errors.append(f"expected one unpatched Windows max-macro anchor: {marker}")
            continue
        content = content.replace(old, new, 1)

    if not errors and not check:
        path.write_text(content, encoding="utf-8", newline="")

    for old, new, marker in PATCHES:
        if content.count(new) != 1 or old in content:
            errors.append(f"Windows max-macro protection missing or duplicated: {marker}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--apply", action="store_true")
    action.add_argument("--check", action="store_true")
    args = parser.parse_args()
    errors = apply(args.root.resolve(), args.check)
    if errors:
        for error in errors:
            print("FAIL  " + error)
        return 2
    print("PASS  Windows max-macro-safe Dolby Vision math")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
