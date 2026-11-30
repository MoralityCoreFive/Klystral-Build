#!/usr/bin/env python3
"""Verify the Klystral 0.3.0 generic portable staging folder and ZIP."""
from __future__ import annotations
import argparse
import json
from pathlib import Path, PurePosixPath
import zipfile

VERSION = "0.3.0"
MARKER = b"KLYSTRAL_PORTABLE_V1\nGENERIC\n"
STATE = b"0.3.0\n\n"
REQUIRED = (
    "Klystral.exe",
    "portable-package.txt",
    "portable-update-trust.json",
    "current-version.txt",
    f"versions/{VERSION}/veyra_qml_ui.exe",
    f"versions/{VERSION}/veyra_update_worker.exe",
    f"versions/{VERSION}/veyra_frame_analyzer.exe",
    f"versions/{VERSION}/libcrypto-3-x64.dll",
    f"versions/{VERSION}/libssl-3-x64.dll",
    f"versions/{VERSION}/licenses/remoteplay/openssl/copyright",
    f"versions/{VERSION}/qml/Veyra/qmldir",
    f"versions/{VERSION}/qml/QtCore/qmldir",
    f"versions/{VERSION}/qml/QtCore/qtqmlcoreplugin.dll",
    f"versions/{VERSION}/qml/QtQuick/Dialogs/qmldir",
    f"versions/{VERSION}/qml/QtQuick/Dialogs/qtquickdialogsplugin.dll",
    f"versions/{VERSION}/LICENSE",
    f"versions/{VERSION}/THIRD_PARTY_NOTICES.md",
    "KLYSTRAL-START-HERE.txt",
    "KLYSTRAL-BUILD-INFO.json",
    "KLYSTRAL-SBOM.spdx.json",
    "KLYSTRAL-LICENSE-AUDIT.txt",
)


def check_stage(root: Path) -> list[str]:
    errors: list[str] = []
    if not root.is_dir():
        return [f"stage directory missing: {root}"]
    marker = root / "portable-package.txt"
    state = root / "current-version.txt"
    if not marker.is_file() or marker.read_bytes() != MARKER:
        errors.append("portable-package.txt must contain KLYSTRAL_PORTABLE_V1 / GENERIC")
    if not state.is_file() or state.read_bytes() != STATE:
        errors.append("current-version.txt must contain 0.3.0 followed by a blank previous-version line")
    for rel in REQUIRED:
        path = root / Path(rel)
        if not path.is_file():
            errors.append(f"required file missing: {rel}")
    module_qmldir = root / "versions" / VERSION / "qml" / "Veyra" / "qmldir"
    if module_qmldir.is_file() and not module_qmldir.read_text(encoding="utf-8-sig").startswith("module Veyra\n"):
        errors.append("the inherited QML import directory must declare module Veyra")
    for rel in ("Klystral.exe", f"versions/{VERSION}/veyra_qml_ui.exe", f"versions/{VERSION}/veyra_update_worker.exe", f"versions/{VERSION}/veyra_frame_analyzer.exe", f"versions/{VERSION}/libcrypto-3-x64.dll", f"versions/{VERSION}/libssl-3-x64.dll"):
        path = root / Path(rel)
        if path.is_file() and path.read_bytes()[:2] != b"MZ":
            errors.append(f"not a Windows PE binary: {rel}")
    trust_path = root / "portable-update-trust.json"
    if trust_path.is_file():
        try:
            trust = json.loads(trust_path.read_text(encoding="utf-8-sig"))
            if trust.get("publicKey") != "" or trust.get("testBuild") is not False:
                errors.append("baseline updater trust must be blank-key and non-test")
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"invalid portable-update-trust.json: {exc}")
    shader_root = root / "versions" / VERSION / "shaders"
    shaders = list(shader_root.rglob("*.dxil")) if shader_root.is_dir() else []
    if not shaders:
        errors.append("no compiled DXIL shader files were staged")
    for forbidden in ("dxcompiler.dll", "dxil.dll"):
        if (root / "versions" / VERSION / forbidden).exists():
            errors.append(f"unexpected compiler runtime staged: {forbidden}")
    if (root / "versions" / VERSION / "runtime").exists():
        errors.append("proprietary runtime folder must not be bundled in the generic build")
    try:
        sbom = json.loads((root / "KLYSTRAL-SBOM.spdx.json").read_text(encoding="utf-8-sig"))
        if sbom.get("spdxVersion") != "SPDX-2.3" or not sbom.get("files"):
            errors.append("KLYSTRAL-SBOM.spdx.json must be a populated SPDX-2.3 inventory")
        audit = (root / "KLYSTRAL-LICENSE-AUDIT.txt").read_text(encoding="utf-8-sig")
        if "Status: INCOMPLETE" not in audit:
            errors.append("package license audit must state its completion status")
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"invalid package SBOM or license audit: {exc}")
    return errors


def check_zip(path: Path) -> list[str]:
    errors: list[str] = []
    if not path.is_file():
        return [f"portable ZIP missing: {path}"]
    try:
        with zipfile.ZipFile(path) as archive:
            names = [x.filename for x in archive.infolist()]
            lowered = [x.casefold() for x in names]
            if len(lowered) != len(set(lowered)):
                errors.append("ZIP contains duplicate case-insensitive paths")
            for name in names:
                p = PurePosixPath(name)
                if p.is_absolute() or ".." in p.parts or "\\" in name:
                    errors.append(f"unsafe ZIP path: {name}")
            files = set(names)
            for rel in REQUIRED:
                if rel not in files:
                    errors.append(f"ZIP missing required entry: {rel}")
            try:
                module_lines = archive.read(f"versions/{VERSION}/qml/Veyra/qmldir").decode("utf-8-sig").splitlines()
                if not module_lines or module_lines[0] != "module Veyra":
                    errors.append("ZIP QML import directory does not declare module Veyra")
            except KeyError:
                pass
            for rel in ("Klystral.exe", f"versions/{VERSION}/veyra_qml_ui.exe",
                        f"versions/{VERSION}/veyra_update_worker.exe",
                        f"versions/{VERSION}/veyra_frame_analyzer.exe",
                        f"versions/{VERSION}/libcrypto-3-x64.dll",
                        f"versions/{VERSION}/libssl-3-x64.dll"):
                if rel in files and archive.read(rel)[:2] != b"MZ":
                    errors.append(f"ZIP entry is not a Windows PE binary: {rel}")
            if not any(name.startswith(f"versions/{VERSION}/shaders/") and name.endswith(".dxil") for name in names):
                errors.append("ZIP contains no compiled DXIL shader files")
            if any(name.startswith(f"versions/{VERSION}/runtime/") for name in names):
                errors.append("ZIP contains a proprietary runtime folder in the generic build")
            try:
                trust = json.loads(archive.read("portable-update-trust.json"))
                if trust.get("publicKey") != "" or trust.get("testBuild") is not False:
                    errors.append("ZIP updater trust must be blank-key and non-test")
            except (KeyError, json.JSONDecodeError, UnicodeDecodeError) as exc:
                errors.append(f"ZIP portable update trust is invalid: {exc}")
            try:
                if archive.read("portable-package.txt") != MARKER:
                    errors.append("ZIP portable marker does not match generic baseline")
                if archive.read("current-version.txt") != STATE:
                    errors.append("ZIP version state is invalid")
            except KeyError:
                pass
            try:
                sbom = json.loads(archive.read("KLYSTRAL-SBOM.spdx.json"))
                if sbom.get("spdxVersion") != "SPDX-2.3" or not sbom.get("files"):
                    errors.append("ZIP SBOM must be a populated SPDX-2.3 inventory")
                if "Status: INCOMPLETE" not in archive.read("KLYSTRAL-LICENSE-AUDIT.txt").decode("utf-8-sig"):
                    errors.append("ZIP license audit must state its completion status")
            except (KeyError, json.JSONDecodeError, UnicodeDecodeError) as exc:
                errors.append(f"ZIP SPDX inventory or license audit is invalid: {exc}")
            bad = archive.testzip()
            if bad:
                errors.append(f"ZIP CRC failure: {bad}")
    except (OSError, zipfile.BadZipFile) as exc:
        errors.append(f"cannot read ZIP: {exc}")
    return errors


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", type=Path, required=True)
    ap.add_argument("--zip", dest="zip_path", type=Path)
    args = ap.parse_args()
    errors = check_stage(args.stage.resolve())
    if args.zip_path:
        errors.extend(check_zip(args.zip_path.resolve()))
    if errors:
        for item in errors:
            print("FAIL  " + item)
        return 2
    print("PASS  Klystral portable package structure")
    print("PASS  generic package marker and version state")
    print("PASS  PE executables, Qt/QML modules, shaders and licences")
    print("PASS  SPDX SBOM included; license audit status disclosed")
    if args.zip_path:
        print("PASS  ZIP paths, CRC and required entries")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
