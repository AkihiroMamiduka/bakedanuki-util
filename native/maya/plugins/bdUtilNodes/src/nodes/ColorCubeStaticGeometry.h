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
    // 補助線のインデックスは、塗り面と同じ頂点配列を参照する。
    StaticMesh fillLines;
    MBoundingBox bounds;
};

[[nodiscard]] std::shared_ptr<const StaticGeometry> makeStaticGeometry(const ShapeSettings& settings);
[[nodiscard]] const StaticGeometry& cornerStockGeometry();

}  // namespace bdUtilNodes::colorCube::detail
