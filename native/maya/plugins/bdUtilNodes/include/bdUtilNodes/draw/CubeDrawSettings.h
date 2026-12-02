#pragma once

#include <algorithm>
#include <cmath>

namespace bdUtilNodes::fixedCube {
struct DrawSettings {
    bool drawOnTop = false;
    float lineWidth = 1.0f;
    float transparency = 0.0f;
};

inline float validLineWidth(float width) {
    return std::isfinite(width) && width >= 1.0f ? width : 1.0f;
}

inline float validTransparency(float value) {
    return std::isfinite(value) ? std::clamp(value, 0.0f, 1.0f) : 0.0f;
}
}
