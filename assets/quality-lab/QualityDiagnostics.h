#pragma once

#include <QImage>
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <vector>

namespace veyra::ui {

struct QualityImageDiagnostics {
    double nearBlackChannelPercent = 0.0;
    double nearWhiteChannelPercent = 0.0;
    double highChromaPixelPercent = 0.0;
    double edgePixelPercent = 0.0;
    double bandingCueWindowPercent = 0.0;
    uint64_t bandingEligibleWindowCount = 0;
};

// These screen-space statistics are diagnostic cues, not a perceptual score.
// Input is expected to be opaque, 8-bit sRGB as produced by the Quality Lab.
inline QualityImageDiagnostics diagnoseQualityImage(const QImage& input) {
    QualityImageDiagnostics result;
    if (input.isNull() || input.width() <= 0 || input.height() <= 0) return result;
    const QImage image = input.format() == QImage::Format_RGB888
        ? input : input.convertToFormat(QImage::Format_RGB888);
    if (image.isNull()) return result;

    const uint64_t pixels = uint64_t(image.width()) * uint64_t(image.height());
    uint64_t blackChannels = 0, whiteChannels = 0, highChromaPixels = 0, edgePixels = 0;
    const auto luma = [](const uchar* p) {
        return uint8_t(std::clamp(int(std::lround(0.2126 * double(p[0]) + 0.7152 * double(p[1]) + 0.0722 * double(p[2]))), 0, 255));
    };
    std::vector<uint8_t> lumaValues(static_cast<size_t>(pixels));
    for (int y = 0; y < image.height(); ++y) {
        const uchar* row = image.constScanLine(y);
        for (int x = 0; x < image.width(); ++x) {
            const uchar* p = row + x * 3;
            const size_t index = size_t(y) * size_t(image.width()) + size_t(x);
            lumaValues[index] = luma(p);
            const int lo = std::min({int(p[0]), int(p[1]), int(p[2])});
            const int hi = std::max({int(p[0]), int(p[1]), int(p[2])});
            for (int channel = 0; channel < 3; ++channel) {
                blackChannels += p[channel] <= 1;
                whiteChannels += p[channel] >= 254;
            }
            highChromaPixels += hi > 0 && (hi - lo) * 10 >= hi * 9;
        }
    }
    const double channelCount = double(pixels) * 3.0;
    result.nearBlackChannelPercent = channelCount ? 100.0 * double(blackChannels) / channelCount : 0.0;
    result.nearWhiteChannelPercent = channelCount ? 100.0 * double(whiteChannels) / channelCount : 0.0;
    result.highChromaPixelPercent = pixels ? 100.0 * double(highChromaPixels) / double(pixels) : 0.0;
    const auto at = [&](int x, int y) {
        return int(lumaValues[size_t(y) * size_t(image.width()) + size_t(x)]);
    };
    for (int y = 1; y + 1 < image.height(); ++y) {
        for (int x = 1; x + 1 < image.width(); ++x) {
            const int gx = at(x + 1, y - 1) + 2 * at(x + 1, y) + at(x + 1, y + 1)
                         - at(x - 1, y - 1) - 2 * at(x - 1, y) - at(x - 1, y + 1);
            const int gy = at(x - 1, y + 1) + 2 * at(x, y + 1) + at(x + 1, y + 1)
                         - at(x - 1, y - 1) - 2 * at(x, y - 1) - at(x + 1, y - 1);
            edgePixels += std::abs(gx) + std::abs(gy) >= 192;
        }
    }
    const uint64_t interiorPixels = image.width() > 2 && image.height() > 2
        ? uint64_t(image.width() - 2) * uint64_t(image.height() - 2) : 0;
    result.edgePixelPercent = interiorPixels ? 100.0 * double(edgePixels) / double(interiorPixels) : 0.0;

    uint64_t eligibleWindows = 0, cueWindows = 0;
    for (int y0 = 0; y0 < image.height(); y0 += 8) {
        for (int x0 = 0; x0 < image.width(); x0 += 8) {
            int values[64]{};
            int width = 0, height = 0, count = 0;
            int minimum = 255, maximum = 0;
            for (int y = y0; y < std::min(image.height(), y0 + 8); ++y) {
                ++height;
                width = 0;
                for (int x = x0; x < std::min(image.width(), x0 + 8); ++x) {
                    const int value = at(x, y);
                    values[count++] = value;
                    minimum = std::min(minimum, value);
                    maximum = std::max(maximum, value);
                    ++width;
                }
            }
            const int span = maximum - minimum;
            if (span < 4 || span > 32 || count < 2) continue;
            int flatTransitions = 0, transitions = 0;
            for (int y = 0; y < height; ++y) {
                for (int x = 0; x < width; ++x) {
                    const int index = y * width + x;
                    if (x + 1 < width) {
                        flatTransitions += std::abs(values[index] - values[index + 1]) <= 1;
                        ++transitions;
                    }
                    if (y + 1 < height) {
                        flatTransitions += std::abs(values[index] - values[index + width]) <= 1;
                        ++transitions;
                    }
                }
            }
            ++eligibleWindows;
            cueWindows += transitions > 0 && flatTransitions * 100 >= transitions * 70;
        }
    }
    result.bandingEligibleWindowCount = eligibleWindows;
    result.bandingCueWindowPercent = eligibleWindows ? 100.0 * double(cueWindows) / double(eligibleWindows) : 0.0;
    return result;
}

} // namespace veyra::ui
