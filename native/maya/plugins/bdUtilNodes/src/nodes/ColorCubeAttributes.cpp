#include "ColorCubeAttributes.h"

#include <algorithm>
#include <cmath>
#include <iterator>

#include <maya/MFnEnumAttribute.h>
#include <maya/MFnNumericAttribute.h>
#include <maya/MFnUnitAttribute.h>
#include <maya/MPlug.h>
#include <maya/MPxNode.h>

namespace bdUtilNodes::colorCube::detail {
namespace {

MStatus addStaticAttribute(const MObject& attribute) {
    const auto status = fixedCube::configureStaticShapeAttribute(attribute);
    return status ? MPxNode::addAttribute(attribute) : status;
}

MStatus addToggle(const char* name, MObject& attribute) {
    MStatus status;
    MFnNumericAttribute numeric;
    attribute = numeric.create(name, name, MFnNumericData::kBoolean, false, &status);
    return status ? addStaticAttribute(attribute) : status;
}

bool readToggle(const MObject& node, const MObject& attribute, bool& value) {
    MStatus status;
    value = MPlug(node, attribute).asBool(&status);
    return status;
}

}

bool ShapeSettings::isDefault() const {
    if (fillBodyTemplate || guideLine || offsetLine || wide || part || fin ||
        (kind == ShapeKind::cornerCube && cornerWidth != kDefaultCornerWidth) ||
        adjustment.hasFaceScale() || adjustment.hasTransform())
        return false;
    return std::all_of(std::begin(endpoints), std::end(endpoints), [](const auto& interval) {
        return interval[0] == -0.5 && interval[1] == 0.5;
    });
}

MStatus ShapeAttributes::addSeparator() {
    static constexpr const char* names[] = {"_", "__", "___", "____", "_____", "______", "_______",
        "________", "_________", "__________"};
    if (separatorCount_ >= std::size(names) || separatorCount_ >= separators_.size()) return MS::kFailure;
    MStatus status;
    MFnEnumAttribute enumeration;
    const auto* name = names[separatorCount_];
    const auto separator = enumeration.create(name, name, 0, &status);
    if (!status) return status;
    for (const auto result : {enumeration.addField("-----------------------------------", 0), enumeration.setStorable(false),
            enumeration.setConnectable(false), enumeration.setKeyable(false), enumeration.setChannelBox(true)}) {
        if (!result) return result;
    }
    status = MPxNode::addAttribute(separator);
    if (status) separators_[separatorCount_++] = separator;
    return status;
}

MStatus ShapeAttributes::initialize() {
    separatorCount_ = 0;
    auto status = baseSpace_.create();
    if (!status) return status;
    status = adjustments_.create(false, hasFaceScale());
    if (!status) return status;
    for (const auto& attribute : {baseSpace_.firstAxis, baseSpace_.secondAxis}) {
        status = addStaticAttribute(attribute);
        if (!status) return status;
    }
    status = addToggle("axisSwap", axisSwap_);
    if (!status) return status;
    status = addSeparator();
    if (!status) return status;
    for (const auto& limits : baseSpace_.limits) {
        for (const unsigned int side : {1U, 0U}) {
            status = addStaticAttribute(limits[side]);
            if (!status) return status;
        }
    }
    if (hasFaceScale()) {
        status = addSeparator();
        if (!status) return status;
        for (const auto& attribute : adjustments_.faceParents) {
            status = addStaticAttribute(attribute);
            if (!status) return status;
        }
    }
    if (kind_ == ShapeKind::cornerCube) {
        status = addSeparator();
        if (!status) return status;
        MFnUnitAttribute unit;
        cornerWidth_ = unit.create("cornerWidth", "cornerWidth", MDistance(kDefaultCornerWidth,
            MDistance::kCentimeters), &status);
        if (!status) return status;
        status = unit.setMin(0.0);
        if (!status) return status;
        status = addStaticAttribute(cornerWidth_);
        if (!status) return status;
    }
    status = initializeAdditions();
    if (!status) return status;
    status = addSeparator();
    if (!status) return status;
    for (const auto& attribute : {adjustments_.rootSize, adjustments_.translate.parent, adjustments_.scale.parent,
            adjustments_.axisTranslate.parent, adjustments_.axisScale.parent, adjustments_.size}) {
        status = addStaticAttribute(attribute);
        if (!status) return status;
    }
    status = template_.initialize("___________");
    return status ? addSeparator() : status;
}

MStatus ShapeAttributes::initializeAdditions() {
    auto status = addSeparator();
    if (!status) return status;
    status = addToggle("fin", finEnabled_);
    if (!status) return status;
    status = fin_.create();
    if (!status) return status;
    for (const auto& attribute : {fin_.type, fin_.height, fin_.widthScale}) {
        status = addStaticAttribute(attribute);
        if (!status) return status;
    }

    status = addSeparator();
    if (!status) return status;
    status = part_.create();
    if (!status) return status;
    for (const auto& attribute : part_.inputs()) {
        status = addStaticAttribute(attribute);
        if (!status) return status;
    }

    status = addSeparator();
    if (!status) return status;
    status = addToggle("wide", wide_);
    if (!status) return status;
    MFnUnitAttribute unit;
    wideWidth_ = unit.create("wideWidth", "wideWidth", MDistance(0.05, MDistance::kCentimeters), &status);
    if (!status) return status;
    status = unit.setMin(0.0);
    if (!status) return status;
    status = addStaticAttribute(wideWidth_);
    if (!status) return status;

    status = addSeparator();
    if (!status) return status;
    status = addToggle("guideLine", guideLine_);
    if (!status) return status;
    status = addSeparator();
    return status ? addToggle("offsetLine", offsetLine_) : status;
}

MStatus ShapeAttributes::lockSeparators(const MObject& object) const {
    for (std::size_t i = 0; i < separatorCount_; ++i) {
        const auto status = MPlug(object, separators_[i]).setLocked(true);
        if (!status) return status;
    }
    return template_.lockSeparator(object);
}

bool ShapeAttributes::contains(const MObject& attribute) const {
    return baseSpace_.contains(attribute) || adjustments_.contains(attribute) || attribute == axisSwap_ ||
        (kind_ == ShapeKind::cornerCube && attribute == cornerWidth_) ||
        attribute == guideLine_ || attribute == offsetLine_ || attribute == wide_ || attribute == wideWidth_ ||
        attribute == finEnabled_ || fin_.contains(attribute) || part_.contains(attribute) || template_.contains(attribute);
}

bool ShapeAttributes::read(const MObject& object, ShapeSettings& settings) const {
    settings = {};
    settings.kind = kind_;
    if (!baseSpace_.read(object, settings.firstAxis, settings.secondAxis, settings.endpoints)) return false;
    for (auto& interval : settings.endpoints) {
        if (interval[0] > interval[1]) std::swap(interval[0], interval[1]);
    }

    MStatus status;
    if (kind_ == ShapeKind::cornerCube) {
        const auto width = MPlug(object, cornerWidth_).asMDistance(&status).asCentimeters();
        if (!status) return false;
        settings.cornerWidth = std::isfinite(width) ? std::max(width, 0.0) : 0.0;
    }
    auto& adjustment = settings.adjustment;
    if (hasFaceScale()) {
        for (std::size_t i = 0; i < adjustment.faceScale.size(); ++i) {
            adjustment.faceScale[i] = std::abs(MPlug(object, adjustments_.faceChildren[i]).asDouble(&status));
            if (!status) return false;
        }
    }
    adjustment.rootSize = std::abs(MPlug(object, adjustments_.rootSize).asDouble(&status));
    if (!status) return false;
    adjustment.size = std::abs(MPlug(object, adjustments_.size).asDouble(&status));
    if (!status) return false;

    MVector axisOffset;
    MVector axisScale;
    if (!adjustments_.translate.read(object, adjustment.translate) || !adjustments_.scale.read(object, adjustment.scale) ||
            !adjustments_.axisTranslate.read(object, axisOffset) || !adjustments_.axisScale.read(object, axisScale))
        return false;

    // 本体の軸色を保ったまま、軸空間の移動量と倍率を XYZ へ割り当てる。
    const auto axes = resolveSignedShapeAxes(settings.firstAxis, settings.secondAxis);
    const auto first = axes.first.vector();
    const auto second = axes.second.vector();
    const auto third = first ^ second;
    adjustment.axisTranslate = first * axisOffset.x + second * axisOffset.y + third * axisOffset.z;
    const unsigned int components[] = {axes.first.component, axes.second.component,
        3U - axes.first.component - axes.second.component};
    for (unsigned int axis = 0; axis < 3; ++axis) {
        adjustment.scale[axis] = std::abs(adjustment.scale[axis]);
        adjustment.axisScale[components[axis]] = std::abs(axisScale[axis]);
    }
    return readAdditions(object, settings) &&
        template_.read(object, false, settings.templateSettings, &settings.fillBodyTemplate);
}

bool ShapeAttributes::readAdditions(const MObject& object, ShapeSettings& settings) const {
    bool drawFin;
    bool drawPart;
    if (!readToggle(object, axisSwap_, settings.axisSwap) || !readToggle(object, finEnabled_, drawFin) ||
            !readToggle(object, part_.enabled, drawPart) || !readToggle(object, wide_, settings.wide) ||
            !readToggle(object, guideLine_, settings.guideLine) || !readToggle(object, offsetLine_, settings.offsetLine))
        return false;

    if (settings.wide) {
        MStatus status;
        settings.wideWidth = MPlug(object, wideWidth_).asMDistance(&status).asCentimeters();
        if (!status) return false;
    }
    if (drawFin) {
        auto& finSettings = settings.fin.emplace();
        if (!fin_.read(object, finSettings)) return false;
        if (finSettings.height == 0.0) settings.fin.reset();
    }
    if (drawPart) {
        auto& partSettings = settings.part.emplace();
        if (!part_.read(object, partSettings)) return false;
        if (partSettings.size == 0.0 || (partSettings.type == 1 && partSettings.primarySizeScale == 0.0 &&
                partSettings.otherSizeScale == 0.0))
            settings.part.reset();
    }
    return true;
}

}
