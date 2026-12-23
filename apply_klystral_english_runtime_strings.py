#!/usr/bin/env python3
"""Translate all active Chinese UI/runtime strings and rebrand visible Veyra traces."""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path


REWRITES = {
    "include/veyra/base/LauncherDiagnostics.h": [
        ("\u8BF7\u5C06 Veyra \u653E\u5728\u666E\u901A\u7684\u672C\u5730\u6587\u4EF6\u5939\u4E2D。", "\u8BF7\u5C06 Klystral \u653E\u5728\u666E\u901A\u7684\u672C\u5730\u6587\u4EF6\u5939\u4E2D。"),
        ("\u8BF7\u68C0\u67E5 Veyra \u6587\u4EF6\u5939\u7684\u8BBF\u95EE\u6743\u9650。", "\u8BF7\u68C0\u67E5 Klystral \u6587\u4EF6\u5939\u7684\u8BBF\u95EE\u6743\u9650。"),
    ],
    "src/base/Log.cpp": [
        ("Veyra \u672C\u5730\u8BCA\u65AD（\u590D\u5236\u524D\u8131\u654F\u9884\u89C8；\u4E0D\u4F1A\u4E0A\u4F20）", "Klystral \u672C\u5730\u8BCA\u65AD（\u590D\u5236\u524D\u8131\u654F\u9884\u89C8；\u4E0D\u4F1A\u4E0A\u4F20）"),
    ],
    "src/engine/EngineController.cpp": [
        ("\u91CD\u542F Veyra \u540E\u91CD\u8BD5。", "\u91CD\u542F Klystral \u540E\u91CD\u8BD5。"),
    ],
    "src/engine/MicrophoneCapture.cpp": [
        ("Windows \u4E0D\u5141\u8BB8 Veyra \u4F7F\u7528\u9EA6\u514B\u98CE", "Windows \u4E0D\u5141\u8BB8 Klystral \u4F7F\u7528\u9EA6\u514B\u98CE"),
    ],
    "src/engine/PresetLibrary.cpp": [
        ("\u4E0D\u662F Veyra \u9884\u8BBE\u6587\u4EF6", "\u4E0D\u662F Klystral \u9884\u8BBE\u6587\u4EF6"),
    ],
    "src/engine/VirtualCamera.cpp": [
        ("\u5B8C\u6574\u89E3\u538BVeyra\u8F6F\u4EF6\u5305", "\u5B8C\u6574\u89E3\u538BKlystral\u8F6F\u4EF6\u5305"),
        ("\u53E6\u4E00\u4E2AVeyra\u5B9E\u4F8B\u5DF2\u542F\u7528\u865A\u62DF\u6444\u50CF\u673A", "\u53E6\u4E00\u4E2AKlystral\u5B9E\u4F8B\u5DF2\u542F\u7528\u865A\u62DF\u6444\u50CF\u673A"),
    ],
    "src/source/CaptureCardSource.cpp": [
        ("\u53E6\u4E00\u4E2A Veyra（PID {}）\u53EF\u80FD\u6B63\u5728\u4F7F\u7528\u91C7\u96C6\u5361", "\u53E6\u4E00\u4E2A Klystral（PID {}）\u53EF\u80FD\u6B63\u5728\u4F7F\u7528\u91C7\u96C6\u5361"),
        ("\u53E6\u4E00\u4E2A Veyra \u91C7\u96C6\u4F1A\u8BDD\u6B63\u5728\u4F7F\u7528\u6B64\u8BBE\u5907。", "\u53E6\u4E00\u4E2A Klystral \u91C7\u96C6\u4F1A\u8BDD\u6B63\u5728\u4F7F\u7528\u6B64\u8BBE\u5907。"),
    ],
    "src/source/RemotePlaySessionSource.cpp": [
        ("\u8BF7\u68C0\u67E5\u4E3B\u673A\u7CFB\u7EDF\u548C Veyra \u7248\u672C。", "\u8BF7\u68C0\u67E5\u4E3B\u673A\u7CFB\u7EDF\u548C Klystral \u7248\u672C。"),
    ],
    "src/source/ScreenCaptureSource.cpp": [
        ("\u7A97\u53E3\u5DF2\u5173\u95ED\u6216\u5C5E\u4E8E Veyra", "\u7A97\u53E3\u5DF2\u5173\u95ED\u6216\u5C5E\u4E8E Klystral"),
    ],
    "src/ui/QmlPlayerBridge_p.h": [
        ("\u6CE8\u5165\u4E86 Veyra。", "\u6CE8\u5165\u4E86 Klystral。"),
        ("\u91CD\u542F Veyra：\u754C\u9762\u6539\u7528\u517C\u5BB9\u7ED8\u5236", "\u91CD\u542F Klystral：\u754C\u9762\u6539\u7528\u517C\u5BB9\u7ED8\u5236"),
    ],
    "src/ui/QmlPlayerBridge.cpp": [
        ("veyra_qml_ui.exe", "Klystral.Player.exe"),
    ],
    "include/veyra/base/PortableFiles.h": [
        ("inline HANDLE openRunLock(const std::filesystem::path& root) {",
         "inline bool englishUiPreference(const std::filesystem::path& profile) {\n"
         "    const auto preferences = profile / L\"qml-preferences.v1.json\";\n"
         "    if (plainPath(preferences, false)) {\n"
         "        const auto data = readSmallFile(preferences, 64 * 1024);\n"
         "        const auto key = data.find(\"\\\"language\\\"\");\n"
         "        if (key != std::string::npos) {\n"
         "            const auto colon = data.find(':', key + 10);\n"
         "            const auto start = colon == std::string::npos ? colon : data.find('\\\"', colon + 1);\n"
         "            const auto end = start == std::string::npos ? start : data.find('\\\"', start + 1);\n"
         "            if (end != std::string::npos) {\n"
         "                const auto language = data.substr(start + 1, end - start - 1);\n"
         "                if (language.rfind(\"en\", 0) == 0) return true;\n"
         "                if (!language.empty() && language != \"auto\") return false;\n"
         "            }\n"
         "        }\n"
         "    }\n"
         "    wchar_t locale[LOCALE_NAME_MAX_LENGTH]{};\n"
         "    return GetUserDefaultLocaleName(locale, LOCALE_NAME_MAX_LENGTH)\n"
         "        && locale[0] == L'e' && locale[1] == L'n' && (locale[2] == L'-' || locale[2] == L'\\0');\n"
         "}\n\n"
         "inline HANDLE openRunLock(const std::filesystem::path& root) {"),
    ],
    "apps/veyra-qml/main.cpp": [
        ("std::wstring message = chinese + L\"\\n\" + english;",
         "std::wstring message = ui::i18n::current() == QStringLiteral(\"en\") ? english : chinese + L\"\\n\" + english;"),
        ("if (!detail.empty()) message += L\"\\n\\n\" + QString::fromUtf8(detail.data(), int(detail.size())).toStdWString();",
         "if (!detail.empty()) {\n"
         "        auto detailText = QString::fromUtf8(detail.data(), int(detail.size()));\n"
         "        bool containsHan = false;\n"
         "        for (const QChar character : detailText)\n"
         "            if (character.unicode() >= 0x3400 && character.unicode() <= 0x9fff) { containsHan = true; break; }\n"
         "        if (ui::i18n::current() == QStringLiteral(\"en\") && containsHan)\n"
         "            detailText = QStringLiteral(\"Additional details are available in the diagnostic log.\");\n"
         "        message += L\"\\n\\n\" + detailText.toStdWString();\n"
         "}"),
        ("if (!logPath.empty()) message += /* i18n: bilingual */ L\"\\n\\n\u65E5\u5FD7\u6587\u4EF6 / Log file:\\n\" + logPath.wstring();",
         "if (!logPath.empty()) message += L\"\\n\\n\" + ui::i18n::text(QStringLiteral(\"\u8BCA\u65AD\u6587\u4EF6\")).toStdWString() + L\":\\n\" + logPath.wstring();"),
        ("#include \"veyra/base/PortableLayout.h\"", "#include \"veyra/base/PortableFiles.h\""),
        ("ui::i18n::apply(ui::i18n::resolve(saved.value(QStringLiteral(\"language\")).toString()));",
         "const auto interfaceLanguage = ui::i18n::resolve(saved.value(QStringLiteral(\"language\")).toString());\n"
         "        gEnglishUi = interfaceLanguage == QStringLiteral(\"en\");\n"
         "        ui::i18n::apply(interfaceLanguage);"),
        ("HWND g_video = nullptr;", "HWND g_video = nullptr;\nbool gEnglishUi = false;"),
        ("if (!root.empty()) {\n                int count = 0;",
         "if (!root.empty()) {\n                gEnglishUi = portable::englishUiPreference(root / L\"runtime_local\" / L\"user-data-2.0.0\");\n"
         "                int count = 0;"),
        ("                const auto launcherPath = root / portable::launcherName;",
         "                auto dataDirectory = root / L\"runtime_local\" / L\"user-data-2.0.0\";\n"
         "                for (qsizetype i = 0; i + 1 < args.size(); ++i)\n"
         "                    if (args[i] == QStringLiteral(\"--data-dir\")) dataDirectory = args[i + 1].toStdWString();\n"
         "                gEnglishUi = portable::englishUiPreference(dataDirectory);\n"
         "                const auto launcherPath = root / portable::launcherName;"),
        ("                const std::wstring message = /* i18n: bilingual */ L\"\u65E0\u6CD5\u542F\u52A8\u6839\u76EE\u5F55\u7684 Klystral.exe，\u53EF\u80FD\u5DF2\u88AB\u5220\u9664\u6216\u88AB\u5B89\u5168\u8F6F\u4EF6\u62E6\u622A。\\n\u8BF7\u68C0\u67E5 Windows \u5B89\u5168\u4E2D\u5FC3\u7684\u4FDD\u62A4\u5386\u53F2\u8BB0\u5F55，\u6216\u4F7F\u7528\u5B98\u65B9\u5B89\u88C5\u5305\u4FEE\u590D。\\n\\n\"\n"
         "                    L\"Could not start Klystral.exe. It may be missing or blocked by security software. Check Protection history or repair with the official installer.\\n\\n\"\n"
         "                    + launcherPath.wstring();",
         "                const std::wstring message = gEnglishUi\n"
         "                    ? L\"Could not start Klystral.exe. It may be missing or blocked by security software. Check Protection history or repair with the official installer.\\n\\n\"\n"
         "                    : /* i18n: bilingual */ L\"\u65E0\u6CD5\u542F\u52A8\u6839\u76EE\u5F55\u7684 Klystral.exe，\u53EF\u80FD\u5DF2\u88AB\u5220\u9664\u6216\u88AB\u5B89\u5168\u8F6F\u4EF6\u62E6\u622A。\\n\u8BF7\u68C0\u67E5 Windows \u5B89\u5168\u4E2D\u5FC3\u7684\u4FDD\u62A4\u5386\u53F2\u8BB0\u5F55，\u6216\u4F7F\u7528\u5B98\u65B9\u5B89\u88C5\u5305\u4FEE\u590D。\\n\\n\"\n"
         "                      L\"Could not start Klystral.exe. It may be missing or blocked by security software. Check Protection history or repair with the official installer.\\n\\n\"\n"
         "                    + launcherPath.wstring();"),
        ("    MessageBoxW(nullptr, L\"\u8BBE\u7F6E\u5DF2\u4FDD\u5B58，\u4F46\u81EA\u52A8\u91CD\u542F\u5931\u8D25。\u8BF7\u91CD\u65B0\u6253\u5F00\u8F6F\u4EF6。\\nSettings saved. Automatic restart failed; please reopen Klystral.\",\n"
         "                L\"Klystral\", MB_OK | MB_ICONERROR | MB_SETFOREGROUND | MB_TOPMOST);",
         "    const wchar_t* message = gEnglishUi\n"
         "        ? L\"Settings saved. Automatic restart failed; please reopen Klystral.\"\n"
         "        : L\"\u8BBE\u7F6E\u5DF2\u4FDD\u5B58，\u4F46\u81EA\u52A8\u91CD\u542F\u5931\u8D25。\u8BF7\u91CD\u65B0\u6253\u5F00\u8F6F\u4EF6。\\nSettings saved. Automatic restart failed; please reopen Klystral.\";\n"
         "    MessageBoxW(nullptr, message, L\"Klystral\", MB_OK | MB_ICONERROR | MB_SETFOREGROUND | MB_TOPMOST);"),
    ],
    "apps/veyra-portable/Launcher.cpp": [
        ("namespace fs = std::filesystem;",
         "namespace fs = std::filesystem;\n\n"
         "bool gEnglishUi = false;\n\n"
         "std::wstring localizedPair(std::wstring_view chinese, std::wstring_view english) {\n"
         "    return gEnglishUi ? std::wstring(english) : std::wstring(chinese) + L\"\\n\" + std::wstring(english);\n"
         "}"),
        ("std::wstring message = std::wstring(wording.chinese) + L\"\\n\" + wording.english;",
         "std::wstring message = gEnglishUi ? wording.english : std::wstring(wording.chinese) + L\"\\n\" + wording.english;"),
        ("        message += L\"\\n\" + std::format(launcherText::windowsError, failure.code)\n"
         "            + L\" / Windows error \" + std::to_wstring(failure.code);\n"
         "        if (!system.empty()) message += L\"\\n\" + system;",
         "        message += gEnglishUi ? L\"\\nWindows error \" + std::to_wstring(failure.code)\n"
         "            : L\"\\n\" + std::format(launcherText::windowsError, failure.code)\n"
         "              + L\" / Windows error \" + std::to_wstring(failure.code);\n"
         "        if (!gEnglishUi && !system.empty()) message += L\"\\n\" + system;"),
        ("    if (advice) message += L\"\\n\\n\" + std::wstring(advice) + L\"\\n\" + english;",
         "    if (advice) message += gEnglishUi ? L\"\\n\\n\" + std::wstring(english)\n"
         "        : L\"\\n\\n\" + std::wstring(advice) + L\"\\n\" + english;"),
        ("    if (!diagnostic.empty()) message += L\"\\n\\n\" + std::wstring(launcherText::logPath) + L\" / Diagnostic log\\n\" + diagnostic.native();",
         "    if (!diagnostic.empty()) message += gEnglishUi ? L\"\\n\\nDiagnostic log:\\n\" + diagnostic.native()\n"
         "        : L\"\\n\\n\" + std::wstring(launcherText::logPath) + L\" / Diagnostic log\\n\" + diagnostic.native();"),
        ("    if (!dump.empty()) message += L\"\\n\\n\u53CD\u9988\u65F6\u8BF7\u9644\u4E0A\u4EE5\u4E0B\u8F6C\u50A8\u6587\u4EF6。\\nAttach this dump when reporting the issue.\\n\" + dump.wstring();",
         "    if (!dump.empty()) message += gEnglishUi ? L\"\\n\\nAttach this dump when reporting the issue.\\n\" + dump.wstring()\n"
         "        : L\"\\n\\n\u53CD\u9988\u65F6\u8BF7\u9644\u4E0A\u4EE5\u4E0B\u8F6C\u50A8\u6587\u4EF6。\\nAttach this dump when reporting the issue.\\n\" + dump.wstring();"),
        ("        message = identifier\n"
         "            + L\" \u4ECD\u672A\u9000\u51FA，Windows \u53EF\u80FD\u8FD8\u5728\u7B49\u5F85\u8BBE\u5907\u64CD\u4F5C\u7ED3\u675F。\u5982\u679C\u4F7F\u7528 USB \u91C7\u96C6\u5361，\u8BF7\u91CD\u65B0\u63D2\u62D4\u540E\u518D\u6253\u5F00；\u5FC5\u8981\u65F6\u8BF7\u5728\u4EFB\u52A1\u7BA1\u7406\u5668\u4E2D\u68C0\u67E5\u5E76\u7ED3\u675F\u8BE5\u8FDB\u7A0B，\u95EE\u9898\u4ECD\u5728\u65F6\u8BF7\u91CD\u542F\u7535\u8111。\\n\\n\"\n"
         "            + identifier + L\" has not exited. Windows may still be waiting for a device operation. \"\n"
         "              L\"If you use a USB capture card, reconnect it and open Klystral again; otherwise check and end this process in Task Manager, or restart Windows if the problem persists.\";",
         "        message = localizedPair(\n"
         "            identifier + L\" \u4ECD\u672A\u9000\u51FA，Windows \u53EF\u80FD\u8FD8\u5728\u7B49\u5F85\u8BBE\u5907\u64CD\u4F5C\u7ED3\u675F。\u5982\u679C\u4F7F\u7528 USB \u91C7\u96C6\u5361，\u8BF7\u91CD\u65B0\u63D2\u62D4\u540E\u518D\u6253\u5F00；\u5FC5\u8981\u65F6\u8BF7\u5728\u4EFB\u52A1\u7BA1\u7406\u5668\u4E2D\u68C0\u67E5\u5E76\u7ED3\u675F\u8BE5\u8FDB\u7A0B，\u95EE\u9898\u4ECD\u5728\u65F6\u8BF7\u91CD\u542F\u7535\u8111。\",\n"
         "            identifier + L\" has not exited. Windows may still be waiting for a device operation. If you use a USB capture card, reconnect it and open Klystral again; otherwise check and end this process in Task Manager, or restart Windows if the problem persists.\");"),
        ("        message = identifier\n"
         "            + L\" \u672A\u54CD\u5E94。\u8BF7\u5728\u4EFB\u52A1\u7BA1\u7406\u5668\u4E2D\u68C0\u67E5\u5E76\u7ED3\u675F\u8BE5\u8FDB\u7A0B，\u7136\u540E\u91CD\u65B0\u6253\u5F00 Klystral。\\n\\n\"\n"
         "            + identifier + L\" is not responding. Check and end this process in Task Manager, then open Klystral again.\";",
         "        message = localizedPair(\n"
         "            identifier + L\" \u672A\u54CD\u5E94。\u8BF7\u5728\u4EFB\u52A1\u7BA1\u7406\u5668\u4E2D\u68C0\u67E5\u5E76\u7ED3\u675F\u8BE5\u8FDB\u7A0B，\u7136\u540E\u91CD\u65B0\u6253\u5F00 Klystral。\",\n"
         "            identifier + L\" is not responding. Check and end this process in Task Manager, then open Klystral again.\");"),
        ("        message = L\"Klystral \u6B63\u5728\u6253\u5F00\u6216\u9000\u51FA。\u8BF7\u7A0D\u5019\u518D\u8BD5。\\nKlystral is starting or closing. Wait a moment and try again.\";",
         "        message = localizedPair(L\"Klystral \u6B63\u5728\u6253\u5F00\u6216\u9000\u51FA。\u8BF7\u7A0D\u5019\u518D\u8BD5。\", L\"Klystral is starting or closing. Wait a moment and try again.\");"),
        ("        message = L\"Klystral \u5DF2\u7ECF\u6253\u5F00。\u8BF7\u5207\u6362\u5230\u539F\u7A97\u53E3\u7EE7\u7EED\u4F7F\u7528。\\nKlystral is already open. Switch to its window to continue.\";",
         "        message = localizedPair(L\"Klystral \u5DF2\u7ECF\u6253\u5F00。\u8BF7\u5207\u6362\u5230\u539F\u7A97\u53E3\u7EE7\u7EED\u4F7F\u7528。\", L\"Klystral is already open. Switch to its window to continue.\");"),
        ("    if (packageFlavor(root).empty() || !plainPath(root / versionState, false))\n"
         "        return showError(L\"\u4FBF\u643A\u5305\u6587\u4EF6\u4E0D\u5B8C\u6574，\u8BF7\u91CD\u65B0\u89E3\u538B。\\nExtract the complete Klystral portable ZIP.\");",
         "    gEnglishUi = englishUiPreference(root / L\"runtime_local\" / L\"user-data-2.0.0\");\n"
         "    if (packageFlavor(root).empty() || !plainPath(root / versionState, false))\n"
         "        return showError(localizedPair(L\"\u4FBF\u643A\u5305\u6587\u4EF6\u4E0D\u5B8C\u6574，\u8BF7\u91CD\u65B0\u89E3\u538B。\", L\"Extract the complete Klystral portable ZIP.\").c_str());"),
        ("    const auto profile = resolveProfile(root, versions, initialArgs);",
         "    const auto profile = resolveProfile(root, versions, initialArgs);\n"
         "    gEnglishUi = englishUiPreference(profile);"),
        ("    if (lockError == ERROR_SHARING_VIOLATION)\n"
         "        return showError(L\"\u8FD9\u4EFD Klystral \u6B63\u5728\u8FD0\u884C\u6216\u66F4\u65B0。\\nThis copy of Klystral is running or updating.\");",
         "    if (lockError == ERROR_SHARING_VIOLATION)\n"
         "        return showError(localizedPair(L\"\u8FD9\u4EFD Klystral \u6B63\u5728\u8FD0\u884C\u6216\u66F4\u65B0。\", L\"This copy of Klystral is running or updating.\").c_str());"),
        ("    if (state.current.empty()) return showError(L\"\u4FBF\u643A\u5305\u7248\u672C\u8BB0\u5F55\u635F\u574F。\\nInvalid Klystral version record.\");",
         "    if (state.current.empty()) return showError(localizedPair(L\"\u4FBF\u643A\u5305\u7248\u672C\u8BB0\u5F55\u635F\u574F。\", L\"Invalid Klystral version record.\").c_str());"),
        ("        return showError(L\"\u6CA1\u6709\u53EF\u6062\u590D\u7684\u7248\u672C。\\nNo previous version is available.\");",
         "        return showError(localizedPair(L\"\u6CA1\u6709\u53EF\u6062\u590D\u7684\u7248\u672C。\", L\"No previous version is available.\").c_str());"),
    ],
    "apps/veyra-portable/UpdateWorker.cpp": [
        ("    MessageBoxW(nullptr, L\"Klystral \u672A\u80FD\u81EA\u52A8\u91CD\u542F，\u8BF7\u518D\u6B21\u6253\u5F00 Klystral。\\nKlystral could not restart. Please open Klystral again.\",\n"
         "                L\"Klystral\", MB_OK | MB_ICONWARNING);",
         "    auto profile = root / L\"runtime_local\" / L\"user-data-2.0.0\";\n"
         "    for (qsizetype i = 0; i + 1 < arguments.size(); ++i)\n"
         "        if (arguments[i] == QStringLiteral(\"--data-dir\")) profile = arguments[i + 1].toStdWString();\n"
         "    const wchar_t* message = englishUiPreference(profile)\n"
         "        ? L\"Klystral could not restart automatically. Please open Klystral again.\"\n"
         "        : L\"Klystral \u672A\u80FD\u81EA\u52A8\u91CD\u542F，\u8BF7\u518D\u6B21\u6253\u5F00 Klystral。\\nKlystral could not restart. Please open Klystral again.\";\n"
         "    MessageBoxW(nullptr, message, L\"Klystral\", MB_OK | MB_ICONWARNING);"),
    ],
}

ENGLISH = {
    "\u4E3B\u7A0B\u5E8F\u8DEF\u5F84\u5305\u542B\u94FE\u63A5\u6216\u4E91\u7AEF\u5360\u4F4D\u6587\u4EF6。\u8BF7\u5C06 Klystral \u653E\u5728\u666E\u901A\u7684\u672C\u5730\u6587\u4EF6\u5939\u4E2D。":
        "The app path uses a link or cloud placeholder. Move Klystral to a regular local folder.",
    "Windows \u65E0\u6CD5\u9501\u5B9A\u5B89\u88C5\u76EE\u5F55。\u8BF7\u68C0\u67E5 Klystral \u6587\u4EF6\u5939\u7684\u8BBF\u95EE\u6743\u9650。":
        "Windows could not lock the install folder. Check the Klystral folder permissions.",
    "Klystral \u672C\u5730\u8BCA\u65AD（\u590D\u5236\u524D\u8131\u654F\u9884\u89C8；\u4E0D\u4F1A\u4E0A\u4F20）\n":
        "Klystral local diagnostics (redacted preview before copying; nothing is uploaded)\n",
    "\u91CD\u65B0\u6253\u5F00\u91C7\u96C6\u8BBE\u5907\u540E\u4ECD\u6CA1\u6709\u753B\u9762。\u8BF7\u91CD\u65B0\u63D2\u62D4\u91C7\u96C6\u5361\u6216\u91CD\u542F Klystral \u540E\u91CD\u8BD5。":
        "No video appeared after reopening the capture device. Reconnect the capture card or restart Klystral, then try again.",
    "Windows \u4E0D\u5141\u8BB8 Klystral \u4F7F\u7528\u9EA6\u514B\u98CE，\u8BF7\u5728 \u8BBE\u7F6E → \u9690\u79C1\u548C\u5B89\u5168\u6027 → \u9EA6\u514B\u98CE \u4E2D\u5141\u8BB8\u684C\u9762\u5E94\u7528\u8BBF\u95EE":
        "Windows is blocking microphone access for Klystral. Allow desktop apps under Settings → Privacy & security → Microphone.",
    "\u4E0D\u662F Klystral \u9884\u8BBE\u6587\u4EF6": "This is not a Klystral preset file.",
    "\u865A\u62DF\u6444\u50CF\u673A\u7EC4\u4EF6\u4E0D\u5B8C\u6574，\u8BF7\u5B8C\u6574\u89E3\u538BKlystral\u8F6F\u4EF6\u5305":
        "Virtual camera files are incomplete. Extract the full Klystral package.",
    "\u53E6\u4E00\u4E2AKlystral\u5B9E\u4F8B\u5DF2\u542F\u7528\u865A\u62DF\u6444\u50CF\u673A":
        "Another Klystral instance has enabled the virtual camera.",
    "\u9A71\u52A8\u62A5\u544A\u7CFB\u7EDF\u8D44\u6E90\u4E0D\u8DB3。\u53E6\u4E00\u4E2A Klystral（PID {}）\u53EF\u80FD\u6B63\u5728\u4F7F\u7528\u91C7\u96C6\u5361，\u8BF7\u5173\u95ED\u540E\u91CD\u8BD5。":
        "The driver reported insufficient system resources. Another Klystral instance (PID {}) may be using the capture card. Close it and try again.",
    "\u8BBE\u5907\u5F53\u524D\u5FD9。\u53E6\u4E00\u4E2A Klystral（PID {}）\u53EF\u80FD\u6B63\u5728\u4F7F\u7528\u91C7\u96C6\u5361，\u8BF7\u5173\u95ED\u540E\u91CD\u8BD5。":
        "The device is busy. Another Klystral instance (PID {}) may be using the capture card. Close it and try again.",
    "\u53E6\u4E00\u4E2A Klystral \u91C7\u96C6\u4F1A\u8BDD\u6B63\u5728\u4F7F\u7528\u6B64\u8BBE\u5907。\u8BF7\u505C\u6B62\u539F\u4F1A\u8BDD\u4E2D\u7684\u91C7\u96C6\u540E\u91CD\u8BD5。":
        "Another Klystral capture session is using this device. Stop capture in that session and try again.",
    "\u4E3B\u673A\u62A5\u544A\u8FDC\u7A0B\u6E38\u73A9\u534F\u8BAE\u7248\u672C\u4E0D\u5339\u914D，\u8BF7\u68C0\u67E5\u4E3B\u673A\u7CFB\u7EDF\u548C Klystral \u7248\u672C。":
        "The host reported a Remote Play protocol version mismatch. Check the host system and Klystral versions.",
    "\u7A97\u53E3\u5DF2\u5173\u95ED\u6216\u5C5E\u4E8E Klystral": "The window has closed or belongs to Klystral.",
    "\u672A\u627E\u5230\u5206\u6790\u5668（Klystral.FrameAnalyzer.exe），\u7ED3\u675F\u540E\u53EA\u4FDD\u5B58\u539F\u59CB\u6570\u636E。":
        "The Klystral.FrameAnalyzer.exe analyzer was not found. Only the raw recording will be saved when it finishes.",
    "\u68C0\u6D4B\u5230\u53EF\u80FD\u5BFC\u81F4\u753B\u9762\u6495\u88C2\u7684\u9001\u663E\u65F6\u5E8F。\u5982\u679C\u770B\u5230\u4E86\u6495\u88C2，\u8BF7\u5728 NVIDIA \u63A7\u5236\u9762\u677F\u7684\u7A0B\u5E8F\u8BBE\u7F6E\u4E2D，\u5C06 Klystral.Player.exe \u7684\u5782\u76F4\u540C\u6B65\u8BBE\u4E3A“\u4F7F\u7528 3D \u5E94\u7528\u7A0B\u5E8F\u8BBE\u7F6E。”":
        "Presentation timing suggests possible screen tearing. If you see tearing, open NVIDIA Control Panel → Program Settings and set Vertical sync for Klystral.Player.exe to “Use the 3D application setting”.",
    "\u68C0\u6D4B\u5230\u53EF\u80FD\u5BFC\u81F4\u753B\u9762\u6495\u88C2\u7684\u9001\u663E\u65F6\u5E8F。\u5982\u679C\u770B\u5230\u4E86\u6495\u88C2，\u8BF7\u5728 NVIDIA \u63A7\u5236\u9762\u677F\u7684\u7A0B\u5E8F\u8BBE\u7F6E\u4E2D，\u5C06 Klystral.Player.exe \u7684\u5782\u76F4\u540C\u6B65\u8BBE\u4E3A“\u4F7F\u7528 3D \u5E94\u7528\u7A0B\u5E8F\u8BBE\u7F6E”。":
        "Presentation timing suggests possible screen tearing. If you see tearing, open NVIDIA Control Panel → Program Settings and set Vertical sync for Klystral.Player.exe to “Use the 3D application setting”.",
    "\u68C0\u6D4B\u5230 RivaTuner（\u5C0F\u98DE\u673A OSD）\u6CE8\u5165\u4E86 Klystral。\u8BF7\u628A \u8BBE\u7F6E → \u76D1\u63A7\u8F6F\u4EF6\u517C\u5BB9 \u8BBE\u4E3A“\u81EA\u52A8”\u5E76\u5728\u5C0F\u98DE\u673A\u8FD0\u884C\u65F6\u91CD\u542F Klystral：\u754C\u9762\u6539\u7528\u517C\u5BB9\u7ED8\u5236，OSD \u53EA\u663E\u793A\u5728\u89C6\u9891\u4E0A":
        "RivaTuner (MSI Afterburner OSD) was detected in Klystral. Set Settings → Overlay compatibility to Auto, then restart Klystral with Afterburner running. Klystral will use compatible interface rendering, while the OSD stays on the video.",
    "Windows HDR \u72B6\u6001": "Windows HDR status",
    "\u6B63\u5728\u68C0\u6D4B\u5F53\u524D\u64AD\u653E\u663E\u793A\u5668\u7684 Windows HDR \u72B6\u6001…":
        "Checking Windows HDR status for the display used by the player…",
    "\u5DF2\u542F\u7528：HDR \u89C6\u9891\u4E0E\u5E27\u751F\u6210\u53EF\u4EE5\u4F7F\u7528 HDR \u8F93\u51FA。":
        "On: HDR video and frame generation can use HDR output.",
    "\u5DF2\u5173\u95ED：HDR \u89C6\u9891\u4F1A\u6620\u5C04\u4E3A SDR。\u8BF7\u5728 Windows \u8BBE\u7F6E → \u7CFB\u7EDF → \u663E\u793A\u4E2D\u542F\u7528“\u4F7F\u7528 HDR”。":
        "Off: HDR video is tone-mapped to SDR. Turn on Use HDR in Windows Settings → System → Display.",
    "\u68C0\u6D4B\u4E2D": "Checking",
    "\u5237\u65B0\u72B6\u6001": "Refresh status",
    "\u6253\u5F00 Windows \u663E\u793A\u8BBE\u7F6E": "Open Windows display settings",
    "Klystral\u8BCA\u65AD_%1": "Klystral-Diagnostics_%1",
    "Klystral\u8BCA\u65AD_%1-%2": "Klystral-Diagnostics_%1-%2",
    "Veyra\u8BCA\u65AD_%1": "Klystral-Diagnostics_%1",
    "Veyra\u8BCA\u65AD_%1-%2": "Klystral-Diagnostics_%1-%2",
    "\u65E5\u672C\u8A9E": "Japanese",
    "\u76F4\u64AD\u4F34\u4FA3.exe": "Douyin Live Companion.exe",
    "\u7B80": "Simplified",
    "\u7B80\u4F53\u4E2D\u6587": "Chinese (Simplified)",
    "\u7E41": "Traditional",
    "\u7E41\u9AD4\u4E2D\u6587": "Chinese (Traditional)",
    "\u8BCA\u65AD": "Diagnostics",
    "\u5F53\u524D\u64AD\u653E\u5668\u4E0D\u652F\u6301": "Unsupported by this player",
    "\u8303\u56F4\u5019\u9009（\u8FDE\u63A5\u65F6\u9A8C\u8BC1）": "Range candidate (verified on connection)",
    "\u6821\u51C6\u4E2D": "calibrating",
    " · \u9A71\u52A8\u9ED8\u8BA4": " · Driver default",
    " · \u5F53\u524D\u64AD\u653E\u5668\u4E0D\u652F\u6301": " · Unsupported by this player",
    " · \u8303\u56F4\u5019\u9009（\u8FDE\u63A5\u65F6\u9A8C\u8BC1）": " · Range candidate (verified on connection)",
    " · \u6821\u51C6\u4E2D": " · calibrating",
}


def patch_source(root: Path, check: bool) -> list[str]:
    errors: list[str] = []
    for relative, pairs in REWRITES.items():
        path = root / relative
        if not path.is_file():
            errors.append(f"missing source file: {relative}")
            continue
        text = path.read_text(encoding="utf-8")
        changed = False
        for old, new in pairs:
            if old not in text:
                if new not in text:
                    errors.append(f"cannot find product string in {relative}: {old}")
                continue
            text = text.replace(old, new)
            changed = True
        if changed and not check:
            path.write_text(text, encoding="utf-8", newline="")
    return errors


def patch_catalog(root: Path, check: bool) -> list[str]:
    path = root / "i18n/catalog.json"
    if not path.is_file():
        return ["missing i18n/catalog.json"]
    data = json.loads(path.read_text(encoding="utf-8"))
    entries = data.get("entries", [])
    errors: list[str] = []
    changed = False
    for entry in entries:
        for key, value in list(entry.items()):
            if isinstance(value, str) and "veyra_qml_ui.exe" in value:
                if check:
                    errors.append(f"old player executable name remains in translation catalog field {key}")
                else:
                    entry[key] = value.replace("veyra_qml_ui.exe", "Klystral.Player.exe")
                    changed = True
    for source, translation in ENGLISH.items():
        matches = [entry for entry in entries if entry.get("zh") == source and not entry.get("ctx")]
        if not matches:
            if check:
                errors.append(f"missing English catalog key: {source}")
            else:
                entries.append({"zh": source, "en": translation})
            continue
        for entry in matches:
            if entry.get("en") != translation:
                if check:
                    errors.append(f"English catalog text differs: {source}")
                else:
                    entry["en"] = translation
    if not check and not errors:
        path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="")
    return errors


def coverage_errors(root: Path) -> list[str]:
    extractor = root / "scripts/i18n/extract.py"
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("klystral_i18n_extract", extractor)
    if spec is None or spec.loader is None:
        return ["could not load the translation inventory script"]
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    data = json.loads((root / "i18n/catalog.json").read_text(encoding="utf-8"))
    rows = {(row.get("zh", ""), row.get("ctx", "")): row for row in data.get("entries", [])}
    errors = []
    for key, location in module.collect().items():
        source = key[0].removeprefix(" · ").removeprefix(" ")
        candidates = (rows.get(key), rows.get((source, key[1])))
        row = next((candidate for candidate in candidates if candidate and candidate.get("en", "").strip()), None)
        if not row or not row.get("en", "").strip():
            errors.append(f"no English translation for {key[0]!r} ({location})")
    for index, row in enumerate(data.get("entries", []), start=1):
        english = row.get("en", "")
        if isinstance(english, str) and any("\u3400" <= character <= "\u9fff" for character in english):
            errors.append(f"Chinese characters remain in English catalog entry {index}: {row.get('zh', '')!r}")
    return errors


def apply(root: Path, check: bool) -> list[str]:
    errors = patch_source(root, check)
    errors.extend(patch_catalog(root, check))
    if check:
        errors.extend(coverage_errors(root))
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
    print("PASS  Klystral English UI translation coverage")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
