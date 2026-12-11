#pragma once

#include "bdUtilNodes/draw/FixedCubeGeometry.h"
#include "bdUtilNodes/nodes/FixedCubeAdjustment.h"
#include "bdUtilNodes/nodes/FixedCubeAttributeNames.h"
#include "bdUtilNodes/nodes/FixedCubeBaseSpace.h"
#include "bdUtilNodes/nodes/FixedCubeFin.h"
#include "bdUtilNodes/nodes/ControllerTemplate.h"
#ifndef BD_CUBE_RESEARCH_LEGACY_NAMES
#include "bdUtilNodes/nodes/FixedCubePart.h"
#endif
#ifdef BD_CUBE_PROFILE
#include "CubeDiagnostics.h"
#endif

#include <array>
#include <initializer_list>
#include <iterator>
#include <memory>
#include <optional>

#include <maya/MDistance.h>
#include <maya/MFnAttribute.h>
#include <maya/MFnNumericAttribute.h>
#include <maya/MFnUnitAttribute.h>
#include <maya/MPlug.h>
#include <maya/MPxNode.h>

namespace bdUtilNodes::filledCube {
struct ShapeGeometry;
}

namespace bdUtilNodes::squareShape {
struct StaticGeometry;
}

namespace bdUtilNodes::fixedCube {

enum class SolidShapeKind : short {
    octahedron = 24,
    diamondArrowSpatial = 25,
    sphere = 33,
    cylinder = 36,
    squareArrowAxial = 41,
    circleArrowAxial = 43,
    capsule = 122,
    squareArrowSpatial = 124,
    circleArrowSpatial = 125,
    diamondArrowAxial = 128,
    arrowSpatial = 129,
};

#ifndef BD_CUBE_RESEARCH_LEGACY_NAMES
template<bool IsArc>
struct PartAttributeSet {
    MObject enabled;
    MObject shape;
    MObject type;
    MObject offset;
    MObject size;
    MObject primarySizeScale;
    MObject otherSizeScale;
    MObject lengthScale;
    MObject widthScale;
    MObject heightScale;

    auto inputs() const {
        if constexpr (IsArc) {
            return std::array{enabled, shape, type, offset, size, lengthScale, widthScale, heightScale};
        } else {
            return std::array{enabled, shape, type, offset, size, primarySizeScale, otherSizeScale,
                lengthScale, widthScale, heightScale};
        }
    }

    bool contains(const MObject& attribute) const {
        for (const auto& input : inputs()) if (input == attribute) return true;
        return false;
    }

    MStatus create() {
        MStatus status;
        MFnNumericAttribute numeric;
        enabled = numeric.create("part", attributeShortName("part", "pt"), MFnNumericData::kBoolean, false, &status);
        if (!status) return status;

        MFnEnumAttribute enumeration;
        shape = enumeration.create("partShape", attributeShortName("partShape", "psh"), 0, &status);
        if (!status) return status;
        constexpr const char* shapes[] = {
            "Arrow2D", "Arrow3D", "Triangle", "Square", "Diamond", "Circle", "Cube", "Octahedron", "Sphere",
            "Pyramid", "Cone",
        };
        for (short index = 0; index < 11; ++index) {
            status = enumeration.addField(shapes[index], index);
            if (!status) return status;
        }
        type = enumeration.create("partType", attributeShortName("partType", "ptp"), 0, &status);
        if (!status) return status;
        constexpr const char* types[] = {"AtEnd", "AtEnds", "AtApex"};
        for (short index = 0; index < (IsArc ? 3 : 2); ++index) {
            status = enumeration.addField(types[index], index);
            if (!status) return status;
        }

        MFnUnitAttribute unit;
        offset = unit.create("partOffset", attributeShortName("partOffset", "po"),
            MDistance(0, MDistance::kCentimeters), &status);
        if (!status) return status;
        struct DoubleInput {
            MObject& attribute;
            const char* name;
            const char* shortName;
            double defaultValue;
        };
        const DoubleInput values[] = {
            {size, "partSize", "ps", 1.0},
            {lengthScale, "partScaleL", "pscl", 1.0},
            {widthScale, "partScaleW", "pscw", 1.0},
            {heightScale, "partScaleH", "psch", 1.0},
        };
        for (const auto& value : values) {
            value.attribute = numeric.create(value.name, attributeShortName(value.name, value.shortName), MFnNumericData::kDouble,
                value.defaultValue, &status);
            if (!status) return status;
        }
        if constexpr (!IsArc) {
            primarySizeScale = numeric.create("partMainSize", attributeShortName("partMainSize", "pms"),
                MFnNumericData::kDouble, 1.0, &status);
            if (!status) return status;
            otherSizeScale = numeric.create("partSubSize", attributeShortName("partSubSize", "pss"),
                MFnNumericData::kDouble, 0.5, &status);
            if (!status) return status;
        }
        return MS::kSuccess;
    }

    bool read(const MObject& object, PartSettings& settings) const {
        MStatus status;
        settings.shape = MPlug(object, shape).asShort(&status);
        if (!status) return false;
        settings.type = MPlug(object, type).asShort(&status);
        if (!status) return false;
        settings.offset = MPlug(object, offset).asMDistance(&status).asCentimeters();
        if (!status) return false;
        const std::pair<const MObject&, double&> values[] = {
            {size, settings.size}, {lengthScale, settings.lengthScale},
            {widthScale, settings.widthScale}, {heightScale, settings.heightScale},
        };
        for (const auto& value : values) {
            value.second = MPlug(object, value.first).asDouble(&status);
            if (!status) return false;
        }
        if constexpr (IsArc) {
            settings.primarySizeScale = 1.0;
            settings.otherSizeScale = 1.0;
        } else {
            settings.primarySizeScale = MPlug(object, primarySizeScale).asDouble(&status);
            if (!status) return false;
            settings.otherSizeScale = MPlug(object, otherSizeScale).asDouble(&status);
            if (!status) return false;
        }
        return true;
    }
};

using PartAttributes = PartAttributeSet<false>;
using ArcPartAttributes = PartAttributeSet<true>;
#endif

struct ShapeAttributes {
    BaseSpaceAttributes baseSpace;
    MObject guideLine;
    MObject offsetLine;
    MObject drawOnTop;
    MObject lineWidth;
    MObject transparency;
#ifdef BD_CUBE_RESEARCH_LEGACY_NAMES
    MObject separators[7];
#else
    MObject axisSwap;
    MObject separators[9];
    MObject wide;
    MObject wideWidth;
    PartAttributes partAttributes;
#endif
    AdjustmentAttributes adjustments;
    controllerTemplate::Attributes templateAttributes;
    bool hasTemplateAttributes = false;
#ifndef BD_CUBE_RESEARCH_FIN
    MObject fin;
#endif
#if !defined(BD_CUBE_RESEARCH_FIN) || defined(BD_CUBE_RESEARCH_FIN_ATTRIBUTES)
    FinAttributes finAttributes;
#endif

    static MStatus createSeparator(MFnEnumAttribute& attribute, const char* name, MObject& result) {
        MStatus status;
        result = attribute.create(name, name, 0, &status);
        if (!status) return status;
        for (const auto flag : {attribute.addField("-----------------------------------", 0),
                attribute.setStorable(false), attribute.setConnectable(false), attribute.setKeyable(false),
                attribute.setChannelBox(true)}) {
            if (!flag) return flag;
        }
        return MS::kSuccess;
    }

    MStatus initialize(bool includeDrawWidth = true, const MObject& drawStyle = MObject::kNullObj) {
        return initializeAttributes(includeDrawWidth, drawStyle, false);
    }

    MStatus initializeShapeOnly() {
        return initializeAttributes(false, MObject::kNullObj, true);
    }

private:
    MStatus initializeAttributes(bool includeDrawWidth, const MObject& drawStyle, bool shapeOnly) {
#ifdef BD_CUBE_RESEARCH_FIXED_BASE
        (void)includeDrawWidth;
        (void)drawStyle;
        (void)shapeOnly;
        return MS::kSuccess;
#else
        auto status = baseSpace.create();
        if (!status) return status;

        MFnNumericAttribute numeric;
#ifndef BD_CUBE_RESEARCH_LEGACY_NAMES
        axisSwap = numeric.create("axisSwap", attributeShortName("axisSwap", "asw"),
            MFnNumericData::kBoolean, false, &status);
        if (!status) return status;
        if (!shapeOnly) {
            drawOnTop = numeric.create("drawOnTop", attributeShortName("drawOnTop", "dot"),
                MFnNumericData::kBoolean, false, &status);
            if (!status) return status;
            if (includeDrawWidth) {
                lineWidth = numeric.create("drawWidth", attributeShortName("drawWidth", "dw"),
                    MFnNumericData::kFloat, 1.0f, &status);
                if (!status) return status;
                status = numeric.setMin(1.0f);
                if (!status) return status;
            }
            transparency = numeric.create("transparency", attributeShortName("transparency", "tp"),
                MFnNumericData::kFloat, 0.0f, &status);
            if (!status) return status;
            status = numeric.setMin(0.0f);
            if (!status) return status;
            status = numeric.setMax(1.0f);
            if (!status) return status;
            for (const auto& attribute : {drawOnTop, lineWidth, transparency}) {
                if (attribute.isNull()) continue;
                MFnNumericAttribute display(attribute, &status);
                if (!status) return status;
                status = display.setChannelBox(true);
                if (!status) return status;
                status = display.setInternal(true);
                if (!status) return status;
                status = display.setAffectsAppearance(true);
                if (!status) return status;
            }
        }
#else
        (void)includeDrawWidth;
        (void)drawStyle;
        (void)shapeOnly;
#endif
        guideLine = numeric.create("guideLine", attributeShortName("guideLine", "gl"),
            MFnNumericData::kBoolean, false, &status);
        if (!status) return status;
        offsetLine = numeric.create("offsetLine", attributeShortName("offsetLine", "ol"),
            MFnNumericData::kBoolean, false, &status);
        if (!status) return status;

#ifndef BD_CUBE_RESEARCH_LEGACY_NAMES
        wide = numeric.create("wide", attributeShortName("wide", "wd"), MFnNumericData::kBoolean, false, &status);
        if (!status) return status;
        MFnUnitAttribute unit;
        wideWidth = unit.create("wideWidth", attributeShortName("wideWidth", "ww"),
            MDistance(0.05, MDistance::kCentimeters), &status);
        if (!status) return status;
        status = unit.setMin(0.0);
        if (!status) return status;
        status = partAttributes.create();
        if (!status) return status;
#endif
#ifndef BD_CUBE_RESEARCH_FIN
        fin = numeric.create("fin", attributeShortName("fin", "fn"), MFnNumericData::kBoolean, false, &status);
        if (!status) return status;
#endif
#if !defined(BD_CUBE_RESEARCH_FIN) || defined(BD_CUBE_RESEARCH_FIN_ATTRIBUTES)
        status = finAttributes.create();
        if (!status) return status;
#endif
        status = adjustments.create();
        if (!status) return status;
        MFnEnumAttribute enumAttribute;
        const char* separatorNames[] = {"_", "__", "___", "____", "_____", "______", "_______", "________", "_________"};
#ifdef BD_CUBE_RESEARCH_LEGACY_NAMES
        const auto separatorCount = std::size(separators);
#else
        const auto separatorCount = std::size(separators) - (shapeOnly ? 1 : 0);
#endif
        for (std::size_t i = 0; i < separatorCount; ++i) {
            status = createSeparator(enumAttribute, separatorNames[i], separators[i]);
            if (!status) return status;
        }
        // 区切りは表示だけに使い、形状の dirty 判定へ含めない。
        unsigned int separator = 0;
        const auto addSeparator = [&] { return MPxNode::addAttribute(separators[separator++]); };
#ifdef BD_CUBE_RESEARCH_LEGACY_NAMES
        status = addSeparator();
        if (!status) return status;
#endif
        status = addAxisAttributes();
        if (!status) return status;
#ifndef BD_CUBE_RESEARCH_LEGACY_NAMES
        status = addStaticAttribute(axisSwap);
        if (!status) return status;
#endif
        status = addSeparator();
        if (!status) return status;
        status = addLimitAttributes();
        if (!status) return status;
        status = addSeparator();
        if (!status) return status;
        for (const auto& attribute : adjustments.faceParents) {
            status = addStaticAttribute(attribute);
            if (!status) return status;
        }
        status = addSeparator();
        if (!status) return status;
#ifndef BD_CUBE_RESEARCH_FIN
        status = addStaticAttribute(fin);
        if (!status) return status;
#endif
#if !defined(BD_CUBE_RESEARCH_FIN) || defined(BD_CUBE_RESEARCH_FIN_ATTRIBUTES)
        for (const auto& attribute : {finAttributes.type, finAttributes.height, finAttributes.widthScale}) {
            status = addStaticAttribute(attribute);
            if (!status) return status;
        }
#endif
        status = addSeparator();
        if (!status) return status;
#ifndef BD_CUBE_RESEARCH_LEGACY_NAMES
        for (const auto& attribute : partAttributes.inputs()) {
            status = addStaticAttribute(attribute);
            if (!status) return status;
        }
        status = addSeparator();
        if (!status) return status;
        for (const auto& attribute : {wide, wideWidth}) {
            status = addStaticAttribute(attribute);
            if (!status) return status;
        }
        status = addSeparator();
        if (!status) return status;
#endif
        status = addStaticAttribute(guideLine);
        if (!status) return status;
        status = addSeparator();
        if (!status) return status;
        status = addStaticAttribute(offsetLine);
        if (!status) return status;
        status = addSeparator();
        if (!status) return status;
        for (const auto& attribute : {adjustments.rootSize, adjustments.translate.parent,
            adjustments.rotate.parent, adjustments.scale.parent, adjustments.axisTranslate.parent,
            adjustments.axisRotate.parent, adjustments.axisScale.parent, adjustments.size}) {
            status = addStaticAttribute(attribute);
            if (!status) return status;
        }
#ifndef BD_CUBE_RESEARCH_LEGACY_NAMES
        if (shapeOnly || !drawStyle.isNull()) {
            status = templateAttributes.initialize("___________");
            if (!status) return status;
            hasTemplateAttributes = true;
        }
        if (shapeOnly) return MS::kSuccess;
        status = addSeparator();
        if (!status) return status;
        // 統合型では Line と Fill の共通設定から登録し、線幅を最後に並べる。
        const auto drawAttributes = drawStyle.isNull()
            ? std::array{drawOnTop, lineWidth, transparency, MObject::kNullObj}
            : std::array{drawOnTop, transparency, drawStyle, lineWidth};
        for (const auto& attribute : drawAttributes) {
            if (attribute.isNull()) continue;
            status = MPxNode::addAttribute(attribute);
            if (!status) return status;
        }
#endif
        return MS::kSuccess;
#endif
    }

public:
    bool contains(const MObject& attribute) const {
#ifdef BD_CUBE_RESEARCH_FIXED_BASE
        (void)attribute;
        return false;
#else
        const bool bodyAttribute = baseSpace.contains(attribute) || attribute == guideLine ||
            attribute == offsetLine || adjustments.contains(attribute);
#if !defined(BD_CUBE_RESEARCH_LEGACY_NAMES) && !defined(BD_CUBE_RESEARCH_FIN)
        return bodyAttribute || attribute == axisSwap || attribute == fin || finAttributes.contains(attribute) ||
            (hasTemplateAttributes && templateAttributes.contains(attribute)) ||
            attribute == wide || attribute == wideWidth || partAttributes.contains(attribute);
#elif !defined(BD_CUBE_RESEARCH_FIN)
        return bodyAttribute || attribute == fin || finAttributes.contains(attribute);
#elif defined(BD_CUBE_RESEARCH_FIN_ATTRIBUTES)
        return bodyAttribute || finAttributes.contains(attribute);
#else
        return bodyAttribute;
#endif
#endif
    }

    MStatus lockSeparators(const MObject& object) const {
        for (const auto& attribute : separators) {
            if (attribute.isNull()) continue;
            const auto status = MPlug(object, attribute).setLocked(true);
            if (!status) return status;
        }
        return hasTemplateAttributes ? templateAttributes.lockSeparator(object) : MS::kSuccess;
    }

    bool readPositions(const MObject& object, MPoint (&positions)[vertexCount], bool& drawGuideLine,
        MPoint (&finPositions)[finVertexCount], bool& drawFin, bool* preciseBodyBounds = nullptr,
        std::optional<OffsetLineGeometry>* drawOffsetLine = nullptr, IndexedLines* indexedLines = nullptr) const {
        drawFin = false;
        if (preciseBodyBounds) *preciseBodyBounds = false;
        if (drawOffsetLine) drawOffsetLine->reset();
        if (indexedLines) *indexedLines = {};
        AdjustmentSettings adjustment;
#ifdef BD_CUBE_RESEARCH_FIXED_BASE
        (void)object;
        drawGuideLine = false;
        constexpr short first = 0;
        constexpr short second = 2;
        constexpr double endpoints[3][2] = {{-0.5, 0.5}, {-0.5, 0.5}, {-0.5, 0.5}};
#else
        short first;
        short second;
        double endpoints[3][2];
        if (!readBaseSettings(object, first, second, endpoints, drawGuideLine, drawFin)) return false;
        if (!adjustments.read(object, adjustment)) return false;
#endif
        const auto axes = resolveSignedShapeAxes(first, second);
        const auto firstVector = axes.first.vector();
        const auto secondVector = axes.second.vector();
        const auto thirdVector = firstVector ^ secondVector;
        const FaceWarp warp(adjustment, endpoints);
        const AdjustmentTransform transform(adjustment, firstVector, secondVector, thirdVector);
        if (preciseBodyBounds) *preciseBodyBounds = warp.enabled || transform.enabled;
        for (unsigned int i = 0; i < bodyVertexCount; ++i) {
            positions[i] = transform.point(bodyPoint(i, endpoints, warp));
        }
#ifdef BD_CUBE_RESEARCH_FIN
        FinSettings fin;
#ifdef BD_CUBE_RESEARCH_FIN_ATTRIBUTES
        if (!finAttributes.read(object, fin)) return false;
#endif
        writeWarpedFinPositions(positions + bodyVertexCount, fin, warp, endpoints);
        for (unsigned int i = bodyVertexCount; i < vertexCount; ++i) positions[i] = transform.point(positions[i]);
#elif !defined(BD_CUBE_RESEARCH_FIXED_BASE)
#ifndef BD_CUBE_RESEARCH_LEGACY_NAMES
        MStatus axisStatus;
        const bool swapAxes = MPlug(object, axisSwap).asBool(&axisStatus);
        if (!axisStatus) return false;
#else
        constexpr bool swapAxes = false;
#endif
        if (drawFin) {
            FinSettings settings;
            if (!finAttributes.read(object, settings)) return false;
            drawFin = settings.height != 0.0;
            if (drawFin) writeWarpedFinPositions(finPositions, settings, warp, endpoints, swapAxes);
        }
#endif
#ifndef BD_CUBE_RESEARCH_FIXED_BASE
        if (drawOffsetLine) {
            MStatus status;
            const bool enabled = MPlug(object, offsetLine).asBool(&status);
            if (!status) return false;
            if (enabled) {
                // 面倍率は limits の中点を動かさず、Fin の寸法も終点へ含めない。
                const auto center = transform.point(MPoint::origin + warp.center);
                if (hasOffsetLine(center)) *drawOffsetLine = OffsetLineGeometry{MPoint::origin, center};
            }
        }
#endif
#if !defined(BD_CUBE_RESEARCH_LEGACY_NAMES) && !defined(BD_CUBE_RESEARCH_FIN) && !defined(BD_CUBE_RESEARCH_FIXED_BASE)
        if (indexedLines && !readIndexedLines(object, warp, endpoints, transform, drawGuideLine,
            drawFin ? finPositions : nullptr, swapAxes, drawOffsetLine && drawOffsetLine->has_value(),
            *indexedLines)) return false;
#endif
#if !defined(BD_CUBE_RESEARCH_FIN) && !defined(BD_CUBE_RESEARCH_FIXED_BASE)
        if (drawFin) for (auto& point : finPositions) point = transform.point(point);
#endif
        return true;
    }

#if !defined(BD_CUBE_RESEARCH_LEGACY_NAMES) && !defined(BD_CUBE_RESEARCH_FIXED_BASE) && !defined(BD_CUBE_RESEARCH_FIN)
    bool readFilledGeometry(const MObject& object, filledCube::ShapeGeometry& geometry) const;
#endif

private:
    static MPoint bodyPoint(unsigned int index, const double (&endpoints)[3][2], const FaceWarp& warp) {
        const auto& original = vertices[index];
        return warp.point(MPoint(endpoints[0][original[0] > 0], endpoints[1][original[1] > 0], endpoints[2][original[2] > 0]));
    }

#ifndef BD_CUBE_RESEARCH_LEGACY_NAMES
protected:
    bool readPartSettings(const MObject& object, std::optional<PartSettings>& part) const {
        MStatus status;
        const bool enabled = MPlug(object, partAttributes.enabled).asBool(&status);
        if (!status) return false;
        if (!enabled) return true;
        auto& settings = part.emplace();
        if (!partAttributes.read(object, settings)) return false;
        if (settings.size == 0.0 || (settings.type == 1 && settings.primarySizeScale == 0.0 &&
            settings.otherSizeScale == 0.0)) part.reset();
        return true;
    }

private:
    bool readIndexedLines(const MObject& object, const FaceWarp& warp, const double (&endpoints)[3][2],
        const AdjustmentTransform& transform, bool drawGuideLine, const MPoint* finPositions,
        bool swapAxes, bool hasOffset, IndexedLines& lines) const {
        MStatus status;
        const bool drawWide = MPlug(object, wide).asBool(&status);
        if (!status) return false;
        double width = 0;
        if (drawWide) {
            width = MPlug(object, wideWidth).asMDistance(&status).asCentimeters();
            if (!status) return false;
        }
        std::optional<PartSettings> part;
        if (!readPartSettings(object, part)) return false;
        controllerTemplate::Settings options;
        if (hasTemplateAttributes && !templateAttributes.read(object, false, options)) return false;
        options.part &= part.has_value();
        options.fin &= finPositions != nullptr;
        options.guideLine &= drawGuideLine;
        options.offsetLine &= hasOffset;
        if (!(width > 1e-12) && !part && !options.active()) return true;

        MPoint bodyPositions[bodyVertexCount];
        for (unsigned int i = 0; i < bodyVertexCount; ++i) {
            bodyPositions[i] = bodyPoint(i, endpoints, warp);
        }
        lines = makeCubeLines(part ? &*part : nullptr, width, endpoints, warp.settings.faceScale,
            bodyPositions, finPositions, drawGuideLine, swapAxes, options.active() ? &options : nullptr);
        for (auto& point : lines.vertices) point = transform.point(point);
        return true;
    }
#endif

    MStatus addAxisAttributes() const {
        for (const auto& attribute : {baseSpace.firstAxis, baseSpace.secondAxis}) {
            const auto status = addStaticAttribute(attribute);
            if (!status) return status;
        }
        return MS::kSuccess;
    }

    MStatus addLimitAttributes() const {
        for (unsigned int axis = 0; axis < 3; ++axis) for (unsigned int side : {1U, 0U}) {
            const auto status = addStaticAttribute(baseSpace.limits[axis][side]);
            if (!status) return status;
        }
        return MS::kSuccess;
    }

protected:
    bool readSolidGeometry(SolidShapeKind kind, const MObject& node,
        std::shared_ptr<const squareShape::StaticGeometry>& output, bool filled) const;

#ifndef BD_CUBE_RESEARCH_FIXED_BASE
    bool readBaseSettings(const MObject& object, short& first, short& second,
        double (&endpoints)[3][2], bool& drawGuideLine, bool& drawFin) const {
#ifdef BD_CUBE_PROFILE
        cubeResearch::profiling::Scope scope(cubeResearch::profiling::Method::baseShapeRead);
#endif
        if (!baseSpace.read(object, first, second, endpoints)) return false;
        MStatus status;
        drawGuideLine = MPlug(object, guideLine).asBool(&status);
        if (!status) return false;
#ifndef BD_CUBE_RESEARCH_FIN
        drawFin = MPlug(object, fin).asBool(&status);
        if (!status) return false;
#else
        (void)drawFin;
#endif
        return true;
    }
#endif

private:
    static MStatus addStaticAttribute(const MObject& attribute) {
        const auto status = configureStaticShapeAttribute(attribute);
        if (!status) return status;
        return MPxNode::addAttribute(attribute);
    }
};

}  // namespace bdUtilNodes::fixedCube
