#pragma once

namespace bdUtilNodes::squareShape {

struct StaticGeometry;

}

namespace bdUtilNodes::arrowPlanarShape {

[[nodiscard]] const squareShape::StaticGeometry& stockGeometry(bool filled);

}
