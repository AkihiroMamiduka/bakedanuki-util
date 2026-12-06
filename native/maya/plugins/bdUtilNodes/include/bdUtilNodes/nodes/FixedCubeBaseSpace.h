#pragma once

#include "bdUtilNodes/nodes/FixedCubeAttributeNames.h"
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
        firstAxis = createSignedAxisAttribute("axis1", attributeShortName("axis1", "a1"), 0, status);
        if (!status) return status;
        secondAxis = createSignedAxisAttribute("axis2", attributeShortName("axis2", "a2"), 2, status);
        if (!status) return status;

        const char* names[3][2] = {
            {"offset1N", "offset1P"},
            {"offset2N", "offset2P"},
            {"offset3N", "offset3P"},
        };
        const char* shortNames[3][2] = {
            {"o1n", "o1p"}, {"o2n", "o2p"}, {"o3n", "o3p"},
        };
        MFnUnitAttribute unit;
        for (unsigned int axis = 0; axis < 3; ++axis) {
            for (unsigned int side : {1U, 0U}) {
                const auto* name = names[axis][side];
                limits[axis][side] = unit.create(name, attributeShortName(name, shortNames[axis][side]),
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
