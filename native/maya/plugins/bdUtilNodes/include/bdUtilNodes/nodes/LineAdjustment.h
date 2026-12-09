#pragma once

#include <maya/MString.h>

#include "bdUtilNodes/nodes/ControllerTemplate.h"
#include "bdUtilNodes/nodes/FixedCubeShape.h"

#include <array>
#include <memory>
#include <optional>
#include <vector>

#include <maya/MBoundingBox.h>
#include <maya/MObject.h>
#include <maya/MPoint.h>
#include <maya/MStatus.h>

namespace bdUtilNodes::lineShape {

struct StaticGeometry {
    std::vector<MPoint> positions;
    std::vector<unsigned int> indices;
    std::vector<unsigned int> triangles;
    std::vector<unsigned int> templateIndices;
    std::vector<unsigned int> templateTriangles;
    MBoundingBox bounds;
};

enum class LineKind { line, crossLine, crossLine3Axis };

class LineAttributes {
public:
    explicit LineAttributes(LineKind kind = LineKind::line) : kind_(kind) {}

    MStatus initialize();
    MStatus lockSeparators(const MObject& node) const;
    bool contains(const MObject& attribute) const;
    bool read(const MObject& node, std::shared_ptr<const StaticGeometry>& output, bool filled = false) const;

private:
    using Triple = fixedCube::AdjustmentAttributes::Triple;

    const LineKind kind_;
    std::array<MObject, 2> axes_;
    std::array<MObject, 6> offsets_;
    std::array<MObject, 7> separators_;
    MObject fin_, wide_, wideWidth_, guideLine_, offsetLine_, rootSize_, size_;
    fixedCube::FinAttributes finAttributes_;
    fixedCube::PartAttributes partAttributes_;
    Triple geoOffset_, geoRotate_, geoScale_, axisOffset_, axisRotate_, axisScale_;
    controllerTemplate::Attributes templateAttributes_;
};

namespace detail {

struct LineSettings {
    double negative = -0.5;
    double positive = 0.5;
    double wideWidth = 0.0;
    bool guideLine = false;
    bool offsetLine = false;
    std::optional<fixedCube::FinSettings> fin;
    std::optional<fixedCube::PartSettings> part;
    controllerTemplate::Settings templateSettings;
};

struct CrossLineSettings {
    double secondNegative = -0.5;
    double secondPositive = 0.5;
    double thirdNegative = -0.5;
    double thirdPositive = 0.5;
};

void buildGeometry(StaticGeometry& geometry, const LineSettings& settings,
    const fixedCube::AdjustmentTransform& transform, bool filled);
void buildCrossGeometry(StaticGeometry& geometry, const LineSettings& line, const CrossLineSettings& cross,
    const fixedCube::AdjustmentSettings& adjustment, short firstAxis, short secondAxis, LineKind kind, bool filled);

}

}
