#pragma once

#include "bdUtilNodes/nodes/SquareAdjustment.h"

namespace bdUtilNodes::cylinderShape {

class CylinderAttributes : public fixedCube::ShapeAttributes {
public:
    MStatus initialize() { return initializeShapeOnly(); }
    bool read(const MObject& node, std::shared_ptr<const squareShape::StaticGeometry>& output, bool filled) const {
        return readSolidGeometry(fixedCube::SolidShapeKind::cylinder, node, output, filled);
    }
};

[[nodiscard]] const squareShape::StaticGeometry& stockGeometry(bool filled);

}
