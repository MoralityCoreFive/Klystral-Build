#!/usr/bin/env python3
"""Small post-apply audit for the Klystral fork surface."""
from pathlib import Path
import json
import sys

root=Path(sys.argv[1] if len(sys.argv)>1 else ".").resolve()
catalog_path=root/"i18n/catalog.json"
catalog=json.loads(catalog_path.read_text(encoding="utf-8")) if catalog_path.is_file() else {}
runtime_notice_source="运行组件均为实验运行时，非 NVIDIA 官方合作或认证。详细哈希见 release-runtime-manifest.json。"
runtime_notice_fixed=any(entry.get("zh")==runtime_notice_source and entry.get("en")=="Runtime components are experimental. Klystral is not an official NVIDIA partner or NVIDIA-certified." for entry in catalog.get("entries", []))
checks={
 "Klystral project version": (root/"CMakeLists.txt").is_file() and "project(klystral VERSION 0.1.0 LANGUAGES C CXX)" in (root/"CMakeLists.txt").read_text(encoding="utf-8"),
 "Klystral launcher identity": (root/"include/veyra/base/PortableLayout.h").is_file() and 'launcherName = L"Klystral.exe"' in (root/"include/veyra/base/PortableLayout.h").read_text(encoding="utf-8"),
 "Updater default disabled": (root/"include/veyra/ui/UpdateChecker.h").is_file() and "QUrl endpoint = veyra::portable::releaseApiUrl()" in (root/"include/veyra/ui/UpdateChecker.h").read_text(encoding="utf-8"),
 "Updater blank-channel guard": (root/"src/ui/UpdateChecker.cpp").is_file() and "if (endpoint_.isEmpty())" in (root/"src/ui/UpdateChecker.cpp").read_text(encoding="utf-8"),
 "No inherited update repository": (root/"src/base/PortableUpdateManifest.cpp").is_file() and "QStringLiteral(KLYSTRAL_RELEASE_REPOSITORY).isEmpty()" in (root/"src/base/PortableUpdateManifest.cpp").read_text(encoding="utf-8"),
 "Klystral icon installed": (root/"assets/veyra.ico").is_file(),
 "Upstream licence retained": (root/"LICENSE").is_file(),
 "Third-party notices retained": (root/"THIRD_PARTY_NOTICES.md").is_file(),
 "Fork notice present": (root/"docs/KLYSTRAL_FORK.md").is_file(),
 "Runtime notice does not reference an omitted manifest": runtime_notice_fixed,
}
failed=False
for label,ok in checks.items():
    print(("PASS" if ok else "FAIL")+"  "+label)
    failed |= not ok
raise SystemExit(1 if failed else 0)
