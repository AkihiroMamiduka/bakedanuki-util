#pragma once

#include "bdUtilNodes/nodes/SquareAdjustment.h"

namespace bdUtilNodes::squareArrowPlanarShape {

class SquareArrowPlanarAttributes : public squareShape::SquareAttributes {
public:
    SquareArrowPlanarAttributes()
        : squareShape::SquareAttributes(squareShape::detail::PlanarKind::squareArrowPlanar) {}
};

}
