#pragma once

#include <atomic>
#include <cstdint>
#include <memory>
#include <optional>
#include <vector>
#include <maya/MBoundingBox.h>
#include <maya/MColor.h>
#include <maya/MDagPath.h>
#include <maya/MMatrix.h>
#include <maya/MPoint.h>
#include <maya/MPxLocatorNode.h>
#include <maya/MTime.h>

namespace MHWRender {
class MRenderItem;
class MPxDrawOverride;
class MPxGeometryOverride;
class MPxSubSceneOverride;
}

namespace bdUtilNodes::filledCube {

inline constexpr unsigned int triangles[] = {
    1, 2, 6, 1, 6, 5, 4, 7, 3, 4, 3, 0,
    3, 7, 6, 3, 6, 2, 4, 0, 1, 4, 1, 5,
    4, 5, 6, 4, 6, 7, 1, 0, 3, 1, 3, 2,
};

struct DisplayState {
    MColor color;
    bool visible;
    bool selectable;
    bool hideOnPlayback;
};

struct MatrixSample {
    MMatrix matrix;
    std::uint64_t revision = 0;
    std::optional<MTime> time;
};

class MatrixNode;
class ShapeNodeState;

struct ShapeGeometry {
    std::vector<MPoint> vertices;
    std::vector<unsigned int> triangles;
    std::vector<unsigned int> lines;
    MBoundingBox box;
};

struct ShapeSample {
    std::uint64_t revision = 0;
    std::shared_ptr<const ShapeGeometry> geometry;
};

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
bool usesWireEdges();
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
DisplayState displayState(const MDagPath&, bool highlighting);
void configureItem(MHWRender::MRenderItem&, bool edges);
bool setItemShader(MHWRender::MRenderItem&, const MColor&, bool edges, bool mirrored,
    const MColor* dormantColor = nullptr);

MHWRender::MPxGeometryOverride* createGeometryOverride(const MObject&);
MHWRender::MPxSubSceneOverride* createSubSceneOverride(const MObject&);
MHWRender::MPxDrawOverride* createDrawOverride(const MObject&);
void cleanupShaders();
bool drawStatesReadyForUnload();
void cleanupSubSceneResources();
}
