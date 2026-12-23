#!/usr/bin/env python3
"""Add runtime readiness, vendor-folder access, setup help and diagnostics."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


MARKER = "KLYSTRAL_RUNTIME_READINESS_DLSS"
CATALOG_TRANSLATIONS = [
    {
        "zh": "\u8FD0\u884C\u7EC4\u4EF6\u72B6\u6001", "src": "qml/SettingsPage.qml", "zh-TW": "\u57F7\u884C\u5143\u4EF6\u72C0\u614B",
        "en": "Runtime readiness", "ja": "ランタイムの\u6E96\u5099\u72B6\u6CC1", "ko": "런타임 준비 상태",
        "es": "Estado de los componentes", "fr": "État des composants", "de": "Laufzeitstatus",
        "pt-BR": "Estado dos componentes", "ru": "Состояние компонентов",
    },
    {
        "zh": "\u68C0\u67E5\u672C\u5730\u8FD0\u884C\u7EC4\u4EF6\u6587\u4EF6\u548C\u786C\u4EF6\u8981\u6C42；\u5B9E\u9645\u517C\u5BB9\u6027\u4F1A\u5728\u542F\u7528\u6548\u679C\u65F6\u9A8C\u8BC1。",
        "src": "qml/SettingsPage.qml", "zh-TW": "\u6AA2\u67E5\u672C\u6A5F\u57F7\u884C\u5143\u4EF6\u6A94\u6848\u8207\u786C\u9AD4\u9700\u6C42；\u5BE6\u969B\u76F8\u5BB9\u6027\u6703\u5728\u555F\u7528\u6548\u679C\u6642\u9A57\u8B49。",
        "en": "Checks local runtime files and hardware requirements; actual compatibility is verified when you enable an effect.",
        "ja": "ローカルのランタイムファイルとハードウェア\u8981\u4EF6を\u78BA\u8A8Dします。\u5B9F\u969Bの\u4E92\u63DB\u6027はエフェクトを\u6709\u52B9にしたときに\u691C\u8A3Cされます。",
        "ko": "로컬 런타임 파일과 하드웨어 요구 사항을 확인합니다. 실제 호환성은 효과를 켤 때 검증됩니다.",
        "es": "Comprueba los archivos locales y los requisitos de hardware; la compatibilidad real se verifica al activar un efecto.",
        "fr": "Vérifie les fichiers locaux et le matériel requis ; la compatibilité réelle est vérifiée à l’activation d’un effet.",
        "de": "Prüft lokale Laufzeitdateien und Hardwareanforderungen; die tatsächliche Kompatibilität wird beim Aktivieren eines Effekts geprüft.",
        "pt-BR": "Verifica os arquivos locais e os requisitos de hardware; a compatibilidade real é validada ao ativar um efeito.",
        "ru": "Проверяются локальные файлы и требования к оборудованию; совместимость проверяется при включении эффекта.",
    },
    {
        "zh": "DLSS \u8D85\u5206\u8FA8\u7387\u548C\u5E27\u751F\u6210\u90FD\u9700\u8981 runtime_local/config/ngx-local.json。",
        "src": "qml/SettingsPage.qml", "zh-TW": "DLSS \u8D85\u89E3\u6790\u8207\u756B\u683C\u751F\u6210\u90FD\u9700\u8981 runtime_local/config/ngx-local.json。",
        "en": "DLSS Super Resolution and Frame Generation both require runtime_local/config/ngx-local.json.",
        "ja": "DLSS Super Resolution と Frame Generation の\u4E21\u65B9に runtime_local/config/ngx-local.json が\u5FC5\u8981です。",
        "ko": "DLSS Super Resolution과 Frame Generation 모두 runtime_local/config/ngx-local.json이 필요합니다.",
        "es": "DLSS Super Resolution y Frame Generation requieren runtime_local/config/ngx-local.json.",
        "fr": "DLSS Super Resolution et Frame Generation nécessitent toutes deux runtime_local/config/ngx-local.json.",
        "de": "DLSS Super Resolution und Frame Generation benötigen beide runtime_local/config/ngx-local.json.",
        "pt-BR": "DLSS Super Resolution e Frame Generation precisam de runtime_local/config/ngx-local.json.",
        "ru": "Для DLSS Super Resolution и Frame Generation требуется runtime_local/config/ngx-local.json.",
    },
    {
        "zh": "\u7F3A\u5C11 DLSS \u5E27\u751F\u6210\u8FD0\u884C\u7EC4\u4EF6：runtime_local/nvidia/nvngx_dlssg.dll",
        "src": "src/ui/bridge/Hardware.cpp", "zh-TW": "\u7F3A\u5C11 DLSS \u756B\u683C\u751F\u6210\u57F7\u884C\u5143\u4EF6：runtime_local/nvidia/nvngx_dlssg.dll",
        "en": "Missing DLSS Frame Generation runtime: runtime_local/nvidia/nvngx_dlssg.dll",
        "ja": "DLSS フレーム\u751F\u6210ランタイムがありません: runtime_local/nvidia/nvngx_dlssg.dll",
        "ko": "DLSS 프레임 생성 런타임이 없습니다: runtime_local/nvidia/nvngx_dlssg.dll",
        "es": "Falta el runtime de generación de fotogramas DLSS: runtime_local/nvidia/nvngx_dlssg.dll",
        "fr": "Runtime DLSS Frame Generation manquant : runtime_local/nvidia/nvngx_dlssg.dll",
        "de": "DLSS-Frame-Generation-Laufzeit fehlt: runtime_local/nvidia/nvngx_dlssg.dll",
        "pt-BR": "Runtime de geração de quadros DLSS ausente: runtime_local/nvidia/nvngx_dlssg.dll",
        "ru": "Отсутствует runtime генерации кадров DLSS: runtime_local/nvidia/nvngx_dlssg.dll",
    },
    {
        "zh": "\u7F3A\u5C11 DLSS \u8D85\u5206\u8FD0\u884C\u7EC4\u4EF6：runtime_local/nvidia/nvngx_dlss.dll",
        "src": "src/ui/bridge/Hardware.cpp", "zh-TW": "\u7F3A\u5C11 DLSS \u8D85\u89E3\u6790\u57F7\u884C\u5143\u4EF6：runtime_local/nvidia/nvngx_dlss.dll",
        "en": "Missing DLSS Super Resolution runtime: runtime_local/nvidia/nvngx_dlss.dll",
        "ja": "DLSS \u8D85\u89E3\u50CFランタイムがありません: runtime_local/nvidia/nvngx_dlss.dll",
        "ko": "DLSS 초해상도 런타임이 없습니다: runtime_local/nvidia/nvngx_dlss.dll",
        "es": "Falta el runtime de superresolución DLSS: runtime_local/nvidia/nvngx_dlss.dll",
        "fr": "Runtime DLSS Super Resolution manquant : runtime_local/nvidia/nvngx_dlss.dll",
        "de": "DLSS-Super-Resolution-Laufzeit fehlt: runtime_local/nvidia/nvngx_dlss.dll",
        "pt-BR": "Runtime de super-resolução DLSS ausente: runtime_local/nvidia/nvngx_dlss.dll",
        "ru": "Отсутствует runtime сверхвысокого разрешения DLSS: runtime_local/nvidia/nvngx_dlss.dll",
    },
    {
        "zh": "\u7F3A\u5C11\u6709\u6548\u7684 NGX \u8EAB\u4EFD\u6587\u4EF6：runtime_local/config/ngx-local.json",
        "src": "src/ui/bridge/Hardware.cpp", "zh-TW": "\u7F3A\u5C11\u6709\u6548\u7684 NGX \u8EAB\u5206\u6A94\u6848：runtime_local/config/ngx-local.json",
        "en": "Missing a valid NGX identity file: runtime_local/config/ngx-local.json",
        "ja": "\u6709\u52B9な NGX ID ファイルがありません: runtime_local/config/ngx-local.json",
        "ko": "유효한 NGX ID 파일이 없습니다: runtime_local/config/ngx-local.json",
        "es": "Falta un archivo de identidad NGX válido: runtime_local/config/ngx-local.json",
        "fr": "Fichier d’identité NGX valide manquant : runtime_local/config/ngx-local.json",
        "de": "Eine gültige NGX-Identitätsdatei fehlt: runtime_local/config/ngx-local.json",
        "pt-BR": "Arquivo de identidade NGX válido ausente: runtime_local/config/ngx-local.json",
        "ru": "Отсутствует корректный файл идентификатора NGX: runtime_local/config/ngx-local.json",
    },
    {
        "zh": "\u7F3A\u5C11 NVIDIA \u8FD0\u884C\u7EC4\u4EF6：%1", "src": "src/ui/bridge/Hardware.cpp", "zh-TW": "\u7F3A\u5C11 NVIDIA \u57F7\u884C\u5143\u4EF6：%1",
        "en": "Missing NVIDIA runtime file: %1", "ja": "NVIDIA ランタイムファイルがありません: %1",
        "ko": "NVIDIA 런타임 파일이 없습니다: %1", "es": "Falta el archivo de runtime de NVIDIA: %1",
        "fr": "Fichier runtime NVIDIA manquant : %1", "de": "NVIDIA-Laufzeitdatei fehlt: %1",
        "pt-BR": "Arquivo de runtime NVIDIA ausente: %1", "ru": "Отсутствует файл среды NVIDIA: %1",
    },
    {
        "zh": "NVIDIA \u8FD0\u884C\u7EC4\u4EF6\u65E0\u6548、\u65E0\u6CD5\u8BFB\u53D6\u6216\u4E0D\u662F x64：%1",
        "src": "src/ui/bridge/Hardware.cpp", "zh-TW": "NVIDIA \u57F7\u884C\u5143\u4EF6\u7121\u6548、\u7121\u6CD5\u8B80\u53D6\u6216\u4E0D\u662F x64：%1",
        "en": "NVIDIA runtime is invalid, unreadable, or not x64: %1",
        "ja": "NVIDIA ランタイムが\u7121\u52B9、\u8AADみ\u53D6り\u4E0D\u80FD、または x64 ではありません: %1",
        "ko": "NVIDIA 런타임이 잘못되었거나 읽을 수 없거나 x64가 아닙니다: %1",
        "es": "El runtime de NVIDIA no es válido, no se puede leer o no es x64: %1",
        "fr": "Le runtime NVIDIA est invalide, illisible ou n’est pas en x64 : %1",
        "de": "Die NVIDIA-Laufzeit ist ungültig, nicht lesbar oder nicht x64: %1",
        "pt-BR": "O runtime NVIDIA é inválido, ilegível ou não é x64: %1",
        "ru": "Среда NVIDIA повреждена, недоступна для чтения или не x64: %1",
    },
    {
        "zh": "\u8FD0\u884C\u7EC4\u4EF6\u5E2E\u52A9", "src": "qml/SettingsPage.qml", "zh-TW": "\u57F7\u884C\u5143\u4EF6\u8AAA\u660E",
        "en": "Runtime help", "ja": "ランタイムのヘルプ", "ko": "런타임 도움말",
        "es": "Ayuda de runtimes", "fr": "Aide sur les runtimes", "de": "Laufzeithilfe",
        "pt-BR": "Ajuda dos runtimes", "ru": "Справка по средам выполнения",
    },
    {
        "zh": "\u4F9B\u5E94\u5546\u8FD0\u884C\u7EC4\u4EF6\u76EE\u5F55", "src": "qml/SettingsPage.qml", "zh-TW": "\u4F9B\u61C9\u5546\u57F7\u884C\u5143\u4EF6\u8CC7\u6599\u593E",
        "en": "Vendor runtime folders", "ja": "ベンダーランタイムフォルダー", "ko": "공급업체 런타임 폴더",
        "es": "Carpetas de runtimes del proveedor", "fr": "Dossiers de runtimes des fournisseurs", "de": "Laufzeitordner der Anbieter",
        "pt-BR": "Pastas de runtimes dos fornecedores", "ru": "Папки компонентов поставщиков",
    },
    {
        "zh": "\u6253\u5F00\u672C\u5730\u76EE\u5F55\u4EE5\u68C0\u67E5\u7EC4\u4EF6，\u6216\u6DFB\u52A0\u4F60\u6709\u6743\u4F7F\u7528\u7684\u6587\u4EF6。Klystral \u4E0D\u4F1A\u4E0B\u8F7D\u6216\u5B89\u88C5\u8FD9\u4E9B\u6587\u4EF6。",
        "src": "qml/SettingsPage.qml", "zh-TW": "\u958B\u555F\u672C\u6A5F\u8CC7\u6599\u593E\u4EE5\u6AA2\u67E5\u5143\u4EF6，\u6216\u52A0\u5165\u4F60\u6709\u6B0A\u4F7F\u7528\u7684\u6A94\u6848。Klystral \u4E0D\u6703\u4E0B\u8F09\u6216\u5B89\u88DD\u9019\u4E9B\u6A94\u6848。",
        "en": "Open local folders to inspect components or add files you are licensed to use. Klystral does not download or install these files.",
        "ja": "ローカルフォルダーを\u958Bいてコンポーネントを\u78BA\u8A8Dしたり、\u4F7F\u7528\u8A31\u8AFEを\u5F97たファイルを\u8FFD\u52A0したりできます。Klystral がファイルをダウンロードまたはインストールすることはありません。",
        "ko": "로컬 폴더를 열어 구성 요소를 확인하거나 사용 권한이 있는 파일을 추가하세요. Klystral은 파일을 다운로드하거나 설치하지 않습니다.",
        "es": "Abre las carpetas locales para revisar componentes o añadir archivos que tengas derecho a usar. Klystral no descarga ni instala estos archivos.",
        "fr": "Ouvrez les dossiers locaux pour inspecter les composants ou ajouter les fichiers que vous êtes autorisé à utiliser. Klystral ne télécharge ni n’installe ces fichiers.",
        "de": "Öffne lokale Ordner, um Komponenten zu prüfen oder Dateien hinzuzufügen, die du verwenden darfst. Klystral lädt diese Dateien nicht herunter und installiert sie nicht.",
        "pt-BR": "Abra as pastas locais para inspecionar componentes ou adicionar arquivos que você tem autorização para usar. O Klystral não baixa nem instala esses arquivos.",
        "ru": "Откройте локальные папки, чтобы проверить компоненты или добавить файлы, которые разрешено использовать. Klystral не загружает и не устанавливает эти файлы.",
    },
    {
        "zh": "\u65E0\u6CD5\u6253\u5F00\u8FD0\u884C\u7EC4\u4EF6\u76EE\u5F55：%1", "src": "src/ui/bridge/Hardware.cpp", "zh-TW": "\u7121\u6CD5\u958B\u555F\u57F7\u884C\u5143\u4EF6\u8CC7\u6599\u593E：%1",
        "en": "Could not open runtime folder: %1", "ja": "ランタイムフォルダーを\u958Bけませんでした: %1", "ko": "런타임 폴더를 열 수 없습니다: %1",
        "es": "No se pudo abrir la carpeta del runtime: %1", "fr": "Impossible d’ouvrir le dossier du runtime : %1", "de": "Laufzeitordner konnte nicht geöffnet werden: %1",
        "pt-BR": "Não foi possível abrir a pasta do runtime: %1", "ru": "Не удалось открыть папку компонентов: %1",
    },
    {
        "zh": "\u6253\u5F00\u76EE\u5F55", "src": "qml/SettingsPage.qml", "zh-TW": "\u958B\u555F\u8CC7\u6599\u593E",
        "en": "Open folder", "ja": "フォルダーを\u958Bく", "ko": "폴더 열기",
        "es": "Abrir carpeta", "fr": "Ouvrir le dossier", "de": "Ordner öffnen",
        "pt-BR": "Abrir pasta", "ru": "Открыть папку",
    },
    {
        "zh": "NVIDIA \u89C6\u9891\u5E27\u751F\u6210", "src": "qml/SettingsPage.qml", "zh-TW": "NVIDIA \u5F71\u7247\u756B\u683C\u751F\u6210",
        "en": "NVIDIA Video Frame Generation", "ja": "NVIDIA Video Frame Generation", "ko": "NVIDIA Video Frame Generation",
        "es": "Generación de fotogramas de vídeo de NVIDIA", "fr": "Génération d’images vidéo NVIDIA", "de": "NVIDIA-Videobildgenerierung",
        "pt-BR": "Geração de quadros de vídeo NVIDIA", "ru": "Генерация видеокадров NVIDIA",
    },
    {
        "zh": "AMD FRC \u4E0E\u89C6\u9891\u8D85\u5206\u8FA8\u7387", "src": "qml/SettingsPage.qml", "zh-TW": "AMD FRC \u8207\u5F71\u7247\u8D85\u89E3\u6790\u5EA6",
        "en": "AMD FRC and Video SR", "ja": "AMD FRC と Video SR", "ko": "AMD FRC 및 Video SR",
        "es": "AMD FRC y Video SR", "fr": "AMD FRC et Video SR", "de": "AMD FRC und Video SR",
        "pt-BR": "AMD FRC e Video SR", "ru": "AMD FRC и Video SR",
    },
    {
        "zh": "Intel XeSS", "src": "qml/SettingsPage.qml", "zh-TW": "Intel XeSS",
        "en": "Intel XeSS", "ja": "Intel XeSS", "ko": "Intel XeSS",
        "es": "Intel XeSS", "fr": "Intel XeSS", "de": "Intel XeSS",
        "pt-BR": "Intel XeSS", "ru": "Intel XeSS",
    },
    {
        "zh": "RIFE（DirectML）", "src": "qml/SettingsPage.qml", "zh-TW": "RIFE（DirectML）",
        "en": "RIFE (DirectML)", "ja": "RIFE (DirectML)", "ko": "RIFE (DirectML)",
        "es": "RIFE (DirectML)", "fr": "RIFE (DirectML)", "de": "RIFE (DirectML)",
        "pt-BR": "RIFE (DirectML)", "ru": "RIFE (DirectML)",
    },
    {
        "zh": "\u6253\u5F00\u5B89\u88C5\u6307\u5357", "src": "qml/SettingsPage.qml", "zh-TW": "\u958B\u555F\u5B89\u88DD\u6307\u5357",
        "en": "Open setup guide", "ja": "セットアップガイドを\u958Bく", "ko": "설정 가이드 열기",
        "es": "Abrir guía de instalación", "fr": "Ouvrir le guide d’installation", "de": "Einrichtungsanleitung öffnen",
        "pt-BR": "Abrir guia de instalação", "ru": "Открыть руководство по настройке",
    },
    {
        "zh": "\u590D\u5236\u8FD0\u884C\u7EC4\u4EF6\u62A5\u544A", "src": "qml/SettingsPage.qml", "zh-TW": "\u8907\u88FD\u57F7\u884C\u5143\u4EF6\u5831\u544A",
        "en": "Copy runtime report", "ja": "ランタイムレポートをコピー", "ko": "런타임 보고서 복사",
        "es": "Copiar informe de runtimes", "fr": "Copier le rapport des runtimes", "de": "Laufzeitbericht kopieren",
        "pt-BR": "Copiar relatório dos runtimes", "ru": "Скопировать отчет о средах выполнения",
    },
    {
        "zh": "\u5728\u672C\u673A\u6253\u5F00 NVIDIA \u5B89\u88C5\u8BF4\u660E，\u6216\u590D\u5236\u8FD0\u884C\u7EC4\u4EF6\u72B6\u6001\u7528\u4E8E\u6392\u969C；\u62A5\u544A\u4E0D\u4F1A\u81EA\u52A8\u53D1\u9001。",
        "src": "qml/SettingsPage.qml", "zh-TW": "\u5728\u672C\u6A5F\u958B\u555F NVIDIA \u5B89\u88DD\u8AAA\u660E，\u6216\u8907\u88FD\u57F7\u884C\u5143\u4EF6\u72C0\u614B\u4EE5\u5229\u6392\u89E3；\u5831\u544A\u4E0D\u6703\u81EA\u52D5\u50B3\u9001。",
        "en": "Open the NVIDIA setup notes or copy runtime status for troubleshooting. Reports are never sent automatically.",
        "ja": "NVIDIA のセットアップ\u624B\u9806を\u958Bくか、トラブルシューティング\u7528にランタイム\u72B6\u614Bをコピーします。レポートは\u81EA\u52D5\u9001\u4FE1されません。",
        "ko": "NVIDIA 설정 안내를 열거나 문제 해결을 위해 런타임 상태를 복사합니다. 보고서는 자동 전송되지 않습니다.",
        "es": "Abre las instrucciones de NVIDIA o copia el estado de los runtimes para diagnosticar problemas. Los informes nunca se envían automáticamente.",
        "fr": "Ouvrez les instructions NVIDIA ou copiez l’état des runtimes pour le dépannage. Les rapports ne sont jamais envoyés automatiquement.",
        "de": "Öffnet die NVIDIA-Anleitung oder kopiert Laufzeitstatus zur Fehlersuche. Berichte werden nie automatisch gesendet.",
        "pt-BR": "Abra as instruções da NVIDIA ou copie o estado dos runtimes para solucionar problemas. Os relatórios nunca são enviados automaticamente.",
        "ru": "Откройте инструкции NVIDIA или скопируйте состояние компонентов для диагностики. Отчеты не отправляются автоматически.",
    },
    {
        "zh": "\u8FD0\u884C\u7EC4\u4EF6\u62A5\u544A\u5DF2\u590D\u5236\u5230\u526A\u8D34\u677F", "src": "src/ui/bridge/Hardware.cpp", "zh-TW": "\u57F7\u884C\u5143\u4EF6\u5831\u544A\u5DF2\u8907\u88FD\u5230\u526A\u8CBC\u7C3F",
        "en": "Runtime readiness report copied to clipboard", "ja": "ランタイムの\u6E96\u5099\u72B6\u6CC1レポートをクリップボードにコピーしました",
        "ko": "런타임 준비 상태 보고서를 클립보드에 복사했습니다", "es": "Informe de estado de runtimes copiado al portapapeles",
        "fr": "Rapport d’état des runtimes copié dans le presse-papiers", "de": "Laufzeitstatusbericht in die Zwischenablage kopiert",
        "pt-BR": "Relatório de estado dos runtimes copiado para a área de transferência", "ru": "Отчет о готовности компонентов скопирован в буфер обмена",
    },
    {
        "zh": "\u65E0\u6CD5\u6253\u5F00 NVIDIA \u8FD0\u884C\u7EC4\u4EF6\u6307\u5357", "src": "src/ui/bridge/Hardware.cpp", "zh-TW": "\u7121\u6CD5\u958B\u555F NVIDIA \u57F7\u884C\u5143\u4EF6\u6307\u5357",
        "en": "Could not open the NVIDIA runtime guide", "ja": "NVIDIA ランタイムガイドを\u958Bけませんでした",
        "ko": "NVIDIA 런타임 가이드를 열 수 없습니다", "es": "No se pudo abrir la guía de runtimes de NVIDIA",
        "fr": "Impossible d’ouvrir le guide des runtimes NVIDIA", "de": "Die NVIDIA-Laufzeitanleitung konnte nicht geöffnet werden",
        "pt-BR": "Não foi possível abrir o guia de runtimes da NVIDIA", "ru": "Не удалось открыть руководство NVIDIA по компонентам",
    },
    {
        "zh": "\u526A\u8D34\u677F\u4E0D\u53EF\u7528", "src": "src/ui/bridge/Hardware.cpp", "zh-TW": "\u526A\u8CBC\u7C3F\u7121\u6CD5\u4F7F\u7528",
        "en": "Clipboard is unavailable", "ja": "クリップボードを\u4F7F\u7528できません",
        "ko": "클립보드를 사용할 수 없습니다", "es": "El portapapeles no está disponible",
        "fr": "Le presse-papiers est indisponible", "de": "Die Zwischenablage ist nicht verfügbar",
        "pt-BR": "A área de transferência está indisponível", "ru": "Буфер обмена недоступен",
    },
    {
        "zh": "DLSS \u8FD0\u884C\u7EC4\u4EF6\u4E0B\u8F7D", "src": "qml/SettingsPage.qml", "zh-TW": "DLSS \u57F7\u884C\u5143\u4EF6\u4E0B\u8F09",
        "en": "DLSS runtime downloads", "ja": "DLSS ランタイムのダウンロード", "ko": "DLSS 런타임 다운로드",
        "es": "Descargas de runtimes DLSS", "fr": "Téléchargements des runtimes DLSS", "de": "DLSS-Laufzeitdownloads",
        "pt-BR": "Downloads de runtimes DLSS", "ru": "Загрузки среды выполнения DLSS",
    },
    {
        "zh": "\u6253\u5F00 TechPowerUp \u4E0B\u8F7D\u9875，\u4E0B\u8F7D\u5E76\u89E3\u538B ZIP，\u5C06\u6307\u5B9A DLL \u653E\u5165 runtime_local/nvidia，\u7136\u540E\u70B9\u51FB\u4E0A\u65B9\u5237\u65B0。Klystral \u4E0D\u4F1A\u6253\u5305\u8FD9\u4E9B\u6587\u4EF6。",
        "src": "qml/SettingsPage.qml", "zh-TW": "\u958B\u555F TechPowerUp \u4E0B\u8F09\u9801\u9762，\u4E0B\u8F09\u4E26\u89E3\u58D3 ZIP，\u5C07\u6307\u5B9A DLL \u653E\u5165 runtime_local/nvidia，\u7136\u5F8C\u9EDE\u9078\u4E0A\u65B9\u91CD\u65B0\u6574\u7406。Klystral \u4E0D\u6703\u5C01\u88DD\u9019\u4E9B\u6A94\u6848。",
        "en": "Open the TechPowerUp page, download and extract the ZIP, place the named DLL in runtime_local/nvidia, then select Refresh above. Klystral does not bundle these files.",
        "ja": "TechPowerUp のページを\u958Bき、ZIP をダウンロードして\u5C55\u958Bし、\u6307\u5B9Aの DLL を runtime_local/nvidia に\u914D\u7F6Eしてから\u4E0Aの Refresh を\u9078\u629Eしてください。Klystral はこれらのファイルを\u540C\u68B1しません。",
        "ko": "TechPowerUp 페이지를 열어 ZIP을 다운로드하고 압축을 푼 뒤 지정된 DLL을 runtime_local/nvidia에 넣고 위의 Refresh를 선택하세요. Klystral은 이 파일을 포함하지 않습니다.",
        "es": "Abre la página de TechPowerUp, descarga y extrae el ZIP, coloca la DLL indicada en runtime_local/nvidia y pulsa Refresh arriba. Klystral no incluye estos archivos.",
        "fr": "Ouvrez la page TechPowerUp, téléchargez et extrayez le ZIP, placez la DLL indiquée dans runtime_local/nvidia, puis sélectionnez Refresh ci-dessus. Klystral ne fournit pas ces fichiers.",
        "de": "Öffne die TechPowerUp-Seite, lade die ZIP-Datei herunter, entpacke sie, lege die angegebene DLL in runtime_local/nvidia und wähle oben Refresh. Klystral bündelt diese Dateien nicht.",
        "pt-BR": "Abra a página da TechPowerUp, baixe e extraia o ZIP, coloque a DLL indicada em runtime_local/nvidia e selecione Refresh acima. O Klystral não inclui esses arquivos.",
        "ru": "Откройте страницу TechPowerUp, скачайте и распакуйте ZIP, поместите указанную DLL в runtime_local/nvidia и нажмите Refresh выше. Klystral не включает эти файлы.",
    },
    {
        "zh": "\u524D\u5F80 TechPowerUp \u4E0B\u8F7D", "src": "qml/SettingsPage.qml", "zh-TW": "\u524D\u5F80 TechPowerUp \u4E0B\u8F09",
        "en": "TechPowerUp download", "ja": "TechPowerUp のダウンロード", "ko": "TechPowerUp 다운로드",
        "es": "Descarga de TechPowerUp", "fr": "Téléchargement TechPowerUp", "de": "TechPowerUp-Download",
        "pt-BR": "Download da TechPowerUp", "ru": "Загрузка с TechPowerUp",
    },
    {
        "zh": "NVIDIA \u8BB8\u53EF\u4E0E\u6761\u6B3E", "src": "qml/SettingsPage.qml", "zh-TW": "NVIDIA \u6388\u6B0A\u8207\u689D\u6B3E",
        "en": "NVIDIA license and terms", "ja": "NVIDIA のライセンスと\u898F\u7D04", "ko": "NVIDIA 라이선스 및 약관",
        "es": "Licencia y términos de NVIDIA", "fr": "Licence et conditions NVIDIA", "de": "NVIDIA-Lizenz und Bedingungen",
        "pt-BR": "Licença e termos da NVIDIA", "ru": "Лицензия и условия NVIDIA",
    },
    {
        "zh": "\u5206\u4EAB\u8FD0\u884C\u7EC4\u4EF6\u524D，\u8BF7\u5148\u67E5\u770B\u9002\u7528\u4E8E\u8BE5\u6587\u4EF6\u7684 NVIDIA \u6761\u6B3E。",
        "src": "qml/SettingsPage.qml", "zh-TW": "\u5206\u4EAB\u57F7\u884C\u5143\u4EF6\u524D，\u8ACB\u5148\u6AA2\u8996\u9069\u7528\u65BC\u8A72\u6A94\u6848\u7684 NVIDIA \u689D\u6B3E。",
        "en": "Review the NVIDIA terms that apply to the exact runtime before sharing it.",
        "ja": "ランタイムを\u5171\u6709する\u524Dに、そのファイルに\u9069\u7528される NVIDIA の\u898F\u7D04を\u78BA\u8A8Dしてください。",
        "ko": "런타임을 공유하기 전에 해당 파일에 적용되는 NVIDIA 약관을 확인하세요.",
        "es": "Revisa los términos de NVIDIA aplicables a ese runtime antes de compartirlo.",
        "fr": "Consultez les conditions NVIDIA applicables au runtime concerné avant de le partager.",
        "de": "Prüfe vor dem Teilen die für die konkrete Laufzeit geltenden NVIDIA-Bedingungen.",
        "pt-BR": "Confira os termos da NVIDIA aplicáveis ao runtime específico antes de compartilhá-lo.",
        "ru": "Перед распространением проверьте условия NVIDIA, применимые к конкретной среде выполнения.",
    },
    {
        "zh": "\u6253\u5F00 NVIDIA \u8BB8\u53EF", "src": "qml/SettingsPage.qml", "zh-TW": "\u958B\u555F NVIDIA \u6388\u6B0A",
        "en": "Open NVIDIA license", "ja": "NVIDIA ライセンスを\u958Bく", "ko": "NVIDIA 라이선스 열기",
        "es": "Abrir licencia de NVIDIA", "fr": "Ouvrir la licence NVIDIA", "de": "NVIDIA-Lizenz öffnen",
        "pt-BR": "Abrir licença da NVIDIA", "ru": "Открыть лицензию NVIDIA",
    },
    {
        "zh": "\u5149\u7EBF\u91CD\u5EFA\u4E0D\u662F Klystral \u7684\u89C6\u9891\u6548\u679C；\u5B83\u9700\u8981\u6E38\u620F\u6E32\u67D3\u8F93\u5165。",
        "src": "qml/SettingsPage.qml", "zh-TW": "\u5149\u7DDA\u91CD\u5EFA\u4E0D\u662F Klystral \u7684\u5F71\u7247\u6548\u679C；\u5B83\u9700\u8981\u904A\u6232\u7B97\u7E6A\u8F38\u5165。",
        "en": "Ray Reconstruction is not a Klystral video effect; it needs game-render inputs.",
        "ja": "Ray Reconstruction は Klystral の\u6620\u50CFエフェクトではなく、ゲームのレンダリング\u5165\u529Bが\u5FC5\u8981です。",
        "ko": "Ray Reconstruction은 Klystral 비디오 효과가 아니며 게임 렌더링 입력이 필요합니다.",
        "es": "Ray Reconstruction no es un efecto de vídeo de Klystral; necesita datos de renderizado del juego.",
        "fr": "Ray Reconstruction n’est pas un effet vidéo de Klystral ; il nécessite les entrées de rendu du jeu.",
        "de": "Ray Reconstruction ist kein Klystral-Videoeffekt und benötigt Renderdaten aus dem Spiel.",
        "pt-BR": "Ray Reconstruction não é um efeito de vídeo do Klystral; requer dados de renderização do jogo.",
        "ru": "Ray Reconstruction не является видеоэффектом Klystral; ему нужны входные данные рендеринга игры.",
    },
]

HARDWARE_HELPER = '''bool ngxLocalIdentityAvailable(const std::filesystem::path& runtime) {
    const auto identityPath=(runtime/L"../config/ngx-local.json").lexically_normal();
    QFile file(QString::fromStdWString(identityPath.wstring()));
    if(!file.open(QIODevice::ReadOnly))return false;
    const auto document=QJsonDocument::fromJson(file.readAll());
    if(!document.isObject())return false;
    const auto identity=document.object();
    return !identity.value(QStringLiteral("ngxProjectId")).toString().trimmed().isEmpty()&&
        !identity.value(QStringLiteral("engineVersion")).toString().trimmed().isEmpty();
}

'''
PE_HELPER = '''// KLYSTRAL_RUNTIME_READINESS_PE64: inspect the header without loading or executing a vendor DLL.
bool nvidiaRuntimeDllIsX64(const std::filesystem::path& path) {
    QFile file(QString::fromStdWString(path.wstring()));
    if(!file.open(QIODevice::ReadOnly))return false;
    const qint64 fileSize=file.size();
    if(fileSize<0x40)return false;
    const QByteArray dosHeader=file.read(0x40);
    if(dosHeader.size()!=0x40)return false;
    const auto* dos=reinterpret_cast<const uchar*>(dosHeader.constData());
    if(dos[0]!='M'||dos[1]!='Z')return false;
    const quint32 peOffset=quint32(dos[0x3c])|(quint32(dos[0x3d])<<8)|
        (quint32(dos[0x3e])<<16)|(quint32(dos[0x3f])<<24);
    if(quint64(peOffset)>quint64(fileSize)||quint64(fileSize)-quint64(peOffset)<6||!file.seek(qint64(peOffset)))return false;
    const QByteArray peHeader=file.read(6);
    if(peHeader.size()!=6)return false;
    const auto* pe=reinterpret_cast<const uchar*>(peHeader.constData());
    return pe[0]=='P'&&pe[1]=='E'&&pe[2]==0&&pe[3]==0&&pe[4]==0x64&&pe[5]==0x86;
}

struct NvidiaRuntimeDllStatus { bool present=false; bool x64=false; };
NvidiaRuntimeDllStatus inspectNvidiaRuntimeDll(const std::filesystem::path& path) {
    std::error_code ec;
    const bool present=std::filesystem::is_regular_file(path,ec);
    return {present,present&&nvidiaRuntimeDllIsX64(path)};
}

QString nvidiaRuntimeFileIssue(const NvidiaRuntimeDllStatus& status,const QString& relativePath) {
    if(!status.present)return QObject::tr("\u7F3A\u5C11 NVIDIA \u8FD0\u884C\u7EC4\u4EF6：%1").arg(relativePath);
    return !status.x64?QObject::tr("NVIDIA \u8FD0\u884C\u7EC4\u4EF6\u65E0\u6548、\u65E0\u6CD5\u8BFB\u53D6\u6216\u4E0D\u662F x64：%1").arg(relativePath):QString{};
}

'''
DLSS_OLD = '''    add("dlss", H::Nvidia, exists(nr / "nvngx_dlssg.dll"), QObject::tr("\u9700\u8981 NVIDIA RTX \u663E\u5361"));'''
DLSS_NEW = '''    // KLYSTRAL_RUNTIME_READINESS_DLSS: DLSS-G needs its DLL and package-matched NGX identity.
    const bool dlssHardware=ui::hardwareSupports(H::Nvidia,gpu);
    const auto dlssFgFile=inspectNvidiaRuntimeDll(nr/"nvngx_dlssg.dll");
    const bool dlssRuntime=dlssFgFile.present&&dlssFgFile.x64;
    const QString dlssReason=!dlssHardware?QObject::tr("\u9700\u8981 NVIDIA RTX \u663E\u5361"):
        !dlssFgFile.present?QObject::tr("\u7F3A\u5C11 DLSS \u5E27\u751F\u6210\u8FD0\u884C\u7EC4\u4EF6：runtime_local/nvidia/nvngx_dlssg.dll"):
        !dlssFgFile.x64?nvidiaRuntimeFileIssue(dlssFgFile,QStringLiteral("runtime_local/nvidia/nvngx_dlssg.dll")):
        !ngxIdentity?QObject::tr("\u7F3A\u5C11\u6709\u6548\u7684 NGX \u8EAB\u4EFD\u6587\u4EF6：runtime_local/config/ngx-local.json"):QString{};
    out["dlss"]=QVariantMap{{"available",dlssHardware&&dlssRuntime&&ngxIdentity},{"reason",dlssReason}};'''
NGX_ADD_OLD = '''    auto add = [&](const QString& id, H hardware, bool files, const QString& requirement) {
        const bool supported = ui::hardwareSupports(hardware, gpu);
        out[id] = QVariantMap{{"available", supported && files}, {"reason", !supported ? requirement : !files ? QObject::tr("\u5F53\u524D\u5305\u7F3A\u5C11\u6B64\u529F\u80FD\u7684\u8FD0\u884C\u7EC4\u4EF6") : QString{}}};
    };
'''
NGX_ADD_NEW = '''    auto add = [&](const QString& id, H hardware, bool files, const QString& requirement) {
        const bool supported = ui::hardwareSupports(hardware, gpu);
        out[id] = QVariantMap{{"available", supported && files}, {"reason", !supported ? requirement : !files ? QObject::tr("\u5F53\u524D\u5305\u7F3A\u5C11\u6B64\u529F\u80FD\u7684\u8FD0\u884C\u7EC4\u4EF6") : QString{}}};
    };
    // KLYSTRAL_RUNTIME_READINESS_NGX_HELPER: these effects initialize NGX core.
    const bool ngxIdentity=ngxLocalIdentityAvailable(nr);
    const QString ngxIdentityReason=QObject::tr("\u7F3A\u5C11\u6709\u6548\u7684 NGX \u8EAB\u4EFD\u6587\u4EF6：runtime_local/config/ngx-local.json");
    auto addNgx=[&](const QString& id,H hardware,bool files,const QString& requirement,const QString& fileIssue){
        const bool supported=ui::hardwareSupports(hardware,gpu);
        const bool available=supported&&files&&ngxIdentity;
        const QString reason=!supported?requirement:!files?(fileIssue.isEmpty()?QObject::tr("\u5F53\u524D\u5305\u7F3A\u5C11\u6B64\u529F\u80FD\u7684\u8FD0\u884C\u7EC4\u4EF6"):fileIssue):!ngxIdentity?ngxIdentityReason:QString{};
        out[id]=QVariantMap{{"available",available},{"reason",reason}};
    };
'''
NR2_OLD = '''    add("nr2", H::NvidiaNrSf, exists(nr / "nr-ampere/nvngx_dlssnr.dll"), QObject::tr("\u9700\u8981 NVIDIA RTX \u663E\u5361"));'''
NR2_NEW = '''    // KLYSTRAL_RUNTIME_READINESS_NR2
    const auto nr2File=inspectNvidiaRuntimeDll(nr / "nr-ampere/nvngx_dlssnr.dll");
    const QString nr2Issue=nvidiaRuntimeFileIssue(nr2File,QStringLiteral("runtime_local/nvidia/nr-ampere/nvngx_dlssnr.dll"));
    addNgx("nr2", H::NvidiaNrSf, nr2File.present&&nr2File.x64, QObject::tr("\u9700\u8981 NVIDIA RTX \u663E\u5361"), nr2Issue);'''
NR3_OLD = '''    const bool nrOriginalFiles = exists(nr / "nr-original/nvngx_dlssnr.dll") || exists(nr / "nvngx_dlssnr.dll");
    add("nr3", H::NvidiaNr50, nrOriginalFiles, QObject::tr("\u9700\u8981 NVIDIA RTX 50 / Blackwell"));'''
NR3_NEW = '''    const auto nrOriginalFolderDll=nr/"nr-original/nvngx_dlssnr.dll";
    const auto nrFlatDll=nr/"nvngx_dlssnr.dll";
    const bool nrOriginalFolderPresent=exists(nrOriginalFolderDll);
    const auto nrOriginalFile=inspectNvidiaRuntimeDll(nrOriginalFolderPresent?nrOriginalFolderDll:nrFlatDll);
    const QString nrOriginalIssue=nvidiaRuntimeFileIssue(nrOriginalFile,nrOriginalFolderPresent
        ?QStringLiteral("runtime_local/nvidia/nr-original/nvngx_dlssnr.dll")
        :QStringLiteral("runtime_local/nvidia/nvngx_dlssnr.dll"));
    // KLYSTRAL_RUNTIME_READINESS_NR3
    addNgx("nr3", H::NvidiaNr50, nrOriginalFile.present&&nrOriginalFile.x64,
        QObject::tr("\u9700\u8981 NVIDIA RTX 50 / Blackwell"), nrOriginalIssue);'''
SR0_OLD = '''    add("sr0", H::Nvidia, exists(nr / "nvngx_dlss.dll"), QObject::tr("\u9700\u8981 NVIDIA RTX \u663E\u5361"));'''
SR0_NEW = '''    // KLYSTRAL_RUNTIME_READINESS_SR0
    const auto dlssSrFile=inspectNvidiaRuntimeDll(nr/"nvngx_dlss.dll");
    const bool dlssSrRuntime=dlssSrFile.present&&dlssSrFile.x64;
    const bool dlssSrHardware=ui::hardwareSupports(H::Nvidia,gpu);
    const QString dlssSrReason=!dlssSrHardware?QObject::tr("\u9700\u8981 NVIDIA RTX \u663E\u5361"):
        !dlssSrFile.present?QObject::tr("\u7F3A\u5C11 DLSS \u8D85\u5206\u8FD0\u884C\u7EC4\u4EF6：runtime_local/nvidia/nvngx_dlss.dll"):
        !dlssSrFile.x64?nvidiaRuntimeFileIssue(dlssSrFile,QStringLiteral("runtime_local/nvidia/nvngx_dlss.dll")):
        !ngxIdentity?ngxIdentityReason:QString{};
    out["sr0"]=QVariantMap{{"available",dlssSrHardware&&dlssSrRuntime&&ngxIdentity},{"reason",dlssSrReason}};'''
BRIDGE_OLD = '''    Q_INVOKABLE QVariantMap effectAvailability(const QString& id) const;'''
BRIDGE_NEW = '''    Q_INVOKABLE QVariantMap effectAvailability(const QString& id) const;
    Q_INVOKABLE void refreshEffectCapabilities();
    Q_INVOKABLE void openNvidiaRuntimeFolder();
    Q_INVOKABLE void openVendorRuntimeFolder(const QString& vendor);
    Q_INVOKABLE void openNvidiaRuntimeGuide();
    Q_INVOKABLE void openRuntimeInventory();
    Q_INVOKABLE void copyRuntimeReadinessReport();'''
UI_ANCHOR = '''                    VGroup {
                        // Reported by the engine's component state rather than a
                        // hand-written list that could drift from the package.
                        Repeater {'''
UI_INSERT = '''                    VGroup {
                        VH2 { text: qsTr("\u8FD0\u884C\u7EC4\u4EF6\u72B6\u6001") }
                        Text {
                            Layout.fillWidth: true
                            text: qsTr("\u68C0\u67E5\u672C\u5730\u8FD0\u884C\u7EC4\u4EF6\u6587\u4EF6\u548C\u786C\u4EF6\u8981\u6C42；\u5B9E\u9645\u517C\u5BB9\u6027\u4F1A\u5728\u542F\u7528\u6548\u679C\u65F6\u9A8C\u8BC1。")
                            color: Theme.t2
                            font.family: Theme.fontUi
                            font.pixelSize: Theme.fsBody
                            wrapMode: Text.WordWrap
                        }
                        VRow {
                            label: "runtime_local/nvidia"
                            hint: qsTr("DLSS \u8D85\u5206\u8FA8\u7387\u548C\u5E27\u751F\u6210\u90FD\u9700\u8981 runtime_local/config/ngx-local.json。")
                            Row {
                                spacing: 6
                                VButton { text: qsTr("\u5237\u65B0"); onClicked: veyra.refreshEffectCapabilities() }
                                VButton { text: qsTr("\u6253\u5F00\u76EE\u5F55"); onClicked: veyra.openNvidiaRuntimeFolder() }
                            }
                        }
                        VRow {
                            label: qsTr("\u8FD0\u884C\u7EC4\u4EF6\u5E2E\u52A9")
                            hint: qsTr("\u5728\u672C\u673A\u6253\u5F00 NVIDIA \u5B89\u88C5\u8BF4\u660E，\u6216\u590D\u5236\u8FD0\u884C\u7EC4\u4EF6\u72B6\u6001\u7528\u4E8E\u6392\u969C；\u62A5\u544A\u4E0D\u4F1A\u81EA\u52A8\u53D1\u9001。")
                            Row {
                                spacing: 6
                                VButton { text: qsTr("\u6253\u5F00\u5B89\u88C5\u6307\u5357"); onClicked: veyra.openNvidiaRuntimeGuide() }
                                VButton { text: qsTr("\u590D\u5236\u8FD0\u884C\u7EC4\u4EF6\u62A5\u544A"); onClicked: veyra.copyRuntimeReadinessReport() }
                            }
                        }
                        VRow {
                            label: qsTr("Runtime inventory")
                            hint: qsTr("Inspect installed files, versions, sizes and hashes across vendors.")
                            VButton { text: qsTr("Open inventory"); onClicked: veyra.openRuntimeInventory() }
                        }
                        VH2 { text: qsTr("\u4F9B\u5E94\u5546\u8FD0\u884C\u7EC4\u4EF6\u76EE\u5F55") }
                        Text {
                            Layout.fillWidth: true
                            text: qsTr("\u6253\u5F00\u672C\u5730\u76EE\u5F55\u4EE5\u68C0\u67E5\u7EC4\u4EF6，\u6216\u6DFB\u52A0\u4F60\u6709\u6743\u4F7F\u7528\u7684\u6587\u4EF6。Klystral \u4E0D\u4F1A\u4E0B\u8F7D\u6216\u5B89\u88C5\u8FD9\u4E9B\u6587\u4EF6。")
                            color: Theme.t2
                            font.family: Theme.fontUi
                            font.pixelSize: Theme.fsBody
                            wrapMode: Text.WordWrap
                        }
                        VRow {
                            label: qsTr("NVIDIA \u89C6\u9891\u5E27\u751F\u6210")
                            hint: "runtime_local/nvidia-vfg"
                            VButton { text: qsTr("\u6253\u5F00\u76EE\u5F55"); onClicked: veyra.openVendorRuntimeFolder("nvidia-vfg") }
                        }
                        VRow {
                            label: qsTr("AMD FRC \u4E0E\u89C6\u9891\u8D85\u5206\u8FA8\u7387")
                            hint: "runtime_local/amd"
                            VButton { text: qsTr("\u6253\u5F00\u76EE\u5F55"); onClicked: veyra.openVendorRuntimeFolder("amd") }
                        }
                        VRow {
                            label: qsTr("Intel XeSS")
                            hint: "runtime_local/intel"
                            VButton { text: qsTr("\u6253\u5F00\u76EE\u5F55"); onClicked: veyra.openVendorRuntimeFolder("intel") }
                        }
                        VRow {
                            label: qsTr("RIFE（DirectML）")
                            hint: "runtime/rife"
                            VButton { text: qsTr("\u6253\u5F00\u76EE\u5F55"); onClicked: veyra.openVendorRuntimeFolder("rife") }
                        }
                        Repeater {
                            model: [
                                { id: "nr2", label: "NVIDIA NR · RTX 20–50" },
                                { id: "nr3", label: "NVIDIA NR · RTX 50 original" },
                                { id: "sr0", label: "DLSS Super Resolution" },
                                { id: "dlss", label: "DLSS Frame Generation" },
                                { id: "hdr", label: "RTX Video HDR" },
                                { id: "vfg", label: "NVIDIA Video Frame Generation" }
                            ]
                            delegate: VRow {
                                id: runtimeReadinessRow
                                required property var modelData
                                readonly property var capability: (veyra.effectCapabilities || ({}))[modelData.id] || ({})
                                label: modelData.label
                                hint: capability.reason || ""
                                VTag {
                                    text: runtimeReadinessRow.capability.available ? qsTr("\u53EF\u7528") : qsTr("\u4E0D\u53EF\u7528")
                                    kind: runtimeReadinessRow.capability.available ? "ok" : "warn"
                                }
                            }
                        }
                    }
                    VGroup {
                        VH2 { text: qsTr("DLSS \u8FD0\u884C\u7EC4\u4EF6\u4E0B\u8F7D") }
                        Text {
                            Layout.fillWidth: true
                            text: qsTr("\u6253\u5F00 TechPowerUp \u4E0B\u8F7D\u9875，\u4E0B\u8F7D\u5E76\u89E3\u538B ZIP，\u5C06\u6307\u5B9A DLL \u653E\u5165 runtime_local/nvidia，\u7136\u540E\u70B9\u51FB\u4E0A\u65B9\u5237\u65B0。Klystral \u4E0D\u4F1A\u6253\u5305\u8FD9\u4E9B\u6587\u4EF6。")
                            color: Theme.t2
                            font.family: Theme.fontUi
                            font.pixelSize: Theme.fsBody
                            wrapMode: Text.WordWrap
                        }
                        VRow {
                            label: "DLSS Super Resolution"
                            hint: "nvngx_dlss.dll → runtime_local/nvidia"
                            VButton {
                                text: qsTr("\u524D\u5F80 TechPowerUp \u4E0B\u8F7D")
                                onClicked: Qt.openUrlExternally("https://www.techpowerup.com/download/nvidia-dlss-dll/")
                            }
                        }
                        VRow {
                            label: "DLSS Frame Generation"
                            hint: "nvngx_dlssg.dll → runtime_local/nvidia"
                            VButton {
                                text: qsTr("\u524D\u5F80 TechPowerUp \u4E0B\u8F7D")
                                onClicked: Qt.openUrlExternally("https://www.techpowerup.com/download/nvidia-dlss-3-frame-generation-dll/")
                            }
                        }
                        VRow {
                            label: qsTr("NVIDIA \u8BB8\u53EF\u4E0E\u6761\u6B3E")
                            hint: qsTr("\u5206\u4EAB\u8FD0\u884C\u7EC4\u4EF6\u524D，\u8BF7\u5148\u67E5\u770B\u9002\u7528\u4E8E\u8BE5\u6587\u4EF6\u7684 NVIDIA \u6761\u6B3E。")
                            VButton {
                                text: qsTr("\u6253\u5F00 NVIDIA \u8BB8\u53EF")
                                onClicked: Qt.openUrlExternally("https://github.com/NVIDIA/DLSS/blob/main/LICENSE.txt")
                            }
                        }
                        Text {
                            Layout.fillWidth: true
                            text: qsTr("\u5149\u7EBF\u91CD\u5EFA\u4E0D\u662F Klystral \u7684\u89C6\u9891\u6548\u679C；\u5B83\u9700\u8981\u6E38\u620F\u6E32\u67D3\u8F93\u5165。")
                            color: Theme.t2
                            font.family: Theme.fontUi
                            font.pixelSize: Theme.fsSmall
                            wrapMode: Text.WordWrap
                        }
                    }
                    VGroup {
                        // Reported by the engine's component state rather than a
                        // hand-written list that could drift from the package.
                        Repeater {'''
IMPL_OLD = '''QVariantList QmlPlayerBridge::nrRuntimeChoices() const {'''
IMPL_NEW = '''void QmlPlayerBridge::refreshEffectCapabilities() {
    currentEffectCapabilities(true);
    emit effectCapabilitiesChanged();
    emit fgChoicesChanged();
}
void QmlPlayerBridge::openNvidiaRuntimeFolder() {
    const QString directory=QString::fromStdWString(runtime::localRuntimeDirectory().wstring());
    if(!QDir().mkpath(directory)||!QDesktopServices::openUrl(QUrl::fromLocalFile(directory)))
        emit notice(tr("\u65E0\u6CD5\u6253\u5F00\u76EE\u5F55：%1").arg(directory),true);
}
void QmlPlayerBridge::openVendorRuntimeFolder(const QString& vendor) {
    const auto packageRoot=runtime::userDataDirectory().parent_path();
    const auto versionRoot=runtime::applicationRoot();
    std::filesystem::path directory;
    if(vendor==QStringLiteral("nvidia-vfg")) directory=packageRoot/L"runtime_local"/L"nvidia-vfg";
    else if(vendor==QStringLiteral("amd")) directory=versionRoot/L"runtime_local"/L"amd";
    else if(vendor==QStringLiteral("intel")) directory=versionRoot/L"runtime_local"/L"intel";
    else if(vendor==QStringLiteral("rife")) directory=versionRoot/L"runtime"/L"rife";
    else return;
    const QString path=QString::fromStdWString(directory.wstring());
    if(!QDir().mkpath(path)||!QDesktopServices::openUrl(QUrl::fromLocalFile(path)))
        emit notice(tr("\u65E0\u6CD5\u6253\u5F00\u8FD0\u884C\u7EC4\u4EF6\u76EE\u5F55：%1").arg(path),true);
}
void QmlPlayerBridge::openRuntimeInventory() {
    const auto root = runtime::userDataDirectory().parent_path();
    const QString script = QString::fromStdWString((root / L"Klystral-Runtime-Inventory.ps1").wstring());
    const QString shell = QDir::toNativeSeparators(QDir::cleanPath(
        qEnvironmentVariable("SystemRoot") + QStringLiteral("/System32/WindowsPowerShell/v1.0/powershell.exe")));
    if (!QFileInfo(script).isFile() || !QProcess::startDetached(shell, {
            QStringLiteral("-NoProfile"), QStringLiteral("-ExecutionPolicy"), QStringLiteral("Bypass"),
            QStringLiteral("-File"), script, QStringLiteral("-Overview")}))
        emit notice(tr("Could not start the portable runtime inventory."), true);
}
void QmlPlayerBridge::openNvidiaRuntimeGuide() {
    const QString path=QString::fromStdWString((runtime::localRuntimeDirectory()/L"README.txt").wstring());
    if(!QFileInfo(path).isFile()||!QDesktopServices::openUrl(QUrl::fromLocalFile(path)))
        emit notice(tr("\u65E0\u6CD5\u6253\u5F00 NVIDIA \u8FD0\u884C\u7EC4\u4EF6\u6307\u5357"),true);
}
void QmlPlayerBridge::copyRuntimeReadinessReport() {
    const auto caps=effectCapabilities();
    const std::initializer_list<std::pair<const char*,const char*>> checks={
        {"nr2","NVIDIA NR (RTX 20–50)"}, {"nr3","NVIDIA NR original (RTX 50)"},
        {"sr0","DLSS Super Resolution"}, {"dlss","DLSS Frame Generation"},
        {"hdr","RTX Video HDR"}, {"vfg","NVIDIA Video Frame Generation"}
    };
    QStringList lines={QStringLiteral("Klystral NVIDIA runtime readiness report"),
        QStringLiteral("Generated: ")+QDateTime::currentDateTime().toString(Qt::ISODate),
        QStringLiteral("Runtime folder: runtime_local/nvidia"),
        QStringLiteral("DLSS Super Resolution and Frame Generation both require runtime_local/config/ngx-local.json."),
        QStringLiteral("Availability checks detect the adapter and local files; actual runtime initialization is verified when an effect starts."),
        QString{}};
    for(const auto& [id,label]:checks){
        const auto capability=caps.value(QString::fromLatin1(id)).toMap();
        const bool available=capability.value(QStringLiteral("available")).toBool();
        lines << QString::fromLatin1(label)+QStringLiteral(": ")+(available?QStringLiteral("Available"):QStringLiteral("Unavailable"));
        const QString reason=capability.value(QStringLiteral("reason")).toString().trimmed();
        if(!available&&!reason.isEmpty())lines << QStringLiteral("  ")+reason;
    }
    auto* clipboard=QGuiApplication::clipboard();
    if(!clipboard){emit notice(tr("\u526A\u8D34\u677F\u4E0D\u53EF\u7528"),true);return;}
    clipboard->setText(lines.join(QLatin1Char('\\n')));
    emit notice(tr("\u8FD0\u884C\u7EC4\u4EF6\u62A5\u544A\u5DF2\u590D\u5236\u5230\u526A\u8D34\u677F"),false);
}

QVariantList QmlPlayerBridge::nrRuntimeChoices() const {'''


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
        raise RuntimeError(f"{relative} did not match the expected pinned upstream source")
    write(root, relative, content.replace(old, new, 1))


def upsert_catalog(root: Path) -> None:
    path = root / "i18n/catalog.json"
    catalog = json.loads(read(root, "i18n/catalog.json"))
    entries = catalog.get("entries")
    if not isinstance(entries, list):
        raise RuntimeError("i18n/catalog.json has no entries array")
    for expected in CATALOG_TRANSLATIONS:
        matches = [e for e in entries if e.get("zh") == expected["zh"]]
        if not matches:
            entries.append(expected.copy())
        elif len(matches) == 1:
            matches[0].update(expected)
        else:
            raise RuntimeError(f"Duplicate catalog key: {expected['zh']}")
    path.write_text(json.dumps(catalog, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def apply(root: Path) -> None:
    patch_once(root, "src/ui/bridge/Hardware.cpp", '#include "../QmlPlayerBridge_p.h"', '#include "../QmlPlayerBridge_p.h"\n#include <QProcess>', "#include <QProcess>")
    hardware = read(root, "src/ui/bridge/Hardware.cpp")
    patch_once(root, "src/ui/bridge/Hardware.cpp", "#include <QProcess>", "#include <QProcess>\n#include <QFile>", "#include <QFile>")
    hardware = read(root, "src/ui/bridge/Hardware.cpp")
    if "bool ngxLocalIdentityAvailable(" not in hardware:
        anchor = "static QVariantMap scanEffectCapabilities() {"
        if hardware.count(anchor) != 1:
            raise RuntimeError("Hardware.cpp is missing the capability scan function")
        hardware = hardware.replace(anchor, HARDWARE_HELPER + anchor, 1)
        write(root, "src/ui/bridge/Hardware.cpp", hardware)
        hardware = read(root, "src/ui/bridge/Hardware.cpp")
    if "KLYSTRAL_RUNTIME_READINESS_PE64" not in hardware:
        anchor = "bool ngxLocalIdentityAvailable("
        if hardware.count(anchor) != 1:
            raise RuntimeError("Hardware.cpp is missing the runtime identity helper")
        hardware = hardware.replace(anchor, PE_HELPER + anchor, 1)
        write(root, "src/ui/bridge/Hardware.cpp", hardware)
    patch_once(root, "src/ui/bridge/Hardware.cpp", DLSS_OLD, DLSS_NEW, MARKER)
    patch_once(root, "src/ui/bridge/Hardware.cpp", NGX_ADD_OLD, NGX_ADD_NEW, "KLYSTRAL_RUNTIME_READINESS_NGX_HELPER")
    patch_once(root, "src/ui/bridge/Hardware.cpp", NR2_OLD, NR2_NEW, "KLYSTRAL_RUNTIME_READINESS_NR2")
    patch_once(root, "src/ui/bridge/Hardware.cpp", NR3_OLD, NR3_NEW, "KLYSTRAL_RUNTIME_READINESS_NR3")
    patch_once(root, "src/ui/bridge/Hardware.cpp", SR0_OLD, SR0_NEW, "KLYSTRAL_RUNTIME_READINESS_SR0")
    patch_once(root, "include/veyra/ui/QmlPlayerBridge.h", BRIDGE_OLD, BRIDGE_NEW, "copyRuntimeReadinessReport")
    patch_once(root, "src/ui/bridge/Hardware.cpp", IMPL_OLD, IMPL_NEW, "QmlPlayerBridge::refreshEffectCapabilities()")
    patch_once(root, "qml/Veyra/SettingsPage.qml", UI_ANCHOR, UI_INSERT, "runtimeReadinessRow")
    upsert_catalog(root)


def verify(root: Path) -> bool:
    hardware = read(root, "src/ui/bridge/Hardware.cpp")
    header = read(root, "include/veyra/ui/QmlPlayerBridge.h")
    qml = read(root, "qml/Veyra/SettingsPage.qml")
    catalog = json.loads(read(root, "i18n/catalog.json"))
    entries = {row.get("zh"): row for row in catalog.get("entries", [])}
    checks = {
        "NVIDIA NGX backends require a valid identity": "KLYSTRAL_RUNTIME_READINESS_NGX_HELPER" in hardware and all(
            marker in hardware for marker in (MARKER, "KLYSTRAL_RUNTIME_READINESS_NR2", "KLYSTRAL_RUNTIME_READINESS_NR3", "KLYSTRAL_RUNTIME_READINESS_SR0")
        ) and "ngxLocalIdentityAvailable(nr)" in hardware,
        "runtime folder actions are implemented": "refreshEffectCapabilities" in header and "openNvidiaRuntimeFolder" in header and "QmlPlayerBridge::openNvidiaRuntimeFolder()" in hardware and
            "openVendorRuntimeFolder" in header and "QmlPlayerBridge::openVendorRuntimeFolder(const QString& vendor)" in hardware and
            all(f'openVendorRuntimeFolder(\"{vendor}\")' in qml for vendor in ("nvidia-vfg", "amd", "intel", "rife")) and
            all(marker in hardware for marker in ('L"runtime_local"/L"nvidia-vfg"', 'L"runtime_local"/L"amd"', 'L"runtime_local"/L"intel"', 'L"runtime"/L"rife"')),
        "runtime help opens the packaged guide and copies a readiness report":
            "openNvidiaRuntimeGuide" in header and "copyRuntimeReadinessReport" in header and
            "runtime::localRuntimeDirectory()/L\"README.txt\"" in hardware and
            all(f'{{"{key}"' in hardware for key in ("nr2", "nr3", "sr0", "dlss", "hdr", "vfg")) and
            "QmlPlayerBridge::openNvidiaRuntimeGuide()" in hardware and
            "QmlPlayerBridge::copyRuntimeReadinessReport()" in hardware and
            "copyRuntimeReadinessReport" in qml and "openNvidiaRuntimeGuide" in qml,
        "settings show NVIDIA runtime readiness and DLSS source/licensing links": "runtimeReadinessRow" in qml and all(f'id: "{key}"' in qml for key in ("nr2", "nr3", "sr0", "dlss", "hdr", "vfg")) and all(url in qml for url in ("techpowerup.com/download/nvidia-dlss-dll/", "techpowerup.com/download/nvidia-dlss-3-frame-generation-dll/", "github.com/NVIDIA/DLSS/blob/main/LICENSE.txt")),
        "all new user-facing strings have full translations": all(
            zh in entries and all(entries[zh].get(lang) for lang in ("zh-TW", "en", "ja", "ko", "es", "fr", "de", "pt-BR", "ru"))
            for zh in ("\u8FD0\u884C\u7EC4\u4EF6\u72B6\u6001", "\u68C0\u67E5\u672C\u5730\u8FD0\u884C\u7EC4\u4EF6\u6587\u4EF6\u548C\u786C\u4EF6\u8981\u6C42；\u5B9E\u9645\u517C\u5BB9\u6027\u4F1A\u5728\u542F\u7528\u6548\u679C\u65F6\u9A8C\u8BC1。",
                       "\u4F9B\u5E94\u5546\u8FD0\u884C\u7EC4\u4EF6\u76EE\u5F55", "\u6253\u5F00\u672C\u5730\u76EE\u5F55\u4EE5\u68C0\u67E5\u7EC4\u4EF6，\u6216\u6DFB\u52A0\u4F60\u6709\u6743\u4F7F\u7528\u7684\u6587\u4EF6。Klystral \u4E0D\u4F1A\u4E0B\u8F7D\u6216\u5B89\u88C5\u8FD9\u4E9B\u6587\u4EF6。",
                       "\u65E0\u6CD5\u6253\u5F00\u8FD0\u884C\u7EC4\u4EF6\u76EE\u5F55：%1", "\u6253\u5F00\u76EE\u5F55", "NVIDIA \u89C6\u9891\u5E27\u751F\u6210",
                       "AMD FRC \u4E0E\u89C6\u9891\u8D85\u5206\u8FA8\u7387", "Intel XeSS", "RIFE（DirectML）",
                       "DLSS \u8D85\u5206\u8FA8\u7387\u548C\u5E27\u751F\u6210\u90FD\u9700\u8981 runtime_local/config/ngx-local.json。",
                       "DLSS \u8FD0\u884C\u7EC4\u4EF6\u4E0B\u8F7D",
                       "\u6253\u5F00 TechPowerUp \u4E0B\u8F7D\u9875，\u4E0B\u8F7D\u5E76\u89E3\u538B ZIP，\u5C06\u6307\u5B9A DLL \u653E\u5165 runtime_local/nvidia，\u7136\u540E\u70B9\u51FB\u4E0A\u65B9\u5237\u65B0。Klystral \u4E0D\u4F1A\u6253\u5305\u8FD9\u4E9B\u6587\u4EF6。",
                       "\u524D\u5F80 TechPowerUp \u4E0B\u8F7D", "NVIDIA \u8BB8\u53EF\u4E0E\u6761\u6B3E",
                       "\u5206\u4EAB\u8FD0\u884C\u7EC4\u4EF6\u524D，\u8BF7\u5148\u67E5\u770B\u9002\u7528\u4E8E\u8BE5\u6587\u4EF6\u7684 NVIDIA \u6761\u6B3E。", "\u6253\u5F00 NVIDIA \u8BB8\u53EF",
                       "\u5149\u7EBF\u91CD\u5EFA\u4E0D\u662F Klystral \u7684\u89C6\u9891\u6548\u679C；\u5B83\u9700\u8981\u6E38\u620F\u6E32\u67D3\u8F93\u5165。",
                       "\u7F3A\u5C11 DLSS \u5E27\u751F\u6210\u8FD0\u884C\u7EC4\u4EF6：runtime_local/nvidia/nvngx_dlssg.dll",
                       "\u7F3A\u5C11 DLSS \u8D85\u5206\u8FD0\u884C\u7EC4\u4EF6：runtime_local/nvidia/nvngx_dlss.dll",
                       "\u7F3A\u5C11\u6709\u6548\u7684 NGX \u8EAB\u4EFD\u6587\u4EF6：runtime_local/config/ngx-local.json",
                       "\u8FD0\u884C\u7EC4\u4EF6\u5E2E\u52A9", "\u6253\u5F00\u5B89\u88C5\u6307\u5357", "\u590D\u5236\u8FD0\u884C\u7EC4\u4EF6\u62A5\u544A",
                       "\u5728\u672C\u673A\u6253\u5F00 NVIDIA \u5B89\u88C5\u8BF4\u660E，\u6216\u590D\u5236\u8FD0\u884C\u7EC4\u4EF6\u72B6\u6001\u7528\u4E8E\u6392\u969C；\u62A5\u544A\u4E0D\u4F1A\u81EA\u52A8\u53D1\u9001。",
                       "\u8FD0\u884C\u7EC4\u4EF6\u62A5\u544A\u5DF2\u590D\u5236\u5230\u526A\u8D34\u677F", "\u65E0\u6CD5\u6253\u5F00 NVIDIA \u8FD0\u884C\u7EC4\u4EF6\u6307\u5357", "\u526A\u8D34\u677F\u4E0D\u53EF\u7528")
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

