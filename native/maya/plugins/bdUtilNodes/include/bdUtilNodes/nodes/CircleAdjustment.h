#pragma once

#include "bdUtilNodes/nodes/SquareAdjustment.h"

namespace bdUtilNodes::circleShape {

class CircleAttributes : public squareShape::SquareAttributes {
public:
    CircleAttributes() : squareShape::SquareAttributes(true) {}
};

[[nodiscard]] const squareShape::StaticGeometry& stockGeometry(bool filled);

namespace detail {
[[nodiscard]] std::shared_ptr<const squareShape::StaticGeometry> buildGeometry(
    const squareShape::detail::PlanarSettings& source, bool filled,
    const squareShape::detail::TemplateSettings& templating);
}

}
