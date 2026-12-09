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
    std::vector<unsigned int> templateIndices;
    std::vector<unsigned int> templateTriangles;
    MBoundingBox bounds;
};

namespace detail {
struct TemplateSettings {
    bool body = false;
    bool part = false;
    bool fin = false;
    bool guideLine = false;
    bool offsetLine = false;
    double rate = 0.7;
    bool invert = false;
};
}

class SquareAttributes {
public:
    MStatus initialize();
    MStatus lockSeparators(const MObject& node) const;
    bool contains(const MObject& attribute) const;
    bool read(const MObject& node, std::shared_ptr<const StaticGeometry>& output, bool filled = false) const;

protected:
    bool readGeometry(const MObject& node, std::shared_ptr<const StaticGeometry>& output, bool filled,
        const detail::TemplateSettings& templateSettings) const;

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

class TemplateSquareAttributes : public SquareAttributes {
public:
    MStatus initialize();
    MStatus lockSeparators(const MObject& node) const;
    bool contains(const MObject& attribute) const;
    bool read(const MObject& node, std::shared_ptr<const StaticGeometry>& output, bool filled = false) const;

private:
    MObject separator_, bodyTemplate_, rate_, invert_, part_, fin_, guideLine_, offsetLine_;
};

namespace detail {
using LineSegment = std::array<MPoint, 2>;
using Corners = std::array<MPoint, 4>;

struct LineGroups {
    std::vector<LineSegment> body;
    std::vector<LineSegment> templateBody;
    std::vector<LineSegment> guides;
    std::vector<LineSegment> part;
    std::vector<LineSegment> fin;
};

void appendPartLines(const fixedCube::PartSettings& settings, const Corners& corners, LineGroups& groups);

struct FillSettings {
    std::vector<MPoint> opening;
    std::optional<Corners> fin;
    std::optional<MPoint> offsetEndpoint;
    const fixedCube::PartSettings* part = nullptr;
    bool outlineOnly = false;
    TemplateSettings templateSettings;
};

void buildFilledGeometry(StaticGeometry& geometry, const Corners& corners, const std::vector<LineSegment>& guides,
    const fixedCube::AdjustmentTransform& transform, const FillSettings& settings);
}

}
