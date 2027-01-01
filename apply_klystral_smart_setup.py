#!/usr/bin/env python3
"""Add runtime-gated Smart Setup profiles saved by device and source."""
from __future__ import annotations

import argparse
from pathlib import Path


PATCHES = {
    "include/veyra/ui/QmlPlayerBridge.h": [
        (
            '    Q_INVOKABLE void copyRuntimeReadinessReport();',
            '    Q_INVOKABLE void copyRuntimeReadinessReport();\n'
            '    Q_INVOKABLE QVariantList smartSetupProfiles() const;\n'
            '    Q_INVOKABLE bool applySmartSetupProfile(const QString& id);',
            "KLYSTRAL_SMART_SETUP_API",
        ),
    ],
    "src/ui/bridge/Chain.cpp": [
        (
            '#include "../QmlPlayerBridge_p.h"',
            '#include "../QmlPlayerBridge_p.h"\n#include <QCryptographicHash>',
            "KLYSTRAL_SMART_SETUP_INCLUDE",
        ),
        (
            'void QmlPlayerBridge::enqueueExportFile(const QString& input,const QString& output) {',
            '''QVariantList QmlPlayerBridge::smartSetupProfiles() const {
    const bool listMode = impl_->chain.mode == engine::ChainMode::List;
    const bool sourceActive = hasSource();
    const auto sr = effectAvailability(QStringLiteral("sr0"));
    const auto fg = effectAvailability(QStringLiteral("dlss"));
    const auto nr = effectAvailability(QStringLiteral("nr2"));
    const bool srReady = sr.value(QStringLiteral("available")).toBool();
    const bool fgReady = fg.value(QStringLiteral("available")).toBool();
    const bool nrReady = nr.value(QStringLiteral("available")).toBool();

    QString source = impl_->playlistPath;
    if (source.isEmpty()) source = QString::fromStdWString(impl_->sourceLabel);
    const bool sourceKnown = !source.trimmed().isEmpty() && sourceActive;
    const QByteArray deviceHash = QCryptographicHash::hash(computeGpuHint().toUtf8(), QCryptographicHash::Sha256).toHex().left(16);
    const QByteArray sourceHash = QCryptographicHash::hash(source.toUtf8(), QCryptographicHash::Sha256).toHex().left(20);
    const QString key = QString::fromLatin1(deviceHash) + QLatin1Char('-') + QString::fromLatin1(sourceHash);
    const QString saved = sourceKnown ? impl_->prefs.value(QStringLiteral("smartSetupProfiles")).toMap()
                                           .value(key).toMap().value(QStringLiteral("profileId")).toString()
                                      : QString{};
    auto make = [&](const QString& id, const QString& label, const QString& description, const QString& stages,
                    bool backendReady, const QString& backendReason) {
        const bool available = backendReady && listMode;
        QString reason;
        if (!listMode) reason = QStringLiteral("Switch to List mode to apply this profile.");
        else if (!backendReady) reason = backendReason;
        return QVariantMap{{QStringLiteral("id"), id}, {QStringLiteral("label"), label},
                           {QStringLiteral("description"), description}, {QStringLiteral("stages"), stages},
                           {QStringLiteral("available"), available},
                           {QStringLiteral("canApply"), available && sourceActive},
                           {QStringLiteral("reason"), reason}, {QStringLiteral("saved"), saved == id}};
    };
    const QString missingDlss = !srReady ? sr.value(QStringLiteral("reason")).toString()
                               : !fgReady ? fg.value(QStringLiteral("reason")).toString() : QString{};
    const QString qualityReason = !srReady || !fgReady ? missingDlss
                                    : !nrReady ? nr.value(QStringLiteral("reason")).toString() : QString{};
    QVariantList result;
    result << make(QStringLiteral("conservative"), QStringLiteral("Conservative"),
                   QStringLiteral("Safe fallback. All optional enhancement stages are off."),
                   QStringLiteral("Input → Display"), true, {});
    result << make(QStringLiteral("balanced"), QStringLiteral("Balanced"),
                   QStringLiteral("Moderate upscaling and 2× frame generation; requires both DLSS runtimes."),
                   QStringLiteral("Input → DLSS Super Resolution → DLSS Frame Generation 2× → Display"),
                   srReady && fgReady, missingDlss);
    result << make(QStringLiteral("quality"), QStringLiteral("Quality"),
                   QStringLiteral("Adds one NVIDIA NR layer; enabled only when NR, DLSS SR and DLSS FG are ready."),
                   QStringLiteral("Input → NVIDIA NR ×1 → DLSS Super Resolution → DLSS Frame Generation 2× → Display"),
                   srReady && fgReady && nrReady, qualityReason);
    for (auto& item : result) {
        auto profile = item.toMap();
        profile.insert(QStringLiteral("device"), computeGpuHint());
        profile.insert(QStringLiteral("sourceWidth"), int(impl_->snapshot.sourceWidth));
        profile.insert(QStringLiteral("sourceHeight"), int(impl_->snapshot.sourceHeight));
        profile.insert(QStringLiteral("sourceFps"), impl_->snapshot.fps);
        profile.insert(QStringLiteral("sourceKnown"), sourceKnown);
        profile.insert(QStringLiteral("sourceActive"), sourceActive);
        item = profile;
    }
    return result;
}

bool QmlPlayerBridge::applySmartSetupProfile(const QString& id) {
    if (!hasSource()) {
        emit notice(tr("Open a source before applying a per-source profile."), true);
        return false;
    }
    const auto profiles = smartSetupProfiles();
    const auto found = std::find_if(profiles.begin(), profiles.end(), [&](const QVariant& value) {
        return value.toMap().value(QStringLiteral("id")).toString() == id;
    });
    if (found == profiles.end()) return false;
    const auto profile = found->toMap();
    if (!profile.value(QStringLiteral("available")).toBool()) {
        emit notice(profile.value(QStringLiteral("reason")).toString(), true);
        return false;
    }
    if (impl_->chain.mode != engine::ChainMode::List) return false;

    // Smart Setup recommendations are ephemeral profiles, not entries in the
    // user's preset library. That library intentionally ships without built-ins.
    const auto previous = impl_->facade.pendingSettings();
    engine::EnhancementSettings profileSettings;
    profileSettings.nr = id == QStringLiteral("quality");
    profileSettings.sr = id != QStringLiteral("conservative");
    profileSettings.videoSrQuality = 0; // DLSS Super Resolution.
    profileSettings.multiplier = profileSettings.sr ? 2u : 1u;
    profileSettings.frameGenerationBackend = engine::FrameGenerationBackend::Dlss;
    engine::PresetEntry entry;
    entry.name = profile.value(QStringLiteral("label")).toString().toStdWString();
    entry.note = profile.value(QStringLiteral("description")).toString().toStdWString();
    entry.kind = engine::ChainMode::List;
    entry.contents = engine::presetContentMask(engine::PresetContent::Chain) |
                     engine::presetContentMask(engine::PresetContent::FrameGeneration);
    entry.chain = engine::toChain(profileSettings);
    entry.fg = {profileSettings.multiplier, engine::FrameGenerationBackend::Dlss};
    auto candidate = impl_->chain;
    auto settings = previous;
    const auto validation = engine::PresetLibrary::applyToChain(entry, candidate, settings);
    if (!validation.accepted) {
        emit notice(uiText(validation.message), true);
        return false;
    }
    if (const auto error = settings.validate(); !error.empty()) {
        veyra::log::error("smart-setup", error);
        emit notice(tr("Smart Setup profile is invalid; existing settings were kept."), true);
        return false;
    }

    const auto oldLayout = impl_->layout;
    const auto oldGlobals = impl_->draftGlobals;
    auto oldChain = std::make_unique<engine::EffectChain>(impl_->chain);
    impl_->chain = candidate;
    impl_->facade.setPending(settings);
    if (!impl_->revalidate(true, &previous)) {
        const auto error = impl_->validation.message;
        impl_->chain = *oldChain;
        impl_->layout = oldLayout;
        impl_->draftGlobals = oldGlobals;
        impl_->facade.setPending(previous);
        impl_->revalidate();
        emit notice(uiText(error), true);
        return false;
    }
    auto nodeIndex = [&](engine::EffectType type) {
        for (uint32_t i = 0; i < candidate.nodeCount; ++i)
            if (candidate.nodes[i].type == type) return int(i);
        return -1;
    };
    impl_->selectedNr = nodeIndex(engine::EffectType::NrEnhance);
    impl_->selectedColour = nodeIndex(engine::EffectType::Color);
    emit settingsChanged();
    emitChainChanged();

    QString source = impl_->playlistPath;
    if (source.isEmpty()) source = QString::fromStdWString(impl_->sourceLabel);
    const bool sourceKnown = !source.trimmed().isEmpty();
    if (sourceKnown) {
        const QByteArray deviceHash = QCryptographicHash::hash(computeGpuHint().toUtf8(), QCryptographicHash::Sha256).toHex().left(16);
        const QByteArray sourceHash = QCryptographicHash::hash(source.toUtf8(), QCryptographicHash::Sha256).toHex().left(20);
        const QString key = QString::fromLatin1(deviceHash) + QLatin1Char('-') + QString::fromLatin1(sourceHash);
        QVariantMap saved = impl_->prefs.value(QStringLiteral("smartSetupProfiles")).toMap();
        saved.insert(key, QVariantMap{{QStringLiteral("profileId"), id}, {QStringLiteral("schemaVersion"), 1},
                                      {QStringLiteral("presetName"), profile.value(QStringLiteral("label"))},
                                      {QStringLiteral("device"), computeGpuHint()}});
        impl_->prefs.insert(QStringLiteral("smartSetupProfiles"), saved);
        if (!impl_->savePrefs()) {
            veyra::log::warn("smart-setup", "profile applied but per-source preference save failed");
            emit notice(tr("Profile applied, but its per-source choice could not be saved."), true);
        }
    } else {
        emit notice(tr("Profile applied for this session. This source has no stable label, so the choice was not saved."), false);
    }
    return true;
}

void QmlPlayerBridge::enqueueExportFile(const QString& input,const QString& output) {''',
            "KLYSTRAL_SMART_SETUP_IMPL",
        ),
    ],
    "qml/Veyra/SettingsPage.qml": [
        (
            '                    VGroup {\n                        VRow {\n                            label: qsTr("GPU \u4F18\u5148\u7EA7")',
            '''                    VGroup {
                        VH2 { text: qsTr("Smart Setup") }
                        Text {
                            Layout.fillWidth: true
                            text: qsTr("Recommendations use the active GPU and actual runtime readiness. Choices are saved by device and source when the source has a stable label; other sources keep the choice for this session only.")
                            color: Theme.t2
                            font.family: Theme.fontUi
                            font.pixelSize: Theme.fsBody
                            wrapMode: Text.WordWrap
                        }
                        VRow {
                            label: (root.smartSetupItems.length ? root.smartSetupItems[0].device : qsTr("GPU"))
                            hint: root.smartSetupItems.length && root.smartSetupItems[0].sourceWidth > 0
                                  ? root.smartSetupItems[0].sourceWidth + " × " + root.smartSetupItems[0].sourceHeight + " · " + Number(root.smartSetupItems[0].sourceFps || 0).toFixed(2) + " fps"
                                  : qsTr("Open a source to build a per-source profile.")
                            VButton { text: qsTr("Refresh recommendations"); onClicked: root.refreshSmartSetup() }
                        }
                        Repeater {
                            model: root.smartSetupItems
                            delegate: VRow {
                                id: smartSetupProfileRow
                                required property var modelData
                                label: modelData.label + (modelData.saved ? " · " + qsTr("Saved") : "")
                                hint: modelData.description + " · " + modelData.stages + (modelData.reason ? " · " + modelData.reason : "") + (!modelData.sourceKnown && modelData.sourceActive ? " - " + qsTr("This source has no stable label; the choice applies for this session only.") : "")
                                VTag {
                                    text: smartSetupProfileRow.modelData.available ? qsTr("Ready") : qsTr("Unavailable")
                                    kind: smartSetupProfileRow.modelData.available ? "ok" : "warn"
                                }
                                VButton {
                                    enabled: smartSetupProfileRow.modelData.canApply
                                    text: smartSetupProfileRow.modelData.saved ? qsTr("Apply saved profile") : qsTr("Apply")
                                    onClicked: {
                                        veyra.applySmartSetupProfile(smartSetupProfileRow.modelData.id)
                                        root.smartSetupItems = veyra.smartSetupProfiles()
                                    }
                                }
                            }
                        }
                    }
                    VGroup {
                        VRow {
                            label: qsTr("GPU \u4F18\u5148\u7EA7")''',
            "KLYSTRAL_SMART_SETUP_UI",
        ),
        (
            '    property string capturingKey: ""',
            '''    property string capturingKey: ""
    property var smartSetupItems: []
    property string smartSetupSignature: ""
    function refreshSmartSetup() {
        const profiles = veyra.smartSetupProfiles()
        const signature = JSON.stringify(profiles)
        if (signature !== smartSetupSignature) {
            smartSetupSignature = signature
            smartSetupItems = profiles
        }
    }''',
            "KLYSTRAL_SMART_SETUP_MODEL",
        ),
        (
            '                    visible: root.section === "perf"\n                    VH1 { text: qsTr("\u6027\u80FD\u4E0E\u8BCA\u65AD") }',
            '                    visible: root.section === "perf"\n                    onVisibleChanged: if (visible) root.refreshSmartSetup()\n                    VH1 { text: qsTr("\u6027\u80FD\u4E0E\u8BCA\u65AD") }',
            "KLYSTRAL_SMART_SETUP_REFRESH",
        ),
        (
            '    // [data-in] entrance order from pages-b.js PAGES.set.',
            '''    // Smart Setup stays current if the source or its runtime readiness changes while Settings is open.
    Timer {
        interval: 2000
        repeat: true
        running: root.visible && root.section === "perf"
        onTriggered: root.refreshSmartSetup()
    }

    // [data-in] entrance order from pages-b.js PAGES.set.''',
            "KLYSTRAL_SMART_SETUP_LIVE_REFRESH",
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
    print("PASS  Klystral runtime-gated Smart Setup")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
