#pragma once

#include "bdUtilNodes/draw/CubeDrawSettings.h"
#include "bdUtilNodes/nodes/FixedCubeAdjustment.h"

#include <initializer_list>

#include <maya/MCacheSchema.h>
#include <maya/MFnAttribute.h>
#include <maya/MFnEnumAttribute.h>
#include <maya/MFnNumericAttribute.h>
#include <maya/MPxNode.h>
#include <maya/MPlug.h>

namespace bdUtilNodes::controllerDraw {

struct DrawAttributes {
    enum Input : unsigned int { onTop = 1, alpha = 2, width = 4, all = onTop | alpha | width };
    MObject separator, drawOnTop, transparency, drawStyle, drawWidth;

    MStatus initialize(const char* separatorName) {
        MStatus status;
        MFnEnumAttribute enumeration;
        separator = enumeration.create(separatorName, separatorName, 0, &status);
        if (!status) return status;
        for (const auto flag : {enumeration.addField("-----------------------------------", 0), enumeration.setStorable(false),
            enumeration.setConnectable(false), enumeration.setKeyable(false), enumeration.setChannelBox(true)}) {
            if (!flag) return flag;
        }
        status = MPxNode::addAttribute(separator);
        return status ? initialize() : status;
    }

    MStatus initialize() {
        MStatus status;
        MFnNumericAttribute numeric;
        MFnEnumAttribute enumeration;
        drawOnTop = numeric.create("drawOnTop", "drawOnTop", MFnNumericData::kBoolean, false, &status);
        if (!status) return status;
        transparency = numeric.create("transparency", "transparency", MFnNumericData::kFloat, 0.0f, &status);
        if (!status) return status;
        status = numeric.setMin(0.0f);
        if (!status) return status;
        status = numeric.setMax(1.0f);
        if (!status) return status;
        drawStyle = enumeration.create("drawStyle", "drawStyle", 0, &status);
        if (!status) return status;
        status = enumeration.addField("Line", 0);
        if (!status) return status;
        status = enumeration.addField("Fill", 1);
        if (!status) return status;
        status = fixedCube::configureStaticShapeAttribute(drawStyle);
        if (!status) return status;
        drawWidth = numeric.create("drawWidth", "drawWidth", MFnNumericData::kFloat, 1.0f, &status);
        if (!status) return status;
        status = numeric.setMin(1.0f);
        if (!status) return status;

        for (const auto& input : {drawOnTop, transparency, drawWidth}) {
            MFnAttribute attribute(input, &status);
            if (!status) return status;
            for (const auto flag : {attribute.setChannelBox(true), attribute.setInternal(true),
                attribute.setAffectsAppearance(true)}) {
                if (!flag) return flag;
            }
        }
        for (const auto& attribute : {drawOnTop, transparency, drawStyle, drawWidth}) {
            status = MPxNode::addAttribute(attribute);
            if (!status) return status;
        }
        return MS::kSuccess;
    }

    unsigned int input(const MObject& attribute) const {
        if (attribute == drawOnTop) return onTop;
        if (attribute == transparency) return alpha;
        if (attribute == drawWidth) return width;
        return 0;
    }

    bool read(const MObject& node, unsigned int inputs, fixedCube::DrawSettings& settings) const {
        MStatus status;
        if (inputs & onTop) {
            settings.drawOnTop = MPlug(node, drawOnTop).asBool(&status);
            if (!status) return false;
        }
        if (inputs & alpha) {
            settings.transparency = fixedCube::validTransparency(MPlug(node, transparency).asFloat(&status));
            if (!status) return false;
        }
        if (inputs & width) {
            settings.lineWidth = fixedCube::validLineWidth(MPlug(node, drawWidth).asFloat(&status));
            if (!status) return false;
        }
        return true;
    }

    void configCache(unsigned int connected, MCacheSchema& schema, const char* error) const {
        for (const auto& attribute : {drawOnTop, transparency, drawWidth}) {
            if (connected & input(attribute)) {
                const auto status = schema.add(attribute);
                if (!status) status.perror(error);
            }
        }
    }
};

}
