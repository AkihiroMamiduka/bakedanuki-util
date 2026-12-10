#pragma once

#include "bdUtilNodes/nodes/SquareAdjustment.h"

namespace bdUtilNodes::arrowPlanarShape {

class ArrowPlanarAttributes : public squareShape::SquareAttributes {
public:
    ArrowPlanarAttributes() : squareShape::SquareAttributes(squareShape::detail::PlanarKind::arrowPlanar) {}
};

}
