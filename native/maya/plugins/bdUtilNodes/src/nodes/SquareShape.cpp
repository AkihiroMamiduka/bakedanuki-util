#include "bdUtilNodes/nodes/SquareShape.h"
#include "bdUtilNodes/draw/CubeDisplayColor.h"
#include "bdUtilNodes/draw/FilledCubeDraw.h"
#include "bdUtilNodes/nodes/CubeDeformEvaluation.h"
#include "bdUtilNodes/nodes/LocatorChannelBox.h"
#include "bdUtilNodes/nodes/SquareAdjustment.h"
#include "DeformableCubeDisplayStateCache.h"

#include <atomic>
#include <cstdint>
#include <cstring>
#include <iterator>
#include <memory>
#include <mutex>
#include <optional>
#include <type_traits>

#include <maya/MBoundingBox.h>
#include <maya/MCacheSchema.h>
#include <maya/MDagPath.h>
#include <maya/MFnDependencyNode.h>
#include <maya/MFrameContext.h>
#include <maya/MHWGeometry.h>
#include <maya/MNodeCacheSetupInfo.h>
#include <maya/MPxGeometryOverride.h>
#include <maya/MPxLocatorNode.h>
#include <maya/MPxSubSceneOverride.h>
#include <maya/MPlug.h>
#include <maya/MSelectionMask.h>
#include <maya/MViewport2Renderer.h>

namespace bdUtilNodes::squareShape {

const ShapeType fixed{"bdCtrlShp_Square", MTypeId(0x0014272C), "drawdb/geometry/bdCtrlShp_Square"};
const ShapeType deformable{"bdCtrlShp_DeformableSquare", MTypeId(0x0014272D),
    "drawdb/subscene/bdCtrlShp_DeformableSquare"};
const ShapeType simple{"bdCtrlShp_SimpleSquare", MTypeId(0x0014272E),
    "drawdb/geometry/bdCtrlShp_SimpleSquare"};
const ShapeType deformableSimple{"bdCtrlShp_DeformableSimpleSquare", MTypeId(0x0014272F),
    "drawdb/subscene/bdCtrlShp_DeformableSimpleSquare"};
const MString registrant("bdSquareShape");

namespace {
using namespace MHWRender;
using filledCube::DisplayState;
namespace displayCache = bdUtilNodes::deformableCubeDisplay;

constexpr float points[][3] = {
    {-0.5f, 0.0f, -0.5f}, {0.5f, 0.0f, -0.5f}, {0.5f, 0.0f, 0.5f}, {-0.5f, 0.0f, 0.5f},
};
constexpr unsigned int edges[] = {0, 1, 1, 2, 2, 3, 3, 0};
const MString lineItemName("bdSquareLines");
SquareAttributes fixedAttributes;
SquareAttributes deformableAttributes;

MBoundingBox bounds() {
    return MBoundingBox(MPoint(-0.5, 0.0, -0.5), MPoint(0.5, 0.0, 0.5));
}

MSelectionMask selectionMask(bool selectable) {
    return selectable ? MSelectionMask(MSelectionMask::kSelectLocators) : MSelectionMask();
}

class SquareNode : public MPxLocatorNode {
public:
    bool isBounded() const override { return true; }
    MBoundingBox boundingBox() const override { return bounds(); }
    MSelectionMask getShapeSelectionMask() const override { return selectionMask(true); }

    void getCacheSetup(
        const MEvaluationNode& evaluationNode,
        MNodeCacheDisablingInfo& disablingInfo,
        MNodeCacheSetupInfo& setupInfo,
        MObjectArray& monitoredAttributes
    ) const override {
        MPxLocatorNode::getCacheSetup(evaluationNode, disablingInfo, setupInfo, monitoredAttributes);
        // キャッシュ復元時にも親の姿勢をビューポートへ反映する。
        setupInfo.setPreference(MNodeCacheSetupInfo::kWantToCacheByDefault, true);
    }
};

struct StaticShapeSample {
    std::shared_ptr<const StaticGeometry> geometry;
    std::uint64_t revision = 0;
};

class AdjustableSquareNode : public SquareNode {
public:
    AdjustableSquareNode(const SquareAttributes& attributes, bool topologyChanged)
        : attributes_(attributes), topologyChanged_(topologyChanged) {}

    void postConstructor() override {
        SquareNode::postConstructor();
        hideLocatorPositionAndScale(thisMObject());
        attributes_.lockSeparators(thisMObject());
    }

    void copyInternalData(MPxNode* source) override {
        SquareNode::copyInternalData(source);
        geometryRevision_.fetch_add(1, std::memory_order_release);
    }

    bool setInternalValue(const MPlug& plug, const MDataHandle& data) override {
        if (!attributes_.contains(plug.attribute())) return SquareNode::setInternalValue(plug, data);
        geometryRevision_.fetch_add(1, std::memory_order_release);
        MRenderer::setGeometryDrawDirty(thisMObject(), topologyChanged_);
        return false;
    }

    MStatus legalConnection(const MPlug& plug, const MPlug& other, bool asSrc, bool& isLegal) const override {
        if (!asSrc && attributes_.contains(plug.attribute())) {
            isLegal = false;
            return MS::kSuccess;
        }
        return SquareNode::legalConnection(plug, other, asSrc, isLegal);
    }

    std::uint64_t geometryRevision() const { return geometryRevision_.load(std::memory_order_acquire); }

    StaticShapeSample geometry() const {
        const auto revision = geometryRevision();
        if (defaultRevision_.load(std::memory_order_acquire) == revision) return {nullptr, revision};

        const std::lock_guard<std::mutex> lock(geometryMutex_);
        if (geometry_.revision != revision) {
            std::shared_ptr<const StaticGeometry> next;
            if (attributes_.read(thisMObject(), next) && geometryRevision() == revision) {
                geometry_ = {std::move(next), revision};
                if (!geometry_.geometry) defaultRevision_.store(revision, std::memory_order_release);
            }
        }
        return geometry_;
    }

    MBoundingBox boundingBox() const override {
        const auto shape = geometry().geometry;
        return shape ? shape->bounds : bounds();
    }

private:
    const SquareAttributes& attributes_;
    const bool topologyChanged_;
    std::atomic<std::uint64_t> geometryRevision_{1};
    mutable std::atomic<std::uint64_t> defaultRevision_{0};
    mutable std::mutex geometryMutex_;
    mutable StaticShapeSample geometry_;
};

class DeformableSquareNode final : public AdjustableSquareNode {
public:
    DeformableSquareNode() : AdjustableSquareNode(deformableAttributes, false) {}

    struct MatrixSample {
        MatrixSample() = default;
        MatrixSample(const MMatrix& value, std::uint64_t revision, std::optional<MTime> time = {})
            : value(value), revision(revision), time(time), identity(value == MMatrix::identity) {}

        MMatrix value;
        std::uint64_t revision = 0;
        std::optional<MTime> time;
        bool identity = true;
    };

    static MStatus initialize() {
        auto status = deformableAttributes.initialize();
        if (!status) return status;
        status = fixedCube::createDeformMatrixAttribute(matrixAttribute_);
        return status ? addAttribute(matrixAttribute_) : status;
    }

    void copyInternalData(MPxNode* source) override {
        AdjustableSquareNode::copyInternalData(source);
        matrixRevision_.fetch_add(1, std::memory_order_release);
    }

    MStatus setDependentsDirty(const MPlug& plug, MPlugArray& affected) override {
        if (plug.attribute() == matrixAttribute_) matrixRevision_.fetch_add(1, std::memory_order_release);
        return SquareNode::setDependentsDirty(plug, affected);
    }

    MStatus postEvaluation(const MDGContext& context, const MEvaluationNode& evaluation,
        PostEvaluationType type) override {
        return fixedCube::evaluateDeformMatrix(
            context, evaluation, type, matrixAttribute_, connected_, evaluated_, matrixRevision_,
            [&] { return SquareNode::postEvaluation(context, evaluation, type); },
            [&] { return forceCache(); }
        );
    }

    bool setInternalValue(const MPlug& plug, const MDataHandle& data) override {
        if (plug.attribute() != matrixAttribute_) return AdjustableSquareNode::setInternalValue(plug, data);
        const auto revision = matrixRevision_.fetch_add(1, std::memory_order_release) + 1;
        // 接続入力を取得中の再入で、新しい描画を要求しない。
        if (!evaluated_.readActive()) {
            if (connected_.load(std::memory_order_acquire) && MDGContext::current().isNormal())
                evaluated_.stage(data, revision, matrixRevision_);
            MRenderer::setGeometryDrawDirty(thisMObject(), false);
        }
        return false;
    }

    MStatus connectionMade(const MPlug& plug, const MPlug& other, bool asSrc) override {
        if (!asSrc && plug.attribute() == matrixAttribute_) updateConnection(true);
        return SquareNode::connectionMade(plug, other, asSrc);
    }

    MStatus connectionBroken(const MPlug& plug, const MPlug& other, bool asSrc) override {
        if (!asSrc && plug.attribute() == matrixAttribute_) updateConnection(false);
        return SquareNode::connectionBroken(plug, other, asSrc);
    }

    void configCache(const MEvaluationNode& evaluation, MCacheSchema& schema) const override {
        SquareNode::configCache(evaluation, schema);
        if (connected_.load(std::memory_order_acquire)) {
            const auto status = schema.add(matrixAttribute_);
            if (!status) status.perror("Could not cache deformMatrix");
        }
    }

    MBoundingBox boundingBox() const override {
        const auto shape = geometry().geometry;
        const auto revision = matrixRevision_.load(std::memory_order_acquire);
        if (identityRevision_.load(std::memory_order_acquire) == revision) return shape ? shape->bounds : bounds();
        const auto sample = readMatrix(revision);
        if (sample.identity) return shape ? shape->bounds : bounds();

        MBoundingBox box;
        if (shape) {
            for (const auto& point : shape->positions) box.expand(point * sample.value);
        } else {
            for (const auto& point : points) box.expand(MPoint(point[0], point[1], point[2]) * sample.value);
        }
        return box;
    }

    void applyDeformation(MMatrix& world, MatrixSample& sample) const {
        const auto revision = matrixRevision_.load(std::memory_order_acquire);
        if (sample.revision != revision ||
            (sample.time && (!MDGContext::current().isNormal() || MAnimControl::currentTime() != *sample.time))) {
            sample = readMatrix(revision);
        }
        if (!sample.identity) world = sample.value * world;
    }

private:
    void updateConnection(bool connected) {
        connected_.store(connected, std::memory_order_release);
        matrixRevision_.fetch_add(1, std::memory_order_release);
        MRenderer::setGeometryDrawDirty(thisMObject(), false);
    }

    MatrixSample readMatrix(std::uint64_t revision) const {
        const bool connected = connected_.load(std::memory_order_acquire);
        const bool normal = MDGContext::current().isNormal();
        if (normal && !connected) {
            if (identityRevision_.load(std::memory_order_acquire) == revision)
                return {MMatrix::identity, revision};
            const std::lock_guard<std::mutex> lock(matrixMutex_);
            if (staticMatrix_.revision == revision) return staticMatrix_;
        }
        if (normal && connected) {
            if (const auto published = evaluated_.lookup(revision, matrixRevision_))
                return {published->matrix, revision, published->time};
        }
        const auto time = normal && connected ? std::optional<MTime>(MAnimControl::currentTime()) : std::nullopt;

        MMatrix value;
        {
            const fixedCube::EvaluationMatrixCache::ReadScope read(evaluated_, connected);
            MStatus status;
            const auto data = MPlug(thisMObject(), matrixAttribute_).asMObject(&status);
            if (!status || !fixedCube::readAffineMatrix(data, value)) return {};
        }
        // 読み取り中に世代が変わった値は、次の描画へ持ち越さない。
        MatrixSample sample(value, 0, time);
        if (!normal || matrixRevision_.load(std::memory_order_acquire) != revision ||
            (time && MAnimControl::currentTime() != *time)) return sample;
        sample.revision = revision;
        if (!connected) {
            if (sample.identity) {
                identityRevision_.store(revision, std::memory_order_release);
            } else {
                const std::lock_guard<std::mutex> lock(matrixMutex_);
                if (matrixRevision_.load(std::memory_order_acquire) == revision) staticMatrix_ = sample;
            }
        }
        return sample;
    }

    static MObject matrixAttribute_;
    std::atomic<std::uint64_t> matrixRevision_{1};
    std::atomic<bool> connected_{false};
    mutable fixedCube::EvaluationMatrixCache evaluated_;
    mutable std::atomic<std::uint64_t> identityRevision_{0};
    mutable std::mutex matrixMutex_;
    mutable MatrixSample staticMatrix_;
};

MObject DeformableSquareNode::matrixAttribute_;

MRenderItem* createLineItem() {
    auto* item = MRenderItem::Create(lineItemName, MRenderItem::NonMaterialSceneItem, MGeometry::kLines);
    if (!item) return nullptr;
    filledCube::configureItem(*item, true);
    item->setDrawMode(MGeometry::kAll);
    return item;
}

bool hasLines(const StaticGeometry* shape) {
    return !shape || !shape->indices.empty();
}

bool writePositions(MVertexBuffer& buffer, const StaticGeometry* shape = nullptr) {
    const auto count = shape ? shape->positions.size() : std::size(points);
    auto* values = static_cast<float*>(buffer.acquire(static_cast<unsigned int>(count), true));
    if (!values) return false;
    if (shape) {
        auto* destination = values;
        for (const auto& point : shape->positions) {
            *destination++ = static_cast<float>(point.x);
            *destination++ = static_cast<float>(point.y);
            *destination++ = static_cast<float>(point.z);
        }
    } else {
        std::memcpy(values, points, sizeof(points));
    }
    buffer.commit(values);
    return true;
}

bool writeIndices(MIndexBuffer& buffer, const StaticGeometry* shape = nullptr) {
    const auto count = shape ? shape->indices.size() : std::size(edges);
    const auto* source = shape ? shape->indices.data() : edges;
    auto* values = buffer.acquire(static_cast<unsigned int>(count), true);
    if (!values) return false;
    std::memcpy(values, source, count * sizeof(*source));
    buffer.commit(values);
    return true;
}

struct EmptyShapeState {};

struct GeometryAdjustment {
    const AdjustableSquareNode* node = nullptr;
    std::shared_ptr<const StaticGeometry> geometry;
    std::atomic<std::uint64_t> revision{0};
};

template<bool Adjustable = false>
class GeometryOverride final : public MPxGeometryOverride {
public:
    explicit GeometryOverride(const MObject& object) : MPxGeometryOverride(object) {
        if constexpr (Adjustable) {
            adjustment_.node = static_cast<AdjustableSquareNode*>(MFnDependencyNode(object).userNode());
        }
    }
    DrawAPI supportedDrawAPIs() const override { return kAllDevices; }
    bool supportsEvaluationManagerParallelUpdate() const override { return true; }
    bool supportsVP2CustomCaching() const override { return false; }
    bool requiresGeometryUpdate() const override {
        if constexpr (Adjustable) {
            if (adjustment_.node && adjustment_.revision.load(std::memory_order_acquire) != adjustment_.node->geometryRevision())
                return true;
        }
        return buffersDirty_.load(std::memory_order_relaxed);
    }
    bool isStreamDirty(const MVertexBufferDescriptor&) override { return requiresGeometryUpdate(); }
    bool isIndexingDirty(const MRenderItem&) override { return requiresGeometryUpdate(); }
    void updateDG() override {
        if constexpr (Adjustable) {
            const auto revision = adjustment_.revision.load(std::memory_order_relaxed);
            if (!adjustment_.node || revision == adjustment_.node->geometryRevision()) return;
            auto next = adjustment_.node->geometry();
            if (next.geometry != adjustment_.geometry) {
                adjustment_.geometry = std::move(next.geometry);
                buffersDirty_.store(true, std::memory_order_relaxed);
            }
            adjustment_.revision.store(next.revision, std::memory_order_release);
        }
    }
    void cleanUp() override {}

    void updateRenderItems(const MDagPath& path, MRenderItemList& items) override {
        const int index = items.indexOf(lineItemName);
        auto* item = index < 0 ? nullptr : items.itemAt(index);
        if (!hasLines(adjustedGeometry())) {
            if (item) item->enable(false);
            return;
        }
        if (!item) {
            item = createLineItem();
            if (!item) return;
            if (!items.append(item)) {
                MRenderItem::Destroy(item);
                return;
            }
            buffersDirty_.store(true, std::memory_order_relaxed);
        }
        const auto display = filledCube::displayState(path, true);
        const auto dormant = cubeDisplay::selected(MGeometryUtilities::displayStatus(path))
            ? filledCube::displayState(path, false).color : display.color;
        item->setSelectionMask(selectionMask(display.selectable));
        item->setHideOnPlayback(display.hideOnPlayback);
        item->enable(display.visible && filledCube::setItemShader(*item, display.color, true, false, &dormant));
    }

    void populateGeometry(const MGeometryRequirements& requirements, const MRenderItemList& items,
        MGeometry& geometry) override {
        const auto* shape = adjustedGeometry();
        if (!hasLines(shape)) {
            buffersDirty_.store(false, std::memory_order_relaxed);
            return;
        }
        const auto& descriptors = requirements.vertexRequirements();
        for (int i = 0; i < descriptors.length(); ++i) {
            MVertexBufferDescriptor descriptor;
            if (!descriptors.getDescriptor(i, descriptor)) return;
            if (descriptor.semantic() != MGeometry::kPosition) continue;
            if (descriptor.dataType() != MGeometry::kFloat || descriptor.dimension() != 3) return;
            auto* vertices = geometry.createVertexBuffer(descriptor);
            if (!vertices || !writePositions(*vertices, shape)) return;
        }
        const int index = items.indexOf(lineItemName);
        if (index >= 0) {
            const auto* item = items.itemAt(index);
            auto* indices = item ? geometry.createIndexBuffer(MGeometry::kUnsignedInt32) : nullptr;
            if (!indices || !writeIndices(*indices, shape) || !item->associateWithIndexBuffer(indices)) return;
        }
        buffersDirty_.store(false, std::memory_order_relaxed);
    }

private:
    const StaticGeometry* adjustedGeometry() const {
        if constexpr (Adjustable) {
            return adjustment_.geometry.get();
        } else {
            return nullptr;
        }
    }

    std::conditional_t<Adjustable, GeometryAdjustment, EmptyShapeState> adjustment_;
    std::atomic<bool> buffersDirty_{true};
};

struct Buffers {
    Buffers(MRenderer& renderer, std::shared_ptr<const StaticGeometry> shape)
        : renderer(&renderer), manager(renderer.getShaderManager()), api(renderer.drawAPI()),
          positions(MVertexBufferDescriptor("", MGeometry::kPosition, MGeometry::kFloat, 3)),
          indices(MGeometry::kUnsignedInt32), geometry(std::move(shape)) {}

    bool matches(MRenderer* current) const {
        return current && renderer == current && manager == current->getShaderManager() &&
            api == current->drawAPI();
    }

    const MRenderer* renderer;
    const MShaderManager* manager;
    const DrawAPI api;
    MVertexBuffer positions;
    MIndexBuffer indices;
    std::shared_ptr<const StaticGeometry> geometry;
};

std::weak_ptr<Buffers> sharedBuffers;
std::mutex buffersMutex;

std::shared_ptr<Buffers> createBuffers(MRenderer& renderer, const std::shared_ptr<const StaticGeometry>& shape) {
    auto buffers = std::make_shared<Buffers>(renderer, shape);
    if (!writePositions(buffers->positions, shape.get()) || !writeIndices(buffers->indices, shape.get())) return nullptr;
    return buffers;
}

std::shared_ptr<Buffers> buffersFor(MRenderer* renderer, const std::shared_ptr<const StaticGeometry>& shape = {}) {
    if (!renderer || !renderer->getShaderManager()) return nullptr;
    if (shape) return createBuffers(*renderer, shape);
    const std::lock_guard<std::mutex> lock(buffersMutex);
    auto buffers = sharedBuffers.lock();
    if (buffers && buffers->matches(renderer)) return buffers;
    buffers = createBuffers(*renderer, nullptr);
    sharedBuffers = buffers;
    return buffers;
}

struct SceneState {
    MDagPath path;
    MMatrix matrix;
    DisplayState display{};

    bool operator==(const SceneState& other) const {
        return path == other.path && matrix == other.matrix &&
            display.visible == other.display.visible && display.selectable == other.display.selectable &&
            display.hideOnPlayback == other.display.hideOnPlayback && display.color == other.display.color;
    }
};

struct Deformation {
    const DeformableSquareNode* node = nullptr;
    DeformableSquareNode::MatrixSample sample;
    StaticShapeSample shape;
};

template<bool Deformable = false>
class SubSceneOverride final : public MPxSubSceneOverride {
public:
    explicit SubSceneOverride(const MObject& object) : MPxSubSceneOverride(object), object_(object) {
        if constexpr (Deformable) {
            deformation_.node = static_cast<DeformableSquareNode*>(MFnDependencyNode(object).userNode());
        }
    }
    DrawAPI supportedDrawAPIs() const override { return kAllDevices; }

    bool requiresUpdate(const MSubSceneContainer& container, const MFrameContext& frame) const override {
        auto* monitor = displayCache::activeSubSceneDisplayMonitor();
        const auto graph = monitor && monitor->ready() ? monitor->graphRevision() : 0;
        if (readPathAndMatrix(graph)) {
            const auto style = frame.getDisplayStyle();
            const bool highlighting = (style & MFrameContext::kSelectionHighlighting) != 0;
            const auto status = [&] { return MGeometryUtilities::displayStatus(pending_.path); };
            const auto read = [&](DisplayStatus value) {
                return filledCube::displayState(pending_.path, highlighting, value);
            };
            pending_.display = display_.read(monitor, pending_.path, style, status, read);
        } else {
            pending_ = {};
        }
        if (!pending_.display.visible) return current_.display.visible && container.count() != 0;
        if constexpr (Deformable) {
            if (const auto* node = deformation_.node) {
                if (deformation_.shape.revision != node->geometryRevision()) deformation_.shape = node->geometry();
                if (!hasLines(deformation_.shape.geometry.get())) {
                    pending_.display.visible = false;
                    pending_.display.selectable = false;
                    return current_.display.visible && container.count() != 0;
                }
                node->applyDeformation(pending_.matrix, deformation_.sample);
                if (buffers_ && buffers_->geometry != deformation_.shape.geometry) return true;
            }
        }
        return !ready_ || !(pending_ == current_) || container.count() != 1 ||
            !buffers_->matches(MRenderer::theRenderer());
    }

    void update(MSubSceneContainer& container, const MFrameContext&) override {
        auto* item = container.find(lineItemName);
        if (!pending_.display.visible) {
            if (item) item->enable(false);
            current_ = pending_;
            return;
        }
        auto* renderer = MRenderer::theRenderer();
        auto buffers = rendererBuffers(renderer);
        if (!item) {
            item = createLineItem();
            if (!item) return;
            if (!container.add(item)) {
                MRenderItem::Destroy(item);
                return;
            }
            ready_ = false;
        }
        const bool rebuild = !ready_ || !current_.display.visible || buffers_ != buffers ||
            itemId_ != item->InternalObjectId();
        if (!buffers || !applyState(*item, *buffers, rebuild)) {
            item->enable(false);
            ready_ = false;
            return;
        }
        buffers_ = std::move(buffers);
        itemId_ = item->InternalObjectId();
        current_ = pending_;
        ready_ = true;
    }

    bool getSelectionPath(const MRenderItem&, MDagPath& path) const override {
        path = ready_ && current_.display.selectable ? current_.path : MDagPath();
        return true;
    }

private:
    std::shared_ptr<Buffers> rendererBuffers(MRenderer* renderer) const {
        if constexpr (Deformable) {
            const auto& shape = deformation_.shape.geometry;
            return buffers_ && buffers_->geometry == shape && buffers_->matches(renderer)
                ? buffers_ : buffersFor(renderer, shape);
        } else {
            return buffers_ && buffers_->matches(renderer) ? buffers_ : buffersFor(renderer);
        }
    }

    bool readPathAndMatrix(std::uint64_t graph) const {
        MStatus status;
        // DAG の構成が同じ間はパスを再利用し、親行列はフレームごとに取得する。
        if (graph != 0 && graph == pathRevision_) {
            pending_.matrix = pending_.path.inclusiveMatrix(&status);
            if (status) return true;
        }
        pathRevision_ = 0;
        if (!MDagPath::getAPathTo(object_, pending_.path)) return false;
        pending_.matrix = pending_.path.inclusiveMatrix(&status);
        if (!status) return false;
        pathRevision_ = graph;
        return true;
    }

    bool applyState(MRenderItem& item, Buffers& buffers, bool rebuild) {
        if ((rebuild || pending_.display.color != current_.display.color) &&
            !filledCube::setItemShader(item, pending_.display.color, true, false)) return false;
        if ((rebuild || pending_.matrix != current_.matrix) && !item.setMatrix(&pending_.matrix)) return false;
        if (rebuild) {
            MVertexBufferArray vertices;
            vertices.addBuffer("positions", &buffers.positions);
            const auto box = buffers.geometry ? buffers.geometry->bounds : bounds();
            if (!setGeometryForRenderItem(item, vertices, buffers.indices, &box)) return false;
        }
        if (rebuild || pending_.display.selectable != current_.display.selectable)
            item.setSelectionMask(selectionMask(pending_.display.selectable));
        if (rebuild || pending_.display.hideOnPlayback != current_.display.hideOnPlayback)
            item.setHideOnPlayback(pending_.display.hideOnPlayback);
        if (!item.isEnabled()) item.enable(true);
        return true;
    }

    MObject object_;
    mutable SceneState pending_;
    mutable displayCache::DisplayCache<DisplayState> display_;
    mutable std::uint64_t pathRevision_ = 0;
    mutable std::conditional_t<Deformable, Deformation, EmptyShapeState> deformation_;
    SceneState current_;
    std::shared_ptr<Buffers> buffers_;
    MUint64 itemId_ = 0;
    bool ready_ = false;
};

}

void* createNode() { return new SquareNode; }
MStatus initializeNode() { return MS::kSuccess; }
void* createFixedNode() { return new AdjustableSquareNode(fixedAttributes, true); }
MStatus initializeFixedNode() { return fixedAttributes.initialize(); }
void* createDeformableNode() { return new DeformableSquareNode; }
MStatus initializeDeformableNode() { return DeformableSquareNode::initialize(); }
MPxGeometryOverride* createGeometryOverride(const MObject& object) { return new GeometryOverride<>(object); }
MPxGeometryOverride* createFixedGeometryOverride(const MObject& object) { return new GeometryOverride<true>(object); }
MPxSubSceneOverride* createSubSceneOverride(const MObject& object) { return new SubSceneOverride<>(object); }
MPxSubSceneOverride* createDeformableSubSceneOverride(const MObject& object) {
    return new SubSceneOverride<true>(object);
}
void cleanupDrawResources() {
    const std::lock_guard<std::mutex> lock(buffersMutex);
    sharedBuffers.reset();
}

}
