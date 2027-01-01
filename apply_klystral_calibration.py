#!/usr/bin/env python3
"""Add measured, opt-in per-source performance calibration to the portable UI."""
from __future__ import annotations

import argparse
from pathlib import Path


PATCHES = {
    "include/veyra/diagnostics/FrameMetrics.h": [
        (
            "struct TimingAggregate {std::optional<double> mean,p95;uint64_t samples=0;};",
            "struct TimingAggregate {std::optional<double> mean,p95,p99;uint64_t samples=0;};",
            "KLYSTRAL_CALIBRATION_P99_AGGREGATE",
        ),
    ],
    "include/veyra/engine/FrameFlowWindow.h": [
        (
            "std::nth_element(v.begin(),v.begin()+p,v.end());a.p95=v[p];}",
            "std::nth_element(v.begin(),v.begin()+p,v.end());a.p95=v[p];"
            "const auto p99=(v.size()*99+99)/100-1;"
            "std::nth_element(v.begin(),v.begin()+p99,v.end());a.p99=v[p99];}",
            "KLYSTRAL_CALIBRATION_P99_WINDOW",
        ),
    ],
    "include/veyra/ui/QmlPlayerBridge.h": [
        (
            "    Q_PROPERTY(double scheduleP95Ms READ scheduleP95Ms NOTIFY telemetryChanged)",
            "    Q_PROPERTY(double scheduleP95Ms READ scheduleP95Ms NOTIFY telemetryChanged)\n"
            "    Q_PROPERTY(double chainP95Ms READ chainP95Ms NOTIFY telemetryChanged)\n"
            "    Q_PROPERTY(double chainP99Ms READ chainP99Ms NOTIFY telemetryChanged)\n"
            "    Q_PROPERTY(QString calibrationSourceSession READ calibrationSourceSession NOTIFY telemetryChanged)",
            "KLYSTRAL_CALIBRATION_PROPERTIES",
        ),
        (
            "    double scheduleP95Ms() const;",
            "    double scheduleP95Ms() const;\n"
            "    double chainP95Ms() const;\n"
            "    double chainP99Ms() const;\n"
            "    QString calibrationSourceSession() const;",
            "KLYSTRAL_CALIBRATION_GETTERS",
        ),
    ],
    "src/ui/bridge/Status.cpp": [
        (
            '        item["p95"] = measured && sample.p95 ? *sample.p95 : 0.0;',
            '        item["p95"] = measured && sample.p95 ? *sample.p95 : 0.0;\n'
            '        item["p99"] = measured && sample.p99 ? *sample.p99 : 0.0;',
            "KLYSTRAL_CALIBRATION_STAGE_P99",
        ),
        (
            "double QmlPlayerBridge::scheduleP95Ms() const { return impl_->snapshot.schedulingWaitP95Ms; }",
            "double QmlPlayerBridge::scheduleP95Ms() const { return impl_->snapshot.schedulingWaitP95Ms; }\n"
            "double QmlPlayerBridge::chainP95Ms() const {\n"
            "    const auto& sample=impl_->snapshot.metrics.flow.enhancementProcessing;\n"
            "    return queuedFramesKnown() && sample.p95 && std::isfinite(*sample.p95) ? *sample.p95 : 0.0;\n"
            "}\n"
            "double QmlPlayerBridge::chainP99Ms() const {\n"
            "    const auto& sample=impl_->snapshot.metrics.flow.enhancementProcessing;\n"
            "    return queuedFramesKnown() && sample.p99 && std::isfinite(*sample.p99) ? *sample.p99 : 0.0;\n"
            "}\n"
            "QString QmlPlayerBridge::calibrationSourceSession() const {\n"
            "    return QString::number(qulonglong(impl_->snapshot.sessionId));\n"
            "}",
            "KLYSTRAL_CALIBRATION_STATUS",
        ),
    ],
    "qml/Veyra/SettingsPage.qml": [
        (
            '    property var smartSetupItems: []',
            '''    property var smartSetupItems: []
    property bool calibrationRunning: false
    property string calibrationSourceKey: ""
    property var calibrationSamples: []
    property var calibrationResult: ({})
    function calibrationKey() {
        return [veyra.calibrationSourceSession, veyra.sourceName, veyra.sourceWidth,
                veyra.sourceHeight, veyra.sourceFps, veyra.computeGpuHint,
                veyra.currentPresetName].join("|")
    }
    function startCalibration() {
        if (!veyra.hasSource || !veyra.running) {
            calibrationResult = { message: qsTr("Start playback before calibration.") }
            return
        }
        calibrationSourceKey = calibrationKey()
        calibrationSamples = []
        calibrationResult = { message: qsTr("Sampling the current preset for 10 seconds. Keep the source and settings unchanged.") }
        calibrationRunning = true
        qualityCalibrationTimer.start()
    }
    function sampleCalibration() {
        if (!veyra.running || calibrationKey() !== calibrationSourceKey) {
            qualityCalibrationTimer.stop()
            calibrationRunning = false
            calibrationResult = { message: qsTr("Source or preset changed; calibration was discarded.") }
            return
        }
        if (veyra.chainTotalMsKnown && veyra.stageBudgetMs > 0) {
            calibrationSamples = calibrationSamples.concat([{
                chainP95: veyra.chainP95Ms, chainP99: veyra.chainP99Ms,
                budget: veyra.stageBudgetMs, lateP95: veyra.lateP95Ms,
                lowFps: veyra.submitLowFpsKnown ? veyra.submitLowFps : 0,
                stages: veyra.stageTimings
            }])
        }
        if (calibrationSamples.length < 10) return
        qualityCalibrationTimer.stop()
        calibrationRunning = false
        const samples = calibrationSamples
        let chainP95 = 0, chainP99 = 0, lateP95 = 0, lowFps = 0
        let stage = "", stageP99 = 0
        for (let i = 0; i < samples.length; ++i) {
            const sample = samples[i]
            chainP95 = Math.max(chainP95, sample.chainP95)
            chainP99 = Math.max(chainP99, sample.chainP99)
            lateP95 = Math.max(lateP95, sample.lateP95)
            if (sample.lowFps > 0) lowFps = lowFps > 0 ? Math.min(lowFps, sample.lowFps) : sample.lowFps
            for (let j = 0; j < sample.stages.length; ++j) {
                const row = sample.stages[j]
                if (row.measured && row.p99 > stageP99) { stage = row.label; stageP99 = row.p99 }
            }
        }
        const budget = samples[samples.length - 1].budget
        const pressured = chainP99 >= budget || lateP95 > budget * 0.25 ||
                (lowFps > 0 && veyra.sourceFps > 0 && lowFps < veyra.sourceFps * 0.95)
        calibrationResult = {
            measured: true, preset: veyra.currentPresetName, chainP95: chainP95,
            chainP99: chainP99, budget: budget, lateP95: lateP95,
            lowFps: lowFps, stage: stage, stageP99: stageP99,
            recommendation: pressured
                ? qsTr("This preset missed or approached its frame budget. Try Conservative and measure again.")
                : qsTr("Keep this preset for this source. A higher-quality preset needs its own measurement."),
            suggestConservative: pressured
        }
    }
    Timer { id: qualityCalibrationTimer; interval: 1000; repeat: true; onTriggered: root.sampleCalibration() }''',
            "KLYSTRAL_CALIBRATION_STATE",
        ),
        (
            '                    VGroup {\n                        VH2 { text: qsTr("Smart Setup") }',
            '''                    VGroup {
                        VH2 { text: qsTr("Measure current preset") }
                        Text {
                            Layout.fillWidth: true
                            text: qsTr("Optional 10-second sample of the current source. GPU enhancement P95/P99 and submission pacing are measured; screen scanout and end-to-end latency are not.")
                            color: Theme.t2; font.family: Theme.fontUi
                            font.pixelSize: Theme.fsBody; wrapMode: Text.WordWrap
                        }
                        VRow {
                            label: qsTr("Calibration")
                            hint: root.calibrationResult.message || qsTr("Play a representative scene at your chosen settings.")
                            VButton {
                                text: root.calibrationRunning ? qsTr("Sampling…") : qsTr("Measure for 10 seconds")
                                enabled: !root.calibrationRunning && veyra.hasSource && veyra.running
                                onClicked: root.startCalibration()
                            }
                        }
                        VRow {
                            visible: root.calibrationResult.measured === true
                            label: qsTr("GPU processing P95 / P99")
                            hint: qsTr("Rolling one-second GPU samples; conservative maximum during calibration, not total latency.")
                            Text { text: Number(root.calibrationResult.chainP95 || 0).toFixed(2) + " / " + Number(root.calibrationResult.chainP99 || 0).toFixed(2) + " ms"; color: Theme.t1; font.family: Theme.fontMono }
                        }
                        VRow {
                            visible: root.calibrationResult.measured === true
                            label: qsTr("Frame budget and pacing")
                            hint: qsTr("Source frame interval %1 ms · scheduling late P95 %2 ms · submit 1% low %3 fps")
                                  .arg((root.calibrationResult.budget || 0).toFixed(2))
                                  .arg((root.calibrationResult.lateP95 || 0).toFixed(2))
                                  .arg((root.calibrationResult.lowFps || 0).toFixed(1))
                            Text { text: root.calibrationResult.preset || qsTr("Current"); color: Theme.t1 }
                        }
                        VRow {
                            visible: root.calibrationResult.measured === true
                            label: qsTr("Costliest measured stage")
                            hint: root.calibrationResult.stage || qsTr("No stage timing available")
                            Text { text: (root.calibrationResult.stageP99 || 0).toFixed(2) + " ms P99"; color: Theme.t1; font.family: Theme.fontMono }
                        }
                        Text {
                            visible: root.calibrationResult.measured === true
                            Layout.fillWidth: true
                            text: root.calibrationResult.recommendation || ""
                            color: Theme.t2; font.family: Theme.fontUi
                            font.pixelSize: Theme.fsBody; wrapMode: Text.WordWrap
                        }
                        VButton {
                            visible: root.calibrationResult.suggestConservative === true
                            text: qsTr("Apply Conservative")
                            onClicked: veyra.applySmartSetupProfile("conservative")
                        }
                    }
                    VGroup {
                        VH2 { text: qsTr("Smart Setup") }''',
            "KLYSTRAL_CALIBRATION_UI",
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
    print("PASS  Klystral opt-in measured preset calibration")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
