#pragma once

#include "bdUtilNodes/nodes/SquareAdjustment.h"

namespace bdUtilNodes::diamondArrowPlanarShape {

class DiamondArrowPlanarAttributes : public squareShape::SquareAttributes {
public:
    DiamondArrowPlanarAttributes()
        : squareShape::SquareAttributes(squareShape::detail::PlanarKind::diamondArrowPlanar) {}
};

}
