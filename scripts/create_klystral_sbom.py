#!/usr/bin/env python3
"""Create an SPDX 2.3 file inventory and an explicit license-audit report."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import uuid


SBOM_NAME = "KLYSTRAL-SBOM.spdx.json"
AUDIT_NAME = "KLYSTRAL-LICENSE-AUDIT.txt"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def sha1(path: Path) -> str:
    digest = hashlib.sha1()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def file_type(path: Path) -> list[str]:
    suffix = path.suffix.lower()
    if suffix in {".exe", ".dll", ".sys"}:
        return ["BINARY"]
    if suffix in {".png", ".ico", ".jpg", ".jpeg", ".svg"}:
        return ["IMAGE"]
    if suffix in {".json", ".txt", ".md", ".qml", ".xml", ".ini", ".cfg"}:
        return ["TEXT"]
    return ["OTHER"]


def create(stage: Path, version: str, flavor: str, commit: str, run_id: str) -> tuple[dict, str]:
    root = stage.resolve()
    if not root.is_dir():
        raise ValueError(f"stage directory missing: {root}")
    excluded = {SBOM_NAME}
    paths = sorted((p for p in root.rglob("*") if p.is_file() and p.name not in excluded),
                   key=lambda p: p.relative_to(root).as_posix().casefold())
    if not paths:
        raise ValueError("stage contains no files")

    files = []
    relationships = []
    known_license_files = []
    for path in paths:
        rel = "./" + path.relative_to(root).as_posix()
        spdx_id = "SPDXRef-File-" + hashlib.sha256(rel.encode("utf-8")).hexdigest()[:20]
        digest = sha256(path)
        files.append({
            "fileName": rel,
            "SPDXID": spdx_id,
            "fileTypes": file_type(path),
            "checksums": [{"algorithm": "SHA256", "checksumValue": digest}],
            "licenseConcluded": "NOASSERTION",
            "licenseInfoInFiles": ["NOASSERTION"],
            "copyrightText": "NOASSERTION",
            "comment": "Inventory is hash-complete. Per-file license conclusion has not been reviewed.",
        })
        relationships.append({"spdxElementId": "SPDXRef-Package-Klystral", "relationshipType": "CONTAINS", "relatedSpdxElement": spdx_id})
        if path.name.lower() in {"license", "copying", "copyright", "third_party_notices.md"} or "license" in path.name.lower():
            known_license_files.append(rel)

    now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    namespace = f"https://github.com/MoralityCoreFive/Klystral-Build/spdx/{version}/{run_id or 'local'}/{uuid.uuid4()}"
    package_name = f"Klystral Windows x64 {flavor} portable {version}"
    file_sha1s = sorted(sha1(path) for path in paths)
    verification_code = hashlib.sha1("".join(file_sha1s).encode("ascii")).hexdigest()
    package = {
        "name": package_name,
        "SPDXID": "SPDXRef-Package-Klystral",
        "versionInfo": version,
        "downloadLocation": "NOASSERTION",
        "filesAnalyzed": True,
        "packageVerificationCode": {
            "packageVerificationCodeValue": verification_code,
            "packageVerificationCodeExcludedFiles": ["./" + SBOM_NAME],
        },
        "licenseConcluded": "NOASSERTION",
        "licenseDeclared": "NOASSERTION",
        "copyrightText": "NOASSERTION",
        "primaryPackagePurpose": "APPLICATION",
        "packageFileName": ".",
        "comment": f"Package flavor {flavor}; source commit {commit or 'not recorded'}. See the companion license audit.",
    }
    doc = {
        "spdxVersion": "SPDX-2.3",
        "dataLicense": "CC0-1.0",
        "SPDXID": "SPDXRef-DOCUMENT",
        "name": package_name,
        "documentNamespace": namespace,
        "creationInfo": {"created": now, "creators": ["Tool: Klystral Package Inventory 1.0"]},
        "packages": [package],
        "files": files,
        "relationships": [{"spdxElementId": "SPDXRef-DOCUMENT", "relationshipType": "DESCRIBES", "relatedSpdxElement": "SPDXRef-Package-Klystral"}, *relationships],
    }
    unresolved = len(files) + (0 if any(path.name == AUDIT_NAME for path in paths) else 1)
    audit = "\n".join([
        f"Klystral {version} {flavor} — package license audit",
        "",
        "Status: INCOMPLETE — file inventory and SHA-256 coverage are complete; per-file license conclusions are not.",
        f"Files inventoried: {len(files)}",
        f"Files with unresolved per-file license conclusions: {unresolved}",
        f"Source commit: {commit or 'not recorded'}",
        "",
        "License and notice files included in the package:",
        *(f"  {name}" for name in known_license_files),
        "",
        "The SPDX file records every staged file and its SHA-256 hash. It uses NOASSERTION where the exact license of a shipped binary or resource has not been individually verified. This package does not include proprietary NVIDIA/AMD runtime DLLs or model weights. Do not treat this inventory as a completed redistribution-license review.",
        "",
    ])
    return doc, audit


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", type=Path, required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--flavor", default="GENERIC")
    parser.add_argument("--source-commit", default="")
    parser.add_argument("--run-id", default="")
    args = parser.parse_args()
    stage = args.stage.resolve()
    build_info_path = stage / "KLYSTRAL-BUILD-INFO.json"
    if build_info_path.is_file():
        info = json.loads(build_info_path.read_text(encoding="utf-8-sig"))
        info["sbom"] = {"format": "SPDX-2.3", "path": SBOM_NAME, "licenseAuditComplete": False}
        inventory_count = sum(1 for path in stage.rglob("*") if path.is_file() and path.name != SBOM_NAME)
        if not (stage / AUDIT_NAME).is_file():
            inventory_count += 1
        info["licenseAudit"] = {"status": "incomplete", "unresolvedFileLicenses": inventory_count}
        build_info_path.write_text(json.dumps(info, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    try:
        doc, audit = create(stage, args.version, args.flavor, args.source_commit, args.run_id)
        (stage / AUDIT_NAME).write_text(audit, encoding="utf-8")
        doc, audit = create(stage, args.version, args.flavor, args.source_commit, args.run_id)
        (stage / AUDIT_NAME).write_text(audit, encoding="utf-8")
        doc, audit = create(stage, args.version, args.flavor, args.source_commit, args.run_id)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    (stage / SBOM_NAME).write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (stage / AUDIT_NAME).write_text(audit, encoding="utf-8")
    print(f"PASS  SPDX-2.3 inventory: {len(doc['files'])} files")
    print("REVIEW  license audit incomplete; see " + AUDIT_NAME)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
