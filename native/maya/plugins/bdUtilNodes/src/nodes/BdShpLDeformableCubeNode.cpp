#include "bdUtilNodes/nodes/BdShpLDeformableCubeNode.h"
#include "bdUtilNodes/attributes/Double3Attribute.h"
#include "bdUtilNodes/draw/FixedCubeGeometry.h"
#include "bdUtilNodes/nodes/FixedCubeShape.h"
#include "bdUtilNodes/nodes/LocatorChannelBox.h"
#include "ControllerDeformationInputs.h"
#ifdef BD_CUBE_PROFILE
#include "CubeDiagnostics.h"
#endif

#include <cmath>
#include <cstring>

#include <maya/MCacheSchema.h>
#include <maya/MFnEnumAttribute.h>
#include <maya/MFnNumericAttribute.h>
#include <maya/MNodeCacheSetupInfo.h>
#include <maya/MObjectArray.h>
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
MObject BdShpLDeformableCubeNode::deformTypeAttribute_;
MObject BdShpLDeformableCubeNode::deformSeparator_;
MObject BdShpLDeformableCubeNode::scaleAttribute_;
std::array<MObject, 3> BdShpLDeformableCubeNode::scaleChildren_;
BdShpLDeformableCubeNode::RotationInputs BdShpLDeformableCubeNode::quaternionAttributes_;
BdShpLDeformableCubeNode::RotationInputs BdShpLDeformableCubeNode::eulerAttributes_;

namespace {

void readScaleMatrix(MDataHandle data, MMatrix& matrix) {
    const auto& scale = data.asDouble3();
    for (unsigned int axis = 0; axis < 3; ++axis)
        matrix[axis][axis] = std::isfinite(scale[axis]) ? scale[axis] : 1.0;
}

}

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
    MStatus status;
    if (!drawStyle.isNull()) {
        MFnEnumAttribute mode;
        deformTypeAttribute_ = mode.create("deformType", "deformType", 0, &status);
        if (!status) return status;
        for (const auto flag : {mode.addField("Matrix", 0), mode.addField("Scale", 1),
                mode.addField("Quat", 2), mode.addField("Rotate", 3),
                bdUtilNodes::fixedCube::configureStaticShapeAttribute(deformTypeAttribute_)}) {
            if (!flag) return flag;
        }
        status = addAttribute(deformTypeAttribute_);
        if (!status) return status;

        MFnEnumAttribute separator;
        status = attributes_.createSeparator(separator, "__________", deformSeparator_);
        if (!status) return status;
        status = addAttribute(deformSeparator_);
        if (!status) return status;
    }
    status = attributes_.initialize(true, drawStyle);
    if (!status) return status;

    status = bdUtilNodes::fixedCube::createDeformMatrixAttribute(matrixAttribute_);
    if (!status) return status;
    status = addAttribute(matrixAttribute_);
    if (!status || drawStyle.isNull()) return status;

    MFnNumericAttribute scale;
    status = bd_util_nodes::createDouble3Attribute(scale, scaleAttribute_, scaleChildren_[0],
        scaleChildren_[1], scaleChildren_[2], "deformScale", "deformScale", "deformScaleX", "deformScaleX",
        "deformScaleY", "deformScaleY", "deformScaleZ", "deformScaleZ", 1.0);
    if (!status) return status;
    for (const auto& object : {scaleAttribute_, scaleChildren_[0], scaleChildren_[1], scaleChildren_[2]}) {
        MFnAttribute input(object, &status);
        if (!status) return status;
        for (const auto flag : {input.setInternal(true), input.setAffectsWorldSpace(true)}) {
            if (!flag) return flag;
        }
    }
    status = addAttribute(scaleAttribute_);
    if (!status) return status;
    status = quaternionAttributes_.createQuat();
    if (!status) return status;
    status = eulerAttributes_.createEuler();
    if (!status) return status;
    for (const auto& attribute : {quaternionAttributes_.compound, eulerAttributes_.compound, eulerAttributes_.order}) {
        status = addAttribute(attribute);
        if (!status) return status;
    }
    return status;
}

void BdShpLDeformableCubeNode::postConstructor() {
    MPxLocatorNode::postConstructor();
    const auto node = thisMObject();
    bdUtilNodes::hideLocatorPositionAndScale(node);
    if (!deformSeparator_.isNull()) MPlug(node, deformSeparator_).setLocked(true);
    attributes_.lockSeparators(node);
}

void BdShpLDeformableCubeNode::copyInternalData(MPxNode* source) {
    MPxLocatorNode::copyInternalData(source);
    // 複製元から方式だけを引き継ぎ、変形入力と接続は複製先から読み直す。
    geometryRevision_.fetch_add(1, std::memory_order_release);
    if (const auto* original = dynamic_cast<const BdShpLDeformableCubeNode*>(source)) {
        setDeformMode(deformMode(original->shapeMatrixRevision()));
        if (!scaleAttribute_.isNull()) scaleConnections_.fetch_or(scaleConnectionsUnknown, std::memory_order_release);
        for (auto& connections : rotationConnections_)
            connections.fetch_or(RotationInputs::unknown, std::memory_order_release);
    } else {
        matrixRevision_.fetch_add(1, std::memory_order_release);
    }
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
    const auto revision = shapeMatrixRevision();
    const auto localMatrix = shapeDrawMatrixAtRevision(revision);
    if (usesScale(revision) && shapeMatrixRevision() == revision) {
        const auto bounds = bdUtilNodes::fixedCube::staticLineBounds(geometry);
        return bdUtilNodes::fixedCube::scaledBounds(bounds, localMatrix);
    }
    return bdUtilNodes::fixedCube::transformedBounds(geometry, localMatrix);
}

bool BdShpLDeformableCubeNode::excludeAsLocator() const {
    return false;
}

MStatus BdShpLDeformableCubeNode::setDependentsDirty(const MPlug& plug, MPlugArray& affected) {
    const auto attribute = plug.attribute();
    const auto mode = deformMode(matrixRevision_.load(std::memory_order_relaxed));
    const bool relevant = mode == DeformMode::matrix ? attribute == matrixAttribute_ :
        (mode == DeformMode::scale ? isScaleInput(attribute) : rotationInputs(mode).contains(attribute));
    if (relevant) {
        matrixRevision_.fetch_add(1, std::memory_order_release);
    }
    return MPxLocatorNode::setDependentsDirty(plug, affected);
}

MStatus BdShpLDeformableCubeNode::postEvaluation(
    const MDGContext& context, const MEvaluationNode& evaluationNode, PostEvaluationType evalType
) {
    const auto revision = shapeMatrixRevision();
    if ((revision & (modeMask | matrixConnectionBit)) == matrixConnectionBit) {
        return bdUtilNodes::fixedCube::evaluateDeformMatrix(
            context, evaluationNode, evalType, matrixAttribute_, true, evaluationMatrixCache_, matrixRevision_,
            [&] { return MPxLocatorNode::postEvaluation(context, evaluationNode, evalType); },
            [&] { return forceCache(); }, modeMask, matrixConnectionBit
        );
    }
    const auto mode = deformMode(revision);
    if (mode == DeformMode::scale) {
        const auto connections = scaleConnections_.load(std::memory_order_acquire);
        if (context.isNormal() && (connections & (scaleInputMask | scaleConnectionsUnknown)))
            return evaluateScale(context, evaluationNode, evalType);
    } else if (mode != DeformMode::matrix && context.isNormal()) {
        const auto connections = rotationConnections(mode).load(std::memory_order_acquire);
        if (connections & (RotationInputs::inputMask | RotationInputs::unknown))
            return evaluateRotation(context, evaluationNode, evalType, mode);
    }
    return MPxLocatorNode::postEvaluation(context, evaluationNode, evalType);
}

bool BdShpLDeformableCubeNode::setInternalValue(const MPlug& plug, const MDataHandle& data) {
    const auto attribute = plug.attribute();
    if (attribute == matrixAttribute_) {
        if (deformMode(matrixRevision_.load(std::memory_order_relaxed)) != DeformMode::matrix) return false;
        const auto revision = matrixRevision_.fetch_add(1, std::memory_order_release) + 1;
        if (deformMode(revision) != DeformMode::matrix) return false;
        // 描画自身のプラグ取得で呼ばれた場合は、評価側の候補として保留しない。
        if ((revision & matrixConnectionBit) && !evaluationMatrixCache_.readActive()
            && MDGContext::current().isNormal()) {
            evaluationMatrixCache_.stage(data, revision, matrixRevision_);
        }
        MHWRender::MRenderer::setGeometryDrawDirty(thisMObject(), false);
        return false;
    }
    if (attribute == deformTypeAttribute_) {
        const auto mode = static_cast<DeformMode>(data.asShort());
        setDeformMode(mode >= DeformMode::matrix && mode <= DeformMode::rotate ? mode : DeformMode::matrix);
        MHWRender::MRenderer::setGeometryDrawDirty(thisMObject(), false);
        return false;
    }
    if (isScaleInput(attribute)) {
        if (!usesScale(matrixRevision_.load(std::memory_order_relaxed)) || evaluationMatrixCache_.readActive())
            return false;
        const auto revision = matrixRevision_.fetch_add(1, std::memory_order_release) + 1;
        if (!usesScale(revision)) return false;
        if (attribute == scaleAttribute_ && scaleCompoundConnected() && MDGContext::current().isNormal()) {
            const auto time = MAnimControl::currentTime();
            MMatrix localMatrix;
            readScaleMatrix(data, localMatrix);
            evaluationMatrixCache_.stageValue(localMatrix, time, revision, matrixRevision_);
        }
        MHWRender::MRenderer::setGeometryDrawDirty(thisMObject(), false);
        return false;
    }
    const auto mode = deformMode(matrixRevision_.load(std::memory_order_relaxed));
    if (mode >= DeformMode::quat && rotationInputs(mode).contains(attribute)) {
        if (evaluationMatrixCache_.readActive()) return false;
        const auto revision = matrixRevision_.fetch_add(1, std::memory_order_release) + 1;
        if (deformMode(revision) != mode) return false;
        if (mode == DeformMode::quat && attribute == quaternionAttributes_.compound &&
            rotationCanPublish(mode) && MDGContext::current().isNormal()) {
            const auto time = MAnimControl::currentTime();
            evaluationMatrixCache_.stageValue(RotationInputs::quaternionMatrix(data), time, revision, matrixRevision_);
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
    if (!asSrc && (plug.attribute() == deformTypeAttribute_ || attributes_.contains(plug.attribute()))) {
        isLegal = false;
        return MS::kSuccess;
    }
    return MPxLocatorNode::legalConnection(plug, otherPlug, asSrc, isLegal);
}

MStatus BdShpLDeformableCubeNode::connectionMade(const MPlug& plug, const MPlug& otherPlug, bool asSrc) {
    if (!asSrc && plug.attribute() == matrixAttribute_) {
        setMatrixConnection(true);
    } else if (!asSrc && isScaleInput(plug.attribute())) {
        dirtyScaleConnections();
    } else if (!asSrc && isDrawSetting(plug.attribute())) {
        dirtyDrawSettings();
    } else if (!asSrc) {
        dirtyRotationConnections(plug.attribute());
    }
    return MPxLocatorNode::connectionMade(plug, otherPlug, asSrc);
}

MStatus BdShpLDeformableCubeNode::connectionBroken(const MPlug& plug, const MPlug& otherPlug, bool asSrc) {
    if (!asSrc && plug.attribute() == matrixAttribute_) {
        setMatrixConnection(false);
    } else if (!asSrc && isScaleInput(plug.attribute())) {
        dirtyScaleConnections();
    } else if (!asSrc && isDrawSetting(plug.attribute())) {
        dirtyDrawSettings();
    } else if (!asSrc) {
        dirtyRotationConnections(plug.attribute());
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
    if (!deformTypeAttribute_.isNull()) monitoredAttributes.append(deformTypeAttribute_);
}

void BdShpLDeformableCubeNode::configCache(const MEvaluationNode& evalNode, MCacheSchema& schema) const {
    MPxLocatorNode::configCache(evalNode, schema);
    // 描画更新が参照する接続済みの入力を、キャッシュからフレームごとに復元する。
    const auto revision = shapeMatrixRevision();
    const auto mode = deformMode(revision);
    if (mode == DeformMode::scale) {
        const auto connections = scaleConnectedInputs();
        if (connections & scaleCompoundInput) {
            const auto status = schema.add(scaleAttribute_);
            if (!status) status.perror("Could not cache deformScale");
        } else {
            for (unsigned int axis = 0; axis < scaleChildren_.size(); ++axis) {
                if (connections & (2U << axis)) {
                    const auto status = schema.add(scaleChildren_[axis]);
                    if (!status) status.perror("Could not cache deformScale component");
                }
            }
        }
    } else if (mode != DeformMode::matrix) {
        rotationInputs(mode).configureCache(connectedRotationInputs(mode), schema);
    } else if (revision & matrixConnectionBit) {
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

void BdShpLDeformableCubeNode::setMatrixConnection(bool connected) {
    auto revision = matrixRevision_.load(std::memory_order_relaxed);
    const auto connection = connected ? matrixConnectionBit : 0;
    for (;;) {
        const bool affectsDrawing = deformMode(revision) == DeformMode::matrix;
        const auto generation = (revision + affectsDrawing) & matrixGenerationMask;
        const auto next = (revision & modeMask) | connection | generation;
        if (matrixRevision_.compare_exchange_weak(revision, next, std::memory_order_release,
                std::memory_order_relaxed)) {
            if (affectsDrawing) MHWRender::MRenderer::setGeometryDrawDirty(thisMObject(), false);
            return;
        }
    }
}

void BdShpLDeformableCubeNode::setDeformMode(DeformMode mode) {
    auto revision = matrixRevision_.load(std::memory_order_relaxed);
    // 描画側では、方式・Matrix の接続状態・値の世代を一度に取得する。
    const auto modeBits = static_cast<std::uint64_t>(mode) << modeShift;
    while (!matrixRevision_.compare_exchange_weak(revision,
            modeBits | (revision & matrixConnectionBit) | ((revision + 1) & matrixGenerationMask),
            std::memory_order_release, std::memory_order_relaxed)) {}
}

bool BdShpLDeformableCubeNode::isScaleInput(const MObject& attribute) {
    return attribute == scaleAttribute_ || attribute == scaleChildren_[0] ||
        attribute == scaleChildren_[1] || attribute == scaleChildren_[2];
}

void BdShpLDeformableCubeNode::dirtyScaleConnections() {
    auto stamp = scaleConnections_.load(std::memory_order_relaxed);
    while (!scaleConnections_.compare_exchange_weak(stamp, (stamp + scaleConnectionStep) | scaleConnectionsUnknown,
            std::memory_order_release, std::memory_order_relaxed)) {}
    if (usesScale(matrixRevision_.load(std::memory_order_relaxed))) dirtyMatrix();
}

std::uint64_t BdShpLDeformableCubeNode::scaleConnectedInputs() const {
    auto stamp = scaleConnections_.load(std::memory_order_acquire);
    if (!(stamp & scaleConnectionsUnknown)) return stamp & scaleInputMask;
    const auto object = thisMObject();
    std::uint64_t inputs = 0;
    if (MPlug(object, scaleAttribute_).isDestination()) {
        inputs = scaleCompoundInput;
    } else {
        for (unsigned int axis = 0; axis < scaleChildren_.size(); ++axis)
            if (MPlug(object, scaleChildren_[axis]).isDestination()) inputs |= 2U << axis;
    }
    const auto resolved = (stamp & ~(scaleInputMask | scaleConnectionsUnknown)) | inputs;
    scaleConnections_.compare_exchange_strong(stamp, resolved, std::memory_order_acq_rel);
    return inputs;
}

bool BdShpLDeformableCubeNode::scaleCompoundConnected() const {
    const auto connections = scaleConnections_.load(std::memory_order_acquire);
    return (connections & (scaleConnectionsUnknown | scaleCompoundInput)) == scaleCompoundInput;
}

const BdShpLDeformableCubeNode::RotationInputs& BdShpLDeformableCubeNode::rotationInputs(DeformMode mode) {
    return mode == DeformMode::quat ? quaternionAttributes_ : eulerAttributes_;
}

std::atomic<std::uint64_t>& BdShpLDeformableCubeNode::rotationConnections(DeformMode mode) const {
    return rotationConnections_[mode == DeformMode::quat ? 0 : 1];
}

void BdShpLDeformableCubeNode::dirtyRotationConnections(const MObject& attribute) {
    for (const auto mode : {DeformMode::quat, DeformMode::rotate}) {
        if (!rotationInputs(mode).contains(attribute)) continue;
        auto& connections = rotationConnections(mode);
        auto stamp = connections.load(std::memory_order_relaxed);
        while (!connections.compare_exchange_weak(stamp, (stamp + RotationInputs::generationStep) |
                RotationInputs::unknown, std::memory_order_release, std::memory_order_relaxed)) {}
        if (deformMode(matrixRevision_.load(std::memory_order_relaxed)) == mode) dirtyMatrix();
        return;
    }
}

unsigned int BdShpLDeformableCubeNode::connectedRotationInputs(DeformMode mode) const {
    auto& connections = rotationConnections(mode);
    auto stamp = connections.load(std::memory_order_acquire);
    if (!(stamp & RotationInputs::unknown)) return static_cast<unsigned int>(stamp) & RotationInputs::inputMask;

    const auto inputs = rotationInputs(mode).connectedInputs(thisMObject());
    const auto resolved = (stamp & ~std::uint64_t(RotationInputs::inputMask | RotationInputs::unknown)) | inputs;
    connections.compare_exchange_strong(stamp, resolved, std::memory_order_acq_rel);
    return inputs;
}

bool BdShpLDeformableCubeNode::rotationCanPublish(DeformMode mode) const {
    const auto connected = rotationConnections(mode).load(std::memory_order_acquire);
    const auto supported = mode == DeformMode::quat ? RotationInputs::compoundInput : RotationInputs::inputMask;
    return (connected & RotationInputs::unknown) == 0 && (connected & supported) != 0;
}

MStatus BdShpLDeformableCubeNode::evaluateRotation(const MDGContext& context, const MEvaluationNode& evaluation,
    PostEvaluationType type, DeformMode mode) {
    const auto& attributes = rotationInputs(mode);
    const bool dirty = type == kLeaveDirty || attributes.isDirty(evaluation);
    const auto previous = dirty ? matrixRevision_.fetch_add(1, std::memory_order_release) :
        matrixRevision_.load(std::memory_order_acquire);
    const auto result = MPxLocatorNode::postEvaluation(context, evaluation, type);
    if (deformMode(previous) != mode) return result;
    if (result && dirty && mode == DeformMode::quat && type == kEvaluatedIndirectly &&
        MDGContext::current().isNormal() && evaluationMatrixCache_.hasPending(previous) &&
        evaluationMatrixCache_.publishPending(previous, matrixRevision_)) return result;
    evaluationMatrixCache_.discard(previous);

    const auto revision = previous + 1;
    const bool evaluated = type == kEvaluatedDirectly || (mode == DeformMode::rotate && type == kEvaluatedIndirectly);
    if (!result || !dirty || !evaluated || !MDGContext::current().isNormal() ||
        matrixRevision_.load(std::memory_order_acquire) != revision || !rotationCanPublish(mode)) return result;

    const EvaluationMatrixCache::ReadScope read(evaluationMatrixCache_, true, true);
    if (!read.active()) return result;
    const auto time = MAnimControl::currentTime();
    const auto inputs = static_cast<unsigned int>(rotationConnections(mode).load(std::memory_order_acquire)) &
        RotationInputs::inputMask;
    MMatrix localMatrix;
    auto block = forceCache();
    // Euler は同じ評価コンテキストで角度と回転順序を読み取れる場合だけ発行する。
    if (attributes.readEvaluated(block, inputs, localMatrix) && MDGContext::current().isNormal() &&
        MAnimControl::currentTime() == time) {
        evaluationMatrixCache_.publishDirect(localMatrix, time, revision, matrixRevision_);
    }
    return result;
}

MStatus BdShpLDeformableCubeNode::evaluateScale(const MDGContext& context, const MEvaluationNode& evaluation,
    PostEvaluationType type) {
    bool dirty = type == kLeaveDirty;
    for (const auto& attribute : {scaleAttribute_, scaleChildren_[0], scaleChildren_[1], scaleChildren_[2]}) {
        if (dirty) break;
        MStatus status;
        dirty = evaluation.dirtyPlugExists(attribute, &status) || !status;
    }
    const auto previous = dirty ? matrixRevision_.fetch_add(1, std::memory_order_release) :
        matrixRevision_.load(std::memory_order_acquire);
    const auto result = MPxLocatorNode::postEvaluation(context, evaluation, type);
    if (!usesScale(previous)) return result;
    if (result && dirty && type == kEvaluatedIndirectly && MDGContext::current().isNormal() &&
        evaluationMatrixCache_.hasPending(previous) &&
        evaluationMatrixCache_.publishPending(previous, matrixRevision_)) return result;
    evaluationMatrixCache_.discard(previous);

    const auto revision = previous + 1;
    if (!result || !dirty || type != kEvaluatedDirectly || !MDGContext::current().isNormal() ||
        matrixRevision_.load(std::memory_order_acquire) != revision || !scaleCompoundConnected()) return result;
    const EvaluationMatrixCache::ReadScope read(evaluationMatrixCache_, true, true);
    if (!read.active()) return result;

    const auto time = MAnimControl::currentTime();
    MStatus status;
    auto block = forceCache();
    if (block.isClean(scaleAttribute_, &status) && status) {
        const auto data = block.inputValue(scaleAttribute_, &status);
        if (status && MDGContext::current().isNormal() && MAnimControl::currentTime() == time) {
            MMatrix localMatrix;
            readScaleMatrix(data, localMatrix);
            evaluationMatrixCache_.publishDirect(localMatrix, time, revision, matrixRevision_);
        }
    }
    return result;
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
    const auto mode = deformMode(revision);
    const bool connected = mode == DeformMode::matrix ? (revision & matrixConnectionBit) != 0 :
        (mode == DeformMode::scale ? scaleCompoundConnected() : rotationCanPublish(mode));
    if (!connected) return false;
    const auto value = evaluationMatrixCache_.lookup(revision, matrixRevision_);
    if (!value) return false;
    local = value->matrix;
    time = value->time;
    return true;
}

MMatrix BdShpLDeformableCubeNode::shapeDrawMatrixAtRevision(
    std::uint64_t revision, DrawMatrixCache* drawCache, std::uint64_t* connectedReadRevision,
    std::optional<MTime>* publicationTime
) const {
    if (connectedReadRevision) *connectedReadRevision = 0;
    if (publicationTime) publicationTime->reset();
    const auto mode = deformMode(revision);
    if (mode != DeformMode::matrix) {
        if (mode == DeformMode::scale) return shapeDrawScale(revision, drawCache, connectedReadRevision, publicationTime);
        return shapeDrawRotation(mode, revision, drawCache, connectedReadRevision, publicationTime);
    }
    const bool connected = (revision & matrixConnectionBit) != 0;
    const bool reuseConnected = connected && drawCache && MDGContext::current().isNormal();
    if (reuseConnected) {
        if (drawCache->revision == revision && drawCache->validAtCurrentTime()) return drawCache->matrix;
        if (const auto published = evaluationMatrixCache_.lookup(revision, matrixRevision_)) {
            if (connectedReadRevision) {
                *connectedReadRevision = revision;
                if (publicationTime) *publicationTime = published->time;
            } else {
                *drawCache = {published->matrix, revision, published->time};
            }
            return published->matrix;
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
        if (connectedReadRevision && deformMode(revisionAfterRead) == mode) *connectedReadRevision = revisionAfterRead;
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

MMatrix BdShpLDeformableCubeNode::shapeDrawScale(std::uint64_t revision, DrawMatrixCache* drawCache,
    std::uint64_t* connectedReadRevision, std::optional<MTime>* publicationTime) const {
    const auto inputs = scaleConnectedInputs();
    const bool normal = MDGContext::current().isNormal();
    if (normal && drawCache && drawCache->revision == revision && drawCache->validAtCurrentTime())
        return drawCache->matrix;
    if (normal && (inputs & scaleCompoundInput)) {
        if (const auto published = evaluationMatrixCache_.lookup(revision, matrixRevision_)) {
            if (connectedReadRevision) {
                *connectedReadRevision = revision;
                if (publicationTime) *publicationTime = published->time;
            } else if (drawCache) {
                *drawCache = {published->matrix, revision, published->time};
            }
            return published->matrix;
        }
    }

    const auto time = normal && inputs ? std::optional<MTime>(MAnimControl::currentTime()) : std::nullopt;
    if (normal) {
        const std::lock_guard<std::mutex> lock(dataMutex_);
        if (cachedMatrixRevision_ == revision && cachedNonMatrixTime_ == time) {
            if (drawCache) *drawCache = {cachedMatrix_, revision, time};
            return cachedMatrix_;
        }
    }

    MMatrix localMatrix;
    {
        const EvaluationMatrixCache::ReadScope read(evaluationMatrixCache_, inputs != 0);
        MStatus status;
        MPlug plug(thisMObject(), scaleAttribute_);
        auto data = plug.asMDataHandle(&status);
        if (!status) return MMatrix::identity;
        readScaleMatrix(data, localMatrix);
        plug.destructHandle(data);
    }
    if (!normal || matrixRevision_.load(std::memory_order_acquire) != revision ||
            (time && MAnimControl::currentTime() != *time)) return localMatrix;

    const std::lock_guard<std::mutex> lock(dataMutex_);
    if (matrixRevision_.load(std::memory_order_acquire) == revision) {
        cachedMatrix_ = localMatrix;
        cachedMatrixRevision_ = revision;
        cachedNonMatrixTime_ = time;
        if (drawCache) *drawCache = {localMatrix, revision, time};
    }
    return localMatrix;
}

MMatrix BdShpLDeformableCubeNode::shapeDrawRotation(DeformMode mode, std::uint64_t revision, DrawMatrixCache* drawCache,
    std::uint64_t* connectedReadRevision, std::optional<MTime>* publicationTime) const {
    const auto inputs = connectedRotationInputs(mode);
    const bool normal = MDGContext::current().isNormal();
    if (normal && drawCache && drawCache->revision == revision && drawCache->validAtCurrentTime())
        return drawCache->matrix;
    const bool canPublish = mode == DeformMode::quat ? (inputs & RotationInputs::compoundInput) != 0 : inputs != 0;
    if (normal && canPublish) {
        if (const auto published = evaluationMatrixCache_.lookup(revision, matrixRevision_)) {
            if (connectedReadRevision) {
                *connectedReadRevision = revision;
                if (publicationTime) *publicationTime = published->time;
            } else if (drawCache) {
                *drawCache = {published->matrix, revision, published->time};
            }
            return published->matrix;
        }
    }

    const auto time = normal && inputs ? std::optional<MTime>(MAnimControl::currentTime()) : std::nullopt;
    if (normal) {
        const std::lock_guard<std::mutex> lock(dataMutex_);
        if (cachedMatrixRevision_ == revision && cachedNonMatrixTime_ == time) {
            if (drawCache) *drawCache = {cachedMatrix_, revision, time};
            return cachedMatrix_;
        }
    }

    MMatrix localMatrix;
    {
        const EvaluationMatrixCache::ReadScope read(evaluationMatrixCache_, inputs != 0);
        if (!rotationInputs(mode).readPlug(thisMObject(), inputs, localMatrix)) return MMatrix::identity;
    }
    if (!normal || matrixRevision_.load(std::memory_order_acquire) != revision ||
            (time && MAnimControl::currentTime() != *time)) return localMatrix;

    const std::lock_guard<std::mutex> lock(dataMutex_);
    if (matrixRevision_.load(std::memory_order_acquire) == revision) {
        cachedMatrix_ = localMatrix;
        cachedMatrixRevision_ = revision;
        cachedNonMatrixTime_ = time;
        if (drawCache) *drawCache = {localMatrix, revision, time};
    }
    return localMatrix;
}
