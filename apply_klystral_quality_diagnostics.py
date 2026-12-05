#!/usr/bin/env python3
"""Add deterministic screenshot artifact indicators to the Quality Lab."""
from __future__ import annotations

import argparse
from pathlib import Path


HEADER = (Path(__file__).resolve().parent / "assets/quality-lab/QualityDiagnostics.h").read_text(encoding="utf-8")

TESTS = (Path(__file__).resolve().parent / "assets/quality-lab/QualityDiagnosticsTests.cpp").read_text(encoding="utf-8")

PATCHES = {
    "src/ui/bridge/Playback.cpp#includes": (
        '#include <QSaveFile>',
        '#include <QSaveFile>\n#include "veyra/ui/QualityDiagnostics.h"',
        "KLYSTRAL_QUALITY_DIAGNOSTICS_INCLUDE",
    ),
    "src/ui/bridge/Playback.cpp#compute": (
        '    impl_->qualityComparison = {\n        {QStringLiteral("ok"), true},',
        '''    const auto referenceDiagnostics = ui::diagnoseQualityImage(reference);
    const auto processedDiagnostics = ui::diagnoseQualityImage(processed);
    impl_->qualityComparison = {
        {QStringLiteral("ok"), true},''',
        "KLYSTRAL_QUALITY_DIAGNOSTICS_COMPUTE",
    ),
    "src/ui/bridge/Playback.cpp#fields": (
        '        {QStringLiteral("ssimY8x8"), ssim},',
        '''        {QStringLiteral("ssimY8x8"), ssim},
        {QStringLiteral("sampledMeanDeltaE76"), sampledMeanDeltaE76(reference, processed)},
        {QStringLiteral("referenceNearBlackChannelPercent"), referenceDiagnostics.nearBlackChannelPercent},
        {QStringLiteral("processedNearBlackChannelPercent"), processedDiagnostics.nearBlackChannelPercent},
        {QStringLiteral("nearBlackChannelDeltaPct"), processedDiagnostics.nearBlackChannelPercent - referenceDiagnostics.nearBlackChannelPercent},
        {QStringLiteral("referenceNearWhiteChannelPercent"), referenceDiagnostics.nearWhiteChannelPercent},
        {QStringLiteral("processedNearWhiteChannelPercent"), processedDiagnostics.nearWhiteChannelPercent},
        {QStringLiteral("nearWhiteChannelDeltaPct"), processedDiagnostics.nearWhiteChannelPercent - referenceDiagnostics.nearWhiteChannelPercent},
        {QStringLiteral("referenceHighChromaPixelPercent"), referenceDiagnostics.highChromaPixelPercent},
        {QStringLiteral("processedHighChromaPixelPercent"), processedDiagnostics.highChromaPixelPercent},
        {QStringLiteral("highChromaPixelDeltaPct"), processedDiagnostics.highChromaPixelPercent - referenceDiagnostics.highChromaPixelPercent},
        {QStringLiteral("referenceEdgePixelPercent"), referenceDiagnostics.edgePixelPercent},
        {QStringLiteral("processedEdgePixelPercent"), processedDiagnostics.edgePixelPercent},
        {QStringLiteral("edgePixelDeltaPct"), processedDiagnostics.edgePixelPercent - referenceDiagnostics.edgePixelPercent},
        {QStringLiteral("referenceBandingCueWindowPercent"), referenceDiagnostics.bandingCueWindowPercent},
        {QStringLiteral("processedBandingCueWindowPercent"), processedDiagnostics.bandingCueWindowPercent},
        {QStringLiteral("bandingCueWindowDeltaPct"), processedDiagnostics.bandingCueWindowPercent - referenceDiagnostics.bandingCueWindowPercent},
        {QStringLiteral("referenceBandingEligibleWindowCount"), qulonglong(referenceDiagnostics.bandingEligibleWindowCount)},
        {QStringLiteral("processedBandingEligibleWindowCount"), qulonglong(processedDiagnostics.bandingEligibleWindowCount)},''',
        "KLYSTRAL_QUALITY_DIAGNOSTICS_FIELDS",
    ),
    "src/ui/bridge/Playback.cpp#method": (
        '        {QStringLiteral("method"), QStringLiteral("8-bit sRGB RGB PSNR; BT.709 luma SSIM with 8x8 windows; no scaling or cropping")}',
        '        {QStringLiteral("method"), QStringLiteral("8-bit sRGB RGB PSNR; BT.709 luma SSIM with 8x8 windows; no scaling or cropping")},\n'
        '        {QStringLiteral("diagnosticMethod"), QStringLiteral("per-channel near-black <=1 and near-white >=254; high chroma (max-min)/max >=0.9; Sobel BT.709 luma >=24 codes/pixel; banding cue: 8x8 windows, luma span 4..32 and >=70% adjacent transitions <=1 code")}',
        "KLYSTRAL_QUALITY_DIAGNOSTICS_METHOD",
    ),
    "qml/Veyra/SettingsPage.qml": (
        '''                        VRow {
                            visible: veyra.qualityComparison.ok === true
                            label: qsTr("Source and HDR")''',
        '''                        VRow {
                            visible: veyra.qualityComparison.ok === true
                            label: qsTr("Mean colour difference · ΔE76")
                            hint: qsTr("CIELAB D65, sampled on up to 256 × 256 points. Lower values indicate closer SDR colours.")
                            Text { text: Number(veyra.qualityComparison.sampledMeanDeltaE76).toFixed(3); color: Theme.t1 }
                        }
                        VRow {
                            visible: veyra.qualityComparison.ok === true
                            label: qsTr("Near-black clipping")
                            hint: qsTr("Reference: %1%. RGB channels at code value 0–1; change is in percentage points.").arg((veyra.qualityComparison.referenceNearBlackChannelPercent || 0).toFixed(2))
                            Text { text: qsTr("Out %1% · Δ %2 pp").arg((veyra.qualityComparison.processedNearBlackChannelPercent || 0).toFixed(2)).arg((veyra.qualityComparison.nearBlackChannelDeltaPct || 0).toFixed(2)); color: Theme.t1; font.family: Theme.fontMono; font.pixelSize: Theme.fsSmall }
                        }
                        VRow {
                            visible: veyra.qualityComparison.ok === true
                            label: qsTr("Near-white clipping")
                            hint: qsTr("Reference: %1%. RGB channels at code value 254–255; change is in percentage points.").arg((veyra.qualityComparison.referenceNearWhiteChannelPercent || 0).toFixed(2))
                            Text { text: qsTr("Out %1% · Δ %2 pp").arg((veyra.qualityComparison.processedNearWhiteChannelPercent || 0).toFixed(2)).arg((veyra.qualityComparison.nearWhiteChannelDeltaPct || 0).toFixed(2)); color: Theme.t1; font.family: Theme.fontMono; font.pixelSize: Theme.fsSmall }
                        }
                        VRow {
                            visible: veyra.qualityComparison.ok === true
                            label: qsTr("High-chroma pixels")
                            hint: qsTr("Reference: %1%. High chroma is (max RGB − min RGB) / max RGB ≥0.9; not a gamut warning.").arg((veyra.qualityComparison.referenceHighChromaPixelPercent || 0).toFixed(2))
                            Text { text: qsTr("Out %1% · Δ %2 pp").arg((veyra.qualityComparison.processedHighChromaPixelPercent || 0).toFixed(2)).arg((veyra.qualityComparison.highChromaPixelDeltaPct || 0).toFixed(2)); color: Theme.t1; font.family: Theme.fontMono; font.pixelSize: Theme.fsSmall }
                        }
                        VRow {
                            visible: veyra.qualityComparison.ok === true
                            label: qsTr("Edge density")
                            hint: qsTr("Reference: %1%. Sobel BT.709-luma gradient ≥24 codes/pixel; not an edge-quality score.").arg((veyra.qualityComparison.referenceEdgePixelPercent || 0).toFixed(2))
                            Text { text: qsTr("Out %1% · Δ %2 pp").arg((veyra.qualityComparison.processedEdgePixelPercent || 0).toFixed(2)).arg((veyra.qualityComparison.edgePixelDeltaPct || 0).toFixed(2)); color: Theme.t1; font.family: Theme.fontMono; font.pixelSize: Theme.fsSmall }
                        }
                        VRow {
                            visible: veyra.qualityComparison.ok === true
                            label: qsTr("Banding cue windows")
                            hint: qsTr("Reference: %1%. Heuristic 8×8 smooth-tone cue; natural gradients can also trigger it.").arg((veyra.qualityComparison.referenceBandingCueWindowPercent || 0).toFixed(2))
                            Text { text: qsTr("Out %1% · Δ %2 pp").arg((veyra.qualityComparison.processedBandingCueWindowPercent || 0).toFixed(2)).arg((veyra.qualityComparison.bandingCueWindowDeltaPct || 0).toFixed(2)); color: Theme.t1; font.family: Theme.fontMono; font.pixelSize: Theme.fsSmall }
                        }
                        VRow {
                            visible: veyra.qualityComparison.ok === true
                            label: qsTr("Source and HDR")''',
        "KLYSTRAL_QUALITY_DIAGNOSTICS_UI",
    ),
    "CMakeLists.txt#target": (
        '  set_target_properties(veyra_qml_bridge PROPERTIES AUTOMOC ON)',
        '''  set_target_properties(veyra_qml_bridge PROPERTIES AUTOMOC ON)
  add_executable(veyra_quality_diagnostics_tests tests/unit/QualityDiagnosticsTests.cpp)
  target_compile_features(veyra_quality_diagnostics_tests PRIVATE cxx_std_20)
  target_compile_options(veyra_quality_diagnostics_tests PRIVATE /utf-8)
  target_compile_definitions(veyra_quality_diagnostics_tests PRIVATE NOMINMAX WIN32_LEAN_AND_MEAN)
  target_include_directories(veyra_quality_diagnostics_tests PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/include)
  target_link_libraries(veyra_quality_diagnostics_tests PRIVATE Qt6::Core Qt6::Gui)''',
        "KLYSTRAL_QUALITY_DIAGNOSTICS_TEST_TARGET",
    ),
}


def apply(root: Path, check: bool) -> list[str]:
    errors: list[str] = []
    files = {
        root / "include/veyra/ui/QualityDiagnostics.h": HEADER,
        root / "tests/unit/QualityDiagnosticsTests.cpp": TESTS,
    }
    for path, content in files.items():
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
        text = path.read_text(encoding="utf-8")
        if new in text:
            continue
        if old not in text:
            errors.append(f"cannot locate insertion anchor in {relative}: {marker}")
            continue
        if text.count(old) != 1:
            errors.append(f"insertion anchor in {relative} is not unique: {marker}")
            continue
        text = text.replace(old, new, 1)
        if not check:
            path.write_text(text, encoding="utf-8", newline="")
        if new not in text:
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
    print("PASS  Klystral Quality Lab artifact diagnostics")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
