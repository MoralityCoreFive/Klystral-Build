#!/usr/bin/env python3
"""Report effect readiness separately from initialized, produced output."""
from __future__ import annotations

import argparse
from pathlib import Path


PATCHES = {
    "src/ui/bridge/Hardware.cpp": [
        (
            "    if(s.running&&!engine::videoSrAvailableForSource(engine::kVideoSrXess,s.image,s.capture))\n"
            "        caps[\"sr\"+QString::number(engine::kVideoSrXess)]=QVariantMap{\n"
            "            {\"available\",false},{\"reason\",tr(\"Intel XeSS \u8D85\u5206\u5F53\u524D\u4EC5\u7528\u4E8E\u89C6\u9891\u64AD\u653E\")}};\n"
            "    return caps;",
            '''    if(s.running&&!engine::videoSrAvailableForSource(engine::kVideoSrXess,s.image,s.capture))
        caps["sr"+QString::number(engine::kVideoSrXess)]=QVariantMap{
            {"available",false},{"reason",tr("Intel XeSS \u8D85\u5206\u5F53\u524D\u4EC5\u7528\u4E8E\u89C6\u9891\u64AD\u653E")}};

    // A file/adapter scan is only a preflight. "working" requires the live
    // graph to have measured an effect stage and presented its result.
    const auto& requestedSettings=settings();
    for(auto it=caps.begin();it!=caps.end();++it){
        const QString id=it.key();
        auto capability=it.value().toMap();
        bool requested=false,working=false;
        const auto& flow=s.metrics.flow;
        if(id==QStringLiteral("nr2")){
            requested=requestedSettings.nr&&engine::currentNrRuntime(requestedSettings.nrRuntime)==engine::NrRuntime::Ampere;
            working=s.nrActive&&(flow.gpuTiming[size_t(diagnostics::GpuStage::NrLayer0)].samples||
                                 flow.gpuTiming[size_t(diagnostics::GpuStage::NrLayer1)].samples||
                                 flow.gpuTiming[size_t(diagnostics::GpuStage::NrLayer2)].samples||
                                 flow.gpuTiming[size_t(diagnostics::GpuStage::NrLayer3)].samples)&&flow.counters.realPresented>0;
        }else if(id==QStringLiteral("nr3")){
            requested=requestedSettings.nr&&engine::currentNrRuntime(requestedSettings.nrRuntime)==engine::NrRuntime::NvidiaOriginal;
            working=s.nrActive&&(flow.gpuTiming[size_t(diagnostics::GpuStage::NrLayer0)].samples||
                                 flow.gpuTiming[size_t(diagnostics::GpuStage::NrLayer1)].samples||
                                 flow.gpuTiming[size_t(diagnostics::GpuStage::NrLayer2)].samples||
                                 flow.gpuTiming[size_t(diagnostics::GpuStage::NrLayer3)].samples)&&flow.counters.realPresented>0;
        }else if(id.startsWith(QStringLiteral("sr"))){
            bool ok=false;const int quality=id.mid(2).toInt(&ok);
            requested=ok&&requestedSettings.sr&&requestedSettings.videoSrQuality==quality;
            working=requested&&s.srActive&&flow.gpuTiming[size_t(diagnostics::GpuStage::Sr)].samples>0&&flow.counters.realPresented>0;
        }else if(id==QStringLiteral("hdr")){
            requested=requestedSettings.videoHdr.enabled;
            working=requested&&s.videoHdrActive&&flow.gpuTiming[size_t(diagnostics::GpuStage::VideoHdr)].samples>0&&flow.counters.realPresented>0;
        }else if(id==fgEffectId(s.applied.frameGenerationBackend)){
            requested=requestedSettings.multiplier>1&&fgEffectId(s.applied.frameGenerationBackend)==id;
            working=requested&&s.fgActive&&(flow.counters.generatedPresented>0||flow.counters.xessSdkPresented>0);
        }
        const bool available=capability.value(QStringLiteral("available")).toBool();
        const bool rejected=requested&&s.running&&s.rejectedRevision!=0&&!s.backendWarning.empty();
        const QString state=working?QStringLiteral("working"):
            rejected?QStringLiteral("initialization-failed"):
            requested&&s.applying?QStringLiteral("starting"):
            available?QStringLiteral("ready-to-try"):QStringLiteral("unavailable");
        QString detail=capability.value(QStringLiteral("reason")).toString();
        if(working)detail=QObject::tr("This effect produced output in the current session.");
        else if(rejected)detail=uiText(s.backendWarning);
        else if(available)detail=QObject::tr("Runtime file and GPU checks passed. Playback must produce a frame before this is marked working.");
        capability.insert(QStringLiteral("state"),state);
        capability.insert(QStringLiteral("stateDetail"),detail);
        capability.insert(QStringLiteral("requested"),requested);
        capability.insert(QStringLiteral("working"),working);
        it.value()=capability;
    }
    return caps;''',
            "KLYSTRAL_EFFECT_ACTIVATION_STATES",
        ),
    ],
    "qml/Veyra/SettingsPage.qml": [
        (
            '                                hint: capability.reason || ""\n'
            '                                VTag {\n'
            '                                    text: runtimeReadinessRow.capability.available ? qsTr("\u53EF\u7528") : qsTr("\u4E0D\u53EF\u7528")\n'
            '                                    kind: runtimeReadinessRow.capability.available ? "ok" : "warn"\n'
            '                                }',
            '''                                hint: capability.reason || capability.stateDetail || ""
                                VTag {
                                    readonly property string state: runtimeReadinessRow.capability.state || (runtimeReadinessRow.capability.available ? "ready-to-try" : "unavailable")
                                    text: state === "working" ? qsTr("Working")
                                        : state === "initialization-failed" ? qsTr("Start failed")
                                        : state === "starting" ? qsTr("Starting")
                                        : state === "ready-to-try" ? qsTr("Ready to try") : qsTr("Unavailable")
                                    kind: state === "working" ? "ok" : state === "initialization-failed" || state === "unavailable" ? "warn" : "info"
                                }''',
            "KLYSTRAL_EFFECT_ACTIVATION_UI",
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
            if updated.count(old) != 1:
                errors.append(f"insertion anchor is not unique in {relative}: {marker}")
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
    print("PASS  Klystral effect preflight and activation feedback")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
