#pragma once

#include "bdUtilNodes/nodes/SquareAdjustment.h"

namespace bdUtilNodes::circleArrowPlanarShape {

class CircleArrowPlanarAttributes : public squareShape::SquareAttributes {
public:
    CircleArrowPlanarAttributes()
        : squareShape::SquareAttributes(squareShape::detail::PlanarKind::circleArrowPlanar) {}
};

}
