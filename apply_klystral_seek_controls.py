#!/usr/bin/env python3
"""Add configurable keyboard seek steps to the Klystral portable source patch."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


TRANSLATIONS = [
    {
        "zh": "\u952E\u76D8\u8DF3\u8F6C\u6B65\u957F",
        "src": "qml/Veyra/SettingsPage.qml",
        "zh-TW": "\u9375\u76E4\u8DF3\u8F49\u9593\u9694",
        "en": "Keyboard seek step",
        "ja": "キーボードシーク\u9593\u9694",
        "ko": "키보드 탐색 간격",
        "es": "Intervalo de salto del teclado",
        "fr": "Intervalle de saut au clavier",
        "de": "Sprungintervall per Tastatur",
        "pt-BR": "Intervalo de avanço pelo teclado",
        "ru": "Шаг перемотки с клавиатуры",
    },
    {
        "zh": "\u65B9\u5411\u952E\u6309\u6240\u9009\u65F6\u957F\u8DF3\u8F6C；Shift+\u65B9\u5411\u952E\u56FA\u5B9A\u8DF3\u8F6C 30 \u79D2。",
        "src": "qml/Veyra/SettingsPage.qml",
        "zh-TW": "\u65B9\u5411\u9375\u4F9D\u6240\u9078\u6642\u9593\u8DF3\u8F49；Shift+\u65B9\u5411\u9375\u56FA\u5B9A\u8DF3\u8F49 30 \u79D2。",
        "en": "Arrow keys use the selected interval; Shift+Arrow always skips 30 seconds.",
        "ja": "\u77E2\u5370キーは\u9078\u629Eした\u9593\u9694で\u79FB\u52D5します。Shift+\u77E2\u5370キーは\u5E38に30\u79D2\u79FB\u52D5します。",
        "ko": "화살표 키는 선택한 간격만큼 이동하고, Shift+화살표 키는 항상 30초 이동합니다.",
        "es": "Las flechas usan el intervalo elegido; Mayús+flecha salta siempre 30 segundos.",
        "fr": "Les flèches utilisent l’intervalle choisi ; Maj+flèche avance toujours de 30 secondes.",
        "de": "Pfeiltasten verwenden das gewählte Intervall; Umschalt+Pfeil springt immer 30 Sekunden.",
        "pt-BR": "As setas usam o intervalo escolhido; Shift+seta avança sempre 30 segundos.",
        "ru": "Стрелки используют выбранный интервал; Shift+стрелка всегда перематывает на 30 секунд.",
    },
    {
        "zh": "%1 \u79D2",
        "src": "qml/Veyra/SettingsPage.qml",
        "zh-TW": "%1 \u79D2",
        "en": "%1 sec",
        "ja": "%1 \u79D2",
        "ko": "%1초",
        "es": "%1 s",
        "fr": "%1 s",
        "de": "%1 s",
        "pt-BR": "%1 s",
        "ru": "%1 с",
    },
]


SEEK_ROW = '''                    VGroup {
                        // KLYSTRAL_SEEK_CONTROLS_UI
                        VRow {
                            objectName: "set-seek-step"
                            label: qsTr("\u952E\u76D8\u8DF3\u8F6C\u6B65\u957F")
                            hint: qsTr("\u65B9\u5411\u952E\u6309\u6240\u9009\u65F6\u957F\u8DF3\u8F6C；Shift+\u65B9\u5411\u952E\u56FA\u5B9A\u8DF3\u8F6C 30 \u79D2。")
                            VSelect {
                                objectName: "set-seek-step-select"
                                options: [5, 10, 15, 30].map(seconds => ({ id: String(seconds), label: qsTr("%1 \u79D2").arg(seconds) }))
                                value: (options.find(option => option.id === String(veyra.preferences.seekStepSeconds || 5)) || options[0]).label
                                onPicked: id => veyra.setPreference("seekStepSeconds", Number(id))
                            }
                        }
                        VRow {
                            label: qsTr("\u89E3\u7801")'''


def read(root: Path, relative: str) -> str:
    return (root / relative).read_text(encoding="utf-8")


def write(root: Path, relative: str, content: str) -> None:
    (root / relative).write_text(content, encoding="utf-8", newline="\n")


def patch_once(root: Path, relative: str, old: str, new: str, marker: str) -> None:
    content = read(root, relative)
    if marker in content:
        return
    if content.count(old) != 1:
        raise RuntimeError(f"{relative} did not match the expected pinned upstream source: {marker}")
    write(root, relative, content.replace(old, new, 1))


def upsert_catalog(root: Path) -> None:
    path = root / "i18n/catalog.json"
    catalog = json.loads(read(root, "i18n/catalog.json"))
    entries = catalog.get("entries")
    if not isinstance(entries, list):
        raise RuntimeError("i18n/catalog.json has no entries array")
    for expected in TRANSLATIONS:
        matches = [entry for entry in entries if entry.get("zh") == expected["zh"]]
        if not matches:
            entries.append(expected.copy())
        elif len(matches) == 1:
            matches[0].update(expected)
        else:
            raise RuntimeError(f"Duplicate catalog key: {expected['zh']}")
    path.write_text(json.dumps(catalog, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def apply(root: Path) -> None:
    patch_once(
        root,
        "src/ui/bridge/Preferences.cpp",
        '{"networkTimeshift", {0, 600}},',
        '{"networkTimeshift", {0, 600}}, {"seekStepSeconds", {5, 30}}, // KLYSTRAL_SEEK_CONTROLS_RANGE',
        "KLYSTRAL_SEEK_CONTROLS_RANGE",
    )
    patch_once(
        root,
        "src/ui/bridge/Preferences.cpp",
        'if (key == QLatin1String("liveSubtitleSize") && n != 0 && n < 16) return false;',
        'if (key == QLatin1String("liveSubtitleSize") && n != 0 && n < 16) return false;\n'
        '        if (key == QLatin1String("seekStepSeconds") && n != 5 && n != 10 && n != 15 && n != 30) return false; // KLYSTRAL_SEEK_CONTROLS_VALUES',
        "KLYSTRAL_SEEK_CONTROLS_VALUES",
    )
    patch_once(
        root,
        "qml/Veyra/Main.qml",
        '    Shortcut { sequence: veyra.shortcuts.seekBack || ""; enabled: !screenCrop.editing && dialogs.dialog === "" && !root.capturingShortcut; onActivated: veyra.seekBy(-5) }\n'
        '    Shortcut { sequence: veyra.shortcuts.seekForward || ""; enabled: !screenCrop.editing && dialogs.dialog === "" && !root.capturingShortcut; onActivated: veyra.seekBy(5) }',
        '// Configurable arrow-key interval; Shift keeps a consistent 30 s jump. // KLYSTRAL_SEEK_CONTROLS_KEYS\n'
        '    Shortcut { sequence: veyra.shortcuts.seekBack || ""; enabled: !screenCrop.editing && dialogs.dialog === "" && !root.capturingShortcut; onActivated: veyra.seekBy(-Number(veyra.preferences.seekStepSeconds || 5)) }\n'
        '    Shortcut { sequence: veyra.shortcuts.seekForward || ""; enabled: !screenCrop.editing && dialogs.dialog === "" && !root.capturingShortcut; onActivated: veyra.seekBy(Number(veyra.preferences.seekStepSeconds || 5)) }\n'
        '    Shortcut { sequence: "Shift+Left"; enabled: !screenCrop.editing && dialogs.dialog === "" && !root.capturingShortcut && (veyra.shortcuts.seekBack || "") !== "Shift+Left"; onActivated: veyra.seekBy(-30) }\n'
        '    Shortcut { sequence: "Shift+Right"; enabled: !screenCrop.editing && dialogs.dialog === "" && !root.capturingShortcut && (veyra.shortcuts.seekForward || "") !== "Shift+Right"; onActivated: veyra.seekBy(30) }',
        "KLYSTRAL_SEEK_CONTROLS_KEYS",
    )
    patch_once(
        root,
        "qml/Veyra/SettingsPage.qml",
        '                    VGroup {\n                        VRow {\n                            label: qsTr("\u89E3\u7801")',
        SEEK_ROW,
        "KLYSTRAL_SEEK_CONTROLS_UI",
    )
    upsert_catalog(root)


def verify(root: Path) -> bool:
    preferences = read(root, "src/ui/bridge/Preferences.cpp")
    main_qml = read(root, "qml/Veyra/Main.qml")
    settings_qml = read(root, "qml/Veyra/SettingsPage.qml")
    catalog = json.loads(read(root, "i18n/catalog.json"))
    entries = {entry.get("zh"): entry for entry in catalog.get("entries", [])}
    checks = {
        "seek step accepts only supported values":
            '"seekStepSeconds", {5, 30}' in preferences and
            'n != 5 && n != 10 && n != 15 && n != 30' in preferences,
        "left/right use the selected interval and Shift jumps 30 seconds":
            "KLYSTRAL_SEEK_CONTROLS_KEYS" in main_qml and
            'veyra.seekBy(-Number(veyra.preferences.seekStepSeconds || 5))' in main_qml and
            'sequence: "Shift+Left"' in main_qml and 'veyra.seekBy(-30)' in main_qml and
            'sequence: "Shift+Right"' in main_qml and 'veyra.seekBy(30)' in main_qml,
        "playback settings exposes the interval selector":
            "KLYSTRAL_SEEK_CONTROLS_UI" in settings_qml and
            "set-seek-step-select" in settings_qml and
            'veyra.setPreference("seekStepSeconds", Number(id))' in settings_qml,
        "all seek control strings have English translations": all(
            item["zh"] in entries and bool(entries[item["zh"]].get("en"))
            for item in TRANSLATIONS
        ),
    }
    for label, okay in checks.items():
        print(("PASS" if okay else "FAIL") + "  " + label)
    return all(checks.values())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()
    if not root.is_dir():
        parser.error("--root must point to a source tree")
    if args.apply:
        apply(root)
    return 0 if verify(root) else 2


if __name__ == "__main__":
    raise SystemExit(main())
