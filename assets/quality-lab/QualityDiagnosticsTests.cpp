#include "veyra/ui/QualityDiagnostics.h"
#include <QColor>
#include <cstdlib>
#include <iostream>
#include <stdexcept>

namespace {
void require(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}
}

int main() {
    using veyra::ui::diagnoseQualityImage;
    try {
        QImage black(16, 16, QImage::Format_RGB888);
        black.fill(Qt::black);
        const auto blackStats = diagnoseQualityImage(black);
        require(blackStats.nearBlackChannelPercent == 100.0, "black clipping counts all channels at code 0");
        require(blackStats.nearWhiteChannelPercent == 0.0, "black image has no near-white channels");
        require(blackStats.highChromaPixelPercent == 0.0 && blackStats.edgePixelPercent == 0.0,
                "flat black has no chroma or interior edges");

        QImage white(16, 16, QImage::Format_RGB888);
        white.fill(Qt::white);
        const auto whiteStats = diagnoseQualityImage(white);
        require(whiteStats.nearWhiteChannelPercent == 100.0, "white clipping counts all channels at code 255");
        require(whiteStats.nearBlackChannelPercent == 0.0, "white image has no near-black channels");

        QImage red(16, 16, QImage::Format_RGB888);
        red.fill(QColor(255, 0, 0));
        using veyra::ui::sampledMeanDeltaE76;
        require(sampledMeanDeltaE76(red, red) == 0, "identical colours have zero difference");
        require(std::abs(sampledMeanDeltaE76(black, white) - 100) < 0.001, "neutral lightness range");
        require(std::abs(sampledMeanDeltaE76(black, red) - 117.33) < 0.02, "D65 sRGB red versus black");
        const auto redStats = diagnoseQualityImage(red);
        require(redStats.highChromaPixelPercent == 100.0, "saturated red is counted as high chroma");

        QImage step(32, 16, QImage::Format_RGB888);
        for (int y = 0; y < step.height(); ++y) {
            auto* row = step.scanLine(y);
            for (int x = 0; x < step.width(); ++x) {
                const uchar value = x < step.width() / 2 ? 32 : 224;
                row[x * 3] = row[x * 3 + 1] = row[x * 3 + 2] = value;
            }
        }
        require(diagnoseQualityImage(step).edgePixelPercent > 0.0, "a high-contrast boundary is detected by the Sobel cue");

        QImage quantized(8, 8, QImage::Format_RGB888);
        for (int y = 0; y < quantized.height(); ++y) {
            auto* row = quantized.scanLine(y);
            for (int x = 0; x < quantized.width(); ++x) {
                const uchar value = uchar(64 + (x / 2) * 4);
                row[x * 3] = row[x * 3 + 1] = row[x * 3 + 2] = value;
            }
        }
        const auto bandingStats = diagnoseQualityImage(quantized);
        require(bandingStats.bandingEligibleWindowCount == 1 && bandingStats.bandingCueWindowPercent == 100.0,
                "an 8x8 smooth-tone tile with repeated near-equal transitions is surfaced as a banding cue");
        std::cout << "PASS screenshot diagnostics: clipping, chroma, Sobel edges and smooth-tone banding cue\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "FAIL screenshot diagnostics: " << error.what() << '\n';
        return 1;
    }
}
