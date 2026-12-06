#!/usr/bin/env python3
"""Apply the Klystral 0.1.0 fork identity to an untouched Veyra v2.2.2 source tree.

The engine's internal C++ namespace, QML module name, target names and third-party
identifiers intentionally remain stable. Only product-facing identity and
release/update boundaries are changed. Run with --apply on a clean v2.2.2 checkout.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
BASE = "project(veyra VERSION 2.2.2 LANGUAGES C CXX)"

# Product-facing Chinese strings introduced by the Klystral fork, plus inherited
# UI strings that were missing English catalog entries. Keep these source keys
# aligned with the strings after the rebrand pass below.
ENGLISH_UI_TRANSLATIONS = {
    "Klystral 是独立开源分支，欢迎了解项目 →": "Klystral is an independent open-source fork. Learn about the project →",
    "运行组件均为实验运行时，非 NVIDIA 官方合作或认证。详细哈希见 release-runtime-manifest.json。": "Runtime components are experimental. Klystral is not an official NVIDIA partner or NVIDIA-certified.",
    "项目说明": "About the project",
    "隔行处理方式": "Deinterlace mode",
    "只处理被标记为隔行的视频。自动保留原有硬件优先策略；GPU 强制使用 D3D12 视频处理器；CPU 使用 BWDIF。下次打开视频生效。": "Only deinterlace videos marked as interlaced. Automatic mode keeps the existing hardware-first strategy; GPU mode forces the D3D12 video processor; CPU mode uses BWDIF. Changes take effect the next time you open a video.",
    "当前软件包没有可用的去隔行滤镜模块": "This package does not include an available deinterlacing filter module.",
    "自动（推荐）": "Auto (Recommended)",
    "BWDIF 输出帧率": "BWDIF output frame rate",
    "仅用于 CPU BWDIF（包括自动模式回退到软解时）：电影模式保留 25p/30p；视频模式输出 50p/60p。D3D12 路径固定为场率输出。": "Applies only to CPU BWDIF (including automatic fallback to software decoding): Film mode preserves 25p/30p; Video mode outputs 50p/60p. The D3D12 path always outputs at the field rate.",
    "电影 25p/30p": "Film 25p/30p",
    "视频 50p/60p": "Video 50p/60p",
    "BWDIF 场顺序": "BWDIF field order",
    "自动检测适用于大多数素材；只有画面出现梳齿或抖动时才手动指定。": "Auto-detect works for most footage. Specify the field order manually only if you see combing or judder.",
    "上场优先": "Top field first",
    "下场优先": "Bottom field first",
    "正在识别 Klystral 音频…": "Recognizing Klystral audio…",
    "NVIDIA Smooth Motion 正作用于 Klystral": "NVIDIA Smooth Motion is active for Klystral",
    "在 NVIDIA App → 图形 → 程序设置里对 Klystral（Klystral.Player.exe）关闭 Smooth Motion。": "In NVIDIA App → Graphics → Program Settings, turn off Smooth Motion for Klystral (Klystral.Player.exe).",
    "%1 注入了 Klystral": "%1 injected into Klystral",
    "显示器的可变刷新正在跟随 Klystral": "The display's variable refresh rate is following Klystral",
    "若画面闪烁或有果冻感：在 NVIDIA 控制面板对 Klystral 设“显示器技术：固定刷新”，或在 Klystral 里开启可变刷新。": "If the picture flickers or looks wobbly, set “Monitor Technology” to “Fixed Refresh” for Klystral in NVIDIA Control Panel, or enable variable refresh in Klystral.",
    "无法重启 Klystral，请重试": "Could not restart Klystral. Please try again.",
    "全屏期间显存持续增长了 %1 GB，已退出全屏保护播放；当前会话使用窗口播放。增强设置保留。": "Video memory kept increasing by %1 GB in fullscreen, so fullscreen was closed to protect playback. This session is now using windowed playback. Enhanced settings are unchanged.",
    "检测到 OBS 游戏采集和小飞机（RTSS）同时注入 Klystral。两者默认的挂钩方式冲突，OBS 游戏采集可能抓不到画面（任何 D3D12 程序都一样）。": "OBS Game Capture and MSI Afterburner (RTSS) are both hooked into Klystral. Their default hooks conflict, so OBS may fail to capture the video. This can affect any D3D12 app.",
    "上次 Klystral 异常退出（崩溃在 %1）": "Klystral did not shut down correctly last time (crashed at %1)",
    "此键用于系统或 Klystral 快捷键，请换一个键。": "This key is reserved by Windows or a Klystral shortcut. Choose another key.",
    "另一个 Klystral 窗口正在下载模型": "Another Klystral window is downloading a model",
    "Klystral 虚拟扬声器 · %1": "Klystral Virtual Speaker · %1",
    "采集设备查询超时。请关闭占用采集卡的软件。如果驱动一直未返回，请重启 Klystral。": "The capture device query timed out. Close any software using the capture card. If the driver does not respond, restart Klystral.",
    "Klystral 颜色预设 (*.vpcolor);;所有文件 (*.*)": "Klystral color presets (*.vpcolor);;All files (*.*)",
    "Klystral 颜色预设 (*.vpcolor)": "Klystral color preset (*.vpcolor)",
    "采集卡驱动响应缓慢（已等待 %1 秒）。可以停止采集或退出 Klystral。": "The capture card driver is responding slowly (waited %1 seconds). You can stop capture or exit Klystral.",
    "Klystral 启动项已指向其他位置。请先移除原来的启动项。": "The Klystral startup entry points to a different location. Remove the old startup entry first.",
    "Klystral 预设 (*.vpreset);;所有文件 (*)": "Klystral presets (*.vpreset);;All files (*)",
    "Klystral 预设 (*.vpreset)": "Klystral preset (*.vpreset)",
    "虚拟摄像机已启用，在直播软件中选择 Klystral Virtual Camera": "The virtual camera is enabled. Select Klystral Virtual Camera in your streaming software.",
    "已卸载当前用户的 Klystral 虚拟摄像机": "The Klystral virtual camera has been uninstalled for the current user.",
}


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def write(path: Path, value: str) -> None:
    path.write_text(value, encoding="utf-8", newline="\n")


def replace_exact(path: Path, old: str, new: str, expected: int = 1) -> None:
    value = read(path)
    count = value.count(old)
    if count != expected:
        raise RuntimeError(f"{path.relative_to(ROOT_TREE)}: expected {expected} occurrence(s), found {count}: {old[:100]!r}")
    write(path, value.replace(old, new))


def replace_text(path: Path, pairs: list[tuple[str, str]]) -> None:
    value = read(path)
    for old, new in pairs:
        value = value.replace(old, new)
    write(path, value)


def patch_portable_update_signer(path: Path) -> None:
    value = read(path)
    parser_old = '        ("sign", sign, ("nvidia", "amd", "key", "openssl")),\n'
    parser_new = '        ("sign", sign, ("key", "openssl")),\n'
    if value.count(parser_old) != 1:
        raise RuntimeError("Could not safely update the portable update signer arguments")
    value = value.replace(parser_old, parser_new, 1)
    rows_old = '''    rows = [inspect_bundle(path, args.version, flavor, args.test, public_der[12:].hex())
            for path, flavor in zip((args.nvidia, args.amd), FLAVORS, strict=True)]
'''
    rows_new = '''    packages = []
    flavors = set()
    for spec in args.package:
        flavor, separator, filename = spec.partition("=")
        if not separator or flavor not in FLAVORS or not filename or flavor in flavors:
            raise ValueError("--package must be a unique FLAVOR=ZIP entry for NVIDIA or AMD")
        flavors.add(flavor)
        packages.append((Path(filename), flavor))
    if "NVIDIA" not in flavors:
        raise ValueError("a stable Klystral update feed must include the NVIDIA package")
    rows = [inspect_bundle(package_path, args.version, flavor, args.test, public_der[12:].hex())
            for package_path, flavor in packages]
'''
    if value.count(rows_old) != 1:
        raise RuntimeError("Could not safely update NVIDIA-only portable feed signing")
    value = value.replace(rows_old, rows_new, 1)
    flag_old = '    modes.choices["sign"].add_argument("--notes", type=Path)\n'
    flag_new = ('    modes.choices["sign"].add_argument("--package", action="append", required=True, metavar="FLAVOR=ZIP")\n'
                + flag_old)
    if value.count(flag_old) != 1:
        raise RuntimeError("Could not add portable package inputs to the update signer")
    write(path, value.replace(flag_old, flag_new, 1))


def transform_catalog(path: Path) -> None:
    data = json.loads(read(path))
    def visit(node):
        if isinstance(node, dict):
            return {
                (k.replace("Veyra", "Klystral") if isinstance(k, str) and "github.com/Likely7/Veyra-NRVideo" not in k else k): visit(v)
                for k, v in node.items()
            }
        if isinstance(node, list):
            return [visit(x) for x in node]
        if isinstance(node, str) and "github.com/Likely7/Veyra-NRVideo" not in node:
            return node.replace("Veyra", "Klystral").replace("veyra_qml_ui.exe", "Klystral.Player.exe")
        return node
    write(path, json.dumps(visit(data), ensure_ascii=False, indent=2) + "\n")


def add_english_ui_translations(path: Path) -> None:
    data = json.loads(read(path))
    entries = data.setdefault("entries", [])
    for source, translation in ENGLISH_UI_TRANSLATIONS.items():
        matches = [entry for entry in entries
                   if entry.get("zh") == source and not entry.get("ctx")]
        if matches:
            for entry in matches:
                entry["en"] = translation
        else:
            entries.append({"zh": source, "en": translation})
    write(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def english_ui_catalog_complete(path: Path) -> bool:
    data = json.loads(read(path))
    entries = data.get("entries", [])
    for source, translation in ENGLISH_UI_TRANSLATIONS.items():
        if not any(entry.get("zh") == source and not entry.get("ctx")
                   and entry.get("en") == translation for entry in entries):
            return False
    return True


def rebrand_cpp_catalog_source_keys(tree: Path) -> None:
    """Keep C++ tr() source strings aligned with the rebranded catalog keys."""
    for path in (tree / "src/ui").rglob("*"):
        if path.suffix not in (".cpp", ".h"):
            continue
        value = read(path)
        original = value
        for source in ENGLISH_UI_TRANSLATIONS:
            if "Klystral" not in source:
                continue
            inherited = source.replace("Klystral.Player.exe", "veyra_qml_ui.exe").replace("Klystral", "Veyra")
            value = value.replace(inherited, source)
        value = value.replace("veyra_qml_ui.exe", "Klystral.Player.exe")
        if path.name == "Export.cpp":
            old = 'QStringLiteral("-veyra.png")'
            if value.count(old) != 2:
                raise RuntimeError(f"Expected both image-export filenames in {path}, found {value.count(old)}")
            value = value.replace(old, 'QStringLiteral("-klystral.png")')
        if value != original:
            write(path, value)


def rebrand_qml_tree(tree: Path) -> None:
    for path in tree.rglob("*.qml"):
        lines = read(path).splitlines(keepends=True)
        updated = []
        for line in lines:
            # Keep the inherited private QML module identifier unchanged.
            if line.lstrip().startswith("import Veyra"):
                updated.append(line)
            else:
                updated.append(line.replace("Veyra", "Klystral"))
        write(path, "".join(updated))


def replace_sponsor_panel(path: Path) -> None:
    write(path, '''// Klystral fork: upstream creator donation destinations are intentionally removed.
// Keep the component and signal contract so the existing settings navigation remains stable.
import QtQuick
import QtQuick.Layouts

ColumnLayout {
    id: panel
    signal openLink(string id)
    spacing: 12
    VH1 { text: qsTr("Klystral") }
    Text {
        Layout.fillWidth: true
        text: qsTr("Klystral is an independent open-source fork. Project support links will appear here after the fork has its own official home and maintainers.")
        color: Theme.t1
        font.family: Theme.fontUi
        font.pixelSize: Theme.fsBody
        wrapMode: Text.WordWrap
    }
}
''')


def patch_intro(path: Path) -> None:
    value = read(path)
    # Replace the old three-piece Veyra paper-mark sequence with one Klystral lockup.
    pattern = re.compile(
        r"    // The paper layers, far to near, each decoded at its resting size\..*?\n"
        r"    Image \{\n        x: intro\.target\.x",
        re.S,
    )
    replacement = '''    // One complete Klystral lockup travels into the home-page brand slot.
    Image {
        readonly property rect box: intro.layerRect(intro.ms, 0.6, 160, intro.hitV, 190, 0.62, 0.03, 0)
        x: box.x
        y: box.y
        width: box.width
        height: box.height
        source: "wordmark-dusk.png"
        sourceSize: Qt.size(Math.round(intro.heroW * 1.04), Math.round(intro.heroH * 1.04))
        asynchronous: true
        opacity: intro.outCubic(intro.at(160, intro.hitV - 95))
        visible: opacity > 0
    }
    Image {
        x: intro.target.x'''
    value, n = pattern.subn(replacement, value, count=1)
    if n != 1:
        raise RuntimeError(f"Could not replace the old intro logo layers in {path}")
    # New lockup ratio, matching the generated transparent Klystral image.
    value = value.replace("1164 / 969", "1697 / 856")
    write(path, value)


def patch_theme(path: Path) -> None:
    value = read(path)
    pairs = [
        ('"#161425"', '"#101827"'), ('"#131317"', '"#0D111B"'),
        ('"#1C192C"', '"#162236"'), ('"#19191E"', '"#131B29"'),
        ('"#262238"', '"#203149"'), ('"#24242A"', '"#202B3C"'),
        ('"#1D1A2D"', '"#142239"'), ('"#1B1B20"', '"#182235"'),
        ('"#171526"', '"#101A2B"'), ('"#141418"', '"#0D1523"'),
        ('"#100E1D"', '"#070D19"'), ('"#070709"', '"#060A12"'),
        ('"#161328"', '"#0D1B2C"'), ('"#0C0C10"', '"#0D1725"'),
        ('"#201B34"', '"#14243A"'), ('"#17171C"', '"#172235"'),
        ('"#F287A7"', '"#27DDF4"'), ('"#FF8A3D"', '"#3B9DF5"'),
        ('"#2A0B1E"', '"#041A27"'), ('"#1B0E04"', '"#07182A"'),
        ('Qt.rgba(0.949, 0.529, 0.655, 0.15)', 'Qt.rgba(0.153, 0.867, 0.957, 0.15)'),
        ('Qt.rgba(1, 0.541, 0.239, 0.14)', 'Qt.rgba(0.231, 0.616, 0.961, 0.14)'),
        ('Qt.rgba(0.949, 0.529, 0.655, 0.38)', 'Qt.rgba(0.153, 0.867, 0.957, 0.38)'),
        ('Qt.rgba(1, 0.541, 0.239, 0.35)', 'Qt.rgba(0.231, 0.616, 0.961, 0.35)'),
        ('"#F0B17B"', '"#27DDF4"'), ('"#EF6FA3"', '"#647BFF"'), ('"#BB96F3"', '"#B06BFF"'),
        ('"#5ED4B2"', '"#61E7D0"'),
        ('property string accentName: "orange"', 'property string accentName: "cyan"'),
        ('readonly property color accent: accentWhite ? (dusk ? "#FFF6FB" : "#F3F3F5") : (dusk ? "#F287A7" : "#FF8A3D")',
         'readonly property color accent: accentWhite ? (dusk ? "#F2F8FF" : "#F3F3F5") : (dusk ? "#27DDF4" : "#3B9DF5")'),
        ('readonly property color accentInk: accentWhite ? (dusk ? "#1E0B1A" : "#0B0B0E") : (dusk ? "#2A0B1E" : "#1B0E04")',
         'readonly property color accentInk: accentWhite ? (dusk ? "#07111E" : "#0B0B0E") : (dusk ? "#031A2B" : "#06192C")'),
        ('readonly property color accentFrom: "#F0B17B"', 'readonly property color accentFrom: "#27DDF4"'),
        ('readonly property color accentTo: "#EF6FA3"', 'readonly property color accentTo: "#647BFF"'),
        ('readonly property color accentFar: "#BB96F3"', 'readonly property color accentFar: "#B06BFF"'),
        ('readonly property color ok: dusk ? "#5ED4B2" : "#3DDC84"', 'readonly property color ok: dusk ? "#61E7D0" : "#3DDC84"'),
    ]
    for old, new in pairs:
        value = value.replace(old, new)
    # Klystral Tide: deep blue-green surfaces, sea-glass controls, and a quieter
    # indigo endpoint. Keep Classic neutral and preserve the saved accent IDs.
    tide_pairs = [
        ('"#101827"', '"#0E1B27"'), ('"#162236"', '"#132C35"'),
        ('"#203149"', '"#1C3C44"'), ('"#142239"', '"#132A35"'),
        ('"#101A2B"', '"#0F232D"'), ('"#070D19"', '"#07131A"'),
        ('"#0D1B2C"', '"#0B2028"'), ('"#14243A"', '"#122D35"'),
        ('Qt.rgba(0.88, 0.84, 1, 0.09)', 'Qt.rgba(0.52, 0.86, 0.79, 0.10)'),
        ('Qt.rgba(0.88, 0.84, 1, 0.16)', 'Qt.rgba(0.52, 0.86, 0.79, 0.18)'),
        ('Qt.rgba(Math.min(255, r + 2) / 255, Math.max(0, g - 1) / 255, Math.min(255, b + 14) / 255, alpha)',
         'Qt.rgba(Math.min(255, r + 1) / 255, Math.min(255, g + 3) / 255, Math.min(255, b + 6) / 255, alpha)'),
        ('"#27DDF4"', '"#4FD8BB"'), ('"#041A27"', '"#06221E"'),
        ('Qt.rgba(0.153, 0.867, 0.957, 0.15)', 'Qt.rgba(0.31, 0.847, 0.733, 0.16)'),
        ('Qt.rgba(0.153, 0.867, 0.957, 0.38)', 'Qt.rgba(0.31, 0.847, 0.733, 0.34)'),
        ('"#647BFF"', '"#458EAD"'), ('"#B06BFF"', '"#777DCD"'),
        ('"#61E7D0"', '"#8BD89A"'),
        ('readonly property int rCard: 14', 'readonly property int rCard: 12'),
        ('readonly property int rCtl: 10', 'readonly property int rCtl: 8'),
        (': "Noto Sans SC"', ': Qt.uiLanguage.startsWith("zh") ? "Noto Sans SC" : "Segoe UI"'),
    ]
    for old, new in tide_pairs:
        value = value.replace(old, new)
    value = value.replace('"#F7F4FC"', '"#F1F7FF"')
    value = value.replace('"#F3F3F5"', '"#F1F5FC"', 1)
    value = value.replace('Qt.rgba(0.969, 0.957, 0.988, 0.64)', 'Qt.rgba(0.91, 0.95, 1.0, 0.68)')
    value = value.replace('Qt.rgba(0.969, 0.957, 0.988, 0.40)', 'Qt.rgba(0.91, 0.95, 1.0, 0.42)')
    value = value.replace('"#F5C84B"', '"#F6C86D"')
    write(path, value)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True, help="Path to a clean v2.2.2 checkout")
    parser.add_argument("--apply", action="store_true", help="Apply modifications (without this, only validate the base tree)")
    parser.add_argument("--check", action="store_true", help="Check a previously rebranded tree")
    args = parser.parse_args()
    global ROOT_TREE
    ROOT_TREE = args.root.resolve()
    if not ROOT_TREE.is_dir():
        parser.error("--root must be an existing source directory")
    cmake = ROOT_TREE / "CMakeLists.txt"
    if not cmake.is_file():
        parser.error("The selected directory does not contain CMakeLists.txt")

    if args.check:
        checks = {
            "Klystral project/version": bool(re.search(r"project\(klystral VERSION \d+\.\d+\.\d+ LANGUAGES C CXX\)", read(cmake))),
            "Klystral portable launcher": 'launcherName = L"Klystral.exe"' in read(ROOT_TREE / "include/veyra/base/PortableLayout.h"),
            "Klystral player binary name": 'OUTPUT_NAME "Klystral.Player"' in read(cmake) and 'playerName = L"Klystral.Player.exe"' in read(ROOT_TREE / "include/veyra/base/PortableLayout.h"),
            "Klystral helper binary names": 'OUTPUT_NAME "Klystral.FrameAnalyzer"' in read(cmake) and 'OUTPUT_NAME "Klystral.UpdateWorker"' in read(cmake),
            "Updater has no implicit repository": 'QUrl endpoint = veyra::portable::releaseApiUrl()' in read(ROOT_TREE / "include/veyra/ui/UpdateChecker.h"),
            "Updater checks for missing endpoint": 'if (endpoint_.isEmpty())' in read(ROOT_TREE / "src/ui/UpdateChecker.cpp"),
            "Updater smoke fixture targets Klystral repository": (
                "MoralityCoreFive/Klystral-Build" in read(ROOT_TREE / "scripts/acceptance/smoke-portable-update.py")
                and "Likely7/Veyra-NRVideo" not in read(ROOT_TREE / "scripts/acceptance/smoke-portable-update.py")
            ),
            "Klystral update packager normalizes executable paths": (
                'PLAYER = "Klystral.Player.exe"' in read(ROOT_TREE / "scripts/package-portable-update.py")
                and 'WORKER = "Klystral.UpdateWorker.exe"' in read(ROOT_TREE / "scripts/package-portable-update.py")
                and 'needed = {PLAYER.casefold(), "qt6core.dll", "platforms/qwindows.dll", "qml/veyra/main.qml"}'
                in read(ROOT_TREE / "scripts/package-portable-update.py")
            ),
            "Klystral update signer supports NVIDIA-only stable releases": (
                'add_argument("--package", action="append", required=True' in read(ROOT_TREE / "scripts/package-portable-update.py")
                and '"NVIDIA" not in flavors' in read(ROOT_TREE / "scripts/package-portable-update.py")
                and 'args.amd' not in read(ROOT_TREE / "scripts/package-portable-update.py")
            ),
            "Klystral icon present": (ROOT_TREE / "assets/veyra.ico").is_file(),
            "Internal QML import directory remains Veyra": 'QStringLiteral("/qml/Veyra")' in read(ROOT_TREE / "apps/veyra-qml/main.cpp"),
            "Internal QML module entry point remains Veyra": 'engine.loadFromModule("Veyra", "Main");' in read(ROOT_TREE / "apps/veyra-qml/main.cpp"),
            "Internal QML module identifier remains Veyra": read(ROOT_TREE / "qml/Veyra/qmldir").startswith("module Veyra\n"),
            "Klystral Tide visual identity": all(
                token in read(ROOT_TREE / "qml/Veyra/Theme.qml")
                for token in ('"#0E1B27"', '"#4FD8BB"', 'readonly property int rCard: 12',
                              'readonly property int rCtl: 8', '"#458EAD"', '"#777DCD"',
                              '"Segoe UI"', 'Qt.uiLanguage.startsWith("zh")', '"#0D111B"')
            ) and 'qsTr("Tide")' in read(ROOT_TREE / "qml/Veyra/SettingsPage.qml")
              and 'qsTr("Sea glass")' in read(ROOT_TREE / "qml/Veyra/SettingsPage.qml"),
            "Klystral English UI catalog translations": english_ui_catalog_complete(ROOT_TREE / "i18n/catalog.json"),
            "Klystral screenshot and image-batch filenames": read(ROOT_TREE / "src/ui/bridge/Export.cpp").count('QStringLiteral("-klystral.png")') == 2
                and 'QStringLiteral("-veyra.png")' not in read(ROOT_TREE / "src/ui/bridge/Export.cpp"),
            "GTA 6 console first-run default profile": 'entry.name = L"GTA 6 Console (NVIDIA)"' in read(ROOT_TREE / "src/ui/PlayerUiFacade.cpp"),
            "GTA 6 profile enables NVIDIA NR detail restoration": 'settings.nr = true;' in read(ROOT_TREE / "src/ui/PlayerUiFacade.cpp"),
            "Upstream licence retained": (ROOT_TREE / "LICENSE").is_file(),
            "Third-party notices retained": (ROOT_TREE / "THIRD_PARTY_NOTICES.md").is_file(),
        }
        for name, ok in checks.items():
            print(("PASS" if ok else "FAIL") + "  " + name)
        return 0 if all(checks.values()) else 2

    if not args.apply:
        print("Base tree detected. Re-run with --apply to make the fork changes.")
        if BASE not in read(cmake):
            parser.error("Expected the untouched v2.2.2 CMake project declaration")
        if not (ROOT_TREE / "LICENSE").is_file() or not (ROOT_TREE / "THIRD_PARTY_NOTICES.md").is_file():
            parser.error("Upstream licence or third-party notices are missing; refusing to continue")
        return 0

    if "project(klystral VERSION 0.1.0 LANGUAGES C CXX)" in read(cmake):
        parser.error("This tree already appears to be rebranded; refusing to apply twice")
    if BASE not in read(cmake):
        parser.error("Expected untouched v2.2.2 source. Rebase this script before applying to another upstream revision.")
    for required in ("LICENSE", "THIRD_PARTY_NOTICES.md", "apps/veyra-qml/main.cpp", "qml/Veyra/Theme.qml"):
        if not (ROOT_TREE / required).is_file():
            parser.error(f"Required upstream file is missing: {required}")

    # CMake project version and independently configurable release identity.
    replace_exact(cmake, BASE, "project(klystral VERSION 0.1.0 LANGUAGES C CXX)")
    cm = read(cmake)
    old = '  set(VEYRA_UPDATE_PUBLIC_KEY "" CACHE STRING "Ed25519 release verification key as 64 lowercase hex digits")\n'
    if cm.count(old) != 1:
        raise RuntimeError("Could not locate the inherited updater key declaration")
    new = ('  set(KLYSTRAL_UPDATE_PUBLIC_KEY "" CACHE STRING "Klystral Ed25519 release verification key (64 lowercase hex digits)")\n'
           '  set(KLYSTRAL_RELEASE_REPOSITORY "" CACHE STRING "Klystral release repository in owner/name form; blank disables updates")\n')
    cm = cm.replace(old, new)
    cm = cm.replace("VEYRA_UPDATE_PUBLIC_KEY", "KLYSTRAL_UPDATE_PUBLIC_KEY")
    cm = cm.replace("VEYRA_UPDATE_TEST_PORT", "KLYSTRAL_UPDATE_TEST_PORT")
    cm = cm.replace('  if(KLYSTRAL_UPDATE_PUBLIC_KEY AND\n     (NOT veyra_update_key_length EQUAL 64 OR NOT KLYSTRAL_UPDATE_PUBLIC_KEY MATCHES "^[0-9a-f]+$"))',
                    '  if(KLYSTRAL_UPDATE_PUBLIC_KEY AND\n     (NOT veyra_update_key_length EQUAL 64 OR NOT KLYSTRAL_UPDATE_PUBLIC_KEY MATCHES "^[0-9a-f]+$"))')
    # Guard the online updater until both an owned repository and an owned key exist.
    anchor = '  find_package(OpenSSL 1.1.1 REQUIRED COMPONENTS Crypto)\n'
    guard = ('  if(KLYSTRAL_RELEASE_REPOSITORY AND NOT KLYSTRAL_RELEASE_REPOSITORY MATCHES "^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")\n'
             '    message(FATAL_ERROR "KLYSTRAL_RELEASE_REPOSITORY must be owner/name")\n'
             '  endif()\n'
             '  if(KLYSTRAL_UPDATE_PUBLIC_KEY AND NOT KLYSTRAL_RELEASE_REPOSITORY)\n'
             '    message(FATAL_ERROR "Configure your own KLYSTRAL_RELEASE_REPOSITORY before enabling signed updates")\n'
             '  endif()\n')
    if cm.count(anchor) != 1:
        raise RuntimeError("Could not locate updater dependency block")
    cm = cm.replace(anchor, guard + anchor)
    cm = cm.replace('target_compile_definitions(veyra_portable_manifest PRIVATE KLYSTRAL_UPDATE_PUBLIC_KEY="${KLYSTRAL_UPDATE_PUBLIC_KEY}")',
                    'target_compile_definitions(veyra_portable_manifest PRIVATE KLYSTRAL_UPDATE_PUBLIC_KEY="${KLYSTRAL_UPDATE_PUBLIC_KEY}" KLYSTRAL_RELEASE_REPOSITORY="${KLYSTRAL_RELEASE_REPOSITORY}")')
    cm = cm.replace('add_executable(veyra_frame_analyzer apps/frame-analyzer/main.cpp)\n',
                    'add_executable(veyra_frame_analyzer apps/frame-analyzer/main.cpp)\n'
                    'set_target_properties(veyra_frame_analyzer PROPERTIES OUTPUT_NAME "Klystral.FrameAnalyzer")\n')
    cm = cm.replace('  add_executable(veyra_update_worker apps/veyra-portable/UpdateWorker.cpp)\n',
                    '  add_executable(veyra_update_worker apps/veyra-portable/UpdateWorker.cpp)\n'
                    '  set_target_properties(veyra_update_worker PROPERTIES OUTPUT_NAME "Klystral.UpdateWorker")\n')
    player_anchor = ('  add_executable(veyra_qml_ui WIN32 apps/veyra-qml/main.cpp apps/veyra-qml/ProfileInstance.cpp\n'
                     '    src/ui/QmlDataDirectory.cpp src/ui/QmlDiskCache.cpp)\n')
    if cm.count(player_anchor) != 1:
        raise RuntimeError("Could not locate the native player target")
    cm = cm.replace(player_anchor, player_anchor +
                    '  set_target_properties(veyra_qml_ui PROPERTIES OUTPUT_NAME "Klystral.Player")\n')
    cm = cm.replace('"Veyra Video Player"', '"Klystral Video Player"')
    cm = cm.replace('set(VEYRA_RESOURCE_INTERNAL_NAME "veyra_qml_ui")', 'set(VEYRA_RESOURCE_INTERNAL_NAME "Klystral.Player")')
    cm = cm.replace('set(VEYRA_RESOURCE_FILENAME "veyra_qml_ui.exe")', 'set(VEYRA_RESOURCE_FILENAME "Klystral.Player.exe")')
    cm = cm.replace('"Veyra Launcher"', '"Klystral Launcher"')
    cm = cm.replace('"Veyra Update Worker"', '"Klystral Update Worker"')
    cm = cm.replace('set(VEYRA_RESOURCE_INTERNAL_NAME "veyra_update_worker")', 'set(VEYRA_RESOURCE_INTERNAL_NAME "Klystral.UpdateWorker")')
    cm = cm.replace('set(VEYRA_RESOURCE_FILENAME "veyra_update_worker.exe")', 'set(VEYRA_RESOURCE_FILENAME "Klystral.UpdateWorker.exe")')
    cm = cm.replace('set(VEYRA_RESOURCE_INTERNAL_NAME "Veyra")', 'set(VEYRA_RESOURCE_INTERNAL_NAME "Klystral")')
    cm = cm.replace('set(VEYRA_RESOURCE_FILENAME "Veyra.exe")', 'set(VEYRA_RESOURCE_FILENAME "Klystral.exe")')
    cm = cm.replace('scripts/installer/Veyra.iss', 'scripts/installer/Klystral.iss')
    write(cmake, cm)

    # Native application and resource identity. Keep IDI_VEYRA / target names internal.
    main_cpp = ROOT_TREE / "apps/veyra-qml/main.cpp"
    replace_text(main_cpp, [
        ("Veyra", "Klystral"),
        # The QML import URI remains Veyra for module/resource compatibility.
        ('QStringLiteral("/qml/Klystral")', 'QStringLiteral("/qml/Veyra")'),
        ('engine.loadFromModule("Klystral", "Main");', 'engine.loadFromModule("Veyra", "Main");'),
        ("veyra-crash-", "klystral-crash-"),
        ("veyra-last-failure", "klystral-last-failure"),
        ("veyra-qml.old.log", "klystral.old.log"),
        ("veyra-qml.log", "klystral.log"),
        ('L"veyra-qml-"', 'L"klystral-"'),
        # Keep native window class identifiers stable for capture tools and UI tests.
        ("VeyraQmlVideoHost", "KlystralQmlVideoHost"),
        ("KlystralQmlVideoHost", "VeyraQmlVideoHost"),
        ("KlystralApp", "VeyraApp"),
    ])
    version_rc = ROOT_TREE / "apps/veyra/version.rc.in"
    replace_text(version_rc, [
        ('"Veyra"', '"Klystral"'),
        ('"Veyra contributors. GPL-3.0."', '"Klystral contributors; includes GPL-3.0 upstream code."'),
    ])

    # Data, screenshots and single-instance namespaces are isolated from the original app.
    layout = ROOT_TREE / "include/veyra/base/PortableLayout.h"
    replace_text(layout, [
        ('L"veyra_qml_ui.exe"', 'L"Klystral.Player.exe"'),
        ('L"veyra_update_worker.exe"', 'L"Klystral.UpdateWorker.exe"'),
        ('L"Veyra.exe"', 'L"Klystral.exe"'),
        ('L".veyra-update"', 'L".klystral-update"'),
        ('"VEYRA_PORTABLE_V1\\n', '"KLYSTRAL_PORTABLE_V1\\n'),
    ])
    launcher_instance = ROOT_TREE / "src/base/LauncherInstance.cpp"
    replace_text(launcher_instance, [
        (".veyra-instance.v1", ".klystral-instance.v1"),
        (".veyra-exit-request.v1", ".klystral-exit-request.v1"),
        ("Veyra.Qml.Profile.", "Klystral.Qml.Profile."),
        ("veyra-hang-", "klystral-hang-"),
        ("Veyra.exe", "Klystral.exe"),
        ("veyra_qml_ui.exe", "Klystral.Player.exe"),
    ])
    data_migration = ROOT_TREE / "src/ui/QmlDataDirectory.cpp"
    replace_text(data_migration, [
        ('L"veyra.ini"', 'L"klystral.ini"'),
        ("migration-from-1.4.4.v1", "klystral-migration-from-legacy.v1"),
        ("VEYRA_QML_DATA_MIGRATION 1", "KLYSTRAL_QML_DATA_MIGRATION 1"),
        ("2.0.0 data directory", "Klystral data directory"),
        ("2.0.0 data migration", "Klystral data migration"),
    ])
    launcher = ROOT_TREE / "apps/veyra-portable/Launcher.cpp"
    update_worker = ROOT_TREE / "apps/veyra-portable/UpdateWorker.cpp"
    replace_text(launcher, [
        ("Veyra", "Klystral"), (".veyra-running.lock", ".klystral-running.lock"),
        (".veyra-update", ".klystral-update"),
    ])
    replace_text(update_worker, [("Veyra", "Klystral")])

    # Remove creator-owned donation destinations and upstream issue/release routing.
    preferences = ROOT_TREE / "src/ui/bridge/Preferences.cpp"
    pref_text = read(preferences)
    pref_text = pref_text.replace('QStringLiteral("Veyra")', 'QStringLiteral("Klystral")')
    pref_text = pref_text.replace('QStringLiteral("https://github.com/Likely7/Veyra-NRVideo#readme")',
                                  'QStringLiteral("https://github.com/")')
    pref_text = pref_text.replace('QStringLiteral("https://github.com/Likely7/Veyra-NRVideo/issues")',
                                  'QStringLiteral("https://github.com/")')
    pref_text = pref_text.replace('QStringLiteral("https://github.com/Likely7/Veyra-NRVideo/releases")',
                                  'QStringLiteral("https://github.com/")')
    sponsor_pattern = re.compile(r"bool QmlPlayerBridge::openSponsorLink\(const QString& id\) \{.*?\n\}\nQObject\* QmlPlayerBridge::updates\(\) const", re.S)
    sponsor_replacement = '''bool QmlPlayerBridge::openSponsorLink(const QString& id) {
    Q_UNUSED(id);
    emit notice(tr("Klystral support links will be added after the fork has its own official project home."), false);
    return false;
}
QObject* QmlPlayerBridge::updates() const'''
    pref_text, n = sponsor_pattern.subn(sponsor_replacement, pref_text, count=1)
    if n != 1:
        raise RuntimeError("Could not safely remove upstream creator donation routing")
    write(preferences, pref_text)
    remote = ROOT_TREE / "src/ui/bridge/RemotePlay.cpp"
    remote_text = read(remote)
    account_pattern = re.compile(r"void QmlPlayerBridge::ps5OpenAccountChecker\(\) \{.*?\n\}", re.S)
    account_replacement = '''void QmlPlayerBridge::ps5OpenAccountChecker() {
    impl_->ps5Status = tr("Use Sony's official account sign-in. The Klystral walkthrough will be published with this fork's documentation.");
    emit ps5Changed();
}'''
    remote_text, n = account_pattern.subn(account_replacement, remote_text, count=1)
    if n != 1:
        raise RuntimeError("Could not safely replace the inherited PSN guide link")
    write(remote, remote_text)

    # Seed a user-editable GTA 6 console preset on a clean Klystral install.
    # Existing user sessions and presets always take priority.
    facade = ROOT_TREE / "src/ui/PlayerUiFacade.cpp"
    facade_text = read(facade)
    profile_helper = '''veyra::engine::PresetEntry gta6ConsolePreset() {
    using namespace veyra::engine;
    EnhancementSettings settings;
    settings.nr = true;
    settings.sr = true;
    settings.srTarget = pipeline::SrTarget::Uhd4K;
    settings.videoSrQuality = videoSrQualityFor(VideoSrFamily::Standard, 2);
    settings.multiplier = 2;
    settings.frameGenerationBackend = FrameGenerationBackend::Vfg;
    settings.vfgQuality = 1; // Medium
    settings.flow = FlowQuality::Balanced;
    settings.opticalFlowBackend = OpticalFlowBackend::Nvidia;
    settings.content = ContentRate::Auto;

    PresetEntry entry;
    entry.name = L"GTA 6 Console (NVIDIA)";
    entry.note = L"For console capture, use 1440p60 NV12 SDR / BT.709, or P010 + HDR/PQ for native HDR10. One NVIDIA NR detail-restoration layer, Auto cadence removal, RTX Video SR to UHD 4K, and 2X NVIDIA VFG activate when their required runtimes are available.";
    entry.kind = ChainMode::List;
    entry.builtin = false;
    entry.contents = presetContentMask(PresetContent::Chain) |
                     presetContentMask(PresetContent::Color) |
                     presetContentMask(PresetContent::FrameGeneration) |
                     presetContentMask(PresetContent::Flow);
    entry.chain = toChain(settings);
    entry.color = settings.color;
    entry.fg = {settings.multiplier, settings.frameGenerationBackend, settings.vfgQuality};
    entry.globals = ChainGlobalSettings::capture(settings);
    entry.flow = PresetFlowSettings::capture(settings);
    return entry;
}

'''
    profile_anchor = "// Network buffering keeps the playback position frozen"
    if facade_text.count(profile_anchor) != 1 or "gta6ConsolePreset()" in facade_text:
        raise RuntimeError("Could not safely add the GTA 6 console profile helper")
    facade_text = facade_text.replace(profile_anchor, profile_helper + profile_anchor, 1)
    old_legacy_tail = '''    if (imported.empty()) return true;
    if (!presets_.importLegacy(imported)) { error_ = presets_.error(); return false; }
    return true;
}'''
    new_legacy_tail = '''    if (!imported.empty() && !presets_.importLegacy(imported)) { error_ = presets_.error(); return false; }

    // Give a clean Klystral install a useful console-game starting point. The
    // profile lives in the user's library and can be changed or removed; an
    // existing session, preset library, or legacy profile always takes priority.
    const auto exists = [](const std::filesystem::path& path) {
        std::error_code ec;
        return std::filesystem::exists(path, ec);
    };
    const bool hasSavedState = exists(dataDirectory_ / L"presets.v1") ||
        exists(dataDirectory_ / L"chain-session.v1") || exists(dataDirectory_ / L"ui-session.v1") ||
        exists(dataDirectory_ / L"user-presets.v1") || exists(dataDirectory_ / L"nr-presets.v1");
    if (!hasSavedState && presets_.entries().empty()) {
        if (!presets_.put(gta6ConsolePreset()) || !presets_.setDefault(presets_.entries().size() - 1)) {
            error_ = presets_.error();
            return false;
        }
    }
    return true;
}'''
    if facade_text.count(old_legacy_tail) != 1:
        raise RuntimeError("Could not safely seed the GTA 6 console default profile")
    facade_text = facade_text.replace(old_legacy_tail, new_legacy_tail, 1)
    write(facade, facade_text)

    # Disable default network update checks until an owned repository/key is configured.
    update_header = ROOT_TREE / "include/veyra/ui/UpdateChecker.h"
    uh = read(update_header)
    if 'QUrl endpoint = veyra::portable::releaseApiUrl(),' not in uh:
        raise RuntimeError("Could not find the UpdateChecker default endpoint")
    update_cpp = ROOT_TREE / "src/ui/UpdateChecker.cpp"
    uc = read(update_cpp)
    uc = uc.replace('if (automaticScheduled_ || QCoreApplication::arguments().contains(QStringLiteral("--portable-update-probe"))) return;',
                    'if (endpoint_.isEmpty() || automaticScheduled_ || QCoreApplication::arguments().contains(QStringLiteral("--portable-update-probe"))) return;')
    old_check = '''    if (checking()) { manual_ = manual_ || manual; return; }
    manual_ = manual;
    request(endpoint_ == veyra::portable::releaseApiUrl() ? veyra::portable::releaseApiUrl(route_) : endpoint_);
    emit checkingChanged();'''
    new_check = '''    if (checking()) { manual_ = manual_ || manual; return; }
    manual_ = manual;
    if (endpoint_.isEmpty()) {
        if (manual_) emit notice(tr("Automatic updates are available only in a signed Klystral portable release."), true);
        emit completed(QStringLiteral("release-channel-not-configured"));
        return;
    }
    request(endpoint_ == veyra::portable::releaseApiUrl() ? veyra::portable::releaseApiUrl(route_) : endpoint_);
    emit checkingChanged();'''
    if uc.count(old_check) != 1:
        raise RuntimeError("Could not safely insert the updater-disabled guard")
    uc = uc.replace(old_check, new_check)
    uc = uc.replace('"Veyra-Update-Check"', '"Klystral-Update-Check"')
    old_valid_pattern = re.compile(
        r"(?m)^([ \t]*)const bool validUrl = [^\n]+\n[ \t]*&& [^\n]+\n[ \t]*&& [^\n]+;"
    )
    match_valid = old_valid_pattern.search(uc)
    if not match_valid:
        raise RuntimeError("Could not locate the inherited release-link validation")
    indent = match_valid.group(1)
    new_valid = (indent + 'static const QRegularExpression repositoryEndpoint(QStringLiteral("^/repos/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)/releases/latest$"));\n'
        + indent + 'const auto repositoryMatch = repositoryEndpoint.match(endpoint_.path());\n'
        + indent + 'const QString expectedRepository = repositoryMatch.hasMatch()\n'
        + indent + '    ? repositoryMatch.captured(1) + QStringLiteral("/") + repositoryMatch.captured(2)\n'
        + indent + '    : QStringLiteral("Klystral-Test/Klystral"); // Test-only injected endpoint.\n'
        + indent + 'const bool validUrl = url.scheme() == QStringLiteral("https") && url.host() == QStringLiteral("github.com")\n'
        + indent + '    && url.userInfo().isEmpty() && url.port(-1) == -1 && !url.hasQuery() && !url.hasFragment()\n'
        + indent + '    && url.path() == QStringLiteral("/") + expectedRepository + QStringLiteral("/releases/tag/") + tag;')
    uc = old_valid_pattern.sub(lambda _: new_valid, uc, count=1)
    write(update_cpp, uc)
    tests_update = ROOT_TREE / "tests/unit/UpdateCheckerTests.cpp"
    if tests_update.is_file():
        tt = read(tests_update)
        tt = tt.replace("https://github.com/Likely7/Veyra-NRVideo/releases/tag/", "https://github.com/Klystral-Test/Klystral/releases/tag/")
        tt = tt.replace("user-agent: veyra-update-check", "user-agent: klystral-update-check")
        write(tests_update, tt)
    tests_contract = ROOT_TREE / "tests/unit/UiContractTests.cpp"
    if tests_contract.is_file():
        replace_text(tests_contract, [("VEYRA_PORTABLE_V1", "KLYSTRAL_PORTABLE_V1")])
    for test_path in ("scripts/acceptance/smoke-portable-update.py",
                      "scripts/acceptance/portable-smoke.ps1",
                      "scripts/acceptance/ampere-fg-check.ps1"):
        candidate = ROOT_TREE / test_path
        if candidate.is_file():
            replace_text(candidate, [("Likely7/Veyra-NRVideo", "MoralityCoreFive/Klystral-Build"),
                                     ("Veyra.exe", "Klystral.exe"),
                                     ("Veyra-portable-update-v1.json", "Klystral-portable-update-v1.json"),
                                     ("Veyra-portable", "Klystral-portable"),
                                     (".veyra-update", ".klystral-update")])

    manifest_h = ROOT_TREE / "include/veyra/base/PortableUpdateManifest.h"
    replace_text(manifest_h, [("Veyra-portable-update-v1.json", "Klystral-portable-update-v1.json")])
    manifest_cpp = ROOT_TREE / "src/base/PortableUpdateManifest.cpp"
    mc = read(manifest_cpp)
    mc = mc.replace('QByteArray::fromHex(QByteArrayLiteral(VEYRA_UPDATE_PUBLIC_KEY))',
                    'QByteArray::fromHex(QByteArrayLiteral(KLYSTRAL_UPDATE_PUBLIC_KEY))')
    mc = mc.replace('VEYRA_UPDATE_TEST_PORT', 'KLYSTRAL_UPDATE_TEST_PORT')
    mc = mc.replace('QStringLiteral("https://github.com")', 'QStringLiteral("https://github.com")')
    mc = mc.replace('QStringLiteral("/repos/Likely7/Veyra-NRVideo/releases/latest")',
                    'QStringLiteral("/repos/") + QStringLiteral(KLYSTRAL_RELEASE_REPOSITORY) + QStringLiteral("/releases/latest")')
    mc = mc.replace('QStringLiteral("https://api.github.com/repos/Likely7/Veyra-NRVideo/releases/latest")',
                    'QStringLiteral("https://api.github.com/repos/") + QStringLiteral(KLYSTRAL_RELEASE_REPOSITORY) + QStringLiteral("/releases/latest")')
    mc = mc.replace('QStringLiteral("/Likely7/Veyra-NRVideo/releases/download/v")',
                    'QStringLiteral("/") + QStringLiteral(KLYSTRAL_RELEASE_REPOSITORY) + QStringLiteral("/releases/download/v")')
    mc = mc.replace('QStringLiteral("Veyra-portable")', 'QStringLiteral("Klystral-portable")')
    mc = mc.replace('QStringLiteral("Veyra-%1-%2-win64-portable.zip")', 'QStringLiteral("Klystral-%1-%2-win64-portable.zip")')
    # Avoid malformed URLs if the repository has not been supplied at configure time.
    mc = mc.replace('QUrl releaseApiUrl(DownloadRoute route) {\n',
                    'QUrl releaseApiUrl(DownloadRoute route) {\n    if (QStringLiteral(KLYSTRAL_RELEASE_REPOSITORY).isEmpty()) return {};\n')
    mc = mc.replace('QUrl assetUrl(const QString& version, const QString& asset, DownloadRoute route) {\n',
                    'QUrl assetUrl(const QString& version, const QString& asset, DownloadRoute route) {\n    if (QStringLiteral(KLYSTRAL_RELEASE_REPOSITORY).isEmpty()) return {};\n')
    write(manifest_cpp, mc)
    portable_update = ROOT_TREE / "src/ui/PortableUpdate.cpp"
    pu = read(portable_update).replace('"Veyra-Portable-Update"', '"Klystral-Portable-Update"').replace("Veyra 已更新", "Klystral 已更新")
    write(portable_update, pu)

    # Portable package and installer names/markers become unique to this fork.
    portable_script = ROOT_TREE / "scripts/package-portable-update.py"
    replace_text(portable_script, [
        ('PLAYER = "veyra_qml_ui.exe"', 'PLAYER = "Klystral.Player.exe"'),
        ('WORKER = "veyra_update_worker.exe"', 'WORKER = "Klystral.UpdateWorker.exe"'),
        ('needed = {PLAYER, "qt6core.dll", "platforms/qwindows.dll", "qml/veyra/main.qml"}',
         'needed = {PLAYER.casefold(), "qt6core.dll", "platforms/qwindows.dll", "qml/veyra/main.qml"}'),
        ("Veyra-portable-update-v1.json", "Klystral-portable-update-v1.json"),
        ("Veyra-", "Klystral-"), ("Veyra.exe", "Klystral.exe"),
        ("VEYRA_PORTABLE_V1", "KLYSTRAL_PORTABLE_V1"),
        ("Veyra-portable", "Klystral-portable"),
        ("Veyra.exe", "Klystral.exe"),
    ])
    patch_portable_update_signer(portable_script)
    portable_text = read(portable_script)
    start_pattern = re.compile(r'        bundle\.writestr\(f"\{prefix\}/START-HERE\.txt",\n.*?\n    print\(destination\)', re.S)
    start_replacement = (
        '        bundle.writestr(f"{prefix}/START-HERE.txt",\n'
        '                        "Run Klystral.exe. This is a separate fork with a fresh settings profile.\\n"\n'
        '                        "Signed stable updates are available from Settings > About > Check for updates.\\n")\n'
        '    print(destination)'
    )
    portable_text, start_count = start_pattern.subn(lambda _: start_replacement, portable_text, count=1)
    if start_count != 1:
        raise RuntimeError("Could not replace inherited portable first-run instructions")
    write(portable_script, portable_text)
    installer_old = ROOT_TREE / "scripts/installer/Veyra.iss"
    installer_new = ROOT_TREE / "scripts/installer/Klystral.iss"
    replace_text(installer_old, [
        ("Veyra", "Klystral"), ("veyra", "klystral"),
        ("https://github.com/Likely7/Klystral", "https://github.com/"),
        ("https://github.com/Likely7/Veyra-NRVideo", "https://github.com/"),
    ])
    installer_old.rename(installer_new)
    pack_win = ROOT_TREE / "scripts/package-windows-installer.py"
    pw = read(pack_win)
    pw = pw.replace('"""Build a Windows Setup EXE from one audited Veyra GPU stage."""',
                    '"""Build a Windows Setup EXE from one audited Klystral GPU stage."""')
    pw = pw.replace('ARTIFACTS = Path("E:/项目/Veyra")',
                    'ARTIFACTS = Path(os.environ.get("KLYSTRAL_ARTIFACTS", ROOT / "artifacts")).resolve()')
    pw = pw.replace('Veyra-', 'Klystral-').replace('VEYRA_PORTABLE_V1', 'KLYSTRAL_PORTABLE_V1')
    pw = pw.replace('Veyra.Win64.', 'Klystral.Win64.').replace('Veyra.exe', 'Klystral.exe')
    pw = pw.replace('veyra-installation.txt', 'klystral-installation.txt')
    pw = pw.replace('Veyra.Win64.', 'Klystral.Win64.')
    pw = pw.replace('"scripts/installer/Veyra.iss"', '"scripts/installer/Klystral.iss"')
    pw = pw.replace('"scripts/installer/Veyra.iss"', '"scripts/installer/Klystral.iss"')
    pw = pw.replace('"Veyra.iss"', '"Klystral.iss"')
    pw = pw.replace('Klystral.iss"', 'Klystral.iss"')
    pw = pw.replace('under the Veyra artifact tree', 'under the Klystral artifact tree')
    write(pack_win, pw)

    # UI palette and QML text. The inherited QML module name remains Veyra for ABI stability.
    theme = ROOT_TREE / "qml/Veyra/Theme.qml"
    patch_theme(theme)
    settings = ROOT_TREE / "qml/Veyra/SettingsPage.qml"
    st = read(settings)
    st = st.replace('hint: qsTr("日落：深靛紫底、日落渐变强调色；经典：原来的黑灰配色")',
                    'hint: qsTr("Tide: deep slate surfaces with sea-glass highlights; Classic: neutral dark surfaces")')
    st = st.replace('{ id: "dusk", label: qsTr("日落") }', '{ id: "dusk", label: qsTr("Tide") }')
    st = st.replace('qsTr("日落配色下打开软件时播放，单击或按任意键可跳过")',
                    'qsTr("Plays on launch with the Tide palette; click or press any key to skip")')
    st = st.replace('{ id: "orange", c: "#FF8A3D", tip: qsTr("橙色"), duskTip: qsTr("日落渐变") }',
                    '{ id: "cyan", c: "#4FD8BB", tip: qsTr("Sea glass"), duskTip: qsTr("Sea glass to indigo") }')
    st = st.replace('(veyra.preferences.accent || "orange") === modelData.id',
                    '(veyra.preferences.accent === "white" ? "white" : "cyan") === modelData.id')
    st = st.replace('modelData.id === "orange"', 'modelData.id === "cyan"')
    st = st.replace('qsTr("橙色")', 'qsTr("Sea glass")').replace('qsTr("日落渐变")', 'qsTr("Sea glass to indigo")')
    write(settings, st)
    intro = ROOT_TREE / "qml/Veyra/DuskIntro.qml"
    patch_intro(intro)
    intro_text = read(intro)
    for old, new in [
        ('"#07060D"', '"#050B17"'), ('"#0B0916"', '"#071326"'), ('"#120E22"', '"#0B1D33"'),
        ('"#1B1430"', '"#122948"'), ('"#2A1A3A"', '"#1B3655"'), ('"#120F24"', '"#0B1830"'),
        ('"#2A1C46"', '"#12325A"'), ('"#5B2C5E"', '"#1C4C78"'), ('"#9A4670"', '"#316C9E"'),
        ('"#C9677E"', '"#755FE0"'), ('"#0F0B1A"', '"#071529"'), ('"#060509"', '"#040914"'),
        ('"#3A2148"', '"#13395C"'), ('"#0D0B19"', '"#070E1E"'),
        ('"#F8C79A"', '"#49E4F1"'), ('"#F29AC0"', '"#5E9BFF"'), ('"#CDB6F8"', '"#B08AFF"'),
    ]:
        intro_text = intro_text.replace(old, new)
    for old, new in [
        ('"#050B17"', '"#041018"'), ('"#071326"', '"#07191F"'), ('"#0B1D33"', '"#0B222A"'),
        ('"#122948"', '"#123039"'), ('"#1B3655"', '"#1B4147"'), ('"#0B1830"', '"#0B2229"'),
        ('"#12325A"', '"#17434D"'), ('"#1C4C78"', '"#23616E"'), ('"#316C9E"', '"#378F92"'),
        ('"#755FE0"', '"#6677C7"'), ('"#071529"', '"#071B21"'), ('"#040914"', '"#030D12"'),
        ('"#13395C"', '"#1B4B54"'), ('"#070E1E"', '"#07151A"'),
        ('"#49E4F1"', '"#4FD8BB"'), ('"#5E9BFF"', '"#458EAD"'), ('"#B08AFF"', '"#777DCD"'),
    ]:
        intro_text = intro_text.replace(old, new)
    intro_text = intro_text.replace('1164 / 969', '1697 / 856')
    write(intro, intro_text)
    home = ROOT_TREE / "qml/Veyra/HomePage.qml"
    home_text = read(home).replace('1164 / 969', '1697 / 856')
    home_text = home_text.replace('qsTr("本软件开源免费，如果对你有帮助，你可以 →")', 'qsTr("Klystral 是独立开源分支，欢迎了解项目 →")')
    home_text = home_text.replace('qsTr("请作者喝杯咖啡")', 'qsTr("项目说明")')
    home_text = home_text.replace('name: "coffee"', 'name: "info"')
    write(home, home_text)
    rebrand_qml_tree(ROOT_TREE / "qml/Veyra")
    replace_sponsor_panel(ROOT_TREE / "qml/Veyra/SponsorPanel.qml")

    # Update translated, visible product references while retaining upstream URLs in translations.
    rebrand_cpp_catalog_source_keys(ROOT_TREE)
    catalog = ROOT_TREE / "i18n/catalog.json"
    if catalog.is_file():
        transform_catalog(catalog)
        add_english_ui_translations(catalog)

    # Drop in brand art. Original asset file names are kept because the QRC/CMake manifests use them.
    asset_map = {
        "klystral.ico": "assets/veyra.ico",
        "logo.png": "qml/Veyra/logo.png",
        "logo-dusk.png": "qml/Veyra/logo-dusk.png",
        "wordmark-dusk.png": "qml/Veyra/wordmark-dusk.png",
        "wordmark-dusk-glow.png": "qml/Veyra/wordmark-dusk-glow.png",
        "wordmark-dusk-n.png": "qml/Veyra/wordmark-dusk-n.png",
        "wordmark-dusk-r.png": "qml/Veyra/wordmark-dusk-r.png",
        "wordmark-dusk-veyra.png": "qml/Veyra/wordmark-dusk-veyra.png",
        "backdrop-dusk.png": "qml/Veyra/backdrop-dusk.png",
        "backdrop-dusk-strong.png": "qml/Veyra/backdrop-dusk-strong.png",
        "intro-sun.png": "qml/Veyra/intro-sun.png",
        "intro-sun-glow.png": "qml/Veyra/intro-sun-glow.png",
        "intro-horizon.png": "qml/Veyra/intro-horizon.png",
    }
    for source_name, target_name in asset_map.items():
        source = ASSETS / source_name
        if not source.is_file():
            raise RuntimeError(f"Bundled brand asset missing: {source_name}")
        target = ROOT_TREE / target_name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    # Keep the generated lockup and app mark as explicit fork assets as well.
    shutil.copy2(ASSETS / "klystral-logo.png", ROOT_TREE / "assets/klystral-logo.png")
    shutil.copy2(ASSETS / "klystral-app-icon.png", ROOT_TREE / "assets/klystral-app-icon.png")
    shutil.copy2(ASSETS / "klystral.ico", ROOT_TREE / "assets/klystral.ico")

    # Rename the optional development launcher; compiled targets retain stable internal identifiers.
    old_cmd = ROOT_TREE / "Veyra.cmd"
    if old_cmd.is_file():
        cmd_text = read(old_cmd).replace("start-veyra.ps1", "start-klystral.ps1")
        write(ROOT_TREE / "Klystral.cmd", cmd_text)
        old_cmd.unlink()
    old_start = ROOT_TREE / "scripts/start-veyra.ps1"
    if old_start.is_file():
        start_text = read(old_start).replace("Build Veyra", "Build Klystral")
        write(ROOT_TREE / "scripts/start-klystral.ps1", start_text)
        old_start.unlink()
    # Install the verifier in the fork source tree.
    checker = ROOT / "scripts/klystral-rebrand-check.py"
    if checker.is_file():
        shutil.copy2(checker, ROOT_TREE / "scripts/klystral-rebrand-check.py")

    # Product docs replace the upstream README surfaces; historical docs and licences remain intact.
    write(ROOT_TREE / "README.md", '''# Klystral

**Independent open-source video playback and enhancement fork**

Klystral begins from the public Veyra NR Video source at `v2.2.2` (28 November 2026). It keeps the upstream C++20, Qt 6 / QML, Direct3D 12 and FFmpeg architecture while establishing a separate product identity, artwork, application profile, portable package identity and installer.

## What it does

- Video and image playback with GPU-accelerated processing.
- Noise reduction, super-resolution, anti-aliasing, colour tools and HDR paths where the required hardware and runtimes are available.
- Frame generation and cadence controls through supported backends.
- Capture-card, screen, remote-play and streaming inputs enabled by the build configuration.
- Recording, snapshots, subtitles and video export.

Feature availability depends on GPU, driver, SDK, runtime and build options. The upstream hardware-validation history is not a Klystral test result.

## Build status

This source fork is **Klystral 0.1.0**. It is not yet a signed Windows release. Follow `docs/KLYSTRAL_FORK.md` before building or packaging. The inherited updater is intentionally disabled until the fork has its own public repository and Ed25519 release key; it must never install Veyra releases into Klystral.

The original CMake target names, C++ namespace `veyra`, internal QML module `Veyra`, and some filenames remain as compatibility implementation details. They are not the product name. This avoids an unsafe mass rename across the rendering, Qt resource and shader build graph.

## Licensing and attribution

Klystral is a fork of [Likely7/Veyra-NRVideo](https://github.com/Likely7/Veyra-NRVideo), based on tag `v2.2.2`. The upstream `LICENSE` and `THIRD_PARTY_NOTICES.md` are retained. The main program remains GPL-3.0; optional/combined components retain their respective upstream licences and notices. Do not remove copyright headers, third-party notices or required corresponding source when redistributing.

Klystral does not claim to be the original Veyra project and is not endorsed by its maintainers.
''')
    write(ROOT_TREE / "README_EN.md", "# Klystral\n\nSee [README.md](README.md) for the project overview, build notes, attribution and licensing.\n")
    write(ROOT_TREE / "README_CN.md", "# Klystral\n\nKlystral 是基于 Likely7/Veyra-NRVideo `v2.2.2` 的独立开源分支。请阅读 [README.md](README.md) 与 [docs/KLYSTRAL_FORK.md](docs/KLYSTRAL_FORK.md) 了解功能、构建限制、上游归属与许可。\n")
    write(ROOT_TREE / "AGENTS.md", """# Klystral contributor notes

- Treat this as an independent GPL-3.0 fork of Likely7/Veyra-NRVideo v2.2.2.
- Preserve upstream copyright headers, `LICENSE`, `THIRD_PARTY_NOTICES.md`, third-party licences and source-offer obligations.
- Do not copy proprietary SDKs, models, driver DLLs, user data, credentials or machine-specific paths into commits or packages.
- Keep the D3D12 render path, frame scheduling, timestamps, colour metadata, audio synchronisation and export semantics intact unless a targeted test proves a change safe.
- Do not claim performance, GPU support or image-quality improvements without repeatable measurements on named hardware and drivers.
- Klystral's online updater is disabled until the fork owns both its release repository and Ed25519 signing key. Never use Veyra's signing key or release endpoints.
- Build and test in local task-specific directories. Avoid touching installed virtual-camera drivers or other system components without explicit operator approval.
""")
    write(ROOT_TREE / "docs/DEVELOPMENT.md", """# Klystral development

Klystral is a Windows x64 C++20 / Qt 6 / QML / Direct3D 12 source fork. Use a current Visual Studio 2022 C++ toolchain, CMake 3.24+, Ninja, the Qt version specified by the upstream build, and the audited FFmpeg/SDK dependencies required by your selected feature switches.

Start with `docs/KLYSTRAL_FORK.md` and the repository's `CMakePresets.json`. Configure a fresh build directory; do not reuse an upstream CMake cache. A basic local configuration is:

```powershell
cmake -S . -B out/build/klystral -G Ninja -DCMAKE_BUILD_TYPE=Release -DKLYSTRAL_RELEASE_REPOSITORY= -DKLYSTRAL_UPDATE_PUBLIC_KEY=
cmake --build out/build/klystral --target veyra_qml_ui
```

The target name and some internal source paths retain the upstream `veyra` prefix for compatibility. They do not change the product identity. Add SDK roots and optional feature switches only when those dependencies have been installed and licensed locally.

Do not package a release until both GPU-specific stages and every runtime/redistribution licence have been audited. Update checks are intentionally unavailable until a Klystral repository and new Ed25519 public key have been configured.
""")
    write(ROOT_TREE / "docs/KLYSTRAL_FORK.md", '''# Klystral fork integration notes

## Source baseline

- Upstream: `Likely7/Veyra-NRVideo`
- Base tag: `v2.2.2`
- Base commit: `52481824847b6ad20c9872af1fa3575ff8b74141`
- Fork product version: `0.1.0`
- Product identity: `Klystral`
- Public release repository: **not configured**

## Important boundaries

1. The upstream C++ namespace, internal QML module, CMake target names and many source filenames are intentionally retained. Renaming those globally would touch generated Qt resources, plugin imports, shaders, tests and dozens of build scripts without improving the user's experience.
2. The product profile, single-instance identity, screenshot folder, portable launcher, portable marker, installer identity and visible artwork are Klystral-specific. Install Klystral in a separate folder from Veyra.
3. Automatic release checks and signed portable updates are inactive in generic builds. Signed Klystral release builds must configure `KLYSTRAL_RELEASE_REPOSITORY=owner/name` and the matching Klystral Ed25519 public key; keep the private key offline and never reuse the upstream Veyra key.
4. Creator sponsorship destinations and upstream issue/release routing are removed from the product UI. Configure Klystral's own support pages only after the fork has its own maintainer and repository.
5. Third-party source, proprietary SDKs, models, driver runtimes and redistribution permissions must be audited separately. A successful compile is not evidence that a distributable package is legally or technically complete.

## Branding files

`assets/klystral-logo.png`, `assets/klystral-app-icon.png` and `assets/klystral.ico` are the generated master identity assets. The original Qt resource filenames remain in place to minimise project-file churn; their contents now carry Klystral artwork. The default Tide palette uses blue-green surfaces, sea-glass accents, an indigo gradient and compact control corners; Classic remains available as a neutral dark palette.

## Build and validation

Use the repository's existing Windows/MSVC/Qt build instructions as the starting point. Replace machine-specific dependency paths with your local SDK/runtime locations. The inherited pipeline has extensive hardware-specific tests, but the Klystral rebrand patch itself has not been compiled or exercised on Windows in the patch-preparation environment.

After applying, run:

```powershell
python scripts/klystral-rebrand-check.py
cmake -S . -B out/build/klystral -D KLYSTRAL_RELEASE_REPOSITORY= -D KLYSTRAL_UPDATE_PUBLIC_KEY=
cmake --build out/build/klystral --target veyra_qml_ui --config Release
```

The launcher/installer packaging path requires a complete audited GPU stage and Inno Setup. Do not publish a portable package until both per-GPU stages, manifests, licence files and runtime redistributables have been audited. The updater cannot check for releases until a repository and Klystral signing key are configured.
''')

    print("Applied Klystral branding and fork-isolation changes.")
    print("Next: run scripts/klystral-rebrand-check.py and build on Windows/MSVC/Qt.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

