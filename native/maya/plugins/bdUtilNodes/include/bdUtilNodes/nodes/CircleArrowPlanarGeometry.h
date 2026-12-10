#pragma once

namespace bdUtilNodes::squareShape {

struct StaticGeometry;

}

namespace bdUtilNodes::circleArrowPlanarShape {

[[nodiscard]] const squareShape::StaticGeometry& stockGeometry(bool filled);

}
