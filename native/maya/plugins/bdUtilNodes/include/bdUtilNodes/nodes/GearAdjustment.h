#pragma once

#include "bdUtilNodes/nodes/SquareAdjustment.h"

namespace bdUtilNodes::gearShape {

class GearAttributes : public squareShape::SquareAttributes {
public:
    GearAttributes() : squareShape::SquareAttributes(squareShape::detail::PlanarKind::gear) {}
};

[[nodiscard]] const squareShape::StaticGeometry& stockGeometry(bool filled);

}
