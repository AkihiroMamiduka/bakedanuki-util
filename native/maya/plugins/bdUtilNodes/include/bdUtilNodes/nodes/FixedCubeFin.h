#pragma once

#include "bdUtilNodes/draw/FixedCubeGeometry.h"
#include "bdUtilNodes/nodes/FixedCubeAdjustment.h"
#include "bdUtilNodes/nodes/FixedCubeAttributeNames.h"
#ifdef BD_CUBE_PROFILE
#include "CubeDiagnostics.h"
#endif

#include <algorithm>

#include <maya/MDistance.h>
#include <maya/MFnEnumAttribute.h>
#include <maya/MFnNumericAttribute.h>
#include <maya/MFnUnitAttribute.h>
#include <maya/MPlug.h>
#include <maya/MVector.h>

namespace bdUtilNodes::fixedCube {

struct FinSettings {
    bool tapered = false;
    double height = defaultFinHeight;
    double widthScale = defaultFinWidthScale;
};

inline void writeWarpedFinPositions(
    MPoint* points, const FinSettings& fin, const FaceWarp& warp, const double (&endpoints)[3][2],
    bool swapAxes = false
) {
    const unsigned int alongAxis = swapAxes ? 1 : 0, heightAxis = swapAxes ? 0 : 1;
    const double center = warp.center[alongAxis];
    const double halfWidth = warp.span[alongAxis] * (fin.widthScale * 0.5);
    const auto [low, high] = std::minmax(endpoints[alongAxis][0], endpoints[alongAxis][1]);
    const auto face = [&](double along) {
        auto point = MPoint::origin + warp.center;
        point[alongAxis] = along;
        point[heightAxis] = endpoints[heightAxis][1];
        return point;
    };
    if (fin.height == 0.0) {
        // 高さ0では本体内の一点へ縮退させ、幅設定によって境界を広げない。
        std::fill_n(points, finVertexCount, warp.point(face(center)));
        return;
    }
    const double start = center - halfWidth, end = center + halfWidth;
    MVector rise;
    rise[heightAxis] = warp.span[heightAxis] < 0.0 ? -fin.height : fin.height;
    points[0] = warp.point(face(fin.tapered ? std::clamp(start, low, high) : start));
    points[1] = warp.point(face(start)) +
        (fin.tapered && warp.enabled ? warp.faceNormal(face(start), heightAxis) * fin.height : rise);
    points[2] = warp.point(face(end)) + (fin.tapered ? MVector::zero : rise);
    points[3] = warp.point(face(fin.tapered ? std::clamp(end, low, high) : end));
}

struct FinAttributes {
    MObject type;
    MObject height;
    MObject widthScale;

    MStatus create() {
        MStatus status;
        MFnEnumAttribute enumAttribute;
        type = enumAttribute.create("finType", attributeShortName("finType", "fnt"), 0, &status);
        if (!status) return status;
        status = enumAttribute.addField("Standard", 0);
        if (!status) return status;
        status = enumAttribute.addField("Tapered", 1);
        if (!status) return status;
        MFnUnitAttribute unit;
        height = unit.create("finOffsetH", attributeShortName("finOffsetH", "foh"),
            MDistance(defaultFinHeight, MDistance::kCentimeters), &status);
        if (!status) return status;
        MFnNumericAttribute numeric;
        widthScale = numeric.create("finScaleW", attributeShortName("finScaleW", "fsw"),
            MFnNumericData::kDouble, defaultFinWidthScale, &status);
        return status;
    }

    bool contains(const MObject& attribute) const {
        return attribute == type || attribute == height || attribute == widthScale;
    }

    bool read(const MObject& object, FinSettings& fin) const {
#ifdef BD_CUBE_PROFILE
        cubeResearch::profiling::Scope scope(cubeResearch::profiling::Method::finShapeRead);
#endif
        MStatus status;
        fin.tapered = MPlug(object, type).asShort(&status) == 1;
        if (!status) return false;
        fin.height = MPlug(object, height).asMDistance(&status).asCentimeters();
        if (!status) return false;
        fin.widthScale = MPlug(object, widthScale).asDouble(&status);
        return status;
    }
};

}  // namespace bdUtilNodes::fixedCube
