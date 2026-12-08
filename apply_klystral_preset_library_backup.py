#!/usr/bin/env python3
"""Add privacy-safe portable settings backup and custom preset library merge."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


TRANSLATIONS = [
    {
        "zh": "备份或合并所有自定义预设。文件只包含预设设置，不包含媒体或运行组件。",
        "src": "qml/Veyra/ManagePresetsDialog.qml",
        "zh-TW": "備份或合併所有自訂預設。檔案只包含預設設定，不包含媒體或執行元件。",
        "en": "Back up or merge all custom presets. Files contain preset settings only, not media or runtime components.",
        "ja": "すべてのカスタムプリセットをバックアップまたは統合します。ファイルにはプリセット設定のみが含まれ、メディアやランタイムは含まれません。",
        "ko": "모든 사용자 지정 프리셋을 백업하거나 병합합니다. 파일에는 프리셋 설정만 포함되며 미디어나 런타임 구성 요소는 포함되지 않습니다.",
        "es": "Haz una copia o combina todos los ajustes personalizados. Los archivos solo incluyen ajustes, no medios ni componentes de ejecución.",
        "fr": "Sauvegardez ou fusionnez tous les préréglages personnalisés. Les fichiers ne contiennent que les réglages, sans média ni composant d’exécution.",
        "de": "Sichere oder führe alle benutzerdefinierten Voreinstellungen zusammen. Die Dateien enthalten nur Voreinstellungen, keine Medien oder Laufzeitkomponenten.",
        "pt-BR": "Faça backup ou combine todas as predefinições personalizadas. Os arquivos contêm apenas configurações, sem mídia ou componentes de runtime.",
        "ru": "Создайте резервную копию или объедините пользовательские пресеты. Файлы содержат только настройки пресетов, без медиа и компонентов среды выполнения.",
    },
    {
        "zh": "导出全部",
        "src": "qml/Veyra/ManagePresetsDialog.qml",
        "zh-TW": "全部匯出", "en": "Export all", "ja": "すべてエクスポート", "ko": "모두 내보내기",
        "es": "Exportar todo", "fr": "Tout exporter", "de": "Alle exportieren", "pt-BR": "Exportar tudo", "ru": "Экспортировать все",
    },
    {
        "zh": "导入预设库",
        "src": "qml/Veyra/ManagePresetsDialog.qml",
        "zh-TW": "匯入預設庫", "en": "Import library", "ja": "ライブラリをインポート", "ko": "라이브러리 가져오기",
        "es": "Importar biblioteca", "fr": "Importer la bibliothèque", "de": "Bibliothek importieren",
        "pt-BR": "Importar biblioteca", "ru": "Импортировать библиотеку",
    },
    {
        "zh": "导出全部自定义预设",
        "src": "src/ui/bridge/Preferences.cpp",
        "zh-TW": "匯出所有自訂預設", "en": "Back up all custom presets", "ja": "すべてのカスタムプリセットをバックアップ",
        "ko": "모든 사용자 지정 프리셋 백업", "es": "Respaldar todos los ajustes personalizados",
        "fr": "Sauvegarder tous les préréglages personnalisés", "de": "Alle benutzerdefinierten Voreinstellungen sichern",
        "pt-BR": "Fazer backup de todas as predefinições personalizadas", "ru": "Создать резервную копию пользовательских пресетов",
    },
    {
        "zh": "没有可导出的自定义预设。",
        "src": "src/ui/bridge/Preferences.cpp",
        "zh-TW": "沒有可匯出的自訂預設。", "en": "There are no custom presets to export.",
        "ja": "エクスポートできるカスタムプリセットがありません。", "ko": "내보낼 사용자 지정 프리셋이 없습니다.",
        "es": "No hay ajustes personalizados para exportar.", "fr": "Aucun préréglage personnalisé à exporter.",
        "de": "Es gibt keine benutzerdefinierten Voreinstellungen zum Exportieren.", "pt-BR": "Não há predefinições personalizadas para exportar.",
        "ru": "Нет пользовательских пресетов для экспорта.",
    },
    {
        "zh": "读取预设库失败：%1",
        "src": "src/ui/bridge/Preferences.cpp",
        "zh-TW": "讀取預設庫失敗：%1", "en": "Could not read preset library: %1",
        "ja": "プリセットライブラリを読み込めませんでした: %1", "ko": "프리셋 라이브러리를 읽을 수 없습니다: %1",
        "es": "No se pudo leer la biblioteca de ajustes: %1", "fr": "Impossible de lire la bibliothèque de préréglages : %1",
        "de": "Voreinstellungsbibliothek konnte nicht gelesen werden: %1", "pt-BR": "Não foi possível ler a biblioteca de predefinições: %1",
        "ru": "Не удалось прочитать библиотеку пресетов: %1",
    },
    {
        "zh": "此文件包含 %1 个自定义预设，其中 %2 个名称与现有预设冲突。导入会保留现有预设，并为冲突名称添加编号。继续吗？",
        "src": "src/ui/bridge/Preferences.cpp",
        "zh-TW": "此檔案包含 %1 個自訂預設，其中 %2 個名稱與現有預設衝突。匯入會保留現有預設，並為衝突名稱加上編號。要繼續嗎？",
        "en": "This file contains %1 custom presets; %2 names conflict with existing presets. Import keeps existing presets and numbers the conflicting names. Continue?",
        "ja": "このファイルにはカスタムプリセットが %1 件あり、そのうち %2 件の名前が既存のプリセットと重複しています。既存の項目は保持され、重複する名前には番号が付きます。続行しますか？",
        "ko": "이 파일에는 사용자 지정 프리셋 %1개가 있으며, 그중 %2개의 이름이 기존 프리셋과 겹칩니다. 기존 항목은 유지되고 겹치는 이름에는 번호가 추가됩니다. 계속할까요?",
        "es": "Este archivo contiene %1 ajustes personalizados; %2 nombres coinciden con los existentes. Se conservarán los actuales y se numerarán los nombres en conflicto. ¿Continuar?",
        "fr": "Ce fichier contient %1 préréglages personnalisés, dont %2 noms en conflit avec l’existant. Les préréglages actuels seront conservés et les noms en conflit seront numérotés. Continuer ?",
        "de": "Diese Datei enthält %1 benutzerdefinierte Voreinstellungen; %2 Namen stimmen mit vorhandenen überein. Vorhandene bleiben erhalten, Konflikte werden nummeriert. Fortfahren?",
        "pt-BR": "Este arquivo contém %1 predefinições personalizadas; %2 nomes coincidem com os existentes. As atuais serão mantidas e os conflitos receberão números. Continuar?",
        "ru": "В файле %1 пользовательских пресетов; имена %2 совпадают с существующими. Текущие пресеты сохранятся, совпадения будут пронумерованы. Продолжить?",
    },
    {
        "zh": "预设库容量不足：最多可保存 64 个预设。",
        "src": "src/ui/bridge/Preferences.cpp",
        "zh-TW": "預設庫容量不足：最多可儲存 64 個預設。",
        "en": "Not enough preset library space. The limit is 64 presets.",
        "ja": "プリセットライブラリの空き容量が不足しています。上限は 64 件です。",
        "ko": "프리셋 라이브러리 공간이 부족합니다. 최대 64개까지 저장할 수 있습니다.",
        "es": "No hay espacio suficiente en la biblioteca. El límite es de 64 ajustes.",
        "fr": "Espace insuffisant dans la bibliothèque. La limite est de 64 préréglages.",
        "de": "Nicht genügend Platz in der Bibliothek. Das Limit beträgt 64 Voreinstellungen.",
        "pt-BR": "Não há espaço suficiente na biblioteca. O limite é de 64 predefinições.",
        "ru": "Недостаточно места в библиотеке. Лимит — 64 пресета.",
    },
    {
        "zh": "当前预设库损坏，已拒绝导入",
        "src": "src/engine/PresetLibrary.cpp",
        "zh-TW": "目前的預設庫已損毀，拒絕匯入", "en": "The current preset library is damaged; import was rejected",
        "ja": "現在のプリセットライブラリが破損しているため、インポートを拒否しました。", "ko": "현재 프리셋 라이브러리가 손상되어 가져오기를 거부했습니다.",
        "es": "La biblioteca actual está dañada; se rechazó la importación.", "fr": "La bibliothèque actuelle est endommagée ; l’importation a été refusée.",
        "de": "Die aktuelle Voreinstellungsbibliothek ist beschädigt; der Import wurde abgelehnt.",
        "pt-BR": "A biblioteca atual está corrompida; a importação foi recusada.", "ru": "Текущая библиотека повреждена; импорт отклонен.",
    },
    {
        "zh": "已导入 %1 个预设；%2 个重名项已自动编号。",
        "src": "src/ui/bridge/Preferences.cpp",
        "zh-TW": "已匯入 %1 個預設；%2 個同名項目已自動加上編號。",
        "en": "Imported %1 presets; %2 conflicting names were numbered automatically.",
        "ja": "プリセットを %1 件インポートしました。名前の重複した %2 件には自動で番号を付けました。",
        "ko": "프리셋 %1개를 가져왔습니다. 이름이 겹친 %2개 항목에는 자동으로 번호를 붙였습니다.",
        "es": "Se importaron %1 ajustes; se añadieron números automáticamente a %2 nombres repetidos.",
        "fr": "%1 préréglages importés ; %2 noms en conflit ont été numérotés automatiquement.",
        "de": "%1 Voreinstellungen importiert; %2 doppelte Namen wurden automatisch nummeriert.",
        "pt-BR": "%1 predefinições importadas; %2 nomes repetidos foram numerados automaticamente.",
        "ru": "Импортировано пресетов: %1. Совпадающие имена автоматически пронумерованы: %2.",
    },
    {
        "zh": "预设库已导出到：%1",
        "src": "src/ui/bridge/Preferences.cpp",
        "zh-TW": "預設庫已匯出至：%1", "en": "Preset library exported to: %1",
        "ja": "プリセットライブラリをエクスポートしました: %1", "ko": "프리셋 라이브러리를 내보냈습니다: %1",
        "es": "Biblioteca de ajustes exportada a: %1", "fr": "Bibliothèque de préréglages exportée vers : %1",
        "de": "Voreinstellungsbibliothek exportiert nach: %1", "pt-BR": "Biblioteca de predefinições exportada para: %1",
        "ru": "Библиотека пресетов экспортирована в: %1",
    },
    {
        "zh": "预设库中没有自定义预设。",
        "src": "src/ui/bridge/Preferences.cpp",
        "zh-TW": "預設庫中沒有自訂預設。", "en": "This library has no custom presets.",
        "ja": "このライブラリにカスタムプリセットはありません。", "ko": "이 라이브러리에 사용자 지정 프리셋이 없습니다.",
        "es": "Esta biblioteca no contiene ajustes personalizados.", "fr": "Cette bibliothèque ne contient aucun préréglage personnalisé.",
        "de": "Diese Bibliothek enthält keine benutzerdefinierten Voreinstellungen.", "pt-BR": "Esta biblioteca não contém predefinições personalizadas.",
        "ru": "В этой библиотеке нет пользовательских пресетов.",
    },
    {
        "zh": "不是 Klystral 预设库",
        "src": "src/engine/PresetLibrary.cpp",
        "zh-TW": "不是 Klystral 預設庫", "en": "This is not a Klystral preset library",
        "ja": "Klystral のプリセットライブラリではありません。", "ko": "Klystral 프리셋 라이브러리가 아닙니다.",
        "es": "No es una biblioteca de ajustes de Klystral.", "fr": "Ce fichier n’est pas une bibliothèque de préréglages Klystral.",
        "de": "Dies ist keine Klystral-Voreinstellungsbibliothek.", "pt-BR": "Este arquivo não é uma biblioteca de predefinições do Klystral.",
        "ru": "Это не библиотека пресетов Klystral.",
    },
    {
        "zh": "导出目标不能是当前预设库",
        "src": "src/engine/PresetLibrary.cpp",
        "zh-TW": "匯出目標不能是目前的預設庫", "en": "The export target cannot be the active preset library",
        "ja": "現在使用中のプリセットライブラリにはエクスポートできません。", "ko": "현재 프리셋 라이브러리를 내보내기 대상으로 사용할 수 없습니다.",
        "es": "La biblioteca activa no puede ser el destino de exportación.", "fr": "La bibliothèque active ne peut pas être la cible de l’exportation.",
        "de": "Die aktive Voreinstellungsbibliothek kann nicht als Exportziel verwendet werden.",
        "pt-BR": "A biblioteca ativa não pode ser o destino da exportação.", "ru": "Нельзя экспортировать поверх активной библиотеки пресетов.",
    },
    {
        "zh": "预设库无法编码",
        "src": "src/engine/PresetLibrary.cpp",
        "zh-TW": "無法編碼預設庫", "en": "The preset library could not be encoded",
        "ja": "プリセットライブラリをエンコードできませんでした。", "ko": "프리셋 라이브러리를 인코딩할 수 없습니다.",
        "es": "No se pudo codificar la biblioteca de ajustes.", "fr": "Impossible d’encoder la bibliothèque de préréglages.",
        "de": "Die Voreinstellungsbibliothek konnte nicht codiert werden.", "pt-BR": "Não foi possível codificar a biblioteca de predefinições.",
        "ru": "Не удалось закодировать библиотеку пресетов.",
    },
    {
        "zh": "导出文件无法写入",
        "src": "src/engine/PresetLibrary.cpp",
        "zh-TW": "無法寫入匯出檔案", "en": "The export file could not be written",
        "ja": "エクスポートファイルに書き込めませんでした。", "ko": "내보내기 파일에 쓸 수 없습니다.",
        "es": "No se pudo escribir el archivo exportado.", "fr": "Impossible d’écrire le fichier exporté.",
        "de": "Die Exportdatei konnte nicht geschrieben werden.", "pt-BR": "Não foi possível gravar o arquivo exportado.",
        "ru": "Не удалось записать файл экспорта.",
    },
    {
        "zh": "导出文件无法替换",
        "src": "src/engine/PresetLibrary.cpp",
        "zh-TW": "無法取代匯出檔案", "en": "The existing export file could not be replaced",
        "ja": "既存のエクスポートファイルを置き換えられませんでした。", "ko": "기존 내보내기 파일을 교체할 수 없습니다.",
        "es": "No se pudo reemplazar el archivo exportado existente.", "fr": "Impossible de remplacer le fichier exporté existant.",
        "de": "Die vorhandene Exportdatei konnte nicht ersetzt werden.", "pt-BR": "Não foi possível substituir o arquivo exportado existente.",
        "ru": "Не удалось заменить существующий файл экспорта.",
    },
    {
        "zh": "预设库容量不足，最多可保存 64 个预设",
        "src": "src/engine/PresetLibrary.cpp",
        "zh-TW": "預設庫空間不足，最多可儲存 64 個預設", "en": "Not enough room in the preset library; the limit is 64 presets",
        "ja": "プリセットライブラリの空き容量が不足しています。上限は 64 件です。", "ko": "프리셋 라이브러리 공간이 부족합니다. 최대 64개까지 저장할 수 있습니다.",
        "es": "No hay espacio suficiente en la biblioteca; el límite es de 64 ajustes.", "fr": "Espace insuffisant dans la bibliothèque ; la limite est de 64 préréglages.",
        "de": "Nicht genügend Platz in der Bibliothek; das Limit beträgt 64 Voreinstellungen.",
        "pt-BR": "Não há espaço suficiente na biblioteca; o limite é de 64 predefinições.", "ru": "Недостаточно места в библиотеке; лимит — 64 пресета.",
    },
    {
        "zh": "预设名称冲突无法解决",
        "src": "src/engine/PresetLibrary.cpp",
        "zh-TW": "無法解決預設名稱衝突", "en": "A preset name conflict could not be resolved",
        "ja": "プリセット名の重複を解決できませんでした。", "ko": "프리셋 이름 충돌을 해결할 수 없습니다.",
        "es": "No se pudo resolver un conflicto de nombres de ajustes.", "fr": "Impossible de résoudre un conflit de noms de préréglages.",
        "de": "Ein Namenskonflikt bei Voreinstellungen konnte nicht gelöst werden.",
        "pt-BR": "Não foi possível resolver um conflito de nomes de predefinição.", "ru": "Не удалось разрешить конфликт имен пресетов.",
    },
    {
        "zh": "导出便携设置", "src": "qml/Veyra/ManagePresetsDialog.qml",
        "zh-TW": "匯出可攜式設定", "en": "Export portable settings", "ja": "ポータブル設定をエクスポート",
        "ko": "휴대용 설정 내보내기", "es": "Exportar configuración portátil", "fr": "Exporter les paramètres portables",
        "de": "Portable Einstellungen exportieren", "pt-BR": "Exportar configurações portáteis", "ru": "Экспортировать переносимые настройки",
    },
    {
        "zh": "导入便携设置", "src": "qml/Veyra/ManagePresetsDialog.qml",
        "zh-TW": "匯入可攜式設定", "en": "Import portable settings", "ja": "ポータブル設定をインポート",
        "ko": "휴대용 설정 가져오기", "es": "Importar configuración portátil", "fr": "Importer les paramètres portables",
        "de": "Portable Einstellungen importieren", "pt-BR": "Importar configurações portáteis", "ru": "Импортировать переносимые настройки",
    },
    {
        "zh": "便携设置备份仅包含应用偏好设置，不包含预设、媒体、文件路径、设备标识、凭据或运行组件。",
        "src": "qml/Veyra/ManagePresetsDialog.qml",
        "zh-TW": "可攜式設定備份僅包含應用程式偏好設定，不包含預設、媒體、檔案路徑、裝置識別碼、憑據或執行元件。",
        "en": "Portable settings backups contain app preferences only. They exclude presets, media, file paths, device IDs, credentials and runtime components.",
        "ja": "ポータブル設定のバックアップにはアプリの設定のみが含まれます。プリセット、メディア、ファイルパス、デバイス ID、認証情報、ランタイムは含まれません。",
        "ko": "휴대용 설정 백업에는 앱 환경설정만 포함됩니다. 프리셋, 미디어, 파일 경로, 장치 ID, 자격 증명 및 런타임 구성 요소는 제외됩니다.",
        "es": "Las copias portátiles solo incluyen preferencias de la aplicación. Excluyen ajustes, medios, rutas, ID de dispositivos, credenciales y runtimes.",
        "fr": "Les sauvegardes portables contiennent uniquement les préférences de l’application. Elles excluent préréglages, médias, chemins, identifiants d’appareil, identifiants de connexion et composants d’exécution.",
        "de": "Portable Sicherungen enthalten nur App-Einstellungen. Voreinstellungen, Medien, Dateipfade, Geräte-IDs, Zugangsdaten und Laufzeitkomponenten sind ausgeschlossen.",
        "pt-BR": "Backups portáteis incluem apenas preferências do app. Predefinições, mídia, caminhos, IDs de dispositivos, credenciais e runtimes são excluídos.",
        "ru": "Переносимые резервные копии содержат только параметры приложения. Пресеты, медиа, пути, идентификаторы устройств, учетные данные и компоненты среды выполнения исключены.",
    },
    {
        "zh": "此文件包含 %1 项兼容设置和 %2 项未知设置。导入会替换匹配的应用偏好设置；部分更改可能需要重新启动。展开详细信息可查看将应用的设置名称。要继续吗？",
        "src": "src/ui/bridge/Preferences.cpp",
        "zh-TW": "此檔案包含 %1 項相容設定和 %2 項未知設定。匯入會取代相符的應用程式偏好設定；部分變更可能需要重新啟動。展開詳細資訊可查看將套用的設定名稱。要繼續嗎？",
        "en": "This file contains %1 compatible settings and %2 unknown settings. Import replaces matching app preferences; some changes may require a restart. Expand Details to review the setting names. Continue?",
        "ja": "このファイルには互換設定が %1 件、未知の設定が %2 件含まれています。一致するアプリ設定が置き換わり、一部の変更には再起動が必要です。詳細を開いて設定名を確認してください。続行しますか？",
        "ko": "이 파일에는 호환 설정 %1개와 알 수 없는 설정 %2개가 있습니다. 일치하는 앱 환경설정이 바뀌며 일부 변경은 재시작이 필요합니다. 세부 정보를 펼쳐 설정 이름을 확인하세요. 계속할까요?",
        "es": "Este archivo contiene %1 ajustes compatibles y %2 desconocidos. Se reemplazarán las preferencias coincidentes; algunos cambios requieren reiniciar. Expande los detalles para revisar los nombres. ¿Continuar?",
        "fr": "Ce fichier contient %1 paramètres compatibles et %2 inconnus. Les préférences correspondantes seront remplacées ; certains changements nécessitent un redémarrage. Développez les détails pour vérifier les noms. Continuer ?",
        "de": "Diese Datei enthält %1 kompatible und %2 unbekannte Einstellungen. Übereinstimmende App-Einstellungen werden ersetzt; einige Änderungen erfordern einen Neustart. Klappen Sie die Details aus, um die Namen zu prüfen. Fortfahren?",
        "pt-BR": "Este arquivo contém %1 configurações compatíveis e %2 desconhecidas. As preferências correspondentes serão substituídas; algumas alterações exigem reinicialização. Expanda os detalhes para revisar os nomes. Continuar?",
        "ru": "Файл содержит совместимые настройки: %1, неизвестные настройки: %2. Соответствующие параметры будут заменены; некоторые изменения требуют перезапуска. Разверните подробности, чтобы проверить названия. Продолжить?",
    },
    {
        "zh": "这不是有效的 Klystral 设置文件。", "src": "src/ui/bridge/Preferences.cpp",
        "zh-TW": "這不是有效的 Klystral 設定檔。", "en": "This is not a valid Klystral settings file.",
        "ja": "有効な Klystral 設定ファイルではありません。", "ko": "올바른 Klystral 설정 파일이 아닙니다.",
        "es": "Este no es un archivo de configuración válido de Klystral.", "fr": "Ce fichier de paramètres Klystral n’est pas valide.",
        "de": "Dies ist keine gültige Klystral-Einstellungsdatei.", "pt-BR": "Este não é um arquivo de configurações válido do Klystral.",
        "ru": "Это недопустимый файл настроек Klystral.",
    },
    {
        "zh": "不支持此设置文件版本。", "src": "src/ui/bridge/Preferences.cpp",
        "zh-TW": "不支援此設定檔版本。", "en": "This settings file version is not supported.",
        "ja": "この設定ファイルのバージョンはサポートされていません。", "ko": "이 설정 파일 버전은 지원되지 않습니다.",
        "es": "Esta versión del archivo de configuración no es compatible.", "fr": "Cette version du fichier de paramètres n’est pas prise en charge.",
        "de": "Diese Version der Einstellungsdatei wird nicht unterstützt.", "pt-BR": "Esta versão do arquivo de configurações não é compatível.",
        "ru": "Эта версия файла настроек не поддерживается.",
    },
    {
        "zh": "没有可导入的兼容设置。", "src": "src/ui/bridge/Preferences.cpp",
        "zh-TW": "沒有可匯入的相容設定。", "en": "No compatible settings were found to import.",
        "ja": "インポートできる互換設定が見つかりません。", "ko": "가져올 수 있는 호환 설정이 없습니다.",
        "es": "No se encontraron ajustes compatibles para importar.", "fr": "Aucun paramètre compatible à importer n’a été trouvé.",
        "de": "Es wurden keine kompatiblen Einstellungen zum Import gefunden.", "pt-BR": "Nenhuma configuração compatível foi encontrada para importar.",
        "ru": "Не найдено совместимых настроек для импорта.",
    },
    {
        "zh": "设置导入失败，已恢复原有偏好设置。", "src": "src/ui/bridge/Preferences.cpp",
        "zh-TW": "設定匯入失敗，已還原原有偏好設定。", "en": "Settings import failed; the original preferences were restored.",
        "ja": "設定のインポートに失敗したため、元の設定を復元しました。", "ko": "설정을 가져오지 못해 기존 환경설정을 복원했습니다.",
        "es": "No se pudieron importar los ajustes; se restauraron las preferencias originales.",
        "fr": "L’importation des paramètres a échoué ; les préférences d’origine ont été restaurées.",
        "de": "Der Import ist fehlgeschlagen; die ursprünglichen Einstellungen wurden wiederhergestellt.",
        "pt-BR": "Falha ao importar as configurações; as preferências originais foram restauradas.",
        "ru": "Не удалось импортировать настройки; исходные параметры восстановлены.",
    },
    {
        "zh": "便携设置已导出到：%1", "src": "src/ui/bridge/Preferences.cpp",
        "zh-TW": "可攜式設定已匯出至：%1", "en": "Portable settings exported to: %1",
        "ja": "ポータブル設定をエクスポートしました: %1", "ko": "휴대용 설정을 내보냈습니다: %1",
        "es": "Configuración portátil exportada a: %1", "fr": "Paramètres portables exportés vers : %1",
        "de": "Portable Einstellungen exportiert nach: %1", "pt-BR": "Configurações portáteis exportadas para: %1",
        "ru": "Переносимые настройки экспортированы в: %1",
    },
    {
        "zh": "便携设置导入完成。", "src": "src/ui/bridge/Preferences.cpp",
        "zh-TW": "可攜式設定匯入完成。", "en": "Portable settings imported.",
        "ja": "ポータブル設定をインポートしました。", "ko": "휴대용 설정을 가져왔습니다.",
        "es": "Se importó la configuración portátil.", "fr": "Paramètres portables importés.",
        "de": "Portable Einstellungen importiert.", "pt-BR": "Configurações portáteis importadas.",
        "ru": "Переносимые настройки импортированы.",
    },
]


LIBRARY_CODE = r'''// KLYSTRAL_PRESET_LIBRARY_BACKUP_EXPORT
bool PresetLibrary::exportLibrary(const std::filesystem::path& target) {
    error_.clear();
    std::vector<PresetEntry> custom;
    for (auto entry : entries_) {
        if (entry.builtin) continue;
        entry.builtin = false;
        custom.push_back(std::move(entry));
    }
    if (custom.empty()) { error_ = L"没有可导出的自定义预设。"; return false; }
    std::error_code ec;
    if (std::filesystem::exists(path_, ec) && !ec && std::filesystem::equivalent(target, path_, ec) && !ec) {
        error_ = L"导出目标不能是当前预设库"; return false;
    }
    const bool defaultIsCustom = std::any_of(custom.begin(), custom.end(), [this](const auto& entry) {
        return entry.name == defaultName_;
    });
    const auto data = encodeEntries(custom, defaultIsCustom ? defaultName_ : std::wstring{});
    std::vector<PresetEntry> checked;
    std::wstring checkedDefault;
    if (data.size() > kMaxPresetBytes || !parse(data, checked, checkedDefault, error_) || checked.size() != custom.size()) {
        if (error_.empty()) error_ = L"预设库无法编码";
        return false;
    }
    auto temporary = target;
    temporary += L".tmp";
    HANDLE file = CreateFileW(temporary.c_str(), GENERIC_WRITE, 0, nullptr, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr);
    if (file == INVALID_HANDLE_VALUE) { error_ = L"导出文件无法写入"; return false; }
    DWORD written = 0;
    const bool writtenOk = WriteFile(file, data.data(), DWORD(data.size()), &written, nullptr) &&
                           written == data.size() && FlushFileBuffers(file);
    CloseHandle(file);
    if (!writtenOk || !MoveFileExW(temporary.c_str(), target.c_str(), MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH)) {
        std::filesystem::remove(temporary, ec);
        error_ = writtenOk ? L"导出文件无法替换" : L"导出文件无法写入";
        return false;
    }
    return true;
}

// KLYSTRAL_PRESET_LIBRARY_BACKUP_MERGE
bool PresetLibrary::mergeFrom(const PresetLibrary& incoming, size_t& added, size_t& renamed) {
    added = renamed = 0;
    error_.clear();
    if (corrupt_) { error_ = L"当前预设库损坏，已拒绝导入"; return false; }
    if (incoming.corrupt_) { error_ = incoming.error_; return false; }
    std::vector<PresetEntry> imported;
    for (auto entry : incoming.entries_) {
        if (entry.builtin) continue;
        entry.builtin = false;
        imported.push_back(std::move(entry));
    }
    if (imported.empty()) { error_ = L"预设库中没有自定义预设。"; return false; }
    if (entries_.size() + imported.size() > 64) { error_ = L"预设库容量不足：最多可保存 64 个预设。"; return false; }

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
            if (!found) { error_ = L"预设名称冲突无法解决"; return false; }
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

'''


LOAD_EXTERNAL_CODE = r'''// KLYSTRAL_PRESET_LIBRARY_BACKUP_LOAD_EXTERNAL
bool PresetLibrary::loadExternalFile(const std::filesystem::path& source) {
    error_.clear();
    corrupt_ = false;
    entries_.clear();
    defaultName_.clear();
    std::error_code ec;
    const auto size = std::filesystem::file_size(source, ec);
    if (ec || size == 0 || size > kMaxPresetBytes) { corrupt_ = true; error_ = L"预设文件为空或过大"; return false; }
    std::ifstream file(source, std::ios::binary);
    if (!file) { corrupt_ = true; error_ = L"预设库无法读取，原文件保留"; return false; }
    const std::string data((std::istreambuf_iterator<char>(file)), std::istreambuf_iterator<char>());
    std::vector<PresetEntry> loaded;
    std::wstring def, parseError;
    if (!parse(data, loaded, def, parseError)) {
        corrupt_ = true;
        error_ = parseError.empty() ? L"不是 Klystral 预设库" : parseError;
        return false;
    }
    entries_ = std::move(loaded);
    defaultName_ = def;
    addBuiltins();
    for (auto& entry : entries_) entry.builtin = entry.builtin || (entry.name == L"原画" || entry.name == L"流畅" || entry.name == L"均衡" || entry.name == L"极致");
    if (!includeBuiltins_) {
        const bool defaultWasBuiltin = std::any_of(entries_.begin(), entries_.end(), [this](const auto& entry) {
            return entry.builtin && entry.name == defaultName_;
        });
        std::erase_if(entries_, [](const auto& entry) { return entry.builtin; });
        if (defaultWasBuiltin) defaultName_.clear();
    }
    return true;
}

'''


BRIDGE_CODE = r'''// KLYSTRAL_PRESET_LIBRARY_BACKUP_BRIDGE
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
    const QString path = QFileDialog::getSaveFileName(nullptr, tr("导出便携设置"),
        QStringLiteral("Klystral-settings.klystral-settings.json"), tr("Klystral portable settings (*.klystral-settings.json)"));
    if (path.isEmpty()) return;
    const QJsonObject payload{{QStringLiteral("format"), QStringLiteral("klystral-portable-settings")},
                              {QStringLiteral("schemaVersion"), 1},
                              {QStringLiteral("settings"), QJsonObject::fromVariantMap(settings)}};
    QSaveFile file(path);
    const auto bytes = QJsonDocument(payload).toJson(QJsonDocument::Indented);
    if (!file.open(QIODevice::WriteOnly) || file.write(bytes) != bytes.size() || !file.commit()) {
        emit notice(tr("导出文件无法写入"), true);
        return;
    }
    emit notice(tr("便携设置已导出到：%1").arg(QDir::toNativeSeparators(path)), false);
}

void QmlPlayerBridge::importPortableSettingsDialog() {
    const QString path = QFileDialog::getOpenFileName(nullptr, tr("导入便携设置"), QString(),
        tr("Klystral portable settings (*.klystral-settings.json);;JSON files (*.json);;All files (*)"));
    if (path.isEmpty()) return;
    QFile file(path);
    if (!file.open(QIODevice::ReadOnly)) { emit notice(tr("这不是有效的 Klystral 设置文件。"), true); return; }
    const QByteArray bytes = file.read(1024 * 1024 + 1);
    if (bytes.size() > 1024 * 1024) { emit notice(tr("这不是有效的 Klystral 设置文件。"), true); return; }
    QJsonParseError parseError{};
    const auto document = QJsonDocument::fromJson(bytes, &parseError);
    if (parseError.error != QJsonParseError::NoError || !document.isObject()) {
        emit notice(tr("这不是有效的 Klystral 设置文件。"), true); return;
    }
    const auto object = document.object();
    if (object.value(QStringLiteral("format")).toString() != QLatin1String("klystral-portable-settings")) {
        emit notice(tr("这不是有效的 Klystral 设置文件。"), true); return;
    }
    if (object.value(QStringLiteral("schemaVersion")).toInt(-1) != 1) {
        emit notice(tr("不支持此设置文件版本。"), true); return;
    }
    if (!object.value(QStringLiteral("settings")).isObject()) {
        emit notice(tr("这不是有效的 Klystral 设置文件。"), true); return;
    }
    const auto incoming = object.value(QStringLiteral("settings")).toObject();
    QVariantMap accepted;
    int ignored = 0;
    for (auto it = incoming.begin(); it != incoming.end(); ++it) {
        if (portableSettingsKeys().contains(it.key())) accepted.insert(it.key(), it.value().toVariant());
        else ++ignored;
    }
    if (accepted.isEmpty()) { emit notice(tr("没有可导入的兼容设置。"), true); return; }
    QMessageBox preview(nullptr);
    preview.setWindowTitle(tr("导入便携设置"));
    preview.setText(tr("此文件包含 %1 项兼容设置和 %2 项未知设置。导入会替换匹配的应用偏好设置；部分更改可能需要重新启动。展开详细信息可查看将应用的设置名称。要继续吗？")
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
            emit notice(tr("设置导入失败，已恢复原有偏好设置。"), true);
            return;
        }
        applied.push_back(it.key());
    }
    emit preferencesChanged();
    emit notice(tr("便携设置导入完成。"), false);
}

void QmlPlayerBridge::exportPresetLibraryDialog() {
    auto& library = impl_->facade.presets();
    if (std::none_of(library.entries().begin(), library.entries().end(), [](const auto& entry) { return !entry.builtin; })) {
        emit notice(tr("没有可导出的自定义预设。"), true);
        return;
    }
    const QString path = QFileDialog::getSaveFileName(nullptr, tr("导出全部自定义预设"),
        QStringLiteral("Klystral-presets.klystral-presets"), tr("Klystral preset library (*.klystral-presets)"));
    if (path.isEmpty()) return;
    if (!library.exportLibrary(std::filesystem::path(wideOf(path)))) {
        emit notice(tr("导出失败：%1").arg(uiText(library.error())), true);
        return;
    }
    emit notice(tr("预设库已导出到：%1").arg(QDir::toNativeSeparators(path)), false);
}

void QmlPlayerBridge::importPresetLibraryDialog() {
    const QString path = QFileDialog::getOpenFileName(nullptr, tr("导入预设库"), QString(),
        tr("Klystral preset libraries (*.klystral-presets);;All files (*)"));
    if (path.isEmpty()) return;

    engine::PresetLibrary incoming(std::filesystem::path(wideOf(path)));
    incoming.setIncludeBuiltins(false);
    if (!incoming.loadExternalFile(std::filesystem::path(wideOf(path)))) {
        emit notice(tr("读取预设库失败：%1").arg(uiText(incoming.error())), true);
        return;
    }
    const auto& imported = incoming.entries();
    if (imported.empty()) {
        emit notice(tr("预设库中没有自定义预设。"), true);
        return;
    }
    auto& library = impl_->facade.presets();
    if (library.entries().size() + imported.size() > 64) {
        emit notice(tr("预设库容量不足：最多可保存 64 个预设。"), true);
        return;
    }
    const auto conflicts = std::count_if(imported.begin(), imported.end(), [&library](const auto& entry) {
        return std::any_of(library.entries().begin(), library.entries().end(), [&entry](const auto& existing) {
            return existing.name == entry.name;
        });
    });
    const auto answer = QMessageBox::question(nullptr, tr("导入预设库"),
        tr("此文件包含 %1 个自定义预设，其中 %2 个名称与现有预设冲突。导入会保留现有预设，并为冲突名称添加编号。继续吗？")
            .arg(qulonglong(imported.size())).arg(qulonglong(conflicts)),
        QMessageBox::Yes | QMessageBox::Cancel, QMessageBox::Cancel);
    if (answer != QMessageBox::Yes) return;

    size_t added = 0, renamed = 0;
    if (!library.mergeFrom(incoming, added, renamed)) {
        emit notice(tr("导入失败：%1").arg(uiText(library.error())), true);
        return;
    }
    emit presetsChanged();
    emit notice(tr("已导入 %1 个预设；%2 个重名项已自动编号。")
        .arg(qulonglong(added)).arg(qulonglong(renamed)), false);
}

'''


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
            text: qsTr("备份或合并所有自定义预设。文件只包含预设设置，不包含媒体或运行组件。")
            color: Theme.t3
            font.family: Theme.fontUi
            font.pixelSize: Theme.fsSmall
            wrapMode: Text.WordWrap
        }
        RowLayout {
            Layout.fillWidth: true
            VButton { objectName: "preset-library-export"; text: qsTr("导出全部"); onClicked: veyra.exportPresetLibraryDialog() }
            VButton { objectName: "preset-library-import"; text: qsTr("导入预设库"); onClicked: veyra.importPresetLibraryDialog() }
        }
        Text {
            // KLYSTRAL_PORTABLE_SETTINGS_BACKUP_UI
            Layout.fillWidth: true
            text: qsTr("便携设置备份仅包含应用偏好设置，不包含预设、媒体、文件路径、设备标识、凭据或运行组件。")
            color: Theme.t3
            font.family: Theme.fontUi
            font.pixelSize: Theme.fsSmall
            wrapMode: Text.WordWrap
        }
        RowLayout {
            Layout.fillWidth: true
            VButton { objectName: "portable-settings-export"; text: qsTr("导出便携设置"); onClicked: veyra.exportPortableSettingsDialog() }
            VButton { objectName: "portable-settings-import"; text: qsTr("导入便携设置"); onClicked: veyra.importPortableSettingsDialog() }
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
