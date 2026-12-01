#pragma once

#include <cmath>

namespace bdUtilNodes::fixedCube {
struct DrawSettings {
    bool drawOnTop = false;
    float lineWidth = 1.0f;
};

inline float validLineWidth(float width) {
    return std::isfinite(width) && width >= 1.0f ? width : 1.0f;
}
}
