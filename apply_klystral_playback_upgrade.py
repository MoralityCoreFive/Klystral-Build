#!/usr/bin/env python3
"""Apply Klystral 0.2.0 playback improvements to an already Klystral-rebranded tree.

The patch intentionally uses the filter backends present in the source: the custom
D3D12 video-processor filter and CPU BWDIF. It does not advertise CUDA/Vulkan paths.
"""
from __future__ import annotations
import argparse
from pathlib import Path

PROJECT_MARKER = "project(klystral VERSION 0.1.0 LANGUAGES C CXX)"
UPGRADED_PROJECT_MARKER = "project(klystral VERSION 0.2.0 LANGUAGES C CXX)"
UPGRADE_MARKER = "KLYSTRAL_PLAYBACK_UPGRADE_020"


def read(root: Path, rel: str) -> str:
    p = root / rel
    if not p.is_file():
        raise RuntimeError(f"missing required file: {rel}")
    return p.read_text(encoding="utf-8")


def write(root: Path, rel: str, content: str) -> None:
    (root / rel).write_text(content, encoding="utf-8", newline="\n")


def replace_once(root: Path, rel: str, old: str, new: str) -> None:
    content = read(root, rel)
    count = content.count(old)
    if count != 1:
        raise RuntimeError(f"{rel}: expected exactly one patch anchor, found {count}: {old[:140]!r}")
    write(root, rel, content.replace(old, new, 1))


def check(root: Path) -> bool:
    rebrand_verifier = read(root, "scripts/klystral-rebrand-check.py")
    checks = {
        "Klystral 0.2.0 project version": UPGRADED_PROJECT_MARKER in read(root, "CMakeLists.txt"),
        # The current rebrand verifier accepts any three-part product version.
        # Requiring the historical CMake marker here made later portable release
        # versions fail even when the checker was correctly updated.
        "in-tree rebrand verifier version": r"project\(klystral VERSION [0-9]+\.[0-9]+\.[0-9]+ LANGUAGES C CXX\)" in rebrand_verifier,
        "deinterlace option types": (root / "include/veyra/media/DeinterlaceOptions.h").is_file(),
        "engine preserves source processing options": "o.deinterlaceOptions=keep->deinterlaceOptions" in read(root, "include/veyra/engine/EngineController.h"),
        "source receives selected mode": "od.deinterlaceOptions=options.deinterlaceOptions" in read(root, "src/engine/EngineController.cpp"),
        "filter has selectable BWDIF options": "send_frame" in read(root, "src/media/FFmpegDeinterlacer.cpp") and "send_field" in read(root, "src/media/FFmpegDeinterlacer.cpp"),
        "film cadence retains input-field metadata": "clock.interlaced" in read(root, "src/media/FFmpegDeinterlacer.cpp"),
        "Film cadence regression fixture": "--film-duration" in read(root, "tests/integration/NetworkInterlaceTests.cpp"),
        "settings expose mode selector": 'set-deinterlace-mode' in read(root, "qml/Veyra/SettingsPage.qml"),
        "regression contract added": "deinterlace options survive controller round trip" in read(root, "tests/unit/UiContractTests.cpp"),
        "upgrade marker in docs": UPGRADE_MARKER in read(root, "docs/KLYSTRAL_PLAYBACK_UPGRADE_020.md"),
    }
    for label, ok in checks.items():
        print(("PASS" if ok else "FAIL") + "  " + label)
    return all(checks.values())


def _apply_in_place(root: Path) -> None:
    cmake = read(root, "CMakeLists.txt")
    if PROJECT_MARKER not in cmake:
        raise RuntimeError("Expected the rebranded Klystral 0.1.0 source baseline")
    if UPGRADED_PROJECT_MARKER in cmake:
        raise RuntimeError("Klystral 0.2.0 playback upgrade already appears to be applied")
    if (root / "include/veyra/media/DeinterlaceOptions.h").exists():
        raise RuntimeError("DeinterlaceOptions.h already exists; refusing to apply twice")
    for rel in (
        "include/veyra/engine/EngineController.h",
        "include/veyra/source/IFrameSource.h",
        "include/veyra/media/FFmpegDeinterlacer.h",
        "src/engine/EngineController.cpp",
        "src/source/MediaFileSource.cpp",
        "src/media/FFmpegDeinterlacer.cpp",
        "src/ui/bridge/Playback.cpp",
        "src/ui/bridge/Preferences.cpp",
        "qml/Veyra/SettingsPage.qml",
        "tests/unit/UiContractTests.cpp",
    ):
        read(root, rel)

    # Shared, validated filter choices. Numeric IDs are persisted in preferences.
    options_header = '''#pragma once
#include <cstdint>

namespace veyra::media {
// Klystral 0.2.0: only backends present in the bundled FFmpeg module are exposed.
enum class DeinterlaceMode : uint8_t {
    Automatic = 0, // Preserve hardware-first behaviour, with CPU BWDIF fallback.
    D3D12 = 1,    // Require the D3D12 video-processor path; do not silently fall back.
    CpuBwdif = 2, // Use software decode and FFmpeg BWDIF.
    Disabled = 3,
};
enum class DeinterlaceOutput : uint8_t {
    Film = 0, // One output frame per input picture (25p/30p cadence).
    Video = 1, // One output frame per field (50p/60p cadence).
};
enum class DeinterlaceParity : uint8_t { Auto = 0, TopFirst = 1, BottomFirst = 2 };
struct DeinterlaceOptions {
    DeinterlaceMode mode = DeinterlaceMode::Automatic;
    DeinterlaceOutput output = DeinterlaceOutput::Video;
    DeinterlaceParity parity = DeinterlaceParity::Auto;
    friend bool operator==(const DeinterlaceOptions&, const DeinterlaceOptions&) = default;
};
} // namespace veyra::media
'''
    write(root, "include/veyra/media/DeinterlaceOptions.h", options_header)

    # Carry the new settings through the player/source boundary.
    replace_once(root, "include/veyra/media/FFmpegDeinterlacer.h",
                 "#include <memory>\n", "#include <memory>\n#include \"veyra/media/DeinterlaceOptions.h\"\n")
    replace_once(root, "include/veyra/media/FFmpegDeinterlacer.h",
                 "bool open(const AVFrame*,const HardwareSurfaceView*,int tbNum,int tbDen,int fpsNum,int fpsDen,std::optional<bool> topFieldFirst={});",
                 "bool open(const AVFrame*,const HardwareSurfaceView*,int tbNum,int tbDen,int fpsNum,int fpsDen,std::optional<bool> topFieldFirst={},DeinterlaceOptions options = {});")
    replace_once(root, "include/veyra/source/IFrameSource.h",
                 "#include \"veyra/media/NetworkSettings.h\"\n",
                 "#include \"veyra/media/NetworkSettings.h\"\n#include \"veyra/media/DeinterlaceOptions.h\"\n")
    replace_once(root, "include/veyra/source/IFrameSource.h",
                 "    bool deinterlace = false; // playback opt-in; unchanged default for offline consumers\n",
                 "    bool deinterlace = false; // playback opt-in; unchanged default for offline consumers\n    media::DeinterlaceOptions deinterlaceOptions; // Klystral: selected backend, output cadence and CPU field order\n")
    replace_once(root, "include/veyra/engine/EngineController.h",
                 "#include \"veyra/media/NetworkSettings.h\"\n",
                 "#include \"veyra/media/NetworkSettings.h\"\n#include \"veyra/media/DeinterlaceOptions.h\"\n")
    replace_once(root, "include/veyra/engine/EngineController.h",
                 "    bool deinterlace=true; // automatic file deinterlace, preserves progressive bypass\n",
                 "    bool deinterlace=true; // automatic file deinterlace, preserves progressive bypass\n    media::DeinterlaceOptions deinterlaceOptions; // Klystral 0.2.0 explicit path/cadence/parity\n")
    replace_once(root, "include/veyra/engine/EngineController.h",
                 "        if(keep){o.deinterlace=keep->deinterlace;",
                 "        if(keep){o.deinterlace=keep->deinterlace;o.deinterlaceOptions=keep->deinterlaceOptions;")

    # Give MediaFileSource the requested options and pass them to the filter.
    replace_once(root, "include/veyra/source/MediaFileSource.h",
                 "    bool deinterlaceEnabled_=true,filterDraining_=false;\n",
                 "    bool deinterlaceEnabled_=true,filterDraining_=false;\n    media::DeinterlaceOptions deinterlaceOptions_{};\n")
    replace_once(root, "src/source/MediaFileSource.cpp",
                 "    deinterlaceEnabled_=desc.deinterlace;filterDraining_=false;closeFieldParser();\n",
                 "    deinterlaceEnabled_=desc.deinterlace;deinterlaceOptions_=desc.deinterlaceOptions;filterDraining_=false;closeFieldParser();\n")
    replace_once(root, "src/source/MediaFileSource.cpp",
                 "if(!deinterlacer_.open(frame,surface,decoder_.frameTimeBaseNum(),decoder_.frameTimeBaseDen(),rate.num,rate.den,topFirst)){",
                 "if(!deinterlacer_.open(frame,surface,decoder_.frameTimeBaseNum(),decoder_.frameTimeBaseDen(),rate.num,rate.den,topFirst,deinterlaceOptions_)){")
    replace_once(root, "src/source/MediaFileSource.cpp",
                 "                    info_.averageFps=av_q2d(rate)*2;info_.nominalRateNum=rate.num*2;info_.nominalRateDen=rate.den;\n",
                 "                    const int outputMultiplier=(deinterlacer_.path()==\"bwdif-software\"&&deinterlaceOptions_.output==media::DeinterlaceOutput::Film)?1:2;\n"
                 "                    info_.averageFps=av_q2d(rate)*outputMultiplier;info_.nominalRateNum=rate.num*outputMultiplier;info_.nominalRateDen=rate.den;\n")
    replace_once(root, "src/source/MediaFileSource.cpp",
                 "                if(const auto pictureRate=deinterlacer_.observedPictureRate();pictureRate>0&&\n"
                 "                        std::abs(info_.averageFps-pictureRate*2)>0.01){\n"
                 "                    const auto rate=av_d2q(pictureRate*2,1000000);\n"
                 "                    log::info(\"deinterlace\",std::format(\"decoded PTS pictureRate={:.3f} progressiveRate={:.3f} prior={:.3f}\",\n"
                 "                        pictureRate,pictureRate*2,info_.averageFps));\n"
                 "                    info_.averageFps=pictureRate*2;info_.nominalRateNum=rate.num;info_.nominalRateDen=rate.den;\n"
                 "                }",
                 "                if(const auto pictureRate=deinterlacer_.observedPictureRate();pictureRate>0){\n"
                 "                    const int multiplier=(info_.deinterlacePath==\"bwdif-software\"&&deinterlaceOptions_.output==media::DeinterlaceOutput::Film)?1:2;\n"
                 "                    const double outputRate=pictureRate*multiplier;\n"
                 "                    if(std::abs(info_.averageFps-outputRate)>0.01){\n"
                 "                        const auto rate=av_d2q(outputRate,1000000);\n"
                 "                        log::info(\"deinterlace\",std::format(\"decoded PTS pictureRate={:.3f} progressiveRate={:.3f} prior={:.3f}\",pictureRate,outputRate,info_.averageFps));\n"
                 "                        info_.averageFps=outputRate;info_.nominalRateNum=rate.num;info_.nominalRateDen=rate.den;\n"
                 "                    }\n"
                 "                }")

    # Make the FFmpeg filter select only a real path. CPU BWDIF supports film/video
    # cadence and explicit field parity; the D3D12 provider remains field-rate.
    replace_once(root, "src/media/FFmpegDeinterlacer.cpp",
                 "bool FFmpegDeinterlacer::open(const AVFrame* frame,const HardwareSurfaceView* surface,int num,int den,int fpsNum,int fpsDen,std::optional<bool> topFieldFirst){",
                 "bool FFmpegDeinterlacer::open(const AVFrame* frame,const HardwareSurfaceView* surface,int num,int den,int fpsNum,int fpsDen,std::optional<bool> topFieldFirst,DeinterlaceOptions options){")
    replace_once(root, "src/media/FFmpegDeinterlacer.cpp",
                 "    const bool hardware=input->format==AV_PIX_FMT_D3D12;\n"
                 "    const char* name=hardware?\"deinterlace_d3d12\":\"bwdif\";\n"
                 "    const char* options=hardware?\"method=default:mode=field:deint=interlaced\":\"mode=send_field:parity=auto:deint=interlaced\";\n"
                 "    AVFilterContext* filter=nullptr;\n"
                 "    if(result>=0)result=a.avfilter_graph_create_filter(&filter,a.avfilter_get_by_name(name),\"deinterlace\",options,nullptr,i.graph);",
                 "    const bool hardware=input->format==AV_PIX_FMT_D3D12;\n"
                 "    if((options.mode==DeinterlaceMode::D3D12&&!hardware)||\n"
                 "       (options.mode==DeinterlaceMode::CpuBwdif&&hardware)){av_frame_free(&input);close();return false;}\n"
                 "    const char* name=hardware?\"deinterlace_d3d12\":\"bwdif\";\n"
                 "    const char* parity=options.parity==DeinterlaceParity::TopFirst?\"tff\":\n"
                 "                       options.parity==DeinterlaceParity::BottomFirst?\"bff\":\"auto\";\n"
                 "    const std::string filterOptions=hardware?\"method=default:mode=field:deint=interlaced\":\n"
                 "        std::format(\"mode={}:parity={}:deint=interlaced\",\n"
                 "            options.output==DeinterlaceOutput::Film?\"send_frame\":\"send_field\",parity);\n"
                 "    AVFilterContext* filter=nullptr;\n"
                 "    if(result>=0)result=a.avfilter_graph_create_filter(&filter,a.avfilter_get_by_name(name),\"deinterlace\",filterOptions.c_str(),nullptr,i.graph);")
    # Include <string> explicitly for filterOptions; source currently uses std::string
    # through other project headers, but do not rely on transitive includes.
    replace_once(root, "src/media/FFmpegDeinterlacer.cpp",
                 "#include <deque>\n", "#include <deque>\n#include <string>\n")
    replace_once(root, "src/media/FFmpegDeinterlacer.cpp",
                 "    AVFrame* output=nullptr;AVBufferRef* bridgeFrames=nullptr;\n",
                 "    AVFrame* output=nullptr;AVBufferRef* bridgeFrames=nullptr;\n    DeinterlaceOutput outputMode=DeinterlaceOutput::Video;\n")
    replace_once(root, "src/media/FFmpegDeinterlacer.cpp",
                 "    struct Clock {int64_t pts,duration;unsigned field=0,fields=1;};\n",
                 "    struct Clock {int64_t pts,duration;unsigned field=0,fields=1;bool interlaced=false;};\n")
    replace_once(root, "src/media/FFmpegDeinterlacer.cpp",
                 "    i.inputTimeBase={num,den};i.inputRate={fpsNum,fpsDen};\n",
                 "    i.inputTimeBase={num,den};i.inputRate={fpsNum,fpsDen};\n    i.outputMode=hardware?DeinterlaceOutput::Video:options.output;\n")
    replace_once(root, "src/media/FFmpegDeinterlacer.cpp",
                 "        clock.pts=input->pts;clock.duration=input->duration;clock.fields=(input->flags&AV_FRAME_FLAG_INTERLACED)?2:1;\n",
                 "        clock.pts=input->pts;clock.duration=input->duration;\n"
                 "        clock.interlaced=(input->flags&AV_FRAME_FLAG_INTERLACED)!=0;\n"
                 "        clock.fields=(clock.interlaced&&i.outputMode==DeinterlaceOutput::Video)?2:1;\n")
    replace_once(root, "src/media/FFmpegDeinterlacer.cpp",
                 "            if(const auto spacing=following?following:preceding;spacing>0&&clock.fields==2){\n",
                 "            if(const auto spacing=following?following:preceding;spacing>0){\n")
    replace_once(root, "src/media/FFmpegDeinterlacer.cpp",
                 "                if(!i.observedPictureTicks)i.observedPictureTicks=spacing;\n",
                 "                if(clock.interlaced&&!i.observedPictureTicks)i.observedPictureTicks=spacing;\n")
    replace_once(root, "src/media/FFmpegDeinterlacer.cpp",
                 "    const bool flagged=(frame->flags&AV_FRAME_FLAG_TOP_FIELD_FIRST)!=0;\n"
                 "    log::info(\"deinterlace\",std::format(\"method={} fieldRate=true inputFps={}/{} outputTimeBase={}/{} topFieldFirst={} gpuPixelReadbacks=0\",\n"
                 "        i.path,fpsNum,fpsDen,i.num,i.den,flagged==topFieldFirst.value_or(flagged)?(flagged?\"flag\":\"no\"):flagged?\"forced-no\":\"forced\"));\n",
                 "    const bool flagged=(frame->flags&AV_FRAME_FLAG_TOP_FIELD_FIRST)!=0;\n"
                 "    log::info(\"deinterlace\",std::format(\"method={} fieldRate={} inputFps={}/{} outputTimeBase={}/{} topFieldFirst={} gpuPixelReadbacks=0\",\n"
                 "        i.path,i.outputMode==DeinterlaceOutput::Video,fpsNum,fpsDen,i.num,i.den,flagged==topFieldFirst.value_or(flagged)?(flagged?\"flag\":\"no\"):flagged?\"forced-no\":\"forced\"));\n")
    # Extend the existing synthetic field-cadence fixture with a Film-cadence
    # fixture; both exercise the real bundled CPU BWDIF implementation.
    replace_once(root, "tests/integration/NetworkInterlaceTests.cpp",
                 "    if(argc==2&&std::wstring_view(argv[1])==L\"--field-duration\"){\n",
                 "    if(argc==2&&(std::wstring_view(argv[1])==L\"--field-duration\"||std::wstring_view(argv[1])==L\"--film-duration\")){\n"
                 "        const bool film=std::wstring_view(argv[1])==L\"--film-duration\";\n")
    replace_once(root, "tests/integration/NetworkInterlaceTests.cpp",
                 "        ok=ok&&filter.open(input,nullptr,1,90000,50,1);\n",
                 "        media::DeinterlaceOptions deinterlaceOptions;\n"
                 "        if(film){deinterlaceOptions.mode=media::DeinterlaceMode::CpuBwdif;deinterlaceOptions.output=media::DeinterlaceOutput::Film;deinterlaceOptions.parity=media::DeinterlaceParity::TopFirst;}\n"
                 "        ok=ok&&filter.open(input,nullptr,1,90000,50,1,std::nullopt,deinterlaceOptions);\n")
    replace_once(root, "tests/integration/NetworkInterlaceTests.cpp",
                 "                ok=ok&&std::abs(offset-n*.02)<.0001;\n",
                 "                ok=ok&&std::abs(offset-n*(film?.04:.02))<.0001;\n"
                 "                ok=ok&&std::abs(output->duration*double(filter.timeBaseNum())/filter.timeBaseDen()-(film?.04:.02))<.0001;\n")
    replace_once(root, "tests/integration/NetworkInterlaceTests.cpp",
                 "        std::cout<<\"Field cadence fixture outputs=\"<<n<<\" picture_fps=\"<<filter.observedPictureRate()<<'\\n';\n"
                 "        return ok&&n==16&&std::abs(filter.observedPictureRate()-25)<.0001?0:1;\n",
                 "        std::cout<<(film?\"Film\":\"Field\")<<\" cadence fixture outputs=\"<<n<<\" picture_fps=\"<<filter.observedPictureRate()<<'\\n';\n"
                 "        return ok&&n==(film?8:16)&&std::abs(filter.observedPictureRate()-25)<.0001?0:1;\n")

    # Route user choice into the source open description. Explicit CPU/GPU choices
    # override the generic decode selector for this file only.
    replace_once(root, "src/engine/EngineController.cpp",
                 """const auto& si=activeSource->info();if(si.deinterlaced)snapshot_.sourceNotice+=std::format(L"{}\u53BB\u9694\u884C：{} · {:.3f}i → {:.3f}p",snapshot_.sourceNotice.empty()?L"":L" · ",si.deinterlacePath=="d3d12-video-processor"?L"GPU":L"\u517C\u5BB9\u8F6F\u89E3",si.averageFps*0.5,si.averageFps);} """.lstrip().rstrip(),
                 """const auto& si=activeSource->info();if(si.deinterlaced){
                      const bool film=si.deinterlacePath=="bwdif-software"&&options.deinterlaceOptions.output==media::DeinterlaceOutput::Film;
                      const double inputFps=film?si.averageFps:si.averageFps*0.5;
                      snapshot_.sourceNotice+=std::format(L"{}\u53BB\u9694\u884C：{} · {:.3f}i → {:.3f}p",snapshot_.sourceNotice.empty()?L"":L" · ",si.deinterlacePath=="d3d12-video-processor"?L"GPU":L"\u517C\u5BB9\u8F6F\u89E3",inputFps,si.averageFps);
                  }}""")
    replace_once(root, "src/engine/EngineController.cpp",
                 "                od.deinterlace=options.deinterlace;\n",
                 "                od.deinterlace=options.deinterlace&&options.deinterlaceOptions.mode!=media::DeinterlaceMode::Disabled;\n"
                 "                od.deinterlaceOptions=options.deinterlaceOptions;\n")
    replace_once(root, "src/engine/EngineController.cpp",
                 "                od.preferHardwareDecode=!(options.softwareDecode&&(!isCapture||options.captureReplayForTest));\n"
                 "                od.requireHardwareDecode=options.hardwareDecodeOnly&&!options.softwareDecode&&!isCapture&&!isImage; // stills have no hardware decoder\n",
                 "                const bool cpuDeinterlace=od.deinterlace&&!isCapture&&!isImage&&options.deinterlaceOptions.mode==media::DeinterlaceMode::CpuBwdif;\n"
                 "                const bool gpuDeinterlace=od.deinterlace&&!isCapture&&!isImage&&options.deinterlaceOptions.mode==media::DeinterlaceMode::D3D12;\n"
                 "                od.preferHardwareDecode=gpuDeinterlace||!( (options.softwareDecode||cpuDeinterlace)&&(!isCapture||options.captureReplayForTest));\n"
                 "                od.requireHardwareDecode=gpuDeinterlace||(options.hardwareDecodeOnly&&!options.softwareDecode&&!cpuDeinterlace&&!isCapture&&!isImage); // stills have no hardware decoder\n")

    # Preserve legacy profiles while introducing new preference keys. Missing new
    # key maps the old boolean to Automatic or Disabled.
    replace_once(root, "src/ui/bridge/Playback.cpp",
                 "#include <regex>\n", "#include <regex>\n#include <algorithm>\n")
    replace_once(root, "src/ui/bridge/Playback.cpp",
                 "    options.deinterlace=deinterlaceAvailable()&&impl_->prefBool(\"deinterlace\",true);\n",
                 "    const int savedDeinterlaceMode=impl_->prefInt(\"deinterlaceMode\",impl_->prefBool(\"deinterlace\",true)?0:3);\n"
                 "    options.deinterlaceOptions.mode=static_cast<media::DeinterlaceMode>(std::clamp(savedDeinterlaceMode,0,3));\n"
                 "    options.deinterlaceOptions.output=static_cast<media::DeinterlaceOutput>(std::clamp(impl_->prefInt(\"deinterlaceOutput\",1),0,1));\n"
                 "    options.deinterlaceOptions.parity=static_cast<media::DeinterlaceParity>(std::clamp(impl_->prefInt(\"deinterlaceParity\",0),0,2));\n"
                 "    options.deinterlace=deinterlaceAvailable()&&options.deinterlaceOptions.mode!=media::DeinterlaceMode::Disabled;\n")
    replace_once(root, "src/ui/bridge/Preferences.cpp",
                 '        {"replaySeconds", {15, 600}},\n',
                 '        {"replaySeconds", {15, 600}},\n'
                 '        // Klystral 0.2.0: mode 0 auto, 1 D3D12, 2 CPU BWDIF, 3 off.\n'
                 '        {"deinterlaceMode", {0, 3}}, {"deinterlaceOutput", {0, 1}}, {"deinterlaceParity", {0, 2}},\n')

    # Replace the opaque toggle with transparent backend/cadence controls.
    old_qml = '''                        VRow {
                            label: qsTr("\u81EA\u52A8\u53BB\u9694\u884C")
                            hint: veyra.deinterlaceAvailable ? qsTr("\u53EA\u5904\u7406\u6807\u8BB0\u4E3A\u9694\u884C\u7684\u89C6\u9891，\u4F18\u5148\u4F7F\u7528 GPU；\u8F6F\u89E3\u4F7F\u7528\u517C\u5BB9\u7B97\u6CD5。\u4E0B\u6B21\u6253\u5F00\u89C6\u9891\u751F\u6548。") : qsTr("\u5F53\u524D\u8F6F\u4EF6\u5305\u672A\u5305\u542B\u53BB\u9694\u884C\u7EC4\u4EF6")
                            VSwitch { enabled: veyra.deinterlaceAvailable; checked: veyra.preferences.deinterlace !== false; onToggled: checked => veyra.setPreference("deinterlace",checked) }
                        }
'''
    new_qml = '''                        // Klystral 0.2.0: visible backend choice, using only compiled filters.
                        VRow {
                            label: qsTr("\u9694\u884C\u5904\u7406\u65B9\u5F0F")
                            hint: veyra.deinterlaceAvailable
                                  ? qsTr("\u53EA\u5904\u7406\u88AB\u6807\u8BB0\u4E3A\u9694\u884C\u7684\u89C6\u9891。\u81EA\u52A8\u4FDD\u7559\u539F\u6709\u786C\u4EF6\u4F18\u5148\u7B56\u7565；GPU \u5F3A\u5236\u4F7F\u7528 D3D12 \u89C6\u9891\u5904\u7406\u5668；CPU \u4F7F\u7528 BWDIF。\u4E0B\u6B21\u6253\u5F00\u89C6\u9891\u751F\u6548。")
                                  : qsTr("\u5F53\u524D\u8F6F\u4EF6\u5305\u6CA1\u6709\u53EF\u7528\u7684\u53BB\u9694\u884C\u6EE4\u955C\u6A21\u5757")
                            VSelect {
                                objectName: "set-deinterlace-mode"
                                enabled: veyra.deinterlaceAvailable
                                implicitWidth: 210
                                options: [
                                    { id: "0", label: qsTr("\u81EA\u52A8（\u63A8\u8350）") },
                                    { id: "1", label: qsTr("GPU · D3D12") },
                                    { id: "2", label: qsTr("CPU · BWDIF") },
                                    { id: "3", label: qsTr("\u5173\u95ED") }
                                ]
                                value: (options.find(o => o.id === String(veyra.preferences.deinterlaceMode === undefined
                                    ? (veyra.preferences.deinterlace === false ? 3 : 0)
                                    : veyra.preferences.deinterlaceMode)) || options[0]).label
                                onPicked: id => veyra.setPreference("deinterlaceMode", Number(id))
                            }
                        }
                        VRow {
                            visible: Number(veyra.preferences.deinterlaceMode === undefined
                                ? (veyra.preferences.deinterlace === false ? 3 : 0)
                                : veyra.preferences.deinterlaceMode) === 0 || Number(veyra.preferences.deinterlaceMode) === 2
                            label: qsTr("BWDIF \u8F93\u51FA\u5E27\u7387")
                            hint: qsTr("\u4EC5\u7528\u4E8E CPU BWDIF（\u5305\u62EC\u81EA\u52A8\u6A21\u5F0F\u56DE\u9000\u5230\u8F6F\u89E3\u65F6）：\u7535\u5F71\u6A21\u5F0F\u4FDD\u7559 25p/30p；\u89C6\u9891\u6A21\u5F0F\u8F93\u51FA 50p/60p。D3D12 \u8DEF\u5F84\u56FA\u5B9A\u4E3A\u573A\u7387\u8F93\u51FA。")
                            VSeg {
                                objectName: "set-deinterlace-output"
                                options: [{ id: "0", label: qsTr("\u7535\u5F71 25p/30p") }, { id: "1", label: qsTr("\u89C6\u9891 50p/60p") }]
                                current: String(veyra.preferences.deinterlaceOutput === undefined ? 1 : veyra.preferences.deinterlaceOutput)
                                onPicked: id => veyra.setPreference("deinterlaceOutput", Number(id))
                            }
                        }
                        VRow {
                            visible: Number(veyra.preferences.deinterlaceMode === undefined
                                ? (veyra.preferences.deinterlace === false ? 3 : 0)
                                : veyra.preferences.deinterlaceMode) === 0 || Number(veyra.preferences.deinterlaceMode) === 2
                            label: qsTr("BWDIF \u573A\u987A\u5E8F")
                            hint: qsTr("\u81EA\u52A8\u68C0\u6D4B\u9002\u7528\u4E8E\u5927\u591A\u6570\u7D20\u6750；\u53EA\u6709\u753B\u9762\u51FA\u73B0\u68B3\u9F7F\u6216\u6296\u52A8\u65F6\u624D\u624B\u52A8\u6307\u5B9A。")
                            VSeg {
                                objectName: "set-deinterlace-parity"
                                options: [{ id: "0", label: qsTr("\u81EA\u52A8") }, { id: "1", label: qsTr("\u4E0A\u573A\u4F18\u5148") }, { id: "2", label: qsTr("\u4E0B\u573A\u4F18\u5148") }]
                                current: String(veyra.preferences.deinterlaceParity === undefined ? 0 : veyra.preferences.deinterlaceParity)
                                onPicked: id => veyra.setPreference("deinterlaceParity", Number(id))
                            }
                        }
'''
    replace_once(root, "qml/Veyra/SettingsPage.qml", old_qml, new_qml)

    # Pure controller round-trip contract: this catches the previous lost-toggle bug.
    replace_once(root, "tests/unit/UiContractTests.cpp",
                 "    using pipeline::ResolutionPlan;using pipeline::NrSizePolicy;using pipeline::Extent;\n",
                 "    using pipeline::ResolutionPlan;using pipeline::NrSizePolicy;using pipeline::Extent;\n"
                 "    {\n"
                 "        engine::PlayerOptions original;original.deinterlace=false;\n"
                 "        original.deinterlaceOptions.mode=media::DeinterlaceMode::CpuBwdif;\n"
                 "        original.deinterlaceOptions.output=media::DeinterlaceOutput::Film;\n"
                 "        original.deinterlaceOptions.parity=media::DeinterlaceParity::BottomFirst;\n"
                 "        const auto rebuilt=engine::PlayerOptions::from(original.snapshot(),std::nullopt,&original);\n"
                 "        require(!rebuilt.deinterlace,\"deinterlace disabled preference survives controller round trip\");\n"
                 "        require(rebuilt.deinterlaceOptions==original.deinterlaceOptions,\"deinterlace options survive controller round trip\");\n"
                 "    }\n")

    marker_doc = f'''# Klystral 0.2.0 — playback control upgrade

<!-- {UPGRADE_MARKER} -->

## What changed

Klystral replaces the single opaque automatic deinterlacing switch with an explicit selector:

| Choice | Actual processing path | Behaviour |
|---|---|---|
| Automatic (default) | Existing hardware-first path | Uses the D3D12 video-processor filter for compatible hardware-decoded frames; otherwise uses CPU BWDIF. |
| GPU · D3D12 | `deinterlace_d3d12` | Requires the D3D12 hardware surface path. It fails clearly rather than silently changing to CPU. The existing provider emits field-rate output. |
| CPU · BWDIF | FFmpeg `bwdif` | Forces software decode for this source and offers Film (`send_frame`) or Video (`send_field`) cadence plus Auto/TFF/BFF parity. These BWDIF controls also apply when Automatic falls back to the software filter. |
| Off | None | Passes frames through unchanged. |

The selector only processes frames flagged as interlaced, retaining the previous progressive-frame bypass. The old `deinterlace` preference is migrated logically: an old `false` becomes Off; an old `true` becomes Automatic. The preference is also now copied by `PlayerOptions::from()`, fixing a lost-setting path during engine option reconstruction.

## Why CUDA and Vulkan are not listed

The source currently loads an optional `avfilter-12.dll` exposing the custom D3D12 video-processor filter and `bwdif`. The checked-in build and notices do not provide `bwdif_cuda`, `bwdif_vulkan`, or an NVDEC adaptive deinterlacer. Klystral does not present unavailable backends as working features. Those can be added after the matching FFmpeg builds, runtime deployment, format negotiation and hardware regression tests exist.

## Validation required on Windows

The patch adds a unit-level round-trip regression for the deinterlace preference and its settings. It has **not** been compiled against the full application or exercised against a physical D3D12 device in this environment.

Before shipping a Klystral binary, run the normal Release build and test suite, then verify with short 1080i and 576i fixtures:

1. Automatic mode with hardware decode enabled and disabled.
2. GPU · D3D12 with a compatible NVIDIA/AMD/Intel D3D12 decoder, and a clear rejection when the surface path is unavailable.
3. CPU · BWDIF in Film and Video cadence, with Auto/TFF/BFF fixtures.
4. Seeking, pause/resume, looping, short files and EOF tail drain in every active mode.
5. Settings persistence across restart and the Off mode surviving a full `EngineController::open()` rebuild.

Do not claim a universal quality or performance improvement from the selector alone; compare cadence, combing, motion and end-to-end latency on real interlaced sources.
'''
    write(root, "docs/KLYSTRAL_PLAYBACK_UPGRADE_020.md", marker_doc)

    readme = read(root, "README.md")
    if "Klystral 0.2.0 playback controls" not in readme:
        anchor = "## Build status\n"
        insert = "## Klystral 0.2.0 playback controls\n\nSee [the deinterlacing upgrade and validation checklist](docs/KLYSTRAL_PLAYBACK_UPGRADE_020.md). The new selector exposes Automatic, GPU D3D12, CPU BWDIF and Off; Film/Video cadence and field parity are available for CPU BWDIF, including the automatic software fallback.\n\n"
        if readme.count(anchor) != 1:
            raise RuntimeError("README.md: could not locate the Build status heading")
        readme = readme.replace(anchor, insert + anchor, 1)
        readme = readme.replace("This source fork is **Klystral 0.1.0**.", "This source fork is **Klystral 0.2.0**.")
        write(root, "README.md", readme)

    # Advance the product version and keep the in-tree verifier/documents aligned.
    replace_once(root, "CMakeLists.txt", PROJECT_MARKER, UPGRADED_PROJECT_MARKER)
    checker = root / "scripts/klystral-rebrand-check.py"
    if checker.is_file():
        data = checker.read_text(encoding="utf-8")
        if PROJECT_MARKER in data:
            write(root, "scripts/klystral-rebrand-check.py", data.replace(PROJECT_MARKER, UPGRADED_PROJECT_MARKER))
    fork_doc = root / "docs/KLYSTRAL_FORK.md"
    if fork_doc.is_file():
        data = fork_doc.read_text(encoding="utf-8").replace("Fork product version: `0.1.0`", "Fork product version: `0.2.0`")
        write(root, "docs/KLYSTRAL_FORK.md", data)



def apply(root: Path) -> None:
    # Keep the working tree unchanged if any revision-specific anchor does not
    # match. This matters because patch application is intentionally fail-closed.
    touched = (
        "CMakeLists.txt", "README.md", "docs/KLYSTRAL_FORK.md",
        "docs/KLYSTRAL_PLAYBACK_UPGRADE_020.md",
        "scripts/klystral-rebrand-check.py",
        "include/veyra/media/DeinterlaceOptions.h",
        "include/veyra/engine/EngineController.h",
        "include/veyra/source/IFrameSource.h",
        "include/veyra/media/FFmpegDeinterlacer.h",
        "include/veyra/source/MediaFileSource.h",
        "src/engine/EngineController.cpp",
        "src/source/MediaFileSource.cpp",
        "src/media/FFmpegDeinterlacer.cpp",
        "src/ui/bridge/Playback.cpp",
        "src/ui/bridge/Preferences.cpp",
        "qml/Veyra/SettingsPage.qml",
        "tests/unit/UiContractTests.cpp",
        "tests/integration/NetworkInterlaceTests.cpp",
    )
    before = {}
    for rel in touched:
        path = root / rel
        before[rel] = path.read_bytes() if path.is_file() else None
    try:
        _apply_in_place(root)
    except Exception:
        for rel, contents in before.items():
            path = root / rel
            if contents is None:
                path.unlink(missing_ok=True)
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(contents)
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True, help="Path to an already rebranded Klystral source tree")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--apply", action="store_true", help="Apply the playback upgrade")
    group.add_argument("--check", action="store_true", help="Check that the upgrade is present")
    args = parser.parse_args()
    root = args.root.resolve()
    if not root.is_dir():
        parser.error("--root must be an existing directory")
    try:
        if args.apply:
            apply(root)
        return 0 if check(root) else 2
    except Exception as exc:
        message = str(exc).encode("ascii", "backslashreplace").decode("ascii")
        print(f"ERROR: {message}")
        return 2

if __name__ == "__main__":
    raise SystemExit(main())

