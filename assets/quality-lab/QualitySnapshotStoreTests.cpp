#include "veyra/ui/QualitySnapshotStore.h"

#include <QFile>
#include <QDate>
#include <QJsonDocument>
#include <QTime>
#include <QTemporaryDir>

#include <iostream>

int main() {
    QTemporaryDir temp;
    if (!temp.isValid()) return 1;

    const QDateTime fixedUtc(QDate(2026, 12, 1), QTime(2, 3, 4, 5), Qt::UTC);
    const QVariantMap comparison{
        {QStringLiteral("ok"), true},
        {QStringLiteral("referenceName"), QStringLiteral("reference.png")},
        {QStringLiteral("processedName"), QStringLiteral("processed.png")},
        {QStringLiteral("psnrDb"), 42.5}
    };
    QString firstPath;
    if (!veyra::ui::QualitySnapshotStore::save(temp.path(), QStringLiteral("GTA 6 Quality"), comparison, &firstPath, fixedUtc)) {
        std::cerr << "snapshot write failed\n";
        return 2;
    }
    QFile first(firstPath);
    if (!first.open(QIODevice::ReadOnly)) return 3;
    const QJsonDocument document = QJsonDocument::fromJson(first.readAll());
    if (!document.isObject()) return 4;
    const QJsonObject snapshot = document.object();
    if (snapshot.value(QStringLiteral("schema")).toString() != QStringLiteral("org.klystral.quality-snapshot/1") ||
        snapshot.value(QStringLiteral("presetName")).toString() != QStringLiteral("GTA 6 Quality") ||
        snapshot.value(QStringLiteral("createdUtc")).toString() != QStringLiteral("2026-12-01T02:03:04.005Z") ||
        snapshot.value(QStringLiteral("comparison")).toObject().value(QStringLiteral("referenceName")).toString() != QStringLiteral("reference.png"))
        return 5;

    QString secondPath;
    if (!veyra::ui::QualitySnapshotStore::save(temp.path(), QStringLiteral("GTA 6 Quality"), comparison, &secondPath, fixedUtc) ||
        firstPath == secondPath || !QFileInfo::exists(secondPath))
        return 6;

    const QVariantMap failedComparison{{QStringLiteral("ok"), false}};
    if (veyra::ui::QualitySnapshotStore::save(temp.path(), QStringLiteral("   "), comparison, nullptr, fixedUtc) ||
        veyra::ui::QualitySnapshotStore::save(temp.path(), QStringLiteral("GTA 6 Quality"), failedComparison, nullptr, fixedUtc))
        return 7;

    std::cout << "quality snapshot store checks passed\n";
    return 0;
}
