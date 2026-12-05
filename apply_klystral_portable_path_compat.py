#!/usr/bin/env python3
"""Keep the portable update path check compatible with current Python."""
from __future__ import annotations

import argparse
from pathlib import Path


MARKER = "KLYSTRAL_PORTABLE_PATH_PYTHON_COMPAT"
IMPORT = "from pathlib import Path, PureWindowsPath"
SAFE_PATH = '''def safe_path(name):
    return (
        0 < len(name) < 500
        and not re.search(r'[\\x00-\\x1f\\\\:\"*?<>|]', name)
        and all(part not in {"", ".", ".."} and not part.endswith((" ", "."))
                and not PureWindowsPath(part).is_reserved() for part in name.split("/"))
    )
'''
PATCHED_SAFE_PATH = '''# KLYSTRAL_PORTABLE_PATH_PYTHON_COMPAT
def windows_path_is_reserved(part):
    # Python 3.15 removed PureWindowsPath.is_reserved(); prefer its replacement.
    check = getattr(os.path, "isreserved", None)
    if check is not None:
        return check(part)
    legacy_check = getattr(PureWindowsPath(part), "is_reserved", None)
    return legacy_check() if legacy_check is not None else False


def safe_path(name):
    return (
        0 < len(name) < 500
        and not re.search(r'[\\x00-\\x1f\\\\:\"*?<>|]', name)
        and all(part not in {"", ".", ".."} and not part.endswith((" ", "."))
                and not windows_path_is_reserved(part) for part in name.split("/"))
    )
'''


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def write(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")


def apply(root: Path) -> None:
    path = root / "scripts/package-portable-update.py"
    source = read(path)
    if MARKER in source:
        return
    if source.count(IMPORT) != 1 or source.count(SAFE_PATH) != 1:
        raise RuntimeError("portable update path validation no longer matches the pinned upstream source")
    source = source.replace(IMPORT, "import os\n" + IMPORT, 1)
    source = source.replace(SAFE_PATH, PATCHED_SAFE_PATH, 1)
    write(path, source)


def verify(root: Path) -> bool:
    source = read(root / "scripts/package-portable-update.py")
    checks = {
        "portable path validation uses the current Windows reserved-name API": (
            MARKER in source
            and 'getattr(os.path, "isreserved", None)' in source
            and "and not windows_path_is_reserved(part)" in source
        ),
        "older Python retains a reserved-name fallback": (
            "getattr(PureWindowsPath(part), \"is_reserved\", None)" in source
        ),
    }
    for label, ok in checks.items():
        print(("PASS" if ok else "FAIL") + "  " + label)
    return all(checks.values())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()
    if not root.is_dir():
        parser.error("--root must point to a source tree")
    if args.apply:
        apply(root)
    return 0 if verify(root) else 2


if __name__ == "__main__":
    raise SystemExit(main())
