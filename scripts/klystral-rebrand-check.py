#!/usr/bin/env python3
"""Small post-apply audit for the Klystral fork surface."""
from pathlib import Path
import sys

root=Path(sys.argv[1] if len(sys.argv)>1 else ".").resolve()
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
}
failed=False
for label,ok in checks.items():
    print(("PASS" if ok else "FAIL")+"  "+label)
    failed |= not ok
raise SystemExit(1 if failed else 0)
