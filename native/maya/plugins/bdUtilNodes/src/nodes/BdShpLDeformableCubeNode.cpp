#include "bdUtilNodes/nodes/BdShpLDeformableCubeNode.h"
#include "bdUtilNodes/nodes/FixedCubeShape.h"
#include "bdUtilNodes/nodes/LocatorChannelBox.h"
#ifdef BD_CUBE_PROFILE
#include "CubeDiagnostics.h"
#endif

#include <cstring>

#include <maya/MCacheSchema.h>
#include <maya/MNodeCacheSetupInfo.h>
#include <maya/MPlug.h>
#include <maya/MViewport2Renderer.h>


#ifdef BD_CUBE_RESEARCH_FIN
const MString BdShpLDeformableCubeNode::typeName("bdShpL_DeformableCubeWithFin");
const MTypeId BdShpLDeformableCubeNode::typeId(0x00142773);
const MString BdShpLDeformableCubeNode::drawClassification("drawdb/subscene/bdShpL_DeformableCubeWithFin");
const MString BdShpLDeformableCubeNode::drawRegistrantId("bdShpLDeformableCubeWithFinSubSceneOverride");
#elif defined(BD_CUBE_RESEARCH_LEGACY_NAMES)
const MString BdShpLDeformableCubeNode::typeName("bdShpL_DeformableCube");
const MTypeId BdShpLDeformableCubeNode::typeId(0x00142771);
const MString BdShpLDeformableCubeNode::drawClassification("drawdb/subscene/bdShpL_DeformableCube");
const MString BdShpLDeformableCubeNode::drawRegistrantId("bdShpLDeformableCubeSubSceneOverride");
#else
const MString BdShpLDeformableCubeNode::typeName("bdCtrlShpL_DeformableCube");
const MTypeId BdShpLDeformableCubeNode::typeId(0x00142771);
const MString BdShpLDeformableCubeNode::drawClassification("drawdb/subscene/bdCtrlShpL_DeformableCube");
const MString BdShpLDeformableCubeNode::drawRegistrantId("bdCtrlShpLDeformableCubeSubSceneOverride");
#endif

bdUtilNodes::fixedCube::ShapeAttributes BdShpLDeformableCubeNode::attributes_;
MObject BdShpLDeformableCubeNode::matrixAttribute_;

BdShpLDeformableCubeNode::BdShpLDeformableCubeNode() {
#ifdef BD_CUBE_RESEARCH_FIN
    baseGeometry_ = bdUtilNodes::fixedCube::initialGeometry();
#else
    std::memcpy(baseGeometry_.vertices, bdUtilNodes::fixedCube::vertices, sizeof(baseGeometry_.vertices));
    baseGeometry_.bounds = bdUtilNodes::fixedCube::bounds();
#endif
    baseGeometry_.revision = geometryRevision_.load(std::memory_order_relaxed);
}

void* BdShpLDeformableCubeNode::creator() {
    return new BdShpLDeformableCubeNode;
}

MStatus BdShpLDeformableCubeNode::initialize() {
    return initializeAttributes(MObject::kNullObj);
}

MStatus BdShpLDeformableCubeNode::initializeAttributes(const MObject& drawStyle) {
    MStatus status = attributes_.initialize(true, drawStyle);
    if (!status) return status;

    status = bdUtilNodes::fixedCube::createDeformMatrixAttribute(matrixAttribute_);
    if (!status) return status;
    return addAttribute(matrixAttribute_);
}

void BdShpLDeformableCubeNode::postConstructor() {
    MPxLocatorNode::postConstructor();
    bdUtilNodes::hideLocatorPositionAndScale(thisMObject());
    attributes_.lockSeparators(thisMObject());
}

void BdShpLDeformableCubeNode::copyInternalData(MPxNode* source) {
    MPxLocatorNode::copyInternalData(source);
    // 複製先の datablock から、Maya が複製した基準形状と行列を読み直す。
    geometryRevision_.fetch_add(1, std::memory_order_release);
    matrixRevision_.fetch_add(1, std::memory_order_release);
    drawSettingsRevision_.fetch_add(1, std::memory_order_release);
}

bool BdShpLDeformableCubeNode::isBounded() const {
    return true;
}

MBoundingBox BdShpLDeformableCubeNode::boundingBox() const {
#ifdef BD_CUBE_PROFILE
    cubeResearch::profiling::Scope scope(cubeResearch::profiling::Method::bounds);
#endif
    const auto geometry = baseDrawGeometry();
    return bdUtilNodes::fixedCube::transformedBounds(geometry, shapeDrawMatrix());
}

bool BdShpLDeformableCubeNode::excludeAsLocator() const {
    return false;
}

MStatus BdShpLDeformableCubeNode::setDependentsDirty(const MPlug& plug, MPlugArray& affected) {
    if (plug.attribute() == matrixAttribute_) {
        matrixRevision_.fetch_add(1, std::memory_order_release);
    }
    return MPxLocatorNode::setDependentsDirty(plug, affected);
}

MStatus BdShpLDeformableCubeNode::postEvaluation(
    const MDGContext& context, const MEvaluationNode& evaluationNode, PostEvaluationType evalType
) {
    return bdUtilNodes::fixedCube::evaluateDeformMatrix(
        context, evaluationNode, evalType, matrixAttribute_, matrixConnected_, evaluationMatrixCache_, matrixRevision_,
        [&] { return MPxLocatorNode::postEvaluation(context, evaluationNode, evalType); },
        [&] { return forceCache(); }
    );
}

bool BdShpLDeformableCubeNode::setInternalValue(const MPlug& plug, const MDataHandle& data) {
    const auto attribute = plug.attribute();
    if (attribute == matrixAttribute_) {
        const auto revision = matrixRevision_.fetch_add(1, std::memory_order_release) + 1;
        // 描画自身のプラグ取得で呼ばれた場合は、評価側の候補として保留しない。
        if (matrixConnected_.load(std::memory_order_acquire) && !evaluationMatrixCache_.readActive()
            && MDGContext::current().isNormal()) {
            evaluationMatrixCache_.stage(data, revision, matrixRevision_);
        }
        MHWRender::MRenderer::setGeometryDrawDirty(thisMObject(), false);
        return false;
    }
    if (attributes_.contains(attribute)) {
        geometryRevision_.fetch_add(1, std::memory_order_release);
        MHWRender::MRenderer::setGeometryDrawDirty(thisMObject(), false);
        return false;
    }
    if (isDrawSetting(attribute)) {
        // 接続値は描画ごとに評価する。描画側の読み取りで新しい描画を要求しない。
        if (!plug.isDestination()) dirtyDrawSettings();
        return false;
    }
    return MPxLocatorNode::setInternalValue(plug, data);
}

MStatus BdShpLDeformableCubeNode::legalConnection(
    const MPlug& plug, const MPlug& otherPlug, bool asSrc, bool& isLegal
) const {
    if (!asSrc && attributes_.contains(plug.attribute())) {
        isLegal = false;
        return MS::kSuccess;
    }
    return MPxLocatorNode::legalConnection(plug, otherPlug, asSrc, isLegal);
}

MStatus BdShpLDeformableCubeNode::connectionMade(const MPlug& plug, const MPlug& otherPlug, bool asSrc) {
    if (!asSrc && plug.attribute() == matrixAttribute_) {
        matrixConnected_.store(true, std::memory_order_release);
        dirtyMatrix();
    } else if (!asSrc && isDrawSetting(plug.attribute())) {
        dirtyDrawSettings();
    }
    return MPxLocatorNode::connectionMade(plug, otherPlug, asSrc);
}

MStatus BdShpLDeformableCubeNode::connectionBroken(const MPlug& plug, const MPlug& otherPlug, bool asSrc) {
    if (!asSrc && plug.attribute() == matrixAttribute_) {
        matrixConnected_.store(false, std::memory_order_release);
        dirtyMatrix();
    } else if (!asSrc && isDrawSetting(plug.attribute())) {
        dirtyDrawSettings();
    }
    return MPxLocatorNode::connectionBroken(plug, otherPlug, asSrc);
}

void BdShpLDeformableCubeNode::getCacheSetup(
    const MEvaluationNode& evalNode,
    MNodeCacheDisablingInfo& disablingInfo,
    MNodeCacheSetupInfo& cacheSetupInfo,
    MObjectArray& monitoredAttributes
) const {
    MPxLocatorNode::getCacheSetup(evalNode, disablingInfo, cacheSetupInfo, monitoredAttributes);
    cacheSetupInfo.setPreference(MNodeCacheSetupInfo::kWantToCacheByDefault, true);
}

void BdShpLDeformableCubeNode::configCache(const MEvaluationNode& evalNode, MCacheSchema& schema) const {
    MPxLocatorNode::configCache(evalNode, schema);
    // 描画更新が参照する接続済みの入力を、キャッシュからフレームごとに復元する。
    if (matrixConnected_.load(std::memory_order_acquire)) {
        const auto status = schema.add(matrixAttribute_);
        if (!status) status.perror("Could not cache deformMatrix");
    }
    if (!attributes_.drawOnTop.isNull() && MPlug(thisMObject(), attributes_.drawOnTop).isDestination()) {
        const auto status = schema.add(attributes_.drawOnTop);
        if (!status) status.perror("Could not cache drawOnTop");
    }
    if (!attributes_.lineWidth.isNull() && MPlug(thisMObject(), attributes_.lineWidth).isDestination()) {
        const auto status = schema.add(attributes_.lineWidth);
        if (!status) status.perror("Could not cache drawLineWidth");
    }
    if (!attributes_.transparency.isNull() && MPlug(thisMObject(), attributes_.transparency).isDestination()) {
        const auto status = schema.add(attributes_.transparency);
        if (!status) status.perror("Could not cache transparency");
    }
}

bool BdShpLDeformableCubeNode::isDrawSetting(const MObject& attribute) const {
    return attribute == attributes_.drawOnTop || attribute == attributes_.lineWidth ||
        attribute == attributes_.transparency;
}

void BdShpLDeformableCubeNode::dirtyDrawSettings() {
    drawSettingsRevision_.fetch_add(1, std::memory_order_release);
    MHWRender::MRenderer::setGeometryDrawDirty(thisMObject(), false);
}

bool BdShpLDeformableCubeNode::readDrawSettings(
    DrawSettingsCache& cache, std::uint64_t revision, const bdUtilNodes::fixedCube::DrawSettings& applied
) const {
    constexpr unsigned onTop = 1u, widthInput = 2u, transparencyInput = 4u;
    const auto inputs = revision != cache.readRevision ? onTop | widthInput | transparencyInput : cache.liveInputs;
    // 未接続で読取済みの値は、描画への反映が成功するまで更新を要求する。
    if (!inputs) return true;
    cache.liveInputs = 0;
    if ((inputs & onTop) && !attributes_.drawOnTop.isNull()) {
        MStatus status;
        const MPlug plug(thisMObject(), attributes_.drawOnTop);
        cache.values.drawOnTop = plug.asBool(&status) && status;
        if (!status || plug.isDestination()) cache.liveInputs |= onTop;
    }
    if ((inputs & widthInput) && !attributes_.lineWidth.isNull()) {
        MStatus status;
        const MPlug plug(thisMObject(), attributes_.lineWidth);
        const float width = plug.asFloat(&status);
        cache.values.lineWidth = status ? bdUtilNodes::fixedCube::validLineWidth(width) : 1.0f;
        if (!status || plug.isDestination()) cache.liveInputs |= widthInput;
    }
    if ((inputs & transparencyInput) && !attributes_.transparency.isNull()) {
        MStatus status;
        const MPlug plug(thisMObject(), attributes_.transparency);
        const float transparency = plug.asFloat(&status);
        cache.values.transparency = status ? bdUtilNodes::fixedCube::validTransparency(transparency) : 0.0f;
        if (!status || plug.isDestination()) cache.liveInputs |= transparencyInput;
    }
    cache.readRevision = revision;
    const bool changed = cache.values.drawOnTop != applied.drawOnTop || cache.values.lineWidth != applied.lineWidth ||
        cache.values.transparency != applied.transparency;
    if (!changed) cache.markApplied();
    return changed;
}

std::uint64_t BdShpLDeformableCubeNode::geometryRevision() const {
    return geometryRevision_.load(std::memory_order_acquire);
}

BdShpLDeformableCubeNode::Geometry BdShpLDeformableCubeNode::baseDrawGeometry() const {
#ifdef BD_CUBE_PROFILE
    cubeResearch::profiling::Scope scope(cubeResearch::profiling::Method::baseGeometryAccess);
#endif
    const std::lock_guard<std::mutex> lock(dataMutex_);
    const auto revision = geometryRevision();
    if (baseGeometry_.revision != revision) {
#ifdef BD_CUBE_PROFILE
        cubeResearch::profiling::Scope rebuildScope(cubeResearch::profiling::Method::baseGeometryRebuild);
#endif
        MPoint positions[bdUtilNodes::fixedCube::vertexCount];
        MPoint finPositions[bdUtilNodes::fixedCube::finVertexCount];
        bool guideLine, fin, preciseBodyBounds;
        std::optional<bdUtilNodes::fixedCube::OffsetLineGeometry> offsetLine;
        bdUtilNodes::fixedCube::IndexedLines indexedLines;
        if (attributes_.readPositions(
                thisMObject(), positions, guideLine, finPositions, fin, &preciseBodyBounds, &offsetLine, &indexedLines)) {
            baseGeometry_ = bdUtilNodes::fixedCube::geometryFromPositions(
                positions, revision, guideLine, fin ? finPositions : nullptr,
                preciseBodyBounds, offsetLine ? &*offsetLine : nullptr, std::move(indexedLines));
        }
    }
    return baseGeometry_;
}

void BdShpLDeformableCubeNode::dirtyMatrix() {
    matrixRevision_.fetch_add(1, std::memory_order_release);
    MHWRender::MRenderer::setGeometryDrawDirty(thisMObject(), false);
}

bool BdShpLDeformableCubeNode::readShapeMatrix(MMatrix& deformMatrix) const {
#ifdef BD_CUBE_PROFILE
    cubeResearch::profiling::Scope scope(cubeResearch::profiling::Method::matrixRead);
#endif
    MStatus status;
    const auto data = MPlug(thisMObject(), matrixAttribute_).asMObject(&status);
    return status && bdUtilNodes::fixedCube::readAffineMatrix(data, deformMatrix);
}

bool BdShpLDeformableCubeNode::tryPublishedShapeMatrix(
    std::uint64_t revision, MMatrix& local, MTime& time
) const {
    if (!matrixConnected_.load(std::memory_order_acquire)) return false;
    const auto value = evaluationMatrixCache_.lookup(revision, matrixRevision_);
    if (!value) return false;
    local = value->matrix;
    time = value->time;
    return true;
}

MMatrix BdShpLDeformableCubeNode::shapeDrawMatrix(
    DrawMatrixCache* drawCache, std::uint64_t* connectedReadRevision,
    std::optional<MTime>* publicationTime
) const {
    if (connectedReadRevision) *connectedReadRevision = 0;
    if (publicationTime) publicationTime->reset();
    const bool connected = matrixConnected_.load(std::memory_order_acquire);
    const auto revision = matrixRevision_.load(std::memory_order_acquire);
    const bool reuseConnected = connected && drawCache && MDGContext::current().isNormal();
    if (reuseConnected) {
        if (drawCache->revision == revision && drawCache->validAtCurrentTime()) return drawCache->matrix;
        if (connectedReadRevision) {
            if (const auto published = evaluationMatrixCache_.lookup(revision, matrixRevision_)) {
                *connectedReadRevision = revision;
                if (publicationTime) *publicationTime = published->time;
                return published->matrix;
            }
        }
    } else if (!connected) {
        const std::lock_guard<std::mutex> lock(dataMutex_);
        if (cachedMatrixRevision_ == revision) {
            if (drawCache) {
                drawCache->revision = revision;
                drawCache->publicationTime.reset();
            }
            return cachedMatrix_;
        }
    }

    MMatrix deformMatrix;
    {
        const EvaluationMatrixCache::ReadScope read(evaluationMatrixCache_, connected);
        if (!readShapeMatrix(deformMatrix)) return MMatrix::identity;
    }
    if (reuseConnected) {
        const auto revisionAfterRead = matrixRevision_.load(std::memory_order_acquire);
        if (connectedReadRevision) *connectedReadRevision = revisionAfterRead;
        if (revisionAfterRead == revision) {
            *drawCache = {deformMatrix, revision, std::nullopt};
        }
    } else if (!connected) {
        const std::lock_guard<std::mutex> lock(dataMutex_);
        if (matrixRevision_.load(std::memory_order_acquire) == revision) {
            cachedMatrix_ = deformMatrix;
            cachedMatrixRevision_ = revision;
            if (drawCache) {
                drawCache->revision = revision;
                drawCache->publicationTime.reset();
            }
        }
    }
    return deformMatrix;
}
