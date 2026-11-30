#!/usr/bin/env python3
"""Add matched-frame screenshot comparison and image-quality metrics."""
from __future__ import annotations

import argparse
from pathlib import Path


PATCHES = {
    "include/veyra/ui/QmlPlayerBridge.h": [
        (
            '    Q_PROPERTY(QString lastScreenshot READ lastScreenshot NOTIFY preferencesChanged)',
            '    Q_PROPERTY(QString lastScreenshot READ lastScreenshot NOTIFY preferencesChanged)\n'
            '    Q_PROPERTY(QVariantMap qualityComparison READ qualityComparison NOTIFY qualityComparisonChanged)',
            "KLYSTRAL_QUALITY_LAB_PROPERTY",
        ),
        (
            '    Q_INVOKABLE bool takeScreenshot();',
            '    Q_INVOKABLE bool takeScreenshot();\n'
            '    Q_INVOKABLE bool compareScreenshotFiles();\n'
            '    Q_INVOKABLE bool saveQualityComparisonReport();',
            "KLYSTRAL_QUALITY_LAB_METHODS",
        ),
        (
            '    QString lastScreenshot() const;',
            '    QString lastScreenshot() const;\n'
            '    QVariantMap qualityComparison() const;',
            "KLYSTRAL_QUALITY_LAB_GETTER",
        ),
        (
            '    void settingsChanged();',
            '    void settingsChanged();\n'
            '    void qualityComparisonChanged();',
            "KLYSTRAL_QUALITY_LAB_SIGNAL",
        ),
    ],
    "src/ui/QmlPlayerBridge_p.h": [
        (
            '    QString lastScreenshot;',
            '    QString lastScreenshot;\n'
            '    QVariantMap qualityComparison;\n'
            '    QVariantMap pendingScreenshotMetadata;',
            "KLYSTRAL_QUALITY_LAB_STATE",
        ),
    ],
    "src/ui/bridge/Playback.cpp": [
        (
            '#include "veyra/ui/NetworkHistory.h"',
            '#include "veyra/ui/NetworkHistory.h"\n'
            '#include <QColorSpace>\n'
            '#include <QCryptographicHash>\n'
            '#include <QJsonArray>\n'
            '#include <QJsonDocument>\n'
            '#include <QJsonObject>\n'
            '#include <QSaveFile>',
            "KLYSTRAL_QUALITY_LAB_INCLUDES",
        ),
        (
            '    impl_->pendingScreenshot=path;\n'
            '    impl_->pendingScreenshotDeadline=QDateTime::currentMSecsSinceEpoch()+30000;',
            '    impl_->pendingScreenshot=path;\n'
            '    impl_->pendingScreenshotMetadata = {\n'
            '        {QStringLiteral("schema"), QStringLiteral("org.klystral.screenshot/1")},\n'
            '        {QStringLiteral("sourceSession"), QString::number(qulonglong(impl_->snapshot.sessionId))},\n'
            '        {QStringLiteral("positionUs"), qint64(std::llround(impl_->snapshot.position * 1000000.0))},\n'
            '        {QStringLiteral("paused"), impl_->snapshot.transport == engine::TransportState::Paused},\n'
            '        {QStringLiteral("sourceHdr"), impl_->snapshot.sourceHdr},\n'
            '        {QStringLiteral("hdrOutputMode"), hdrOutputMode()},\n'
            '        {QStringLiteral("sourceWidth"), int(impl_->snapshot.sourceWidth)},\n'
            '        {QStringLiteral("sourceHeight"), int(impl_->snapshot.sourceHeight)},\n'
            '        {QStringLiteral("colorPath"), QString::fromStdWString(impl_->snapshot.colorStatus)},\n'
            '        {QStringLiteral("sourceHdrLabel"), uiText(impl_->snapshot.sourceHdrLabel)},\n'
            '        {QStringLiteral("sourceMasteringPeakNits"), int(impl_->snapshot.sourceMasteringPeakNits)},\n'
            '        {QStringLiteral("sourceMaxCllNits"), int(impl_->snapshot.sourceMaxCllNits)},\n'
            '        {QStringLiteral("sourceMaxFallNits"), int(impl_->snapshot.sourceMaxFallNits)}\n'
            '    };\n'
            '    impl_->pendingScreenshotDeadline=QDateTime::currentMSecsSinceEpoch()+30000;',
            "KLYSTRAL_QUALITY_LAB_CAPTURE_METADATA",
        ),
        (
            '// ---- network / server playback (#48) ------------------------------------------------',
            '''QVariantMap QmlPlayerBridge::qualityComparison() const {
    return impl_->qualityComparison;
}

bool QmlPlayerBridge::compareScreenshotFiles() {
    const QString filter = tr("Images (*.png *.jpg *.jpeg *.bmp *.tif *.tiff *.jxr)");
    const QString referencePath = QFileDialog::getOpenFileName(nullptr, tr("Select reference screenshot"), screenshotDirectory(), filter);
    if (referencePath.isEmpty()) return false;
    const QString processedPath = QFileDialog::getOpenFileName(nullptr, tr("Select processed screenshot"), QFileInfo(referencePath).path(), filter);
    if (processedPath.isEmpty()) return false;

    auto finishError = [&](const QString& message) {
        impl_->qualityComparison = {{QStringLiteral("ok"), false}, {QStringLiteral("message"), message}};
        emit qualityComparisonChanged();
        return false;
    };
    if (QFileInfo(referencePath).canonicalFilePath() == QFileInfo(processedPath).canonicalFilePath())
        return finishError(tr("Choose two different image files."));

    auto readMeta = [](const QString& path, QVariantMap* result) {
        QFile sidecar(path + QStringLiteral(".klystral.json"));
        if (!sidecar.open(QIODevice::ReadOnly)) return false;
        const auto doc = QJsonDocument::fromJson(sidecar.readAll());
        if (!doc.isObject()) return false;
        *result = doc.object().toVariantMap();
        return result->value(QStringLiteral("schema")).toString() == QStringLiteral("org.klystral.screenshot/1");
    };
    QVariantMap referenceMeta, processedMeta;
    if (!readMeta(referencePath, &referenceMeta) || !readMeta(processedPath, &processedMeta))
        return finishError(tr("Both images must be Klystral screenshots with matching capture metadata. Pause the source, take the reference and processed screenshots at the same position, then compare them."));
    const auto same = [&](const QString& key) { return referenceMeta.value(key) == processedMeta.value(key); };
    if (!referenceMeta.value(QStringLiteral("paused")).toBool() || !processedMeta.value(QStringLiteral("paused")).toBool() ||
        !same(QStringLiteral("sourceSession")) || !same(QStringLiteral("positionUs")) ||
        !same(QStringLiteral("sourceHdr")) || !same(QStringLiteral("hdrOutputMode")) || !same(QStringLiteral("colorPath")))
        return finishError(tr("The screenshots do not match. Pause playback and capture both at the same source position, HDR state and output mode."));

    auto hashFile = [](const QString& path) {
        QFile file(path);
        if (!file.open(QIODevice::ReadOnly)) return QString{};
        QCryptographicHash hash(QCryptographicHash::Sha256);
        while (!file.atEnd()) {
            const QByteArray block = file.read(1024 * 1024);
            if (block.isEmpty() && file.error() != QFileDevice::NoError) return QString{};
            hash.addData(block);
        }
        return QString::fromLatin1(hash.result().toHex());
    };
    const QString referenceHash = hashFile(referencePath);
    const QString processedHash = hashFile(processedPath);
    if (referenceHash.isEmpty() || processedHash.isEmpty() ||
        referenceHash != referenceMeta.value(QStringLiteral("imageSha256")).toString() ||
        processedHash != processedMeta.value(QStringLiteral("imageSha256")).toString())
        return finishError(tr("A screenshot changed after capture or could not be read. Capture fresh screenshots and try again."));

    if (referenceMeta.value(QStringLiteral("sourceHdr")).toBool() ||
        referenceMeta.value(QStringLiteral("colorPath")).toString() != QStringLiteral("SDR → SDR"))
        return finishError(tr("HDR is recorded in the screenshot metadata, but this metric view only compares SDR screenshots. Export both images through the same SDR path first."));

    auto decode = [](const QString& path) {
        QImageReader reader(path);
        reader.setAutoTransform(true);
        QImage image = reader.read();
        if (image.isNull()) return QImage{};
        if (image.colorSpace().isValid()) image = image.convertedToColorSpace(QColorSpace::SRgb);
        if (image.isNull()) return QImage{};
        if (image.hasAlphaChannel()) {
            const QImage rgba = image.convertToFormat(QImage::Format_RGBA8888);
            for (int y = 0; y < rgba.height(); ++y) {
                const uchar* row = rgba.constScanLine(y);
                for (int x = 0; x < rgba.width(); ++x) if (row[x * 4 + 3] != 255) return QImage{};
            }
            image = rgba;
        }
        return image.convertToFormat(QImage::Format_RGB888);
    };
    QImage reference = decode(referencePath);
    QImage processed = decode(processedPath);
    if (reference.isNull() || processed.isNull())
        return finishError(tr("Could not decode both screenshots as opaque SDR images."));
    if (reference.size() != processed.size())
        return finishError(tr("Image dimensions differ. The Quality Lab will not resize or crop either image."));

    const int width = reference.width(), height = reference.height();
    long double squaredError = 0.0L;
    for (int y = 0; y < height; ++y) {
        const uchar* a = reference.constScanLine(y);
        const uchar* b = processed.constScanLine(y);
        for (int x = 0; x < width * 3; ++x) {
            const int delta = int(a[x]) - int(b[x]);
            squaredError += static_cast<long double>(delta) * static_cast<long double>(delta);
        }
    }
    const long double mse = squaredError / (static_cast<long double>(width) * static_cast<long double>(height) * 3.0L);
    const QVariant psnr = mse == 0.0L ? QVariant(QStringLiteral("infinity"))
                                      : QVariant(double(10.0L * std::log10((255.0L * 255.0L) / mse)));

    constexpr int window = 8;
    constexpr double c1 = (0.01 * 255.0) * (0.01 * 255.0);
    constexpr double c2 = (0.03 * 255.0) * (0.03 * 255.0);
    double ssimSum = 0.0;
    int windows = 0;
    auto luma = [](const uchar* p) { return 0.2126 * p[0] + 0.7152 * p[1] + 0.0722 * p[2]; };
    for (int y0 = 0; y0 < height; y0 += window) {
        for (int x0 = 0; x0 < width; x0 += window) {
            const int x1 = std::min(width, x0 + window), y1 = std::min(height, y0 + window);
            double sumA = 0.0, sumB = 0.0, sumAA = 0.0, sumBB = 0.0, sumAB = 0.0;
            int count = 0;
            for (int y = y0; y < y1; ++y) {
                const uchar* a = reference.constScanLine(y);
                const uchar* b = processed.constScanLine(y);
                for (int x = x0; x < x1; ++x) {
                    const double av = luma(a + x * 3), bv = luma(b + x * 3);
                    sumA += av; sumB += bv; sumAA += av * av; sumBB += bv * bv; sumAB += av * bv; ++count;
                }
            }
            const double meanA = sumA / count, meanB = sumB / count;
            const double varianceA = std::max(0.0, sumAA / count - meanA * meanA);
            const double varianceB = std::max(0.0, sumBB / count - meanB * meanB);
            const double covariance = sumAB / count - meanA * meanB;
            const double numerator = (2.0 * meanA * meanB + c1) * (2.0 * covariance + c2);
            const double denominator = (meanA * meanA + meanB * meanB + c1) * (varianceA + varianceB + c2);
            ssimSum += denominator == 0.0 ? 1.0 : std::clamp(numerator / denominator, -1.0, 1.0);
            ++windows;
        }
    }
    const double ssim = windows ? ssimSum / windows : 1.0;
    impl_->qualityComparison = {
        {QStringLiteral("ok"), true},
        {QStringLiteral("referenceName"), QFileInfo(referencePath).fileName()},
        {QStringLiteral("processedName"), QFileInfo(processedPath).fileName()},
        {QStringLiteral("referenceSha256"), referenceHash},
        {QStringLiteral("processedSha256"), processedHash},
        {QStringLiteral("sourceSession"), referenceMeta.value(QStringLiteral("sourceSession"))},
        {QStringLiteral("positionUs"), referenceMeta.value(QStringLiteral("positionUs"))},
        {QStringLiteral("sourceHdrLabel"), referenceMeta.value(QStringLiteral("sourceHdrLabel"))},
        {QStringLiteral("colorPath"), referenceMeta.value(QStringLiteral("colorPath"))},
        {QStringLiteral("sourceWidth"), referenceMeta.value(QStringLiteral("sourceWidth"))},
        {QStringLiteral("sourceHeight"), referenceMeta.value(QStringLiteral("sourceHeight"))},
        {QStringLiteral("sourceMasteringPeakNits"), referenceMeta.value(QStringLiteral("sourceMasteringPeakNits"))},
        {QStringLiteral("sourceMaxCllNits"), referenceMeta.value(QStringLiteral("sourceMaxCllNits"))},
        {QStringLiteral("sourceMaxFallNits"), referenceMeta.value(QStringLiteral("sourceMaxFallNits"))},
        {QStringLiteral("imageWidth"), width},
        {QStringLiteral("imageHeight"), height},
        {QStringLiteral("sourceHdr"), referenceMeta.value(QStringLiteral("sourceHdr"))},
        {QStringLiteral("hdrOutputMode"), referenceMeta.value(QStringLiteral("hdrOutputMode"))},
        {QStringLiteral("psnrDb"), psnr},
        {QStringLiteral("ssimY8x8"), ssim},
        {QStringLiteral("method"), QStringLiteral("8-bit sRGB RGB PSNR; BT.709 luma SSIM with 8x8 windows; no scaling or cropping")}
    };
    emit qualityComparisonChanged();
    return true;
}

bool QmlPlayerBridge::saveQualityComparisonReport() {
    if (!impl_->qualityComparison.value(QStringLiteral("ok")).toBool()) return false;
    const QString suggested = QDir(screenshotDirectory()).filePath(
        QStringLiteral("Klystral-comparison-%1.json").arg(QDateTime::currentDateTime().toString(QStringLiteral("yyyyMMdd-HHmmss"))));
    const QString path = QFileDialog::getSaveFileName(nullptr, tr("Save comparison report"), suggested, tr("JSON report (*.json)"));
    if (path.isEmpty()) return false;
    QSaveFile file(path);
    if (!file.open(QIODevice::WriteOnly)) return false;
    const QByteArray json = QJsonDocument(QJsonObject::fromVariantMap(impl_->qualityComparison)).toJson(QJsonDocument::Indented);
    if (file.write(json) != json.size() || !file.commit()) return false;
    emit notice(tr("Comparison report saved to: %1").arg(QDir::toNativeSeparators(path)), false);
    return true;
}

// ---- network / server playback (#48) ------------------------------------------------''',
            "KLYSTRAL_QUALITY_LAB_IMPL",
        ),
    ],
    "src/ui/bridge/Export.cpp": [
        (
            '            i.lastScreenshot=written;i.pendingScreenshot.clear();\n'
            '            veyra::log::info("ui-screenshot","saved path="+written.toStdString());',
            '''            i.lastScreenshot=written;
            QFile captured(written);
            if (captured.open(QIODevice::ReadOnly)) {
                QCryptographicHash hash(QCryptographicHash::Sha256);
                while (!captured.atEnd()) {
                    const QByteArray block = captured.read(1024 * 1024);
                    if (block.isEmpty() && captured.error() != QFileDevice::NoError) break;
                    hash.addData(block);
                }
                QVariantMap metadata = i.pendingScreenshotMetadata;
                metadata.insert(QStringLiteral("imageSha256"), QString::fromLatin1(hash.result().toHex()));
                metadata.insert(QStringLiteral("imageWidth"), QImageReader(written).size().width());
                metadata.insert(QStringLiteral("imageHeight"), QImageReader(written).size().height());
                QSaveFile sidecar(written + QStringLiteral(".klystral.json"));
                if (sidecar.open(QIODevice::WriteOnly)) {
                    const QByteArray bytes = QJsonDocument(QJsonObject::fromVariantMap(metadata)).toJson(QJsonDocument::Indented);
                    if (sidecar.write(bytes) == bytes.size()) sidecar.commit();
                }
            }
            i.pendingScreenshotMetadata.clear();
            i.pendingScreenshot.clear();
            veyra::log::info("ui-screenshot","saved path="+written.toStdString());''',
            "KLYSTRAL_QUALITY_LAB_SIDECAR",
        ),
        (
            '#include "../QmlPlayerBridge_p.h"',
            '#include "../QmlPlayerBridge_p.h"\n#include <QCryptographicHash>\n#include <QJsonDocument>\n#include <QJsonObject>\n#include <QImageReader>\n#include <QSaveFile>',
            "KLYSTRAL_QUALITY_LAB_EXPORT_INCLUDES",
        ),
    ],
    "qml/Veyra/SettingsPage.qml": [
        (
            'perf: secPerf, compat: secCompat',
            'perf: secPerf, quality: secQuality, compat: secCompat',
            "KLYSTRAL_QUALITY_LAB_COLUMN",
        ),
        (
            '{ id: "perf",   label: qsTr("性能"), icon: "gauge" },',
            '{ id: "perf",   label: qsTr("性能"), icon: "gauge" },\n'
            '        { id: "quality", label: qsTr("Quality Lab"), icon: "monitor" },',
            "KLYSTRAL_QUALITY_LAB_NAV",
        ),
        (
            '                // --- 兼容 ---',
            '''                // --- Quality Lab ---
                ColumnLayout {
                    id: secQuality
                    Layout.fillWidth: true
                    spacing: 12
                    visible: root.section === "quality"
                    VH1 { text: qsTr("Quality Lab") }
                    Text {
                        Layout.fillWidth: true
                        text: qsTr("Compare two Klystral screenshots from the same paused source position. The app verifies capture metadata and image hashes before measuring.")
                        color: Theme.t2
                        font.family: Theme.fontUi
                        font.pixelSize: Theme.fsBody
                        wrapMode: Text.WordWrap
                    }
                    VGroup {
                        VH2 { text: qsTr("Matched-frame comparison") }
                        VRow {
                            label: qsTr("Reference and processed screenshots")
                            hint: qsTr("Pause playback, capture the reference, change only the processing setting, then capture again without seeking. Both captures must be SDR and have the same size.")
                            VButton { text: qsTr("Choose screenshots"); onClicked: veyra.compareScreenshotFiles() }
                        }
                        Text {
                            Layout.fillWidth: true
                            visible: !!veyra.qualityComparison.message
                            text: veyra.qualityComparison.message || ""
                            color: Theme.warn
                            font.family: Theme.fontUi
                            font.pixelSize: Theme.fsBody
                            wrapMode: Text.WordWrap
                        }
                        VRow {
                            visible: veyra.qualityComparison.ok === true
                            label: qsTr("Image size")
                            hint: (veyra.qualityComparison.referenceName || "") + "  ↔  " + (veyra.qualityComparison.processedName || "")
                            Text { text: (veyra.qualityComparison.imageWidth || 0) + " × " + (veyra.qualityComparison.imageHeight || 0); color: Theme.t1; font.family: Theme.fontMono }
                        }
                        VRow {
                            visible: veyra.qualityComparison.ok === true
                            label: qsTr("PSNR · RGB")
                            hint: qsTr("Pixel error in decoded 8-bit sRGB; higher means closer pixel values.")
                            Text { text: typeof veyra.qualityComparison.psnrDb === "number" ? veyra.qualityComparison.psnrDb.toFixed(2) + " dB" : "∞ dB"; color: Theme.t1; font.family: Theme.fontMono }
                        }
                        VRow {
                            visible: veyra.qualityComparison.ok === true
                            label: qsTr("SSIM · luma · 8×8")
                            hint: qsTr("Windowed structural similarity on BT.709 luma; descriptive only, not a human quality score.")
                            Text { text: (veyra.qualityComparison.ssimY8x8 || 0).toFixed(5); color: Theme.t1; font.family: Theme.fontMono }
                        }
                        VRow {
                            visible: veyra.qualityComparison.ok === true
                            label: qsTr("Source and HDR")
                            hint: (veyra.qualityComparison.colorPath || "") + " · " + (veyra.qualityComparison.sourceHdrLabel || qsTr("SDR"))
                            Text {
                                text: veyra.qualityComparison.sourceHdr
                                      ? qsTr("Peak %1 nit · MaxCLL %2 · MaxFALL %3").arg(veyra.qualityComparison.sourceMasteringPeakNits || 0).arg(veyra.qualityComparison.sourceMaxCllNits || 0).arg(veyra.qualityComparison.sourceMaxFallNits || 0)
                                      : qsTr("SDR")
                                color: Theme.t1
                                font.family: Theme.fontUi
                            }
                        }
                        VRow {
                            label: qsTr("Save local report")
                            hint: qsTr("Stores image names, SHA-256 hashes, capture metadata and metrics. It does not copy the images or include their full paths.")
                            VButton { enabled: veyra.qualityComparison.ok === true; text: qsTr("Save report…"); onClicked: veyra.saveQualityComparisonReport() }
                        }
                    }
                    Text {
                        Layout.fillWidth: true
                        text: qsTr("Metrics do not replace visual review. HDR pixel scoring is intentionally disabled until both images can be normalized through a verified common HDR color path.")
                        color: Theme.t2
                        font.family: Theme.fontUi
                        font.pixelSize: Theme.fsBody
                        wrapMode: Text.WordWrap
                    }
                }

                // --- 兼容 ---''',
            "KLYSTRAL_QUALITY_LAB_UI",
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
        text = path.read_text(encoding="utf-8")
        changed = False
        for old, new, marker in patches:
            if new in text:
                continue
            if old not in text:
                errors.append(f"cannot locate insertion anchor in {relative}: {marker}")
                continue
            text = text.replace(old, new, 1)
            changed = True
        if changed and not check:
            path.write_text(text, encoding="utf-8", newline="")
        for _, new, marker in patches:
            if new not in text:
                errors.append(f"patch output missing in {relative}: {marker}")
    if errors:
        return errors
    return []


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
    print("PASS  Klystral matched-frame screenshot Quality Lab")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
