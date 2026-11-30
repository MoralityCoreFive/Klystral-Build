#!/usr/bin/env python3
"""Add a live NVIDIA runtime readiness panel to Klystral's settings."""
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
        "zh": "DLSS Frame Generation 还需要 runtime_local/config/ngx-local.json。",
        "src": "qml/SettingsPage.qml", "zh-TW": "DLSS 畫格生成還需要 runtime_local/config/ngx-local.json。",
        "en": "DLSS Frame Generation also requires runtime_local/config/ngx-local.json.",
        "ja": "DLSS フレーム生成には runtime_local/config/ngx-local.json も必要です。",
        "ko": "DLSS 프레임 생성에는 runtime_local/config/ngx-local.json도 필요합니다.",
        "es": "DLSS Frame Generation también requiere runtime_local/config/ngx-local.json.",
        "fr": "DLSS Frame Generation nécessite également runtime_local/config/ngx-local.json.",
        "de": "DLSS Frame Generation benötigt außerdem runtime_local/config/ngx-local.json.",
        "pt-BR": "DLSS Frame Generation também precisa de runtime_local/config/ngx-local.json.",
        "ru": "Для DLSS Frame Generation также нужен runtime_local/config/ngx-local.json.",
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
    Q_INVOKABLE void openNvidiaRuntimeFolder();'''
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
                            hint: qsTr("DLSS Frame Generation 还需要 runtime_local/config/ngx-local.json。")
                            Row {
                                spacing: 6
                                VButton { text: qsTr("刷新"); onClicked: veyra.refreshEffectCapabilities() }
                                VButton { text: qsTr("打开目录"); onClicked: veyra.openNvidiaRuntimeFolder() }
                            }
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
    patch_once(root, "include/veyra/ui/QmlPlayerBridge.h", BRIDGE_OLD, BRIDGE_NEW, "openNvidiaRuntimeFolder")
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
        "settings show NVIDIA runtime readiness": "runtimeReadinessRow" in qml and all(f'id: "{key}"' in qml for key in ("nr2", "nr3", "sr0", "dlss", "hdr", "vfg")),
        "all new user-facing strings have full translations": all(
            zh in entries and all(entries[zh].get(lang) for lang in ("zh-TW", "en", "ja", "ko", "es", "fr", "de", "pt-BR", "ru"))
            for zh in ("运行组件状态", "检查本地运行组件文件和硬件要求；实际兼容性会在启用效果时验证。",
                       "DLSS Frame Generation 还需要 runtime_local/config/ngx-local.json。",
                       "缺少 DLSS 帧生成运行组件：runtime_local/nvidia/nvngx_dlssg.dll",
                       "缺少 DLSS 超分运行组件：runtime_local/nvidia/nvngx_dlss.dll",
                       "缺少有效的 NGX 身份文件：runtime_local/config/ngx-local.json")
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

