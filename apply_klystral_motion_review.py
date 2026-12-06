#!/usr/bin/env python3
"""Record explicit human review notes for motion artifacts in Quality Lab."""
from __future__ import annotations

import argparse
from pathlib import Path


PATCHES = {
    "include/veyra/ui/QmlPlayerBridge.h": [
        (
            "    Q_PROPERTY(QVariantMap qualityComparison READ qualityComparison NOTIFY qualityComparisonChanged)",
            "    Q_PROPERTY(QVariantMap qualityComparison READ qualityComparison NOTIFY qualityComparisonChanged)\n"
            "    Q_PROPERTY(QVariantMap qualityMotionReview READ qualityMotionReview NOTIFY qualityComparisonChanged)",
            "KLYSTRAL_MOTION_REVIEW_PROPERTY",
        ),
        (
            "    Q_INVOKABLE bool saveQualityComparisonReport();",
            "    Q_INVOKABLE bool saveQualityComparisonReport();\n"
            "    Q_INVOKABLE void setQualityMotionReviewFlag(const QString& id, bool enabled);",
            "KLYSTRAL_MOTION_REVIEW_METHOD",
        ),
        (
            "    QVariantMap qualityComparison() const;",
            "    QVariantMap qualityComparison() const;\n"
            "    QVariantMap qualityMotionReview() const;",
            "KLYSTRAL_MOTION_REVIEW_GETTER",
        ),
    ],
    "src/ui/QmlPlayerBridge_p.h": [
        (
            "    QVariantMap qualityComparison;",
            "    QVariantMap qualityComparison;\n"
            "    QVariantMap qualityMotionReview;",
            "KLYSTRAL_MOTION_REVIEW_STATE",
        ),
    ],
    "src/ui/bridge/Playback.cpp": [
        (
            "#include <regex>",
            "#include <QFileDialog>\n#include <QSet>\n#include <regex>",
            "KLYSTRAL_MOTION_REVIEW_QSET",
        ),
        (
            "QVariantMap QmlPlayerBridge::qualityComparison() const {\n"
            "    return impl_->qualityComparison;\n"
            "}\n\n"
            "bool QmlPlayerBridge::compareScreenshotFiles() {",
            "QVariantMap QmlPlayerBridge::qualityComparison() const {\n"
            "    return impl_->qualityComparison;\n"
            "}\n\n"
            "QVariantMap QmlPlayerBridge::qualityMotionReview() const {\n"
            "    return impl_->qualityMotionReview;\n"
            "}\n\n"
            "void QmlPlayerBridge::setQualityMotionReviewFlag(const QString& id, bool enabled) {\n"
            "    static const QSet<QString> allowed{\n"
            "        QStringLiteral(\"completed\"), QStringLiteral(\"ghosting\"), QStringLiteral(\"blur\"),\n"
            "        QStringLiteral(\"flicker\"), QStringLiteral(\"sceneCut\"), QStringLiteral(\"hudText\"),\n"
            "        QStringLiteral(\"textureLoss\")\n"
            "    };\n"
            "    if (!allowed.contains(id)) return;\n"
            "    impl_->qualityMotionReview.insert(id, enabled);\n"
            "    if (impl_->qualityComparison.value(QStringLiteral(\"ok\")).toBool())\n"
            "        impl_->qualityComparison.insert(QStringLiteral(\"motionReview_\") + id, enabled);\n"
            "    emit qualityComparisonChanged();\n"
            "}\n\n"
            "bool QmlPlayerBridge::compareScreenshotFiles() {",
            "KLYSTRAL_MOTION_REVIEW_API",
        ),
        (
            "    emit qualityComparisonChanged();\n    return true;\n}\n\nbool QmlPlayerBridge::saveQualityComparisonReport() {",
            "    for (auto it = impl_->qualityMotionReview.cbegin(); it != impl_->qualityMotionReview.cend(); ++it)\n"
            "        impl_->qualityComparison.insert(QStringLiteral(\"motionReview_\") + it.key(), it.value());\n"
            "    emit qualityComparisonChanged();\n    return true;\n}\n\nbool QmlPlayerBridge::saveQualityComparisonReport() {",
            "KLYSTRAL_MOTION_REVIEW_REPORT",
        ),
    ],
    "qml/Veyra/SettingsPage.qml": [
        (
            "                    VGroup {\n"
            "                        VH2 { text: qsTr(\"Matched-frame comparison\") }",
            '''                    VGroup {
                        VH2 { text: "Review motion quality" }
                        Text {
                            Layout.fillWidth: true
                            text: "Play a representative moving scene in the player, compare Original against Split or processed view, then record what you see. These marks are subjective review notes, not automatic image scores."
                            color: Theme.t2; font.family: Theme.fontUi
                            font.pixelSize: Theme.fsBody; wrapMode: Text.WordWrap
                        }
                        VRow {
                            label: "Motion review complete"
                            hint: "Reviewed character motion, camera pans, scene cuts and fine HUD/text detail."
                            VSwitch { checked: veyra.qualityMotionReview.completed === true; onToggled: value => veyra.setQualityMotionReviewFlag("completed", value) }
                        }
                        VRow {
                            label: "Ghosting or doubled edges"
                            hint: "Mark only if visible during motion."
                            VSwitch { checked: veyra.qualityMotionReview.ghosting === true; onToggled: value => veyra.setQualityMotionReviewFlag("ghosting", value) }
                        }
                        VRow {
                            label: "Blur or waxy detail"
                            hint: "Moving characters, hair, foliage or fine texture."
                            VSwitch { checked: veyra.qualityMotionReview.blur === true; onToggled: value => veyra.setQualityMotionReviewFlag("blur", value) }
                        }
                        VRow {
                            label: "Flicker or unstable detail"
                            hint: "Texture shimmer or detail changing between frames."
                            VSwitch { checked: veyra.qualityMotionReview.flicker === true; onToggled: value => veyra.setQualityMotionReviewFlag("flicker", value) }
                        }
                        VRow {
                            label: "Scene-cut interpolation"
                            hint: "Mark visible blending or a bad generated frame at a cut."
                            VSwitch { checked: veyra.qualityMotionReview.sceneCut === true; onToggled: value => veyra.setQualityMotionReviewFlag("sceneCut", value) }
                        }
                        VRow {
                            label: "HUD or text distortion"
                            hint: "UI edges bending, splitting or smearing during motion."
                            VSwitch { checked: veyra.qualityMotionReview.hudText === true; onToggled: value => veyra.setQualityMotionReviewFlag("hudText", value) }
                        }
                        VRow {
                            label: "Texture loss"
                            hint: "Fine motion detail smoothed away by denoise or enhancement."
                            VSwitch { checked: veyra.qualityMotionReview.textureLoss === true; onToggled: value => veyra.setQualityMotionReviewFlag("textureLoss", value) }
                        }
                    }
                    VGroup {
                        VH2 { text: qsTr("Matched-frame comparison") }''',
            "KLYSTRAL_MOTION_REVIEW_UI",
        ),
    ],
}


def apply(root: Path, check: bool) -> list[str]:
    errors: list[str] = []
    for relative, patches in PATCHES.items():
        path = root / relative
        if not path.is_file():
            errors.append(f"missing source file: {relative}")
            continue
        source = path.read_text(encoding="utf-8")
        updated = source
        for old, new, marker in patches:
            if new in updated:
                continue
            if old not in updated:
                errors.append(f"cannot locate insertion anchor in {relative}: {marker}")
                continue
            updated = updated.replace(old, new, 1)
        if updated != source and not check:
            path.write_text(updated, encoding="utf-8", newline="")
        for _, new, marker in patches:
            if new not in updated:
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
    print("PASS  Klystral qualitative motion review notes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
