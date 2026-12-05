#pragma once

#include "bdUtilNodes/draw/FilledCubeDraw.h"

#include <atomic>
#include <cstdint>
#include <optional>
#include <maya/MMatrix.h>
#include <maya/MPxLocatorNode.h>
#include <maya/MTime.h>

namespace MHWRender {
class MPxDrawOverride;
class MPxGeometryOverride;
class MPxSubSceneOverride;
}

namespace bdUtilNodes::filledCube {

struct MatrixSample {
    MMatrix matrix;
    std::uint64_t revision = 0;
    std::optional<MTime> time;
};

class MatrixNode;
class ShapeNodeState;

struct DrawSettings {
    bool drawOnTop = false;
    float transparency = 0.0f;
};

struct DrawSettingsSample {
    DrawSettings settings;
    std::uint64_t stamp = 0;
};

class Node : public MPxLocatorNode {
public:
    static const MString fixedName, deformableName, registrant;
    static const MTypeId fixedId, deformableId;
    static const MString simpleName, deformableSimpleName, simpleRegistrant;
    static const MTypeId simpleId, deformableSimpleId;
    static void* creator();
    static void* createDeformable();
    static void* createSimple();
    static void* createDeformableSimple();
    static MStatus initializeFixed();
    static MStatus initializeDeformable();
    static MStatus initializeSimple();
    static MStatus initializeDeformableSimple();
    void postConstructor() override;
    bool isBounded() const override { return true; }
    bool excludeAsLocator() const override { return false; }
    MBoundingBox boundingBox() const override;
    virtual const ShapeNodeState* shapeState() const { return nullptr; }
    void getCacheSetup(const MEvaluationNode&, MNodeCacheDisablingInfo&,
        MNodeCacheSetupInfo&, MObjectArray&) const override;
protected:
    MMatrix boundsMatrix() const { return MMatrix::identity; }
};

#ifdef BD_FILLED_CUBE_RESEARCH
enum class Backend { geometry, subScene, draw };
Backend backend();
#endif
const MString& classification(bool deformable);
const MString& simpleClassification(bool deformable);
bool hasDeformMatrix(const MObject&);
const std::atomic<std::uint64_t>* matrixRevision(const MObject&);
MMatrix localMatrix(const MObject&);
const MatrixNode* matrixNode(const MObject&);
MMatrix localMatrix(const MatrixNode&, MatrixSample&);
bool isCurrent(const MatrixNode&, const MatrixSample&);
const ShapeNodeState* shapeNode(const MObject&);
std::uint64_t shapeRevision(const ShapeNodeState&);
bool readGeometry(const ShapeNodeState&, ShapeSample&);
bool needsDrawSettingsUpdate(const ShapeNodeState&, std::uint64_t appliedStamp);
bool drawSettingsStampIsCurrent(const ShapeNodeState&, std::uint64_t sampledStamp);
bool readDrawSettings(const ShapeNodeState&, DrawSettingsSample&);
MBoundingBox bounds(const MMatrix&);

MHWRender::MPxGeometryOverride* createGeometryOverride(const MObject&);
MHWRender::MPxSubSceneOverride* createSubSceneOverride(const MObject&);
MHWRender::MPxDrawOverride* createDrawOverride(const MObject&);
}
