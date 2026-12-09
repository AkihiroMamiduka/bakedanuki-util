#pragma once

#include "ColorCubeGeometry.h"

#include <memory>
#include <vector>

#include <maya/MBoundingBox.h>

namespace bdUtilNodes::colorCube::detail {

struct ShapeSettings;

struct StaticMesh {
    std::vector<Point> positions;
    std::vector<unsigned int> indices;
    std::array<IndexRange, groupCount> groups{};
    IndexRange templateRange;
};

struct StaticGeometry {
    StaticMesh line;
    // マーカーの面は Line と同じ頂点配列を参照する。
    StaticMesh lineFaces;
    StaticMesh fill;
    // 補助線と幅のない本体線は、Fill と同じ頂点配列を参照する。
    StaticMesh fillLines;
    MBoundingBox bounds;
};

[[nodiscard]] std::shared_ptr<const StaticGeometry> makeStaticGeometry(const ShapeSettings& settings);
[[nodiscard]] const StaticGeometry& cornerStockGeometry();
[[nodiscard]] const StaticGeometry& crossLine3AxisStockGeometry();
[[nodiscard]] const StaticGeometry& sphereStockGeometry();

}  // namespace bdUtilNodes::colorCube::detail
