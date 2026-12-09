#pragma once

#include "bdUtilNodes/nodes/SquareAdjustment.h"

namespace bdUtilNodes::circleShape {

class CircleAttributes : public squareShape::SquareAttributes {
public:
    CircleAttributes() : squareShape::SquareAttributes(squareShape::detail::PlanarKind::circle) {}
};

[[nodiscard]] const squareShape::StaticGeometry& stockGeometry(bool filled);

}
