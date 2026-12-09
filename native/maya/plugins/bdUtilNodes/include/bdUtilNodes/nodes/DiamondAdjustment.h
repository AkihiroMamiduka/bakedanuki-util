#pragma once

#include "bdUtilNodes/nodes/SquareAdjustment.h"

namespace bdUtilNodes::diamondShape {

class DiamondAttributes : public squareShape::SquareAttributes {
public:
    DiamondAttributes() : squareShape::SquareAttributes(squareShape::detail::PlanarKind::diamond) {}
};

[[nodiscard]] const squareShape::StaticGeometry& stockGeometry(bool filled);

}
