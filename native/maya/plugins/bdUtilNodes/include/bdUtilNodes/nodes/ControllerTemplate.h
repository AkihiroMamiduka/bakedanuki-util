#pragma once

#include "bdUtilNodes/nodes/FixedCubeAdjustment.h"

#include <algorithm>
#include <cmath>

#include <maya/M3dView.h>
#include <maya/MFnEnumAttribute.h>
#include <maya/MFnNumericAttribute.h>
#include <maya/MPxNode.h>
#include <maya/MPlug.h>

namespace bdUtilNodes::controllerTemplate {

inline constexpr unsigned part = 1;
inline constexpr unsigned fin = 2;
inline constexpr unsigned guideLine = 4;
inline constexpr unsigned offsetLine = 8;
inline constexpr unsigned all = part | fin | guideLine | offsetLine;

struct Settings {
    bool body = false;
    bool part = false;
    bool fin = false;
    bool guideLine = false;
    bool offsetLine = false;
    double rate = 0.7;
    bool invert = false;

    bool active() const { return body || part || fin || guideLine || offsetLine; }
};

inline MColor displayColor(const MColor& fallback) {
    MStatus status;
    const auto color = M3dView::templateColor(&status);
    return status ? color : fallback;
}

class Attributes {
public:
    MStatus initialize(const char* separatorName, unsigned attachments = all) {
        MFnEnumAttribute enumeration;
        MStatus status;
        separator_ = enumeration.create(separatorName, separatorName, 0, &status);
        if (!status) return status;
        for (const auto flag : {enumeration.addField("-----------------------------------", 0),
                enumeration.setStorable(false), enumeration.setConnectable(false),
                enumeration.setKeyable(false), enumeration.setChannelBox(true)}) {
            if (!flag) return flag;
        }
        status = MPxNode::addAttribute(separator_);
        if (!status) return status;
        status = addToggle(body_, "bodyTmp");
        if (!status) return status;

        MFnNumericAttribute numeric;
        rate_ = numeric.create("rateTmp", "rateTmp", MFnNumericData::kDouble, 0.7, &status);
        if (!status) return status;
        status = numeric.setMin(0.0);
        if (!status) return status;
        status = numeric.setMax(1.0);
        if (!status) return status;
        status = addStatic(rate_);
        if (!status) return status;
        status = addToggle(invert_, "invertTmp");
        if (!status) return status;
        if ((attachments & part) && !(status = addToggle(part_, "partTmp"))) return status;
        if ((attachments & fin) && !(status = addToggle(fin_, "finTmp"))) return status;
        if ((attachments & guideLine) && !(status = addToggle(guide_, "guideTmp"))) return status;
        if ((attachments & offsetLine) && !(status = addToggle(offset_, "offsetTmp"))) return status;
        return MS::kSuccess;
    }

    MStatus lockSeparator(const MObject& node) const { return MPlug(node, separator_).setLocked(true); }

    bool contains(const MObject& attribute) const {
        return !attribute.isNull() && (attribute == body_ || attribute == rate_ || attribute == invert_ ||
            attribute == part_ || attribute == fin_ || attribute == guide_ || attribute == offset_);
    }

    bool read(const MObject& node, bool filled, Settings& settings, bool* bodyEnabled = nullptr) const {
        settings = {};
        MStatus status;
        settings.body = MPlug(node, body_).asBool(&status);
        if (!status) return false;
        if (bodyEnabled) *bodyEnabled = settings.body;
        if (settings.body && !filled) {
            const auto rate = MPlug(node, rate_).asDouble(&status);
            if (!status) return false;
            if (std::isfinite(rate)) settings.rate = std::clamp(rate, 0.0, 1.0);
            settings.invert = MPlug(node, invert_).asBool(&status);
            if (!status) return false;
            settings.body = settings.invert ? settings.rate < 1 : settings.rate > 0;
        }
        const auto toggle = [&](const MObject& attribute, bool& value) {
            if (attribute.isNull()) return true;
            value = MPlug(node, attribute).asBool(&status);
            return bool(status);
        };
        return toggle(part_, settings.part) && toggle(fin_, settings.fin) &&
            toggle(guide_, settings.guideLine) && toggle(offset_, settings.offsetLine);
    }

private:
    static MStatus addStatic(const MObject& attribute) {
        const auto status = fixedCube::configureStaticShapeAttribute(attribute);
        return status ? MPxNode::addAttribute(attribute) : status;
    }

    static MStatus addToggle(MObject& attribute, const char* name) {
        MFnNumericAttribute numeric;
        MStatus status;
        attribute = numeric.create(name, name, MFnNumericData::kBoolean, false, &status);
        return status ? addStatic(attribute) : status;
    }

    MObject separator_, body_, rate_, invert_, part_, fin_, guide_, offset_;
};

}
