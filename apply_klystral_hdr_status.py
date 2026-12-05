#!/usr/bin/env python3
"""Expose the playback display's live Windows HDR state and recovery actions."""
from __future__ import annotations

import argparse
from pathlib import Path


HDR_OUTPUT_ROW = (
    '                        VRow {\n'
    '                            label: qsTr("HDR 输出格式")\n'
    '                            hint: qsTr("HDR10 默认；补帧固定 HDR10，需要 Windows HDR 开启")\n'
    '                            VSeg { options: [{id:"0",label:"HDR10"},{id:"1",label:qsTr("scRGB 浮点")}]; current: String(veyra.hdrOutputMode); onPicked: id => veyra.hdrOutputMode = Number(id) }\n'
    '                        }'
)

HDR_STATUS_ROW = (
    '                        VRow {\n'
    '                            objectName: "settings-windows-hdr-status"\n'
    '                            label: qsTr("Windows HDR 状态")\n'
    '                            hint: !veyra.hdrDisplayInfo.hdrStatusKnown\n'
    '                                ? qsTr("正在检测当前播放显示器的 Windows HDR 状态…")\n'
    '                                : veyra.hdrDisplayInfo.hdrActive\n'
    '                                    ? qsTr("已启用：HDR 视频与帧生成可以使用 HDR 输出。")\n'
    '                                    : qsTr("已关闭：HDR 视频会映射为 SDR。请在 Windows 设置 → 系统 → 显示中启用“使用 HDR”。")\n'
    '                            value: !veyra.hdrDisplayInfo.hdrStatusKnown ? qsTr("检测中")\n'
    '                                : veyra.hdrDisplayInfo.hdrActive ? qsTr("已启用") : qsTr("已关闭")\n'
    '                            RowLayout {\n'
    '                                spacing: 6\n'
    '                                VButton { text: qsTr("刷新状态"); onClicked: veyra.recheckDisplay() }\n'
    '                                VButton { text: qsTr("打开 Windows 显示设置"); onClicked: Qt.openUrlExternally("ms-settings:display") }\n'
    '                            }\n'
    '                        }'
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
