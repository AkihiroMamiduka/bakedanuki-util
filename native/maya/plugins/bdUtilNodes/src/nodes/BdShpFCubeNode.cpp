#include "bdUtilNodes/nodes/BdShpFCubeNode.h"
#include "bdUtilNodes/draw/FixedCubeGeometry.h"
#include "bdUtilNodes/nodes/CubeDeformEvaluation.h"
#include "bdUtilNodes/nodes/LocatorChannelBox.h"
#ifndef BD_FILLED_CUBE_RESEARCH
#include "bdUtilNodes/draw/CubeDrawSettings.h"
#include "bdUtilNodes/nodes/FixedCubeShape.h"
#endif

#include <mutex>
#include <type_traits>
#include <utility>

#include <maya/MCacheSchema.h>
#include <maya/MFnDependencyNode.h>
#include <maya/MNodeCacheSetupInfo.h>
#include <maya/MPlug.h>
#include <maya/MViewport2Renderer.h>

#ifdef BD_FILLED_CUBE_RESEARCH
#include <cstdlib>
#include <cstring>
#endif

namespace bdUtilNodes::filledCube {
const MString Node::fixedName("bdCtrlShpF_Cube");
const MString Node::deformableName("bdCtrlShpF_DeformableCube");
const MString Node::registrant("bdCtrlShpFCubeOverride");
const MTypeId Node::fixedId(0x00142726);
const MTypeId Node::deformableId(0x00142727);
const MString Node::simpleName("bdCtrlShpF_SimpleCube");
const MString Node::deformableSimpleName("bdCtrlShpF_DeformableSimpleCube");
const MString Node::simpleRegistrant("bdCtrlShpFSimpleCubeOverride");
const MTypeId Node::simpleId(0x00142728);
const MTypeId Node::deformableSimpleId(0x00142729);

namespace {
MObject deformMatrix;
MObject simpleDeformMatrix;
#ifndef BD_FILLED_CUBE_RESEARCH
fixedCube::ShapeAttributes fixedShapeAttributes;
fixedCube::ShapeAttributes deformableShapeAttributes;
#endif
}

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

const MString& simpleClassification(bool deformable) {
    static const MString fixed = MString("drawdb/geometry/") + Node::simpleName;
    static const MString deformed = MString("drawdb/subscene/") + Node::deformableSimpleName;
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

class MatrixNode : public Node {
public:
    explicit MatrixNode(const MObject& attribute) : deformMatrix_(attribute) {}

    std::atomic<std::uint64_t> revision{1};

    void copyInternalData(MPxNode* source) override {
        Node::copyInternalData(source);
        dirty();
    }

    MStatus setDependentsDirty(const MPlug& plug, MPlugArray& affected) override {
        if (plug.attribute() == deformMatrix_) dirty();
        return Node::setDependentsDirty(plug, affected);
    }

    MStatus postEvaluation(const MDGContext& context, const MEvaluationNode& evaluation,
        PostEvaluationType type) override {
        return fixedCube::evaluateDeformMatrix(
            context, evaluation, type, deformMatrix_, connected_, evaluated_, revision,
            [&] { return Node::postEvaluation(context, evaluation, type); }, [&] { return forceCache(); });
    }

    bool setInternalValue(const MPlug& plug, const MDataHandle& data) override {
        if (!isDeformMatrix(plug.attribute())) return Node::setInternalValue(plug, data);
        return updateDeformMatrix(data);
    }

    MStatus connectionMade(const MPlug& plug, const MPlug& other, bool asSrc) override {
        if (!asSrc && plug.attribute() == deformMatrix_) setConnection(true);
        return Node::connectionMade(plug, other, asSrc);
    }

    MStatus connectionBroken(const MPlug& plug, const MPlug& other, bool asSrc) override {
        if (!asSrc && plug.attribute() == deformMatrix_) setConnection(false);
        return Node::connectionBroken(plug, other, asSrc);
    }

    void configCache(const MEvaluationNode& evaluation, MCacheSchema& schema) const override {
        Node::configCache(evaluation, schema);
        if (connected()) {
            const auto status = schema.add(deformMatrix_);
            if (!status) status.perror("Could not cache deformMatrix");
        }
    }

    MBoundingBox boundingBox() const override {
        if (connected() || !MDGContext::current().isNormal()) return bounds(matrix());
        const auto local = unconnectedBoundsMatrix();
        return local == MMatrix::identity ? fixedCube::bounds() : bounds(local);
    }

    MMatrix matrix(MatrixSample* sample = nullptr) const {
        const auto generation = revision.load(std::memory_order_acquire);
        const bool useSample = sample && MDGContext::current().isNormal();
        if (useSample && sample->revision == generation &&
            (!sample->time || MAnimControl::currentTime() == *sample->time)) return sample->matrix;
        const bool live = connected();
        if (useSample && live) {
            if (const auto result = evaluated_.lookup(generation, revision)) {
                *sample = {result->matrix, generation, result->time};
                return sample->matrix;
            }
        }

        const fixedCube::EvaluationMatrixCache::ReadScope read(evaluated_, live);
        const auto time = useSample && live ? std::optional<MTime>(MAnimControl::currentTime()) : std::nullopt;
        MStatus status;
        const auto data = MPlug(thisMObject(), deformMatrix_).asMObject(&status);
        MMatrix local;
        const bool valid = status && fixedCube::readAffineMatrix(data, local);
        if (sample) {
            // 取得中に評価世代が進んだ場合は、この描画だけに使う。
            sample->revision = 0;
            if (valid && useSample && revision.load(std::memory_order_acquire) == generation &&
                (!time || MAnimControl::currentTime() == *time))
                *sample = {local, generation, time};
        }
        return valid ? local : MMatrix::identity;
    }

protected:
    bool isDeformMatrix(const MObject& attribute) const { return attribute == deformMatrix_; }

    bool updateDeformMatrix(const MDataHandle& data) {
        const auto generation = revision.fetch_add(1, std::memory_order_release) + 1;
        // 描画から接続値を取得する際のコールバックでは、再描画を要求しない。
        if (!evaluated_.readActive()) {
            if (connected() && MDGContext::current().isNormal()) evaluated_.stage(data, generation, revision);
            MHWRender::MRenderer::setGeometryDrawDirty(thisMObject(), false);
        }
        return false;
    }

    MMatrix boundsMatrix() const {
        return connected() || !MDGContext::current().isNormal() ? matrix() : unconnectedBoundsMatrix();
    }

private:
    bool connected() const { return connected_.load(std::memory_order_acquire); }

    MMatrix unconnectedBoundsMatrix() const {
        const auto generation = revision.load(std::memory_order_acquire);
        {
            const std::lock_guard<std::mutex> lock(boundsMatrixMutex_);
            if (cachedBoundsMatrix_.revision == generation &&
                revision.load(std::memory_order_acquire) == generation && !connected())
                return cachedBoundsMatrix_.matrix;
        }

        // プラグの取得中はロックを保持せず、同じ世代の未接続値だけを再利用する。
        MatrixSample sample;
        const auto local = matrix(&sample);
        if (sample.revision == generation && !sample.time) {
            const std::lock_guard<std::mutex> lock(boundsMatrixMutex_);
            if (revision.load(std::memory_order_acquire) == generation && !connected())
                cachedBoundsMatrix_ = sample;
        }
        return local;
    }

    void dirty() { revision.fetch_add(1, std::memory_order_release); }

    void setConnection(bool connected) {
        connected_.store(connected, std::memory_order_release);
        dirty();
        MHWRender::MRenderer::setGeometryDrawDirty(thisMObject(), false);
    }

    const MObject& deformMatrix_;
    std::atomic<bool> connected_{false};
    mutable fixedCube::EvaluationMatrixCache evaluated_;
    mutable std::mutex boundsMatrixMutex_;
    mutable MatrixSample cachedBoundsMatrix_;
};

#ifndef BD_FILLED_CUBE_RESEARCH
class ShapeNodeState {
public:
    ShapeNodeState(const Node& owner, const fixedCube::ShapeAttributes& attributes)
        : owner_(owner), attributes_(attributes) {}

    std::uint64_t revision() const { return revision_.load(std::memory_order_acquire); }

    void invalidate() { revision_.fetch_add(1, std::memory_order_release); }

    std::uint64_t drawStamp() const { return drawStamp_.load(std::memory_order_acquire); }

    static constexpr std::uint64_t drawOnTopInput = 1;
    static constexpr std::uint64_t transparencyInput = 2;
    static constexpr std::uint64_t drawInputMask = drawOnTopInput | transparencyInput;

    std::uint64_t drawInput(const MObject& attribute) const {
        if (attribute == attributes_.drawOnTop) return drawOnTopInput;
        if (attribute == attributes_.transparency) return transparencyInput;
        return 0;
    }

    void invalidateDrawSettings() { drawStamp_.fetch_add(drawGenerationStep, std::memory_order_release); }

    void setDrawConnection(std::uint64_t input, bool connected) {
        auto current = drawStamp_.load(std::memory_order_relaxed);
        std::uint64_t next;
        do {
            const auto inputs = connected ? current | input : current & ~input;
            next = inputs + drawGenerationStep;
        } while (!drawStamp_.compare_exchange_weak(current, next, std::memory_order_release));
    }

    bool readDrawSettings(DrawSettingsSample& output) const {
        const auto current = drawStamp();
        const auto inputs = current == output.stamp ? current & drawInputMask : drawInputMask;
        if (!inputs) return true;
        if (current == drawGenerationStep) {
            output = {{}, current};
            return true;
        }
        auto settings = output.settings;
        MStatus status;
        if (inputs & drawOnTopInput) {
            settings.drawOnTop = MPlug(owner_.thisMObject(), attributes_.drawOnTop).asBool(&status);
            if (!status) return false;
        }
        if (inputs & transparencyInput) {
            const float transparency = MPlug(owner_.thisMObject(), attributes_.transparency).asFloat(&status);
            if (!status) return false;
            settings.transparency = fixedCube::validTransparency(transparency);
        }
        if (drawStamp() != current) return false;
        output = {settings, current};
        return true;
    }

    bool sample(ShapeSample& output) const {
        const auto current = revision();
        if (output.revision == current) return true;
        {
            const std::lock_guard<std::mutex> lock(mutex_);
            if (cached_.revision == current) {
                output = cached_;
                return true;
            }
        }

        // プラグを読む間はロックを保持せず、編集中の形状をキャッシュに残さない。
        auto geometry = std::make_shared<ShapeGeometry>();
        if (!attributes_.readFilledGeometry(owner_.thisMObject(), *geometry)) return false;
        const std::lock_guard<std::mutex> lock(mutex_);
        if (revision() != current) return false;
        if (geometry->vertices.empty()) geometry.reset();
        cached_ = {current, std::move(geometry)};
        output = cached_;
        return true;
    }

    std::shared_ptr<const ShapeGeometry> geometryForBounds() const {
        ShapeSample result;
        if (sample(result)) return result.geometry;
        const std::lock_guard<std::mutex> lock(mutex_);
        return cached_.geometry;
    }

private:
    // 編集世代と接続状態を同じ読み取りで取得する。
    static constexpr std::uint64_t drawGenerationStep = drawInputMask + 1;
    const Node& owner_;
    const fixedCube::ShapeAttributes& attributes_;
    std::atomic<std::uint64_t> revision_{1};
    std::atomic<std::uint64_t> drawStamp_{drawGenerationStep};
    mutable std::mutex mutex_;
    mutable ShapeSample cached_{1, nullptr};
};

namespace {
template<typename Base>
class ShapedNode final : public Base {
public:
    template<typename... Args>
    explicit ShapedNode(const fixedCube::ShapeAttributes& attributes, Args&&... args)
        : Base(std::forward<Args>(args)...), attributes_(attributes), shape_(*this, attributes) {}

    const ShapeNodeState* shapeState() const override { return &shape_; }

    void postConstructor() override {
        Base::postConstructor();
        attributes_.lockSeparators(this->thisMObject());
    }

    void copyInternalData(MPxNode* source) override {
        Base::copyInternalData(source);
        shape_.invalidate();
        shape_.invalidateDrawSettings();
    }

    MStatus legalConnection(const MPlug& plug, const MPlug& other, bool asSrc, bool& isLegal) const override {
        if (!asSrc && attributes_.contains(plug.attribute())) {
            isLegal = false;
            return MS::kSuccess;
        }
        return Base::legalConnection(plug, other, asSrc, isLegal);
    }

    bool setInternalValue(const MPlug& plug, const MDataHandle& data) override {
        const auto attribute = plug.attribute();
        if constexpr (std::is_same_v<Base, MatrixNode>) {
            if (this->isDeformMatrix(attribute)) return this->updateDeformMatrix(data);
        }
        if (const auto input = shape_.drawInput(attribute)) {
            // 接続値の取得は描画を再要求せず、未接続の編集だけを通知する。
            if (!(shape_.drawStamp() & input)) {
                shape_.invalidateDrawSettings();
                MHWRender::MRenderer::setGeometryDrawDirty(this->thisMObject(), false);
            }
            return false;
        }
        if (attributes_.contains(attribute)) {
            shape_.invalidate();
            MHWRender::MRenderer::setGeometryDrawDirty(this->thisMObject(), false);
            return false;
        }
        return Base::setInternalValue(plug, data);
    }

    MStatus connectionMade(const MPlug& plug, const MPlug& other, bool asSrc) override {
        if (!asSrc) setDrawConnection(plug.attribute(), true);
        return Base::connectionMade(plug, other, asSrc);
    }

    MStatus connectionBroken(const MPlug& plug, const MPlug& other, bool asSrc) override {
        if (!asSrc) setDrawConnection(plug.attribute(), false);
        return Base::connectionBroken(plug, other, asSrc);
    }

    void configCache(const MEvaluationNode& evaluation, MCacheSchema& schema) const override {
        Base::configCache(evaluation, schema);
        const auto inputs = shape_.drawStamp() & ShapeNodeState::drawInputMask;
        if (inputs & ShapeNodeState::drawOnTopInput) {
            const auto status = schema.add(attributes_.drawOnTop);
            if (!status) status.perror("Could not cache drawOnTop");
        }
        if (inputs & ShapeNodeState::transparencyInput) {
            const auto status = schema.add(attributes_.transparency);
            if (!status) status.perror("Could not cache transparency");
        }
    }

    MBoundingBox boundingBox() const override {
        // 既定の形状は SimpleCube と同じ境界経路を使う。
        if (shape_.revision() == 1) return Base::boundingBox();
        const auto geometry = shape_.geometryForBounds();
        if (!geometry) return Base::boundingBox();
        const auto local = this->boundsMatrix();
        if (local == MMatrix::identity) return geometry->box;
        MBoundingBox result;
        for (const auto& point : geometry->vertices) result.expand(point * local);
        return result;
    }

private:
    void setDrawConnection(const MObject& attribute, bool connected) {
        if (const auto input = shape_.drawInput(attribute)) {
            shape_.setDrawConnection(input, connected);
            MHWRender::MRenderer::setGeometryDrawDirty(this->thisMObject(), false);
        }
    }

    const fixedCube::ShapeAttributes& attributes_;
    ShapeNodeState shape_;
};
}
#endif

void* Node::creator() {
#ifdef BD_FILLED_CUBE_RESEARCH
    return new Node;
#else
    return new ShapedNode<Node>(fixedShapeAttributes);
#endif
}

void* Node::createDeformable() {
#ifdef BD_FILLED_CUBE_RESEARCH
    return deformMatrix.isNull() ? creator() : new MatrixNode(deformMatrix);
#else
    return new ShapedNode<MatrixNode>(deformableShapeAttributes, deformMatrix);
#endif
}

void* Node::createSimple() { return new Node; }
void* Node::createDeformableSimple() { return new MatrixNode(simpleDeformMatrix); }

MStatus Node::initializeFixed() {
#ifdef BD_FILLED_CUBE_RESEARCH
    return MS::kSuccess;
#else
    return fixedShapeAttributes.initialize(false);
#endif
}

MStatus Node::initializeDeformable() {
#ifdef BD_FILLED_CUBE_RESEARCH
    if (!researchSetting("BD_FILLED_CUBE_MATRIX", "1")) {
        deformMatrix = MObject::kNullObj;
        return MS::kSuccess;
    }
#else
    const auto shapeStatus = deformableShapeAttributes.initialize(false);
    if (!shapeStatus) return shapeStatus;
#endif
    const auto status = fixedCube::createDeformMatrixAttribute(deformMatrix);
    return status ? addAttribute(deformMatrix) : status;
}

MStatus Node::initializeSimple() { return MS::kSuccess; }
MStatus Node::initializeDeformableSimple() {
    const auto status = fixedCube::createDeformMatrixAttribute(simpleDeformMatrix);
    return status ? addAttribute(simpleDeformMatrix) : status;
}

void Node::postConstructor() {
    MPxLocatorNode::postConstructor();
    hideLocatorPositionAndScale(thisMObject());
}

const MatrixNode* matrixNode(const MObject& object) {
#ifdef BD_FILLED_CUBE_RESEARCH
    if (deformMatrix.isNull()) return nullptr;
#endif
    return dynamic_cast<const MatrixNode*>(MFnDependencyNode(object).userNode());
}

bool hasDeformMatrix(const MObject& object) { return matrixNode(object) != nullptr; }

const std::atomic<std::uint64_t>* matrixRevision(const MObject& object) {
    const auto* node = matrixNode(object);
    return node ? &node->revision : nullptr;
}

MMatrix localMatrix(const MObject& object) {
    const auto* node = matrixNode(object);
    return node ? node->matrix() : MMatrix::identity;
}

MMatrix localMatrix(const MatrixNode& node, MatrixSample& sample) { return node.matrix(&sample); }

bool isCurrent(const MatrixNode& node, const MatrixSample& sample) {
    return sample.revision == node.revision.load(std::memory_order_acquire) &&
        (!sample.time || (MDGContext::current().isNormal() && MAnimControl::currentTime() == *sample.time));
}

const ShapeNodeState* shapeNode(const MObject& object) {
#ifdef BD_FILLED_CUBE_RESEARCH
    (void)object;
    return nullptr;
#else
    const auto* node = dynamic_cast<const Node*>(MFnDependencyNode(object).userNode());
    return node ? node->shapeState() : nullptr;
#endif
}

std::uint64_t shapeRevision(const ShapeNodeState& shape) {
#ifdef BD_FILLED_CUBE_RESEARCH
    (void)shape;
    return 0;
#else
    return shape.revision();
#endif
}

bool readGeometry(const ShapeNodeState& shape, ShapeSample& sample) {
#ifdef BD_FILLED_CUBE_RESEARCH
    (void)shape;
    (void)sample;
    return false;
#else
    return shape.sample(sample);
#endif
}

bool needsDrawSettingsUpdate(const ShapeNodeState& shape, std::uint64_t appliedStamp) {
#ifdef BD_FILLED_CUBE_RESEARCH
    (void)shape;
    (void)appliedStamp;
    return false;
#else
    const auto current = shape.drawStamp();
    return current != appliedStamp || (current & ShapeNodeState::drawInputMask) != 0;
#endif
}

bool drawSettingsStampIsCurrent(const ShapeNodeState& shape, std::uint64_t sampledStamp) {
#ifdef BD_FILLED_CUBE_RESEARCH
    (void)shape;
    (void)sampledStamp;
    return true;
#else
    return shape.drawStamp() == sampledStamp;
#endif
}

bool readDrawSettings(const ShapeNodeState& shape, DrawSettingsSample& sample) {
#ifdef BD_FILLED_CUBE_RESEARCH
    (void)shape;
    (void)sample;
    return false;
#else
    return shape.readDrawSettings(sample);
#endif
}

MBoundingBox bounds(const MMatrix& local) {
    auto box = fixedCube::bounds();
    box.transformUsing(local);
    return box;
}

MBoundingBox Node::boundingBox() const {
    return fixedCube::bounds();
}

void Node::getCacheSetup(const MEvaluationNode& evaluation, MNodeCacheDisablingInfo& disabling,
    MNodeCacheSetupInfo& setup, MObjectArray& monitored) const {
    MPxLocatorNode::getCacheSetup(evaluation, disabling, setup, monitored);
    setup.setPreference(MNodeCacheSetupInfo::kWantToCacheByDefault, true);
}
}
