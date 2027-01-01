#!/usr/bin/env python3
"""Give the shipped QML module a Klystral-owned name and portable path."""
from __future__ import annotations

import argparse
import re
from pathlib import Path


TEXT_SUFFIXES = {
    ".bat", ".c", ".cc", ".cmake", ".cmd", ".cpp", ".h", ".hpp", ".in",
    ".js", ".json", ".md", ".properties", ".ps1", ".py", ".qml", ".qrc",
    ".qmldir", ".sh", ".txt", ".xml", ".yaml", ".yml", ".toml",
}
SKIP_DIRS = {".git", "build", "out", "runtime", "runtime_local", "third_party_local", "klystral-patches"}


def text_files(root: Path):
    for path in root.rglob("*"):
        if not path.is_file() or (path.suffix.lower() not in TEXT_SUFFIXES and path.name.lower() != "qmldir"):
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(root).parts):
            continue
        yield path


def apply(root: Path) -> None:
    old = root / "qml/Veyra"
    new = root / "qml/Klystral"
    if old.is_dir() and new.exists():
        raise RuntimeError("Both legacy and Klystral QML module directories exist")
    if old.is_dir():
        old.rename(new)
    if not new.is_dir():
        raise RuntimeError("The QML module directory is missing")

    for path in text_files(root):
        try:
            value = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        changed = value.replace("qml/Veyra", "qml/Klystral")
        changed = changed.replace("qml/veyra", "qml/klystral")
        changed = changed.replace("/Veyra/", "/Klystral/")
        changed = changed.replace("import Veyra", "import Klystral")
        changed = changed.replace("module Veyra", "module Klystral")
        changed = changed.replace("qml\\\\Veyra", "qml\\\\Klystral")
        changed = changed.replace("qml\\\\veyra", "qml\\\\klystral")
        changed = changed.replace('engine.loadFromModule("Veyra", "Main");',
                                  'engine.loadFromModule("Klystral", "Main");')
        if path.is_relative_to(new):
            changed = re.sub(r"\bVeyra\b", "Klystral", changed)
        if changed != value:
            path.write_text(changed, encoding="utf-8", newline="\n")


def check(root: Path) -> bool:
    module_dir = root / "qml/Klystral"
    main = root / "apps/veyra-qml/main.cpp"
    packager = root / "scripts/package-portable-update.py"
    qmldir = module_dir / "qmldir"
    required = (module_dir / "Main.qml", module_dir / "Theme.qml", main, packager, qmldir)
    if not all(path.is_file() for path in required):
        print("FAIL  Klystral QML module files are incomplete")
        return False

    main_text = main.read_text(encoding="utf-8")
    package_text = packager.read_text(encoding="utf-8")
    checks = {
        "QML module directory is Klystral": not (root / "qml/Veyra").exists(),
        "QML module declaration is Klystral": qmldir.read_text(encoding="utf-8").startswith("module Klystral\n"),
        "Player loads the Klystral QML module": 'engine.loadFromModule("Klystral", "Main");' in main_text,
        "Player search path uses the Klystral QML directory": 'QStringLiteral("/qml/Klystral")' in main_text,
        "Update package requires the Klystral QML entry point": 'qml/klystral/main.qml' in package_text.lower(),
    }
    qml_brand_clean = True
    for path in module_dir.rglob("*"):
        if path.is_file() and path.suffix.lower() in {".qml", ".js", ".md", ".txt"}:
            try:
                if re.search(r"\bVeyra\b", path.read_text(encoding="utf-8")):
                    qml_brand_clean = False
                    break
            except (UnicodeDecodeError, OSError):
                qml_brand_clean = False
                break
    checks["Shipped QML text has no upstream product label"] = qml_brand_clean
    ok = True
    for label, passed in checks.items():
        print(("PASS" if passed else "FAIL") + "  " + label)
        ok &= passed
    return ok


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()
    if not root.is_dir():
        parser.error("The selected source tree does not exist")
    if args.apply:
        apply(root)
    return 0 if check(root) else 2


if __name__ == "__main__":
    raise SystemExit(main())
