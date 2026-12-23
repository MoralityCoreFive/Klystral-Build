#!/usr/bin/env python3
"""Add protected local M3U channel import to the Klystral portable source."""
from __future__ import annotations

import argparse
from pathlib import Path


EDITS = [
    (
        "include/veyra/ui/PlaylistModel.h",
        "    void noteNetworkAddress(const ProtectedNetworkAddress& address);\n",
        "    // Imports a batch of protected network media entries without starting playback.\n"
        "    // Optional labels are shown instead of the sanitized endpoint.\n"
        "    Q_INVOKABLE int addNetworkChannels(const QStringList& addresses, const QStringList& labels);\n",
        False,
    ),
    (
        "src/ui/PlaylistModel.cpp",
        "bool PlaylistModel::supported(const QString& path) {\n",
        "int PlaylistModel::addNetworkChannels(const QStringList& addresses, const QStringList& labels) {\n"
        "    if (addresses.isEmpty() || count() >= maxEntries) return 0;\n"
        "    std::vector<Entry> added;\n"
        "    const int limit = std::min(int(addresses.size()), maxEntries - count());\n"
        "    added.reserve(size_t(limit));\n"
        "    QSet<QString> pendingKeys;\n"
        "    for (int i = 0; i < limit; ++i) {\n"
        "        const QString address = addresses[i].trimmed();\n"
        "        if (!isNetworkPath(address)) continue;\n"
        "        const auto key = keyOf(address);\n"
        "        if (keys_.contains(key) || pendingKeys.contains(key)) continue;\n"
        "        const auto protectedAddress = ProtectedNetworkAddress::protect(address.toStdWString());\n"
        "        if (!protectedAddress) continue;\n"
        "        Entry entry = networkEntry(*protectedAddress);\n"
        "        if (i < labels.size() && !labels[i].trimmed().isEmpty()) entry.name = labels[i].trimmed();\n"
        "        pendingKeys.insert(entry.key);\n"
        "        added.push_back(std::move(entry));\n"
        "    }\n"
        "    if (added.empty()) return 0;\n"
        "    const int first = count();\n"
        "    beginInsertRows({}, first, first + int(added.size()) - 1);\n"
        "    for (auto& entry : added) {\n"
        "        keys_.insert(entry.key);\n"
        "        entries_.push_back(std::move(entry));\n"
        "    }\n"
        "    endInsertRows();\n"
        "    emit countChanged();\n"
        "    emit currentChanged();\n"
        "    if (sort_ != Manual) sortBy(sort_);\n"
        "    else saveTimer_.start();\n"
        "    return int(added.size());\n"
        "}\n",
        True,
    ),
    (
        "include/veyra/ui/QmlPlayerBridge.h",
        "    Q_INVOKABLE void addPlaylistFolderDialog();\n",
        "    Q_INVOKABLE void importM3uPlaylistDialog();\n",
        False,
    ),
    (
        "src/ui/bridge/Playback.cpp",
        "#include <regex>\n",
        "#include <QFile>\n#include <QFileDialog>\n#include <QRegularExpression>\n",
        False,
    ),
    (
        "src/ui/bridge/Playback.cpp",
        "void QmlPlayerBridge::openDroppedUrls(const QList<QUrl>& urls) {\n",
        "void QmlPlayerBridge::importM3uPlaylistDialog() {\n"
        "    const QString path = QFileDialog::getOpenFileName(\n"
        "        nullptr, tr(\"Import IPTV playlist\"), QString(),\n"
        "        tr(\"M3U playlists (*.m3u *.m3u8);;All files (*)\"));\n"
        "    if (path.isEmpty()) return;\n"
        "    QFile file(path);\n"
        "    if (!file.open(QIODevice::ReadOnly) || file.size() > 16 * 1024 * 1024) {\n"
        "        emit notice(tr(\"Could not read this M3U playlist. Files are limited to 16 MiB.\"), true);\n"
        "        return;\n"
        "    }\n"
        "    const QByteArray bytes = file.readAll();\n"
        "    if (bytes.contains('\\0')) {\n"
        "        emit notice(tr(\"This file is not a text M3U playlist.\"), true);\n"
        "        return;\n"
        "    }\n"
        "    QString text = QString::fromUtf8(bytes);\n"
        "    if (!text.isEmpty() && text.front() == QChar(0xfeff)) text.remove(0, 1);\n"
        "    const QStringList lines = text.split(QRegularExpression(QStringLiteral(\"\\\\r\\\\n|\\\\n|\\\\r\")));\n"
        "    if (lines.isEmpty() || lines.front().trimmed() != QStringLiteral(\"#EXTM3U\")) {\n"
        "        emit notice(tr(\"This file does not start with #EXTM3U.\"), true);\n"
        "        return;\n"
        "    }\n"
        "    if (text.contains(QStringLiteral(\"#EXT-X-TARGETDURATION\"), Qt::CaseInsensitive) ||\n"
        "        text.contains(QStringLiteral(\"#EXT-X-STREAM-INF\"), Qt::CaseInsensitive)) {\n"
        "        openPath(path);\n"
        "        return;\n"
        "    }\n"
        "    QStringList addresses, labels;\n"
        "    QString pendingName, pendingGroup;\n"
        "    static const QRegularExpression groupPattern(\n"
        "        QStringLiteral(R\"m3u((?:^|\\s)group-title\\s*=\\s*\"([^\"]*)\")m3u\"),\n"
        "        QRegularExpression::CaseInsensitiveOption);\n"
        "    for (const QString& rawLine : lines) {\n"
        "        const QString line = rawLine.trimmed();\n"
        "        if (line.isEmpty()) continue;\n"
        "        if (line.startsWith(QStringLiteral(\"#EXTINF:\"), Qt::CaseInsensitive)) {\n"
        "            const QString metadata = line.mid(8);\n"
        "            bool quoted = false;\n"
        "            int separator = -1;\n"
        "            for (int i = 0; i < metadata.size(); ++i) {\n"
        "                if (metadata[i] == QLatin1Char('\"')) quoted = !quoted;\n"
        "                else if (!quoted && metadata[i] == QLatin1Char(',')) { separator = i; break; }\n"
        "            }\n"
        "            pendingName = separator >= 0 ? metadata.mid(separator + 1).trimmed() : QString();\n"
        "            const auto groupMatch = groupPattern.match(metadata);\n"
        "            pendingGroup = groupMatch.hasMatch() ? groupMatch.captured(1).trimmed() : QString();\n"
        "            continue;\n"
        "        }\n"
        "        if (line.startsWith(QStringLiteral(\"#EXTGRP:\"), Qt::CaseInsensitive)) {\n"
        "            if (pendingGroup.isEmpty()) pendingGroup = line.mid(8).trimmed();\n"
        "            continue;\n"
        "        }\n"
        "        if (line.startsWith(QLatin1Char('#'))) continue;\n"
        "        if (!media::networkMediaInput(line.toStdWString())) { pendingName.clear(); pendingGroup.clear(); continue; }\n"
        "        QString label = pendingName;\n"
        "        if (label.isEmpty()) label = PlaylistModel::networkLabel(line);\n"
        "        if (!pendingGroup.isEmpty()) label = QStringLiteral(\"[%1] %2\").arg(pendingGroup, label);\n"
        "        addresses.push_back(line);\n"
        "        labels.push_back(label);\n"
        "        pendingName.clear();\n"
        "        pendingGroup.clear();\n"
        "        if (addresses.size() >= 10000) break;\n"
        "    }\n"
        "    const int imported = impl_->playlist ? impl_->playlist->addNetworkChannels(addresses, labels) : 0;\n"
        "    if (imported <= 0) {\n"
        "        emit notice(tr(\"No new supported channels were found in this M3U playlist.\"), true);\n"
        "        return;\n"
        "    }\n"
        "    emit playlistRequested();\n"
        "    emit notice(tr(\"Imported %1 channels. Use Previous and Next to switch channels.\").arg(imported), false);\n"
        "}\n",
        True,
    ),
    (
        "qml/Veyra/PlaylistWindow.qml",
        "    signal addFolder()\n",
        "    signal importM3u()\n",
        False,
    ),
    (
        "qml/Veyra/PlaylistWindow.qml",
        '                VButton { objectName: "playlist-add-files"; text: qsTr("\u6DFB\u52A0\u6587\u4EF6"); iconName: "plus"; onClicked: win.addFiles() }\n',
        '                VButton { objectName: "playlist-import-m3u"; text: qsTr("Import M3U file"); iconName: "plus"; onClicked: win.importM3u() }\n',
        False,
    ),
    (
        "qml/Veyra/Main.qml",
        "        onAddFolder: veyra.addPlaylistFolderDialog()\n",
        "        onImportM3u: veyra.importM3uPlaylistDialog()\n",
        False,
    ),
    (
        "tests/unit/PlaylistModelTests.cpp",
        '    QFile damaged(root + "/bad.json"); damaged.open(QIODevice::WriteOnly); damaged.write("{broken"); damaged.close();\n',
        "    {\n"
        "        PlaylistModel channels(root + \"/channels.json\");\n"
        "        const QString channelOne = QStringLiteral(\"https://iptv.example/live/news?token=private-one\");\n"
        "        const QString channelTwo = QStringLiteral(\"https://iptv.example/live/sports?token=private-two\");\n"
        "        const int added = channels.addNetworkChannels(\n"
        "            {channelOne, channelTwo, channelOne},\n"
        "            {QStringLiteral(\"[News] Evening News\"), QStringLiteral(\"[Sports] Match Feed\"), QStringLiteral(\"duplicate\")});\n"
        "        check(added == 2 && channels.count() == 2, \"network channel batches deduplicate without starting playback\");\n"
        "        check(name(channels, 0) == \"[News] Evening News\" && channels.pathAt(1) == channelTwo,\n"
        "              \"M3U channel labels retain group names and exact stream URLs\");\n"
        "        check(channels.save(), \"imported channels save atomically\");\n"
        "        QFile storedChannels(root + \"/channels.json\");\n"
        "        check(storedChannels.open(QIODevice::ReadOnly) &&\n"
        "              !storedChannels.readAll().contains(\"private-one\"),\n"
        "              \"imported IPTV URLs remain DPAPI-protected at rest\");\n"
        "    }\n",
        True,
    ),
]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve()
    staged: dict[Path, str] = {}
    for relative, anchor, insertion, before in EDITS:
        path = root / relative
        value = staged.get(path, path.read_text(encoding="utf-8"))
        expected = insertion + anchor if before else anchor + insertion
        if expected in value:
            continue
        if args.check:
            raise RuntimeError(f"M3U playlist support is incomplete in {relative}")
        if value.count(anchor) != 1:
            raise RuntimeError(f"Expected one M3U insertion point in {relative}, found {value.count(anchor)}")
        updated = insertion + anchor if before else anchor + insertion
        staged[path] = value.replace(anchor, updated, 1)
    if args.apply:
        for path, value in staged.items():
            path.write_text(value, encoding="utf-8", newline="\n")
        print("Applied protected local M3U channel import.")
    else:
        print("Protected local M3U channel import is present.")


if __name__ == "__main__":
    main()
