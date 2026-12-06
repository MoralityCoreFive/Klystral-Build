#!/usr/bin/env python3
"""Leave a durable, privacy-local explanation when an export process stops."""
from __future__ import annotations

import argparse
from pathlib import Path


PATCHES = {
    "src/engine/ExportJobManager.cpp": [
        (
            "#include <deque>",
            "#include <deque>\n#include <fstream>",
            "KLYSTRAL_EXPORT_RECOVERY_INCLUDE",
        ),
        (
            "constexpr DWORD magic=0x56585931;",
            '''// KLYSTRAL_EXPORT_RECOVERY_JOURNAL: a crash can kill the parent and its worker
// before the muxer writes a final index. Keep a local marker so the next launch
// can explain why the temporary file is not automatically resumed.
constexpr char recoveryJournalHeader[]="KLYSTRAL_EXPORT_RECOVERY 1";
std::wstring fromUtf8(const std::string& value){
    if(value.empty())return {};
    const int count=MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,value.data(),int(value.size()),nullptr,0);
    if(count<=0)return {};
    std::wstring result(size_t(count),L'\\0');
    if(MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,value.data(),int(value.size()),result.data(),count)!=count)return {};
    return result;
}
std::wstring readExportRecoveryJournal(const std::filesystem::path& path){
    std::ifstream input(path,std::ios::binary);
    if(!input)return {};
    std::string header,encodedPath;
    if(!std::getline(input,header)||header!=recoveryJournalHeader||!std::getline(input,encodedPath)||encodedPath.size()>512*1024)return {};
    const auto decoded=fromUtf8(encodedPath);
    return decoded.size()<32768?decoded:std::wstring{};
}
bool writeExportRecoveryJournal(const std::filesystem::path& path,const std::wstring& temporary){
    std::error_code ec;
    std::filesystem::create_directories(path.parent_path(),ec);
    if(ec)return false;
    auto next=path;next+=L".new";
    const auto encoded=utf8(temporary);
    std::ofstream output(next,std::ios::binary|std::ios::trunc);
    if(!output)return false;
    output<<recoveryJournalHeader<<'\\n'<<encoded<<'\\n';
    output.flush();
    output.close();
    if(!output)return false;
    return MoveFileExW(next.c_str(),path.c_str(),MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH)!=FALSE;
}
void removeExportRecoveryJournal(const std::filesystem::path& path){
    std::error_code ec;std::filesystem::remove(path,ec);
    auto next=path;next+=L".new";ec.clear();std::filesystem::remove(next,ec);
}
constexpr DWORD magic=0x56585931;''',
            "KLYSTRAL_EXPORT_RECOVERY_JOURNAL",
        ),
        (
            "    void removeParts(){for(const auto& part:parts){std::wstring ignored;removeExportTemporaryFile(part.first,ignored);}parts.clear();}",
            '''    std::filesystem::path recoveryJournal=runtime::userDataDirectory()/L"export-recovery.v1";
    bool priorInterruptedExport=false;
    Impl(){
        const auto interrupted=readExportRecoveryJournal(recoveryJournal);
        std::error_code ec;
        if(!interrupted.empty()&&std::filesystem::is_regular_file(interrupted,ec)){
            snapshot.state=ExportState::Failed;
            snapshot.temporaryPath=interrupted;
            snapshot.message=L"A previous export stopped before completion. Its temporary file was kept at: "+interrupted+
                L". Klystral cannot safely resume without a finalized checkpoint; inspect the file or add the source again to restart.";
            priorInterruptedExport=true;
        } else if(std::filesystem::exists(recoveryJournal,ec)) removeExportRecoveryJournal(recoveryJournal);
    }
    void removeParts(){for(const auto& part:parts){std::wstring ignored;removeExportTemporaryFile(part.first,ignored);}parts.clear();}''',
            "KLYSTRAL_EXPORT_RECOVERY_STARTUP",
        ),
        (
            '    p_->snapshot.workerPid=pi.dwProcessId;\n    p_->snapshot.workerLog=',
            '''    p_->snapshot.workerPid=pi.dwProcessId;
    if(!writeExportRecoveryJournal(p_->recoveryJournal,p_->snapshot.temporaryPath)){
        removeExportRecoveryJournal(p_->recoveryJournal);
        log::warn("export-recovery","could not persist the interrupted-export notice");
    }
    p_->priorInterruptedExport=false;
    p_->snapshot.workerLog=''',
            "KLYSTRAL_EXPORT_RECOVERY_WRITE",
        ),
        (
            '        if(p_->snapshot.state==ExportState::Cancelled){p_->removeParts();std::wstring cleanup;',
            '        if(p_->snapshot.state==ExportState::Cancelled){removeExportRecoveryJournal(p_->recoveryJournal);p_->priorInterruptedExport=false;p_->removeParts();std::wstring cleanup;',
            "KLYSTRAL_EXPORT_RECOVERY_CANCEL",
        ),
        (
            '        const auto& final=p_->snapshot;\n        log::info("export-worker",',
            '''        if(p_->snapshot.state==ExportState::Succeeded){removeExportRecoveryJournal(p_->recoveryJournal);p_->priorInterruptedExport=false;}
        const auto& final=p_->snapshot;
        log::info("export-worker",''',
            "KLYSTRAL_EXPORT_RECOVERY_SUCCESS",
        ),
        (
            '    p_->clear();\n}\nbool ExportJobManager::start(',
            '    p_->clear();\n    if(!p_->priorInterruptedExport)removeExportRecoveryJournal(p_->recoveryJournal);\n}\nbool ExportJobManager::start(',
            "KLYSTRAL_EXPORT_RECOVERY_CLEAN_SHUTDOWN",
        ),
    ],
    "src/engine/ExportQueue.cpp": [
        (
            "ExportQueue::ExportQueue(ExportJobManager& worker):worker_(worker){}",
            '''ExportQueue::ExportQueue(ExportJobManager& worker):worker_(worker){
    snapshot_=worker_.poll();
    if(snapshot_.state==ExportState::Failed&&!snapshot_.message.empty())status_=snapshot_.message;
}''',
            "KLYSTRAL_EXPORT_RECOVERY_STATUS",
        ),
    ],
}


def apply(root: Path, check: bool) -> list[str]:
    errors: list[str] = []
    for relative, patches in PATCHES.items():
        path = root / relative
        if not path.is_file():
            errors.append(f"missing source file: {relative}")
            continue
        text = path.read_text(encoding="utf-8")
        file_errors: list[str] = []
        for old, new, marker in patches:
            if marker in text or new in text:
                continue
            if text.count(old) != 1:
                file_errors.append(f"{relative}: expected one anchor for {marker}, found {text.count(old)}")
                continue
            if check:
                file_errors.append(f"{relative}: missing {marker}")
            else:
                text = text.replace(old, new, 1)
        errors.extend(file_errors)
        if not check and not file_errors:
            path.write_text(text, encoding="utf-8", newline="\n")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--apply", action="store_true")
    action.add_argument("--check", action="store_true")
    args = parser.parse_args()
    errors = apply(args.root.resolve(), args.check)
    for error in errors:
        print("FAIL  " + error)
    if not errors:
        print("PASS  interrupted-export recovery notice" if args.check else "APPLIED  interrupted-export recovery notice")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
