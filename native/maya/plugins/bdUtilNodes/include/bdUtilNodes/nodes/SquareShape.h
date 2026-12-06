#pragma once

#include <maya/MObject.h>
#include <maya/MStatus.h>
#include <maya/MString.h>
#include <maya/MTypeId.h>

namespace MHWRender {
class MPxGeometryOverride;
class MPxSubSceneOverride;
}

namespace bdUtilNodes::squareShape {

struct ShapeType {
    MString name;
    MTypeId id;
    MString classification;
};

extern const ShapeType fixed, deformable, simple, deformableSimple;
extern const MString registrant;

void* createNode();
MStatus initializeNode();
void* createFixedNode();
MStatus initializeFixedNode();
void* createDeformableNode();
MStatus initializeDeformableNode();
MHWRender::MPxGeometryOverride* createGeometryOverride(const MObject& object);
MHWRender::MPxGeometryOverride* createFixedGeometryOverride(const MObject& object);
MHWRender::MPxSubSceneOverride* createSubSceneOverride(const MObject& object);
MHWRender::MPxSubSceneOverride* createDeformableSubSceneOverride(const MObject& object);
void cleanupDrawResources();

}
