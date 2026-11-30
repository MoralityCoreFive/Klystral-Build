#!/usr/bin/env python3
"""Check SPDX file inventory and SHA-256 coverage against a stage or ZIP."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import zipfile

SBOM_NAME = "KLYSTRAL-SBOM.spdx.json"
AUDIT_NAME = "KLYSTRAL-LICENSE-AUDIT.txt"
EXCLUDED = {SBOM_NAME}
RUN_STATE_FILES = {".veyra-running.lock", ".klystral-running.lock"}


def is_run_state_file(name: str) -> bool:
    return PurePosixPath(name.replace("\\", "/")).name.casefold() in RUN_STATE_FILES


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def sha1_file(path: Path) -> str:
    digest = hashlib.sha1()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def sha256_zip_entry(archive: zipfile.ZipFile, name: str) -> str:
    digest = hashlib.sha256()
    with archive.open(name) as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def sha1_zip_entry(archive: zipfile.ZipFile, name: str) -> str:
    digest = hashlib.sha1()
    with archive.open(name) as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def verify_package_code(doc: dict, file_hashes: list[str]) -> str | None:
    packages = doc.get("packages", [])
    if len(packages) != 1:
        return "SBOM must describe exactly one Klystral package"
    code = packages[0].get("packageVerificationCode", {})
    if code.get("packageVerificationCodeExcludedFiles") != ["./" + SBOM_NAME]:
        return "package verification code must exclude only the embedded SPDX document"
    expected = hashlib.sha1("".join(sorted(file_hashes)).encode("ascii")).hexdigest()
    if code.get("packageVerificationCodeValue") != expected:
        return "SPDX package verification code mismatch"
    return None


def parse_sbom(raw: bytes) -> tuple[dict, list[str]]:
    try:
        doc = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        return {}, [f"invalid SPDX JSON: {exc}"]
    errors = []
    if doc.get("spdxVersion") != "SPDX-2.3":
        errors.append("SBOM must be SPDX-2.3")
    if not str(doc.get("documentNamespace", "")).startswith("https://"):
        errors.append("SBOM documentNamespace must be a unique HTTPS URI")
    rows = doc.get("files")
    if not isinstance(rows, list) or not rows:
        errors.append("SBOM must contain file records")
        return doc, errors
    paths = set()
    for row in rows:
        name = row.get("fileName", "")
        path = PurePosixPath(name.removeprefix("./"))
        if not name.startswith("./") or path.is_absolute() or ".." in path.parts or "\\" in name:
            errors.append(f"unsafe SPDX file path: {name}")
        if name in paths:
            errors.append(f"duplicate SPDX path: {name}")
        paths.add(name)
        checksums = [item for item in row.get("checksums", []) if item.get("algorithm") == "SHA256"]
        if len(checksums) != 1 or len(checksums[0].get("checksumValue", "")) != 64:
            errors.append(f"missing SHA-256 checksum: {name}")
        if row.get("licenseConcluded") is None or row.get("licenseInfoInFiles") is None:
            errors.append(f"missing explicit license status: {name}")
    return doc, errors


def check_stage(stage: Path) -> list[str]:
    errors: list[str] = []
    sbom_path = stage / SBOM_NAME
    audit_path = stage / AUDIT_NAME
    if not sbom_path.is_file() or not audit_path.is_file():
        return ["stage is missing the SPDX SBOM or license audit report"]
    leaked = [p.relative_to(stage).as_posix() for p in stage.rglob("*") if p.is_file() and is_run_state_file(p.name)]
    if leaked:
        errors.extend(f"launcher run-state lock must not ship in package: {name}" for name in leaked)
    doc, parse_errors = parse_sbom(sbom_path.read_bytes())
    errors.extend(parse_errors)
    rows = {row.get("fileName", ""): row for row in doc.get("files", [])}
    actual = {"./" + p.relative_to(stage).as_posix() for p in stage.rglob("*") if p.is_file() and p.name not in EXCLUDED}
    if set(rows) != actual:
        errors.append(f"SBOM file set differs from stage (missing={len(actual - set(rows))}, extra={len(set(rows) - actual)})")
    for name in sorted(actual & set(rows)):
        checksum = next((item.get("checksumValue") for item in rows[name].get("checksums", []) if item.get("algorithm") == "SHA256"), None)
        if checksum != sha256_file(stage / Path(name.removeprefix("./"))):
            errors.append(f"SBOM hash mismatch: {name}")
    code_error = verify_package_code(doc, [sha1_file(stage / Path(name.removeprefix("./"))) for name in sorted(actual)])
    if code_error:
        errors.append(code_error)
    if "Status: INCOMPLETE" not in audit_path.read_text(encoding="utf-8-sig"):
        errors.append("license report must state audit status explicitly")
    return errors


def check_zip(path: Path) -> list[str]:
    errors: list[str] = []
    try:
        with zipfile.ZipFile(path) as archive:
            file_names = [name for name in archive.namelist() if not name.endswith("/")]
            leaked = [name for name in file_names if is_run_state_file(name)]
            if leaked:
                errors.extend(f"launcher run-state lock must not ship in package: {name}" for name in leaked)
            if len(file_names) != len(set(name.casefold() for name in file_names)):
                errors.append("ZIP contains duplicate case-insensitive file paths")
            names = set(file_names)
            for name in file_names:
                zip_path = PurePosixPath(name)
                if zip_path.is_absolute() or ".." in zip_path.parts or "\\" in name or ":" in name:
                    errors.append(f"unsafe ZIP path: {name}")
            if SBOM_NAME not in names or AUDIT_NAME not in names:
                return errors + ["ZIP is missing the SPDX SBOM or license audit report"]
            doc, parse_errors = parse_sbom(archive.read(SBOM_NAME))
            errors.extend(parse_errors)
            rows = {row.get("fileName", ""): row for row in doc.get("files", [])}
            actual = {"./" + name for name in names if name not in EXCLUDED}
            if set(rows) != actual:
                errors.append(f"SBOM file set differs from ZIP (missing={len(actual - set(rows))}, extra={len(set(rows) - actual)})")
            for name in sorted(actual & set(rows)):
                entry = name.removeprefix("./")
                checksum = next((item.get("checksumValue") for item in rows[name].get("checksums", []) if item.get("algorithm") == "SHA256"), None)
                if checksum != sha256_zip_entry(archive, entry):
                    errors.append(f"SBOM hash mismatch in ZIP: {entry}")
            code_error = verify_package_code(doc, [sha1_zip_entry(archive, name.removeprefix("./")) for name in sorted(actual)])
            if code_error:
                errors.append(code_error)
            if "Status: INCOMPLETE" not in archive.read(AUDIT_NAME).decode("utf-8-sig"):
                errors.append("ZIP license report must state audit status explicitly")
            bad = archive.testzip()
            if bad:
                errors.append(f"ZIP CRC failure: {bad}")
    except (OSError, zipfile.BadZipFile, KeyError) as exc:
        errors.append(f"cannot verify ZIP: {exc}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", type=Path)
    parser.add_argument("--zip", type=Path)
    args = parser.parse_args()
    if not args.stage and not args.zip:
        parser.error("supply --stage and/or --zip")
    errors = []
    if args.stage:
        errors.extend(check_stage(args.stage.resolve()))
    if args.zip:
        errors.extend(check_zip(args.zip.resolve()))
    if errors:
        for error in errors:
            print("FAIL  " + error)
        return 2
    print("PASS  SPDX-2.3 inventory and SHA-256 coverage")
    print("REVIEW  package license audit is explicitly incomplete")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
