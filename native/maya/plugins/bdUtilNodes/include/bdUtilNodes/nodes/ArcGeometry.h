#pragma once

#include <maya/MString.h>

#include "bdUtilNodes/nodes/ControllerTemplate.h"
#include "bdUtilNodes/nodes/FixedCubeAdjustment.h"
#include "bdUtilNodes/nodes/FixedCubePart.h"
#include "bdUtilNodes/nodes/SquareAdjustment.h"

#include <array>
#include <memory>
#include <optional>

namespace bdUtilNodes::arcShape {

inline constexpr double defaultArcAngle = 3.14159265358979323846;

enum class ArcKind : short { radial = 27, axial = 120, crossRadial = 113, crossAxial = 121 };

struct GeometrySettings {
    short firstAxis = 0;
    short secondAxis = 2;
    std::array<double, 5> offsets = {0.5, 0.5, 0.0, 0.5, 0.5};
    fixedCube::AdjustmentSettings adjustment;
    std::optional<fixedCube::PartSettings> part;
    double angle = defaultArcAngle;
    bool wide = false;
    double wideWidth = 0.05;
    bool offsetLine = false;
    controllerTemplate::Settings templating;
};

std::shared_ptr<const squareShape::StaticGeometry> buildGeometry(const GeometrySettings& settings,
    ArcKind kind, bool filled);
const std::shared_ptr<const squareShape::StaticGeometry>& stockGeometry();

}

namespace bdUtilNodes::crossArcRadialShape {

const std::shared_ptr<const squareShape::StaticGeometry>& stockGeometry();

}

namespace bdUtilNodes::crossArcAxialShape {

const std::shared_ptr<const squareShape::StaticGeometry>& stockGeometry();

}
