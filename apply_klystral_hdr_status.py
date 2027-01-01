#!/usr/bin/env python3
"""Expose the playback display's live Windows HDR state and recovery actions."""
from __future__ import annotations

import argparse
from pathlib import Path


HDR_OUTPUT_ROW = (
    '                        VRow {\n'
    '                            label: qsTr("HDR \u8F93\u51FA\u683C\u5F0F")\n'
    '                            hint: qsTr("HDR10\uFF08\u63A8\u8350\uFF0C\u517C\u5BB9\u5168\u90E8\u8865\u5E27\uFF09\uFF1B\u9AD8\u7CBE\u5EA6\u6D6E\u70B9\u4EC5\u7528\u4E8E\u65E0\u8865\u5E27\u7CBE\u7EC6\u8C03\u8272\uFF0C\u5747\u9700\u5F00\u542F Windows HDR")\n'
    '                            VSeg { options: [{id:"0",label:"HDR10"},{id:"1",label:qsTr("\u9AD8\u7CBE\u5EA6\u6D6E\u70B9")}]; current: String(veyra.hdrOutputMode); onPicked: id => veyra.hdrOutputMode = Number(id) }\n'
    '                        }'
)

HDR_STATUS_ROW = (
    '                        VRow {\n'
    '                            objectName: "settings-windows-hdr-status"\n'
    '                            label: qsTr("Windows HDR \u72B6\u6001")\n'
    '                            hint: !veyra.hdrDisplayInfo.hdrStatusKnown\n'
    '                                ? qsTr("\u6B63\u5728\u68C0\u6D4B\u5F53\u524D\u64AD\u653E\u663E\u793A\u5668\u7684 Windows HDR \u72B6\u6001…")\n'
    '                                : veyra.hdrDisplayInfo.hdrActive\n'
    '                                    ? qsTr("\u5DF2\u542F\u7528：HDR \u89C6\u9891\u4E0E\u5E27\u751F\u6210\u53EF\u4EE5\u4F7F\u7528 HDR \u8F93\u51FA。")\n'
    '                                    : qsTr("\u5DF2\u5173\u95ED：HDR \u89C6\u9891\u4F1A\u6620\u5C04\u4E3A SDR。\u8BF7\u5728 Windows \u8BBE\u7F6E → \u7CFB\u7EDF → \u663E\u793A\u4E2D\u542F\u7528“\u4F7F\u7528 HDR”。")\n'
    '                            value: !veyra.hdrDisplayInfo.hdrStatusKnown ? qsTr("\u68C0\u6D4B\u4E2D")\n'
    '                                : veyra.hdrDisplayInfo.hdrActive ? qsTr("\u5DF2\u542F\u7528") : qsTr("\u5DF2\u5173\u95ED")\n'
    '                            RowLayout {\n'
    '                                spacing: 6\n'
    '                                VButton { text: qsTr("\u5237\u65B0\u72B6\u6001"); onClicked: veyra.recheckDisplay() }\n'
    '                                VButton { text: qsTr("\u6253\u5F00 Windows \u663E\u793A\u8BBE\u7F6E"); onClicked: Qt.openUrlExternally("ms-settings:display") }\n'
    '                            }\n'
    '                        }'
)

DISPLAY_SERVICE_HEADER_OLD = '    uint64_t invalidate(const char* reason);\n    uint64_t generation()const;'
DISPLAY_SERVICE_HEADER_NEW = (
    '    uint64_t invalidate(const char* reason);\n'
    '    uint64_t generation()const;\n'
    '    // DXGI factories become stale when Advanced Color capabilities change.\n'
    '    // Call on the playback worker, never from a QML binding.\n'
    '    bool refreshIfDxgiFactoryStale();'
)
DISPLAY_SERVICE_TEST_CTOR_OLD = (
    '    DisplayStateService(Query,MonitorOf,std::chrono::milliseconds retryDelay=std::chrono::seconds(2));'
)
DISPLAY_SERVICE_TEST_CTOR_NEW = (
    '    using FactoryStaleProbe=std::function<bool()>;\n'
    '    DisplayStateService(Query,MonitorOf,std::chrono::milliseconds retryDelay=std::chrono::seconds(2),\n'
    '                        FactoryStaleProbe factoryStaleProbe={});'
)
DISPLAY_SERVICE_MEMBER_OLD = '    std::chrono::milliseconds retryDelay_;\n    mutable std::mutex mutex_;'
DISPLAY_SERVICE_MEMBER_NEW = (
    '    std::chrono::milliseconds retryDelay_;\n'
    '    FactoryStaleProbe factoryStaleProbe_;\n'
    '    mutable std::mutex mutex_;'
)
DISPLAY_SERVICE_INCLUDE_OLD = '#include <algorithm>\n#include <exception>'
DISPLAY_SERVICE_INCLUDE_NEW = '#include <algorithm>\n#include <dxgi1_6.h>\n#include <wrl/client.h>\n#include <exception>'
DISPLAY_SERVICE_FACTORY_OLD = (
    'std::string monitorName(HMONITOR monitor){return std::format("0x{:X}",reinterpret_cast<uintptr_t>(monitor));}\n}'
)
DISPLAY_SERVICE_FACTORY_NEW = (
    'std::string monitorName(HMONITOR monitor){return std::format("0x{:X}",reinterpret_cast<uintptr_t>(monitor));}\n'
    '// KLYSTRAL_DXGI_COLOR_CAPABILITY_WATCH\n'
    '// A windowed Win32 app cannot rely on WM_DISPLAYCHANGE for Windows HDR\n'
    '// toggles. IsCurrent is a cheap read; a stale factory requires a fresh\n'
    '// output description before the next graph chooses SDR or HDR.\n'
    'bool dxgiFactoryStale(){\n'
    '    static std::mutex probeMutex;\n'
    '    static Microsoft::WRL::ComPtr<IDXGIFactory1> factory;\n'
    '    std::lock_guard lock(probeMutex);\n'
    '    if(!factory){\n'
    '        if(FAILED(CreateDXGIFactory1(IID_PPV_ARGS(factory.GetAddressOf()))))\n'
    '            veyra::log::warn("display-color","DXGI factory creation failed; retaining the last known display state");\n'
    '        return false;\n'
    '    }\n'
    '    if(factory->IsCurrent())return false;\n'
    '    Microsoft::WRL::ComPtr<IDXGIFactory1> fresh;\n'
    '    if(SUCCEEDED(CreateDXGIFactory1(IID_PPV_ARGS(fresh.GetAddressOf()))))factory=std::move(fresh);\n'
    '    else{factory.Reset();veyra::log::warn("display-color","DXGI factory refresh failed; retrying on the next check");}\n'
    '    return true;\n'
    '}\n'
    '}'
)
DISPLAY_SERVICE_CTOR_OLD = (
    'DisplayStateService::DisplayStateService()\n'
    '    :DisplayStateService(&DisplayStateService::queryDisplayState,[](HWND window){return MonitorFromWindow(window,MONITOR_DEFAULTTONEAREST);}){}\n'
    'DisplayStateService::DisplayStateService(Query query,MonitorOf monitorOf,std::chrono::milliseconds retryDelay)\n'
    '    :query_(std::move(query)),monitorOf_(std::move(monitorOf)),retryDelay_(retryDelay){}'
)
DISPLAY_SERVICE_CTOR_NEW = (
    'DisplayStateService::DisplayStateService()\n'
    '    :DisplayStateService(&DisplayStateService::queryDisplayState,[](HWND window){return MonitorFromWindow(window,MONITOR_DEFAULTTONEAREST);},\n'
    '                         std::chrono::seconds(2),&dxgiFactoryStale){}\n'
    'DisplayStateService::DisplayStateService(Query query,MonitorOf monitorOf,std::chrono::milliseconds retryDelay,FactoryStaleProbe factoryStaleProbe)\n'
    '    :query_(std::move(query)),monitorOf_(std::move(monitorOf)),retryDelay_(retryDelay),factoryStaleProbe_(std::move(factoryStaleProbe)){}\n'
    'bool DisplayStateService::refreshIfDxgiFactoryStale(){\n'
    '    if(!factoryStaleProbe_||!factoryStaleProbe_())return false;\n'
    '    invalidate("dxgi-factory-stale");\n'
    '    return true;\n'
    '}'
)
ENGINE_HDR_CHECK_OLD = (
    '                if((gd.hdrInput||options.settings.videoHdr.enabled)&&GetTickCount64()-hdrDisplayCheck>250){\n'
    '                    hdrDisplayCheck=GetTickCount64();\n'
    '                    const HMONITOR target=displayStates_.monitorOf(window);\n'
    '                    if(const auto known=displayStates_.state(target);known&&known->serial!=hdrDisplaySerial){'
)
ENGINE_HDR_CHECK_NEW = (
    '                if(GetTickCount64()-hdrDisplayCheck>250){\n'
    '                    hdrDisplayCheck=GetTickCount64();\n'
    '                    // KLYSTRAL_DXGI_HDR_REFRESH: detect HDR capability toggles\n'
    '                    // even when Windows sends no display-change message.\n'
    '                    if(displayStates_.refreshIfDxgiFactoryStale())displayStates_.request(window,"dxgi-factory-stale");\n'
    '                    if(gd.hdrInput||options.settings.videoHdr.enabled){\n'
    '                    displayStates_.request(window,"hdr-monitor");\n'
    '                    const HMONITOR target=displayStates_.monitorOf(window);\n'
    '                    if(const auto known=displayStates_.state(target);known&&known->serial!=hdrDisplaySerial){'
)
ENGINE_HDR_CHECK_END_OLD = (
    '                        if(native!=gd.hdrOutput){std::lock_guard lock(mutex_);if(desired_.revision==options.settings.revision){desired_.revision=++nextRevision_;snapshot_.desired=desired_;snapshot_.applying=true;}}\n'
    '                    }\n'
    '                }\n'
    '                if(audioStarted)publishAudioStatus();'
)
ENGINE_HDR_CHECK_END_NEW = (
    '                        if(native!=gd.hdrOutput){std::lock_guard lock(mutex_);if(desired_.revision==options.settings.revision){desired_.revision=++nextRevision_;snapshot_.desired=desired_;snapshot_.applying=true;}}\n'
    '                    }\n'
    '                    }\n'
    '                }\n'
    '                if(audioStarted)publishAudioStatus();'
)
HDR_FACTORY_TEST_OLD = '        // Destruction waits for the running driver call, never for the queue.'
HDR_FACTORY_TEST_NEW = (
    '        // A stale DXGI factory starts a new display generation exactly once.\n'
    '        {\n'
    '            std::atomic<bool> staleFactory{false};\n'
    '            DisplayStateService service(fakeQuery,monitorOf,std::chrono::milliseconds(50),\n'
    '                [&]{return staleFactory.exchange(false);});\n'
    '            service.request(windowA,"initial");auto initial=service.wait(monitorA,std::chrono::milliseconds(500));\n'
    '            const auto generation=service.generation();\n'
    '            staleFactory=true;\n'
    '            check(initial&&service.refreshIfDxgiFactoryStale()&&service.generation()==generation+1,\n'
    '                  "stale DXGI factory invalidates cached HDR capabilities");\n'
    '            check(!service.refreshIfDxgiFactoryStale()&&service.generation()==generation+1,\n'
    '                  "unchanged DXGI factory never starts a polling loop");\n'
    '            service.request(windowA,"dxgi-factory-stale");\n'
    '            auto refreshed=service.wait(monitorA,std::chrono::milliseconds(500));\n'
    '            check(refreshed&&refreshed->generation==generation+1,\n'
    '                  "stale DXGI factory re-queries the active monitor");\n'
    '        }\n'
    '        // Destruction waits for the running driver call, never for the queue.'
)

PATCHES = {
    "src/ui/bridge/Enhancement.cpp#state": (
        '    return {{"valid",c.peakValid},{"plausible",c.peakPlausible},{"peakNits",int(c.peakNits)},',
        '    return {{"valid",c.peakValid},{"plausible",c.peakPlausible},{"hdrStatusKnown",c.hdr.has_value()},{"hdrActive",c.hdr.value_or(false)},{"peakNits",int(c.peakNits)},',
        "KLYSTRAL_HDR_DISPLAY_STATE_UI",
    ),
    "qml/Veyra/SettingsPage.qml#status": (
        HDR_OUTPUT_ROW,
        HDR_OUTPUT_ROW + "\n" + HDR_STATUS_ROW,
        "KLYSTRAL_HDR_DISPLAY_STATUS_ROW",
    ),
    "include/veyra/engine/DisplayStateService.h#factory-api": (
        DISPLAY_SERVICE_HEADER_OLD, DISPLAY_SERVICE_HEADER_NEW, "KLYSTRAL_DXGI_FACTORY_API",
    ),
    "include/veyra/engine/DisplayStateService.h#factory-constructor": (
        DISPLAY_SERVICE_TEST_CTOR_OLD, DISPLAY_SERVICE_TEST_CTOR_NEW, "KLYSTRAL_DXGI_FACTORY_TEST_INJECTION",
    ),
    "include/veyra/engine/DisplayStateService.h#factory-member": (
        DISPLAY_SERVICE_MEMBER_OLD, DISPLAY_SERVICE_MEMBER_NEW, "KLYSTRAL_DXGI_FACTORY_MEMBER",
    ),
    "src/engine/DisplayStateService.cpp#include": (
        DISPLAY_SERVICE_INCLUDE_OLD, DISPLAY_SERVICE_INCLUDE_NEW, "KLYSTRAL_DXGI_FACTORY_INCLUDE",
    ),
    "src/engine/DisplayStateService.cpp#factory": (
        DISPLAY_SERVICE_FACTORY_OLD, DISPLAY_SERVICE_FACTORY_NEW, "KLYSTRAL_DXGI_COLOR_CAPABILITY_WATCH",
    ),
    "src/engine/DisplayStateService.cpp#constructor": (
        DISPLAY_SERVICE_CTOR_OLD, DISPLAY_SERVICE_CTOR_NEW, "KLYSTRAL_DXGI_FACTORY_CONSTRUCTOR",
    ),
    "src/engine/EngineController.cpp#hdr-check-begin": (
        ENGINE_HDR_CHECK_OLD, ENGINE_HDR_CHECK_NEW, "KLYSTRAL_DXGI_HDR_REFRESH",
    ),
    "src/engine/EngineController.cpp#hdr-check-end": (
        ENGINE_HDR_CHECK_END_OLD, ENGINE_HDR_CHECK_END_NEW, "KLYSTRAL_DXGI_HDR_CHECK_END",
    ),
    "tests/unit/AsyncDisplayQueryTests.cpp#factory": (
        HDR_FACTORY_TEST_OLD, HDR_FACTORY_TEST_NEW, "KLYSTRAL_DXGI_FACTORY_TEST",
    ),
}


def apply(root: Path, check: bool) -> list[str]:
    errors: list[str] = []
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
    print("PASS  Klystral live Windows HDR status and recovery actions")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
