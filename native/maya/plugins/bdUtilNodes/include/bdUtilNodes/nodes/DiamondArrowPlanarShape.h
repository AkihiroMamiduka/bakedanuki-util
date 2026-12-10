#pragma once

#include "bdUtilNodes/nodes/SquareShape.h"

namespace bdUtilNodes::diamondArrowPlanarShape {

extern const squareShape::ShapeType fixed, deformable;
extern const MString registrant;

void* createFixedNode();
MStatus initializeFixedNode();
void* createDeformableNode();
MStatus initializeDeformableNode();
MHWRender::MPxGeometryOverride* createFixedGeometryOverride(const MObject& object);
MHWRender::MPxSubSceneOverride* createDeformableSubSceneOverride(const MObject& object);
void cleanupDrawResources();

}
