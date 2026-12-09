#include "bdUtilNodes/nodes/LineAdjustment.h"

#include <cmath>
#include <string>
#include <utility>

namespace bdUtilNodes::lineShape {
namespace {

MStatus addStaticAttribute(const MObject& attribute) {
    const auto status = fixedCube::configureStaticShapeAttribute(attribute);
    return status ? MPxNode::addAttribute(attribute) : status;
}

}

MStatus LineAttributes::initialize() {
    using Kind = fixedCube::AdjustmentAttributes::Kind;
    MStatus status;
    MFnNumericAttribute numeric;
    MFnUnitAttribute unit;
    MFnEnumAttribute enumeration;

    axes_[0] = createSignedAxisAttribute("axis1", "axis1", 0, status);
    if (!status) return status;
    axes_[1] = createSignedAxisAttribute("axis2", "axis2", 2, status);
    if (!status) return status;

    constexpr const char* offsetNames[] = {"offset1P", "offset1N", "offset2P", "offset2N", "offset3P", "offset3N"};
    const std::size_t offsetCount = kind_ == LineKind::line ? 2 : offsets_.size();
    for (std::size_t i = 0; i < offsetCount; ++i) {
        if (kind_ == LineKind::crossLine && i == 3) continue;
        const bool planeOffset = kind_ == LineKind::crossLine && i == 2;
        const auto* name = planeOffset ? "offset2" : offsetNames[i];
        offsets_[i] = unit.create(name, name, MDistance(planeOffset ? 0.0 : 0.5, MDistance::kCentimeters), &status);
        if (!status) return status;
    }

    struct NamedInput {
        MObject& attribute;
        const char* name;
    };
    const NamedInput toggles[] = {{fin_, "fin"}, {wide_, "wide"},
        {guideLine_, "guideLine"}, {offsetLine_, "offsetLine"}};
    for (const auto& input : toggles) {
        input.attribute = numeric.create(input.name, input.name, MFnNumericData::kBoolean, false, &status);
        if (!status) return status;
    }
    status = finAttributes_.create();
    if (!status) return status;
    status = partAttributes_.create();
    if (!status) return status;
    wideWidth_ = unit.create("wideWidth", "wideWidth", MDistance(0.05, MDistance::kCentimeters), &status);
    if (!status) return status;
    status = unit.setMin(0.0);
    if (!status) return status;

    const NamedInput sizes[] = {{rootSize_, "rootSize"}, {size_, "size"}};
    for (const auto& input : sizes) {
        input.attribute = numeric.create(input.name, input.name, MFnNumericData::kDouble, 1.0, &status);
        if (!status) return status;
    }
    status = geoOffset_.create("geoOffset", "geoOffset", Kind::distance);
    if (!status) return status;
    status = geoRotate_.create("geoRotate", "geoRotate", Kind::angle);
    if (!status) return status;
    status = axisOffset_.create("axisOffset", "axisOffset", Kind::distance, "123", "123");
    if (!status) return status;
    status = axisRotate_.create("axisRotate", "axisRotate", Kind::angle, "123", "123");
    if (!status) return status;
    if (kind_ != LineKind::line) {
        status = geoScale_.create("geoScale", "geoScale", Kind::number);
        if (!status) return status;
        status = axisScale_.create("axisScale", "axisScale", Kind::number, "123", "123");
        if (!status) return status;
    }

    std::size_t separatorIndex = 0;
    const auto addSeparator = [&] {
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
    const auto addGroup = [&](const auto& group) {
        for (const auto& attribute : group) {
            const auto result = addStaticAttribute(attribute);
            if (!result) return result;
        }
        return addSeparator();
    };
    status = addGroup(axes_);
    if (!status) return status;
    for (std::size_t i = 0; i < offsetCount; ++i) {
        if (offsets_[i].isNull()) continue;
        status = addStaticAttribute(offsets_[i]);
        if (!status) return status;
    }
    status = addSeparator();
    if (!status) return status;
    status = addGroup(std::array{fin_, finAttributes_.type, finAttributes_.height, finAttributes_.widthScale});
    if (!status) return status;
    status = addGroup(partAttributes_.inputs());
    if (!status) return status;
    status = addGroup(std::array{wide_, wideWidth_});
    if (!status) return status;
    status = addGroup(std::array{guideLine_});
    if (!status) return status;
    status = addGroup(std::array{offsetLine_});
    if (!status) return status;

    for (const auto& attribute : {rootSize_, geoOffset_.parent, geoRotate_.parent, geoScale_.parent,
        axisOffset_.parent, axisRotate_.parent, axisScale_.parent, size_}) {
        if (attribute.isNull()) continue;
        status = addStaticAttribute(attribute);
        if (!status) return status;
    }
    return templateAttributes_.initialize("__________");
}

MStatus LineAttributes::lockSeparators(const MObject& node) const {
    for (const auto& attribute : separators_) {
        const auto status = MPlug(node, attribute).setLocked(true);
        if (!status) return status;
    }
    return templateAttributes_.lockSeparator(node);
}

bool LineAttributes::contains(const MObject& attribute) const {
    for (const auto& input : axes_) if (input == attribute) return true;
    for (const auto& input : offsets_) if (input == attribute) return true;
    return attribute == fin_ || finAttributes_.contains(attribute) || partAttributes_.contains(attribute) ||
        attribute == wide_ || attribute == wideWidth_ || attribute == guideLine_ || attribute == offsetLine_ ||
        attribute == rootSize_ || attribute == size_ || geoOffset_.contains(attribute) || geoRotate_.contains(attribute) ||
        axisOffset_.contains(attribute) || axisRotate_.contains(attribute) || templateAttributes_.contains(attribute) ||
        (kind_ != LineKind::line && (geoScale_.contains(attribute) || axisScale_.contains(attribute)));
}

bool LineAttributes::read(const MObject& node, std::shared_ptr<const StaticGeometry>& output, bool filled) const {
    MStatus status;
    const auto firstAxis = MPlug(node, axes_[0]).asShort(&status);
    if (!status) return false;
    const auto secondAxis = MPlug(node, axes_[1]).asShort(&status);
    if (!status) return false;

    detail::LineSettings settings;
    settings.positive = MPlug(node, offsets_[0]).asMDistance(&status).asCentimeters();
    if (!status) return false;
    settings.negative = -MPlug(node, offsets_[1]).asMDistance(&status).asCentimeters();
    if (!status) return false;
    detail::CrossLineSettings cross;
    if (kind_ != LineKind::line) {
        const auto second = MPlug(node, offsets_[2]).asMDistance(&status).asCentimeters();
        if (!status) return false;
        if (kind_ == LineKind::crossLine) {
            cross.secondNegative = second - 0.5;
            cross.secondPositive = second + 0.5;
        } else {
            cross.secondNegative = -MPlug(node, offsets_[3]).asMDistance(&status).asCentimeters();
            if (!status) return false;
            cross.secondPositive = second;
        }
        cross.thirdPositive = MPlug(node, offsets_[4]).asMDistance(&status).asCentimeters();
        if (!status) return false;
        cross.thirdNegative = -MPlug(node, offsets_[5]).asMDistance(&status).asCentimeters();
        if (!status) return false;
    }

    fixedCube::AdjustmentSettings adjustment;
    adjustment.rootSize = MPlug(node, rootSize_).asDouble(&status);
    if (!status) return false;
    adjustment.size = MPlug(node, size_).asDouble(&status);
    if (!status || !geoOffset_.read(node, adjustment.translate) || !geoRotate_.read(node, adjustment.rotate) ||
        !axisOffset_.read(node, adjustment.axisTranslate) || !axisRotate_.read(node, adjustment.axisRotate)) return false;
    if (kind_ != LineKind::line && (!geoScale_.read(node, adjustment.scale) ||
        !axisScale_.read(node, adjustment.axisScale))) return false;

    const bool fin = MPlug(node, fin_).asBool(&status);
    if (!status) return false;
    if (fin) {
        if (!finAttributes_.read(node, settings.fin.emplace())) return false;
        if (settings.fin->height == 0) settings.fin.reset();
    }
    const bool part = MPlug(node, partAttributes_.enabled).asBool(&status);
    if (!status) return false;
    if (part) {
        if (!partAttributes_.read(node, settings.part.emplace())) return false;
        const auto& tuning = *settings.part;
        if (tuning.size == 0 || (tuning.type == 1 && tuning.primarySizeScale == 0 && tuning.otherSizeScale == 0))
            settings.part.reset();
    }
    const bool wide = MPlug(node, wide_).asBool(&status);
    if (!status) return false;
    if (wide) {
        settings.wideWidth = MPlug(node, wideWidth_).asMDistance(&status).asCentimeters();
        if (!status) return false;
        if (!std::isfinite(settings.wideWidth) || settings.wideWidth < 0) settings.wideWidth = 0;
    }
    settings.guideLine = MPlug(node, guideLine_).asBool(&status);
    if (!status) return false;
    if (kind_ != LineKind::line && settings.wideWidth == 0) settings.guideLine = false;
    settings.offsetLine = MPlug(node, offsetLine_).asBool(&status);
    if (!status) return false;
    if (!templateAttributes_.read(node, filled, settings.templateSettings)) return false;

    const auto axes = resolveSignedShapeAxes(firstAxis, secondAxis);
    const bool stockAxes = kind_ == LineKind::line ? axes.first.component == 0 :
        firstAxis == 0 && secondAxis == 2 && cross.secondNegative == -0.5 && cross.secondPositive == 0.5 &&
        cross.thirdNegative == -0.5 && cross.thirdPositive == 0.5;
    if (stockAxes && settings.negative == -0.5 && settings.positive == 0.5 &&
        !adjustment.hasTransform() && !settings.fin && !settings.part && settings.wideWidth == 0 &&
        !settings.guideLine && !settings.offsetLine && !settings.templateSettings.body) {
        output.reset();
        return true;
    }

    auto geometry = std::make_shared<StaticGeometry>();
    if (kind_ != LineKind::line) {
        detail::buildCrossGeometry(*geometry, settings, cross, adjustment, firstAxis, secondAxis, kind_, filled);
    } else {
        const auto first = axes.first.vector(), second = axes.second.vector();
        const fixedCube::AdjustmentTransform transform(adjustment, first, second, first ^ second);
        detail::buildGeometry(*geometry, settings, transform, filled);
    }
    output = std::move(geometry);
    return true;
}

}
