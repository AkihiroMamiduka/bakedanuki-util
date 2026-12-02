#include "bdUtilNodes/nodes/BdShpLCubeNode.h"
#include "bdUtilNodes/nodes/FixedCubeShape.h"
#include "bdUtilNodes/nodes/LocatorChannelBox.h"

#include <cstring>

#include <maya/MCacheSchema.h>
#include <maya/MFnMatrixData.h>
#include <maya/MFnTypedAttribute.h>
#include <maya/MNodeCacheSetupInfo.h>
#include <maya/MPlug.h>
#include <maya/MViewport2Renderer.h>

#ifdef BD_CUBE_PROFILE
#include "CubeDiagnostics.h"
#endif

#ifdef BD_CUBE_RESEARCH_FIN
const MString BdShpLCubeNode::typeName("bdShpL_CubeWithFin");
const MTypeId BdShpLCubeNode::typeId(0x00142724);
const MString BdShpLCubeNode::drawClassification("drawdb/geometry/bdShpL_CubeWithFin");
const MString BdShpLCubeNode::drawRegistrantId("bdShpLCubeWithFinGeometryOverride");
#elif defined(BD_CUBE_RESEARCH_LEGACY_NAMES)
const MString BdShpLCubeNode::typeName("bdShpL_Cube");
const MTypeId BdShpLCubeNode::typeId(0x00142720);
const MString BdShpLCubeNode::drawClassification("drawdb/geometry/bdShpL_Cube");
const MString BdShpLCubeNode::drawRegistrantId("bdShpLCubeGeometryOverride");
#else
const MString BdShpLCubeNode::typeName("bdCtrlShpL_Cube");
const MTypeId BdShpLCubeNode::typeId(0x00142720);
const MString BdShpLCubeNode::drawClassification("drawdb/geometry/bdCtrlShpL_Cube");
const MString BdShpLCubeNode::drawRegistrantId("bdCtrlShpLCubeGeometryOverride");
#endif

bdUtilNodes::fixedCube::ShapeAttributes BdShpLCubeNode::shapeAttributes_;
#ifdef BD_CUBE_RESEARCH_SHAPE_MATRIX
MObject BdShpLCubeNode::shapeTransformMatrix;
#endif

BdShpLCubeNode::BdShpLCubeNode() : BdShpLCubeNode(shapeAttributes_) {}

BdShpLCubeNode::BdShpLCubeNode(const bdUtilNodes::fixedCube::ShapeAttributes& attributes)
    : attributes_(attributes) {
#ifdef BD_CUBE_RESEARCH_FIN
    geometry_ = bdUtilNodes::fixedCube::initialGeometry();
#else
    std::memcpy(geometry_.vertices, bdUtilNodes::fixedCube::vertices, sizeof(geometry_.vertices));
    geometry_.bounds = bdUtilNodes::fixedCube::bounds();
#endif
    geometry_.revision = geometryRevision_.load(std::memory_order_relaxed);
}

void* BdShpLCubeNode::creator() {
    return new BdShpLCubeNode;
}

void BdShpLCubeNode::postConstructor() {
    MPxLocatorNode::postConstructor();
    bdUtilNodes::hideLocatorPositionAndScale(thisMObject());
    attributes_.lockSeparators(thisMObject());
}

void BdShpLCubeNode::copyInternalData(MPxNode* source) {
    MPxLocatorNode::copyInternalData(source);
    // 複製された入力は、初期状態の形状キャッシュへ読み直す。
    geometryRevision_.fetch_add(1, std::memory_order_release);
    if (!attributes_.drawOnTop.isNull()) drawSettingsRevision_.fetch_add(1, std::memory_order_release);
#ifdef BD_CUBE_RESEARCH_SHAPE_MATRIX
    // 複製時は Maya が入力値をコピーするため、行列を参照する状態だけ引き継ぐ。
    const auto* cube = static_cast<const BdShpLCubeNode*>(source);
    if (cube && (cube->geometryRevision() & kAnimationUsed)) {
        geometryRevision_.fetch_or(kAnimationUsed, std::memory_order_release);
    }
#endif
}

MStatus BdShpLCubeNode::initialize() {
    MStatus status = shapeAttributes_.initialize();
#ifndef BD_CUBE_RESEARCH_SHAPE_MATRIX
    return status;
#else
    if (!status) return status;
    MFnMatrixData matrixData;
    const auto identity = matrixData.create(MMatrix::identity, &status);
    if (!status) return status;
    MFnTypedAttribute matrixAttribute;
    shapeTransformMatrix = matrixAttribute.create(
        "shapeTransformMatrix", "stm", MFnData::kMatrix, identity, &status);
    if (!status) return status;
    status = matrixAttribute.setKeyable(false);
    if (!status) return status;
    status = matrixAttribute.setChannelBox(false);
    if (!status) return status;
    status = matrixAttribute.setInternal(true);
    if (!status) return status;
    status = matrixAttribute.setAffectsAppearance(true);
    if (!status) return status;
    status = matrixAttribute.setAffectsWorldSpace(true);
    if (!status) return status;
    return addAttribute(shapeTransformMatrix);
#endif
}

bool BdShpLCubeNode::setInternalValue(const MPlug& plug, const MDataHandle& data) {
    const auto attribute = plug.attribute();
    if (const auto input = drawInput(attribute)) {
        // 接続入力は描画ごとに読む。評価中の入力取得から次の描画更新を要求しない。
        if (!(connectedDrawInputs_.load(std::memory_order_relaxed) & input)) dirtyDrawSettings();
        return false;
    }
#ifdef BD_CUBE_RESEARCH_SHAPE_MATRIX
    if (attribute == shapeTransformMatrix) {
        geometryRevision_.fetch_or(kAnimationUsed, std::memory_order_release);
        dirtyGeometry();
        return false;
    }
#endif
    if (attributes_.contains(attribute)) {
        dirtyGeometry();
        // 値の保存は通常のdatablockへ委譲し、編集通知だけを保持する。
        return false;
    }
    return MPxLocatorNode::setInternalValue(plug, data);
}

MStatus BdShpLCubeNode::legalConnection(
    const MPlug& plug, const MPlug& otherPlug, bool asSrc, bool& isLegal
) const {
    if (!asSrc && attributes_.contains(plug.attribute())) {
        isLegal = false;
        return MS::kSuccess;
    }
    return MPxLocatorNode::legalConnection(plug, otherPlug, asSrc, isLegal);
}

void BdShpLCubeNode::dirtyGeometry() {
    geometryRevision_.fetch_add(1, std::memory_order_release);
#ifdef BD_CUBE_DRAW_OVERRIDE
    MHWRender::MRenderer::setGeometryDrawDirty(thisMObject(), true);
#elif defined(BD_CUBE_RESEARCH_LEGACY_NAMES)
    MHWRender::MRenderer::setGeometryDrawDirty(thisMObject(), false);
#else
    // 標準版では、Wide の開口や Part の接合で辺の接続も変わり得る。
    MHWRender::MRenderer::setGeometryDrawDirty(thisMObject(), !attributes_.simple);
#endif
}

#ifdef BD_CUBE_RESEARCH_SHAPE_MATRIX
void BdShpLCubeNode::setAnimationConnection(bool connected) {
    if (connected) {
        geometryRevision_.fetch_or(kAnimationUsed | kAnimationConnected, std::memory_order_release);
    } else {
        geometryRevision_.fetch_and(~kAnimationConnected, std::memory_order_release);
    }
    dirtyGeometry();
}
#endif

MStatus BdShpLCubeNode::connectionMade(const MPlug& plug, const MPlug& otherPlug, bool asSrc) {
#ifdef BD_CUBE_RESEARCH_SHAPE_MATRIX
    if (!asSrc && plug.attribute() == shapeTransformMatrix) setAnimationConnection(true);
#endif
    if (!asSrc) setDrawConnection(plug.attribute(), true);
    return MPxLocatorNode::connectionMade(plug, otherPlug, asSrc);
}

MStatus BdShpLCubeNode::connectionBroken(const MPlug& plug, const MPlug& otherPlug, bool asSrc) {
#ifdef BD_CUBE_RESEARCH_SHAPE_MATRIX
    if (!asSrc && plug.attribute() == shapeTransformMatrix) setAnimationConnection(false);
#endif
    if (!asSrc) setDrawConnection(plug.attribute(), false);
    return MPxLocatorNode::connectionBroken(plug, otherPlug, asSrc);
}

unsigned BdShpLCubeNode::drawInput(const MObject& attribute) const {
    if (attribute == attributes_.drawOnTop) return kDrawOnTopInput;
    if (attribute == attributes_.lineWidth) return kLineWidthInput;
    if (attribute == attributes_.transparency) return kTransparencyInput;
    return 0;
}

void BdShpLCubeNode::setDrawConnection(const MObject& attribute, bool connected) {
    const auto input = drawInput(attribute);
    if (!input) return;
    if (connected) connectedDrawInputs_.fetch_or(input, std::memory_order_release);
    else connectedDrawInputs_.fetch_and(~input, std::memory_order_release);
    dirtyDrawSettings();
}

void BdShpLCubeNode::dirtyDrawSettings() {
    drawSettingsRevision_.fetch_add(1, std::memory_order_release);
    MHWRender::MRenderer::setGeometryDrawDirty(thisMObject(), false);
}

bool BdShpLCubeNode::needsDrawSettingsUpdate(std::uint64_t revision) const {
    return drawSettingsRevision_.load(std::memory_order_acquire) != revision ||
        connectedDrawInputs_.load(std::memory_order_acquire) != 0;
}

void BdShpLCubeNode::readDrawSettings(bdUtilNodes::fixedCube::DrawSettings& settings,
                                     std::uint64_t& revision) const {
    const auto current = drawSettingsRevision_.load(std::memory_order_acquire);
    const auto inputs = revision != current ? kDrawOnTopInput | kLineWidthInput | kTransparencyInput
                                           : connectedDrawInputs_.load(std::memory_order_acquire);
    if (!inputs) return;
    MStatus status;
    if (inputs & kDrawOnTopInput) {
        const bool enabled = MPlug(thisMObject(), attributes_.drawOnTop).asBool(&status);
        if (!status) return;
        settings.drawOnTop = enabled;
    }
    if (inputs & kLineWidthInput) {
        const float width = MPlug(thisMObject(), attributes_.lineWidth).asFloat(&status);
        if (!status) return;
        settings.lineWidth = bdUtilNodes::fixedCube::validLineWidth(width);
    }
    if (inputs & kTransparencyInput) {
        const float transparency = MPlug(thisMObject(), attributes_.transparency).asFloat(&status);
        if (!status) return;
        settings.transparency = bdUtilNodes::fixedCube::validTransparency(transparency);
    }
    revision = current;
}

std::uint64_t BdShpLCubeNode::geometryRevision() const {
    return geometryRevision_.load(std::memory_order_acquire);
}

BdShpLCubeNode::Geometry BdShpLCubeNode::geometry() const {
#ifdef BD_CUBE_PROFILE
    cubeResearch::profiling::Scope scope(cubeResearch::profiling::Method::baseGeometryAccess);
#endif
#ifndef BD_CUBE_RESEARCH_SHAPE_MATRIX
    const std::lock_guard<std::mutex> lock(geometryMutex_);
    const auto revision = geometryRevision();
#else
    std::unique_lock<std::mutex> lock(geometryMutex_);
    const auto revisionWithFlags = geometryRevision();
    // 接続中は前回描画と同じリビジョンにせず、キャッシュ復元時も入力行列を読む。
    const auto revision = revisionWithFlags & ~kAnimationConnected;
    if (revisionWithFlags & kAnimationUsed) {
        if (!(revisionWithFlags & kAnimationConnected) && animation_ && geometry_.revision == revision) {
            return animation_->useTransformed ? animation_->transformed : geometry_;
        }
        lock.unlock();
        return geometryWithAnimationMatrix(revision);
    }
#endif
    if (geometry_.revision != revision) updateBaseGeometry(revision);
    return geometry_;
}

bool BdShpLCubeNode::updateBaseGeometry(std::uint64_t revision) const {
#ifdef BD_CUBE_PROFILE
    cubeResearch::profiling::Scope scope(cubeResearch::profiling::Method::baseGeometryRebuild);
#endif
    MPoint positions[bdUtilNodes::fixedCube::vertexCount];
    MPoint finPositions[bdUtilNodes::fixedCube::finVertexCount];
    bool guideLine, fin, preciseBodyBounds;
    std::optional<bdUtilNodes::fixedCube::OffsetLineGeometry> offsetLine;
    bdUtilNodes::fixedCube::IndexedLines indexedLines;
    if (!attributes_.readPositions(thisMObject(), positions, guideLine, finPositions, fin,
        &preciseBodyBounds, &offsetLine, &indexedLines)) {
        return false;
    }
#ifdef BD_CUBE_RESEARCH_SHAPE_MATRIX
    if (animation_) {
        for (unsigned int i = 0; i < bdUtilNodes::fixedCube::vertexCount; ++i) animation_->basePositions[i] = positions[i];
    }
#endif
    geometry_ = bdUtilNodes::fixedCube::geometryFromPositions(
        positions, revision, guideLine, fin ? finPositions : nullptr, preciseBodyBounds,
        offsetLine ? &*offsetLine : nullptr, std::move(indexedLines));
    return true;
}

#ifdef BD_CUBE_RESEARCH_SHAPE_MATRIX
BdShpLCubeNode::Geometry BdShpLCubeNode::geometryWithAnimationMatrix(std::uint64_t revision) const {
    MMatrix animationMatrix = MMatrix::identity;
    {
#ifdef BD_CUBE_PROFILE
        cubeResearch::profiling::Scope scope(cubeResearch::profiling::Method::matrixRead);
#endif
        MStatus status;
        const auto data = MPlug(thisMObject(), shapeTransformMatrix).asMObject(&status);
        if (status) {
            MFnMatrixData matrixData(data, &status);
            if (status) animationMatrix = matrixData.matrix();
        }
    }
    const std::lock_guard<std::mutex> lock(geometryMutex_);
    const bool needsBase = !animation_ || geometry_.revision != revision;
    if (!animation_) animation_ = std::make_unique<AnimationGeometry>();
    if (needsBase && !updateBaseGeometry(revision)) return geometry_;

    if (animationMatrix == MMatrix::identity) {
        animation_->useTransformed = false;
        return geometry_;
    }
    if (animation_->transformed.revision != revision || animation_->matrix != animationMatrix) {
#ifdef BD_CUBE_PROFILE
        cubeResearch::profiling::Scope scope(cubeResearch::profiling::Method::geometryRebuild);
#endif
        MPoint positions[bdUtilNodes::fixedCube::vertexCount];
        for (unsigned int i = 0; i < bdUtilNodes::fixedCube::vertexCount; ++i) {
            positions[i] = animation_->basePositions[i] * animationMatrix;
        }
        MPoint finPositions[bdUtilNodes::fixedCube::finVertexCount];
        const auto* fin = geometry_.fin();
        if (fin) {
            for (unsigned int i = 0; i < bdUtilNodes::fixedCube::finVertexCount; ++i) {
                finPositions[i] = fin->positions[i] * animationMatrix;
            }
        }
        std::optional<bdUtilNodes::fixedCube::OffsetLineGeometry> offsetLine;
        if (const auto* offset = geometry_.offsetLine()) {
            offsetLine = bdUtilNodes::fixedCube::OffsetLineGeometry{
                offset->start * animationMatrix, offset->end * animationMatrix};
        }
        animation_->transformed = bdUtilNodes::fixedCube::geometryFromPositions(
            positions, revision, geometry_.guideLine, fin ? finPositions : nullptr, false,
            offsetLine ? &*offsetLine : nullptr, {});
        animation_->matrix = animationMatrix;
    }
    animation_->useTransformed = true;
    return animation_->transformed;
}
#endif

#if defined(BD_CUBE_RESEARCH_SHAPE_MATRIX) && (defined(BD_CUBE_DRAW_OVERRIDE) || defined(BD_CUBE_SUBSCENE_MATRIX))
BdShpLCubeNode::Geometry BdShpLCubeNode::baseDrawGeometry() const {
    std::unique_lock<std::mutex> lock(geometryMutex_);
    auto revision = geometryRevision();
    if (geometry_.revision != (revision & ~kAnimationConnected)) {
        // 静的編集後は本体の変形済み境界も先に更新する。
        lock.unlock();
        geometry();
        lock.lock();
        revision = geometryRevision();
    }
    auto result = geometry_;
    if (result.revision == (revision & ~kAnimationConnected)) result.revision = revision;
    return result;
}

MMatrix BdShpLCubeNode::shapeDrawMatrix() const {
    if (!(geometryRevision() & kAnimationUsed)) return MMatrix::identity;
    MStatus status;
    const auto data = MPlug(thisMObject(), shapeTransformMatrix).asMObject(&status);
    if (!status) return MMatrix::identity;
    MFnMatrixData matrixData(data, &status);
    if (!status) return MMatrix::identity;
    auto shapeMatrix = matrixData.matrix();
    // 本体は各頂点の変換結果の xyz を採用する。射影成分は DAG の親行列に渡さない。
    shapeMatrix[0][3] = shapeMatrix[1][3] = shapeMatrix[2][3] = 0.0;
    shapeMatrix[3][3] = 1.0;
    return shapeMatrix;
}
#endif

bool BdShpLCubeNode::isBounded() const {
    return true;
}

void BdShpLCubeNode::getCacheSetup(
    const MEvaluationNode& evalNode,
    MNodeCacheDisablingInfo& disablingInfo,
    MNodeCacheSetupInfo& cacheSetupInfo,
    MObjectArray& monitoredAttributes
) const {
    MPxLocatorNode::getCacheSetup(evalNode, disablingInfo, cacheSetupInfo, monitoredAttributes);
    // Cached Playbackで親の姿勢を復元するときも、このlocatorを描画更新の対象にする。
    cacheSetupInfo.setPreference(MNodeCacheSetupInfo::kWantToCacheByDefault, true);
}

void BdShpLCubeNode::configCache(const MEvaluationNode& evalNode, MCacheSchema& schema) const {
    MPxLocatorNode::configCache(evalNode, schema);
    const auto inputs = connectedDrawInputs_.load(std::memory_order_acquire);
    if (inputs & kDrawOnTopInput) {
        const auto status = schema.add(attributes_.drawOnTop);
        if (!status) status.perror("Could not cache shapeDrawOnTop");
    }
    if (inputs & kLineWidthInput) {
        const auto status = schema.add(attributes_.lineWidth);
        if (!status) status.perror("Could not cache shapeDrawLineWidth");
    }
    if (inputs & kTransparencyInput) {
        const auto status = schema.add(attributes_.transparency);
        if (!status) status.perror("Could not cache shapeTransparency");
    }
#ifdef BD_CUBE_RESEARCH_SHAPE_MATRIX
    // 描画更新から読む入力行列を、接続がある場合はフレームごとに復元する。
    if (geometryRevision() & kAnimationConnected) {
        const auto status = schema.add(shapeTransformMatrix);
        if (!status) status.perror("Could not cache bdShpL_Cube.shapeTransformMatrix");
    }
#endif
}

MBoundingBox BdShpLCubeNode::boundingBox() const {
#ifdef BD_CUBE_PROFILE
    cubeResearch::profiling::Scope scope(cubeResearch::profiling::Method::bounds);
#endif
    return bdUtilNodes::fixedCube::transformedBounds(geometry(), MMatrix::identity);
}

bool BdShpLCubeNode::excludeAsLocator() const {
    return false;
}

#ifdef BD_CUBE_NODE_PARALLEL
MPxNode::SchedulingType BdShpLCubeNode::schedulingType() const {
    return MPxNode::kParallel;
}
#endif

#ifndef BD_CUBE_RESEARCH_LEGACY_NAMES
const MString BdCtrlShpLSimpleCubeNode::typeName("bdCtrlShpL_SimpleCube");
const MTypeId BdCtrlShpLSimpleCubeNode::typeId(0x00142726);
const MString BdCtrlShpLSimpleCubeNode::drawClassification("drawdb/geometry/bdCtrlShpL_SimpleCube");
const MString BdCtrlShpLSimpleCubeNode::drawRegistrantId("bdCtrlShpLSimpleCubeGeometryOverride");
bdUtilNodes::fixedCube::ShapeAttributes BdCtrlShpLSimpleCubeNode::shapeAttributes_;

BdCtrlShpLSimpleCubeNode::BdCtrlShpLSimpleCubeNode() : BdShpLCubeNode(shapeAttributes_) {}

void* BdCtrlShpLSimpleCubeNode::creator() {
    return new BdCtrlShpLSimpleCubeNode;
}

MStatus BdCtrlShpLSimpleCubeNode::initialize() {
    return shapeAttributes_.initializeSimple();
}
#endif
