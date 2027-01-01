#!/usr/bin/env python3
"""Retry over-budget preview graphs with one optional GPU stage removed."""
from __future__ import annotations

import argparse
from pathlib import Path


PATCHES = {
    "include/veyra/engine/BackendRecovery.h": (
        "enum class FailedBackend { None, Infrastructure, OpticalFlow, NgxCore, Nr, Sr, Fg, VideoHdr, Dlaa };",
        """enum class FailedBackend { None, Infrastructure, OpticalFlow, NgxCore, Nr, Sr, Fg, VideoHdr, Dlaa };

// When measured adapter headroom cannot admit the complete graph, retry from
// the user's source settings with optional stage classes removed one at a time.
// This ordering preserves spatial resolution when possible.
inline FailedBackend memoryBudgetFallback(bool frameGeneration, bool nr, bool dlaa,
                                         bool sr, bool videoHdr) {
    if (frameGeneration) return FailedBackend::Fg;
    if (nr) return FailedBackend::Nr;
    if (dlaa) return FailedBackend::Dlaa;
    if (sr) return FailedBackend::Sr;
    if (videoHdr) return FailedBackend::VideoHdr;
    return FailedBackend::Infrastructure;
}""",
        "KLYSTRAL_MEMORY_BUDGET_FALLBACK",
    ),
    "include/veyra/pipeline/EnhanceGraph.h": (
        "    engine::FailedBackend failedBackend() const { return failedBackend_; }",
        "    engine::FailedBackend failedBackend() const { return failedBackend_; }\n"
        "    bool memoryBudgetFailure() const { return memoryBudgetFailure_; }",
        "KLYSTRAL_MEMORY_BUDGET_QUERY",
    ),
    "include/veyra/pipeline/EnhanceGraph.h#state": (
        "    engine::FailedBackend failedBackend_=engine::FailedBackend::None;",
        "    engine::FailedBackend failedBackend_=engine::FailedBackend::None;\n"
        "    bool memoryBudgetFailure_=false;",
        "KLYSTRAL_MEMORY_BUDGET_STATE",
    ),
    "src/pipeline/EnhanceGraph.cpp": (
        "        if (usage >= budget || required > limit) {\n"
        "            if (rifeBytes && required - rifeBytes <= limit && usage < budget) {\n"
        "                failedBackend_ = engine::FailedBackend::Fg;\n"
        "                veyra::log::error(\"rife\",std::format(\"insufficient adapter budget for {}X: RIFE resources require {} MiB\",desc_.fgMultiplier,rifeBytes>>20));\n"
        "            }\n"
        "            veyra::log::error(\"memory\",\"insufficient adapter budget for requested graph and SDK reservation; dimensions unchanged\");\n"
        "            return false;\n"
        "        }",
        '        if (usage >= budget || required > limit) {\n'
        '            memoryBudgetFailure_=true;\n'
        '            failedBackend_=engine::memoryBudgetFallback(fgEnabled_,nrEnabled_,(dlaaInstances+dlaaCopies)>0,srEnabled_,desc_.convertVideoHdr());\n'
        '            const char* fallback=failedBackend_==engine::FailedBackend::Fg?"frame-generation":\n'
        '                failedBackend_==engine::FailedBackend::Nr?"NR":failedBackend_==engine::FailedBackend::Dlaa?"DLAA":\n'
        '                failedBackend_==engine::FailedBackend::Sr?"super-resolution":\n'
        '                failedBackend_==engine::FailedBackend::VideoHdr?"RTX Video HDR":"none";\n'
        '            veyra::log::error("memory",std::format("insufficient adapter budget for requested graph and SDK reservation; retry stage={} textures={}MiB sdkReserve={}MiB available={}MiB; dimensions unchanged",fallback,estimate>>20,sdkReserve>>20,available>>20));\n'
        '            return false;\n'
        '        }',
        "KLYSTRAL_MEMORY_BUDGET_GRAPH_RETRY",
    ),
    "src/pipeline/EnhanceGraph.cpp#reset": (
        "    failedBackend_=engine::FailedBackend::Infrastructure;\n    if(const auto error=desc.validateFixedExecutionPlan();!error.empty())",
        "    failedBackend_=engine::FailedBackend::Infrastructure;\n    memoryBudgetFailure_=false;\n    if(const auto error=desc.validateFixedExecutionPlan();!error.empty())",
        "KLYSTRAL_MEMORY_BUDGET_RESET",
    ),
    "src/engine/EngineController.cpp": (
        "                    if(retryLow)backendRecoveryWarning+=vfgFaultWarningText(keptHigh,cudaPoisonedBeforeShutdown);\n                    else if(selected.settings.frameGenerationBackend==FrameGenerationBackend::Anr&&failure==FailedBackend::Fg)",
        "                    if(retryLow)backendRecoveryWarning+=vfgFaultWarningText(keptHigh,cudaPoisonedBeforeShutdown);\n"
        "                    else if(graph->memoryBudgetFailure()){\n"
        "                        const wchar_t* stage=failure==FailedBackend::Fg?L\"frame generation\":failure==FailedBackend::Nr?L\"noise reduction\":\n"
        "                            failure==FailedBackend::Dlaa?L\"DLAA\":failure==FailedBackend::Sr?L\"super resolution\":L\"HDR conversion\";\n"
        "                        backendRecoveryWarning+=std::format(L\"Available video memory is too low; {} was disabled to keep the remaining pipeline running\",stage);\n"
        "                    }\n"
        "                    else if(selected.settings.frameGenerationBackend==FrameGenerationBackend::Anr&&failure==FailedBackend::Fg)",
        "KLYSTRAL_MEMORY_BUDGET_NOTICE",
    ),
    "tests/unit/RepairContractTests.cpp": (
        "        engine::EnhancementSettings requested;requested.nr=requested.sr=true;requested.multiplier=2;requested.audioOffsetMs=37;",
        """        // KLYSTRAL_MEMORY_BUDGET_FALLBACK_TESTS
        check(engine::memoryBudgetFallback(true,true,true,true,true)==engine::FailedBackend::Fg,
              "memory fallback removes frame generation first while preserving spatial effects");
        check(engine::memoryBudgetFallback(false,true,true,true,true)==engine::FailedBackend::Nr,
              "memory fallback removes NR before reducing spatial resolution");
        check(engine::memoryBudgetFallback(false,false,true,true,true)==engine::FailedBackend::Dlaa,
              "memory fallback removes DLAA before the spatial upscaler");
        check(engine::memoryBudgetFallback(false,false,false,true,true)==engine::FailedBackend::Sr,
              "memory fallback preserves HDR conversion until SR is removed");
        check(engine::memoryBudgetFallback(false,false,false,false,false)==engine::FailedBackend::Infrastructure,
              "memory fallback leaves infrastructure failures non-recoverable");
        engine::EnhancementSettings requested;requested.nr=requested.sr=true;requested.multiplier=2;requested.audioOffsetMs=37;""",
        "KLYSTRAL_MEMORY_BUDGET_FALLBACK_TESTS",
    ),
}


def apply(root: Path, check: bool) -> list[str]:
    errors: list[str] = []
    for key, (old, new, marker) in PATCHES.items():
        relative = key.split("#", 1)[0]
        path = root / relative
        if not path.is_file():
            errors.append(f"missing source file: {relative}")
            continue
        text = path.read_text(encoding="utf-8-sig")
        if marker in text or new in text:
            continue
        if relative == "src/engine/EngineController.cpp" and marker == "KLYSTRAL_MEMORY_BUDGET_NOTICE" and "else if(graph->memoryBudgetFailure())" in text:
            continue
        if relative == "include/veyra/engine/BackendRecovery.h" and "inline FailedBackend memoryBudgetFallback(" in text:
            # Treat the helper signature as the idempotence marker even if a
            # comment above it changes independently.
            continue
        if relative == "src/pipeline/EnhanceGraph.cpp" and "failedBackend_=engine::memoryBudgetFallback(" in text:
            # Upgrade an intermediate local application from the first
            # candidate iteration; clean CI sources use the exact anchor below.
            text = text.replace(
                "if(usage>=budget||required>(stagedSr?available*4/5:available)){\n            failedBackend_=",
                "if(usage>=budget||required>(stagedSr?available*4/5:available)){\n            memoryBudgetFailure_=true;\n            failedBackend_=",
                1,
            )
            text = text.replace(
                "memoryBudgetFallback(fgEnabled_,nrEnabled_,dlaaInstances>0,",
                "memoryBudgetFallback(fgEnabled_,nrEnabled_,(dlaaInstances+dlaaCopies)>0,",
                1,
            )
            if not check:
                path.write_text(text, encoding="utf-8", newline="\n")
            if "memoryBudgetFailure_=true;" in text and "(dlaaInstances+dlaaCopies)>0" in text:
                continue
            errors.append(f"{relative}: incomplete memory fallback block for {marker}")
            continue
        if text.count(old) != 1:
            errors.append(f"{relative}: expected one insertion point for {marker}, found {text.count(old)}")
            continue
        if not check:
            path.write_text(text.replace(old, new, 1), encoding="utf-8", newline="\n")
        elif new not in text:
            errors.append(f"{relative}: missing {marker}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--apply", action="store_true")
    action.add_argument("--check", action="store_true")
    args = parser.parse_args()
    errors = apply(args.root.resolve(), args.check)
    if errors:
        for error in errors:
            print("FAIL  " + error)
        return 2
    print("PASS  budget-aware optional-stage recovery" if args.check else "APPLIED  budget-aware optional-stage recovery")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
