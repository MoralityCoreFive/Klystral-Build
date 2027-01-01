#!/usr/bin/env python3
"""Add atomic, preset-linked local snapshots to the Quality Lab."""
from __future__ import annotations

import argparse
from pathlib import Path


HEADER = (Path(__file__).resolve().parent / "assets/quality-lab/QualitySnapshotStore.h").read_text(encoding="utf-8")
TESTS = (Path(__file__).resolve().parent / "assets/quality-lab/QualitySnapshotStoreTests.cpp").read_text(encoding="utf-8")

PATCHES = {
    "include/veyra/ui/QmlPlayerBridge.h#method": (
        "    Q_INVOKABLE bool saveQualityComparisonReport();",
        "    Q_INVOKABLE bool saveQualityComparisonReport();\n    Q_INVOKABLE bool saveQualityComparisonSnapshotBesidePreset();",
        "KLYSTRAL_PRESET_QUALITY_SNAPSHOT_METHOD",
    ),
    "src/ui/bridge/Playback.cpp#include": (
        '#include "veyra/ui/QualityDiagnostics.h"',
        '#include "veyra/ui/QualityDiagnostics.h"\n#include "veyra/ui/QualitySnapshotStore.h"',
        "KLYSTRAL_PRESET_QUALITY_SNAPSHOT_INCLUDE",
    ),
    "src/ui/bridge/Playback.cpp#save": (
        "// ---- network / server playback (#48) ------------------------------------------------",
        '''bool QmlPlayerBridge::saveQualityComparisonSnapshotBesidePreset() {
    if (!impl_->qualityComparison.value(QStringLiteral("ok")).toBool()) return false;
    const QString presetName = currentPresetName().trimmed();
    const auto& entries = impl_->facade.presets().entries();
    const bool knownPreset = std::any_of(entries.begin(), entries.end(), [&](const auto& entry) {
        return entry.kind == impl_->chain.mode && utf8Of(entry.name) == presetName;
    });
    if (!knownPreset) {
        emit notice(tr("Apply or select a saved preset before storing a Quality Lab snapshot."), true);
        return false;
    }
    if (!ui::QualitySnapshotStore::save(QString::fromStdWString(impl_->dataDir.wstring()), presetName,
                                        impl_->qualityComparison)) {
        emit notice(tr("Could not save the Quality Lab snapshot."), true);
        return false;
    }
    emit notice(tr("Quality Lab snapshot saved for %1.").arg(presetName), false);
    return true;
}

// ---- network / server playback (#48) ------------------------------------------------''',
        "KLYSTRAL_PRESET_QUALITY_SNAPSHOT_SAVE",
    ),
    "qml/Veyra/SettingsPage.qml#button": (
        '''                        VRow {
                            label: qsTr("Save local report")
                            hint: qsTr("Stores image names, SHA-256 hashes, capture metadata and metrics. It does not copy the images or include their full paths.")
                            VButton { enabled: veyra.qualityComparison.ok === true; text: qsTr("Save report…"); onClicked: veyra.saveQualityComparisonReport() }
                        }''',
        '''                        VRow {
                            label: qsTr("Save local report")
                            hint: qsTr("Stores image names, SHA-256 hashes, capture metadata and metrics. It does not copy the images or include their full paths.")
                            VButton { enabled: veyra.qualityComparison.ok === true; text: qsTr("Save report…"); onClicked: veyra.saveQualityComparisonReport() }
                        }
                        VRow {
                            label: qsTr("Save snapshot beside preset")
                            hint: qsTr("Links this comparison to the active saved preset in your local profile. No screenshots or full image paths are stored.")
                            VButton { enabled: veyra.qualityComparison.ok === true; text: qsTr("Save snapshot"); onClicked: veyra.saveQualityComparisonSnapshotBesidePreset() }
                        }''',
        "KLYSTRAL_PRESET_QUALITY_SNAPSHOT_UI",
    ),
    "CMakeLists.txt#target": (
        "  target_include_directories(veyra_source_color_metadata_tests PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/include)",
        "  target_include_directories(veyra_source_color_metadata_tests PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/include)\n  add_executable(veyra_quality_snapshot_store_tests tests/unit/QualitySnapshotStoreTests.cpp)\n  target_compile_features(veyra_quality_snapshot_store_tests PRIVATE cxx_std_20)\n  target_compile_options(veyra_quality_snapshot_store_tests PRIVATE /utf-8)\n  target_include_directories(veyra_quality_snapshot_store_tests PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/include)\n  target_link_libraries(veyra_quality_snapshot_store_tests PRIVATE Qt6::Core)",
        "KLYSTRAL_PRESET_QUALITY_SNAPSHOT_TEST_TARGET",
    ),
}


def apply(root: Path, check: bool) -> list[str]:
    errors: list[str] = []
    generated = {
        root / "include/veyra/ui/QualitySnapshotStore.h": HEADER,
        root / "tests/unit/QualitySnapshotStoreTests.cpp": TESTS,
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
        if marker == "KLYSTRAL_PRESET_QUALITY_SNAPSHOT_METHOD" and "saveQualityComparisonSnapshotBesidePreset()" in content:
            continue
        if marker == "KLYSTRAL_PRESET_QUALITY_SNAPSHOT_SAVE" and "QualitySnapshotStore::save(" in content:
            continue
        if old not in content:
            errors.append(f"cannot locate insertion anchor in {relative}: {marker}")
            continue
        if content.count(old) != 1:
            errors.append(f"insertion anchor in {relative} is not unique: {marker}")
            continue
        if check:
            errors.append(f"missing patch: {marker}")
            continue
        path.write_text(content.replace(old, new), encoding="utf-8", newline="")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.apply == args.check:
        parser.error("specify exactly one of --apply or --check")
    errors = apply(args.root.resolve(), args.check)
    for error in errors:
        print(error)
    if not errors:
        print("Klystral preset-linked Quality Lab snapshots: " + ("check passed" if args.check else "patches applied"))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
