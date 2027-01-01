#!/usr/bin/env python3
"""Apply Klystral 0.3.0 generic portable-package support to a Klystral 0.2.0 tree.

This adds a baseline package flavor for source-built builds that intentionally omit
proprietary NVIDIA/AMD runtime DLLs. It does not enable or claim those runtimes.
"""
from __future__ import annotations
import argparse
from pathlib import Path

V02 = "project(klystral VERSION 0.2.0 LANGUAGES C CXX)"
V03 = "project(klystral VERSION 0.3.0 LANGUAGES C CXX)"
MARKER = "KLYSTRAL_GENERIC_PORTABLE_030"
VERSION_CHECK_CONTRACT = r"project\(klystral VERSION [0-9]+\.[0-9]+\.[0-9]+ LANGUAGES C CXX\)"


def read(root: Path, rel: str) -> str:
    p = root / rel
    if not p.is_file():
        raise RuntimeError(f"Required file missing: {rel}")
    return p.read_text(encoding="utf-8")


def write(root: Path, rel: str, value: str) -> None:
    (root / rel).write_text(value, encoding="utf-8", newline="\n")


def verify(root: Path) -> bool:
    cmake = read(root, "CMakeLists.txt")
    layout = read(root, "include/veyra/base/PortableLayout.h")
    checker = read(root, "scripts/klystral-rebrand-check.py")
    checks = {
        "Klystral 0.3.0 project identity": V03 in cmake,
        "in-tree version checker accepts release versions": VERSION_CHECK_CONTRACT in checker,
        "generic portable marker accepted": 'marker == "KLYSTRAL_PORTABLE_V1\\nGENERIC\\n"' in layout,
        "NVIDIA portable marker retained": 'marker == "KLYSTRAL_PORTABLE_V1\\nNVIDIA\\n"' in layout,
        "AMD portable marker retained": 'marker == "KLYSTRAL_PORTABLE_V1\\nAMD\\n"' in layout,
        "updater remains separate from baseline package": 'KLYSTRAL_RELEASE_REPOSITORY' in cmake,
        "upgrade note present": (root / "docs/KLYSTRAL_0.3.0_PORTABLE_BASE.md").is_file(),
    }
    for label, ok in checks.items():
        print(("PASS" if ok else "FAIL") + "  " + label)
    return all(checks.values())


def apply(root: Path) -> None:
    cmake = read(root, "CMakeLists.txt")
    if V03 in cmake:
        raise RuntimeError("Klystral 0.3.0 already appears to be applied")
    if V02 not in cmake:
        raise RuntimeError("Expected Klystral 0.2.0 source; refusing to patch an unknown tree")
    layout = read(root, "include/veyra/base/PortableLayout.h")
    if MARKER in layout or "KLYSTRAL_PORTABLE_V1\\nGENERIC\\n" in layout:
        raise RuntimeError("Generic portable support already appears to be applied")

    layout_anchor = '    if (marker == "KLYSTRAL_PORTABLE_V1\\nAMD\\n") return "AMD";\n'
    if layout.count(layout_anchor) != 1:
        raise RuntimeError("Could not locate the exact Klystral portable marker anchor")
    layout = layout.replace(
        layout_anchor,
        layout_anchor +
        '    if (marker == "KLYSTRAL_PORTABLE_V1\\nGENERIC\\n") return "GENERIC"; // KLYSTRAL_GENERIC_PORTABLE_030\n',
        1,
    )
    write(root, "include/veyra/base/PortableLayout.h", layout)
    write(root, "CMakeLists.txt", cmake.replace(V02, V03, 1))

    checker = read(root, "scripts/klystral-rebrand-check.py")
    if VERSION_CHECK_CONTRACT not in checker:
        raise RuntimeError("The in-tree Klystral version checker must accept three-part release versions")

    write(root, "docs/KLYSTRAL_0.3.0_PORTABLE_BASE.md", """# Klystral 0.3.0 — generic portable baseline\n\nKlystral 0.3.0 adds a `GENERIC` portable package flavor. It is intended for a clean source build that contains the open-source application, Qt deployment, FFmpeg build, shaders, and redistributable components, but deliberately omits proprietary GPU runtime DLLs and model weights.\n\nThe launcher accepts `KLYSTRAL_PORTABLE_V1\\nGENERIC\\n` alongside the existing NVIDIA and AMD flavor markers. The update channel remains disabled until Klystral has its own release repository and Ed25519 signing key. The generic package therefore does not attempt to self-update.\n\nThis is a packaging/bootstrap improvement, not a claim that the generic package includes DLSS, XeSS, FSR, RIFE, ANR, or vendor-specific inference runtimes. Availability depends on the files and licences in the exact package.\n""")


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
