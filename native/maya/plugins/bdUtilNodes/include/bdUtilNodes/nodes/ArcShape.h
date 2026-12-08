#pragma once

#include "bdUtilNodes/nodes/SquareShape.h"

namespace bdUtilNodes::arcShape {

extern const squareShape::ShapeType fixedRadial, deformableRadial, fixedAxial, deformableAxial;
extern const MString registrant;

void* createFixedRadialNode();
MStatus initializeFixedRadialNode();
void* createDeformableRadialNode();
MStatus initializeDeformableRadialNode();
void* createFixedAxialNode();
MStatus initializeFixedAxialNode();
void* createDeformableAxialNode();
MStatus initializeDeformableAxialNode();
MHWRender::MPxGeometryOverride* createGeometryOverride(const MObject& object);
MHWRender::MPxSubSceneOverride* createRadialSubSceneOverride(const MObject& object);
MHWRender::MPxSubSceneOverride* createAxialSubSceneOverride(const MObject& object);
void cleanupDrawResources();

}
