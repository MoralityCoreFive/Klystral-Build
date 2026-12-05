#!/usr/bin/env python3
"""Add NVIDIA runtime readiness, setup help and a copyable diagnostic report."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


MARKER = "KLYSTRAL_RUNTIME_READINESS_DLSS"
CATALOG_TRANSLATIONS = [
    {
        "zh": "运行组件状态", "src": "qml/SettingsPage.qml", "zh-TW": "執行元件狀態",
        "en": "Runtime readiness", "ja": "ランタイムの準備状況", "ko": "런타임 준비 상태",
        "es": "Estado de los componentes", "fr": "État des composants", "de": "Laufzeitstatus",
        "pt-BR": "Estado dos componentes", "ru": "Состояние компонентов",
    },
    {
        "zh": "检查本地运行组件文件和硬件要求；实际兼容性会在启用效果时验证。",
        "src": "qml/SettingsPage.qml", "zh-TW": "檢查本機執行元件檔案與硬體需求；實際相容性會在啟用效果時驗證。",
        "en": "Checks local runtime files and hardware requirements; actual compatibility is verified when you enable an effect.",
        "ja": "ローカルのランタイムファイルとハードウェア要件を確認します。実際の互換性はエフェクトを有効にしたときに検証されます。",
        "ko": "로컬 런타임 파일과 하드웨어 요구 사항을 확인합니다. 실제 호환성은 효과를 켤 때 검증됩니다.",
        "es": "Comprueba los archivos locales y los requisitos de hardware; la compatibilidad real se verifica al activar un efecto.",
        "fr": "Vérifie les fichiers locaux et le matériel requis ; la compatibilité réelle est vérifiée à l’activation d’un effet.",
        "de": "Prüft lokale Laufzeitdateien und Hardwareanforderungen; die tatsächliche Kompatibilität wird beim Aktivieren eines Effekts geprüft.",
        "pt-BR": "Verifica os arquivos locais e os requisitos de hardware; a compatibilidade real é validada ao ativar um efeito.",
        "ru": "Проверяются локальные файлы и требования к оборудованию; совместимость проверяется при включении эффекта.",
    },
    {
        "zh": "DLSS 超分辨率和帧生成都需要 runtime_local/config/ngx-local.json。",
        "src": "qml/SettingsPage.qml", "zh-TW": "DLSS 超解析與畫格生成都需要 runtime_local/config/ngx-local.json。",
        "en": "DLSS Super Resolution and Frame Generation both require runtime_local/config/ngx-local.json.",
        "ja": "DLSS Super Resolution と Frame Generation の両方に runtime_local/config/ngx-local.json が必要です。",
        "ko": "DLSS Super Resolution과 Frame Generation 모두 runtime_local/config/ngx-local.json이 필요합니다.",
        "es": "DLSS Super Resolution y Frame Generation requieren runtime_local/config/ngx-local.json.",
        "fr": "DLSS Super Resolution et Frame Generation nécessitent toutes deux runtime_local/config/ngx-local.json.",
        "de": "DLSS Super Resolution und Frame Generation benötigen beide runtime_local/config/ngx-local.json.",
        "pt-BR": "DLSS Super Resolution e Frame Generation precisam de runtime_local/config/ngx-local.json.",
        "ru": "Для DLSS Super Resolution и Frame Generation требуется runtime_local/config/ngx-local.json.",
    },
    {
        "zh": "缺少 DLSS 帧生成运行组件：runtime_local/nvidia/nvngx_dlssg.dll",
        "src": "src/ui/bridge/Hardware.cpp", "zh-TW": "缺少 DLSS 畫格生成執行元件：runtime_local/nvidia/nvngx_dlssg.dll",
        "en": "Missing DLSS Frame Generation runtime: runtime_local/nvidia/nvngx_dlssg.dll",
        "ja": "DLSS フレーム生成ランタイムがありません: runtime_local/nvidia/nvngx_dlssg.dll",
        "ko": "DLSS 프레임 생성 런타임이 없습니다: runtime_local/nvidia/nvngx_dlssg.dll",
        "es": "Falta el runtime de generación de fotogramas DLSS: runtime_local/nvidia/nvngx_dlssg.dll",
        "fr": "Runtime DLSS Frame Generation manquant : runtime_local/nvidia/nvngx_dlssg.dll",
        "de": "DLSS-Frame-Generation-Laufzeit fehlt: runtime_local/nvidia/nvngx_dlssg.dll",
        "pt-BR": "Runtime de geração de quadros DLSS ausente: runtime_local/nvidia/nvngx_dlssg.dll",
        "ru": "Отсутствует runtime генерации кадров DLSS: runtime_local/nvidia/nvngx_dlssg.dll",
    },
    {
        "zh": "缺少 DLSS 超分运行组件：runtime_local/nvidia/nvngx_dlss.dll",
        "src": "src/ui/bridge/Hardware.cpp", "zh-TW": "缺少 DLSS 超解析執行元件：runtime_local/nvidia/nvngx_dlss.dll",
        "en": "Missing DLSS Super Resolution runtime: runtime_local/nvidia/nvngx_dlss.dll",
        "ja": "DLSS 超解像ランタイムがありません: runtime_local/nvidia/nvngx_dlss.dll",
        "ko": "DLSS 초해상도 런타임이 없습니다: runtime_local/nvidia/nvngx_dlss.dll",
        "es": "Falta el runtime de superresolución DLSS: runtime_local/nvidia/nvngx_dlss.dll",
        "fr": "Runtime DLSS Super Resolution manquant : runtime_local/nvidia/nvngx_dlss.dll",
        "de": "DLSS-Super-Resolution-Laufzeit fehlt: runtime_local/nvidia/nvngx_dlss.dll",
        "pt-BR": "Runtime de super-resolução DLSS ausente: runtime_local/nvidia/nvngx_dlss.dll",
        "ru": "Отсутствует runtime сверхвысокого разрешения DLSS: runtime_local/nvidia/nvngx_dlss.dll",
    },
    {
        "zh": "缺少有效的 NGX 身份文件：runtime_local/config/ngx-local.json",
        "src": "src/ui/bridge/Hardware.cpp", "zh-TW": "缺少有效的 NGX 身分檔案：runtime_local/config/ngx-local.json",
        "en": "Missing a valid NGX identity file: runtime_local/config/ngx-local.json",
        "ja": "有効な NGX ID ファイルがありません: runtime_local/config/ngx-local.json",
        "ko": "유효한 NGX ID 파일이 없습니다: runtime_local/config/ngx-local.json",
        "es": "Falta un archivo de identidad NGX válido: runtime_local/config/ngx-local.json",
        "fr": "Fichier d’identité NGX valide manquant : runtime_local/config/ngx-local.json",
        "de": "Eine gültige NGX-Identitätsdatei fehlt: runtime_local/config/ngx-local.json",
        "pt-BR": "Arquivo de identidade NGX válido ausente: runtime_local/config/ngx-local.json",
        "ru": "Отсутствует корректный файл идентификатора NGX: runtime_local/config/ngx-local.json",
    },
    {
        "zh": "运行组件帮助", "src": "qml/SettingsPage.qml", "zh-TW": "執行元件說明",
        "en": "Runtime help", "ja": "ランタイムのヘルプ", "ko": "런타임 도움말",
        "es": "Ayuda de runtimes", "fr": "Aide sur les runtimes", "de": "Laufzeithilfe",
        "pt-BR": "Ajuda dos runtimes", "ru": "Справка по средам выполнения",
    },
    {
        "zh": "打开安装指南", "src": "qml/SettingsPage.qml", "zh-TW": "開啟安裝指南",
        "en": "Open setup guide", "ja": "セットアップガイドを開く", "ko": "설정 가이드 열기",
        "es": "Abrir guía de instalación", "fr": "Ouvrir le guide d’installation", "de": "Einrichtungsanleitung öffnen",
        "pt-BR": "Abrir guia de instalação", "ru": "Открыть руководство по настройке",
    },
    {
        "zh": "复制运行组件报告", "src": "qml/SettingsPage.qml", "zh-TW": "複製執行元件報告",
        "en": "Copy runtime report", "ja": "ランタイムレポートをコピー", "ko": "런타임 보고서 복사",
        "es": "Copiar informe de runtimes", "fr": "Copier le rapport des runtimes", "de": "Laufzeitbericht kopieren",
        "pt-BR": "Copiar relatório dos runtimes", "ru": "Скопировать отчет о средах выполнения",
    },
    {
        "zh": "在本机打开 NVIDIA 安装说明，或复制运行组件状态用于排障；报告不会自动发送。",
        "src": "qml/SettingsPage.qml", "zh-TW": "在本機開啟 NVIDIA 安裝說明，或複製執行元件狀態以利排解；報告不會自動傳送。",
        "en": "Open the NVIDIA setup notes or copy runtime status for troubleshooting. Reports are never sent automatically.",
        "ja": "NVIDIA のセットアップ手順を開くか、トラブルシューティング用にランタイム状態をコピーします。レポートは自動送信されません。",
        "ko": "NVIDIA 설정 안내를 열거나 문제 해결을 위해 런타임 상태를 복사합니다. 보고서는 자동 전송되지 않습니다.",
        "es": "Abre las instrucciones de NVIDIA o copia el estado de los runtimes para diagnosticar problemas. Los informes nunca se envían automáticamente.",
        "fr": "Ouvrez les instructions NVIDIA ou copiez l’état des runtimes pour le dépannage. Les rapports ne sont jamais envoyés automatiquement.",
        "de": "Öffnet die NVIDIA-Anleitung oder kopiert Laufzeitstatus zur Fehlersuche. Berichte werden nie automatisch gesendet.",
        "pt-BR": "Abra as instruções da NVIDIA ou copie o estado dos runtimes para solucionar problemas. Os relatórios nunca são enviados automaticamente.",
        "ru": "Откройте инструкции NVIDIA или скопируйте состояние компонентов для диагностики. Отчеты не отправляются автоматически.",
    },
    {
        "zh": "运行组件报告已复制到剪贴板", "src": "src/ui/bridge/Hardware.cpp", "zh-TW": "執行元件報告已複製到剪貼簿",
        "en": "Runtime readiness report copied to clipboard", "ja": "ランタイムの準備状況レポートをクリップボードにコピーしました",
        "ko": "런타임 준비 상태 보고서를 클립보드에 복사했습니다", "es": "Informe de estado de runtimes copiado al portapapeles",
        "fr": "Rapport d’état des runtimes copié dans le presse-papiers", "de": "Laufzeitstatusbericht in die Zwischenablage kopiert",
        "pt-BR": "Relatório de estado dos runtimes copiado para a área de transferência", "ru": "Отчет о готовности компонентов скопирован в буфер обмена",
    },
    {
        "zh": "无法打开 NVIDIA 运行组件指南", "src": "src/ui/bridge/Hardware.cpp", "zh-TW": "無法開啟 NVIDIA 執行元件指南",
        "en": "Could not open the NVIDIA runtime guide", "ja": "NVIDIA ランタイムガイドを開けませんでした",
        "ko": "NVIDIA 런타임 가이드를 열 수 없습니다", "es": "No se pudo abrir la guía de runtimes de NVIDIA",
        "fr": "Impossible d’ouvrir le guide des runtimes NVIDIA", "de": "Die NVIDIA-Laufzeitanleitung konnte nicht geöffnet werden",
        "pt-BR": "Não foi possível abrir o guia de runtimes da NVIDIA", "ru": "Не удалось открыть руководство NVIDIA по компонентам",
    },
    {
        "zh": "剪贴板不可用", "src": "src/ui/bridge/Hardware.cpp", "zh-TW": "剪貼簿無法使用",
        "en": "Clipboard is unavailable", "ja": "クリップボードを使用できません",
        "ko": "클립보드를 사용할 수 없습니다", "es": "El portapapeles no está disponible",
        "fr": "Le presse-papiers est indisponible", "de": "Die Zwischenablage ist nicht verfügbar",
        "pt-BR": "A área de transferência está indisponível", "ru": "Буфер обмена недоступен",
    },
    {
        "zh": "DLSS 运行组件下载", "src": "qml/SettingsPage.qml", "zh-TW": "DLSS 執行元件下載",
        "en": "DLSS runtime downloads", "ja": "DLSS ランタイムのダウンロード", "ko": "DLSS 런타임 다운로드",
        "es": "Descargas de runtimes DLSS", "fr": "Téléchargements des runtimes DLSS", "de": "DLSS-Laufzeitdownloads",
        "pt-BR": "Downloads de runtimes DLSS", "ru": "Загрузки среды выполнения DLSS",
    },
    {
        "zh": "打开 TechPowerUp 下载页，下载并解压 ZIP，将指定 DLL 放入 runtime_local/nvidia，然后点击上方刷新。Klystral 不会打包这些文件。",
        "src": "qml/SettingsPage.qml", "zh-TW": "開啟 TechPowerUp 下載頁面，下載並解壓 ZIP，將指定 DLL 放入 runtime_local/nvidia，然後點選上方重新整理。Klystral 不會封裝這些檔案。",
        "en": "Open the TechPowerUp page, download and extract the ZIP, place the named DLL in runtime_local/nvidia, then select Refresh above. Klystral does not bundle these files.",
        "ja": "TechPowerUp のページを開き、ZIP をダウンロードして展開し、指定の DLL を runtime_local/nvidia に配置してから上の Refresh を選択してください。Klystral はこれらのファイルを同梱しません。",
        "ko": "TechPowerUp 페이지를 열어 ZIP을 다운로드하고 압축을 푼 뒤 지정된 DLL을 runtime_local/nvidia에 넣고 위의 Refresh를 선택하세요. Klystral은 이 파일을 포함하지 않습니다.",
        "es": "Abre la página de TechPowerUp, descarga y extrae el ZIP, coloca la DLL indicada en runtime_local/nvidia y pulsa Refresh arriba. Klystral no incluye estos archivos.",
        "fr": "Ouvrez la page TechPowerUp, téléchargez et extrayez le ZIP, placez la DLL indiquée dans runtime_local/nvidia, puis sélectionnez Refresh ci-dessus. Klystral ne fournit pas ces fichiers.",
        "de": "Öffne die TechPowerUp-Seite, lade die ZIP-Datei herunter, entpacke sie, lege die angegebene DLL in runtime_local/nvidia und wähle oben Refresh. Klystral bündelt diese Dateien nicht.",
        "pt-BR": "Abra a página da TechPowerUp, baixe e extraia o ZIP, coloque a DLL indicada em runtime_local/nvidia e selecione Refresh acima. O Klystral não inclui esses arquivos.",
        "ru": "Откройте страницу TechPowerUp, скачайте и распакуйте ZIP, поместите указанную DLL в runtime_local/nvidia и нажмите Refresh выше. Klystral не включает эти файлы.",
    },
    {
        "zh": "前往 TechPowerUp 下载", "src": "qml/SettingsPage.qml", "zh-TW": "前往 TechPowerUp 下載",
        "en": "TechPowerUp download", "ja": "TechPowerUp のダウンロード", "ko": "TechPowerUp 다운로드",
        "es": "Descarga de TechPowerUp", "fr": "Téléchargement TechPowerUp", "de": "TechPowerUp-Download",
        "pt-BR": "Download da TechPowerUp", "ru": "Загрузка с TechPowerUp",
    },
    {
        "zh": "NVIDIA 许可与条款", "src": "qml/SettingsPage.qml", "zh-TW": "NVIDIA 授權與條款",
        "en": "NVIDIA license and terms", "ja": "NVIDIA のライセンスと規約", "ko": "NVIDIA 라이선스 및 약관",
        "es": "Licencia y términos de NVIDIA", "fr": "Licence et conditions NVIDIA", "de": "NVIDIA-Lizenz und Bedingungen",
        "pt-BR": "Licença e termos da NVIDIA", "ru": "Лицензия и условия NVIDIA",
    },
    {
        "zh": "分享运行组件前，请先查看适用于该文件的 NVIDIA 条款。",
        "src": "qml/SettingsPage.qml", "zh-TW": "分享執行元件前，請先檢視適用於該檔案的 NVIDIA 條款。",
        "en": "Review the NVIDIA terms that apply to the exact runtime before sharing it.",
        "ja": "ランタイムを共有する前に、そのファイルに適用される NVIDIA の規約を確認してください。",
        "ko": "런타임을 공유하기 전에 해당 파일에 적용되는 NVIDIA 약관을 확인하세요.",
        "es": "Revisa los términos de NVIDIA aplicables a ese runtime antes de compartirlo.",
        "fr": "Consultez les conditions NVIDIA applicables au runtime concerné avant de le partager.",
        "de": "Prüfe vor dem Teilen die für die konkrete Laufzeit geltenden NVIDIA-Bedingungen.",
        "pt-BR": "Confira os termos da NVIDIA aplicáveis ao runtime específico antes de compartilhá-lo.",
        "ru": "Перед распространением проверьте условия NVIDIA, применимые к конкретной среде выполнения.",
    },
    {
        "zh": "打开 NVIDIA 许可", "src": "qml/SettingsPage.qml", "zh-TW": "開啟 NVIDIA 授權",
        "en": "Open NVIDIA license", "ja": "NVIDIA ライセンスを開く", "ko": "NVIDIA 라이선스 열기",
        "es": "Abrir licencia de NVIDIA", "fr": "Ouvrir la licence NVIDIA", "de": "NVIDIA-Lizenz öffnen",
        "pt-BR": "Abrir licença da NVIDIA", "ru": "Открыть лицензию NVIDIA",
    },
    {
        "zh": "光线重建不是 Klystral 的视频效果；它需要游戏渲染输入。",
        "src": "qml/SettingsPage.qml", "zh-TW": "光線重建不是 Klystral 的影片效果；它需要遊戲算繪輸入。",
        "en": "Ray Reconstruction is not a Klystral video effect; it needs game-render inputs.",
        "ja": "Ray Reconstruction は Klystral の映像エフェクトではなく、ゲームのレンダリング入力が必要です。",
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
DLSS_OLD = '''    add("dlss", H::Nvidia, exists(nr / "nvngx_dlssg.dll"), QObject::tr("需要 NVIDIA RTX 显卡"));'''
DLSS_NEW = '''    // KLYSTRAL_RUNTIME_READINESS_DLSS: DLSS-G needs its DLL and package-matched NGX identity.
    const bool dlssHardware=ui::hardwareSupports(H::Nvidia,gpu);
    const bool dlssRuntime=exists(nr/"nvngx_dlssg.dll");
    const QString dlssReason=!dlssHardware?QObject::tr("需要 NVIDIA RTX 显卡"):
        !dlssRuntime?QObject::tr("缺少 DLSS 帧生成运行组件：runtime_local/nvidia/nvngx_dlssg.dll"):
        !ngxIdentity?QObject::tr("缺少有效的 NGX 身份文件：runtime_local/config/ngx-local.json"):QString{};
    out["dlss"]=QVariantMap{{"available",dlssHardware&&dlssRuntime&&ngxIdentity},{"reason",dlssReason}};'''
NGX_ADD_OLD = '''    auto add = [&](const QString& id, H hardware, bool files, const QString& requirement) {
        const bool supported = ui::hardwareSupports(hardware, gpu);
        out[id] = QVariantMap{{"available", supported && files}, {"reason", !supported ? requirement : !files ? QObject::tr("当前包缺少此功能的运行组件") : QString{}}};
    };
'''
NGX_ADD_NEW = '''    auto add = [&](const QString& id, H hardware, bool files, const QString& requirement) {
        const bool supported = ui::hardwareSupports(hardware, gpu);
        out[id] = QVariantMap{{"available", supported && files}, {"reason", !supported ? requirement : !files ? QObject::tr("当前包缺少此功能的运行组件") : QString{}}};
    };
    // KLYSTRAL_RUNTIME_READINESS_NGX_HELPER: these effects initialize NGX core.
    const bool ngxIdentity=ngxLocalIdentityAvailable(nr);
    const QString ngxIdentityReason=QObject::tr("缺少有效的 NGX 身份文件：runtime_local/config/ngx-local.json");
    auto addNgx=[&](const QString& id,H hardware,bool files,const QString& requirement){
        const bool supported=ui::hardwareSupports(hardware,gpu);
        const bool available=supported&&files&&ngxIdentity;
        const QString reason=!supported?requirement:!files?QObject::tr("当前包缺少此功能的运行组件"):!ngxIdentity?ngxIdentityReason:QString{};
        out[id]=QVariantMap{{"available",available},{"reason",reason}};
    };
'''
NR2_OLD = '''    add("nr2", H::NvidiaNrSf, exists(nr / "nr-ampere/nvngx_dlssnr.dll"), QObject::tr("需要 NVIDIA RTX 显卡"));'''
NR2_NEW = '''    // KLYSTRAL_RUNTIME_READINESS_NR2
    addNgx("nr2", H::NvidiaNrSf, exists(nr / "nr-ampere/nvngx_dlssnr.dll"), QObject::tr("需要 NVIDIA RTX 显卡"));'''
NR3_OLD = '''    add("nr3", H::NvidiaNr50, nrOriginalFiles, QObject::tr("需要 NVIDIA RTX 50 / Blackwell"));'''
NR3_NEW = '''    // KLYSTRAL_RUNTIME_READINESS_NR3
    addNgx("nr3", H::NvidiaNr50, nrOriginalFiles, QObject::tr("需要 NVIDIA RTX 50 / Blackwell"));'''
SR0_OLD = '''    add("sr0", H::Nvidia, exists(nr / "nvngx_dlss.dll"), QObject::tr("需要 NVIDIA RTX 显卡"));'''
SR0_NEW = '''    // KLYSTRAL_RUNTIME_READINESS_SR0
    const bool dlssSrRuntime=exists(nr/"nvngx_dlss.dll");
    const bool dlssSrHardware=ui::hardwareSupports(H::Nvidia,gpu);
    const QString dlssSrReason=!dlssSrHardware?QObject::tr("需要 NVIDIA RTX 显卡"):
        !dlssSrRuntime?QObject::tr("缺少 DLSS 超分运行组件：runtime_local/nvidia/nvngx_dlss.dll"):
        !ngxIdentity?ngxIdentityReason:QString{};
    out["sr0"]=QVariantMap{{"available",dlssSrHardware&&dlssSrRuntime&&ngxIdentity},{"reason",dlssSrReason}};'''
BRIDGE_OLD = '''    Q_INVOKABLE QVariantMap effectAvailability(const QString& id) const;'''
BRIDGE_NEW = '''    Q_INVOKABLE QVariantMap effectAvailability(const QString& id) const;
    Q_INVOKABLE void refreshEffectCapabilities();
    Q_INVOKABLE void openNvidiaRuntimeFolder();
    Q_INVOKABLE void openNvidiaRuntimeGuide();
    Q_INVOKABLE void openRuntimeInventory();
    Q_INVOKABLE void copyRuntimeReadinessReport();'''
UI_ANCHOR = '''                    VGroup {
                        // Reported by the engine's component state rather than a
                        // hand-written list that could drift from the package.
                        Repeater {'''
UI_INSERT = '''                    VGroup {
                        VH2 { text: qsTr("运行组件状态") }
                        Text {
                            Layout.fillWidth: true
                            text: qsTr("检查本地运行组件文件和硬件要求；实际兼容性会在启用效果时验证。")
                            color: Theme.t2
                            font.family: Theme.fontUi
                            font.pixelSize: Theme.fsBody
                            wrapMode: Text.WordWrap
                        }
                        VRow {
                            label: "runtime_local/nvidia"
                            hint: qsTr("DLSS 超分辨率和帧生成都需要 runtime_local/config/ngx-local.json。")
                            Row {
                                spacing: 6
                                VButton { text: qsTr("刷新"); onClicked: veyra.refreshEffectCapabilities() }
                                VButton { text: qsTr("打开目录"); onClicked: veyra.openNvidiaRuntimeFolder() }
                            }
                        }
                        VRow {
                            label: qsTr("运行组件帮助")
                            hint: qsTr("在本机打开 NVIDIA 安装说明，或复制运行组件状态用于排障；报告不会自动发送。")
                            Row {
                                spacing: 6
                                VButton { text: qsTr("打开安装指南"); onClicked: veyra.openNvidiaRuntimeGuide() }
                                VButton { text: qsTr("复制运行组件报告"); onClicked: veyra.copyRuntimeReadinessReport() }
                            }
                        }
                        VRow {
                            label: qsTr("Runtime inventory")
                            hint: qsTr("Inspect installed files, versions, sizes and hashes across vendors.")
                            VButton { text: qsTr("Open inventory"); onClicked: veyra.openRuntimeInventory() }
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
                                    text: runtimeReadinessRow.capability.available ? qsTr("可用") : qsTr("不可用")
                                    kind: runtimeReadinessRow.capability.available ? "ok" : "warn"
                                }
                            }
                        }
                    }
                    VGroup {
                        VH2 { text: qsTr("DLSS 运行组件下载") }
                        Text {
                            Layout.fillWidth: true
                            text: qsTr("打开 TechPowerUp 下载页，下载并解压 ZIP，将指定 DLL 放入 runtime_local/nvidia，然后点击上方刷新。Klystral 不会打包这些文件。")
                            color: Theme.t2
                            font.family: Theme.fontUi
                            font.pixelSize: Theme.fsBody
                            wrapMode: Text.WordWrap
                        }
                        VRow {
                            label: "DLSS Super Resolution"
                            hint: "nvngx_dlss.dll → runtime_local/nvidia"
                            VButton {
                                text: qsTr("前往 TechPowerUp 下载")
                                onClicked: Qt.openUrlExternally("https://www.techpowerup.com/download/nvidia-dlss-dll/")
                            }
                        }
                        VRow {
                            label: "DLSS Frame Generation"
                            hint: "nvngx_dlssg.dll → runtime_local/nvidia"
                            VButton {
                                text: qsTr("前往 TechPowerUp 下载")
                                onClicked: Qt.openUrlExternally("https://www.techpowerup.com/download/nvidia-dlss-3-frame-generation-dll/")
                            }
                        }
                        VRow {
                            label: qsTr("NVIDIA 许可与条款")
                            hint: qsTr("分享运行组件前，请先查看适用于该文件的 NVIDIA 条款。")
                            VButton {
                                text: qsTr("打开 NVIDIA 许可")
                                onClicked: Qt.openUrlExternally("https://github.com/NVIDIA/DLSS/blob/main/LICENSE.txt")
                            }
                        }
                        Text {
                            Layout.fillWidth: true
                            text: qsTr("光线重建不是 Klystral 的视频效果；它需要游戏渲染输入。")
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
        emit notice(tr("无法打开目录：%1").arg(directory),true);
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
        emit notice(tr("无法打开 NVIDIA 运行组件指南"),true);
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
    if(!clipboard){emit notice(tr("剪贴板不可用"),true);return;}
    clipboard->setText(lines.join(QLatin1Char('\\n')));
    emit notice(tr("运行组件报告已复制到剪贴板"),false);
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
    if "bool ngxLocalIdentityAvailable(" not in hardware:
        anchor = "static QVariantMap scanEffectCapabilities() {"
        if hardware.count(anchor) != 1:
            raise RuntimeError("Hardware.cpp is missing the capability scan function")
        hardware = hardware.replace(anchor, HARDWARE_HELPER + anchor, 1)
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
        "runtime folder actions are implemented": "refreshEffectCapabilities" in header and "openNvidiaRuntimeFolder" in header and "QmlPlayerBridge::openNvidiaRuntimeFolder()" in hardware,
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
            for zh in ("运行组件状态", "检查本地运行组件文件和硬件要求；实际兼容性会在启用效果时验证。",
                       "DLSS 超分辨率和帧生成都需要 runtime_local/config/ngx-local.json。",
                       "DLSS 运行组件下载",
                       "打开 TechPowerUp 下载页，下载并解压 ZIP，将指定 DLL 放入 runtime_local/nvidia，然后点击上方刷新。Klystral 不会打包这些文件。",
                       "前往 TechPowerUp 下载", "NVIDIA 许可与条款",
                       "分享运行组件前，请先查看适用于该文件的 NVIDIA 条款。", "打开 NVIDIA 许可",
                       "光线重建不是 Klystral 的视频效果；它需要游戏渲染输入。",
                       "缺少 DLSS 帧生成运行组件：runtime_local/nvidia/nvngx_dlssg.dll",
                       "缺少 DLSS 超分运行组件：runtime_local/nvidia/nvngx_dlss.dll",
                       "缺少有效的 NGX 身份文件：runtime_local/config/ngx-local.json",
                       "运行组件帮助", "打开安装指南", "复制运行组件报告",
                       "在本机打开 NVIDIA 安装说明，或复制运行组件状态用于排障；报告不会自动发送。",
                       "运行组件报告已复制到剪贴板", "无法打开 NVIDIA 运行组件指南", "剪贴板不可用")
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

