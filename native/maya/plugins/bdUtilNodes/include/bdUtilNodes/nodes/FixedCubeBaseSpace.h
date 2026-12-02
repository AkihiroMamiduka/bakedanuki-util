#pragma once

#include "bdUtilNodes/nodes/SignedShapeAxes.h"

#include <initializer_list>

#include <maya/MDistance.h>
#include <maya/MFnUnitAttribute.h>
#include <maya/MPlug.h>

namespace bdUtilNodes::fixedCube {

struct BaseSpaceAttributes {
    MObject firstAxis;
    MObject secondAxis;
    MObject limits[3][2];

    MStatus create() {
        MStatus status;
        firstAxis = createSignedAxisAttribute("shape1stAxis", "s1a", 0, status);
        if (!status) return status;
        secondAxis = createSignedAxisAttribute("shape2ndAxis", "s2a", 2, status);
        if (!status) return status;

        const char* names[3][2] = {
            {"shapeFaceOffset1N", "shapeFaceOffset1P"},
            {"shapeFaceOffset2N", "shapeFaceOffset2P"},
            {"shapeFaceOffset3N", "shapeFaceOffset3P"},
        };
        const char* shortNames[3][2] = {
            {"sfo1n", "sfo1p"}, {"sfo2n", "sfo2p"}, {"sfo3n", "sfo3p"},
        };
        MFnUnitAttribute unit;
        for (unsigned int axis = 0; axis < 3; ++axis) {
            for (unsigned int side : {1U, 0U}) {
                limits[axis][side] = unit.create(names[axis][side], shortNames[axis][side],
                    MDistance(0.5, MDistance::kCentimeters), &status);
                if (!status) return status;
            }
        }
        return MS::kSuccess;
    }

    bool contains(const MObject& attribute) const {
        return attribute == firstAxis || attribute == secondAxis ||
            attribute == limits[0][1] || attribute == limits[0][0] ||
            attribute == limits[1][1] || attribute == limits[1][0] ||
            attribute == limits[2][1] || attribute == limits[2][0];
    }

    bool read(const MObject& object, short& first, short& second, double (&endpoints)[3][2]) const {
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
        return true;
    }
};

}  // namespace bdUtilNodes::fixedCube
