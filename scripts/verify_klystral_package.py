#!/usr/bin/env python3
"""Verify a Klystral portable stage or archive (0.3.x baseline through 1.0.0)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path, PurePosixPath
import re
import struct
import zipfile
from collections.abc import Callable

FLAVORS = {"GENERIC", "NVIDIA", "AMD"}
RUN_STATE_FILES = {".veyra-running.lock", ".klystral-running.lock"}
REQUIRED_ROOT = (
    "Klystral.exe",
    "portable-package.txt",
    "portable-update-trust.json",
    "current-version.txt",
    "KLYSTRAL-START-HERE.txt",
    "KLYSTRAL-BUILD-INFO.json",
    "KLYSTRAL-SBOM.spdx.json",
    "KLYSTRAL-LICENSE-AUDIT.txt",
)
REQUIRED_VERSIONED = (
    "Klystral.Player.exe",
    "Klystral.UpdateWorker.exe",
    "Klystral.FrameAnalyzer.exe",
    "libcrypto-3-x64.dll",
    "libssl-3-x64.dll",
    "licenses/remoteplay/openssl/copyright",
    "qml/Klystral/qmldir",
    "qml/QtCore/qmldir",
    "qml/QtCore/qtqmlcoreplugin.dll",
    "qml/QtQuick/Dialogs/qmldir",
    "qml/QtQuick/Dialogs/qtquickdialogsplugin.dll",
    "LICENSE",
    "THIRD_PARTY_NOTICES.md",
)
PE_FILES = ("Klystral.exe",)
PE_VERSIONED_FILES = (
    "Klystral.Player.exe",
    "Klystral.UpdateWorker.exe",
    "Klystral.FrameAnalyzer.exe",
    "libcrypto-3-x64.dll",
    "libssl-3-x64.dll",
)
VERSION_PATTERN = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+(?:-[A-Za-z0-9.-]+)?(?:\+[A-Za-z0-9.-]+)?\Z")
PUBLIC_KEY_PATTERN = re.compile(r"[0-9a-f]{64}\Z")


def required_entries(version: str) -> tuple[str, ...]:
    return REQUIRED_ROOT + tuple(f"versions/{version}/{rel}" for rel in REQUIRED_VERSIONED)


def is_windows_x64_pe(data: bytes) -> bool:
    if len(data) < 64 or data[:2] != b"MZ":
        return False
    pe_offset = struct.unpack_from("<I", data, 0x3C)[0]
    return (
        pe_offset + 6 <= len(data)
        and data[pe_offset:pe_offset + 4] == b"PE\0\0"
        and struct.unpack_from("<H", data, pe_offset + 4)[0] == 0x8664
    )


def validate_entries(
    files: set[str],
    read: Callable[[str], bytes],
    label: str,
) -> tuple[list[str], str | None, str | None, bool | None]:
    errors: list[str] = []
    version: str | None = None
    flavor: str | None = None
    audit_complete: bool | None = None

    for rel in REQUIRED_ROOT:
        if rel not in files:
            errors.append(f"{label} missing required file: {rel}")

    info: dict = {}
    try:
        info = json.loads(read("KLYSTRAL-BUILD-INFO.json").decode("utf-8-sig"))
        if not isinstance(info, dict):
            raise ValueError("build info must be a JSON object")
        version = info.get("version")
        flavor = info.get("packageFlavor")
    except (KeyError, OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        info = {}
        errors.append(f"{label} has invalid KLYSTRAL-BUILD-INFO.json: {exc}")

    if not isinstance(version, str) or not VERSION_PATTERN.fullmatch(version):
        errors.append(f"{label} build info must contain a safe semantic version")
        version = None
    if not isinstance(flavor, str) or flavor not in FLAVORS:
        errors.append(f"{label} build info must declare packageFlavor GENERIC, NVIDIA or AMD")
        flavor = None
    if info.get("product") != "Klystral":
        errors.append(f"{label} build info product must be Klystral")
    if info.get("architecture") != "windows-x64":
        errors.append(f"{label} build info architecture must be windows-x64")

    if version and flavor:
        for rel in required_entries(version):
            if rel not in files:
                errors.append(f"{label} missing required file: {rel}")

        expected_marker = f"KLYSTRAL_PORTABLE_V1\n{flavor}\n".encode("ascii")
        try:
            if read("portable-package.txt") != expected_marker:
                errors.append(f"{label} portable marker does not match {flavor}")
        except (KeyError, OSError):
            pass

        expected_state = f"{version}\n\n".encode("ascii")
        try:
            if read("current-version.txt") != expected_state:
                errors.append(f"{label} version state must contain {version} and a blank previous version")
        except (KeyError, OSError):
            pass

        version_root = f"versions/{version}/"
        module_path = version_root + "qml/Klystral/qmldir"
        if module_path in files:
            try:
                first_line = read(module_path).decode("utf-8-sig").splitlines()[0]
                if first_line != "module Klystral":
                    errors.append(f"{label} Klystral QML module descriptor has the wrong module name")
            except (OSError, UnicodeDecodeError, IndexError, KeyError):
                errors.append(f"{label} has an unreadable Klystral QML module descriptor")

        for rel in PE_FILES:
            if rel in files and not is_windows_x64_pe(read(rel)):
                errors.append(f"{label} is not a Windows x64 PE binary: {rel}")
        for rel in PE_VERSIONED_FILES:
            path = version_root + rel
            if path in files and not is_windows_x64_pe(read(path)):
                errors.append(f"{label} is not a Windows x64 PE binary: {path}")

        shader_prefix = version_root + "shaders/"
        if not any(name.startswith(shader_prefix) and name.endswith(".dxil") for name in files):
            errors.append(f"{label} contains no compiled DXIL shader files")
        for forbidden in ("dxcompiler.dll", "dxil.dll"):
            if version_root + forbidden in files:
                errors.append(f"{label} unexpectedly stages compiler runtime {forbidden}")

        runtime_prefixes = (version_root + "runtime/", version_root + "runtime_local/")
        forbidden_runtime_names = ("nvngx_", "nvvfx_", "nvcuda", "onnxruntime", "amfrt", "amd_fidelityfx")
        for name in files:
            lowered = name.casefold()
            in_runtime = any(lowered.startswith(prefix.casefold()) for prefix in runtime_prefixes)
            in_optional_root = lowered.startswith(("runtime/", "runtime_local/"))
            if (in_runtime or in_optional_root) and (
                lowered.endswith((".onnx", ".plan", ".engine"))
                or any(part in PurePosixPath(lowered).name for part in forbidden_runtime_names)
            ):
                errors.append(f"{label} includes a proprietary runtime or model payload: {name}")

    for name in files:
        if PurePosixPath(name).name.casefold() in RUN_STATE_FILES:
            errors.append(f"{label} contains a launcher run-state lock: {name}")
        if PurePosixPath(name).name.casefold() in {
            "veyra_qml_ui.exe",
            "veyra_update_worker.exe",
            "veyra_frame_analyzer.exe",
        }:
            errors.append(f"{label} exposes an upstream-branded executable name: {name}")

    try:
        trust = json.loads(read("portable-update-trust.json").decode("utf-8-sig"))
        public_key = trust.get("publicKey")
        if trust.get("testBuild") is not False:
            errors.append(f"{label} distributed package must not use a test updater build")
        if public_key != "" and (not isinstance(public_key, str) or not PUBLIC_KEY_PATTERN.fullmatch(public_key)):
            errors.append(f"{label} updater public key must be blank or 64 lowercase hexadecimal digits")
    except (KeyError, OSError, UnicodeDecodeError, json.JSONDecodeError, AttributeError) as exc:
        errors.append(f"{label} has invalid portable-update-trust.json: {exc}")

    try:
        sbom = json.loads(read("KLYSTRAL-SBOM.spdx.json").decode("utf-8-sig"))
        if sbom.get("spdxVersion") != "SPDX-2.3" or not sbom.get("files"):
            errors.append(f"{label} SBOM must be a populated SPDX-2.3 inventory")
        audit = read("KLYSTRAL-LICENSE-AUDIT.txt").decode("utf-8-sig")
        if "Status: INCOMPLETE" in audit:
            audit_complete = False
        elif "Status: COMPLETE" in audit:
            audit_complete = True
        else:
            errors.append(f"{label} license audit must explicitly state COMPLETE or INCOMPLETE")
    except (KeyError, OSError, UnicodeDecodeError, json.JSONDecodeError, AttributeError) as exc:
        errors.append(f"{label} SBOM or license audit is invalid: {exc}")

    return errors, version, flavor, audit_complete


def check_stage(root: Path) -> tuple[list[str], str | None, str | None, bool | None]:
    if not root.is_dir():
        return [f"stage directory missing: {root}"], None, None, None
    files = {path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file()}
    return validate_entries(files, lambda name: (root / Path(name)).read_bytes(), "stage")


def check_zip(path: Path) -> tuple[list[str], str | None, str | None, bool | None]:
    if not path.is_file():
        return [f"portable ZIP missing: {path}"], None, None, None
    try:
        with zipfile.ZipFile(path) as archive:
            names = [item.filename for item in archive.infolist()]
            lowered = [name.casefold() for name in names]
            errors: list[str] = []
            if len(lowered) != len(set(lowered)):
                errors.append("ZIP contains duplicate case-insensitive paths")
            for name in names:
                pure = PurePosixPath(name)
                if not name or pure.is_absolute() or ".." in pure.parts or "\\" in name or ":" in name or "\0" in name:
                    errors.append(f"unsafe ZIP path: {name}")
            files = {name for name in names if not name.endswith("/")}
            validate_errors, version, flavor, audit_complete = validate_entries(
                files, archive.read, "ZIP"
            )
            errors.extend(validate_errors)
            bad = archive.testzip()
            if bad:
                errors.append(f"ZIP CRC failure: {bad}")
            return errors, version, flavor, audit_complete
    except (OSError, zipfile.BadZipFile) as exc:
        return [f"cannot read ZIP: {exc}"], None, None, None


def report(label: str, version: str | None, flavor: str | None, audit_complete: bool | None) -> None:
    package = " ".join(part for part in (version, flavor) if part) or "portable package"
    print(f"PASS  {label} structure and native Windows payload ({package})")
    print(f"PASS  {label} marker, version state, QML modules, shaders and updater trust")
    print("PASS  ZIP paths, CRC, and no launcher locks or proprietary runtime payloads" if label == "ZIP" else
          f"PASS  {label} contains no launcher locks or proprietary runtime payloads")
    if audit_complete:
        print(f"PASS  {label} license audit is marked complete")
    else:
        print(f"REVIEW  {label} package license audit is explicitly incomplete")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", type=Path, help="extracted portable package folder")
    parser.add_argument("--zip", dest="zip_path", type=Path, help="portable package ZIP")
    args = parser.parse_args()
    if not args.stage and not args.zip_path:
        parser.error("provide --stage, --zip, or both")

    failures: list[str] = []
    if args.stage:
        errors, version, flavor, audit_complete = check_stage(args.stage.resolve())
        failures.extend(errors)
        if not errors:
            report("stage", version, flavor, audit_complete)
    if args.zip_path:
        errors, version, flavor, audit_complete = check_zip(args.zip_path.resolve())
        failures.extend(errors)
        if not errors:
            report("ZIP", version, flavor, audit_complete)

    if failures:
        for item in failures:
            print("FAIL  " + item)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
