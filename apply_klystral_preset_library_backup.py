#!/usr/bin/env python3
"""Add privacy-safe portable settings backup and custom preset library merge."""
from __future__ import annotations


def _decode_klystral_cjk_anchor(value: str) -> str:
    marker = "\\KLYSTRALCJK"
    while marker in value:
        start = value.index(marker)
        code_start = start + len(marker)
        code = value[code_start:code_start + 4]
        if len(code) != 4 or any(ch not in "0123456789ABCDEF" for ch in code):
            raise ValueError("invalid escaped upstream patch token")
        value = value[:start] + chr(int(code, 16)) + value[code_start + 4:]
    return value

import argparse
import json
from pathlib import Path


TRANSLATIONS = [
    {
        "zh": "\u5907\u4EFD\u6216\u5408\u5E76\u6240\u6709\u81EA\u5B9A\u4E49\u9884\u8BBE。\u6587\u4EF6\u53EA\u5305\u542B\u9884\u8BBE\u8BBE\u7F6E，\u4E0D\u5305\u542B\u5A92\u4F53\u6216\u8FD0\u884C\u7EC4\u4EF6。",
        "src": "qml/Veyra/ManagePresetsDialog.qml",
        "zh-TW": "\u5099\u4EFD\u6216\u5408\u4F75\u6240\u6709\u81EA\u8A02\u9810\u8A2D。\u6A94\u6848\u53EA\u5305\u542B\u9810\u8A2D\u8A2D\u5B9A，\u4E0D\u5305\u542B\u5A92\u9AD4\u6216\u57F7\u884C\u5143\u4EF6。",
        "en": "Back up or merge all custom presets. Files contain preset settings only, not media or runtime components.",
        "ja": "すべてのカスタムプリセットをバックアップまたは\u7D71\u5408します。ファイルにはプリセット\u8A2D\u5B9Aのみが\u542Bまれ、メディアやランタイムは\u542Bまれません。",
        "ko": "모든 사용자 지정 프리셋을 백업하거나 병합합니다. 파일에는 프리셋 설정만 포함되며 미디어나 런타임 구성 요소는 포함되지 않습니다.",
        "es": "Haz una copia o combina todos los ajustes personalizados. Los archivos solo incluyen ajustes, no medios ni componentes de ejecución.",
        "fr": "Sauvegardez ou fusionnez tous les préréglages personnalisés. Les fichiers ne contiennent que les réglages, sans média ni composant d’exécution.",
        "de": "Sichere oder führe alle benutzerdefinierten Voreinstellungen zusammen. Die Dateien enthalten nur Voreinstellungen, keine Medien oder Laufzeitkomponenten.",
        "pt-BR": "Faça backup ou combine todas as predefinições personalizadas. Os arquivos contêm apenas configurações, sem mídia ou componentes de runtime.",
        "ru": "Создайте резервную копию или объедините пользовательские пресеты. Файлы содержат только настройки пресетов, без медиа и компонентов среды выполнения.",
    },
    {
        "zh": "\u5BFC\u51FA\u5168\u90E8",
        "src": "qml/Veyra/ManagePresetsDialog.qml",
        "zh-TW": "\u5168\u90E8\u532F\u51FA", "en": "Export all", "ja": "すべてエクスポート", "ko": "모두 내보내기",
        "es": "Exportar todo", "fr": "Tout exporter", "de": "Alle exportieren", "pt-BR": "Exportar tudo", "ru": "Экспортировать все",
    },
    {
        "zh": "\u5BFC\u5165\u9884\u8BBE\u5E93",
        "src": "qml/Veyra/ManagePresetsDialog.qml",
        "zh-TW": "\u532F\u5165\u9810\u8A2D\u5EAB", "en": "Import library", "ja": "ライブラリをインポート", "ko": "라이브러리 가져오기",
        "es": "Importar biblioteca", "fr": "Importer la bibliothèque", "de": "Bibliothek importieren",
        "pt-BR": "Importar biblioteca", "ru": "Импортировать библиотеку",
    },
    {
        "zh": "\u5BFC\u51FA\u5168\u90E8\u81EA\u5B9A\u4E49\u9884\u8BBE",
        "src": "src/ui/bridge/Preferences.cpp",
        "zh-TW": "\u532F\u51FA\u6240\u6709\u81EA\u8A02\u9810\u8A2D", "en": "Back up all custom presets", "ja": "すべてのカスタムプリセットをバックアップ",
        "ko": "모든 사용자 지정 프리셋 백업", "es": "Respaldar todos los ajustes personalizados",
        "fr": "Sauvegarder tous les préréglages personnalisés", "de": "Alle benutzerdefinierten Voreinstellungen sichern",
        "pt-BR": "Fazer backup de todas as predefinições personalizadas", "ru": "Создать резервную копию пользовательских пресетов",
    },
    {
        "zh": "\u6CA1\u6709\u53EF\u5BFC\u51FA\u7684\u81EA\u5B9A\u4E49\u9884\u8BBE。",
        "src": "src/ui/bridge/Preferences.cpp",
        "zh-TW": "\u6C92\u6709\u53EF\u532F\u51FA\u7684\u81EA\u8A02\u9810\u8A2D。", "en": "There are no custom presets to export.",
        "ja": "エクスポートできるカスタムプリセットがありません。", "ko": "내보낼 사용자 지정 프리셋이 없습니다.",
        "es": "No hay ajustes personalizados para exportar.", "fr": "Aucun préréglage personnalisé à exporter.",
        "de": "Es gibt keine benutzerdefinierten Voreinstellungen zum Exportieren.", "pt-BR": "Não há predefinições personalizadas para exportar.",
        "ru": "Нет пользовательских пресетов для экспорта.",
    },
    {
        "zh": "\u8BFB\u53D6\u9884\u8BBE\u5E93\u5931\u8D25：%1",
        "src": "src/ui/bridge/Preferences.cpp",
        "zh-TW": "\u8B80\u53D6\u9810\u8A2D\u5EAB\u5931\u6557：%1", "en": "Could not read preset library: %1",
        "ja": "プリセットライブラリを\u8AADみ\u8FBCめませんでした: %1", "ko": "프리셋 라이브러리를 읽을 수 없습니다: %1",
        "es": "No se pudo leer la biblioteca de ajustes: %1", "fr": "Impossible de lire la bibliothèque de préréglages : %1",
        "de": "Voreinstellungsbibliothek konnte nicht gelesen werden: %1", "pt-BR": "Não foi possível ler a biblioteca de predefinições: %1",
        "ru": "Не удалось прочитать библиотеку пресетов: %1",
    },
    {
        "zh": "\u6B64\u6587\u4EF6\u5305\u542B %1 \u4E2A\u81EA\u5B9A\u4E49\u9884\u8BBE，\u5176\u4E2D %2 \u4E2A\u540D\u79F0\u4E0E\u73B0\u6709\u9884\u8BBE\u51B2\u7A81。\u5BFC\u5165\u4F1A\u4FDD\u7559\u73B0\u6709\u9884\u8BBE，\u5E76\u4E3A\u51B2\u7A81\u540D\u79F0\u6DFB\u52A0\u7F16\u53F7。\u7EE7\u7EED\u5417？",
        "src": "src/ui/bridge/Preferences.cpp",
        "zh-TW": "\u6B64\u6A94\u6848\u5305\u542B %1 \u500B\u81EA\u8A02\u9810\u8A2D，\u5176\u4E2D %2 \u500B\u540D\u7A31\u8207\u73FE\u6709\u9810\u8A2D\u885D\u7A81。\u532F\u5165\u6703\u4FDD\u7559\u73FE\u6709\u9810\u8A2D，\u4E26\u70BA\u885D\u7A81\u540D\u7A31\u52A0\u4E0A\u7DE8\u865F。\u8981\u7E7C\u7E8C\u55CE？",
        "en": "This file contains %1 custom presets; %2 names conflict with existing presets. Import keeps existing presets and numbers the conflicting names. Continue?",
        "ja": "このファイルにはカスタムプリセットが %1 \u4EF6あり、そのうち %2 \u4EF6の\u540D\u524Dが\u65E2\u5B58のプリセットと\u91CD\u8907しています。\u65E2\u5B58の\u9805\u76EEは\u4FDD\u6301され、\u91CD\u8907する\u540D\u524Dには\u756A\u53F7が\u4ED8きます。\u7D9A\u884Cしますか？",
        "ko": "이 파일에는 사용자 지정 프리셋 %1개가 있으며, 그중 %2개의 이름이 기존 프리셋과 겹칩니다. 기존 항목은 유지되고 겹치는 이름에는 번호가 추가됩니다. 계속할까요?",
        "es": "Este archivo contiene %1 ajustes personalizados; %2 nombres coinciden con los existentes. Se conservarán los actuales y se numerarán los nombres en conflicto. ¿Continuar?",
        "fr": "Ce fichier contient %1 préréglages personnalisés, dont %2 noms en conflit avec l’existant. Les préréglages actuels seront conservés et les noms en conflit seront numérotés. Continuer ?",
        "de": "Diese Datei enthält %1 benutzerdefinierte Voreinstellungen; %2 Namen stimmen mit vorhandenen überein. Vorhandene bleiben erhalten, Konflikte werden nummeriert. Fortfahren?",
        "pt-BR": "Este arquivo contém %1 predefinições personalizadas; %2 nomes coincidem com os existentes. As atuais serão mantidas e os conflitos receberão números. Continuar?",
        "ru": "В файле %1 пользовательских пресетов; имена %2 совпадают с существующими. Текущие пресеты сохранятся, совпадения будут пронумерованы. Продолжить?",
    },
    {
        "zh": "\u9884\u8BBE\u5E93\u5BB9\u91CF\u4E0D\u8DB3：\u6700\u591A\u53EF\u4FDD\u5B58 64 \u4E2A\u9884\u8BBE。",
        "src": "src/ui/bridge/Preferences.cpp",
        "zh-TW": "\u9810\u8A2D\u5EAB\u5BB9\u91CF\u4E0D\u8DB3：\u6700\u591A\u53EF\u5132\u5B58 64 \u500B\u9810\u8A2D。",
        "en": "Not enough preset library space. The limit is 64 presets.",
        "ja": "プリセットライブラリの\u7A7Aき\u5BB9\u91CFが\u4E0D\u8DB3しています。\u4E0A\u9650は 64 \u4EF6です。",
        "ko": "프리셋 라이브러리 공간이 부족합니다. 최대 64개까지 저장할 수 있습니다.",
        "es": "No hay espacio suficiente en la biblioteca. El límite es de 64 ajustes.",
        "fr": "Espace insuffisant dans la bibliothèque. La limite est de 64 préréglages.",
        "de": "Nicht genügend Platz in der Bibliothek. Das Limit beträgt 64 Voreinstellungen.",
        "pt-BR": "Não há espaço suficiente na biblioteca. O limite é de 64 predefinições.",
        "ru": "Недостаточно места в библиотеке. Лимит — 64 пресета.",
    },
    {
        "zh": "\u5F53\u524D\u9884\u8BBE\u5E93\u635F\u574F，\u5DF2\u62D2\u7EDD\u5BFC\u5165",
        "src": "src/engine/PresetLibrary.cpp",
        "zh-TW": "\u76EE\u524D\u7684\u9810\u8A2D\u5EAB\u5DF2\u640D\u6BC0，\u62D2\u7D55\u532F\u5165", "en": "The current preset library is damaged; import was rejected",
        "ja": "\u73FE\u5728のプリセットライブラリが\u7834\u640Dしているため、インポートを\u62D2\u5426しました。", "ko": "현재 프리셋 라이브러리가 손상되어 가져오기를 거부했습니다.",
        "es": "La biblioteca actual está dañada; se rechazó la importación.", "fr": "La bibliothèque actuelle est endommagée ; l’importation a été refusée.",
        "de": "Die aktuelle Voreinstellungsbibliothek ist beschädigt; der Import wurde abgelehnt.",
        "pt-BR": "A biblioteca atual está corrompida; a importação foi recusada.", "ru": "Текущая библиотека повреждена; импорт отклонен.",
    },
    {
        "zh": "\u5DF2\u5BFC\u5165 %1 \u4E2A\u9884\u8BBE；%2 \u4E2A\u91CD\u540D\u9879\u5DF2\u81EA\u52A8\u7F16\u53F7。",
        "src": "src/ui/bridge/Preferences.cpp",
        "zh-TW": "\u5DF2\u532F\u5165 %1 \u500B\u9810\u8A2D；%2 \u500B\u540C\u540D\u9805\u76EE\u5DF2\u81EA\u52D5\u52A0\u4E0A\u7DE8\u865F。",
        "en": "Imported %1 presets; %2 conflicting names were numbered automatically.",
        "ja": "プリセットを %1 \u4EF6インポートしました。\u540D\u524Dの\u91CD\u8907した %2 \u4EF6には\u81EA\u52D5で\u756A\u53F7を\u4ED8けました。",
        "ko": "프리셋 %1개를 가져왔습니다. 이름이 겹친 %2개 항목에는 자동으로 번호를 붙였습니다.",
        "es": "Se importaron %1 ajustes; se añadieron números automáticamente a %2 nombres repetidos.",
        "fr": "%1 préréglages importés ; %2 noms en conflit ont été numérotés automatiquement.",
        "de": "%1 Voreinstellungen importiert; %2 doppelte Namen wurden automatisch nummeriert.",
        "pt-BR": "%1 predefinições importadas; %2 nomes repetidos foram numerados automaticamente.",
        "ru": "Импортировано пресетов: %1. Совпадающие имена автоматически пронумерованы: %2.",
    },
    {
        "zh": "\u9884\u8BBE\u5E93\u5DF2\u5BFC\u51FA\u5230：%1",
        "src": "src/ui/bridge/Preferences.cpp",
        "zh-TW": "\u9810\u8A2D\u5EAB\u5DF2\u532F\u51FA\u81F3：%1", "en": "Preset library exported to: %1",
        "ja": "プリセットライブラリをエクスポートしました: %1", "ko": "프리셋 라이브러리를 내보냈습니다: %1",
        "es": "Biblioteca de ajustes exportada a: %1", "fr": "Bibliothèque de préréglages exportée vers : %1",
        "de": "Voreinstellungsbibliothek exportiert nach: %1", "pt-BR": "Biblioteca de predefinições exportada para: %1",
        "ru": "Библиотека пресетов экспортирована в: %1",
    },
    {
        "zh": "\u9884\u8BBE\u5E93\u4E2D\u6CA1\u6709\u81EA\u5B9A\u4E49\u9884\u8BBE。",
        "src": "src/ui/bridge/Preferences.cpp",
        "zh-TW": "\u9810\u8A2D\u5EAB\u4E2D\u6C92\u6709\u81EA\u8A02\u9810\u8A2D。", "en": "This library has no custom presets.",
        "ja": "このライブラリにカスタムプリセットはありません。", "ko": "이 라이브러리에 사용자 지정 프리셋이 없습니다.",
        "es": "Esta biblioteca no contiene ajustes personalizados.", "fr": "Cette bibliothèque ne contient aucun préréglage personnalisé.",
        "de": "Diese Bibliothek enthält keine benutzerdefinierten Voreinstellungen.", "pt-BR": "Esta biblioteca não contém predefinições personalizadas.",
        "ru": "В этой библиотеке нет пользовательских пресетов.",
    },
    {
        "zh": "\u4E0D\u662F Klystral \u9884\u8BBE\u5E93",
        "src": "src/engine/PresetLibrary.cpp",
        "zh-TW": "\u4E0D\u662F Klystral \u9810\u8A2D\u5EAB", "en": "This is not a Klystral preset library",
        "ja": "Klystral のプリセットライブラリではありません。", "ko": "Klystral 프리셋 라이브러리가 아닙니다.",
        "es": "No es una biblioteca de ajustes de Klystral.", "fr": "Ce fichier n’est pas une bibliothèque de préréglages Klystral.",
        "de": "Dies ist keine Klystral-Voreinstellungsbibliothek.", "pt-BR": "Este arquivo não é uma biblioteca de predefinições do Klystral.",
        "ru": "Это не библиотека пресетов Klystral.",
    },
    {
        "zh": "\u5BFC\u51FA\u76EE\u6807\u4E0D\u80FD\u662F\u5F53\u524D\u9884\u8BBE\u5E93",
        "src": "src/engine/PresetLibrary.cpp",
        "zh-TW": "\u532F\u51FA\u76EE\u6A19\u4E0D\u80FD\u662F\u76EE\u524D\u7684\u9810\u8A2D\u5EAB", "en": "The export target cannot be the active preset library",
        "ja": "\u73FE\u5728\u4F7F\u7528\u4E2Dのプリセットライブラリにはエクスポートできません。", "ko": "현재 프리셋 라이브러리를 내보내기 대상으로 사용할 수 없습니다.",
        "es": "La biblioteca activa no puede ser el destino de exportación.", "fr": "La bibliothèque active ne peut pas être la cible de l’exportation.",
        "de": "Die aktive Voreinstellungsbibliothek kann nicht als Exportziel verwendet werden.",
        "pt-BR": "A biblioteca ativa não pode ser o destino da exportação.", "ru": "Нельзя экспортировать поверх активной библиотеки пресетов.",
    },
    {
        "zh": "\u9884\u8BBE\u5E93\u65E0\u6CD5\u7F16\u7801",
        "src": "src/engine/PresetLibrary.cpp",
        "zh-TW": "\u7121\u6CD5\u7DE8\u78BC\u9810\u8A2D\u5EAB", "en": "The preset library could not be encoded",
        "ja": "プリセットライブラリをエンコードできませんでした。", "ko": "프리셋 라이브러리를 인코딩할 수 없습니다.",
        "es": "No se pudo codificar la biblioteca de ajustes.", "fr": "Impossible d’encoder la bibliothèque de préréglages.",
        "de": "Die Voreinstellungsbibliothek konnte nicht codiert werden.", "pt-BR": "Não foi possível codificar a biblioteca de predefinições.",
        "ru": "Не удалось закодировать библиотеку пресетов.",
    },
    {
        "zh": "\u5BFC\u51FA\u6587\u4EF6\u65E0\u6CD5\u5199\u5165",
        "src": "src/engine/PresetLibrary.cpp",
        "zh-TW": "\u7121\u6CD5\u5BEB\u5165\u532F\u51FA\u6A94\u6848", "en": "The export file could not be written",
        "ja": "エクスポートファイルに\u66F8き\u8FBCめませんでした。", "ko": "내보내기 파일에 쓸 수 없습니다.",
        "es": "No se pudo escribir el archivo exportado.", "fr": "Impossible d’écrire le fichier exporté.",
        "de": "Die Exportdatei konnte nicht geschrieben werden.", "pt-BR": "Não foi possível gravar o arquivo exportado.",
        "ru": "Не удалось записать файл экспорта.",
    },
    {
        "zh": "\u5BFC\u51FA\u6587\u4EF6\u65E0\u6CD5\u66FF\u6362",
        "src": "src/engine/PresetLibrary.cpp",
        "zh-TW": "\u7121\u6CD5\u53D6\u4EE3\u532F\u51FA\u6A94\u6848", "en": "The existing export file could not be replaced",
        "ja": "\u65E2\u5B58のエクスポートファイルを\u7F6Eき\u63DBえられませんでした。", "ko": "기존 내보내기 파일을 교체할 수 없습니다.",
        "es": "No se pudo reemplazar el archivo exportado existente.", "fr": "Impossible de remplacer le fichier exporté existant.",
        "de": "Die vorhandene Exportdatei konnte nicht ersetzt werden.", "pt-BR": "Não foi possível substituir o arquivo exportado existente.",
        "ru": "Не удалось заменить существующий файл экспорта.",
    },
    {
        "zh": "\u9884\u8BBE\u5E93\u5BB9\u91CF\u4E0D\u8DB3，\u6700\u591A\u53EF\u4FDD\u5B58 64 \u4E2A\u9884\u8BBE",
        "src": "src/engine/PresetLibrary.cpp",
        "zh-TW": "\u9810\u8A2D\u5EAB\u7A7A\u9593\u4E0D\u8DB3，\u6700\u591A\u53EF\u5132\u5B58 64 \u500B\u9810\u8A2D", "en": "Not enough room in the preset library; the limit is 64 presets",
        "ja": "プリセットライブラリの\u7A7Aき\u5BB9\u91CFが\u4E0D\u8DB3しています。\u4E0A\u9650は 64 \u4EF6です。", "ko": "프리셋 라이브러리 공간이 부족합니다. 최대 64개까지 저장할 수 있습니다.",
        "es": "No hay espacio suficiente en la biblioteca; el límite es de 64 ajustes.", "fr": "Espace insuffisant dans la bibliothèque ; la limite est de 64 préréglages.",
        "de": "Nicht genügend Platz in der Bibliothek; das Limit beträgt 64 Voreinstellungen.",
        "pt-BR": "Não há espaço suficiente na biblioteca; o limite é de 64 predefinições.", "ru": "Недостаточно места в библиотеке; лимит — 64 пресета.",
    },
    {
        "zh": "\u9884\u8BBE\u540D\u79F0\u51B2\u7A81\u65E0\u6CD5\u89E3\u51B3",
        "src": "src/engine/PresetLibrary.cpp",
        "zh-TW": "\u7121\u6CD5\u89E3\u6C7A\u9810\u8A2D\u540D\u7A31\u885D\u7A81", "en": "A preset name conflict could not be resolved",
        "ja": "プリセット\u540Dの\u91CD\u8907を\u89E3\u6C7Aできませんでした。", "ko": "프리셋 이름 충돌을 해결할 수 없습니다.",
        "es": "No se pudo resolver un conflicto de nombres de ajustes.", "fr": "Impossible de résoudre un conflit de noms de préréglages.",
        "de": "Ein Namenskonflikt bei Voreinstellungen konnte nicht gelöst werden.",
        "pt-BR": "Não foi possível resolver um conflito de nomes de predefinição.", "ru": "Не удалось разрешить конфликт имен пресетов.",
    },
    {
        "zh": "\u5BFC\u51FA\u4FBF\u643A\u8BBE\u7F6E", "src": "qml/Veyra/ManagePresetsDialog.qml",
        "zh-TW": "\u532F\u51FA\u53EF\u651C\u5F0F\u8A2D\u5B9A", "en": "Export portable settings", "ja": "ポータブル\u8A2D\u5B9Aをエクスポート",
        "ko": "휴대용 설정 내보내기", "es": "Exportar configuración portátil", "fr": "Exporter les paramètres portables",
        "de": "Portable Einstellungen exportieren", "pt-BR": "Exportar configurações portáteis", "ru": "Экспортировать переносимые настройки",
    },
    {
        "zh": "\u5BFC\u5165\u4FBF\u643A\u8BBE\u7F6E", "src": "qml/Veyra/ManagePresetsDialog.qml",
        "zh-TW": "\u532F\u5165\u53EF\u651C\u5F0F\u8A2D\u5B9A", "en": "Import portable settings", "ja": "ポータブル\u8A2D\u5B9Aをインポート",
        "ko": "휴대용 설정 가져오기", "es": "Importar configuración portátil", "fr": "Importer les paramètres portables",
        "de": "Portable Einstellungen importieren", "pt-BR": "Importar configurações portáteis", "ru": "Импортировать переносимые настройки",
    },
    {
        "zh": "\u4FBF\u643A\u8BBE\u7F6E\u5907\u4EFD\u4EC5\u5305\u542B\u5E94\u7528\u504F\u597D\u8BBE\u7F6E，\u4E0D\u5305\u542B\u9884\u8BBE、\u5A92\u4F53、\u6587\u4EF6\u8DEF\u5F84、\u8BBE\u5907\u6807\u8BC6、\u51ED\u636E\u6216\u8FD0\u884C\u7EC4\u4EF6。",
        "src": "qml/Veyra/ManagePresetsDialog.qml",
        "zh-TW": "\u53EF\u651C\u5F0F\u8A2D\u5B9A\u5099\u4EFD\u50C5\u5305\u542B\u61C9\u7528\u7A0B\u5F0F\u504F\u597D\u8A2D\u5B9A，\u4E0D\u5305\u542B\u9810\u8A2D、\u5A92\u9AD4、\u6A94\u6848\u8DEF\u5F91、\u88DD\u7F6E\u8B58\u5225\u78BC、\u6191\u64DA\u6216\u57F7\u884C\u5143\u4EF6。",
        "en": "Portable settings backups contain app preferences only. They exclude presets, media, file paths, device IDs, credentials and runtime components.",
        "ja": "ポータブル\u8A2D\u5B9Aのバックアップにはアプリの\u8A2D\u5B9Aのみが\u542Bまれます。プリセット、メディア、ファイルパス、デバイス ID、\u8A8D\u8A3C\u60C5\u5831、ランタイムは\u542Bまれません。",
        "ko": "휴대용 설정 백업에는 앱 환경설정만 포함됩니다. 프리셋, 미디어, 파일 경로, 장치 ID, 자격 증명 및 런타임 구성 요소는 제외됩니다.",
        "es": "Las copias portátiles solo incluyen preferencias de la aplicación. Excluyen ajustes, medios, rutas, ID de dispositivos, credenciales y runtimes.",
        "fr": "Les sauvegardes portables contiennent uniquement les préférences de l’application. Elles excluent préréglages, médias, chemins, identifiants d’appareil, identifiants de connexion et composants d’exécution.",
        "de": "Portable Sicherungen enthalten nur App-Einstellungen. Voreinstellungen, Medien, Dateipfade, Geräte-IDs, Zugangsdaten und Laufzeitkomponenten sind ausgeschlossen.",
        "pt-BR": "Backups portáteis incluem apenas preferências do app. Predefinições, mídia, caminhos, IDs de dispositivos, credenciais e runtimes são excluídos.",
        "ru": "Переносимые резервные копии содержат только параметры приложения. Пресеты, медиа, пути, идентификаторы устройств, учетные данные и компоненты среды выполнения исключены.",
    },
    {
        "zh": "\u6B64\u6587\u4EF6\u5305\u542B %1 \u9879\u517C\u5BB9\u8BBE\u7F6E\u548C %2 \u9879\u672A\u77E5\u8BBE\u7F6E。\u5BFC\u5165\u4F1A\u66FF\u6362\u5339\u914D\u7684\u5E94\u7528\u504F\u597D\u8BBE\u7F6E；\u90E8\u5206\u66F4\u6539\u53EF\u80FD\u9700\u8981\u91CD\u65B0\u542F\u52A8。\u5C55\u5F00\u8BE6\u7EC6\u4FE1\u606F\u53EF\u67E5\u770B\u5C06\u5E94\u7528\u7684\u8BBE\u7F6E\u540D\u79F0。\u8981\u7EE7\u7EED\u5417？",
        "src": "src/ui/bridge/Preferences.cpp",
        "zh-TW": "\u6B64\u6A94\u6848\u5305\u542B %1 \u9805\u76F8\u5BB9\u8A2D\u5B9A\u548C %2 \u9805\u672A\u77E5\u8A2D\u5B9A。\u532F\u5165\u6703\u53D6\u4EE3\u76F8\u7B26\u7684\u61C9\u7528\u7A0B\u5F0F\u504F\u597D\u8A2D\u5B9A；\u90E8\u5206\u8B8A\u66F4\u53EF\u80FD\u9700\u8981\u91CD\u65B0\u555F\u52D5。\u5C55\u958B\u8A73\u7D30\u8CC7\u8A0A\u53EF\u67E5\u770B\u5C07\u5957\u7528\u7684\u8A2D\u5B9A\u540D\u7A31。\u8981\u7E7C\u7E8C\u55CE？",
        "en": "This file contains %1 compatible settings and %2 unknown settings. Import replaces matching app preferences; some changes may require a restart. Expand Details to review the setting names. Continue?",
        "ja": "このファイルには\u4E92\u63DB\u8A2D\u5B9Aが %1 \u4EF6、\u672A\u77E5の\u8A2D\u5B9Aが %2 \u4EF6\u542Bまれています。\u4E00\u81F4するアプリ\u8A2D\u5B9Aが\u7F6Eき\u63DBわり、\u4E00\u90E8の\u5909\u66F4には\u518D\u8D77\u52D5が\u5FC5\u8981です。\u8A73\u7D30を\u958Bいて\u8A2D\u5B9A\u540Dを\u78BA\u8A8Dしてください。\u7D9A\u884Cしますか？",
        "ko": "이 파일에는 호환 설정 %1개와 알 수 없는 설정 %2개가 있습니다. 일치하는 앱 환경설정이 바뀌며 일부 변경은 재시작이 필요합니다. 세부 정보를 펼쳐 설정 이름을 확인하세요. 계속할까요?",
        "es": "Este archivo contiene %1 ajustes compatibles y %2 desconocidos. Se reemplazarán las preferencias coincidentes; algunos cambios requieren reiniciar. Expande los detalles para revisar los nombres. ¿Continuar?",
        "fr": "Ce fichier contient %1 paramètres compatibles et %2 inconnus. Les préférences correspondantes seront remplacées ; certains changements nécessitent un redémarrage. Développez les détails pour vérifier les noms. Continuer ?",
        "de": "Diese Datei enthält %1 kompatible und %2 unbekannte Einstellungen. Übereinstimmende App-Einstellungen werden ersetzt; einige Änderungen erfordern einen Neustart. Klappen Sie die Details aus, um die Namen zu prüfen. Fortfahren?",
        "pt-BR": "Este arquivo contém %1 configurações compatíveis e %2 desconhecidas. As preferências correspondentes serão substituídas; algumas alterações exigem reinicialização. Expanda os detalhes para revisar os nomes. Continuar?",
        "ru": "Файл содержит совместимые настройки: %1, неизвестные настройки: %2. Соответствующие параметры будут заменены; некоторые изменения требуют перезапуска. Разверните подробности, чтобы проверить названия. Продолжить?",
    },
    {
        "zh": "\u8FD9\u4E0D\u662F\u6709\u6548\u7684 Klystral \u8BBE\u7F6E\u6587\u4EF6。", "src": "src/ui/bridge/Preferences.cpp",
        "zh-TW": "\u9019\u4E0D\u662F\u6709\u6548\u7684 Klystral \u8A2D\u5B9A\u6A94。", "en": "This is not a valid Klystral settings file.",
        "ja": "\u6709\u52B9な Klystral \u8A2D\u5B9Aファイルではありません。", "ko": "올바른 Klystral 설정 파일이 아닙니다.",
        "es": "Este no es un archivo de configuración válido de Klystral.", "fr": "Ce fichier de paramètres Klystral n’est pas valide.",
        "de": "Dies ist keine gültige Klystral-Einstellungsdatei.", "pt-BR": "Este não é um arquivo de configurações válido do Klystral.",
        "ru": "Это недопустимый файл настроек Klystral.",
    },
    {
        "zh": "\u4E0D\u652F\u6301\u6B64\u8BBE\u7F6E\u6587\u4EF6\u7248\u672C。", "src": "src/ui/bridge/Preferences.cpp",
        "zh-TW": "\u4E0D\u652F\u63F4\u6B64\u8A2D\u5B9A\u6A94\u7248\u672C。", "en": "This settings file version is not supported.",
        "ja": "この\u8A2D\u5B9Aファイルのバージョンはサポートされていません。", "ko": "이 설정 파일 버전은 지원되지 않습니다.",
        "es": "Esta versión del archivo de configuración no es compatible.", "fr": "Cette version du fichier de paramètres n’est pas prise en charge.",
        "de": "Diese Version der Einstellungsdatei wird nicht unterstützt.", "pt-BR": "Esta versão do arquivo de configurações não é compatível.",
        "ru": "Эта версия файла настроек не поддерживается.",
    },
    {
        "zh": "\u6CA1\u6709\u53EF\u5BFC\u5165\u7684\u517C\u5BB9\u8BBE\u7F6E。", "src": "src/ui/bridge/Preferences.cpp",
        "zh-TW": "\u6C92\u6709\u53EF\u532F\u5165\u7684\u76F8\u5BB9\u8A2D\u5B9A。", "en": "No compatible settings were found to import.",
        "ja": "インポートできる\u4E92\u63DB\u8A2D\u5B9Aが\u898Bつかりません。", "ko": "가져올 수 있는 호환 설정이 없습니다.",
        "es": "No se encontraron ajustes compatibles para importar.", "fr": "Aucun paramètre compatible à importer n’a été trouvé.",
        "de": "Es wurden keine kompatiblen Einstellungen zum Import gefunden.", "pt-BR": "Nenhuma configuração compatível foi encontrada para importar.",
        "ru": "Не найдено совместимых настроек для импорта.",
    },
    {
        "zh": "\u8BBE\u7F6E\u5BFC\u5165\u5931\u8D25，\u5DF2\u6062\u590D\u539F\u6709\u504F\u597D\u8BBE\u7F6E。", "src": "src/ui/bridge/Preferences.cpp",
        "zh-TW": "\u8A2D\u5B9A\u532F\u5165\u5931\u6557，\u5DF2\u9084\u539F\u539F\u6709\u504F\u597D\u8A2D\u5B9A。", "en": "Settings import failed; the original preferences were restored.",
        "ja": "\u8A2D\u5B9Aのインポートに\u5931\u6557したため、\u5143の\u8A2D\u5B9Aを\u5FA9\u5143しました。", "ko": "설정을 가져오지 못해 기존 환경설정을 복원했습니다.",
        "es": "No se pudieron importar los ajustes; se restauraron las preferencias originales.",
        "fr": "L’importation des paramètres a échoué ; les préférences d’origine ont été restaurées.",
        "de": "Der Import ist fehlgeschlagen; die ursprünglichen Einstellungen wurden wiederhergestellt.",
        "pt-BR": "Falha ao importar as configurações; as preferências originais foram restauradas.",
        "ru": "Не удалось импортировать настройки; исходные параметры восстановлены.",
    },
    {
        "zh": "\u4FBF\u643A\u8BBE\u7F6E\u5DF2\u5BFC\u51FA\u5230：%1", "src": "src/ui/bridge/Preferences.cpp",
        "zh-TW": "\u53EF\u651C\u5F0F\u8A2D\u5B9A\u5DF2\u532F\u51FA\u81F3：%1", "en": "Portable settings exported to: %1",
        "ja": "ポータブル\u8A2D\u5B9Aをエクスポートしました: %1", "ko": "휴대용 설정을 내보냈습니다: %1",
        "es": "Configuración portátil exportada a: %1", "fr": "Paramètres portables exportés vers : %1",
        "de": "Portable Einstellungen exportiert nach: %1", "pt-BR": "Configurações portáteis exportadas para: %1",
        "ru": "Переносимые настройки экспортированы в: %1",
    },
    {
        "zh": "\u4FBF\u643A\u8BBE\u7F6E\u5BFC\u5165\u5B8C\u6210。", "src": "src/ui/bridge/Preferences.cpp",
        "zh-TW": "\u53EF\u651C\u5F0F\u8A2D\u5B9A\u532F\u5165\u5B8C\u6210。", "en": "Portable settings imported.",
        "ja": "ポータブル\u8A2D\u5B9Aをインポートしました。", "ko": "휴대용 설정을 가져왔습니다.",
        "es": "Se importó la configuración portátil.", "fr": "Paramètres portables importés.",
        "de": "Portable Einstellungen importiert.", "pt-BR": "Configurações portáteis importadas.",
        "ru": "Переносимые настройки импортированы.",
    },
]


LIBRARY_CODE = _decode_klystral_cjk_anchor(r'''// KLYSTRAL_PRESET_LIBRARY_BACKUP_EXPORT
bool PresetLibrary::exportLibrary(const std::filesystem::path& target) {
    error_.clear();
    std::vector<PresetEntry> custom;
    for (auto entry : entries_) {
        if (entry.builtin) continue;
        entry.builtin = false;
        custom.push_back(std::move(entry));
    }
    if (custom.empty()) { error_ = L"\KLYSTRALCJK6CA1\KLYSTRALCJK6709\KLYSTRALCJK53EF\KLYSTRALCJK5BFC\KLYSTRALCJK51FA\KLYSTRALCJK7684\KLYSTRALCJK81EA\KLYSTRALCJK5B9A\KLYSTRALCJK4E49\KLYSTRALCJK9884\KLYSTRALCJK8BBE。"; return false; }
    std::error_code ec;
    if (std::filesystem::exists(path_, ec) && !ec && std::filesystem::equivalent(target, path_, ec) && !ec) {
        error_ = L"\KLYSTRALCJK5BFC\KLYSTRALCJK51FA\KLYSTRALCJK76EE\KLYSTRALCJK6807\KLYSTRALCJK4E0D\KLYSTRALCJK80FD\KLYSTRALCJK662F\KLYSTRALCJK5F53\KLYSTRALCJK524D\KLYSTRALCJK9884\KLYSTRALCJK8BBE\KLYSTRALCJK5E93"; return false;
    }
    const bool defaultIsCustom = std::any_of(custom.begin(), custom.end(), [this](const auto& entry) {
        return entry.name == defaultName_;
    });
    const auto data = encodeEntries(custom, defaultIsCustom ? defaultName_ : std::wstring{});
    std::vector<PresetEntry> checked;
    std::wstring checkedDefault;
    if (data.size() > kMaxPresetBytes || !parse(data, checked, checkedDefault, error_) || checked.size() != custom.size()) {
        if (error_.empty()) error_ = L"\KLYSTRALCJK9884\KLYSTRALCJK8BBE\KLYSTRALCJK5E93\KLYSTRALCJK65E0\KLYSTRALCJK6CD5\KLYSTRALCJK7F16\KLYSTRALCJK7801";
        return false;
    }
    auto temporary = target;
    temporary += L".tmp";
    HANDLE file = CreateFileW(temporary.c_str(), GENERIC_WRITE, 0, nullptr, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr);
    if (file == INVALID_HANDLE_VALUE) { error_ = L"\KLYSTRALCJK5BFC\KLYSTRALCJK51FA\KLYSTRALCJK6587\KLYSTRALCJK4EF6\KLYSTRALCJK65E0\KLYSTRALCJK6CD5\KLYSTRALCJK5199\KLYSTRALCJK5165"; return false; }
    DWORD written = 0;
    const bool writtenOk = WriteFile(file, data.data(), DWORD(data.size()), &written, nullptr) &&
                           written == data.size() && FlushFileBuffers(file);
    CloseHandle(file);
    if (!writtenOk || !MoveFileExW(temporary.c_str(), target.c_str(), MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH)) {
        std::filesystem::remove(temporary, ec);
        error_ = writtenOk ? L"\KLYSTRALCJK5BFC\KLYSTRALCJK51FA\KLYSTRALCJK6587\KLYSTRALCJK4EF6\KLYSTRALCJK65E0\KLYSTRALCJK6CD5\KLYSTRALCJK66FF\KLYSTRALCJK6362" : L"\KLYSTRALCJK5BFC\KLYSTRALCJK51FA\KLYSTRALCJK6587\KLYSTRALCJK4EF6\KLYSTRALCJK65E0\KLYSTRALCJK6CD5\KLYSTRALCJK5199\KLYSTRALCJK5165";
        return false;
    }
    return true;
}

// KLYSTRAL_PRESET_LIBRARY_BACKUP_MERGE
bool PresetLibrary::mergeFrom(const PresetLibrary& incoming, size_t& added, size_t& renamed) {
    added = renamed = 0;
    error_.clear();
    if (corrupt_) { error_ = L"\KLYSTRALCJK5F53\KLYSTRALCJK524D\KLYSTRALCJK9884\KLYSTRALCJK8BBE\KLYSTRALCJK5E93\KLYSTRALCJK635F\KLYSTRALCJK574F，\KLYSTRALCJK5DF2\KLYSTRALCJK62D2\KLYSTRALCJK7EDD\KLYSTRALCJK5BFC\KLYSTRALCJK5165"; return false; }
    if (incoming.corrupt_) { error_ = incoming.error_; return false; }
    std::vector<PresetEntry> imported;
    for (auto entry : incoming.entries_) {
        if (entry.builtin) continue;
        entry.builtin = false;
        imported.push_back(std::move(entry));
    }
    if (imported.empty()) { error_ = L"\KLYSTRALCJK9884\KLYSTRALCJK8BBE\KLYSTRALCJK5E93\KLYSTRALCJK4E2D\KLYSTRALCJK6CA1\KLYSTRALCJK6709\KLYSTRALCJK81EA\KLYSTRALCJK5B9A\KLYSTRALCJK4E49\KLYSTRALCJK9884\KLYSTRALCJK8BBE。"; return false; }
    if (entries_.size() + imported.size() > 64) { error_ = L"\KLYSTRALCJK9884\KLYSTRALCJK8BBE\KLYSTRALCJK5E93\KLYSTRALCJK5BB9\KLYSTRALCJK91CF\KLYSTRALCJK4E0D\KLYSTRALCJK8DB3：\KLYSTRALCJK6700\KLYSTRALCJK591A\KLYSTRALCJK53EF\KLYSTRALCJK4FDD\KLYSTRALCJK5B58 64 \KLYSTRALCJK4E2A\KLYSTRALCJK9884\KLYSTRALCJK8BBE。"; return false; }

    auto merged = entries_;
    size_t renamedCount = 0;
    for (auto& entry : imported) {
        const auto base = entry.name;
        const auto taken = [&merged](const std::wstring& name) {
            return std::any_of(merged.begin(), merged.end(), [&name](const auto& existing) { return existing.name == name; });
        };
        if (taken(entry.name)) {
            bool found = false;
            for (int suffix = 2; suffix < 10000; ++suffix) {
                const auto candidate = base.substr(0, 40) + L" " + std::to_wstring(suffix);
                if (!taken(candidate)) { entry.name = candidate; found = true; break; }
            }
            if (!found) { error_ = L"\KLYSTRALCJK9884\KLYSTRALCJK8BBE\KLYSTRALCJK540D\KLYSTRALCJK79F0\KLYSTRALCJK51B2\KLYSTRALCJK7A81\KLYSTRALCJK65E0\KLYSTRALCJK6CD5\KLYSTRALCJK89E3\KLYSTRALCJK51B3"; return false; }
            ++renamedCount;
        }
        merged.push_back(std::move(entry));
    }

    const auto previousEntries = entries_;
    const auto previousPath = path_;
    entries_ = std::move(merged);
    if (!save()) {
        entries_ = previousEntries;
        path_ = previousPath;
        return false;
    }
    added = imported.size();
    renamed = renamedCount;
    return true;
}

''')


LOAD_EXTERNAL_CODE = _decode_klystral_cjk_anchor(r'''// KLYSTRAL_PRESET_LIBRARY_BACKUP_LOAD_EXTERNAL
bool PresetLibrary::loadExternalFile(const std::filesystem::path& source) {
    error_.clear();
    corrupt_ = false;
    entries_.clear();
    defaultName_.clear();
    std::error_code ec;
    const auto size = std::filesystem::file_size(source, ec);
    if (ec || size == 0 || size > kMaxPresetBytes) { corrupt_ = true; error_ = L"\KLYSTRALCJK9884\KLYSTRALCJK8BBE\KLYSTRALCJK6587\KLYSTRALCJK4EF6\KLYSTRALCJK4E3A\KLYSTRALCJK7A7A\KLYSTRALCJK6216\KLYSTRALCJK8FC7\KLYSTRALCJK5927"; return false; }
    std::ifstream file(source, std::ios::binary);
    if (!file) { corrupt_ = true; error_ = L"\KLYSTRALCJK9884\KLYSTRALCJK8BBE\KLYSTRALCJK5E93\KLYSTRALCJK65E0\KLYSTRALCJK6CD5\KLYSTRALCJK8BFB\KLYSTRALCJK53D6，\KLYSTRALCJK539F\KLYSTRALCJK6587\KLYSTRALCJK4EF6\KLYSTRALCJK4FDD\KLYSTRALCJK7559"; return false; }
    const std::string data((std::istreambuf_iterator<char>(file)), std::istreambuf_iterator<char>());
    std::vector<PresetEntry> loaded;
    std::wstring def, parseError;
    if (!parse(data, loaded, def, parseError)) {
        corrupt_ = true;
        error_ = parseError.empty() ? L"\KLYSTRALCJK4E0D\KLYSTRALCJK662F Klystral \KLYSTRALCJK9884\KLYSTRALCJK8BBE\KLYSTRALCJK5E93" : parseError;
        return false;
    }
    entries_ = std::move(loaded);
    defaultName_ = def;
    addBuiltins();
    for (auto& entry : entries_) entry.builtin = entry.builtin || (entry.name == L"\KLYSTRALCJK539F\KLYSTRALCJK753B" || entry.name == L"\KLYSTRALCJK6D41\KLYSTRALCJK7545" || entry.name == L"\KLYSTRALCJK5747\KLYSTRALCJK8861" || entry.name == L"\KLYSTRALCJK6781\KLYSTRALCJK81F4");
    if (!includeBuiltins_) {
        const bool defaultWasBuiltin = std::any_of(entries_.begin(), entries_.end(), [this](const auto& entry) {
            return entry.builtin && entry.name == defaultName_;
        });
        std::erase_if(entries_, [](const auto& entry) { return entry.builtin; });
        if (defaultWasBuiltin) defaultName_.clear();
    }
    return true;
}

''')


BRIDGE_CODE = _decode_klystral_cjk_anchor(r'''// KLYSTRAL_PRESET_LIBRARY_BACKUP_BRIDGE
namespace {
const QStringList& portableSettingsKeys() {
    static const QStringList keys{
        "accent", "autoNrBudgetPercent", "audioForceStereo", "backdrop", "captureAudioMonitor",
        "captureHdmiPassthrough", "captureShowAllFrameRates", "computeOnMonitorGpu", "decode",
        "deinterlace", "deinterlaceMode", "deinterlaceOutput", "deinterlaceParity", "dockPinned",
        "effectVramCapMiB", "exclusionOverlay", "exportStopsPlayback", "fullscreenFrameStats",
        "fullscreenFrameStatsCorner", "fullscreenMemoryProtection", "fullscreenVramGrowthLimitMiB",
        "gpuPriority", "hdrFgCompatibility", "introAnimation", "introMusic", "language",
        "liveSubtitleColor", "liveSubtitleLines", "liveSubtitlePosition", "liveSubtitleShadow",
        "liveSubtitleSize", "liveSubtitleX", "liveSubtitleY", "magewellLowLatency", "networkAutoReconnect",
        "networkBuffer", "networkCorrupt", "networkPrebuffer", "networkTimeshift", "nrCorrectionView",
        "nrResidualView", "overlayCompat", "palette", "prewarmEnhancement", "recordAudio", "recordBitrateMbps",
        "recordCfr", "recordFps", "recordHevc", "recordMic", "recordMicTrack", "recordMultipass",
        "recordSplitMiB", "recordSplitSeconds", "replayEnabled", "replaySeconds", "seekStepSeconds",
        "sliderKeyStep", "startFullscreen", "subtitleBackground", "subtitleEnabled", "subtitleFit",
        "subtitleFont", "subtitleLines", "subtitleMargin", "subtitleOutline", "subtitleSecondLanguage",
        "subtitleSize", "uiRenderer", "uiScale", "virtualCameraFps", "windowSize"
    };
    return keys;
}
}

void QmlPlayerBridge::exportPortableSettingsDialog() {
    QVariantMap settings;
    for (const auto& key : portableSettingsKeys())
        if (impl_->prefs.contains(key)) settings.insert(key, impl_->prefs.value(key));
    const QString path = QFileDialog::getSaveFileName(nullptr, tr("\KLYSTRALCJK5BFC\KLYSTRALCJK51FA\KLYSTRALCJK4FBF\KLYSTRALCJK643A\KLYSTRALCJK8BBE\KLYSTRALCJK7F6E"),
        QStringLiteral("Klystral-settings.klystral-settings.json"), tr("Klystral portable settings (*.klystral-settings.json)"));
    if (path.isEmpty()) return;
    const QJsonObject payload{{QStringLiteral("format"), QStringLiteral("klystral-portable-settings")},
                              {QStringLiteral("schemaVersion"), 1},
                              {QStringLiteral("settings"), QJsonObject::fromVariantMap(settings)}};
    QSaveFile file(path);
    const auto bytes = QJsonDocument(payload).toJson(QJsonDocument::Indented);
    if (!file.open(QIODevice::WriteOnly) || file.write(bytes) != bytes.size() || !file.commit()) {
        emit notice(tr("\KLYSTRALCJK5BFC\KLYSTRALCJK51FA\KLYSTRALCJK6587\KLYSTRALCJK4EF6\KLYSTRALCJK65E0\KLYSTRALCJK6CD5\KLYSTRALCJK5199\KLYSTRALCJK5165"), true);
        return;
    }
    emit notice(tr("\KLYSTRALCJK4FBF\KLYSTRALCJK643A\KLYSTRALCJK8BBE\KLYSTRALCJK7F6E\KLYSTRALCJK5DF2\KLYSTRALCJK5BFC\KLYSTRALCJK51FA\KLYSTRALCJK5230：%1").arg(QDir::toNativeSeparators(path)), false);
}

void QmlPlayerBridge::importPortableSettingsDialog() {
    const QString path = QFileDialog::getOpenFileName(nullptr, tr("\KLYSTRALCJK5BFC\KLYSTRALCJK5165\KLYSTRALCJK4FBF\KLYSTRALCJK643A\KLYSTRALCJK8BBE\KLYSTRALCJK7F6E"), QString(),
        tr("Klystral portable settings (*.klystral-settings.json);;JSON files (*.json);;All files (*)"));
    if (path.isEmpty()) return;
    QFile file(path);
    if (!file.open(QIODevice::ReadOnly)) { emit notice(tr("\KLYSTRALCJK8FD9\KLYSTRALCJK4E0D\KLYSTRALCJK662F\KLYSTRALCJK6709\KLYSTRALCJK6548\KLYSTRALCJK7684 Klystral \KLYSTRALCJK8BBE\KLYSTRALCJK7F6E\KLYSTRALCJK6587\KLYSTRALCJK4EF6。"), true); return; }
    const QByteArray bytes = file.read(1024 * 1024 + 1);
    if (bytes.size() > 1024 * 1024) { emit notice(tr("\KLYSTRALCJK8FD9\KLYSTRALCJK4E0D\KLYSTRALCJK662F\KLYSTRALCJK6709\KLYSTRALCJK6548\KLYSTRALCJK7684 Klystral \KLYSTRALCJK8BBE\KLYSTRALCJK7F6E\KLYSTRALCJK6587\KLYSTRALCJK4EF6。"), true); return; }
    QJsonParseError parseError{};
    const auto document = QJsonDocument::fromJson(bytes, &parseError);
    if (parseError.error != QJsonParseError::NoError || !document.isObject()) {
        emit notice(tr("\KLYSTRALCJK8FD9\KLYSTRALCJK4E0D\KLYSTRALCJK662F\KLYSTRALCJK6709\KLYSTRALCJK6548\KLYSTRALCJK7684 Klystral \KLYSTRALCJK8BBE\KLYSTRALCJK7F6E\KLYSTRALCJK6587\KLYSTRALCJK4EF6。"), true); return;
    }
    const auto object = document.object();
    if (object.value(QStringLiteral("format")).toString() != QLatin1String("klystral-portable-settings")) {
        emit notice(tr("\KLYSTRALCJK8FD9\KLYSTRALCJK4E0D\KLYSTRALCJK662F\KLYSTRALCJK6709\KLYSTRALCJK6548\KLYSTRALCJK7684 Klystral \KLYSTRALCJK8BBE\KLYSTRALCJK7F6E\KLYSTRALCJK6587\KLYSTRALCJK4EF6。"), true); return;
    }
    if (object.value(QStringLiteral("schemaVersion")).toInt(-1) != 1) {
        emit notice(tr("\KLYSTRALCJK4E0D\KLYSTRALCJK652F\KLYSTRALCJK6301\KLYSTRALCJK6B64\KLYSTRALCJK8BBE\KLYSTRALCJK7F6E\KLYSTRALCJK6587\KLYSTRALCJK4EF6\KLYSTRALCJK7248\KLYSTRALCJK672C。"), true); return;
    }
    if (!object.value(QStringLiteral("settings")).isObject()) {
        emit notice(tr("\KLYSTRALCJK8FD9\KLYSTRALCJK4E0D\KLYSTRALCJK662F\KLYSTRALCJK6709\KLYSTRALCJK6548\KLYSTRALCJK7684 Klystral \KLYSTRALCJK8BBE\KLYSTRALCJK7F6E\KLYSTRALCJK6587\KLYSTRALCJK4EF6。"), true); return;
    }
    const auto incoming = object.value(QStringLiteral("settings")).toObject();
    QVariantMap accepted;
    int ignored = 0;
    for (auto it = incoming.begin(); it != incoming.end(); ++it) {
        if (portableSettingsKeys().contains(it.key())) accepted.insert(it.key(), it.value().toVariant());
        else ++ignored;
    }
    if (accepted.isEmpty()) { emit notice(tr("\KLYSTRALCJK6CA1\KLYSTRALCJK6709\KLYSTRALCJK53EF\KLYSTRALCJK5BFC\KLYSTRALCJK5165\KLYSTRALCJK7684\KLYSTRALCJK517C\KLYSTRALCJK5BB9\KLYSTRALCJK8BBE\KLYSTRALCJK7F6E。"), true); return; }
    QMessageBox preview(nullptr);
    preview.setWindowTitle(tr("\KLYSTRALCJK5BFC\KLYSTRALCJK5165\KLYSTRALCJK4FBF\KLYSTRALCJK643A\KLYSTRALCJK8BBE\KLYSTRALCJK7F6E"));
    preview.setText(tr("\KLYSTRALCJK6B64\KLYSTRALCJK6587\KLYSTRALCJK4EF6\KLYSTRALCJK5305\KLYSTRALCJK542B %1 \KLYSTRALCJK9879\KLYSTRALCJK517C\KLYSTRALCJK5BB9\KLYSTRALCJK8BBE\KLYSTRALCJK7F6E\KLYSTRALCJK548C %2 \KLYSTRALCJK9879\KLYSTRALCJK672A\KLYSTRALCJK77E5\KLYSTRALCJK8BBE\KLYSTRALCJK7F6E。\KLYSTRALCJK5BFC\KLYSTRALCJK5165\KLYSTRALCJK4F1A\KLYSTRALCJK66FF\KLYSTRALCJK6362\KLYSTRALCJK5339\KLYSTRALCJK914D\KLYSTRALCJK7684\KLYSTRALCJK5E94\KLYSTRALCJK7528\KLYSTRALCJK504F\KLYSTRALCJK597D\KLYSTRALCJK8BBE\KLYSTRALCJK7F6E；\KLYSTRALCJK90E8\KLYSTRALCJK5206\KLYSTRALCJK66F4\KLYSTRALCJK6539\KLYSTRALCJK53EF\KLYSTRALCJK80FD\KLYSTRALCJK9700\KLYSTRALCJK8981\KLYSTRALCJK91CD\KLYSTRALCJK65B0\KLYSTRALCJK542F\KLYSTRALCJK52A8。\KLYSTRALCJK5C55\KLYSTRALCJK5F00\KLYSTRALCJK8BE6\KLYSTRALCJK7EC6\KLYSTRALCJK4FE1\KLYSTRALCJK606F\KLYSTRALCJK53EF\KLYSTRALCJK67E5\KLYSTRALCJK770B\KLYSTRALCJK5C06\KLYSTRALCJK5E94\KLYSTRALCJK7528\KLYSTRALCJK7684\KLYSTRALCJK8BBE\KLYSTRALCJK7F6E\KLYSTRALCJK540D\KLYSTRALCJK79F0。\KLYSTRALCJK8981\KLYSTRALCJK7EE7\KLYSTRALCJK7EED\KLYSTRALCJK5417？")
        .arg(accepted.size()).arg(ignored));
    QStringList previewKeys;
    for (auto it = accepted.begin(); it != accepted.end(); ++it) previewKeys.push_back(it.key());
    preview.setDetailedText(previewKeys.join(QLatin1Char('\n')));
    preview.setStandardButtons(QMessageBox::Yes | QMessageBox::Cancel);
    preview.setDefaultButton(QMessageBox::Cancel);
    if (preview.exec() != QMessageBox::Yes) return;

    const auto previous = impl_->prefs;
    QStringList applied;
    for (auto it = accepted.begin(); it != accepted.end(); ++it) {
        if (!setPreference(it.key(), it.value())) {
            impl_->prefs = previous;
            impl_->savePrefs();
            for (const auto& key : applied) applyPreference(key);
            emit preferencesChanged();
            emit notice(tr("\KLYSTRALCJK8BBE\KLYSTRALCJK7F6E\KLYSTRALCJK5BFC\KLYSTRALCJK5165\KLYSTRALCJK5931\KLYSTRALCJK8D25，\KLYSTRALCJK5DF2\KLYSTRALCJK6062\KLYSTRALCJK590D\KLYSTRALCJK539F\KLYSTRALCJK6709\KLYSTRALCJK504F\KLYSTRALCJK597D\KLYSTRALCJK8BBE\KLYSTRALCJK7F6E。"), true);
            return;
        }
        applied.push_back(it.key());
    }
    emit preferencesChanged();
    emit notice(tr("\KLYSTRALCJK4FBF\KLYSTRALCJK643A\KLYSTRALCJK8BBE\KLYSTRALCJK7F6E\KLYSTRALCJK5BFC\KLYSTRALCJK5165\KLYSTRALCJK5B8C\KLYSTRALCJK6210。"), false);
}

void QmlPlayerBridge::exportPresetLibraryDialog() {
    auto& library = impl_->facade.presets();
    if (std::none_of(library.entries().begin(), library.entries().end(), [](const auto& entry) { return !entry.builtin; })) {
        emit notice(tr("\KLYSTRALCJK6CA1\KLYSTRALCJK6709\KLYSTRALCJK53EF\KLYSTRALCJK5BFC\KLYSTRALCJK51FA\KLYSTRALCJK7684\KLYSTRALCJK81EA\KLYSTRALCJK5B9A\KLYSTRALCJK4E49\KLYSTRALCJK9884\KLYSTRALCJK8BBE。"), true);
        return;
    }
    const QString path = QFileDialog::getSaveFileName(nullptr, tr("\KLYSTRALCJK5BFC\KLYSTRALCJK51FA\KLYSTRALCJK5168\KLYSTRALCJK90E8\KLYSTRALCJK81EA\KLYSTRALCJK5B9A\KLYSTRALCJK4E49\KLYSTRALCJK9884\KLYSTRALCJK8BBE"),
        QStringLiteral("Klystral-presets.klystral-presets"), tr("Klystral preset library (*.klystral-presets)"));
    if (path.isEmpty()) return;
    if (!library.exportLibrary(std::filesystem::path(wideOf(path)))) {
        emit notice(tr("\KLYSTRALCJK5BFC\KLYSTRALCJK51FA\KLYSTRALCJK5931\KLYSTRALCJK8D25：%1").arg(uiText(library.error())), true);
        return;
    }
    emit notice(tr("\KLYSTRALCJK9884\KLYSTRALCJK8BBE\KLYSTRALCJK5E93\KLYSTRALCJK5DF2\KLYSTRALCJK5BFC\KLYSTRALCJK51FA\KLYSTRALCJK5230：%1").arg(QDir::toNativeSeparators(path)), false);
}

void QmlPlayerBridge::importPresetLibraryDialog() {
    const QString path = QFileDialog::getOpenFileName(nullptr, tr("\KLYSTRALCJK5BFC\KLYSTRALCJK5165\KLYSTRALCJK9884\KLYSTRALCJK8BBE\KLYSTRALCJK5E93"), QString(),
        tr("Klystral preset libraries (*.klystral-presets);;All files (*)"));
    if (path.isEmpty()) return;

    engine::PresetLibrary incoming(std::filesystem::path(wideOf(path)));
    incoming.setIncludeBuiltins(false);
    if (!incoming.loadExternalFile(std::filesystem::path(wideOf(path)))) {
        emit notice(tr("\KLYSTRALCJK8BFB\KLYSTRALCJK53D6\KLYSTRALCJK9884\KLYSTRALCJK8BBE\KLYSTRALCJK5E93\KLYSTRALCJK5931\KLYSTRALCJK8D25：%1").arg(uiText(incoming.error())), true);
        return;
    }
    const auto& imported = incoming.entries();
    if (imported.empty()) {
        emit notice(tr("\KLYSTRALCJK9884\KLYSTRALCJK8BBE\KLYSTRALCJK5E93\KLYSTRALCJK4E2D\KLYSTRALCJK6CA1\KLYSTRALCJK6709\KLYSTRALCJK81EA\KLYSTRALCJK5B9A\KLYSTRALCJK4E49\KLYSTRALCJK9884\KLYSTRALCJK8BBE。"), true);
        return;
    }
    auto& library = impl_->facade.presets();
    if (library.entries().size() + imported.size() > 64) {
        emit notice(tr("\KLYSTRALCJK9884\KLYSTRALCJK8BBE\KLYSTRALCJK5E93\KLYSTRALCJK5BB9\KLYSTRALCJK91CF\KLYSTRALCJK4E0D\KLYSTRALCJK8DB3：\KLYSTRALCJK6700\KLYSTRALCJK591A\KLYSTRALCJK53EF\KLYSTRALCJK4FDD\KLYSTRALCJK5B58 64 \KLYSTRALCJK4E2A\KLYSTRALCJK9884\KLYSTRALCJK8BBE。"), true);
        return;
    }
    const auto conflicts = std::count_if(imported.begin(), imported.end(), [&library](const auto& entry) {
        return std::any_of(library.entries().begin(), library.entries().end(), [&entry](const auto& existing) {
            return existing.name == entry.name;
        });
    });
    const auto answer = QMessageBox::question(nullptr, tr("\KLYSTRALCJK5BFC\KLYSTRALCJK5165\KLYSTRALCJK9884\KLYSTRALCJK8BBE\KLYSTRALCJK5E93"),
        tr("\KLYSTRALCJK6B64\KLYSTRALCJK6587\KLYSTRALCJK4EF6\KLYSTRALCJK5305\KLYSTRALCJK542B %1 \KLYSTRALCJK4E2A\KLYSTRALCJK81EA\KLYSTRALCJK5B9A\KLYSTRALCJK4E49\KLYSTRALCJK9884\KLYSTRALCJK8BBE，\KLYSTRALCJK5176\KLYSTRALCJK4E2D %2 \KLYSTRALCJK4E2A\KLYSTRALCJK540D\KLYSTRALCJK79F0\KLYSTRALCJK4E0E\KLYSTRALCJK73B0\KLYSTRALCJK6709\KLYSTRALCJK9884\KLYSTRALCJK8BBE\KLYSTRALCJK51B2\KLYSTRALCJK7A81。\KLYSTRALCJK5BFC\KLYSTRALCJK5165\KLYSTRALCJK4F1A\KLYSTRALCJK4FDD\KLYSTRALCJK7559\KLYSTRALCJK73B0\KLYSTRALCJK6709\KLYSTRALCJK9884\KLYSTRALCJK8BBE，\KLYSTRALCJK5E76\KLYSTRALCJK4E3A\KLYSTRALCJK51B2\KLYSTRALCJK7A81\KLYSTRALCJK540D\KLYSTRALCJK79F0\KLYSTRALCJK6DFB\KLYSTRALCJK52A0\KLYSTRALCJK7F16\KLYSTRALCJK53F7。\KLYSTRALCJK7EE7\KLYSTRALCJK7EED\KLYSTRALCJK5417？")
            .arg(qulonglong(imported.size())).arg(qulonglong(conflicts)),
        QMessageBox::Yes | QMessageBox::Cancel, QMessageBox::Cancel);
    if (answer != QMessageBox::Yes) return;

    size_t added = 0, renamed = 0;
    if (!library.mergeFrom(incoming, added, renamed)) {
        emit notice(tr("\KLYSTRALCJK5BFC\KLYSTRALCJK5165\KLYSTRALCJK5931\KLYSTRALCJK8D25：%1").arg(uiText(library.error())), true);
        return;
    }
    emit presetsChanged();
    emit notice(tr("\KLYSTRALCJK5DF2\KLYSTRALCJK5BFC\KLYSTRALCJK5165 %1 \KLYSTRALCJK4E2A\KLYSTRALCJK9884\KLYSTRALCJK8BBE；%2 \KLYSTRALCJK4E2A\KLYSTRALCJK91CD\KLYSTRALCJK540D\KLYSTRALCJK9879\KLYSTRALCJK5DF2\KLYSTRALCJK81EA\KLYSTRALCJK52A8\KLYSTRALCJK7F16\KLYSTRALCJK53F7。")
        .arg(qulonglong(added)).arg(qulonglong(renamed)), false);
}

''')


def read(root: Path, relative: str) -> str:
    path = root / relative
    if not path.is_file():
        raise RuntimeError(f"Required source file missing: {relative}")
    return path.read_text(encoding="utf-8")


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
    patch_once(root, "include/veyra/engine/PresetLibrary.h",
        "    bool exportEntry(size_t index, const std::filesystem::path& target);\n    bool importFile(const std::filesystem::path& source, std::wstring& nameOut);",
        "    bool loadExternalFile(const std::filesystem::path& source);\n"
        "    bool exportEntry(size_t index, const std::filesystem::path& target);\n"
        "    // Export validated custom presets; merge never replaces local entries.\n"
        "    bool exportLibrary(const std::filesystem::path& target);\n"
        "    bool mergeFrom(const PresetLibrary& incoming, size_t& added, size_t& renamed);\n"
        "    // KLYSTRAL_PRESET_LIBRARY_BACKUP_API\n"
        "    bool importFile(const std::filesystem::path& source, std::wstring& nameOut);",
        "KLYSTRAL_PRESET_LIBRARY_BACKUP_API")
    patch_once(root, "src/engine/PresetLibrary.cpp", "bool PresetLibrary::importFile(",
        LIBRARY_CODE + "bool PresetLibrary::importFile(", "KLYSTRAL_PRESET_LIBRARY_BACKUP_EXPORT")
    patch_once(root, "src/engine/PresetLibrary.cpp", "bool PresetLibrary::exportEntry(",
        LOAD_EXTERNAL_CODE + "bool PresetLibrary::exportEntry(", "KLYSTRAL_PRESET_LIBRARY_BACKUP_LOAD_EXTERNAL")
    patch_once(root, "include/veyra/ui/QmlPlayerBridge.h",
        "    Q_INVOKABLE bool exportPreset(int index, const QString& path);",
        "    Q_INVOKABLE bool exportPreset(int index, const QString& path);\n"
        "    Q_INVOKABLE void exportPortableSettingsDialog();\n"
        "    Q_INVOKABLE void importPortableSettingsDialog();\n"
        "    Q_INVOKABLE void exportPresetLibraryDialog();\n"
        "    Q_INVOKABLE void importPresetLibraryDialog();\n"
        "    // KLYSTRAL_PRESET_LIBRARY_BACKUP_BRIDGE_API",
        "KLYSTRAL_PRESET_LIBRARY_BACKUP_BRIDGE_API")
    patch_once(root, "src/ui/bridge/Preferences.cpp", "#include <QWindow>",
        "#include <QWindow>\n#include <QMessageBox> // KLYSTRAL_PRESET_LIBRARY_BACKUP_MESSAGEBOX\n"
        "#include <QJsonDocument>\n#include <QJsonObject>\n#include <QSaveFile>\n"
        "#include <QJsonParseError>\n#include <QFile>\n#include <QFileDialog>\n#include <QDir>",
        "KLYSTRAL_PRESET_LIBRARY_BACKUP_MESSAGEBOX")
    patch_once(root, "src/ui/bridge/Preferences.cpp", "QString QmlPlayerBridge::liveOpeningText() const {",
        BRIDGE_CODE + "QString QmlPlayerBridge::liveOpeningText() const {", "KLYSTRAL_PRESET_LIBRARY_BACKUP_BRIDGE")
    patch_once(root, "qml/Veyra/ManagePresetsDialog.qml",
        "        Text {\n            visible: presetRows.count === 0",
        '''        Text {
            // KLYSTRAL_PRESET_LIBRARY_BACKUP_UI
            Layout.fillWidth: true
            text: qsTr("\u5907\u4EFD\u6216\u5408\u5E76\u6240\u6709\u81EA\u5B9A\u4E49\u9884\u8BBE。\u6587\u4EF6\u53EA\u5305\u542B\u9884\u8BBE\u8BBE\u7F6E，\u4E0D\u5305\u542B\u5A92\u4F53\u6216\u8FD0\u884C\u7EC4\u4EF6。")
            color: Theme.t3
            font.family: Theme.fontUi
            font.pixelSize: Theme.fsSmall
            wrapMode: Text.WordWrap
        }
        RowLayout {
            Layout.fillWidth: true
            VButton { objectName: "preset-library-export"; text: qsTr("\u5BFC\u51FA\u5168\u90E8"); onClicked: veyra.exportPresetLibraryDialog() }
            VButton { objectName: "preset-library-import"; text: qsTr("\u5BFC\u5165\u9884\u8BBE\u5E93"); onClicked: veyra.importPresetLibraryDialog() }
        }
        Text {
            // KLYSTRAL_PORTABLE_SETTINGS_BACKUP_UI
            Layout.fillWidth: true
            text: qsTr("\u4FBF\u643A\u8BBE\u7F6E\u5907\u4EFD\u4EC5\u5305\u542B\u5E94\u7528\u504F\u597D\u8BBE\u7F6E，\u4E0D\u5305\u542B\u9884\u8BBE、\u5A92\u4F53、\u6587\u4EF6\u8DEF\u5F84、\u8BBE\u5907\u6807\u8BC6、\u51ED\u636E\u6216\u8FD0\u884C\u7EC4\u4EF6。")
            color: Theme.t3
            font.family: Theme.fontUi
            font.pixelSize: Theme.fsSmall
            wrapMode: Text.WordWrap
        }
        RowLayout {
            Layout.fillWidth: true
            VButton { objectName: "portable-settings-export"; text: qsTr("\u5BFC\u51FA\u4FBF\u643A\u8BBE\u7F6E"); onClicked: veyra.exportPortableSettingsDialog() }
            VButton { objectName: "portable-settings-import"; text: qsTr("\u5BFC\u5165\u4FBF\u643A\u8BBE\u7F6E"); onClicked: veyra.importPortableSettingsDialog() }
        }
        Text {
            visible: presetRows.count === 0''',
        "KLYSTRAL_PRESET_LIBRARY_BACKUP_UI")
    upsert_catalog(root)


def verify(root: Path) -> bool:
    header = read(root, "include/veyra/engine/PresetLibrary.h")
    library = read(root, "src/engine/PresetLibrary.cpp")
    bridge = read(root, "src/ui/bridge/Preferences.cpp")
    qml = read(root, "qml/Veyra/ManagePresetsDialog.qml")
    catalog = json.loads(read(root, "i18n/catalog.json"))
    entries = {entry.get("zh"): entry for entry in catalog.get("entries", [])}
    checks = {
        "bulk backup excludes built-in presets and validates output":
            "exportLibrary(const std::filesystem::path& target)" in header and
            "KLYSTRAL_PRESET_LIBRARY_BACKUP_EXPORT" in library and "if (entry.builtin) continue;" in library and
            "MoveFileExW(temporary.c_str(), target.c_str(), MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH)" in library,
        "bulk import merges without overwriting existing presets":
            "mergeFrom(const PresetLibrary& incoming" in header and "KLYSTRAL_PRESET_LIBRARY_BACKUP_MERGE" in library and
            "entries_ = previousEntries;" in library and "entry.name = candidate;" in library,
        "import preview, exact-file parsing, and capacity guard are wired":
            "QMessageBox::question" in bridge and "library.entries().size() + imported.size() > 64" in bridge and
            "incoming.loadExternalFile" in bridge and "loadExternalFile(const std::filesystem::path& source)" in header,
        "preset manager exposes backup and import actions":
            "preset-library-export" in qml and "preset-library-import" in qml and
            "veyra.exportPresetLibraryDialog()" in qml and "veyra.importPresetLibraryDialog()" in qml,
        "portable preference backup is versioned, allowlisted, and previewed":
            "portable-settings-export" in qml and "portable-settings-import" in qml and
            "KLYSTRAL_PORTABLE_SETTINGS_BACKUP_UI" in qml and
            "klystral-portable-settings" in bridge and "schemaVersion" in bridge and
            "portableSettingsKeys()" in bridge and "QMessageBox::question" in bridge and
            "impl_->prefs = previous;" in bridge,
        "all UI strings have full translations": all(
            item["zh"] in entries and all(entries[item["zh"]].get(lang) for lang in
                ("zh-TW", "en", "ja", "ko", "es", "fr", "de", "pt-BR", "ru"))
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
