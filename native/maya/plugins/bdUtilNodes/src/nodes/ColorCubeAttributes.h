#pragma once

#include <maya/MString.h>

#include "bdUtilNodes/nodes/ControllerTemplate.h"
#include "bdUtilNodes/nodes/FixedCubeShape.h"

#include <array>
#include <optional>

namespace bdUtilNodes::colorCube::detail {

inline constexpr double kDefaultCornerWidth = 0.2;

enum class ShapeKind { cube, cornerCube, crossLine3Axis, sphere };

struct ShapeSettings {
    double endpoints[3][2] = {{-0.5, 0.5}, {-0.5, 0.5}, {-0.5, 0.5}};
    fixedCube::AdjustmentSettings adjustment;
    short firstAxis = 0;
    short secondAxis = 2;
    bool axisSwap = false;
    ShapeKind kind = ShapeKind::cube;
    double cornerWidth = kDefaultCornerWidth;
    bool guideLine = false;
    bool offsetLine = false;
    bool wide = false;
    double wideWidth = 0.05;
    std::optional<fixedCube::PartSettings> part;
    std::optional<fixedCube::FinSettings> fin;
    controllerTemplate::Settings templateSettings;
    bool fillBodyTemplate = false;

    bool isDefault() const;
};

class ShapeAttributes {
public:
    explicit ShapeAttributes(ShapeKind kind = ShapeKind::cube) : kind_(kind) {}

    MStatus initialize();
    MStatus lockSeparators(const MObject& object) const;
    bool contains(const MObject& attribute) const;
    bool read(const MObject& object, ShapeSettings& settings) const;

private:
    bool hasFaceScale() const { return kind_ == ShapeKind::cube || kind_ == ShapeKind::cornerCube; }
    MStatus initializeAdditions();
    bool readAdditions(const MObject& object, ShapeSettings& settings) const;
    MStatus addSeparator();

    const ShapeKind kind_;
    fixedCube::BaseSpaceAttributes baseSpace_;
    fixedCube::AdjustmentAttributes adjustments_;
    fixedCube::PartAttributes part_;
    fixedCube::FinAttributes fin_;
    controllerTemplate::Attributes template_;
    MObject axisSwap_, cornerWidth_, finEnabled_, wide_, wideWidth_, guideLine_, offsetLine_;
    std::array<MObject, 10> separators_;
    std::size_t separatorCount_ = 0;
};

}
