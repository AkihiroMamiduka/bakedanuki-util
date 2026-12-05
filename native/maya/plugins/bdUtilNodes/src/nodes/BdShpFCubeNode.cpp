#include "bdUtilNodes/nodes/BdShpFCubeNode.h"
#include "bdUtilNodes/draw/FixedCubeGeometry.h"
#include "bdUtilNodes/nodes/LocatorChannelBox.h"

#include <maya/MCacheSchema.h>
#include <maya/MFnDependencyNode.h>
#include <maya/MFnMatrixAttribute.h>
#include <maya/MFnMatrixData.h>
#include <maya/MNodeCacheSetupInfo.h>
#include <maya/MPlug.h>

#ifdef BD_FILLED_CUBE_RESEARCH
#include <cstdlib>
#include <cstring>
#include <maya/MEvaluationNode.h>
#include <maya/MViewport2Renderer.h>
#endif

namespace bdUtilNodes::filledCube {
const MString Node::fixedName("bdCtrlShpF_Cube");
const MString Node::deformableName("bdCtrlShpF_DeformableCube");
const MString Node::registrant("bdCtrlShpFCubeOverride");
const MTypeId Node::fixedId(0x00142726);
const MTypeId Node::deformableId(0x00142727);
MObject Node::deformMatrix;

#ifdef BD_FILLED_CUBE_RESEARCH
static bool researchSetting(const char* variable, const char* value) {
    char setting[32]{};
    std::size_t size = 0;
    return getenv_s(&size, setting, sizeof(setting), variable) == 0 && size > 0 &&
        std::strcmp(setting, value) == 0;
}

Backend backend() {
    if (researchSetting("BD_FILLED_CUBE_BACKEND", "Draw")) return Backend::draw;
    if (researchSetting("BD_FILLED_CUBE_BACKEND", "Geometry")) return Backend::geometry;
    return Backend::subScene;
}
#endif

const MString& classification(bool deformable) {
#ifdef BD_FILLED_CUBE_RESEARCH
    static const MString prefix(backend() == Backend::subScene ? "drawdb/subscene/" : "drawdb/geometry/");
    static const MString fixed = prefix + Node::fixedName;
    static const MString deformed = prefix + Node::deformableName;
#else
    static const MString fixed = MString("drawdb/geometry/") + Node::fixedName;
    static const MString deformed = MString("drawdb/subscene/") + Node::deformableName;
#endif
    return deformable ? deformed : fixed;
}

bool usesWireEdges() {
#ifdef BD_FILLED_CUBE_RESEARCH
    static const bool enabled = researchSetting("BD_FILLED_CUBE_WIRE_EDGES", "1");
    return enabled;
#else
    return false;
#endif
}

void* Node::creator() { return new Node; }

#ifdef BD_FILLED_CUBE_RESEARCH
namespace {
class MatrixNode final : public Node {
public:
    std::atomic<std::uint64_t> revision{1};
    bool connected() const { return connected_.load(std::memory_order_acquire); }

    void copyInternalData(MPxNode* source) override {
        Node::copyInternalData(source);
        revision.fetch_add(1, std::memory_order_release);
    }
    MStatus setDependentsDirty(const MPlug& plug, MPlugArray& affected) override {
        if (plug.attribute() == deformMatrix) revision.fetch_add(1, std::memory_order_release);
        return Node::setDependentsDirty(plug, affected);
    }
    MStatus postEvaluation(const MDGContext& context, const MEvaluationNode& evaluation,
        PostEvaluationType type) override {
        if (connected() && context.isNormal()) {
            MStatus status;
            if (evaluation.dirtyPlugExists(deformMatrix, &status) || !status || type == kLeaveDirty)
                revision.fetch_add(1, std::memory_order_release);
        }
        return Node::postEvaluation(context, evaluation, type);
    }
    bool setInternalValue(const MPlug& plug, const MDataHandle& data) override {
        if (plug.attribute() != deformMatrix) return Node::setInternalValue(plug, data);
        revision.fetch_add(1, std::memory_order_release);
        // 接続値の読み取り自体が次の描画要求を生まないようにする。
        if (!connected()) MHWRender::MRenderer::setGeometryDrawDirty(thisMObject(), false);
        return false;
    }
    MStatus connectionMade(const MPlug& plug, const MPlug& other, bool asSrc) override {
        if (!asSrc && plug.attribute() == deformMatrix) setConnection(true);
        return Node::connectionMade(plug, other, asSrc);
    }
    MStatus connectionBroken(const MPlug& plug, const MPlug& other, bool asSrc) override {
        if (!asSrc && plug.attribute() == deformMatrix) setConnection(false);
        return Node::connectionBroken(plug, other, asSrc);
    }
private:
    void setConnection(bool connected) {
        connected_.store(connected, std::memory_order_release);
        revision.fetch_add(1, std::memory_order_release);
        MHWRender::MRenderer::setGeometryDrawDirty(thisMObject(), false);
    }
    std::atomic<bool> connected_{false};
};
}
#endif

void* Node::createDeformable() {
#ifdef BD_FILLED_CUBE_RESEARCH
    if (!deformMatrix.isNull()) return new MatrixNode;
#endif
    return creator();
}

const std::atomic<std::uint64_t>* matrixRevision(const MObject& object) {
#ifdef BD_FILLED_CUBE_RESEARCH
    if (hasDeformMatrix(object)) {
        const auto* node = dynamic_cast<const MatrixNode*>(MFnDependencyNode(object).userNode());
        if (node) return &node->revision;
    }
#endif
    return nullptr;
}

MStatus Node::initializeFixed() { return MS::kSuccess; }
MStatus Node::initializeDeformable() {
#ifdef BD_FILLED_CUBE_RESEARCH
    if (researchSetting("BD_FILLED_CUBE_MATRIX", "1")) {
        MStatus status;
        MFnMatrixAttribute fn;
        deformMatrix = fn.create("deformMatrix", "dm", MFnMatrixAttribute::kDouble, &status);
        if (!status) return status;
        if (!(status = fn.setInternal(true))) return status;
        if (!(status = fn.setAffectsAppearance(true))) return status;
        if (!(status = fn.setAffectsWorldSpace(true))) return status;
        return addAttribute(deformMatrix);
    }
#endif
    deformMatrix = MObject::kNullObj;
    return MS::kSuccess;
}

void Node::postConstructor() {
    MPxLocatorNode::postConstructor();
    hideLocatorPositionAndScale(thisMObject());
}

bool hasDeformMatrix(const MObject& object) {
    return !Node::deformMatrix.isNull() && MFnDependencyNode(object).typeId() == Node::deformableId;
}

MMatrix localMatrix(const MObject& object) {
    if (!hasDeformMatrix(object)) return MMatrix::identity;
    MStatus status;
    const auto value = MPlug(object, Node::deformMatrix).asMObject(&status);
    if (!status || value.isNull()) return MMatrix::identity;
    const MFnMatrixData data(value, &status);
    if (!status) return MMatrix::identity;
    auto matrix = data.matrix();
    matrix[0][3] = matrix[1][3] = matrix[2][3] = 0.0;
    matrix[3][3] = 1.0;
    return matrix;
}

MBoundingBox bounds(const MMatrix& local) {
    auto box = fixedCube::bounds();
    box.transformUsing(local);
    return box;
}

MBoundingBox Node::boundingBox() const {
    return hasDeformMatrix(thisMObject()) ? bounds(localMatrix(thisMObject())) : fixedCube::bounds();
}

void Node::getCacheSetup(const MEvaluationNode& evaluation, MNodeCacheDisablingInfo& disabling,
    MNodeCacheSetupInfo& setup, MObjectArray& monitored) const {
    MPxLocatorNode::getCacheSetup(evaluation, disabling, setup, monitored);
    setup.setPreference(MNodeCacheSetupInfo::kWantToCacheByDefault, true);
}

void Node::configCache(const MEvaluationNode& evaluation, MCacheSchema& schema) const {
    MPxLocatorNode::configCache(evaluation, schema);
    if (hasDeformMatrix(thisMObject()) && MPlug(thisMObject(), deformMatrix).isDestination()) {
        const auto status = schema.add(deformMatrix);
        if (!status) status.perror("Could not cache deformMatrix");
    }
}
}
