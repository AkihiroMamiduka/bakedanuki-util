#pragma once

#include "bdUtilNodes/draw/FixedCubeGeometry.h"
#include "bdUtilNodes/nodes/FixedCubeAdjustment.h"
#include "bdUtilNodes/nodes/FixedCubeFin.h"
#include "bdUtilNodes/nodes/SignedShapeAxes.h"
#ifndef BD_CUBE_RESEARCH_LEGACY_NAMES
#include "bdUtilNodes/nodes/FixedCubePart.h"
#endif
#ifdef BD_CUBE_PROFILE
#include "CubeDiagnostics.h"
#endif

#include <initializer_list>
#include <optional>

#include <maya/MDistance.h>
#include <maya/MFnAttribute.h>
#include <maya/MFnNumericAttribute.h>
#include <maya/MFnUnitAttribute.h>
#include <maya/MPlug.h>
#include <maya/MPxNode.h>

namespace bdUtilNodes::fixedCube {

#ifndef BD_CUBE_RESEARCH_LEGACY_NAMES
struct PartAttributes {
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
        return std::array<MObject, 10>{enabled, shape, type, offset, size, primarySizeScale,
            otherSizeScale, lengthScale, widthScale, heightScale};
    }

    bool contains(const MObject& attribute) const {
        for (const auto& input : inputs()) if (input == attribute) return true;
        return false;
    }

    MStatus create() {
        MStatus status;
        MFnNumericAttribute numeric;
        enabled = numeric.create("shapePart", "spt", MFnNumericData::kBoolean, false, &status);
        if (!status) return status;

        MFnEnumAttribute enumeration;
        shape = enumeration.create("shapePartShape", "spsh", 0, &status);
        if (!status) return status;
        constexpr const char* shapes[] = {
            "Arrow2D", "Arrow3D", "Triangle", "Square", "Diamond", "Circle", "Cube", "Octahedron", "Sphere",
            "Pyramid", "Cone",
        };
        for (short index = 0; index < 11; ++index) {
            status = enumeration.addField(shapes[index], index);
            if (!status) return status;
        }
        type = enumeration.create("shapePartType", "sptp", 0, &status);
        if (!status) return status;
        constexpr const char* types[] = {"AtEnd", "AtEnds", "AtApex"};
        for (short index = 0; index < 3; ++index) {
            status = enumeration.addField(types[index], index);
            if (!status) return status;
        }

        MFnUnitAttribute unit;
        offset = unit.create("shapePartOffset", "spo", MDistance(0, MDistance::kCentimeters), &status);
        if (!status) return status;
        struct DoubleInput {
            MObject& attribute;
            const char* name;
            const char* shortName;
            double defaultValue;
        };
        const DoubleInput values[] = {
            {size, "shapePartSize", "sps", 1.0},
            {primarySizeScale, "shapePartPrimarySizeScale", "sppss", 1.0},
            {otherSizeScale, "shapePartOtherSizeScale", "sposs", 0.5},
            {lengthScale, "shapePartLengthScale", "spls", 1.0},
            {widthScale, "shapePartWidthScale", "spws", 1.0},
            {heightScale, "shapePartHeightScale", "sphs", 1.0},
        };
        for (const auto& value : values) {
            value.attribute = numeric.create(value.name, value.shortName, MFnNumericData::kDouble,
                value.defaultValue, &status);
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
            {size, settings.size}, {primarySizeScale, settings.primarySizeScale},
            {otherSizeScale, settings.otherSizeScale}, {lengthScale, settings.lengthScale},
            {widthScale, settings.widthScale}, {heightScale, settings.heightScale},
        };
        for (const auto& value : values) {
            value.second = MPlug(object, value.first).asDouble(&status);
            if (!status) return false;
        }
        return true;
    }
};
#endif

struct ShapeAttributes {
    bool simple = false;
    MObject firstAxis;
    MObject secondAxis;
    MObject limits[3][2];
    MObject guideLine;
    MObject offsetLine;
    MObject drawOnTop;
    MObject lineWidth;
    MObject transparency;
#ifdef BD_CUBE_RESEARCH_LEGACY_NAMES
    MObject separators[7];
#else
    MObject axisSwap;
    MObject separators[10];
    MObject wide;
    MObject wideWidth;
    PartAttributes partAttributes;
#endif
    AdjustmentAttributes adjustments;
#ifndef BD_CUBE_RESEARCH_FIN
    MObject fin;
#endif
#if !defined(BD_CUBE_RESEARCH_FIN) || defined(BD_CUBE_RESEARCH_FIN_ATTRIBUTES)
    FinAttributes finAttributes;
#endif

    MStatus initializeSimple() {
        simple = true;
        return initialize();
    }

    MStatus initialize() {
#ifdef BD_CUBE_RESEARCH_FIXED_BASE
        return MS::kSuccess;
#else
        MStatus status;
        firstAxis = createSignedAxisAttribute("shape1stAxis", "s1a", 0, status);
        if (!status) return status;
        secondAxis = createSignedAxisAttribute("shape2ndAxis", "s2a", 2, status);
        if (!status) return status;

        MFnUnitAttribute unit;
        const char* names[3][2] = {
            {"shapeBaseSpace1stAxisMinus", "shapeBaseSpace1stAxisPlus"},
            {"shapeBaseSpace2ndAxisMinus", "shapeBaseSpace2ndAxisPlus"},
            {"shapeBaseSpace3rdAxisMinus", "shapeBaseSpace3rdAxisPlus"},
        };
        const char* shortNames[3][2] = {
            {"sbsp1m", "sbsp1p"}, {"sbsp2m", "sbsp2p"}, {"sbsp3m", "sbsp3p"},
        };
        for (unsigned int axis = 0; axis < 3; ++axis) {
            for (unsigned int side : {1U, 0U}) {
                limits[axis][side] = unit.create(names[axis][side], shortNames[axis][side],
                    MDistance(0.5, MDistance::kCentimeters), &status);
                if (!status) return status;
            }
        }

        if (simple) {
            status = addAxisAttributes();
            if (!status) return status;
            return addLimitAttributes();
        }

        MFnNumericAttribute numeric;
#ifndef BD_CUBE_RESEARCH_LEGACY_NAMES
        axisSwap = numeric.create("shapeAxisSwap", "sasw", MFnNumericData::kBoolean, false, &status);
        if (!status) return status;
        drawOnTop = numeric.create("shapeDrawOnTop", "sdot", MFnNumericData::kBoolean, false, &status);
        if (!status) return status;
        lineWidth = numeric.create("shapeDrawLineWidth", "sdlw", MFnNumericData::kFloat, 1.0f, &status);
        if (!status) return status;
        status = numeric.setMin(1.0f);
        if (!status) return status;
        transparency = numeric.create("shapeTransparency", "stp", MFnNumericData::kFloat, 0.0f, &status);
        if (!status) return status;
        status = numeric.setMin(0.0f);
        if (!status) return status;
        status = numeric.setMax(1.0f);
        if (!status) return status;
        for (const auto& attribute : {drawOnTop, lineWidth, transparency}) {
            MFnNumericAttribute display(attribute, &status);
            if (!status) return status;
            status = display.setChannelBox(true);
            if (!status) return status;
            status = display.setInternal(true);
            if (!status) return status;
            status = display.setAffectsAppearance(true);
            if (!status) return status;
        }
#endif
        guideLine = numeric.create("shapeGuideLine", "sgl", MFnNumericData::kBoolean, false, &status);
        if (!status) return status;
        offsetLine = numeric.create("shapeOffsetLine", "sol", MFnNumericData::kBoolean, false, &status);
        if (!status) return status;

#ifndef BD_CUBE_RESEARCH_LEGACY_NAMES
        wide = numeric.create("shapeWide", "swd", MFnNumericData::kBoolean, false, &status);
        if (!status) return status;
        wideWidth = unit.create("shapeWideWidth", "sww", MDistance(0.05, MDistance::kCentimeters), &status);
        if (!status) return status;
        status = unit.setMin(0.0);
        if (!status) return status;
        status = partAttributes.create();
        if (!status) return status;
#endif
#ifndef BD_CUBE_RESEARCH_FIN
        fin = numeric.create("shapeFin", "sfn", MFnNumericData::kBoolean, false, &status);
        if (!status) return status;
#endif
#if !defined(BD_CUBE_RESEARCH_FIN) || defined(BD_CUBE_RESEARCH_FIN_ATTRIBUTES)
        status = finAttributes.create();
        if (!status) return status;
#endif
        status = adjustments.create();
        if (!status) return status;
        MFnEnumAttribute enumAttribute;
        const char* separatorNames[] = {"_", "__", "___", "____", "_____", "______", "_______", "________", "_________", "__________"};
        for (unsigned int i = 0; i < sizeof(separators) / sizeof(separators[0]); ++i) {
            separators[i] = enumAttribute.create(separatorNames[i], separatorNames[i], 0, &status);
            if (!status) return status;
            status = enumAttribute.addField("-----------------------------------", 0);
            if (!status) return status;
            status = enumAttribute.setStorable(false);
            if (!status) return status;
            status = enumAttribute.setConnectable(false);
            if (!status) return status;
            status = enumAttribute.setKeyable(false);
            if (!status) return status;
            status = enumAttribute.setChannelBox(true);
            if (!status) return status;
        }
        // 区切りは表示だけに使い、形状の dirty 判定へ含めない。
        unsigned int separator = 0;
        const auto addSeparator = [&] { return MPxNode::addAttribute(separators[separator++]); };
        status = addSeparator();
        if (!status) return status;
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
#ifndef BD_CUBE_RESEARCH_LEGACY_NAMES
        // 表示入力は接続とキー設定を許可し、静的形状の更新対象から独立させる。
        for (const auto& attribute : {drawOnTop, lineWidth, transparency}) {
            status = MPxNode::addAttribute(attribute);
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
        for (const auto& attribute : partAttributes.inputs()) {
            status = addStaticAttribute(attribute);
            if (!status) return status;
        }
        status = addSeparator();
        if (!status) return status;
#endif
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
        return MS::kSuccess;
#endif
    }

    bool contains(const MObject& attribute) const {
        if (simple) {
            if (attribute == firstAxis || attribute == secondAxis) return true;
            for (const auto& sides : limits) {
                if (attribute == sides[0] || attribute == sides[1]) return true;
            }
            return false;
        }
#ifdef BD_CUBE_RESEARCH_FIXED_BASE
        (void)attribute;
        return false;
#else
        const bool bodyAttribute = attribute == firstAxis || attribute == secondAxis ||
            attribute == limits[0][1] || attribute == limits[0][0] ||
            attribute == limits[1][1] || attribute == limits[1][0] ||
            attribute == limits[2][1] || attribute == limits[2][0] || attribute == guideLine ||
            attribute == offsetLine || adjustments.contains(attribute);
#if !defined(BD_CUBE_RESEARCH_LEGACY_NAMES) && !defined(BD_CUBE_RESEARCH_FIN)
        return bodyAttribute || attribute == axisSwap || attribute == fin || finAttributes.contains(attribute) ||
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
        return MS::kSuccess;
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
        if (!simple && !adjustments.read(object, adjustment)) return false;
#endif
        const auto axes = resolveSignedShapeAxes(first, second);
        const auto firstVector = axes.first.vector();
        const auto secondVector = axes.second.vector();
        const auto thirdVector = firstVector ^ secondVector;
        const FaceWarp warp(adjustment, endpoints);
        const AdjustmentTransform transform(adjustment, firstVector, secondVector, thirdVector);
        if (preciseBodyBounds) *preciseBodyBounds = warp.enabled || transform.enabled;
        for (unsigned int i = 0; i < bodyVertexCount; ++i) {
            const auto& original = vertices[i];
            const MPoint point(endpoints[0][original[0] > 0], endpoints[1][original[1] > 0], endpoints[2][original[2] > 0]);
            positions[i] = transform.point(warp.point(point));
        }
#ifdef BD_CUBE_RESEARCH_FIN
        FinSettings fin;
#ifdef BD_CUBE_RESEARCH_FIN_ATTRIBUTES
        if (!finAttributes.read(object, fin)) return false;
#endif
        writeWarpedFinPositions(positions + bodyVertexCount, fin, warp, endpoints);
        for (unsigned int i = bodyVertexCount; i < vertexCount; ++i) positions[i] = transform.point(positions[i]);
#elif !defined(BD_CUBE_RESEARCH_FIXED_BASE)
        bool swapAxes = false;
#ifndef BD_CUBE_RESEARCH_LEGACY_NAMES
        if (!simple) {
            MStatus status;
            swapAxes = MPlug(object, axisSwap).asBool(&status);
            if (!status) return false;
        }
#endif
        if (drawFin) {
            FinSettings settings;
            if (!finAttributes.read(object, settings)) return false;
            drawFin = settings.height != 0.0;
            if (drawFin) writeWarpedFinPositions(finPositions, settings, warp, endpoints, swapAxes);
        }
#ifndef BD_CUBE_RESEARCH_LEGACY_NAMES
        if (indexedLines && !simple && !readIndexedLines(
            object, warp, endpoints, transform, drawGuideLine, drawFin ? finPositions : nullptr, swapAxes,
            *indexedLines)) {
            return false;
        }
#endif
        if (drawFin) for (auto& point : finPositions) point = transform.point(point);
#endif
#ifndef BD_CUBE_RESEARCH_FIXED_BASE
        if (drawOffsetLine && !simple) {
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
        return true;
    }

private:
#ifndef BD_CUBE_RESEARCH_LEGACY_NAMES
    bool readIndexedLines(const MObject& object, const FaceWarp& warp, const double (&endpoints)[3][2],
        const AdjustmentTransform& transform, bool drawGuideLine, const MPoint* finPositions,
        bool swapAxes, IndexedLines& lines) const {
        MStatus status;
        const bool drawWide = MPlug(object, wide).asBool(&status);
        if (!status) return false;
        double width = 0;
        if (drawWide) {
            width = MPlug(object, wideWidth).asMDistance(&status).asCentimeters();
            if (!status) return false;
        }
        const bool drawPart = MPlug(object, partAttributes.enabled).asBool(&status);
        if (!status) return false;
        std::optional<PartSettings> part;
        if (drawPart) {
            auto& settings = part.emplace();
            if (!partAttributes.read(object, settings)) return false;
            if (settings.size == 0.0 || (settings.type == 1 && settings.primarySizeScale == 0.0 &&
                settings.otherSizeScale == 0.0)) part.reset();
        }
        if (!(width > 1e-12) && !part) return true;

        MPoint bodyPositions[bodyVertexCount];
        for (unsigned int i = 0; i < bodyVertexCount; ++i) {
            const auto& original = vertices[i];
            const MPoint point(endpoints[0][original[0] > 0], endpoints[1][original[1] > 0], endpoints[2][original[2] > 0]);
            bodyPositions[i] = warp.point(point);
        }
        lines = makeCubeLines(part ? &*part : nullptr, width, endpoints, warp.settings.faceScale,
            bodyPositions, finPositions, drawGuideLine, swapAxes);
        for (auto& point : lines.vertices) point = transform.point(point);
        return true;
    }
#endif

    MStatus addAxisAttributes() const {
        for (const auto& attribute : {firstAxis, secondAxis}) {
            const auto status = addStaticAttribute(attribute);
            if (!status) return status;
        }
        return MS::kSuccess;
    }

    MStatus addLimitAttributes() const {
        for (unsigned int axis = 0; axis < 3; ++axis) for (unsigned int side : {1U, 0U}) {
            const auto status = addStaticAttribute(limits[axis][side]);
            if (!status) return status;
        }
        return MS::kSuccess;
    }

#ifndef BD_CUBE_RESEARCH_FIXED_BASE
    bool readBaseSettings(const MObject& object, short& first, short& second,
        double (&endpoints)[3][2], bool& drawGuideLine, bool& drawFin) const {
#ifdef BD_CUBE_PROFILE
        cubeResearch::profiling::Scope scope(cubeResearch::profiling::Method::baseShapeRead);
#endif
        MStatus status;
        first = MPlug(object, firstAxis).asShort(&status);
        if (!status) return false;
        second = MPlug(object, secondAxis).asShort(&status);
        if (!status) return false;

        for (unsigned int axis = 0; axis < 3; ++axis) {
            for (unsigned int side = 0; side < 2; ++side) {
                endpoints[axis][side] = MPlug(object, limits[axis][side])
                    .asMDistance(&status).asCentimeters() * (side == 0 ? -1 : 1);
                if (!status) return false;
            }
        }
        if (simple) {
            drawGuideLine = false;
            drawFin = false;
            return true;
        }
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

    static MStatus addStaticAttribute(const MObject& attribute) {
        const auto status = configureStaticShapeAttribute(attribute);
        if (!status) return status;
        return MPxNode::addAttribute(attribute);
    }
};

}  // namespace bdUtilNodes::fixedCube
