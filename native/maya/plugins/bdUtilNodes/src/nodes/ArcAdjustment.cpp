#include "bdUtilNodes/nodes/ArcAdjustment.h"
#include "bdUtilNodes/nodes/ArcGeometry.h"

#include <algorithm>
#include <cmath>
#include <initializer_list>
#include <string>

#include <maya/MAngle.h>
#include <maya/MFnEnumAttribute.h>

namespace bdUtilNodes::arcShape {
namespace {

constexpr std::array offsetNames{"offset1P", "offset1N", "offset2", "offset3P", "offset3N"};
constexpr std::array defaultOffsets{0.5, 0.5, 0.0, 0.5, 0.5};
constexpr std::array scaleNames{"scale1P3", "scale1N3", "scale3P1", "scale3N1"};

MStatus addStaticAttribute(const MObject& attribute) {
    const auto status = fixedCube::configureStaticShapeAttribute(attribute);
    return status ? MPxNode::addAttribute(attribute) : status;
}

}

ArcAttributes::ArcAttributes(bool axial) : ArcAttributes(axial ? ArcKind::axial : ArcKind::radial) {}

MStatus ArcAttributes::initialize() {
    using Kind = fixedCube::AdjustmentAttributes::Kind;
    MStatus status;
    MFnNumericAttribute numeric;
    MFnUnitAttribute unit;
    MFnEnumAttribute enumeration;

    std::size_t separatorIndex = 0;
    const auto addGroup = [&](const auto& inputs) {
        for (const auto& input : inputs) {
            const auto result = addStaticAttribute(input);
            if (!result) return result;
        }
        const auto name = std::string(separatorIndex + 1, '_');
        auto& separator = separators_[separatorIndex++];
        MStatus result;
        separator = enumeration.create(name.c_str(), name.c_str(), 0, &result);
        if (!result) return result;
        for (const auto flag : {
            enumeration.addField("-----------------------------------", 0), enumeration.setStorable(false),
            enumeration.setConnectable(false), enumeration.setKeyable(false), enumeration.setChannelBox(true),
        }) if (!flag) return flag;
        return MPxNode::addAttribute(separator);
    };

    axes_[0] = createSignedAxisAttribute("axis1", "axis1", 0, status);
    if (!status) return status;
    axes_[1] = createSignedAxisAttribute("axis2", "axis2", 2, status);
    if (!status) return status;
    status = addGroup(axes_);
    if (!status) return status;

    for (std::size_t index = 0; index < offsets_.size(); ++index) {
        offsets_[index] = unit.create(offsetNames[index], offsetNames[index],
            MDistance(defaultOffsets[index], MDistance::kCentimeters), &status);
        if (!status) return status;
    }
    status = addGroup(offsets_);
    if (!status) return status;

    for (std::size_t index = 0; index < scales_.size(); ++index) {
        scales_[index] = numeric.create(scaleNames[index], scaleNames[index], MFnNumericData::kDouble, 1.0, &status);
        if (!status) return status;
    }
    status = addGroup(scales_);
    if (!status) return status;

    angle_ = unit.create("arcAngle", "arcAngle", MAngle(defaultArcAngle, MAngle::kRadians), &status);
    if (!status) return status;
    status = unit.setMin(MAngle(0.0, MAngle::kDegrees));
    if (!status) return status;
    status = unit.setMax(MAngle(360.0, MAngle::kDegrees));
    if (!status) return status;
    status = addGroup(std::array{angle_});
    if (!status) return status;

    status = partAttributes_.create();
    if (!status) return status;
    status = addGroup(partAttributes_.inputs());
    if (!status) return status;

    wide_ = numeric.create("wide", "wide", MFnNumericData::kBoolean, false, &status);
    if (!status) return status;
    wideWidth_ = unit.create("wideWidth", "wideWidth", MDistance(0.05, MDistance::kCentimeters), &status);
    if (!status) return status;
    status = unit.setMin(0.0);
    if (!status) return status;
    status = addGroup(std::array{wide_, wideWidth_});
    if (!status) return status;

    offsetLine_ = numeric.create("offsetLine", "offsetLine", MFnNumericData::kBoolean, false, &status);
    if (!status) return status;
    status = addGroup(std::array{offsetLine_});
    if (!status) return status;

    rootSize_ = numeric.create("rootSize", "rootSize", MFnNumericData::kDouble, 1.0, &status);
    if (!status) return status;
    size_ = numeric.create("size", "size", MFnNumericData::kDouble, 1.0, &status);
    if (!status) return status;
    for (const auto result : {
        geoOffset_.create("geoOffset", "geoOffset", Kind::distance),
        geoRotate_.create("geoRotate", "geoRotate", Kind::angle),
        geoScale_.create("geoScale", "geoScale", Kind::number),
        axisOffset_.create("axisOffset", "axisOffset", Kind::distance, "123", "123"),
        axisRotate_.create("axisRotate", "axisRotate", Kind::angle, "123", "123"),
        axisScale_.create("axisScale", "axisScale", Kind::number, "123", "123"),
    }) if (!result) return result;
    for (const auto& attribute : {rootSize_, geoOffset_.parent, geoRotate_.parent, geoScale_.parent,
        axisOffset_.parent, axisRotate_.parent, axisScale_.parent, size_}) {
        status = addStaticAttribute(attribute);
        if (!status) return status;
    }
    return templateAttributes_.initialize("___________", controllerTemplate::part | controllerTemplate::offsetLine);
}

MStatus ArcAttributes::lockSeparators(const MObject& node) const {
    for (const auto& attribute : separators_) {
        const auto status = MPlug(node, attribute).setLocked(true);
        if (!status) return status;
    }
    return templateAttributes_.lockSeparator(node);
}

bool ArcAttributes::contains(const MObject& attribute) const {
    for (const auto& input : axes_) if (input == attribute) return true;
    for (const auto& input : offsets_) if (input == attribute) return true;
    for (const auto& input : scales_) if (input == attribute) return true;
    return attribute == angle_ || partAttributes_.contains(attribute) || attribute == wide_ ||
        attribute == wideWidth_ || attribute == offsetLine_ || attribute == rootSize_ || attribute == size_ ||
        geoOffset_.contains(attribute) || geoRotate_.contains(attribute) || geoScale_.contains(attribute) ||
        axisOffset_.contains(attribute) || axisRotate_.contains(attribute) || axisScale_.contains(attribute) ||
        templateAttributes_.contains(attribute);
}

bool ArcAttributes::read(const MObject& node, std::shared_ptr<const squareShape::StaticGeometry>& output,
    bool filled) const {
    MStatus status;
    GeometrySettings settings;
    settings.firstAxis = MPlug(node, axes_[0]).asShort(&status);
    if (!status) return false;
    settings.secondAxis = MPlug(node, axes_[1]).asShort(&status);
    if (!status) return false;
    for (std::size_t index = 0; index < offsets_.size(); ++index) {
        settings.offsets[index] = MPlug(node, offsets_[index]).asMDistance(&status).asCentimeters();
        if (!status) return false;
    }

    // Square と同じ面・軸の組み合わせで倍率を基準空間へ渡す。
    constexpr std::array faceIndex{1, 3, 8, 10};
    auto& adjustment = settings.adjustment;
    for (std::size_t index = 0; index < scales_.size(); ++index) {
        adjustment.faceScale[faceIndex[index]] = MPlug(node, scales_[index]).asDouble(&status);
        if (!status) return false;
    }
    adjustment.rootSize = MPlug(node, rootSize_).asDouble(&status);
    if (!status) return false;
    adjustment.size = MPlug(node, size_).asDouble(&status);
    if (!status || !geoOffset_.read(node, adjustment.translate) || !geoRotate_.read(node, adjustment.rotate) ||
        !geoScale_.read(node, adjustment.scale) || !axisOffset_.read(node, adjustment.axisTranslate) ||
        !axisRotate_.read(node, adjustment.axisRotate) || !axisScale_.read(node, adjustment.axisScale)) return false;

    const double angle = MPlug(node, angle_).asMAngle(&status).asRadians();
    if (!status || !std::isfinite(angle)) return false;
    settings.angle = std::clamp(angle, 0.0, 2.0 * defaultArcAngle);
    const bool part = MPlug(node, partAttributes_.enabled).asBool(&status);
    if (!status) return false;
    if (part) {
        if (!partAttributes_.read(node, settings.part.emplace())) return false;
        if (settings.part->size == 0.0) settings.part.reset();
    }
    settings.wide = MPlug(node, wide_).asBool(&status);
    if (!status) return false;
    if (settings.wide) {
        settings.wideWidth = MPlug(node, wideWidth_).asMDistance(&status).asCentimeters();
        if (!status) return false;
        if (!std::isfinite(settings.wideWidth) || settings.wideWidth < 0.0) settings.wideWidth = 0.0;
    }
    settings.offsetLine = MPlug(node, offsetLine_).asBool(&status);
    if (!status || !templateAttributes_.read(node, filled, settings.templating)) return false;
    settings.templating.body &= settings.angle > 0.0;
    settings.templating.part &= settings.part.has_value() && settings.angle > 0.0;
    settings.templating.offsetLine &= settings.offsetLine;

    const bool defaultGeometry = settings.firstAxis == 0 && settings.secondAxis == 2 &&
        settings.offsets == defaultOffsets && !adjustment.hasFaceScale() && !adjustment.hasTransform() &&
        settings.angle == defaultArcAngle && !settings.part && (!settings.wide || settings.wideWidth == 0.0) &&
        !settings.offsetLine && !settings.templating.active();
    if (defaultGeometry) output.reset();
    else output = buildGeometry(settings, kind_, filled);
    return true;
}

}

bdUtilNodes::crossArcRadialShape::CrossArcRadialAttributes::CrossArcRadialAttributes()
    : ArcAttributes(arcShape::ArcKind::crossRadial) {}

bdUtilNodes::crossArcAxialShape::CrossArcAxialAttributes::CrossArcAxialAttributes()
    : ArcAttributes(arcShape::ArcKind::crossAxial) {}
