#pragma once

#include "bdUtilNodes/nodes/SquareAdjustment.h"

namespace bdUtilNodes::triangleShape {

class TriangleAttributes : public squareShape::SquareAttributes {
public:
    TriangleAttributes() : squareShape::SquareAttributes(squareShape::detail::PlanarKind::triangle) {}
};

[[nodiscard]] const squareShape::StaticGeometry& stockGeometry(bool filled);

}
