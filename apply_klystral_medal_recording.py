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
        "old": "\u754C\u9762\u7ED8\u5236、OBS、\u76D1\u63A7\u8F6F\u4EF6\u517C\u5BB9\u9700\u91CD\u542F；HDR \u8865\u5E27\u517C\u5BB9\u53EF\u5728\u64AD\u653E\u4E2D\u5207\u6362。",
        "new": "\u754C\u9762\u7ED8\u5236、\u6E38\u620F\u91C7\u96C6\u4E0E\u76D1\u63A7\u8F6F\u4EF6\u517C\u5BB9\u9700\u91CD\u542F；HDR \u8865\u5E27\u517C\u5BB9\u53EF\u5728\u64AD\u653E\u4E2D\u5207\u6362。",
        "locales": {
            "zh-TW": "\u4ECB\u9762\u7E6A\u88FD、\u904A\u6232\u64F7\u53D6\u8207\u76E3\u63A7\u8EDF\u9AD4\u76F8\u5BB9\u9700\u91CD\u65B0\u555F\u52D5；HDR \u88DC\u5E40\u76F8\u5BB9\u53EF\u5728\u64AD\u653E\u6642\u5207\u63DB。",
            "en": "Interface rendering, game-capture and monitoring compatibility require a restart; HDR frame-generation compatibility can be changed during playback.",
            "ja": "インターフェース\u63CF\u753B、ゲームキャプチャ、\u76E3\u8996ソフトの\u4E92\u63DB\u8A2D\u5B9Aは\u518D\u8D77\u52D5が\u5FC5\u8981です。HDR フレーム\u751F\u6210の\u4E92\u63DB\u8A2D\u5B9Aは\u518D\u751F\u4E2Dに\u5909\u66F4できます。",
            "ko": "인터페이스 렌더링, 게임 캡처 및 모니터링 호환성은 다시 시작해야 적용됩니다. HDR 프레임 생성 호환성은 재생 중 변경할 수 있습니다.",
            "es": "La compatibilidad de la interfaz, la captura de juegos y el monitoreo requiere reiniciar. La compatibilidad de generación de fotogramas HDR se puede cambiar durante la reproducción.",
            "fr": "La compatibilité du rendu de l’interface, de la capture de jeu et de la surveillance nécessite un redémarrage. La compatibilité de génération d’images HDR peut être modifiée pendant la lecture.",
            "de": "Die Kompatibilität für Benutzeroberfläche, Spielaufnahme und Überwachungssoftware erfordert einen Neustart. Die HDR-Frame-Generierungskompatibilität lässt sich während der Wiedergabe ändern.",
            "pt-BR": "A compatibilidade da interface, da captura de jogos e do monitoramento exige reinicialização. A compatibilidade da geração de quadros HDR pode ser alterada durante a reprodução.",
            "ru": "Для совместимости интерфейса, захвата игры и программ мониторинга требуется перезапуск. Совместимость генерации кадров HDR можно менять во время воспроизведения.",
        },
    },
    {
        "old": "\u76F4\u64AD / OBS \u517C\u5BB9\u751F\u6548\u65F6，\u754C\u9762\u59CB\u7EC8\u8F6F\u4EF6\u7ED8\u5236",
        "new": "\u76F4\u64AD / OBS \u517C\u5BB9\u751F\u6548\u65F6，\u754C\u9762\u59CB\u7EC8\u4EE5\u8F6F\u4EF6\u7ED8\u5236",
        "locales": {
            "zh-TW": "\u904A\u6232\u64F7\u53D6\u76F8\u5BB9\u958B\u555F\u6642，\u4ECB\u9762\u4E00\u5F8B\u4EE5\u8EDF\u9AD4\u7E6A\u88FD",
            "en": "With Live / OBS compatibility active, the interface is always rendered in software.",
            "ja": "ゲームキャプチャ\u4E92\u63DBを\u6709\u52B9にすると、インターフェースは\u5E38にソフトウェアで\u63CF\u753Bされます。",
            "ko": "게임 캡처 호환성을 켜면 인터페이스가 항상 소프트웨어로 렌더링됩니다.",
            "es": "Con la compatibilidad de captura de juegos activada, la interfaz siempre se renderiza por software.",
            "fr": "Lorsque la compatibilité de capture de jeu est activée, l’interface est toujours rendue par logiciel.",
            "de": "Bei aktivierter Spielaufnahme-Kompatibilität wird die Benutzeroberfläche immer per Software gerendert.",
            "pt-BR": "Com a compatibilidade de captura de jogos ativada, a interface é sempre renderizada por software.",
            "ru": "При включенной совместимости с захватом игры интерфейс всегда отрисовывается программно.",
        },
    },
    {
        "old": "\u76F4\u64AD / OBS \u517C\u5BB9\u5DF2\u8BA9\u754C\u9762\u8F6F\u4EF6\u7ED8\u5236，\u5C0F\u98DE\u673A OSD \u53EA\u663E\u793A\u5728\u89C6\u9891\u4E0A",
        "new": "\u76F4\u64AD / OBS \u517C\u5BB9\u5DF2\u8BA9\u754C\u9762\u4EE5\u8F6F\u4EF6\u7ED8\u5236，\u5C0F\u98DE\u673A OSD \u53EA\u663E\u793A\u5728\u89C6\u9891\u4E0A",
        "locales": {
            "zh-TW": "\u904A\u6232\u64F7\u53D6\u76F8\u5BB9\u5DF2\u8B93\u4ECB\u9762\u4EE5\u8EDF\u9AD4\u7E6A\u88FD，\u5C0F\u98DB\u6A5F OSD \u53EA\u986F\u793A\u5728\u5F71\u7247\u4E0A",
            "en": "Live / OBS compatibility renders the interface in software, so the RTSS OSD appears only on the video.",
            "ja": "ゲームキャプチャ\u4E92\u63DBではインターフェースをソフトウェア\u63CF\u753Bするため、RTSS の OSD は\u6620\u50CFのみに\u8868\u793Aされます。",
            "ko": "게임 캡처 호환성은 인터페이스를 소프트웨어로 렌더링하므로 RTSS OSD가 영상에만 표시됩니다.",
            "es": "La compatibilidad de captura de juegos renderiza la interfaz por software, por lo que el OSD de RTSS solo aparece en el vídeo.",
            "fr": "La compatibilité de capture de jeu rend l’interface par logiciel, l’OSD RTSS apparaît donc uniquement sur la vidéo.",
            "de": "Die Spielaufnahme-Kompatibilität rendert die Benutzeroberfläche per Software, sodass das RTSS-OSD nur im Video erscheint.",
            "pt-BR": "A compatibilidade de captura de jogos renderiza a interface por software, então o OSD do RTSS aparece apenas no vídeo.",
            "ru": "Режим совместимости захвата игры отображает интерфейс программно, поэтому OSD RTSS виден только на видео.",
        },
    },
    {
        "old": "\u76F4\u64AD / OBS \u517C\u5BB9",
        "new": "\u76F4\u64AD / OBS / Medal \u517C\u5BB9",
        "locales": {
            "zh-TW": "OBS / Medal \u904A\u6232\u64F7\u53D6\u76F8\u5BB9",
            "en": "Live / game capture compatibility (OBS / Medal)",
            "ja": "OBS / Medal ゲームキャプチャ\u4E92\u63DB",
            "ko": "OBS / Medal 게임 캡처 호환성",
            "es": "Compatibilidad de captura de juegos (OBS / Medal)",
            "fr": "Compatibilité de capture de jeu (OBS / Medal)",
            "de": "Spielaufnahme-Kompatibilität (OBS / Medal)",
            "pt-BR": "Compatibilidade de captura de jogos (OBS / Medal)",
            "ru": "Совместимость захвата игры (OBS / Medal)",
        },
    },
    {
        "old": "\u8F6F\u4EF6\u7ED8\u5236：\u517C\u5BB9\u6027\u6700\u597D，\u4E0D\u5360\u663E\u5B58，\u4E0D\u548C\u89C6\u9891\u62A2 GPU；\u90E8\u5206\u9634\u5F71\u4E0E\u6A21\u7CCA\u7B80\u5316",
        "new": "\u8F6F\u4EF6\u7ED8\u5236：\u517C\u5BB9\u6027\u6700\u597D，\u4E0D\u5360\u663E\u5B58，\u4E0D\u548C\u89C6\u9891\u62A2 GPU；\u90E8\u5206\u9634\u5F71\u4E0E\u6A21\u7CCA\u7B80\u5316。Medal / OBS \u65E0\u6CD5\u91C7\u96C6\u65F6\u53EF\u5C1D\u8BD5\u6B64\u6A21\u5F0F。",
        "locales": {
            "zh-TW": "Medal \u6216 OBS \u7121\u6CD5\u64F7\u53D6\u5F71\u7247\u6642\u555F\u7528；\u4ECB\u9762\u4EE5\u8EDF\u9AD4\u7E6A\u88FD，\u90E8\u5206\u9670\u5F71\u8207\u6A21\u7CCA\u6548\u679C\u6703\u7C21\u5316",
            "en": "Software rendering offers the best compatibility, uses no video memory, and avoids competing with video for the GPU. Some shadows and blur are simplified. Try it if Medal or OBS cannot capture the video.",
            "ja": "Medal または OBS で\u6620\u50CFをキャプチャできない\u5834\u5408に\u6709\u52B9にしてください。インターフェースはソフトウェア\u63CF\u753Bになり、\u4E00\u90E8の\u5F71とぼかしが\u7C21\u7565\u5316されます。",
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
        "zh": "Medal \u5F55\u5236\u8BBE\u7F6E",
        "locales": {
            "zh-TW": "Medal \u9304\u88FD\u8A2D\u5B9A",
            "en": "Medal recording setup",
            "ja": "Medal \u9332\u753Bの\u8A2D\u5B9A",
            "ko": "Medal 녹화 설정",
            "es": "Configuración de grabación de Medal",
            "fr": "Configuration de l’enregistrement Medal",
            "de": "Medal-Aufnahmeeinrichtung",
            "pt-BR": "Configuração de gravação do Medal",
            "ru": "Настройка записи в Medal",
        },
    },
    {
        "zh": "\u4FDD\u6301 Klystral \u64AD\u653E\u7A97\u53E3\u6253\u5F00。\u5728 Medal \u7684 Settings > Recorder Settings > Game Detection > Add New Game \u4E2D\u6309\u63D0\u793A\u6DFB\u52A0 Klystral。\u8FDB\u7A0B\u540D\u79F0\u4E3A Klystral.Player.exe。\u82E5 Medal \u65E0\u6CD5\u6302\u63A5\u89C6\u9891，\u8BF7\u5F00\u542F\u4E0A\u65B9\u517C\u5BB9\u9009\u9879\u5E76\u91CD\u542F，\u4E5F\u53EF\u4F7F\u7528 Desktop Capture。",
        "locales": {
            "zh-TW": "\u4FDD\u6301 Klystral \u64AD\u653E\u8996\u7A97\u958B\u555F。\u5728 Medal \u7684 Settings > Recorder Settings > Game Detection > Add New Game \u4E2D\u4F9D\u63D0\u793A\u65B0\u589E Klystral。\u7A0B\u5E8F\u540D\u7A31\u70BA Klystral.Player.exe。\u82E5 Medal \u7121\u6CD5\u639B\u63A5\u5F71\u7247，\u8ACB\u958B\u555F\u4E0A\u65B9\u76F8\u5BB9\u9078\u9805\u4E26\u91CD\u65B0\u555F\u52D5，\u4E5F\u53EF\u4F7F\u7528 Desktop Capture。",
            "en": "Keep the Klystral player window open. In Medal, go to Settings > Recorder Settings > Game Detection > Add New Game and follow the prompts. The player process is Klystral.Player.exe. If Medal cannot hook the video, enable the compatibility option above and restart, or use Desktop Capture.",
            "ja": "Klystral のプレーヤーウィンドウを\u958Bいたままにします。Medal で Settings > Recorder Settings > Game Detection > Add New Game を\u958Bき、\u624B\u9806に\u5F93ってください。プレーヤーのプロセス\u540Dは Klystral.Player.exe です。Medal が\u6620\u50CFをフックできない\u5834\u5408は、\u4E0Aの\u4E92\u63DBオプションを\u6709\u52B9にして\u518D\u8D77\u52D5するか、Desktop Capture を\u4F7F\u7528してください。",
            "ko": "Klystral 플레이어 창을 열어 둡니다. Medal에서 Settings > Recorder Settings > Game Detection > Add New Game으로 이동해 안내를 따르세요. 플레이어 프로세스 이름은 Klystral.Player.exe입니다. Medal이 영상을 후킹하지 못하면 위 호환 옵션을 켜고 다시 시작하거나 Desktop Capture를 사용하세요.",
            "es": "Mantén abierta la ventana del reproductor Klystral. En Medal, ve a Settings > Recorder Settings > Game Detection > Add New Game y sigue las instrucciones. El proceso del reproductor es Klystral.Player.exe. Si Medal no puede enganchar el vídeo, activa la opción de compatibilidad de arriba y reinicia, o usa Desktop Capture.",
            "fr": "Laissez la fenêtre du lecteur Klystral ouverte. Dans Medal, accédez à Settings > Recorder Settings > Game Detection > Add New Game et suivez les instructions. Le processus du lecteur est Klystral.Player.exe. Si Medal ne parvient pas à accrocher la vidéo, activez l’option de compatibilité ci-dessus et redémarrez, ou utilisez Desktop Capture.",
            "de": "Lass das Klystral-Playerfenster geöffnet. Öffne in Medal Settings > Recorder Settings > Game Detection > Add New Game und folge den Anweisungen. Der Playerprozess heißt Klystral.Player.exe. Wenn Medal das Video nicht erfassen kann, aktiviere oben die Kompatibilitätsoption und starte neu oder verwende Desktop Capture.",
            "pt-BR": "Mantenha a janela do player Klystral aberta. No Medal, acesse Settings > Recorder Settings > Game Detection > Add New Game e siga as instruções. O processo do player é Klystral.Player.exe. Se o Medal não conseguir capturar o vídeo, ative a opção de compatibilidade acima e reinicie, ou use Desktop Capture.",
            "ru": "Оставьте окно проигрывателя Klystral открытым. В Medal откройте Settings > Recorder Settings > Game Detection > Add New Game и следуйте инструкциям. Процесс проигрывателя называется Klystral.Player.exe. Если Medal не может захватить видео, включите параметр совместимости выше и перезапустите приложение или используйте Desktop Capture.",
        },
    },
    {
        "zh": "\u6253\u5F00 Medal \u6307\u5357",
        "locales": {
            "zh-TW": "\u958B\u555F Medal \u6307\u5357",
            "en": "Open Medal guide",
            "ja": "Medal ガイドを\u958Bく",
            "ko": "Medal 가이드 열기",
            "es": "Abrir la guía de Medal",
            "fr": "Ouvrir le guide Medal",
            "de": "Medal-Anleitung öffnen",
            "pt-BR": "Abrir o guia do Medal",
            "ru": "Открыть руководство Medal",
        },
    },
]

LANGUAGES = {"en"}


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
                            text: qsTr("\u76F4\u64AD\u5EFA\u8BAE\u5F00\u542F Klystral \u865A\u62DF\u6444\u50CF\u673A，\u5728 OBS \u4E2D\u6DFB\u52A0「\u89C6\u9891\u91C7\u96C6\u8BBE\u5907」，\u9009\u62E9 Klystral Virtual Camera。")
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
