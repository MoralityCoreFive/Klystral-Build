#!/usr/bin/env python3
"""Expose bounded Auto NR and full-screen VRAM-growth budgets."""
from __future__ import annotations

import argparse
from pathlib import Path


PATCHES = {
    "include/veyra/engine/EngineController.h": [
        (
            "    void setFullscreenMemoryProtection(bool enabled);",
            "    void setFullscreenMemoryProtection(bool enabled);\n    void setAutoNrGpuBudgetPercent(int percent);",
            "KLYSTRAL_AUTO_NR_BUDGET_API",
        ),
        (
            "    std::atomic<bool> fullscreenMemoryProtection_{false};",
            "    std::atomic<bool> fullscreenMemoryProtection_{false};\n    std::atomic<int> autoNrGpuBudgetPercent_{80};",
            "KLYSTRAL_AUTO_NR_BUDGET_STATE",
        ),
        (
            "    std::atomic<int> autoNrGpuBudgetPercent_{80};",
            "    std::atomic<int> autoNrGpuBudgetPercent_{80};\n    std::atomic<int> fullscreenVramGrowthLimitMiB_{0};",
            "KLYSTRAL_VRAM_GROWTH_LIMIT_STATE",
        ),
        (
            "    void setAutoNrGpuBudgetPercent(int percent);",
            "    void setAutoNrGpuBudgetPercent(int percent);\n    void setFullscreenVramGrowthLimitMiB(int mebibytes);",
            "KLYSTRAL_VRAM_GROWTH_LIMIT_API",
        ),
    ],
    "src/engine/EngineController.cpp": [
        (
            "void EngineController::setFullscreenMemoryProtection(bool enabled){\n"
            "    fullscreenMemoryProtection_=enabled;\n"
            "    if(!enabled){std::lock_guard lock(mutex_);snapshot_.vramFullscreenUnsafe=false;}\n"
            "}\n",
            "void EngineController::setFullscreenMemoryProtection(bool enabled){\n"
            "    fullscreenMemoryProtection_=enabled;\n"
            "    if(!enabled){std::lock_guard lock(mutex_);snapshot_.vramFullscreenUnsafe=false;}\n"
            "}\n"
            "void EngineController::setAutoNrGpuBudgetPercent(int percent){\n"
            "    autoNrGpuBudgetPercent_=std::clamp(percent,50,95);\n"
            "}\n",
            "KLYSTRAL_AUTO_NR_BUDGET_SETTER",
        ),
        (
            "void EngineController::setAutoNrGpuBudgetPercent(int percent){\n"
            "    autoNrGpuBudgetPercent_=std::clamp(percent,50,95);\n"
            "}\n",
            "void EngineController::setAutoNrGpuBudgetPercent(int percent){\n"
            "    if(percent==60||percent==70||percent==80||percent==90)autoNrGpuBudgetPercent_=percent;\n"
            "}\n"
            "void EngineController::setFullscreenVramGrowthLimitMiB(int mebibytes){\n"
            "    if(mebibytes==0||mebibytes==512||mebibytes==1024||mebibytes==1536||mebibytes==2048)\n"
            "        fullscreenVramGrowthLimitMiB_=mebibytes;\n"
            "}\n",
            "KLYSTRAL_VRAM_GROWTH_LIMIT_SETTER",
        ),
        (
            "                    const auto timing=frameFlow->snapshot(now,false).enhancementProcessing;\n"
            "                    const double transportFps=activeSource->info().averageFps*playbackRate;\n"
            "                    const double budget=std::isfinite(transportFps)&&transportFps>0?800.0/transportFps:0;",
            "                    const auto timing=frameFlow->snapshot(now,false).enhancementProcessing;\n"
            "                    const double transportFps=activeSource->info().averageFps*playbackRate;\n"
            "                    const int budgetPercent=autoNrGpuBudgetPercent_.load();\n"
            "                    const double budget=std::isfinite(transportFps)&&transportFps>0?(10.0*budgetPercent)/transportFps:0;",
            "KLYSTRAL_AUTO_NR_BUDGET_USE",
        ),
        (
            "                const uint64_t fullscreenLimit=std::max<uint64_t>(512ull<<20,std::min<uint64_t>(2048ull<<20,budget/8));",
            "                const int configuredFullscreenLimitMiB=fullscreenVramGrowthLimitMiB_.load();\n"
            "                const uint64_t fullscreenLimit=configuredFullscreenLimitMiB>0?uint64_t(configuredFullscreenLimitMiB)<<20:\n"
            "                    std::max<uint64_t>(512ull<<20,std::min<uint64_t>(2048ull<<20,budget/8));",
            "KLYSTRAL_FULLSCREEN_VRAM_GROWTH_LIMIT",
        ),
    ],
    "src/ui/bridge/Preferences.cpp": [
        (
            '        {"fullscreenFrameStatsCorner", {0, 3}},',
            '        {"fullscreenFrameStatsCorner", {0, 3}}, {"autoNrBudgetPercent", {60, 90}}, {"fullscreenVramGrowthLimitMiB", {0, 2048}},',
            "KLYSTRAL_AUTO_NR_BUDGET_PREF_RANGE",
        ),
        (
            '        if (key == QLatin1String("liveSubtitleSize") && n != 0 && n < 16) return false;',
            '        if (key == QLatin1String("fullscreenVramGrowthLimitMiB") && n != 0 && n != 512 && n != 1024 && n != 1536 && n != 2048) return false;\n'
            '        if (key == QLatin1String("autoNrBudgetPercent") && n != 60 && n != 70 && n != 80 && n != 90) return false;\n'
            '        if (key == QLatin1String("liveSubtitleSize") && n != 0 && n < 16) return false;',
            "KLYSTRAL_VRAM_GROWTH_LIMIT_VALIDATE",
        ),
        (
            '    if(key==QLatin1String("fullscreenMemoryProtection")){impl_->engine.setFullscreenMemoryProtection(impl_->prefBool("fullscreenMemoryProtection",false));emit snapshotChanged();}',
            '    if(key==QLatin1String("fullscreenMemoryProtection")){impl_->engine.setFullscreenMemoryProtection(impl_->prefBool("fullscreenMemoryProtection",false));emit snapshotChanged();}\n'
            '    if(key==QLatin1String("autoNrBudgetPercent"))impl_->engine.setAutoNrGpuBudgetPercent(impl_->prefs.value(QStringLiteral("autoNrBudgetPercent"),80).toInt());\n'
            '    if(key==QLatin1String("fullscreenVramGrowthLimitMiB"))impl_->engine.setFullscreenVramGrowthLimitMiB(impl_->prefs.value(QStringLiteral("fullscreenVramGrowthLimitMiB"),0).toInt());',
            "KLYSTRAL_AUTO_NR_BUDGET_APPLY",
        ),
    ],
    "src/ui/QmlPlayerBridge.cpp": [
        (
            '    impl_->engine.setFullscreenMemoryProtection(impl_->prefBool("fullscreenMemoryProtection",false));',
            '    impl_->engine.setFullscreenMemoryProtection(impl_->prefBool("fullscreenMemoryProtection",false));\n'
            '    impl_->engine.setAutoNrGpuBudgetPercent(impl_->prefs.value(QStringLiteral("autoNrBudgetPercent"),80).toInt());\n'
            '    impl_->engine.setFullscreenVramGrowthLimitMiB(impl_->prefs.value(QStringLiteral("fullscreenVramGrowthLimitMiB"),0).toInt());',
            "KLYSTRAL_AUTO_NR_BUDGET_INITIALIZE",
        ),
    ],
    "qml/Veyra/SettingsPage.qml": [
        (
            '                        VRow {\n'
            '                            label: qsTr("\u5168\u5C4F\u663E\u5B58\u589E\u957F\u4FDD\u62A4")\n'
            '                            hint: qsTr("\u68C0\u6D4B\u5F02\u5E38\u589E\u957F\u65F6\u81EA\u52A8\u9000\u51FA\u5168\u5C4F；\u9ED8\u8BA4\u5173\u95ED")\n'
            '                            VSwitch {\n'
            '                                objectName: "set-fullscreen-memory-protection"\n'
            '                                checked: !!veyra.preferences.fullscreenMemoryProtection\n'
            '                                onToggled: v => veyra.setPreference("fullscreenMemoryProtection", v)\n'
            '                            }\n'
            '                        }',
            '                        VRow {\n'
            '                            label: qsTr("Automatic NR GPU time budget")\n'
            '                            hint: qsTr("Auto NR reduces its resolution after sustained enhancement time exceeds this share of each source frame interval. Lower values favor steadier playback.")\n'
            '                            VSeg {\n'
            '                                objectName: "set-auto-nr-gpu-budget"\n'
            '                                options: [{id:"60",label:"60%"},{id:"70",label:"70%"},{id:"80",label:"80%"},{id:"90",label:"90%"}]\n'
            '                                current: String(veyra.preferences.autoNrBudgetPercent ?? 80)\n'
            '                                onPicked: id => veyra.setPreference("autoNrBudgetPercent", Number(id))\n'
            '                            }\n'
            '                        }\n'
            '                        VRow {\n'
            '                            label: qsTr("Fullscreen VRAM growth threshold")\n'
            '                            hint: qsTr("When VRAM growth protection is enabled, leave full-screen after unexplained growth exceeds this amount. Auto uses one eighth of the adapter budget, bounded to 512–2048 MiB.")\n'
            '                            VSeg {\n'
            '                                objectName: "set-fullscreen-vram-growth-limit"\n'
            '                                options: [{id:"0",label:qsTr("Auto")},{id:"512",label:"512 MiB"},{id:"1024",label:"1024 MiB"},{id:"1536",label:"1536 MiB"},{id:"2048",label:"2048 MiB"}]\n'
            '                                current: String(veyra.preferences.fullscreenVramGrowthLimitMiB ?? 0)\n'
            '                                onPicked: id => veyra.setPreference("fullscreenVramGrowthLimitMiB", Number(id))\n'
            '                            }\n'
            '                        }\n'
            '                        VRow {\n'
            '                            label: qsTr("Full-screen VRAM growth protection")\n'
            '                            hint: qsTr("Detect sustained unexplained memory growth and leave full-screen; off by default")\n'
            '                            VSwitch {\n'
            '                                objectName: "set-fullscreen-memory-protection"\n'
            '                                checked: !!veyra.preferences.fullscreenMemoryProtection\n'
            '                                onToggled: v => veyra.setPreference("fullscreenMemoryProtection", v)\n'
            '                            }\n'
            '                        }',
            "KLYSTRAL_AUTO_NR_BUDGET_UI",
        ),
    ],
}

REQUIRED = {
    "include/veyra/engine/EngineController.h": [
        "void setAutoNrGpuBudgetPercent(int percent);",
        "void setFullscreenVramGrowthLimitMiB(int mebibytes);",
        "autoNrGpuBudgetPercent_{80};",
        "fullscreenVramGrowthLimitMiB_{0};",
    ],
    "src/engine/EngineController.cpp": [
        "void EngineController::setAutoNrGpuBudgetPercent(int percent){",
        "void EngineController::setFullscreenVramGrowthLimitMiB(int mebibytes){",
        "const int budgetPercent=autoNrGpuBudgetPercent_.load();",
        "(10.0*budgetPercent)/transportFps",
        "const int configuredFullscreenLimitMiB=fullscreenVramGrowthLimitMiB_.load();",
    ],
    "src/ui/bridge/Preferences.cpp": [
        '"autoNrBudgetPercent", {60, 90}',
        '"fullscreenVramGrowthLimitMiB", {0, 2048}',
        'key == QLatin1String("autoNrBudgetPercent") && n != 60',
        'key == QLatin1String("fullscreenVramGrowthLimitMiB") && n != 0',
        'setAutoNrGpuBudgetPercent(impl_->prefs.value(QStringLiteral("autoNrBudgetPercent"),80).toInt())',
        'setFullscreenVramGrowthLimitMiB(impl_->prefs.value(QStringLiteral("fullscreenVramGrowthLimitMiB"),0).toInt())',
    ],
    "src/ui/QmlPlayerBridge.cpp": [
        'setAutoNrGpuBudgetPercent(impl_->prefs.value(QStringLiteral("autoNrBudgetPercent"),80).toInt())',
        'setFullscreenVramGrowthLimitMiB(impl_->prefs.value(QStringLiteral("fullscreenVramGrowthLimitMiB"),0).toInt())',
    ],
    "qml/Veyra/SettingsPage.qml": [
        'objectName: "set-auto-nr-gpu-budget"',
        'objectName: "set-fullscreen-vram-growth-limit"',
        'objectName: "set-fullscreen-memory-protection"',
        'options: [{id:"60",label:"60%"},{id:"70",label:"70%"},{id:"80",label:"80%"},{id:"90",label:"90%"}]',
        'options: [{id:"0",label:qsTr("Auto")},{id:"512",label:"512 MiB"},{id:"1024",label:"1024 MiB"},{id:"1536",label:"1536 MiB"},{id:"2048",label:"2048 MiB"}]',
    ],
}


def apply(root: Path, check_only: bool) -> list[str]:
    errors: list[str] = []
    for relative, replacements in PATCHES.items():
        path = root / relative
        if not path.is_file():
            errors.append(f"missing required source file: {relative}")
            continue
        original = path.read_text(encoding="utf-8-sig")
        updated = original
        if not check_only and all(needle in updated for needle in REQUIRED.get(relative, [])):
            continue
        file_errors: list[str] = []
        for old, new, marker in replacements:
            if marker in updated or new in updated:
                continue
            if updated.count(old) != 1:
                file_errors.append(f"{relative}: expected exactly one insertion point for {marker}, found {updated.count(old)}")
                continue
            updated = updated.replace(old, new, 1)
        errors.extend(file_errors)
        if not check_only and not file_errors and updated != original:
            path.write_text(updated, encoding="utf-8", newline="\n")
    if check_only:
        for relative, required in REQUIRED.items():
            path = root / relative
            if not path.is_file():
                errors.append(f"missing required source file: {relative}")
                continue
            text = path.read_text(encoding="utf-8-sig")
            for needle in required:
                if needle not in text:
                    errors.append(f"{relative}: missing required contract {needle}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.apply == args.check:
        parser.error("select exactly one of --apply or --check")
    errors = apply(args.root.resolve(), args.check)
    if errors:
        for error in errors:
            print("FAIL  " + error)
        return 2
    print(("PASS  " if args.check else "APPLIED  ") + "configurable Auto NR GPU-time budget")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
