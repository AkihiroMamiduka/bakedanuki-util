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
using TemplateSettings = controllerTemplate::Settings;
enum class PlanarKind : short {
    gear = 0, square = 8, circle = 116, diamond = 79, triangle = 6,
    arrowPlanar = 39, squareArrowPlanar = 126, diamondArrowPlanar = 123, circleArrowPlanar = 127,
};

struct PlanarSettings {
    static constexpr std::array<double, 5> defaultOffsets{0.5, 0.5, 0, 0.5, 0.5};
    short firstAxis = 0;
    short secondAxis = 2;
    std::array<double, 5> offsets = defaultOffsets;
    fixedCube::AdjustmentSettings adjustment;
    std::optional<fixedCube::FinSettings> fin;
    std::optional<fixedCube::PartSettings> part;
    bool wide = false;
    double wideWidth = 0;
    bool guideLine = false;
    bool offsetLine = false;

    bool usesStockGeometry(bool filled) const {
        return firstAxis == 0 && secondAxis == 2 && offsets == defaultOffsets &&
            !adjustment.hasFaceScale() && !adjustment.hasTransform() &&
            !fin && !part && wideWidth == 0 && (!filled || !wide) && !guideLine && !offsetLine;
    }
};

[[nodiscard]] std::shared_ptr<const StaticGeometry> buildPresetGeometry(PlanarKind kind,
    const PlanarSettings& source, bool filled, const TemplateSettings& templating);
}

class SquareAttributes {
public:
    SquareAttributes() = default;
    MStatus initialize();
    MStatus lockSeparators(const MObject& node) const;
    bool contains(const MObject& attribute) const;
    bool read(const MObject& node, std::shared_ptr<const StaticGeometry>& output, bool filled = false) const;

protected:
    explicit SquareAttributes(detail::PlanarKind kind) : kind_(kind) {}

private:
    using Triple = fixedCube::AdjustmentAttributes::Triple;

    detail::PlanarKind kind_ = detail::PlanarKind::square;
    std::array<MObject, 2> axes_;
    std::array<MObject, 5> offsets_;
    std::array<MObject, 4> scales_;
    std::array<MObject, 8> separators_;
    MObject fin_, wide_, wideWidth_, guideLine_, offsetLine_, rootSize_, size_;
    fixedCube::FinAttributes finAttributes_;
    fixedCube::PartAttributes partAttributes_;
    Triple geoOffset_, geoRotate_, geoScale_, axisOffset_, axisRotate_, axisScale_;
    controllerTemplate::Attributes template_;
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
