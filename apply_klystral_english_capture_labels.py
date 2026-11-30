#!/usr/bin/env python3
"""Fix English translations for fragments split from joined runtime labels."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


CATALOG = Path("i18n/catalog.json")
FIXES = {
    ("src/source/CaptureCardSource.cpp", " · 范围候选（连接时验证）"): "Range candidate (verified on connection)",
    ("include/veyra/source/CaptureFormatSelection.h", " · 驱动默认"): "Driver default",
    ("include/veyra/source/CaptureFormatSelection.h", " · 当前播放器不支持"): "Unsupported by this player",
    ("src/ui/bridge/RemotePlay.cpp", " · 校准中"): "calibrating",
}


def catalog_at(root: Path) -> tuple[Path, dict]:
    path = root / CATALOG
    if not path.is_file():
        raise RuntimeError(f"Required source file missing: {CATALOG.as_posix()}")
    return path, json.loads(path.read_text(encoding="utf-8"))


def find_entry(catalog: dict, source_file: str, source_key: str) -> dict[str, str]:
    bare_key = source_key.removeprefix(" · ")
    matches = [row for row in catalog.get("entries", [])
               if row.get("src") == source_file and row.get("zh") in {source_key, bare_key}]
    if len(matches) != 1:
        raise RuntimeError(f"Expected one catalog entry for {source_file}: {source_key!r}; found {len(matches)}")
    return matches[0]


def apply(root: Path) -> None:
    path, catalog = catalog_at(root)
    # i18n::text splits joined labels on " · " and trims each segment before
    # lookup. Separators therefore belong to the joining UI, not the fragment.
    for (source_file, source_key), _english in FIXES.items():
        row = find_entry(catalog, source_file, source_key)
        row["zh"] = source_key.removeprefix(" · ")
        for locale, value in list(row.items()):
            if locale in {"src", "zh"} or not isinstance(value, str):
                continue
            row[locale] = value.removeprefix(" · ").removeprefix(" ")
    path.write_text(json.dumps(catalog, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def verify(root: Path) -> bool:
    _path, catalog = catalog_at(root)
    okay = True
    for (source_file, source_key), english in FIXES.items():
        try:
            row = find_entry(catalog, source_file, source_key)
        except RuntimeError as error:
            print(f"FAIL  {error}")
            okay = False
            continue
        checks = {
            "trimmed fragment matches the lookup key": row.get("zh") == source_key.removeprefix(" · "),
            "English text is correct": row.get("en") == english,
            "translated fragment leaves separator to the UI joiner": all(
                locale == "src" or not isinstance(value, str) or not value.startswith((" · ", " "))
                for locale, value in row.items()
            ),
        }
        for label, passed in checks.items():
            print(("PASS" if passed else "FAIL") + f"  {source_file}: {label}")
            okay = okay and passed
    return okay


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

