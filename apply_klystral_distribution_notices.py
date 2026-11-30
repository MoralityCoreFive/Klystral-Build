#!/usr/bin/env python3
"""Stage the vendor's pinned AMD FidelityFX MIT notice in the source/package."""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path


# Verbatim from GPUOpen-LibrariesAndSDKs/FidelityFX-SDK tag v1.1.4 LICENSE.txt.
EXPECTED_SHA256 = "82cf74fc23885107c7f69249ac3f1dac55898ff68320eb2c753984cae6b2d78a"
RELATIVE_PATH = Path("licenses/AMD_FIDELITYFX_LICENSE.txt")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--apply", action="store_true")
    action.add_argument("--check", action="store_true")
    args = parser.parse_args()

    kit_root = Path(__file__).resolve().parent
    asset = kit_root / "assets" / "licenses" / "AMD_FIDELITYFX_LICENSE.txt"
    destination = args.root.resolve() / RELATIVE_PATH
    # Git's Windows checkout may rewrite this text file to CRLF. Normalize to
    # the pinned upstream LF bytes so the package payload and SHA stay stable.
    source_bytes = asset.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    if sha256(source_bytes) != EXPECTED_SHA256:
        parser.error("bundled AMD FidelityFX notice hash does not match its reviewed copy")

    if args.apply:
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.exists() and destination.read_bytes() != source_bytes:
            parser.error(f"refusing to replace a different license notice: {destination}")
        if not destination.exists():
            destination.write_bytes(source_bytes)

    if not destination.is_file():
        parser.error(f"missing package license notice: {destination}")
    if sha256(destination.read_bytes()) != EXPECTED_SHA256:
        parser.error(f"package license notice hash mismatch: {destination}")

    print(("PASS  " if args.check else "APPLIED  ") + "pinned AMD FidelityFX license notice")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
