#pragma once

#include <maya/MObject.h>
#include <maya/MStatus.h>
#include <maya/MString.h>
#include <maya/MTypeId.h>

namespace MHWRender {
class MPxGeometryOverride;
class MPxSubSceneOverride;
}

namespace bdUtilNodes::colorCube {

struct ShapeType {
    MString name;
    MTypeId id;
    MString classification;
};

extern const ShapeType fixed, deformable;
extern const ShapeType fixedCorner, deformableCorner;
extern const MString registrant;

void* createFixedNode();
MStatus initializeFixedNode();
void* createDeformableNode();
MStatus initializeDeformableNode();
MHWRender::MPxGeometryOverride* createFixedGeometryOverride(const MObject& object);
MHWRender::MPxSubSceneOverride* createDeformableSubSceneOverride(const MObject& object);
void* createFixedCornerNode();
MStatus initializeFixedCornerNode();
void* createDeformableCornerNode();
MStatus initializeDeformableCornerNode();
MHWRender::MPxGeometryOverride* createFixedCornerGeometryOverride(const MObject& object);
MHWRender::MPxSubSceneOverride* createDeformableCornerSubSceneOverride(const MObject& object);
void cleanupDrawResources();

}
