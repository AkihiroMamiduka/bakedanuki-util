#pragma once

#include <maya/MString.h>

#include "bdUtilNodes/nodes/FixedCubeShape.h"

#include <array>
#include <memory>
#include <optional>
#include <vector>

#include <maya/MBoundingBox.h>
#include <maya/MObject.h>
#include <maya/MPoint.h>
#include <maya/MStatus.h>

namespace bdUtilNodes::squareShape {

struct StaticGeometry {
    std::vector<MPoint> positions;
    std::vector<unsigned int> indices;
    std::vector<unsigned int> triangles;
    MBoundingBox bounds;
};

class SquareAttributes {
public:
    MStatus initialize();
    MStatus lockSeparators(const MObject& node) const;
    bool contains(const MObject& attribute) const;
    bool read(const MObject& node, std::shared_ptr<const StaticGeometry>& output, bool filled = false) const;

private:
    using Triple = fixedCube::AdjustmentAttributes::Triple;

    std::array<MObject, 2> axes_;
    std::array<MObject, 5> offsets_;
    std::array<MObject, 4> scales_;
    std::array<MObject, 8> separators_;
    MObject fin_, wide_, wideWidth_, guideLine_, offsetLine_, rootSize_, size_;
    fixedCube::FinAttributes finAttributes_;
    fixedCube::PartAttributes partAttributes_;
    Triple geoOffset_, geoRotate_, geoScale_, axisOffset_, axisRotate_, axisScale_;
};

namespace detail {
using LineSegment = std::array<MPoint, 2>;
using Corners = std::array<MPoint, 4>;

void appendPartLines(const fixedCube::PartSettings& settings, const Corners& corners,
    std::vector<LineSegment>& bodyLines, std::vector<LineSegment>& finLines);

struct FillSettings {
    std::vector<MPoint> opening;
    std::optional<Corners> fin;
    std::optional<MPoint> offsetEndpoint;
    const fixedCube::PartSettings* part = nullptr;
    bool outlineOnly = false;
};

void buildFilledGeometry(StaticGeometry& geometry, const Corners& corners, const std::vector<LineSegment>& guides,
    const fixedCube::AdjustmentTransform& transform, const FillSettings& settings);
}

}
