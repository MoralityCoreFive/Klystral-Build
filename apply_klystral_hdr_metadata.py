#!/usr/bin/env python3
"""Report declared/assumed source color metadata in Quality Lab captures."""
from __future__ import annotations

import argparse
from pathlib import Path


HEADER = (Path(__file__).resolve().parent / "assets/quality-lab/SourceColorMetadata.h").read_text(encoding="utf-8")
TESTS = (Path(__file__).resolve().parent / "assets/quality-lab/SourceColorMetadataTests.cpp").read_text(encoding="utf-8")

PATCHES = {
    "include/veyra/engine/EngineController.h#snapshot": (
        "    bool sourceHdr=false;",
        "    bool sourceHdr=false;\n    // Exact ingress signal tags, with assumed values kept distinct from declared ones.\n    std::wstring sourceColorMetadata;",
        "KLYSTRAL_SOURCE_COLOR_METADATA_SNAPSHOT",
    ),
    "src/engine/EngineController.cpp#include": (
        '#include "veyra/engine/EngineController.h"',
        '#include "veyra/engine/EngineController.h"\n#include "veyra/engine/SourceColorMetadata.h"',
        "KLYSTRAL_SOURCE_COLOR_METADATA_INCLUDE",
    ),
    "src/engine/EngineController.cpp#initial": (
        "                 snapshot_.sourceDisplayAspect=si.displayAspect;",
        "                 snapshot_.sourceDisplayAspect=si.displayAspect;\n                 snapshot_.sourceColorMetadata=sourceColorMetadata(si.color);",
        "KLYSTRAL_SOURCE_COLOR_METADATA_INITIAL",
    ),
    "src/engine/EngineController.cpp#color": (
        "    std::lock_guard lock(mutex_);snapshot_.sourceHdr=gd.hdrInput;",
        "    std::lock_guard lock(mutex_);snapshot_.sourceHdr=gd.hdrInput;\n    snapshot_.sourceColorMetadata=sourceColorMetadata(sourceColor);",
        "KLYSTRAL_SOURCE_COLOR_METADATA_GRAPH",
    ),
    "src/engine/EngineController.cpp#resize": (
        "std::lock_guard lock(mutex_);snapshot_.sourceWidth=width;snapshot_.sourceHeight=height;snapshot_.sourceHdr=gd.hdrInput;snapshot_.sourceMasteringPeakNits=resizeMastering;",
        "std::lock_guard lock(mutex_);snapshot_.sourceWidth=width;snapshot_.sourceHeight=height;snapshot_.sourceHdr=gd.hdrInput;snapshot_.sourceColorMetadata=sourceColorMetadata(resizeSourceColor);snapshot_.sourceMasteringPeakNits=resizeMastering;",
        "KLYSTRAL_SOURCE_COLOR_METADATA_RESIZE",
    ),
    "src/ui/PlayerUiFacade.cpp#compare": (
        "        a.sourceWidth == b.sourceWidth && a.sourceHeight == b.sourceHeight &&",
        "        a.sourceWidth == b.sourceWidth && a.sourceHeight == b.sourceHeight &&\n        a.sourceColorMetadata == b.sourceColorMetadata &&",
        "KLYSTRAL_SOURCE_COLOR_METADATA_COMPARE",
    ),
    "src/ui/bridge/Playback.cpp#capture": (
        '        {QStringLiteral("sourceHdrLabel"), uiText(impl_->snapshot.sourceHdrLabel)},',
        '        {QStringLiteral("sourceHdrLabel"), uiText(impl_->snapshot.sourceHdrLabel)},\n        {QStringLiteral("sourceColorMetadata"), QString::fromStdWString(impl_->snapshot.sourceColorMetadata)},',
        "KLYSTRAL_SOURCE_COLOR_METADATA_CAPTURE",
    ),
    "src/ui/bridge/Playback.cpp#match": (
        '        !same(QStringLiteral("sourceSession")) || !same(QStringLiteral("positionUs")) ||\n        !same(QStringLiteral("sourceHdr")) || !same(QStringLiteral("hdrOutputMode")) || !same(QStringLiteral("colorPath")))',
        '        !same(QStringLiteral("sourceSession")) || !same(QStringLiteral("positionUs")) ||\n        !same(QStringLiteral("sourceHdr")) || !same(QStringLiteral("hdrOutputMode")) || !same(QStringLiteral("colorPath")) ||\n        !same(QStringLiteral("sourceColorMetadata")))',
        "KLYSTRAL_SOURCE_COLOR_METADATA_PAIR_MATCH",
    ),
    "src/ui/bridge/Playback.cpp#report": (
        '        {QStringLiteral("sourceHdrLabel"), referenceMeta.value(QStringLiteral("sourceHdrLabel"))},',
        '        {QStringLiteral("sourceHdrLabel"), referenceMeta.value(QStringLiteral("sourceHdrLabel"))},\n        {QStringLiteral("sourceColorMetadata"), referenceMeta.value(QStringLiteral("sourceColorMetadata"))},',
        "KLYSTRAL_SOURCE_COLOR_METADATA_REPORT",
    ),
    "qml/Veyra/SettingsPage.qml#source": (
        '                        VRow {\n                            visible: veyra.qualityComparison.ok === true\n                            label: qsTr("Source and HDR")',
        '                        VRow {\n                            visible: veyra.qualityComparison.ok === true\n                            label: qsTr("Source signal")\n                            hint: (veyra.qualityComparison.colorPath || "") + " · " + (veyra.qualityComparison.sourceHdrLabel || qsTr("SDR"))\n                            Text { text: veyra.qualityComparison.sourceColorMetadata || qsTr("Source color metadata unavailable"); color: Theme.t1; font.family: Theme.fontMono; font.pixelSize: Theme.fsSmall; wrapMode: Text.Wrap }\n                        }\n                        VRow {\n                            visible: veyra.qualityComparison.ok === true\n                            label: qsTr("Source and HDR")',
        "KLYSTRAL_SOURCE_COLOR_METADATA_UI",
    ),
    "CMakeLists.txt#target": (
        "  target_link_libraries(veyra_quality_diagnostics_tests PRIVATE Qt6::Core Qt6::Gui)",
        "  target_link_libraries(veyra_quality_diagnostics_tests PRIVATE Qt6::Core Qt6::Gui)\n  add_executable(veyra_source_color_metadata_tests tests/unit/SourceColorMetadataTests.cpp)\n  target_compile_features(veyra_source_color_metadata_tests PRIVATE cxx_std_20)\n  target_compile_options(veyra_source_color_metadata_tests PRIVATE /utf-8)\n  target_include_directories(veyra_source_color_metadata_tests PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/include)",
        "KLYSTRAL_SOURCE_COLOR_METADATA_TEST_TARGET",
    ),
}


def apply(root: Path, check: bool) -> list[str]:
    errors: list[str] = []
    generated = {
        root / "include/veyra/engine/SourceColorMetadata.h": HEADER,
        root / "tests/unit/SourceColorMetadataTests.cpp": TESTS,
    }
    for path, content in generated.items():
        if path.is_file():
            if path.read_text(encoding="utf-8") != content:
                errors.append(f"generated file differs from patch: {path.relative_to(root)}")
        elif check:
            errors.append(f"missing generated file: {path.relative_to(root)}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8", newline="")

    for key, (old, new, marker) in PATCHES.items():
        relative, _, _ = key.partition("#")
        path = root / relative
        if not path.is_file():
            errors.append(f"missing source file: {relative}")
            continue
        content = path.read_text(encoding="utf-8")
        if new in content:
            continue
        if old not in content:
            errors.append(f"cannot locate insertion anchor in {relative}: {marker}")
            continue
        if content.count(old) != 1:
            errors.append(f"insertion anchor in {relative} is not unique: {marker}")
            continue
        content = content.replace(old, new, 1)
        if not check:
            path.write_text(content, encoding="utf-8", newline="")
        if new not in content:
            errors.append(f"patch output missing in {relative}: {marker}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--apply", action="store_true")
    action.add_argument("--check", action="store_true")
    args = parser.parse_args()
    errors = apply(args.root.resolve(), args.check)
    if errors:
        for error in errors:
            print("FAIL  " + error)
        return 2
    print("PASS  Klystral source color metadata reporting")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
