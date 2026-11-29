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
            return node.replace("Veyra", "Klystral")
        return node
    write(path, json.dumps(visit(data), ensure_ascii=False, indent=2) + "\n")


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
            "Klystral project/version": "project(klystral VERSION 0.1.0 LANGUAGES C CXX)" in read(cmake),
            "Klystral portable launcher": 'launcherName = L"Klystral.exe"' in read(ROOT_TREE / "include/veyra/base/PortableLayout.h"),
            "Updater has no implicit repository": 'QUrl endpoint = veyra::portable::releaseApiUrl()' in read(ROOT_TREE / "include/veyra/ui/UpdateChecker.h"),
            "Updater checks for missing endpoint": 'if (endpoint_.isEmpty())' in read(ROOT_TREE / "src/ui/UpdateChecker.cpp"),
            "Klystral icon present": (ROOT_TREE / "assets/veyra.ico").is_file(),
            "Internal QML import directory remains Veyra": 'QStringLiteral("/qml/Veyra")' in read(ROOT_TREE / "apps/veyra-qml/main.cpp"),
            "Internal QML module entry point remains Veyra": 'engine.loadFromModule("Veyra", "Main");' in read(ROOT_TREE / "apps/veyra-qml/main.cpp"),
            "Internal QML module identifier remains Veyra": read(ROOT_TREE / "qml/Veyra/qmldir").startswith("module Veyra\n"),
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
    cm = cm.replace('"Veyra Video Player"', '"Klystral Video Player"')
    cm = cm.replace('"Veyra Launcher"', '"Klystral Launcher"')
    cm = cm.replace('"Veyra Update Worker"', '"Klystral Update Worker"')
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
        if (manual_) emit notice(tr("Klystral updates are disabled until this fork has its own release repository and signing key."), true);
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
            replace_text(candidate, [("Veyra.exe", "Klystral.exe"),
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
        ("Veyra-portable-update-v1.json", "Klystral-portable-update-v1.json"),
        ("Veyra-", "Klystral-"), ("Veyra.exe", "Klystral.exe"),
        ("VEYRA_PORTABLE_V1", "KLYSTRAL_PORTABLE_V1"),
        ("Veyra-portable", "Klystral-portable"),
        ("Veyra.exe", "Klystral.exe"),
    ])
    portable_text = read(portable_script)
    start_pattern = re.compile(r'        bundle\.writestr\(f"\{prefix\}/START-HERE\.txt",\n.*?\n    print\(destination\)', re.S)
    start_replacement = (
        '        bundle.writestr(f"{prefix}/START-HERE.txt",\n'
        '                        "Run Klystral.exe. This is a separate fork with a fresh settings profile.\\n"\n'
        '                        "Automatic updates remain disabled until the Klystral release repository and signing key are configured.\\n")\n'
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
                    'hint: qsTr("Midnight: deep navy surfaces with cyan-to-violet highlights; Classic: neutral dark surfaces")')
    st = st.replace('{ id: "dusk", label: qsTr("日落") }', '{ id: "dusk", label: qsTr("Midnight") }')
    st = st.replace('qsTr("日落配色下打开软件时播放，单击或按任意键可跳过")',
                    'qsTr("Plays on launch with the Midnight palette; click or press any key to skip")')
    st = st.replace('{ id: "orange", c: "#FF8A3D", tip: qsTr("橙色"), duskTip: qsTr("日落渐变") }',
                    '{ id: "cyan", c: "#27DDF4", tip: qsTr("Cyan"), duskTip: qsTr("Cyan to violet") }')
    st = st.replace('(veyra.preferences.accent || "orange") === modelData.id',
                    '(veyra.preferences.accent === "white" ? "white" : "cyan") === modelData.id')
    st = st.replace('modelData.id === "orange"', 'modelData.id === "cyan"')
    st = st.replace('qsTr("橙色")', 'qsTr("Cyan")').replace('qsTr("日落渐变")', 'qsTr("Cyan to violet")')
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
    catalog = ROOT_TREE / "i18n/catalog.json"
    if catalog.is_file():
        transform_catalog(catalog)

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
3. Automatic release checks and signed portable updates are inactive by default. Configure both `KLYSTRAL_RELEASE_REPOSITORY=owner/name` and a new `KLYSTRAL_UPDATE_PUBLIC_KEY` generated from a Klystral-owned Ed25519 private key before enabling updates. Never reuse the upstream Veyra key.
4. Creator sponsorship destinations and upstream issue/release routing are removed from the product UI. Configure Klystral's own support pages only after the fork has its own maintainer and repository.
5. Third-party source, proprietary SDKs, models, driver runtimes and redistribution permissions must be audited separately. A successful compile is not evidence that a distributable package is legally or technically complete.

## Branding files

`assets/klystral-logo.png`, `assets/klystral-app-icon.png` and `assets/klystral.ico` are the generated master identity assets. The original Qt resource filenames remain in place to minimise project-file churn; their contents now carry Klystral artwork. The interface uses a midnight/navy palette with cyan, electric blue and violet accents.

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
