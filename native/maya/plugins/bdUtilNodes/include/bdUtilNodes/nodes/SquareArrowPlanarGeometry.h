#pragma once

namespace bdUtilNodes::squareShape {

struct StaticGeometry;

}

namespace bdUtilNodes::squareArrowPlanarShape {

[[nodiscard]] const squareShape::StaticGeometry& stockGeometry(bool filled);

}
