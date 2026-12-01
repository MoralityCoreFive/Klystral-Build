#pragma once

#include "veyra/pipeline/FramePacket.h"

#include <string>

namespace veyra::engine {

inline const wchar_t* sourceTransferName(pipeline::TransferFunction value) {
    using pipeline::TransferFunction;
    switch (value) {
    case TransferFunction::SRGB: return L"sRGB";
    case TransferFunction::BT709: return L"BT.709";
    case TransferFunction::BT2020_10: return L"BT.2020 10-bit";
    case TransferFunction::Linear: return L"Linear";
    case TransferFunction::PQ: return L"PQ (SMPTE ST 2084)";
    case TransferFunction::HLG: return L"HLG";
    default: return L"Unknown";
    }
}

inline const wchar_t* sourcePrimariesName(pipeline::ColorPrimaries value) {
    using pipeline::ColorPrimaries;
    switch (value) {
    case ColorPrimaries::BT601_525: return L"BT.601-525";
    case ColorPrimaries::BT601_625: return L"BT.601-625";
    case ColorPrimaries::BT709: return L"BT.709";
    case ColorPrimaries::BT2020: return L"BT.2020";
    default: return L"Unknown";
    }
}

inline const wchar_t* sourceMatrixName(pipeline::YuvMatrix value) {
    using pipeline::YuvMatrix;
    switch (value) {
    case YuvMatrix::BT601: return L"BT.601";
    case YuvMatrix::BT709: return L"BT.709";
    case YuvMatrix::BT2020NCL: return L"BT.2020 non-constant luminance";
    case YuvMatrix::BT2020CL: return L"BT.2020 constant luminance";
    default: return L"Unknown";
    }
}

inline const wchar_t* sourceRangeName(pipeline::ColorRange value) {
    using pipeline::ColorRange;
    switch (value) {
    case ColorRange::Limited: return L"Limited";
    case ColorRange::Full: return L"Full";
    default: return L"Unknown";
    }
}

inline const wchar_t* sourcePixelFormatName(pipeline::SourcePixelFormat value) {
    using pipeline::SourcePixelFormat;
    switch (value) {
    case SourcePixelFormat::NV12: return L"NV12";
    case SourcePixelFormat::P010: return L"P010";
    case SourcePixelFormat::Yuv420P: return L"YUV 4:2:0 planar";
    case SourcePixelFormat::Yuy2: return L"YUY2";
    case SourcePixelFormat::Bgra8: return L"BGRA 8-bit";
    case SourcePixelFormat::Rgba16F: return L"RGBA 16-bit float";
    case SourcePixelFormat::P016: return L"P016";
    case SourcePixelFormat::Bgr24: return L"BGR 24-bit";
    case SourcePixelFormat::Rgb555: return L"RGB 5:5:5";
    case SourcePixelFormat::Rgb565: return L"RGB 5:6:5";
    case SourcePixelFormat::Uyvy: return L"UYVY";
    case SourcePixelFormat::Yvyu: return L"YVYU";
    case SourcePixelFormat::V210: return L"v210";
    case SourcePixelFormat::Rgb10xLE: return L"RGB 10-bit packed";
    case SourcePixelFormat::Y210: return L"Y210";
    case SourcePixelFormat::P210: return L"P210";
    default: return L"Unknown";
    }
}

inline unsigned sourceBitDepth(pipeline::SourcePixelFormat value) {
    using pipeline::SourcePixelFormat;
    switch (value) {
    case SourcePixelFormat::Rgb555: return 5;
    case SourcePixelFormat::Rgb565: return 6;
    case SourcePixelFormat::P010:
    case SourcePixelFormat::V210:
    case SourcePixelFormat::Rgb10xLE:
    case SourcePixelFormat::Y210:
    case SourcePixelFormat::P210: return 10;
    case SourcePixelFormat::NV12:
    case SourcePixelFormat::Yuv420P:
    case SourcePixelFormat::Yuy2:
    case SourcePixelFormat::Bgra8:
    case SourcePixelFormat::Bgr24:
    case SourcePixelFormat::Uyvy:
    case SourcePixelFormat::Yvyu: return 8;
    case SourcePixelFormat::P016:
    case SourcePixelFormat::Rgba16F: return 16;
    default: return 0;
    }
}

inline std::wstring sourceColorMetadata(const pipeline::ColorDescription& color) {
    const auto tagged = [](const wchar_t* name, bool assumed) {
        std::wstring value(name);
        if (std::wstring(name) == L"Unknown") value += L" (unspecified)";
        else value += assumed ? L" (assumed)" : L" (declared)";
        return value;
    };
    const unsigned depth = sourceBitDepth(color.pixelFormat);
    const std::wstring depthText = depth ? std::to_wstring(depth) + L"-bit" : L"Unknown bit depth";
    return L"Transfer: " + tagged(sourceTransferName(color.transfer), color.transferAssumed) +
        L" · Primaries: " + tagged(sourcePrimariesName(color.primaries), color.primariesAssumed) +
        L" · Matrix: " + tagged(sourceMatrixName(color.matrix), color.matrixAssumed) +
        L" · Range: " + tagged(sourceRangeName(color.range), color.rangeAssumed) +
        L" · Format: " + std::wstring(sourcePixelFormatName(color.pixelFormat)) + L" (" + depthText + L")";
}

} // namespace veyra::engine
