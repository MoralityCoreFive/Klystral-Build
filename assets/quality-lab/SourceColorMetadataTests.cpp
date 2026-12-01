#include "veyra/engine/SourceColorMetadata.h"

#include <cstdlib>
#include <iostream>
#include <string>

namespace {
int failures = 0;
void check(bool condition, const char* name) {
    if (condition) return;
    std::cerr << "FAIL " << name << '\n';
    ++failures;
}
}

int main() {
    using namespace veyra::pipeline;
    ColorDescription color;
    color.transfer = TransferFunction::PQ;
    color.primaries = ColorPrimaries::BT2020;
    color.matrix = YuvMatrix::BT2020NCL;
    color.range = ColorRange::Limited;
    color.pixelFormat = SourcePixelFormat::P010;
    auto report = veyra::engine::sourceColorMetadata(color);
    check(report.find(L"PQ (SMPTE ST 2084) (declared)") != std::wstring::npos, "declared transfer is named");
    check(report.find(L"BT.2020 (declared)") != std::wstring::npos, "declared primaries are named");
    check(report.find(L"BT.2020 non-constant luminance (declared)") != std::wstring::npos, "matrix is named");
    check(report.find(L"P010 (10-bit)") != std::wstring::npos, "P010 bit depth is reported");

    color.transferAssumed = true;
    color.primariesAssumed = true;
    color.rangeAssumed = true;
    report = veyra::engine::sourceColorMetadata(color);
    check(report.find(L"PQ (SMPTE ST 2084) (assumed)") != std::wstring::npos, "assumed transfer is marked");
    check(report.find(L"BT.2020 (assumed)") != std::wstring::npos, "assumed primaries are marked");
    check(report.find(L"Limited (assumed)") != std::wstring::npos, "assumed range is marked");

    color = {};
    report = veyra::engine::sourceColorMetadata(color);
    check(report.find(L"Unknown (unspecified)") != std::wstring::npos, "unknown values remain unspecified");
    check(report.find(L"Unknown bit depth") != std::wstring::npos, "unknown depth is not invented");
    check(veyra::engine::sourceBitDepth(SourcePixelFormat::Rgb565) == 6, "packed RGB reports component precision");
    check(veyra::engine::sourceBitDepth(SourcePixelFormat::Rgba16F) == 16, "float format depth is reported");

    if (failures) return EXIT_FAILURE;
    std::cout << "PASS source color metadata reporting\n";
    return EXIT_SUCCESS;
}
