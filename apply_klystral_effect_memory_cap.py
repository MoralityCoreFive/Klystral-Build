#!/usr/bin/env python3
"""Add a persisted per-effect GPU memory ceiling for preview graphs."""
from __future__ import annotations

import argparse
from pathlib import Path


PATCHES = {
    "include/veyra/engine/BackendRecovery.h#includes": (
        "#pragma once\n",
        "#pragma once\n#include <array>\n#include <cstddef>\n#include <cstdint>\n",
        "KLYSTRAL_EFFECT_MEMORY_CAP_INCLUDES",
    ),
    "include/veyra/engine/BackendRecovery.h": (
        "enum class FailedBackend { None, Infrastructure, OpticalFlow, NgxCore, Nr, Sr, Fg, VideoHdr, Dlaa };",
        """enum class FailedBackend { None, Infrastructure, OpticalFlow, NgxCore, Nr, Sr, Fg, VideoHdr, Dlaa };

inline FailedBackend memoryBudgetCapFallback(uint64_t capBytes, bool frameGeneration, bool nr,
                                             bool dlaa, bool sr, bool videoHdr,
                                             const std::array<uint64_t, 5>& stageBytes) {
    if (!capBytes) return FailedBackend::None;
    constexpr FailedBackend order[]{FailedBackend::Fg, FailedBackend::Nr, FailedBackend::Dlaa,
                                    FailedBackend::Sr, FailedBackend::VideoHdr};
    const bool active[]{frameGeneration, nr, dlaa, sr, videoHdr};
    for (std::size_t i = 0; i < 5; ++i)
        if (active[i] && stageBytes[i] > capBytes) return order[i];
    return FailedBackend::None;
}""",
        "KLYSTRAL_EFFECT_MEMORY_CAP_HELPER",
    ),
    "include/veyra/pipeline/EnhanceGraph.h": (
        "    uint32_t workHeight = 2160;",
        "    uint32_t workHeight = 2160;\n    uint32_t effectVramCapMiB = 0; // zero delegates to the adapter-budget admission policy",
        "KLYSTRAL_EFFECT_MEMORY_CAP_DESC",
    ),
    "include/veyra/engine/EngineController.h": (
        "    void setFullscreenVramGrowthLimitMiB(int mebibytes);",
        "    void setFullscreenVramGrowthLimitMiB(int mebibytes);\n    void setEffectVramCapMiB(int mebibytes);",
        "KLYSTRAL_EFFECT_MEMORY_CAP_API",
    ),
    "include/veyra/engine/EngineController.h#state": (
        "    std::atomic<int> fullscreenVramGrowthLimitMiB_{0};",
        "    std::atomic<int> fullscreenVramGrowthLimitMiB_{0};\n    std::atomic<int> effectVramCapMiB_{0};",
        "KLYSTRAL_EFFECT_MEMORY_CAP_STATE",
    ),
    "src/engine/EngineController.cpp": (
        "void EngineController::setFullscreenVramGrowthLimitMiB(int mebibytes){\n"
        "    if(mebibytes==0||mebibytes==512||mebibytes==1024||mebibytes==1536||mebibytes==2048)\n"
        "        fullscreenVramGrowthLimitMiB_=mebibytes;\n"
        "}\n",
        "void EngineController::setFullscreenVramGrowthLimitMiB(int mebibytes){\n"
        "    if(mebibytes==0||mebibytes==512||mebibytes==1024||mebibytes==1536||mebibytes==2048)\n"
        "        fullscreenVramGrowthLimitMiB_=mebibytes;\n"
        "}\n"
        "void EngineController::setEffectVramCapMiB(int mebibytes){\n"
        "    if(mebibytes==0||mebibytes==256||mebibytes==512||mebibytes==1024||mebibytes==2048)\n"
        "        effectVramCapMiB_=mebibytes;\n"
        "}\n",
        "KLYSTRAL_EFFECT_MEMORY_CAP_SETTER",
    ),
    "src/engine/EngineController.cpp#apply": (
        "auto initializePreview=[&](pipeline::EnhanceGraphDesc& desc,PlayerOptions& selected,bool preserveWorkingFg=false,bool preserveWorkingNr=false){\n"
        "                backendRecoveryWarning.clear();",
        "auto initializePreview=[&](pipeline::EnhanceGraphDesc& desc,PlayerOptions& selected,bool preserveWorkingFg=false,bool preserveWorkingNr=false){\n"
        "                backendRecoveryWarning.clear();\n"
        "                desc.effectVramCapMiB=effectVramCapMiB_.load();",
        "KLYSTRAL_EFFECT_MEMORY_CAP_APPLY",
    ),
    "src/engine/EngineController.cpp#prewarm": (
        "pending_=[this,settings,width,height]{\n"
        "            if(!prewarmEnabled_)return;\n"
        "            CoInitializeEx(nullptr,COINIT_MULTITHREADED);\n"
        "            auto candidate=std::make_unique<PreviewGpuSession>();prewarmed_.reset();\n"
        "            log::info(\"prewarm\",\"event=begin owner=engine-dispatcher\");\n"
        "            const bool ready=candidate->prepare(settings,width,height);",
        "pending_=[this,settings,width,height,effectCap=uint32_t(effectVramCapMiB_.load())]{\n"
        "            if(!prewarmEnabled_)return;\n"
        "            CoInitializeEx(nullptr,COINIT_MULTITHREADED);\n"
        "            auto candidate=std::make_unique<PreviewGpuSession>();prewarmed_.reset();\n"
        "            log::info(\"prewarm\",\"event=begin owner=engine-dispatcher\");\n"
        "            const bool ready=candidate->prepare(settings,width,height,effectCap);",
        "KLYSTRAL_EFFECT_MEMORY_CAP_PREWARM_CALL",
    ),
    "include/veyra/engine/PreviewGpuSession.h": (
        "    bool prepare(EnhancementSettings,unsigned width,unsigned height);",
        "    bool prepare(EnhancementSettings,unsigned width,unsigned height,unsigned effectVramCapMiB=0);",
        "KLYSTRAL_EFFECT_MEMORY_CAP_PREWARM_API",
    ),
    "src/engine/PreviewGpuSession.cpp#signature": (
        "bool PreviewGpuSession::prepare(EnhancementSettings settings,unsigned width,unsigned height){",
        "bool PreviewGpuSession::prepare(EnhancementSettings settings,unsigned width,unsigned height,unsigned effectVramCapMiB){",
        "KLYSTRAL_EFFECT_MEMORY_CAP_PREWARM_SIGNATURE",
    ),
    "src/engine/PreviewGpuSession.cpp#apply": (
        "pipeline::EnhanceGraphDesc desc;describeStages(request,settings,desc);desc.runtimeAbsPath=runtime::localRuntimeDirectory().wstring();",
        "pipeline::EnhanceGraphDesc desc;describeStages(request,settings,desc);desc.runtimeAbsPath=runtime::localRuntimeDirectory().wstring();desc.effectVramCapMiB=effectVramCapMiB;",
        "KLYSTRAL_EFFECT_MEMORY_CAP_PREWARM_DESC",
    ),
    "include/veyra/engine/RecentGraphCache.h#field": (
        "        unsigned captureBitDepth=8,packedInput=0;bool yuy2Input=false,p210Input=false;\n"
        "        std::wstring runtime;",
        "        unsigned captureBitDepth=8,packedInput=0;bool yuy2Input=false,p210Input=false;\n"
        "        uint32_t effectVramCapMiB=0;\n"
        "        std::wstring runtime;",
        "KLYSTRAL_EFFECT_MEMORY_CAP_CACHE_FIELD",
    ),
    "include/veyra/engine/RecentGraphCache.h#key": (
        "            desc.nrWidth,desc.nrHeight,desc.hdrInput,desc.hdrOutput,desc.rgbInput,desc.captureBitDepth,desc.packedInput,desc.yuy2Input,desc.p210Input,desc.runtimeAbsPath};",
        "            desc.nrWidth,desc.nrHeight,desc.hdrInput,desc.hdrOutput,desc.rgbInput,desc.captureBitDepth,desc.packedInput,desc.yuy2Input,desc.p210Input,desc.effectVramCapMiB,desc.runtimeAbsPath};",
        "KLYSTRAL_EFFECT_MEMORY_CAP_CACHE_KEY",
    ),
    "src/ui/QmlPlayerBridge.cpp": (
        '    impl_->engine.setFullscreenVramGrowthLimitMiB(impl_->prefs.value(QStringLiteral("fullscreenVramGrowthLimitMiB"),0).toInt());',
        '    impl_->engine.setFullscreenVramGrowthLimitMiB(impl_->prefs.value(QStringLiteral("fullscreenVramGrowthLimitMiB"),0).toInt());\n'
        '    impl_->engine.setEffectVramCapMiB(impl_->prefs.value(QStringLiteral("effectVramCapMiB"),0).toInt());',
        "KLYSTRAL_EFFECT_MEMORY_CAP_INITIALIZE",
    ),
    "src/ui/bridge/Preferences.cpp#range": (
        '{"fullscreenVramGrowthLimitMiB", {0, 2048}},',
        '{"fullscreenVramGrowthLimitMiB", {0, 2048}}, {"effectVramCapMiB", {0, 2048}},',
        "KLYSTRAL_EFFECT_MEMORY_CAP_RANGE",
    ),
    "src/ui/bridge/Preferences.cpp#validate": (
        '        if (key == QLatin1String("fullscreenVramGrowthLimitMiB") && n != 0 && n != 512 && n != 1024 && n != 1536 && n != 2048) return false;',
        '        if (key == QLatin1String("effectVramCapMiB") && n != 0 && n != 256 && n != 512 && n != 1024 && n != 2048) return false;\n'
        '        if (key == QLatin1String("fullscreenVramGrowthLimitMiB") && n != 0 && n != 512 && n != 1024 && n != 1536 && n != 2048) return false;',
        "KLYSTRAL_EFFECT_MEMORY_CAP_VALIDATE",
    ),
    "src/ui/bridge/Preferences.cpp#apply": (
        '    if(key==QLatin1String("fullscreenVramGrowthLimitMiB"))impl_->engine.setFullscreenVramGrowthLimitMiB(impl_->prefs.value(QStringLiteral("fullscreenVramGrowthLimitMiB"),0).toInt());',
        '    if(key==QLatin1String("fullscreenVramGrowthLimitMiB"))impl_->engine.setFullscreenVramGrowthLimitMiB(impl_->prefs.value(QStringLiteral("fullscreenVramGrowthLimitMiB"),0).toInt());\n'
        '    if(key==QLatin1String("effectVramCapMiB"))impl_->engine.setEffectVramCapMiB(impl_->prefs.value(QStringLiteral("effectVramCapMiB"),0).toInt());',
        "KLYSTRAL_EFFECT_MEMORY_CAP_PREFERENCE",
    ),
    "qml/Veyra/SettingsPage.qml": (
        '                        VRow {\n'
        '                            label: qsTr("Full-screen VRAM growth protection")',
        '                        VRow {\n'
        '                            label: qsTr("Per-effect VRAM limit")\n'
        '                            hint: qsTr("Each preview effect is checked against a conservative texture and SDK memory estimate. If it exceeds this cap, that stage is disabled for the session and the graph retries. Auto uses the adapter budget. Applies on the next graph build; export never drops requested effects.")\n'
        '                            VSeg {\n'
        '                                objectName: "set-effect-vram-cap"\n'
        '                                options: [{id:"0",label:qsTr("Auto")},{id:"256",label:"256 MiB"},{id:"512",label:"512 MiB"},{id:"1024",label:"1024 MiB"},{id:"2048",label:"2048 MiB"}]\n'
        '                                current: String(veyra.preferences.effectVramCapMiB ?? 0)\n'
        '                                onPicked: id => veyra.setPreference("effectVramCapMiB", Number(id))\n'
        '                            }\n'
        '                        }\n'
        '                        VRow {\n'
        '                            label: qsTr("Full-screen VRAM growth protection")',
        "KLYSTRAL_EFFECT_MEMORY_CAP_UI",
    ),
    "src/pipeline/EnhanceGraph.cpp#models": (
        "    if(context_.videoMemoryInfo(budget,usage)){\n"
        '        veyra::log::info("memory",std::format("graph lower-bound={}MiB budget={}MiB usage={}MiB; SDK allocations additional",estimate>>20,budget>>20,usage>>20));',
        """    const unsigned temporalModels=srEnabled_?unsigned(temporalSrQuality(finalVideoSrQuality(desc_)))+
        unsigned(desc_.firstSrRuns(0))+unsigned(desc_.firstSrRuns(engine::kVideoSrFsr))+
        unsigned(desc_.firstSrRuns(engine::kVideoSrXess)):0u;
    const uint64_t srModels=std::max(1u,unsigned(vfxFinal)+unsigned(vfxFirst)+unsigned(srEnabled_&&ngxVideoSrPass(desc_))+temporalModels);
    const uint64_t stagedReserve=stagedSr?((nrEnabled_?(1024ull<<20):0)+
        (vfg?uint64_t(workW_)*workH_*128u:0)+srModels*(256ull<<20)):0;
    const uint64_t sdkReserve=stagedReserve+dlaaInstances*(256ull<<20);
    const uint64_t fgStageBytes=uint64_t(workW_)*workH_*4u*generatedTextures+vfgSharedBytes+(vfg?uint64_t(workW_)*workH_*128u:0);
    const uint64_t nrStageBytes=nrTextureBytes+fullLayerBytes+temporalBytes+interProtectionBytes+reuseBytes+
        (stagedSr&&nrEnabled_?(1024ull<<20):0);
    const uint64_t dlaaStageBytes=dlaaBytes+dlaaInstances*(256ull<<20);
    const uint64_t srStageBytes=dualBytes+supersampleBytes+vfxSrBytes+firstSrMotionBytes+spatialSrBytes+temporalHdrBytes+
        (srEnabled_?srModels*(256ull<<20):0);
    const uint64_t hdrStageBytes=desc_.convertVideoHdr()?uint64_t(workW_)*workH_*8u:0;
    const std::array<uint64_t,5> effectStageBytes{fgStageBytes,nrStageBytes,dlaaStageBytes,srStageBytes,hdrStageBytes};
    const uint64_t effectCapBytes=uint64_t(desc_.effectVramCapMiB)<<20;
    const auto cappedStage=engine::memoryBudgetCapFallback(effectCapBytes,fgEnabled_,nrEnabled_,
        (dlaaInstances+dlaaCopies)>0,srEnabled_,desc_.convertVideoHdr(),effectStageBytes);
    if(cappedStage!=engine::FailedBackend::None){
        memoryBudgetFailure_=true;failedBackend_=cappedStage;
        size_t index=cappedStage==engine::FailedBackend::Fg?0:cappedStage==engine::FailedBackend::Nr?1:
            cappedStage==engine::FailedBackend::Dlaa?2:cappedStage==engine::FailedBackend::Sr?3:4;
        constexpr const char* names[]{"frame-generation","NR","DLAA","super-resolution","RTX Video HDR"};
        veyra::log::warn("memory",std::format("per-effect cap={}MiB stage={} estimate={}MiB; retrying without this stage; dimensions unchanged",
            desc_.effectVramCapMiB,names[index],effectStageBytes[index]>>20));
        return false;
    }
    if(context_.videoMemoryInfo(budget,usage)){
        veyra::log::info("memory",std::format("graph lower-bound={}MiB budget={}MiB usage={}MiB; SDK allocations additional",estimate>>20,budget>>20,usage>>20));""",
        "KLYSTRAL_EFFECT_MEMORY_CAP_ESTIMATES",
    ),
    "src/pipeline/EnhanceGraph.cpp#removeold": (
        "        const unsigned temporalModels=srEnabled_?unsigned(temporalSrQuality(finalVideoSrQuality(desc_)))+\n"
        "            unsigned(desc_.firstSrRuns(0))+unsigned(desc_.firstSrRuns(engine::kVideoSrFsr))+\n"
        "            unsigned(desc_.firstSrRuns(engine::kVideoSrXess)):0u;\n"
        "        const uint64_t srModels=std::max(1u,unsigned(vfxFinal)+unsigned(vfxFirst)+unsigned(srEnabled_&&ngxVideoSrPass(desc_))+temporalModels);\n"
        "        const uint64_t stagedReserve=stagedSr?((nrEnabled_?(1024ull<<20):0)+\n"
        "            (vfg?uint64_t(workW_)*workH_*128u:0)+srModels*(256ull<<20)):0;\n"
        "        const uint64_t sdkReserve=stagedReserve+dlaaInstances*(256ull<<20);\n",
        "        // SDK reservations are calculated above with the effect-specific estimates.\n",
        "KLYSTRAL_EFFECT_MEMORY_CAP_REMOVE_OLD_RESERVES",
    ),
    "src/engine/EngineController.cpp#notice": (
        'backendRecoveryWarning+=std::format(L"Available video memory is too low; {} was disabled to keep the remaining pipeline running",stage);',
        'backendRecoveryWarning+=std::format(L"The configured or available video-memory limit was exceeded; {} was disabled to keep the remaining pipeline running",stage);',
        "KLYSTRAL_EFFECT_MEMORY_CAP_NOTICE",
    ),
    "tests/unit/RepairContractTests.cpp": (
        "        engine::EnhancementSettings requested;requested.nr=requested.sr=true;requested.multiplier=2;requested.audioOffsetMs=37;",
        """        const std::array<uint64_t,5> capFrameGen{513ull<<20,0,0,0,0};
        const std::array<uint64_t,5> capNr{0,513ull<<20,0,0,0};
        const std::array<uint64_t,5> capBelow{512ull<<20,512ull<<20,0,0,0};
        check(engine::memoryBudgetCapFallback(512ull<<20,true,true,true,true,true,capFrameGen)==engine::FailedBackend::Fg,
              "per-effect cap identifies frame generation without changing other requested stages");
        check(engine::memoryBudgetCapFallback(512ull<<20,false,true,true,true,true,capNr)==engine::FailedBackend::Nr,
              "per-effect cap identifies only the NR stage that exceeds its estimate limit");
        check(engine::memoryBudgetCapFallback(512ull<<20,true,true,false,false,false,capBelow)==engine::FailedBackend::None,
              "per-effect cap allows stages whose estimates are at the configured limit");
        check(engine::memoryBudgetCapFallback(0,true,true,true,true,true,capFrameGen)==engine::FailedBackend::None,
              "Auto cap leaves stage admission to the adapter-budget policy");
        engine::EnhancementSettings requested;requested.nr=requested.sr=true;requested.multiplier=2;requested.audioOffsetMs=37;""",
        "KLYSTRAL_EFFECT_MEMORY_CAP_TESTS",
    ),
}


def apply(root: Path, check: bool) -> list[str]:
    errors: list[str] = []
    for key, (old, new, marker) in PATCHES.items():
        relative = key.split("#", 1)[0]
        path = root / relative
        if not path.is_file():
            errors.append(f"missing source file: {relative}")
            continue
        text = path.read_text(encoding="utf-8-sig")
        if marker in text or (new and new in text):
            continue
        if text.count(old) != 1:
            errors.append(f"{relative}: expected one insertion point for {marker}, found {text.count(old)}")
            continue
        if not check:
            text = text.replace(old, new, 1)
            path.write_text(text, encoding="utf-8", newline="\n")
        elif new and new not in text:
            errors.append(f"{relative}: missing {marker}")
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
    print("PASS  per-effect VRAM limit" if args.check else "APPLIED  per-effect VRAM limit")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
