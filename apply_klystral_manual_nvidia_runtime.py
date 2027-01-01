#!/usr/bin/env python3
"""Allow user-supplied NVIDIA NR runtime files in Klystral's portable runtime folder."""
from __future__ import annotations

import argparse
from pathlib import Path


MARKER = "KLYSTRAL_NR_ROOT_RUNTIME_FALLBACK"
PORTABLE_RUNTIME_MARKER = "KLYSTRAL_PORTABLE_NVIDIA_RUNTIME_ROOT"


def read(root: Path, relative: str) -> str:
    path = root / relative
    if not path.is_file():
        raise RuntimeError(f"Required source file missing: {relative}")
    return path.read_text(encoding="utf-8")


def write(root: Path, relative: str, content: str) -> None:
    (root / relative).write_text(content, encoding="utf-8", newline="\n")


HARDWARE_OLD = '''    add("nr3", H::NvidiaNr50, exists(nr / "nr-original/nvngx_dlssnr.dll"), QObject::tr("\u9700\u8981 NVIDIA RTX 50 / Blackwell"));'''
HARDWARE_NEW = '''    // KLYSTRAL_NR_ROOT_RUNTIME_FALLBACK: use a flat NVIDIA NR DLL as the
    // NVIDIA-original runtime. A side-by-side nr-original folder takes precedence.
    const bool nrOriginalFiles = exists(nr / "nr-original/nvngx_dlssnr.dll") || exists(nr / "nvngx_dlssnr.dll");
    add("nr3", H::NvidiaNr50, nrOriginalFiles, QObject::tr("\u9700\u8981 NVIDIA RTX 50 / Blackwell"));'''

GRAPH_OLD = '''    auto nrDirectory=std::filesystem::path(desc_.runtimeAbsPath);
    if(selectedNr==engine::NrRuntime::Ampere)nrDirectory/=L"nr-ampere";
    if(selectedNr==engine::NrRuntime::NvidiaOriginal)nrDirectory/=L"nr-original";'''
GRAPH_NEW = '''    auto nrDirectory=std::filesystem::path(desc_.runtimeAbsPath);
    if(selectedNr==engine::NrRuntime::Ampere)nrDirectory/=L"nr-ampere";
    if(selectedNr==engine::NrRuntime::NvidiaOriginal){
        const auto originalDirectory=nrDirectory/L"nr-original";
        std::error_code runtimeError;
        if(std::filesystem::is_regular_file(originalDirectory/L"nvngx_dlssnr.dll",runtimeError))nrDirectory=originalDirectory;
        // KLYSTRAL_NR_ROOT_RUNTIME_FALLBACK: otherwise load the user-supplied payload directly from
        // runtime_local\\nvidia, which is also the directory for its dependencies.
    }'''

RUNTIME_OLD = '''std::filesystem::path localRuntimeDirectory() {
    const auto root=applicationRoot();
    return std::filesystem::exists(root/"runtime")?root/"runtime"/"experimental":root/"runtime_local"/"nvidia";
}'''
RUNTIME_NEW = '''std::filesystem::path localRuntimeDirectory() {
    // KLYSTRAL_PORTABLE_NVIDIA_RUNTIME_ROOT: manual vendor runtimes live beside
    // runtime_local user data at the portable package root, not under versions\\<version>.
    const auto root=managedRoot().empty()?applicationRoot():managedRoot();
    return std::filesystem::exists(root/"runtime")?root/"runtime"/"experimental":root/"runtime_local"/"nvidia";
}'''


def apply(root: Path) -> None:
    hardware = read(root, "src/ui/bridge/Hardware.cpp")
    if MARKER not in hardware:
        if hardware.count(HARDWARE_OLD) != 1:
            raise RuntimeError("Hardware.cpp did not match the expected pinned NVIDIA NR capability check")
        hardware = hardware.replace(HARDWARE_OLD, HARDWARE_NEW, 1)
        write(root, "src/ui/bridge/Hardware.cpp", hardware)

    graph = read(root, "src/pipeline/EnhanceGraph.cpp")
    if MARKER not in graph:
        if graph.count(GRAPH_OLD) != 1:
            raise RuntimeError("EnhanceGraph.cpp did not match the expected pinned NR runtime selection")
        graph = graph.replace(GRAPH_OLD, GRAPH_NEW, 1)
        write(root, "src/pipeline/EnhanceGraph.cpp", graph)

    runtime_paths = read(root, "src/base/RuntimePaths.cpp")
    if PORTABLE_RUNTIME_MARKER not in runtime_paths:
        if runtime_paths.count(RUNTIME_OLD) != 1:
            raise RuntimeError("RuntimePaths.cpp did not match the expected portable runtime-directory resolver")
        runtime_paths = runtime_paths.replace(RUNTIME_OLD, RUNTIME_NEW, 1)
        write(root, "src/base/RuntimePaths.cpp", runtime_paths)


def verify(root: Path) -> bool:
    hardware = read(root, "src/ui/bridge/Hardware.cpp")
    graph = read(root, "src/pipeline/EnhanceGraph.cpp")
    runtime_paths = read(root, "src/base/RuntimePaths.cpp")
    checks = {
        "flat NVIDIA-original NR DLL is detected": MARKER in hardware and 'exists(nr / "nvngx_dlssnr.dll")' in hardware,
        "mode-specific NR folder still has priority": 'const auto originalDirectory=nrDirectory/L"nr-original";' in graph and 'is_regular_file(originalDirectory/L"nvngx_dlssnr.dll",runtimeError)' in graph,
        "flat NVIDIA-original NR DLL is loaded from the shared folder": MARKER in graph and 'originalDirectory/L"nvngx_dlssnr.dll"' in graph,
        "Ampere NR keeps its dedicated runtime folder": 'if(selectedNr==engine::NrRuntime::Ampere)nrDirectory/=L"nr-ampere";' in graph,
        "portable runtime folder resolves from package root": PORTABLE_RUNTIME_MARKER in runtime_paths and 'managedRoot().empty()?applicationRoot():managedRoot()' in runtime_paths,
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

