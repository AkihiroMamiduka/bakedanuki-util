#pragma once

namespace bdUtilNodes::squareShape {

struct StaticGeometry;

}

namespace bdUtilNodes::diamondArrowPlanarShape {

[[nodiscard]] const squareShape::StaticGeometry& stockGeometry(bool filled);

}
