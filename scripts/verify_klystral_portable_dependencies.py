#!/usr/bin/env python3
"""Check the PE dependency closure of an extracted Klystral portable stage.

This intentionally uses only the Python standard library. It reads normal and
delay-load import names from every shipped PE, including Qt plugins, and checks
that non-Windows DLLs can be found through the portable loader search path.
Runtime LoadLibrary calls and the compatibility of user-supplied GPU runtimes
cannot be established by a static PE scan; the Windows launch and GPU tests are
separate release gates.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import struct


# DLLs supplied by supported Windows versions rather than by the portable ZIP.
# Keep this explicit: allowing anything in the build runner's System32 could
# hide a missing dependency on a user's clean Windows installation.
WINDOWS_DLLS = frozenset(
    {name + ".dll" for name in (
        "advapi32", "authz", "avrt", "bcrypt", "bcryptprimitives", "cabinet", "cfgmgr32",
        "combase", "comctl32", "comdlg32", "crypt32", "cryptbase", "cryptnet",
        "d2d1", "d3d11", "d3d12", "d3d9", "d3dcompiler_47", "dbghelp",
        "dcomp", "dinput8", "dnsapi", "dsound", "dwmapi", "dwrite", "dxgi", "dxva2",
        "gdi32", "gdi32full", "gdiplus", "hid", "imagehlp", "imm32", "iphlpapi", "kernel32",
        "kernelbase", "mf", "mfcore", "mfplat", "mfreadwrite", "mmdevapi", "mpr", "msi",
        "msvcrt", "ncrypt", "netapi32", "ntdll", "ole32", "oleaut32",
        "opengl32", "pdh", "powrprof", "propsys", "psapi", "rasapi32", "rpcrt4",
        "secur32", "setupapi", "shcore", "shell32", "shlwapi", "strmiids",
        "ucrtbase", "uiautomationcore", "urlmon", "user32", "userenv", "uxtheme", "version",
        "wevtapi", "windowscodecs", "winhttp", "wininet", "winmm", "wintrust", "ws2_32", "wtsapi32",
    )}
    | {"winspool.drv"}
)
API_SET_PREFIXES = ("api-ms-win-", "ext-ms-win-")
PE_SUFFIXES = {".dll", ".exe", ".drv", ".ocx"}
MACHINE_X86 = 0x014C
MACHINE_X64 = 0x8664


class PEError(ValueError):
    pass


@dataclass(frozen=True)
class PEInfo:
    machine: int
    imports: tuple[str, ...]
    delay_imports: tuple[str, ...]


def _u16(data: bytes, offset: int) -> int:
    if offset < 0 or offset + 2 > len(data):
        raise PEError("truncated 16-bit PE field")
    return struct.unpack_from("<H", data, offset)[0]


def _u32(data: bytes, offset: int) -> int:
    if offset < 0 or offset + 4 > len(data):
        raise PEError("truncated 32-bit PE field")
    return struct.unpack_from("<I", data, offset)[0]


def _u64(data: bytes, offset: int) -> int:
    if offset < 0 or offset + 8 > len(data):
        raise PEError("truncated 64-bit PE field")
    return struct.unpack_from("<Q", data, offset)[0]


def inspect_pe(data: bytes) -> PEInfo:
    if len(data) < 0x40 or data[:2] != b"MZ":
        raise PEError("not an MZ executable")
    pe = _u32(data, 0x3C)
    if pe + 24 > len(data) or data[pe:pe + 4] != b"PE\0\0":
        raise PEError("invalid PE signature")
    machine = _u16(data, pe + 4)
    section_count = _u16(data, pe + 6)
    optional_size = _u16(data, pe + 20)
    opt = pe + 24
    if optional_size < 96 or opt + optional_size > len(data):
        raise PEError("truncated optional header")
    magic = _u16(data, opt)
    if magic == 0x20B:
        directory_count_offset, directory_offset, image_base = 108, 112, _u64(data, opt + 24)
    elif magic == 0x10B:
        directory_count_offset, directory_offset, image_base = 92, 96, _u32(data, opt + 28)
    else:
        raise PEError(f"unsupported optional-header format 0x{magic:04x}")
    directory_count = _u32(data, opt + directory_count_offset)
    section_table = opt + optional_size
    if section_count == 0 or section_count > 96 or section_table + section_count * 40 > len(data):
        raise PEError("invalid section table")
    sections: list[tuple[int, int, int, int]] = []
    for index in range(section_count):
        base = section_table + index * 40
        virtual_size = _u32(data, base + 8)
        virtual_address = _u32(data, base + 12)
        raw_size = _u32(data, base + 16)
        raw_offset = _u32(data, base + 20)
        sections.append((virtual_address, max(virtual_size, raw_size), raw_offset, raw_size))
    header_size = _u32(data, opt + 60)

    def rva_offset(rva: int) -> int:
        if rva < header_size and rva < len(data):
            return rva
        for va, span, raw, raw_size in sections:
            if va <= rva < va + span:
                relative = rva - va
                if relative >= raw_size or raw + relative >= len(data):
                    raise PEError(f"RVA 0x{rva:x} has no file bytes")
                return raw + relative
        raise PEError(f"RVA 0x{rva:x} is outside file sections")

    def dll_name(name_rva: int) -> str:
        start = rva_offset(name_rva)
        end = data.find(b"\0", start, min(start + 261, len(data)))
        if end < 0 or end == start:
            raise PEError("unterminated or empty import name")
        try:
            name = data[start:end].decode("ascii")
        except UnicodeDecodeError as exc:
            raise PEError("non-ASCII import name") from exc
        if "/" in name or "\\" in name or ":" in name:
            raise PEError(f"import contains a path: {name}")
        return name.casefold()

    def directory(index: int) -> tuple[int, int]:
        if index >= directory_count or directory_offset + (index + 1) * 8 > optional_size:
            return (0, 0)
        return (_u32(data, opt + directory_offset + index * 8),
                _u32(data, opt + directory_offset + index * 8 + 4))

    imports: list[str] = []
    import_rva, import_size = directory(1)
    if import_rva and import_size:
        base = rva_offset(import_rva)
        for index in range(min(import_size // 20 + 1, 4096)):
            pos = base + index * 20
            if pos + 20 > len(data):
                raise PEError("truncated import descriptor")
            if data[pos:pos + 20] == bytes(20):
                break
            imports.append(dll_name(_u32(data, pos + 12)))
        else:
            raise PEError("unterminated import directory")

    delays: list[str] = []
    delay_rva, delay_size = directory(13)
    if delay_rva and delay_size:
        base = rva_offset(delay_rva)
        for index in range(min(delay_size // 32 + 1, 4096)):
            pos = base + index * 32
            if pos + 32 > len(data):
                raise PEError("truncated delay-import descriptor")
            if data[pos:pos + 32] == bytes(32):
                break
            attributes = _u32(data, pos)
            address = _u32(data, pos + 4)
            name_rva = address if attributes & 1 else address - image_base
            if name_rva < 0:
                raise PEError("delay-import name address precedes image base")
            delays.append(dll_name(name_rva))
        else:
            raise PEError("unterminated delay-import directory")

    return PEInfo(machine, tuple(imports), tuple(delays))


def is_windows_dependency(name: str) -> bool:
    return name in WINDOWS_DLLS or name.startswith(API_SET_PREFIXES)


def verify_stage(root: Path) -> dict:
    root = root.resolve()
    errors: list[str] = []
    warnings: list[str] = []
    try:
        version = (root / "current-version.txt").read_text(encoding="utf-8-sig").splitlines()[0].strip()
    except (OSError, IndexError):
        version = ""
    version_root = root / "versions" / version
    if not version or not version_root.is_dir() or not (root / "Klystral.exe").is_file():
        return {"status": "fail", "scannedPe": 0, "imports": 0, "delayImports": 0,
                "errors": ["not an extracted Klystral portable stage"], "warnings": []}
    files = [root / "Klystral.exe"] + [
        p for p in version_root.rglob("*") if p.is_file() and p.suffix.casefold() in PE_SUFFIXES
    ]
    # The root runtime_local folder is user-owned and may contain optional
    # proprietary DLLs whose dependency and hardware contracts are separate.
    if not (root / "runtime_local").is_dir():
        errors.append("runtime_local must live beside the launcher, outside versions")
    if not (root / "runtime_local" / "config" / "ngx-local.json").is_file():
        warnings.append("local NGX identity is missing; DLSS features may be unavailable")
    by_dir: dict[Path, dict[str, Path]] = {}

    def child(directory: Path, name: str) -> Path | None:
        if directory not in by_dir:
            by_dir[directory] = {p.name.casefold(): p for p in directory.iterdir() if p.is_file()} if directory.is_dir() else {}
        return by_dir[directory].get(name)

    info: dict[Path, PEInfo] = {}
    all_names: dict[str, list[Path]] = {}
    for path in files:
        all_names.setdefault(path.name.casefold(), []).append(path)
        try:
            info[path] = inspect_pe(path.read_bytes())
        except (OSError, PEError) as exc:
            errors.append(f"{path.relative_to(root)}: invalid PE: {exc}")
            continue
        machine = info[path].machine
        # The 32-bit virtual-camera COM component and the official Microsoft
        # x86 bootstrapper for the x64 VC redistributable are intentional.
        expected = (MACHINE_X86 if path.name.casefold() in
                    {"veyra-virtualcam32.dll", "vc_redist.x64.exe"} else MACHINE_X64)
        if machine != expected:
            errors.append(f"{path.relative_to(root)}: machine 0x{machine:04x}, expected 0x{expected:04x}")
    normal_count = delay_count = 0
    for path, pe in info.items():
        for kind, names in (("import", pe.imports), ("delay import", pe.delay_imports)):
            for name in names:
                if kind == "import":
                    normal_count += 1
                else:
                    delay_count += 1
                if is_windows_dependency(name):
                    continue
                # A loaded plugin searches its own folder, the executable's
                # version directory, then the package root for app DLLs.
                search = (path.parent, version_root, root)
                found = next((resolved for folder in search if (resolved := child(folder, name))), None)
                if found is None:
                    elsewhere = all_names.get(name, [])
                    hint = ("; found only at " + ", ".join(str(p.relative_to(root)) for p in elsewhere[:3])) if elsewhere else ""
                    errors.append(f"{path.relative_to(root)}: unresolved {kind} {name}{hint}")
                elif found in info and info[found].machine != pe.machine:
                    errors.append(f"{path.relative_to(root)}: {kind} {name} resolves to wrong-architecture {found.relative_to(root)}")
    warnings.append("Static PE scan cannot prove runtime LoadLibrary dependencies or GPU initialization; run the relocated-launch and hardware tests")
    return {"status": "pass" if not errors else "fail", "scannedPe": len(info),
            "imports": normal_count, "delayImports": delay_count,
            "errors": sorted(errors), "warnings": warnings}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", type=Path, required=True, help="extracted portable package root")
    parser.add_argument("--json", type=Path, help="optional report path")
    args = parser.parse_args()
    result = verify_stage(args.stage)
    print(f"Portable PE dependencies: {result['status'].upper()} | {result['scannedPe']} PE files, "
          f"{result['imports']} imports, {result['delayImports']} delay imports")
    for line in result["errors"]:
        print("ERROR: " + line)
    for line in result["warnings"]:
        print("NOTE: " + line)
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return 0 if result["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
