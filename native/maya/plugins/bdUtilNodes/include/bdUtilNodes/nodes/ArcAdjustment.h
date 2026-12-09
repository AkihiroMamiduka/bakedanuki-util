#pragma once

#include <maya/MString.h>

#include "bdUtilNodes/nodes/ControllerTemplate.h"
#include "bdUtilNodes/nodes/FixedCubeShape.h"

#include <array>
#include <memory>

namespace bdUtilNodes::squareShape {
struct StaticGeometry;
}

namespace bdUtilNodes::arcShape {

class ArcAttributes {
public:
    explicit ArcAttributes(bool axial) : axial_(axial) {}

    MStatus initialize();
    MStatus lockSeparators(const MObject& node) const;
    bool contains(const MObject& attribute) const;
    bool read(const MObject& node, std::shared_ptr<const squareShape::StaticGeometry>& output,
        bool filled = false) const;

private:
    using Triple = fixedCube::AdjustmentAttributes::Triple;

    const bool axial_;
    std::array<MObject, 2> axes_;
    std::array<MObject, 5> offsets_;
    std::array<MObject, 4> scales_;
    std::array<MObject, 7> separators_;
    MObject angle_, wide_, wideWidth_, offsetLine_, rootSize_, size_;
    fixedCube::ArcPartAttributes partAttributes_;
    controllerTemplate::Attributes templateAttributes_;
    Triple geoOffset_, geoRotate_, geoScale_, axisOffset_, axisRotate_, axisScale_;
};

}
