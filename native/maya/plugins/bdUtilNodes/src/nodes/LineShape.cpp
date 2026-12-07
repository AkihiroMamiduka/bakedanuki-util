#include "bdUtilNodes/nodes/LineShape.h"
#include "bdUtilNodes/draw/CubeDisplayColor.h"
#include "bdUtilNodes/draw/FilledCubeDraw.h"
#include "bdUtilNodes/nodes/CubeDeformEvaluation.h"
#include "bdUtilNodes/nodes/LineAdjustment.h"
#include "bdUtilNodes/nodes/LocatorChannelBox.h"
#include "DeformableCubeDisplayStateCache.h"
#include "LineDrawSettings.h"

#include <atomic>
#include <cstdint>
#include <cstring>
#include <memory>
#include <mutex>
#include <optional>
#include <utility>

#include <maya/MBoundingBox.h>
#include <maya/MCacheSchema.h>
#include <maya/MDagPath.h>
#include <maya/MFnDependencyNode.h>
#include <maya/MFrameContext.h>
#include <maya/MHWGeometry.h>
#include <maya/MMatrix.h>
#include <maya/MNodeCacheSetupInfo.h>
#include <maya/MPxGeometryOverride.h>
#include <maya/MPxLocatorNode.h>
#include <maya/MPxSubSceneOverride.h>
#include <maya/MPlug.h>
#include <maya/MSelectionMask.h>
#include <maya/MViewport2Renderer.h>

namespace bdUtilNodes::lineShape {

const ShapeType fixed{"bdCtrlShp_Line", MTypeId(0x00142725), "drawdb/geometry/bdCtrlShp_Line"};
const ShapeType deformable{"bdCtrlShp_DeformableLine", MTypeId(0x00142726),
    "drawdb/subscene/bdCtrlShp_DeformableLine"};
const MString registrant("bdLineShape");

namespace {
using namespace MHWRender;
using filledCube::DisplayState;
using fixedCube::DrawSettings;
namespace displayCache = bdUtilNodes::deformableCubeDisplay;

constexpr float points[][3] = {{-0.5f, 0.0f, 0.0f}, {0.5f, 0.0f, 0.0f}};
constexpr unsigned int indices[] = {0, 1};
const MString lineItemName("bdLine");
const MString fillStrokeItemName("bdLineFillStroke");
const MString faceItemName("bdLineFace");
LineAttributes fixedAttributes;
LineAttributes deformableAttributes;
DrawAttributes fixedDrawAttributes;
DrawAttributes deformableDrawAttributes;

MBoundingBox stockBounds() {
    return MBoundingBox(MPoint(-0.5, 0.0, 0.0), MPoint(0.5, 0.0, 0.0));
}

MSelectionMask selectionMask(bool selectable) {
    return selectable ? MSelectionMask(MSelectionMask::kSelectLocators) : MSelectionMask();
}

class LineNode : public MPxLocatorNode {
public:
    bool isBounded() const override { return true; }
    MBoundingBox boundingBox() const override { return stockBounds(); }
    MSelectionMask getShapeSelectionMask() const override { return selectionMask(true); }

    void getCacheSetup(
        const MEvaluationNode& evaluationNode,
        MNodeCacheDisablingInfo& disablingInfo,
        MNodeCacheSetupInfo& setupInfo,
        MObjectArray& monitoredAttributes
    ) const override {
        MPxLocatorNode::getCacheSetup(evaluationNode, disablingInfo, setupInfo, monitoredAttributes);
        setupInfo.setPreference(MNodeCacheSetupInfo::kWantToCacheByDefault, true);
    }
};

struct StaticShapeSample {
    std::shared_ptr<const StaticGeometry> geometry;
    std::uint64_t revision = 0;
};

struct DrawSample {
    DrawSettings values;
    std::uint64_t revision = 0;
};

bool isFill(std::uint64_t style) { return (style & 1) != 0; }

class AdjustableLineNode : public LineNode {
public:
    AdjustableLineNode(const LineAttributes& attributes, const DrawAttributes& drawAttributes, bool usesGeometryOverride)
        : attributes_(attributes), drawAttributes_(drawAttributes), usesGeometryOverride_(usesGeometryOverride) {}

    void postConstructor() override {
        LineNode::postConstructor();
        hideLocatorPositionAndScale(thisMObject());
        attributes_.lockSeparators(thisMObject());
        MPlug(thisMObject(), drawAttributes_.separator).setLocked(true);
    }

    void copyInternalData(MPxNode* source) override {
        LineNode::copyInternalData(source);
        geometryRevision_.fetch_add(1, std::memory_order_release);
        drawRevision_.fetch_add(1, std::memory_order_release);
        if (const auto* original = dynamic_cast<const AdjustableLineNode*>(source))
            setFill(isFill(original->styleRevision()));
    }

    bool setInternalValue(const MPlug& plug, const MDataHandle& data) override {
        const auto attribute = plug.attribute();
        if (attribute == drawAttributes_.drawStyle) {
            setFill(data.asShort() == 1);
            return false;
        }
        if (const auto input = drawAttributes_.input(attribute)) {
            // 接続値を読み取る間は次の描画更新を要求しない。
            if (!(connectedDrawInputs_.load(std::memory_order_relaxed) & input)) dirtyDraw();
            return false;
        }
        if (!attributes_.contains(attribute)) return LineNode::setInternalValue(plug, data);
        geometryRevision_.fetch_add(1, std::memory_order_release);
        MRenderer::setGeometryDrawDirty(thisMObject(), usesGeometryOverride_);
        return false;
    }

    MStatus legalConnection(const MPlug& plug, const MPlug& other, bool asSrc, bool& isLegal) const override {
        if (!asSrc && (plug.attribute() == drawAttributes_.drawStyle || attributes_.contains(plug.attribute()))) {
            isLegal = false;
            return MS::kSuccess;
        }
        return LineNode::legalConnection(plug, other, asSrc, isLegal);
    }

    MStatus connectionMade(const MPlug& plug, const MPlug& other, bool asSrc) override {
        if (!asSrc) setDrawConnection(plug.attribute(), true);
        return LineNode::connectionMade(plug, other, asSrc);
    }

    MStatus connectionBroken(const MPlug& plug, const MPlug& other, bool asSrc) override {
        if (!asSrc) setDrawConnection(plug.attribute(), false);
        return LineNode::connectionBroken(plug, other, asSrc);
    }

    void configCache(const MEvaluationNode& evaluation, MCacheSchema& schema) const override {
        LineNode::configCache(evaluation, schema);
        drawAttributes_.configCache(connectedDrawInputs_.load(std::memory_order_acquire), schema);
    }

    std::uint64_t styleRevision() const { return style_.load(std::memory_order_acquire); }

    bool needsDrawUpdate(std::uint64_t applied) const {
        return drawRevision_.load(std::memory_order_acquire) != applied ||
            connectedDrawInputs_.load(std::memory_order_acquire) != 0;
    }

    bool readDrawSettings(DrawSample& sample) const {
        const auto revision = drawRevision_.load(std::memory_order_acquire);
        const auto inputs = revision != sample.revision ? DrawAttributes::all :
            connectedDrawInputs_.load(std::memory_order_acquire);
        if (!inputs) return false;
        auto values = sample.values;
        if (!drawAttributes_.read(thisMObject(), inputs, values)) return false;
        sample = {values, revision};
        return true;
    }

    std::uint64_t geometryRevision() const { return geometryRevision_.load(std::memory_order_acquire); }

    StaticShapeSample geometry(std::uint64_t revision, bool fill) const {
        if (defaultRevisions_[fill].load(std::memory_order_acquire) == revision) return {nullptr, revision};
        const std::lock_guard<std::mutex> lock(geometryMutex_);
        auto& shape = shapes_[fill];
        if (shape.revision != revision) {
            std::shared_ptr<const StaticGeometry> next;
            if (attributes_.read(thisMObject(), next, fill) && geometryRevision() == revision) {
                shape = {std::move(next), revision};
                if (!shape.geometry) defaultRevisions_[fill].store(revision, std::memory_order_release);
            }
        }
        return shape;
    }

    MBoundingBox boundingBox() const override {
        const auto shape = geometry(geometryRevision(), isFill(styleRevision())).geometry;
        return shape ? shape->bounds : stockBounds();
    }

private:
    void dirtyDraw() {
        drawRevision_.fetch_add(1, std::memory_order_release);
        MRenderer::setGeometryDrawDirty(thisMObject(), false);
    }

    void setDrawConnection(const MObject& attribute, bool connected) {
        const auto input = drawAttributes_.input(attribute);
        if (!input) return;
        if (connected) connectedDrawInputs_.fetch_or(input, std::memory_order_release);
        else connectedDrawInputs_.fetch_and(~input, std::memory_order_release);
        dirtyDraw();
    }

    void setFill(bool fill) {
        auto style = style_.load(std::memory_order_relaxed);
        while (isFill(style) != fill) {
            const auto next = ((style & ~std::uint64_t{1}) + 2) | static_cast<std::uint64_t>(fill);
            if (style_.compare_exchange_weak(style, next, std::memory_order_release, std::memory_order_relaxed)) {
                MRenderer::setGeometryDrawDirty(thisMObject(), false);
                return;
            }
        }
    }

    const LineAttributes& attributes_;
    const DrawAttributes& drawAttributes_;
    const bool usesGeometryOverride_;
    std::atomic<std::uint64_t> geometryRevision_{1};
    std::atomic<std::uint64_t> style_{0};
    std::atomic<std::uint64_t> drawRevision_{1};
    std::atomic<unsigned int> connectedDrawInputs_{0};
    mutable std::atomic<std::uint64_t> defaultRevisions_[2] = {{0}, {0}};
    mutable std::mutex geometryMutex_;
    mutable StaticShapeSample shapes_[2];
};

class DeformableLineNode final : public AdjustableLineNode {
public:
    DeformableLineNode() : AdjustableLineNode(deformableAttributes, deformableDrawAttributes, false) {}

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
        if (const auto status = deformableAttributes.initialize(); !status) return status;
        if (const auto status = deformableDrawAttributes.initialize(); !status) return status;
        const auto status = fixedCube::createDeformMatrixAttribute(matrixAttribute_);
        return status ? addAttribute(matrixAttribute_) : status;
    }

    void copyInternalData(MPxNode* source) override {
        AdjustableLineNode::copyInternalData(source);
        matrixRevision_.fetch_add(1, std::memory_order_release);
    }

    MStatus setDependentsDirty(const MPlug& plug, MPlugArray& affected) override {
        if (plug.attribute() == matrixAttribute_) matrixRevision_.fetch_add(1, std::memory_order_release);
        return LineNode::setDependentsDirty(plug, affected);
    }

    MStatus postEvaluation(const MDGContext& context, const MEvaluationNode& evaluation,
        PostEvaluationType type) override {
        return fixedCube::evaluateDeformMatrix(
            context, evaluation, type, matrixAttribute_, connected_, evaluated_, matrixRevision_,
            [&] { return LineNode::postEvaluation(context, evaluation, type); },
            [&] { return forceCache(); }
        );
    }

    bool setInternalValue(const MPlug& plug, const MDataHandle& data) override {
        if (plug.attribute() != matrixAttribute_) return AdjustableLineNode::setInternalValue(plug, data);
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
        return AdjustableLineNode::connectionMade(plug, other, asSrc);
    }

    MStatus connectionBroken(const MPlug& plug, const MPlug& other, bool asSrc) override {
        if (!asSrc && plug.attribute() == matrixAttribute_) updateConnection(false);
        return AdjustableLineNode::connectionBroken(plug, other, asSrc);
    }

    void configCache(const MEvaluationNode& evaluation, MCacheSchema& schema) const override {
        AdjustableLineNode::configCache(evaluation, schema);
        if (connected_.load(std::memory_order_acquire)) {
            const auto status = schema.add(matrixAttribute_);
            if (!status) status.perror("Could not cache deformMatrix");
        }
    }

    MBoundingBox boundingBox() const override {
        const auto shape = geometry(geometryRevision(), isFill(styleRevision())).geometry;
        const auto revision = matrixRevision_.load(std::memory_order_acquire);
        if (identityRevision_.load(std::memory_order_acquire) == revision)
            return shape ? shape->bounds : stockBounds();
        const auto sample = readMatrix(revision);
        if (sample.identity) return shape ? shape->bounds : stockBounds();

        MBoundingBox box;
        if (shape) {
            if (shape->positions.empty()) return shape->bounds;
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

MObject DeformableLineNode::matrixAttribute_;

enum class ItemKind { line, fillStroke, face };

const MString& itemName(ItemKind kind) {
    if (kind == ItemKind::face) return faceItemName;
    return kind == ItemKind::fillStroke ? fillStrokeItemName : lineItemName;
}

MRenderItem* createItem(ItemKind kind) {
    const bool stroke = kind != ItemKind::face;
    auto* item = MRenderItem::Create(itemName(kind), MRenderItem::NonMaterialSceneItem,
        stroke ? MGeometry::kLines : MGeometry::kTriangles);
    if (item) {
        filledCube::configureItem(*item, stroke);
        item->setDrawMode(MGeometry::kAll);
    }
    return item;
}

template<class Buffer, class Value, unsigned int Count>
bool writeBuffer(Buffer& buffer, const Value (&data)[Count]) {
    auto* values = buffer.acquire(Count, true);
    if (!values) return false;
    std::memcpy(values, data, sizeof(data));
    buffer.commit(values);
    return true;
}

bool writePositions(MVertexBuffer& buffer, const StaticGeometry* shape) {
    if (!shape) return writeBuffer(buffer, points);
    auto* values = static_cast<float*>(buffer.acquire(static_cast<unsigned int>(shape->positions.size()), true));
    if (!values) return false;
    float* next = values;
    for (const auto& point : shape->positions) {
        *next++ = static_cast<float>(point.x);
        *next++ = static_cast<float>(point.y);
        *next++ = static_cast<float>(point.z);
    }
    buffer.commit(values);
    return true;
}

struct IndexData {
    const unsigned int* source = nullptr;
    unsigned int count = 0;
};

IndexData indicesFor(const StaticGeometry* shape, ItemKind kind) {
    if (shape) {
        const auto& source = kind == ItemKind::face ? shape->triangles : shape->indices;
        return {source.data(), static_cast<unsigned int>(source.size())};
    }
    if (kind == ItemKind::face) return {};
    return {indices, sizeof(indices) / sizeof(indices[0])};
}

bool writeIndices(MIndexBuffer& buffer, IndexData data) {
    auto* values = buffer.acquire(data.count, true);
    if (!values) return false;
    std::memcpy(values, data.source, data.count * sizeof(*data.source));
    buffer.commit(values);
    return true;
}

struct GeometryAdjustment {
    const AdjustableLineNode* node = nullptr;
    std::atomic<std::uint64_t> revision{0};
    std::shared_ptr<const StaticGeometry> geometry;
    std::atomic<std::uint64_t> style{0};
    std::atomic<std::uint64_t> renderedStyle{0};
    std::atomic<std::uint64_t> renderedDraw{0};
    DrawSample draw;
};

class GeometryOverride final : public MPxGeometryOverride {
public:
    explicit GeometryOverride(const MObject& object) : MPxGeometryOverride(object) {
        adjustment_.node = static_cast<AdjustableLineNode*>(MFnDependencyNode(object).userNode());
    }

    DrawAPI supportedDrawAPIs() const override { return kAllDevices; }
    bool supportsEvaluationManagerParallelUpdate() const override { return true; }
    bool supportsVP2CustomCaching() const override { return false; }
    bool requiresGeometryUpdate() const override {
        if (const auto* node = adjustment_.node) {
            if (node->styleRevision() != adjustment_.renderedStyle.load(std::memory_order_acquire) ||
                node->needsDrawUpdate(adjustment_.renderedDraw.load(std::memory_order_acquire))) return true;
        }
        return needsBuffers();
    }
    bool isStreamDirty(const MVertexBufferDescriptor&) override { return needsBuffers(); }
    bool isIndexingDirty(const MRenderItem&) override { return needsBuffers(); }
    void updateDG() override {
        const auto* node = adjustment_.node;
        if (!node) return;
        node->readDrawSettings(adjustment_.draw);
        const auto style = node->styleRevision();
        const bool styleChanged = adjustment_.style.load(std::memory_order_relaxed) != style;
        const auto revision = node->geometryRevision();
        if (!styleChanged && adjustment_.revision.load(std::memory_order_relaxed) == revision) return;
        auto next = node->geometry(revision, isFill(style));
        if (next.revision != revision) return;
        if (styleChanged || next.geometry != adjustment_.geometry) {
            adjustment_.geometry = std::move(next.geometry);
            buffersDirty_.store(true, std::memory_order_relaxed);
        }
        adjustment_.revision.store(revision, std::memory_order_release);
        adjustment_.style.store(style, std::memory_order_release);
    }
    void cleanUp() override {}

    void updateRenderItems(const MDagPath& path, MRenderItemList& items) override {
        const auto status = MGeometryUtilities::displayStatus(path);
        const auto display = filledCube::displayState(path, true, status);
        const auto dormant = cubeDisplay::selected(status)
            ? filledCube::displayState(path, false, status).color : display.color;
        const auto style = adjustment_.style.load(std::memory_order_acquire);
        const bool fill = isFill(style);
        if (style != adjustment_.renderedStyle.load(std::memory_order_relaxed)) {
            if (fill) {
                if (!removeItem(items, ItemKind::line)) return;
            } else if (!removeItem(items, ItemKind::face) || !removeItem(items, ItemKind::fillStroke)) {
                return;
            }
        }
        const auto* shape = adjustment_.geometry.get();
        const auto update = [&](ItemKind kind) {
            if (!indicesFor(shape, kind).count) return removeItem(items, kind);
            return updateItem(items, kind, display, dormant, adjustment_.draw.values);
        };
        const bool ready = fill ? update(ItemKind::face) && update(ItemKind::fillStroke) : update(ItemKind::line);
        if (ready) {
            adjustment_.renderedStyle.store(style, std::memory_order_release);
            adjustment_.renderedDraw.store(adjustment_.draw.revision, std::memory_order_release);
        }
    }

    void populateGeometry(const MGeometryRequirements& requirements, const MRenderItemList& items,
        MGeometry& geometry) override {
        const auto* shape = adjustment_.geometry.get();
        const bool fill = isFill(adjustment_.style.load(std::memory_order_acquire));
        if (shape && shape->indices.empty() && (!fill || shape->triangles.empty())) {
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
        const auto bind = [&](ItemKind kind) {
            const int index = items.indexOf(itemName(kind));
            if (index < 0) return true;
            const auto* item = items.itemAt(index);
            const auto data = indicesFor(shape, kind);
            auto* buffer = item && data.count ? geometry.createIndexBuffer(MGeometry::kUnsignedInt32) : nullptr;
            return buffer && writeIndices(*buffer, data) && item->associateWithIndexBuffer(buffer);
        };
        if (fill ? !bind(ItemKind::face) || !bind(ItemKind::fillStroke) : !bind(ItemKind::line)) return;
        buffersDirty_.store(false, std::memory_order_relaxed);
    }

private:
    bool needsBuffers() const {
        if (const auto* node = adjustment_.node) {
            if (adjustment_.revision.load(std::memory_order_acquire) != node->geometryRevision() ||
                adjustment_.style.load(std::memory_order_acquire) != node->styleRevision()) return true;
        }
        return buffersDirty_.load(std::memory_order_relaxed);
    }

    static bool removeItem(MRenderItemList& items, ItemKind kind) {
        const int index = items.indexOf(itemName(kind));
        if (index < 0 || items.removeAt(index)) return true;
        if (auto* item = items.itemAt(index)) item->enable(false);
        return false;
    }

    bool updateItem(MRenderItemList& items, ItemKind kind, const DisplayState& display,
        const MColor& dormant, const DrawSettings& settings) {
        const int index = items.indexOf(itemName(kind));
        auto* item = index >= 0 ? items.itemAt(index) : nullptr;
        if (!item) {
            item = createItem(kind);
            if (!item) return false;
            if (!items.append(item)) {
                MRenderItem::Destroy(item);
                return false;
            }
            buffersDirty_.store(true, std::memory_order_relaxed);
        }
        if (item->isDrawLast() != settings.drawOnTop) item->setDrawLast(settings.drawOnTop);
        const bool drawable = settings.transparency < 1.0f;
        const bool show = display.visible && drawable;
        item->setSelectionMask(selectionMask(display.selectable && drawable));
        item->setHideOnPlayback(display.hideOnPlayback);
        auto color = display.color;
        auto alternate = dormant;
        if (settings.transparency > 0.0f) {
            color = cubeDisplay::withTransparency(color, settings.transparency);
            alternate = cubeDisplay::withTransparency(alternate, settings.transparency);
        }
        const bool ready = !show || filledCube::setItemShader(*item, color, kind != ItemKind::face, false,
            &alternate, kind == ItemKind::line ? settings.lineWidth : 1.0f);
        item->enable(show && ready);
        return ready;
    }

    GeometryAdjustment adjustment_;
    std::atomic<bool> buffersDirty_{true};
};

struct Buffers {
    Buffers(const MRenderer& renderer, std::shared_ptr<const StaticGeometry> shape)
        : renderer(&renderer), shaderManager(renderer.getShaderManager()), api(renderer.drawAPI()),
          positions(MVertexBufferDescriptor("", MGeometry::kPosition, MGeometry::kFloat, 3)),
          edges(MGeometry::kUnsignedInt32), geometry(std::move(shape)) {}

    bool matches(const MRenderer* current) const {
        return current && renderer == current && shaderManager == current->getShaderManager() &&
            api == current->drawAPI();
    }

    const MRenderer* renderer;
    const MShaderManager* shaderManager;
    const DrawAPI api;
    MVertexBuffer positions;
    MIndexBuffer edges;
    std::shared_ptr<const StaticGeometry> geometry;
    std::unique_ptr<MIndexBuffer> faces;
    bool hasStrokes = false;
};

std::weak_ptr<Buffers> sharedBuffers;
std::mutex buffersMutex;

std::shared_ptr<Buffers> createBuffers(MRenderer& renderer, const std::shared_ptr<const StaticGeometry>& shape) {
    auto buffers = std::make_shared<Buffers>(renderer, shape);
    if (!writePositions(buffers->positions, shape.get())) return nullptr;
    const auto strokes = indicesFor(shape.get(), ItemKind::line);
    if (strokes.count) {
        if (!writeIndices(buffers->edges, strokes)) return nullptr;
        buffers->hasStrokes = true;
    }
    const auto faces = indicesFor(shape.get(), ItemKind::face);
    if (faces.count) {
        buffers->faces = std::make_unique<MIndexBuffer>(MGeometry::kUnsignedInt32);
        if (!writeIndices(*buffers->faces, faces)) return nullptr;
    }
    return buffers;
}

std::shared_ptr<Buffers> buffersFor(MRenderer* renderer, const std::shared_ptr<const StaticGeometry>& shape) {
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
    const DeformableLineNode* node = nullptr;
    DeformableLineNode::MatrixSample sample;
    StaticShapeSample shape;
    DrawSample draw;
    DrawSettings appliedDraw;
    std::uint64_t style = 0;
    std::uint64_t appliedStyle = 0;
    MUint64 faceId = 0;
    bool drawDirty = false;
    bool mirrored = false;
};

class SubSceneOverride final : public MPxSubSceneOverride {
public:
    explicit SubSceneOverride(const MObject& object) : MPxSubSceneOverride(object), object_(object) {
        deformation_.node = static_cast<DeformableLineNode*>(MFnDependencyNode(object).userNode());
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
        unsigned int expectedItems = 1;
        if (const auto* node = deformation_.node) {
            const auto revision = node->geometryRevision();
            const auto style = node->styleRevision();
            const bool styleChanged = style != deformation_.style;
            if (styleChanged || deformation_.shape.revision != revision) {
                auto next = node->geometry(revision, isFill(style));
                if (next.revision == revision) {
                    deformation_.shape = std::move(next);
                    deformation_.style = style;
                }
            }
            const bool fill = currentFill();
            if (const auto* shape = deformation_.shape.geometry.get()) {
                expectedItems = static_cast<unsigned int>(!shape->indices.empty()) +
                    static_cast<unsigned int>(fill && !shape->triangles.empty());
            }
            if (node->readDrawSettings(deformation_.draw) || styleChanged)
                deformation_.drawDirty = drawChanged(fill);
            if (!expectedItems || deformation_.draw.values.transparency >= 1.0f) {
                pending_.display.visible = false;
                pending_.display.selectable = false;
                return current_.display.visible && container.count() != 0;
            }
            node->applyDeformation(pending_.matrix, deformation_.sample);
            if (deformation_.style != deformation_.appliedStyle || deformation_.drawDirty ||
                (buffers_ && buffers_->geometry != deformation_.shape.geometry)) return true;
        }
        return !ready_ || !(pending_ == current_) || container.count() != expectedItems ||
            !buffers_->matches(MRenderer::theRenderer());
    }

    void update(MSubSceneContainer& container, const MFrameContext&) override {
        if (!pending_.display.visible) {
            disableItems(container);
            current_ = pending_;
            return;
        }

        const auto shape = deformation_.shape.geometry;
        auto* renderer = MRenderer::theRenderer();
        if (!buffers_ || !buffers_->matches(renderer) || buffers_->geometry != shape) {
            auto next = buffersFor(renderer, shape);
            // 描画項目を破棄してから、関連付けていたバッファを解放する。
            container.clear();
            buffers_ = std::move(next);
            ready_ = false;
            if (!buffers_) return;
        }
        if (deformation_.style != deformation_.appliedStyle && container.count() != 0) {
            container.clear();
            ready_ = false;
        }
        const bool rebuild = !ready_ || !current_.display.visible;
        bool applied;
        if (currentFill()) {
            const bool mirrored = buffers_->faces && pending_.matrix.det3x3() < 0.0;
            applied = (!buffers_->faces || updateItem(container, ItemKind::face, *buffers_->faces,
                deformation_.faceId, rebuild, mirrored)) &&
                (!buffers_->hasStrokes || updateItem(container, ItemKind::fillStroke, buffers_->edges,
                    itemId_, rebuild, false));
            if (applied) deformation_.mirrored = mirrored;
        } else {
            applied = updateItem(container, ItemKind::line, buffers_->edges, itemId_, rebuild, false);
        }
        if (!applied) {
            disableItems(container);
            ready_ = false;
            return;
        }
        deformation_.appliedStyle = deformation_.style;
        if (deformation_.drawDirty) {
            deformation_.appliedDraw = deformation_.draw.values;
            deformation_.drawDirty = false;
        }
        current_ = pending_;
        ready_ = true;
    }

    bool getSelectionPath(const MRenderItem&, MDagPath& path) const override {
        path = ready_ && current_.display.selectable ? current_.path : MDagPath();
        if ((deformation_.node && deformation_.appliedStyle != deformation_.node->styleRevision()) ||
            (isFill(deformation_.appliedStyle) && path.isValid() && !path.pop())) path = MDagPath();
        return true;
    }

private:
    bool currentFill() const { return isFill(deformation_.style); }

    bool drawChanged(bool fill) const {
        const auto& next = deformation_.draw.values;
        const auto& applied = deformation_.appliedDraw;
        return next.drawOnTop != applied.drawOnTop || next.transparency != applied.transparency ||
            (!fill && next.lineWidth != applied.lineWidth);
    }

    static void disableItems(MSubSceneContainer& container) {
        if (auto* item = container.find(lineItemName)) item->enable(false);
        if (auto* item = container.find(faceItemName)) item->enable(false);
        if (auto* item = container.find(fillStrokeItemName)) item->enable(false);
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

    bool updateItem(MSubSceneContainer& container, ItemKind kind, MIndexBuffer& indexBuffer,
        MUint64& lastId, bool rebuild, bool mirrored) {
        auto* item = container.find(itemName(kind));
        if (!item) {
            item = createItem(kind);
            if (!item) return false;
            if (!container.add(item)) {
                MRenderItem::Destroy(item);
                return false;
            }
            rebuild = true;
        }
        const auto id = item->InternalObjectId();
        rebuild |= id != lastId;
        if (!applyItem(*item, kind, indexBuffer, rebuild, mirrored)) return false;
        lastId = id;
        return true;
    }

    bool applyItem(MRenderItem& item, ItemKind kind, MIndexBuffer& indexBuffer, bool rebuild, bool mirrored) {
        bool bindGeometry = rebuild;
        bool shaderChanged = rebuild || pending_.display.color != current_.display.color;
        const auto& next = deformation_.draw.values;
        if (deformation_.drawDirty) {
            const auto& applied = deformation_.appliedDraw;
            bindGeometry |= next.drawOnTop != applied.drawOnTop;
            shaderChanged |= next.transparency != applied.transparency ||
                (kind == ItemKind::line && next.lineWidth != applied.lineWidth);
        }
        if (bindGeometry && item.isDrawLast() != next.drawOnTop) item.setDrawLast(next.drawOnTop);
        if (kind == ItemKind::face && mirrored != deformation_.mirrored) shaderChanged = true;
        if (shaderChanged) {
            auto color = pending_.display.color;
            if (next.transparency > 0.0f) color = cubeDisplay::withTransparency(color, next.transparency);
            if (!filledCube::setItemShader(item, color, kind != ItemKind::face, mirrored, nullptr,
                    kind == ItemKind::line ? next.lineWidth : 1.0f)) return false;
        }
        if ((rebuild || pending_.matrix != current_.matrix) && !item.setMatrix(&pending_.matrix)) return false;
        if (bindGeometry) {
            MVertexBufferArray vertices;
            vertices.addBuffer("positions", &buffers_->positions);
            const auto box = buffers_->geometry ? buffers_->geometry->bounds : stockBounds();
            if (!setGeometryForRenderItem(item, vertices, indexBuffer, &box)) return false;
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
    SceneState current_;
    std::shared_ptr<Buffers> buffers_;
    MUint64 itemId_ = 0;
    bool ready_ = false;
    mutable Deformation deformation_;
};

}

void* createFixedNode() { return new AdjustableLineNode(fixedAttributes, fixedDrawAttributes, true); }
MStatus initializeFixedNode() {
    const auto status = fixedAttributes.initialize();
    return status ? fixedDrawAttributes.initialize() : status;
}
void* createDeformableNode() { return new DeformableLineNode; }
MStatus initializeDeformableNode() { return DeformableLineNode::initialize(); }
MPxGeometryOverride* createFixedGeometryOverride(const MObject& object) { return new GeometryOverride(object); }
MPxSubSceneOverride* createDeformableSubSceneOverride(const MObject& object) {
    return new SubSceneOverride(object);
}

void cleanupDrawResources() {
    const std::lock_guard<std::mutex> lock(buffersMutex);
    sharedBuffers.reset();
}

}
