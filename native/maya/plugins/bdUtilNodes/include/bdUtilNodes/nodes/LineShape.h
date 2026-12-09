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
void cleanupDrawResources();

}
