#pragma once

#include <maya/MObject.h>
#include <maya/MStatus.h>
#include <maya/MString.h>
#include <maya/MTypeId.h>

namespace MHWRender {
class MPxGeometryOverride;
class MPxSubSceneOverride;
}

namespace bdUtilNodes::lineShape {

struct ShapeType {
    MString name;
    MTypeId id;
    MString classification;
};

extern const ShapeType fixed, deformable, fixedCrossLine, deformableCrossLine;
extern const ShapeType fixedCrossLine3Axis, deformableCrossLine3Axis;
extern const MString registrant;

void* createFixedNode();
MStatus initializeFixedNode();
void* createDeformableNode();
MStatus initializeDeformableNode();
MHWRender::MPxGeometryOverride* createFixedGeometryOverride(const MObject& object);
MHWRender::MPxSubSceneOverride* createDeformableSubSceneOverride(const MObject& object);
void* createFixedCrossLineNode();
MStatus initializeFixedCrossLineNode();
void* createDeformableCrossLineNode();
MStatus initializeDeformableCrossLineNode();
MHWRender::MPxGeometryOverride* createCrossLineGeometryOverride(const MObject& object);
MHWRender::MPxSubSceneOverride* createDeformableCrossLineSubSceneOverride(const MObject& object);
void* createFixedCrossLine3AxisNode();
MStatus initializeFixedCrossLine3AxisNode();
void* createDeformableCrossLine3AxisNode();
MStatus initializeDeformableCrossLine3AxisNode();
MHWRender::MPxGeometryOverride* createCrossLine3AxisGeometryOverride(const MObject& object);
MHWRender::MPxSubSceneOverride* createDeformableCrossLine3AxisSubSceneOverride(const MObject& object);
void cleanupDrawResources();

}
