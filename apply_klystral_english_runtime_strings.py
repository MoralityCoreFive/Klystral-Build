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
        ("请将 Veyra 放在普通的本地文件夹中。", "请将 Klystral 放在普通的本地文件夹中。"),
        ("请检查 Veyra 文件夹的访问权限。", "请检查 Klystral 文件夹的访问权限。"),
    ],
    "src/base/Log.cpp": [
        ("Veyra 本地诊断（复制前脱敏预览；不会上传）", "Klystral 本地诊断（复制前脱敏预览；不会上传）"),
    ],
    "src/engine/EngineController.cpp": [
        ("重启 Veyra 后重试。", "重启 Klystral 后重试。"),
    ],
    "src/engine/MicrophoneCapture.cpp": [
        ("Windows 不允许 Veyra 使用麦克风", "Windows 不允许 Klystral 使用麦克风"),
    ],
    "src/engine/PresetLibrary.cpp": [
        ("不是 Veyra 预设文件", "不是 Klystral 预设文件"),
    ],
    "src/engine/VirtualCamera.cpp": [
        ("完整解压Veyra软件包", "完整解压Klystral软件包"),
        ("另一个Veyra实例已启用虚拟摄像机", "另一个Klystral实例已启用虚拟摄像机"),
    ],
    "src/source/CaptureCardSource.cpp": [
        ("另一个 Veyra（PID {}）可能正在使用采集卡", "另一个 Klystral（PID {}）可能正在使用采集卡"),
        ("另一个 Veyra 采集会话正在使用此设备。", "另一个 Klystral 采集会话正在使用此设备。"),
    ],
    "src/source/RemotePlaySessionSource.cpp": [
        ("请检查主机系统和 Veyra 版本。", "请检查主机系统和 Klystral 版本。"),
    ],
    "src/source/ScreenCaptureSource.cpp": [
        ("窗口已关闭或属于 Veyra", "窗口已关闭或属于 Klystral"),
    ],
    "src/ui/QmlPlayerBridge_p.h": [
        ("注入了 Veyra。", "注入了 Klystral。"),
        ("重启 Veyra：界面改用兼容绘制", "重启 Klystral：界面改用兼容绘制"),
    ],
    "src/ui/QmlPlayerBridge.cpp": [
        ("veyra_qml_ui.exe", "Klystral.Player.exe"),
    ],
}

ENGLISH = {
    "主程序路径包含链接或云端占位文件。请将 Klystral 放在普通的本地文件夹中。":
        "The app path uses a link or cloud placeholder. Move Klystral to a regular local folder.",
    "Windows 无法锁定安装目录。请检查 Klystral 文件夹的访问权限。":
        "Windows could not lock the install folder. Check the Klystral folder permissions.",
    "Klystral 本地诊断（复制前脱敏预览；不会上传）\n":
        "Klystral local diagnostics (redacted preview before copying; nothing is uploaded)\n",
    "重新打开采集设备后仍没有画面。请重新插拔采集卡或重启 Klystral 后重试。":
        "No video appeared after reopening the capture device. Reconnect the capture card or restart Klystral, then try again.",
    "Windows 不允许 Klystral 使用麦克风，请在 设置 → 隐私和安全性 → 麦克风 中允许桌面应用访问":
        "Windows is blocking microphone access for Klystral. Allow desktop apps under Settings → Privacy & security → Microphone.",
    "不是 Klystral 预设文件": "This is not a Klystral preset file.",
    "虚拟摄像机组件不完整，请完整解压Klystral软件包":
        "Virtual camera files are incomplete. Extract the full Klystral package.",
    "另一个Klystral实例已启用虚拟摄像机":
        "Another Klystral instance has enabled the virtual camera.",
    "驱动报告系统资源不足。另一个 Klystral（PID {}）可能正在使用采集卡，请关闭后重试。":
        "The driver reported insufficient system resources. Another Klystral instance (PID {}) may be using the capture card. Close it and try again.",
    "设备当前忙。另一个 Klystral（PID {}）可能正在使用采集卡，请关闭后重试。":
        "The device is busy. Another Klystral instance (PID {}) may be using the capture card. Close it and try again.",
    "另一个 Klystral 采集会话正在使用此设备。请停止原会话中的采集后重试。":
        "Another Klystral capture session is using this device. Stop capture in that session and try again.",
    "主机报告远程游玩协议版本不匹配，请检查主机系统和 Klystral 版本。":
        "The host reported a Remote Play protocol version mismatch. Check the host system and Klystral versions.",
    "窗口已关闭或属于 Klystral": "The window has closed or belongs to Klystral.",
    "未找到分析器（Klystral.FrameAnalyzer.exe），结束后只保存原始数据。":
        "The Klystral.FrameAnalyzer.exe analyzer was not found. Only the raw recording will be saved when it finishes.",
    "检测到可能导致画面撕裂的送显时序。如果看到了撕裂，请在 NVIDIA 控制面板的程序设置中，将 Klystral.Player.exe 的垂直同步设为“使用 3D 应用程序设置。”":
        "Presentation timing suggests possible screen tearing. If you see tearing, open NVIDIA Control Panel → Program Settings and set Vertical sync for Klystral.Player.exe to “Use the 3D application setting”.",
    "检测到 RivaTuner（小飞机 OSD）注入了 Klystral。请把 设置 → 监控软件兼容 设为“自动”并在小飞机运行时重启 Klystral：界面改用兼容绘制，OSD 只显示在视频上":
        "RivaTuner (MSI Afterburner OSD) was detected in Klystral. Set Settings → Overlay compatibility to Auto, then restart Klystral with Afterburner running. Klystral will use compatible interface rendering, while the OSD stays on the video.",
    "Windows HDR 状态": "Windows HDR status",
    "正在检测当前播放显示器的 Windows HDR 状态…":
        "Checking Windows HDR status for the display used by the player…",
    "已启用：HDR 视频与帧生成可以使用 HDR 输出。":
        "On: HDR video and frame generation can use HDR output.",
    "已关闭：HDR 视频会映射为 SDR。请在 Windows 设置 → 系统 → 显示中启用“使用 HDR”。":
        "Off: HDR video is tone-mapped to SDR. Turn on Use HDR in Windows Settings → System → Display.",
    "检测中": "Checking",
    "刷新状态": "Refresh status",
    "打开 Windows 显示设置": "Open Windows display settings",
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
