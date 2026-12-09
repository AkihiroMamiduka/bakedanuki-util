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
extern const ShapeType fixedCrossLine3Axis, deformableCrossLine3Axis;
extern const ShapeType fixedSphere, deformableSphere;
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
void* createFixedCrossLine3AxisNode();
MStatus initializeFixedCrossLine3AxisNode();
void* createDeformableCrossLine3AxisNode();
MStatus initializeDeformableCrossLine3AxisNode();
MHWRender::MPxGeometryOverride* createFixedCrossLine3AxisGeometryOverride(const MObject& object);
MHWRender::MPxSubSceneOverride* createDeformableCrossLine3AxisSubSceneOverride(const MObject& object);
void* createFixedSphereNode();
MStatus initializeFixedSphereNode();
void* createDeformableSphereNode();
MStatus initializeDeformableSphereNode();
MHWRender::MPxGeometryOverride* createFixedSphereGeometryOverride(const MObject& object);
MHWRender::MPxSubSceneOverride* createDeformableSphereSubSceneOverride(const MObject& object);
void cleanupDrawResources();

}
