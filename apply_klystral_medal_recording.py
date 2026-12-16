#!/usr/bin/env python3
"""Add Medal custom-game setup and shared game-capture compatibility guidance."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


QML = Path("qml/Veyra/SettingsPage.qml")
CATALOG = Path("i18n/catalog.json")
SUPPORT_URL = "https://support.medal.tv/support/solutions/articles/48001159663"

CHANGES = [
    {
        "old": "界面绘制、OBS、监控软件兼容需重启；HDR 补帧兼容可在播放中切换。",
        "new": "界面绘制、游戏采集与监控软件兼容需重启；HDR 补帧兼容可在播放中切换。",
        "locales": {
            "zh-TW": "介面繪製、遊戲擷取與監控軟體相容需重新啟動；HDR 補幀相容可在播放時切換。",
            "en": "Interface rendering, game-capture and monitoring compatibility require a restart; HDR frame-generation compatibility can be changed during playback.",
            "ja": "インターフェース描画、ゲームキャプチャ、監視ソフトの互換設定は再起動が必要です。HDR フレーム生成の互換設定は再生中に変更できます。",
            "ko": "인터페이스 렌더링, 게임 캡처 및 모니터링 호환성은 다시 시작해야 적용됩니다. HDR 프레임 생성 호환성은 재생 중 변경할 수 있습니다.",
            "es": "La compatibilidad de la interfaz, la captura de juegos y el monitoreo requiere reiniciar. La compatibilidad de generación de fotogramas HDR se puede cambiar durante la reproducción.",
            "fr": "La compatibilité du rendu de l’interface, de la capture de jeu et de la surveillance nécessite un redémarrage. La compatibilité de génération d’images HDR peut être modifiée pendant la lecture.",
            "de": "Die Kompatibilität für Benutzeroberfläche, Spielaufnahme und Überwachungssoftware erfordert einen Neustart. Die HDR-Frame-Generierungskompatibilität lässt sich während der Wiedergabe ändern.",
            "pt-BR": "A compatibilidade da interface, da captura de jogos e do monitoramento exige reinicialização. A compatibilidade da geração de quadros HDR pode ser alterada durante a reprodução.",
            "ru": "Для совместимости интерфейса, захвата игры и программ мониторинга требуется перезапуск. Совместимость генерации кадров HDR можно менять во время воспроизведения.",
        },
    },
    {
        "old": "OBS 游戏采集兼容开启时，界面始终软件绘制",
        "new": "游戏采集兼容开启时，界面始终软件绘制",
        "locales": {
            "zh-TW": "遊戲擷取相容開啟時，介面一律以軟體繪製",
            "en": "With game-capture compatibility on, the interface is always rendered in software.",
            "ja": "ゲームキャプチャ互換を有効にすると、インターフェースは常にソフトウェアで描画されます。",
            "ko": "게임 캡처 호환성을 켜면 인터페이스가 항상 소프트웨어로 렌더링됩니다.",
            "es": "Con la compatibilidad de captura de juegos activada, la interfaz siempre se renderiza por software.",
            "fr": "Lorsque la compatibilité de capture de jeu est activée, l’interface est toujours rendue par logiciel.",
            "de": "Bei aktivierter Spielaufnahme-Kompatibilität wird die Benutzeroberfläche immer per Software gerendert.",
            "pt-BR": "Com a compatibilidade de captura de jogos ativada, a interface é sempre renderizada por software.",
            "ru": "При включенной совместимости с захватом игры интерфейс всегда отрисовывается программно.",
        },
    },
    {
        "old": "OBS 游戏采集兼容已让界面软件绘制，小飞机 OSD 只显示在视频上",
        "new": "游戏采集兼容已让界面软件绘制，小飞机 OSD 只显示在视频上",
        "locales": {
            "zh-TW": "遊戲擷取相容已讓介面以軟體繪製，小飛機 OSD 只顯示在影片上",
            "en": "Game-capture compatibility renders the interface in software, so the RTSS OSD appears only on the video.",
            "ja": "ゲームキャプチャ互換ではインターフェースをソフトウェア描画するため、RTSS の OSD は映像のみに表示されます。",
            "ko": "게임 캡처 호환성은 인터페이스를 소프트웨어로 렌더링하므로 RTSS OSD가 영상에만 표시됩니다.",
            "es": "La compatibilidad de captura de juegos renderiza la interfaz por software, por lo que el OSD de RTSS solo aparece en el vídeo.",
            "fr": "La compatibilité de capture de jeu rend l’interface par logiciel, l’OSD RTSS apparaît donc uniquement sur la vidéo.",
            "de": "Die Spielaufnahme-Kompatibilität rendert die Benutzeroberfläche per Software, sodass das RTSS-OSD nur im Video erscheint.",
            "pt-BR": "A compatibilidade de captura de jogos renderiza a interface por software, então o OSD do RTSS aparece apenas no vídeo.",
            "ru": "Режим совместимости захвата игры отображает интерфейс программно, поэтому OSD RTSS виден только на видео.",
        },
    },
    {
        "old": "OBS 游戏采集兼容",
        "new": "OBS / Medal 游戏采集兼容",
        "locales": {
            "zh-TW": "OBS / Medal 遊戲擷取相容",
            "en": "Game capture compatibility (OBS / Medal)",
            "ja": "OBS / Medal ゲームキャプチャ互換",
            "ko": "OBS / Medal 게임 캡처 호환성",
            "es": "Compatibilidad de captura de juegos (OBS / Medal)",
            "fr": "Compatibilité de capture de jeu (OBS / Medal)",
            "de": "Spielaufnahme-Kompatibilität (OBS / Medal)",
            "pt-BR": "Compatibilidade de captura de jogos (OBS / Medal)",
            "ru": "Совместимость захвата игры (OBS / Medal)",
        },
    },
    {
        "old": "仅采集视频；界面软件绘制，部分阴影与模糊简化",
        "new": "Medal 或 OBS 无法采集视频时启用；界面软件绘制，部分阴影与模糊简化",
        "locales": {
            "zh-TW": "Medal 或 OBS 無法擷取影片時啟用；介面以軟體繪製，部分陰影與模糊效果會簡化",
            "en": "Enable this if Medal or OBS cannot capture the video. The interface uses software rendering, with some shadows and blur simplified.",
            "ja": "Medal または OBS で映像をキャプチャできない場合に有効にしてください。インターフェースはソフトウェア描画になり、一部の影とぼかしが簡略化されます。",
            "ko": "Medal 또는 OBS가 영상을 캡처하지 못할 때 켜세요. 인터페이스는 소프트웨어로 렌더링되며 일부 그림자와 흐림 효과가 단순화됩니다.",
            "es": "Actívalo si Medal u OBS no pueden capturar el vídeo. La interfaz usa renderizado por software y simplifica algunas sombras y desenfoques.",
            "fr": "Activez cette option si Medal ou OBS ne capture pas la vidéo. L’interface est rendue par logiciel et certaines ombres et flous sont simplifiés.",
            "de": "Aktiviere diese Option, wenn Medal oder OBS das Video nicht aufnehmen kann. Die Benutzeroberfläche wird per Software gerendert, einige Schatten und Unschärfen werden vereinfacht.",
            "pt-BR": "Ative se o Medal ou o OBS não conseguir capturar o vídeo. A interface usa renderização por software, com algumas sombras e desfoques simplificados.",
            "ru": "Включите, если Medal или OBS не захватывает видео. Интерфейс будет отрисовываться программно, некоторые тени и эффекты размытия будут упрощены.",
        },
    },
]

NEW_ENTRIES = [
    {
        "zh": "Medal 录制设置",
        "locales": {
            "zh-TW": "Medal 錄製設定",
            "en": "Medal recording setup",
            "ja": "Medal 録画の設定",
            "ko": "Medal 녹화 설정",
            "es": "Configuración de grabación de Medal",
            "fr": "Configuration de l’enregistrement Medal",
            "de": "Medal-Aufnahmeeinrichtung",
            "pt-BR": "Configuração de gravação do Medal",
            "ru": "Настройка записи в Medal",
        },
    },
    {
        "zh": "保持 Klystral 播放窗口打开。在 Medal 的 Settings > Recorder Settings > Game Detection > Add New Game 中按提示添加 Klystral。进程名称为 Klystral.Player.exe。若 Medal 无法挂接视频，请开启上方兼容选项并重启，也可使用 Desktop Capture。",
        "locales": {
            "zh-TW": "保持 Klystral 播放視窗開啟。在 Medal 的 Settings > Recorder Settings > Game Detection > Add New Game 中依提示新增 Klystral。程序名稱為 Klystral.Player.exe。若 Medal 無法掛接影片，請開啟上方相容選項並重新啟動，也可使用 Desktop Capture。",
            "en": "Keep the Klystral player window open. In Medal, go to Settings > Recorder Settings > Game Detection > Add New Game and follow the prompts. The player process is Klystral.Player.exe. If Medal cannot hook the video, enable the compatibility option above and restart, or use Desktop Capture.",
            "ja": "Klystral のプレーヤーウィンドウを開いたままにします。Medal で Settings > Recorder Settings > Game Detection > Add New Game を開き、手順に従ってください。プレーヤーのプロセス名は Klystral.Player.exe です。Medal が映像をフックできない場合は、上の互換オプションを有効にして再起動するか、Desktop Capture を使用してください。",
            "ko": "Klystral 플레이어 창을 열어 둡니다. Medal에서 Settings > Recorder Settings > Game Detection > Add New Game으로 이동해 안내를 따르세요. 플레이어 프로세스 이름은 Klystral.Player.exe입니다. Medal이 영상을 후킹하지 못하면 위 호환 옵션을 켜고 다시 시작하거나 Desktop Capture를 사용하세요.",
            "es": "Mantén abierta la ventana del reproductor Klystral. En Medal, ve a Settings > Recorder Settings > Game Detection > Add New Game y sigue las instrucciones. El proceso del reproductor es Klystral.Player.exe. Si Medal no puede enganchar el vídeo, activa la opción de compatibilidad de arriba y reinicia, o usa Desktop Capture.",
            "fr": "Laissez la fenêtre du lecteur Klystral ouverte. Dans Medal, accédez à Settings > Recorder Settings > Game Detection > Add New Game et suivez les instructions. Le processus du lecteur est Klystral.Player.exe. Si Medal ne parvient pas à accrocher la vidéo, activez l’option de compatibilité ci-dessus et redémarrez, ou utilisez Desktop Capture.",
            "de": "Lass das Klystral-Playerfenster geöffnet. Öffne in Medal Settings > Recorder Settings > Game Detection > Add New Game und folge den Anweisungen. Der Playerprozess heißt Klystral.Player.exe. Wenn Medal das Video nicht erfassen kann, aktiviere oben die Kompatibilitätsoption und starte neu oder verwende Desktop Capture.",
            "pt-BR": "Mantenha a janela do player Klystral aberta. No Medal, acesse Settings > Recorder Settings > Game Detection > Add New Game e siga as instruções. O processo do player é Klystral.Player.exe. Se o Medal não conseguir capturar o vídeo, ative a opção de compatibilidade acima e reinicie, ou use Desktop Capture.",
            "ru": "Оставьте окно проигрывателя Klystral открытым. В Medal откройте Settings > Recorder Settings > Game Detection > Add New Game и следуйте инструкциям. Процесс проигрывателя называется Klystral.Player.exe. Если Medal не может захватить видео, включите параметр совместимости выше и перезапустите приложение или используйте Desktop Capture.",
        },
    },
    {
        "zh": "打开 Medal 指南",
        "locales": {
            "zh-TW": "開啟 Medal 指南",
            "en": "Open Medal guide",
            "ja": "Medal ガイドを開く",
            "ko": "Medal 가이드 열기",
            "es": "Abrir la guía de Medal",
            "fr": "Ouvrir le guide Medal",
            "de": "Medal-Anleitung öffnen",
            "pt-BR": "Abrir o guia do Medal",
            "ru": "Открыть руководство Medal",
        },
    },
]

LANGUAGES = {"zh-TW", "en", "ja", "ko", "es", "fr", "de", "pt-BR", "ru"}


def read(root: Path, path: Path) -> str:
    return (root / path).read_text(encoding="utf-8")


def replace_once(value: str, old: str, new: str, label: str) -> str:
    old_count = value.count(old)
    new_count = value.count(new)
    if old_count == 1 and new_count == 0:
        return value.replace(old, new, 1)
    if old_count == 0 and new_count == 1:
        return value
    raise RuntimeError(f"{label}: expected one old or one new occurrence, found old={old_count}, new={new_count}")


def update_qml(root: Path) -> None:
    path = root / QML
    qml = read(root, QML)
    for change in CHANGES:
        old = f'qsTr("{change["old"]}")'
        new = f'qsTr("{change["new"]}")'
        qml = replace_once(qml, old, new, change["old"])

    anchor = '''                        DialogNote {
                            text: qsTr("直播建议开启 Klystral 虚拟摄像机，在 OBS 中添加「视频采集设备」，选择 Klystral Virtual Camera。")
                        }
'''
    row = f'''                        VRow {{
                            objectName: "medal-recording-help"
                            label: qsTr("{NEW_ENTRIES[0]["zh"]}")
                            hint: qsTr("{NEW_ENTRIES[1]["zh"]}")
                            VButton {{
                                objectName: "open-medal-recording-guide"
                                text: qsTr("{NEW_ENTRIES[2]["zh"]}")
                                onClicked: Qt.openUrlExternally("{SUPPORT_URL}")
                            }}
                        }}
'''
    qml = replace_once(qml, anchor, row + anchor, "Medal setup row")
    path.write_text(qml, encoding="utf-8", newline="\n")


def update_catalog(root: Path) -> None:
    path = root / CATALOG
    catalog = json.loads(read(root, CATALOG))
    entries = catalog.get("entries")
    if not isinstance(entries, list):
        raise RuntimeError("i18n/catalog.json has no entries array")

    for change in CHANGES:
        matches = [row for row in entries if row.get("zh") in {change["old"], change["new"]}
                   and row.get("src") == "qml/SettingsPage.qml"]
        if len(matches) != 1:
            raise RuntimeError(f"Expected one catalog entry for {change['old']!r}, found {len(matches)}")
        row = matches[0]
        row["zh"] = change["new"]
        for locale, text in change["locales"].items():
            row[locale] = text

    for item in NEW_ENTRIES:
        matches = [row for row in entries if row.get("zh") == item["zh"] and row.get("src") == "qml/SettingsPage.qml"]
        if len(matches) > 1:
            raise RuntimeError(f"Duplicate catalog key: {item['zh']}")
        row = matches[0] if matches else {"zh": item["zh"], "src": "qml/SettingsPage.qml"}
        row["zh"] = item["zh"]
        row["src"] = "qml/SettingsPage.qml"
        for locale, text in item["locales"].items():
            row[locale] = text
        if not matches:
            entries.append(row)

    path.write_text(json.dumps(catalog, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def verify(root: Path) -> bool:
    okay = True
    qml = read(root, QML)
    for item in [*CHANGES, *NEW_ENTRIES]:
        source = item["new"] if "old" in item else item["zh"]
        present = f'qsTr("{source}")' in qml
        # Keep CI logs safe on Windows runners using legacy console code pages.
        display_source = source.encode("unicode_escape").decode("ascii")
        print(("PASS" if present else "FAIL") + f"  QML contains {display_source}")
        okay = okay and present
    link_present = SUPPORT_URL in qml and 'objectName: "medal-recording-help"' in qml
    print(("PASS" if link_present else "FAIL") + "  Medal guide link and settings row are present")
    okay = okay and link_present

    catalog = json.loads(read(root, CATALOG))
    entries = catalog.get("entries", [])
    for item in [*CHANGES, *NEW_ENTRIES]:
        source = item["new"] if "old" in item else item["zh"]
        rows = [row for row in entries if row.get("zh") == source and row.get("src") == "qml/SettingsPage.qml"]
        passed = len(rows) == 1 and LANGUAGES.issubset(rows[0])
        if passed and "locales" in item:
            passed = all(rows[0].get(locale) == text for locale, text in item["locales"].items())
        display_source = source.encode("unicode_escape").decode("ascii")
        print(("PASS" if passed else "FAIL") + f"  translations exist for {display_source}")
        okay = okay and passed
    return okay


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
        update_qml(root)
        update_catalog(root)
    return 0 if verify(root) else 2


if __name__ == "__main__":
    raise SystemExit(main())
