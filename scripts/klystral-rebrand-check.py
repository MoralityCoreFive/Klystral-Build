#!/usr/bin/env python3
"""Small post-apply audit for the Klystral fork surface."""
from pathlib import Path
import json
import re
import sys

root=Path(sys.argv[1] if len(sys.argv)>1 else ".").resolve()
catalog_path=root/"i18n/catalog.json"
catalog=json.loads(catalog_path.read_text(encoding="utf-8")) if catalog_path.is_file() else {}
runtime_notice_source="\u8FD0\u884C\u7EC4\u4EF6\u5747\u4E3A\u5B9E\u9A8C\u8FD0\u884C\u65F6，\u975E NVIDIA \u5B98\u65B9\u5408\u4F5C\u6216\u8BA4\u8BC1。\u8BE6\u7EC6\u54C8\u5E0C\u89C1 release-runtime-manifest.json。"
runtime_notice_fixed=any(entry.get("zh")==runtime_notice_source and entry.get("en")=="Runtime components are experimental. Klystral is not an official NVIDIA partner or NVIDIA-certified." for entry in catalog.get("entries", []))
camera_guid=root/"src/virtualcam/virtualcam-guid.h"
camera_module=root/"third_party/obs_virtualcam/module/virtualcam-module.cpp"
camera_filter=root/"third_party/obs_virtualcam/module/virtualcam-filter.cpp"
camera_product_files=(camera_guid,camera_module,camera_filter)
integration_notes=(root/"third_party/gpu-dis/KLYSTRAL_INTEGRATION.md",
                   root/"third_party/lmxxf/KLYSTRAL_ORIGIN.md",
                   root/"third_party/redduke/KLYSTRAL_ORIGIN.md",
                   root/"third_party/soundtouch/KLYSTRAL_ORIGIN.md")
checks={
 "Klystral project version": (root/"CMakeLists.txt").is_file() and re.search(r"project\(klystral VERSION [0-9]+\.[0-9]+\.[0-9]+ LANGUAGES C CXX\)", (root/"CMakeLists.txt").read_text(encoding="utf-8")) is not None,
 "Klystral launcher identity": (root/"include/veyra/base/PortableLayout.h").is_file() and 'launcherName = L"Klystral.exe"' in (root/"include/veyra/base/PortableLayout.h").read_text(encoding="utf-8"),
 "Updater default disabled": (root/"include/veyra/ui/UpdateChecker.h").is_file() and "QUrl endpoint = veyra::portable::releaseApiUrl()" in (root/"include/veyra/ui/UpdateChecker.h").read_text(encoding="utf-8"),
 "Updater blank-channel guard": (root/"src/ui/UpdateChecker.cpp").is_file() and "if (endpoint_.isEmpty())" in (root/"src/ui/UpdateChecker.cpp").read_text(encoding="utf-8"),
 "No inherited update repository": (root/"src/base/PortableUpdateManifest.cpp").is_file() and "QStringLiteral(KLYSTRAL_RELEASE_REPOSITORY).isEmpty()" in (root/"src/base/PortableUpdateManifest.cpp").read_text(encoding="utf-8"),
 "Klystral icon installed": (root/"assets/veyra.ico").is_file(),
"Klystral QML module installed": (root/"qml/Klystral/Main.qml").is_file() and (root/"qml/Klystral/qmldir").read_text(encoding="utf-8").startswith("module Klystral\n") and not (root/"qml"/"Veyra").exists(),
"Klystral QML entry point selected": 'engine.loadFromModule("Klystral", "Main");' in (root/"apps/veyra-qml/main.cpp").read_text(encoding="utf-8") and 'QStringLiteral("/qml/Klystral")' in (root/"apps/veyra-qml/main.cpp").read_text(encoding="utf-8"),
"Klystral update package entry point": 'qml/klystral/main.qml' in (root/"scripts/package-portable-update.py").read_text(encoding="utf-8").lower(),
 "Virtual camera uses Klystral device identity": (root/"src/virtualcam/virtualcam-guid.h").is_file() and "Klystral Virtual Camera" in (root/"src/virtualcam/virtualcam-guid.h").read_text(encoding="utf-8"),
 "Virtual camera module uses matching CLSID": (root/"third_party/obs_virtualcam/module/virtualcam-module.cpp").is_file() and "CLSID_Klystral_VirtualVideo" in (root/"third_party/obs_virtualcam/module/virtualcam-module.cpp").read_text(encoding="utf-8"),
 "Virtual camera product files have no upstream product label": all(p.is_file() and "Veyra" not in p.read_text(encoding="utf-8") for p in camera_product_files),
 "Third-party integration notes use Klystral filenames": all(p.is_file() for p in integration_notes) and not (root/"third_party/lmxxf/VEYRA_ORIGIN.md").exists(),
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
