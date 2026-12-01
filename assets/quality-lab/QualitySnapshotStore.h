#pragma once

#include <QCryptographicHash>
#include <QDateTime>
#include <QDir>
#include <QFileInfo>
#include <QJsonDocument>
#include <QJsonObject>
#include <QRegularExpression>
#include <QSaveFile>
#include <QVariantMap>

namespace veyra::ui {

class QualitySnapshotStore final {
public:
    static bool save(const QString& dataDirectory, const QString& presetName,
                     const QVariantMap& comparison, QString* savedPath = nullptr,
                     const QDateTime& createdUtc = QDateTime::currentDateTimeUtc()) {
        const QString name = presetName.trimmed();
        if (dataDirectory.trimmed().isEmpty() || name.isEmpty() ||
            !comparison.value(QStringLiteral("ok")).toBool() || !createdUtc.isValid())
            return false;

        QString slug = name;
        slug.replace(QRegularExpression(QStringLiteral("[^A-Za-z0-9_-]+")), QStringLiteral("-"));
        slug.remove(QRegularExpression(QStringLiteral("^-+|-+$")));
        if (slug.isEmpty()) slug = QStringLiteral("preset");
        if (slug.size() > 48) slug.truncate(48);

        const QByteArray nameHash = QCryptographicHash::hash(name.toUtf8(), QCryptographicHash::Sha256).toHex().left(12);
        const QString stamp = createdUtc.toUTC().toString(QStringLiteral("yyyyMMdd-HHmmss-zzz'Z'"));
        const QString folderPath = QDir(dataDirectory).filePath(QStringLiteral("quality-snapshots"));
        if (!QDir().mkpath(folderPath)) return false;
        const QDir folder(folderPath);
        const QString base = QStringLiteral("%1-%2-%3").arg(slug, QString::fromLatin1(nameHash), stamp);

        QString candidate;
        for (int suffix = 0; suffix < 1000; ++suffix) {
            const QString leaf = suffix == 0 ? base : QStringLiteral("%1-%2").arg(base).arg(suffix + 1, 3, 10, QLatin1Char('0'));
            candidate = folder.filePath(leaf + QStringLiteral(".json"));
            if (!QFileInfo::exists(candidate)) break;
            candidate.clear();
        }
        if (candidate.isEmpty()) return false;

        QJsonObject snapshot;
        snapshot.insert(QStringLiteral("schema"), QStringLiteral("org.klystral.quality-snapshot/1"));
        snapshot.insert(QStringLiteral("presetName"), name);
        snapshot.insert(QStringLiteral("createdUtc"), createdUtc.toUTC().toString(Qt::ISODateWithMs));
        snapshot.insert(QStringLiteral("comparison"), QJsonObject::fromVariantMap(comparison));

        QSaveFile file(candidate);
        file.setDirectWriteFallback(false);
        if (!file.open(QIODevice::WriteOnly)) return false;
        const QByteArray bytes = QJsonDocument(snapshot).toJson(QJsonDocument::Indented);
        if (file.write(bytes) != bytes.size() || !file.commit()) return false;
        if (savedPath) *savedPath = candidate;
        return true;
    }
};

} // namespace veyra::ui
