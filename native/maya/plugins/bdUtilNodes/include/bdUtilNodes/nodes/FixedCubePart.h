#pragma once

#include <array>

#include <maya/MPoint.h>

namespace bdUtilNodes::controllerTemplate {
struct Settings;
}

namespace bdUtilNodes::fixedCube {

struct PartSettings {
    short shape = 0;
    short type = 0;
    double offset = 0.0;
    double size = 1.0;
    double primarySizeScale = 1.0;
    double otherSizeScale = 0.5;
    double lengthScale = 1.0;
    double widthScale = 1.0;
    double heightScale = 1.0;
};

struct IndexedLines;

// 軸指定と全体変換の前に Wide の輪郭と Part の接合を計算し、共有頂点を参照する線を返す。
[[nodiscard]] IndexedLines makeCubeLines(const PartSettings* part, double wideWidth,
    const double (&endpoints)[3][2], const std::array<double, 12>& faceScale, const MPoint (&bodyPositions)[8],
    const MPoint* finPositions, bool guideLine, bool swapAxes = false,
    const controllerTemplate::Settings* templateOptions = nullptr);

}
