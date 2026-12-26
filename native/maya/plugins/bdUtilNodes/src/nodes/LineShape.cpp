#include "bdUtilNodes/nodes/LineShape.h"
#include "bdUtilNodes/draw/CubeDisplayColor.h"
#include "bdUtilNodes/draw/FilledCubeDraw.h"
#include "bdUtilNodes/nodes/CtrlShpLocator.h"
#include "bdUtilNodes/nodes/LineAdjustment.h"
#include "bdUtilNodes/nodes/LocatorChannelBox.h"
#include "DeformableCubeDisplayStateCache.h"
#include "LineDrawSettings.h"
#include "PlanarDeformationNode.h"

#include <atomic>
#include <cstdint>
#include <cstring>
#include <memory>
#include <mutex>
#include <utility>

#include <maya/MBoundingBox.h>
#include <maya/MCacheSchema.h>
#include <maya/MDagPath.h>
#include <maya/MFnDependencyNode.h>
#include <maya/MFrameContext.h>
#include <maya/MHWGeometry.h>
#include <maya/MMatrix.h>
#include <maya/MNodeCacheSetupInfo.h>
#include <maya/MObjectHandle.h>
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
const ShapeType fixedCrossLine{"bdCtrlShp_CrossLine", MTypeId(0x0014272D), "drawdb/geometry/bdCtrlShp_CrossLine"};
const ShapeType deformableCrossLine{"bdCtrlShp_DeformableCrossLine", MTypeId(0x0014272E),
    "drawdb/subscene/bdCtrlShp_DeformableCrossLine"};
const ShapeType fixedCrossLine3Axis{"bdCtrlShp_CrossLine3Axis", MTypeId(0x0014272F),
    "drawdb/geometry/bdCtrlShp_CrossLine3Axis"};
const ShapeType deformableCrossLine3Axis{"bdCtrlShp_DeformableCrossLine3Axis", MTypeId(0x00142730),
    "drawdb/subscene/bdCtrlShp_DeformableCrossLine3Axis"};
const MString registrant("bdLineShape");

namespace {
using namespace MHWRender;
using filledCube::DisplayState;
using fixedCube::DrawSettings;
namespace displayCache = bdUtilNodes::deformableCubeDisplay;

using Position = float[3];
struct Buffers;

struct StockGeometry {
    const Position* positions;
    unsigned int vertexCount;
    const unsigned int* indices;
    unsigned int indexCount;
    MBoundingBox bounds;
    mutable std::weak_ptr<Buffers> sharedBuffers;
};

constexpr Position linePoints[] = {{-0.5f, 0.0f, 0.0f}, {0.5f, 0.0f, 0.0f}};
constexpr unsigned int lineIndices[] = {0, 1};
const StockGeometry lineStock{linePoints, 2, lineIndices, 2,
    MBoundingBox(MPoint(-0.5, 0.0, 0.0), MPoint(0.5, 0.0, 0.0)), {}};

constexpr Position crossLinePoints[] = {{0.0f, 0.0f, 0.0f}, {-0.5f, 0.0f, 0.0f}, {0.5f, 0.0f, 0.0f},
    {0.0f, 0.0f, -0.5f}, {0.0f, 0.0f, 0.5f}};
constexpr unsigned int crossLineIndices[] = {0, 1, 0, 2, 0, 3, 0, 4};
const StockGeometry crossLineStock{crossLinePoints, 5, crossLineIndices, 8,
    MBoundingBox(MPoint(-0.5, 0.0, -0.5), MPoint(0.5, 0.0, 0.5)), {}};

constexpr Position crossLine3AxisPoints[] = {{0.0f, 0.0f, 0.0f}, {-0.5f, 0.0f, 0.0f}, {0.5f, 0.0f, 0.0f},
    {0.0f, -0.5f, 0.0f}, {0.0f, 0.5f, 0.0f}, {0.0f, 0.0f, -0.5f}, {0.0f, 0.0f, 0.5f}};
constexpr unsigned int crossLine3AxisIndices[] = {0, 1, 0, 2, 0, 3, 0, 4, 0, 5, 0, 6};
const StockGeometry crossLine3AxisStock{crossLine3AxisPoints, 7, crossLine3AxisIndices, 12,
    MBoundingBox(MPoint(-0.5, -0.5, -0.5), MPoint(0.5, 0.5, 0.5)), {}};

const MString lineItemName("bdLine");
const MString fillStrokeItemName("bdLineFillStroke");
const MString faceItemName("bdLineFace");
const MString templateStrokeItemName("bdLineTemplateStroke");
const MString templateFaceItemName("bdLineTemplateFace");
LineAttributes fixedAttributes;
LineAttributes deformableAttributes;
LineAttributes fixedCrossLineAttributes(LineKind::crossLine);
LineAttributes deformableCrossLineAttributes(LineKind::crossLine);
LineAttributes fixedCrossLine3AxisAttributes(LineKind::crossLine3Axis);
LineAttributes deformableCrossLine3AxisAttributes(LineKind::crossLine3Axis);
DrawAttributes fixedDrawAttributes;
DrawAttributes deformableDrawAttributes;
DrawAttributes fixedCrossLineDrawAttributes;
DrawAttributes deformableCrossLineDrawAttributes;
DrawAttributes fixedCrossLine3AxisDrawAttributes;
DrawAttributes deformableCrossLine3AxisDrawAttributes;

MSelectionMask selectionMask(bool selectable) {
    return selectable ? MSelectionMask(MSelectionMask::kSelectLocators) : MSelectionMask();
}

class LineNode : public CtrlShpLocator {
public:
    explicit LineNode(const StockGeometry& stock) : stock_(stock) {}
    bool isBounded() const override { return true; }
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

protected:
    const StockGeometry& stock_;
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
    AdjustableLineNode(const StockGeometry& stock, const LineAttributes& attributes, const DrawAttributes& drawAttributes,
        bool usesGeometryOverride)
        : LineNode(stock), attributes_(attributes), drawAttributes_(drawAttributes),
          usesGeometryOverride_(usesGeometryOverride) {}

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

    MBoundingBox boundingBox() const override { return baseBounds(); }

    MBoundingBox baseBounds() const final {
        const auto shape = geometry(geometryRevision(), isFill(styleRevision())).geometry;
        return shape ? shape->bounds : stock_.bounds;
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

template<class AttributeTag = void>
class DeformableLineNode final : public deform::PlanarDeformationNode<AdjustableLineNode, AttributeTag> {
    using Base = deform::PlanarDeformationNode<AdjustableLineNode, AttributeTag>;
public:
    using Base::Base;

    static MStatus initialize(LineAttributes& attributes, DrawAttributes& drawAttributes) {
        if (const auto status = Base::initializeMode("_________"); !status) return status;
        if (const auto status = attributes.initialize(); !status) return status;
        if (const auto status = drawAttributes.initialize(); !status) return status;
        return Base::initializeInputs();
    }

    MBoundingBox boundingBox() const override {
        const auto shape = this->geometry(this->geometryRevision(), isFill(this->styleRevision())).geometry;
        const auto revision = this->deformationRevision();
        const auto& stock = this->stock_;
        if (this->hasIdentityDeformation(revision)) return shape ? shape->bounds : stock.bounds;
        const auto sample = this->readDeformation(revision);
        if (sample.identity) return shape ? shape->bounds : stock.bounds;
        if (shape && shape->positions.empty()) return shape->bounds;
        if (Base::usesScale(sample)) return fixedCube::scaledBounds(shape ? shape->bounds : stock.bounds, sample.value);

        MBoundingBox box;
        if (shape) {
            for (const auto& point : shape->positions) box.expand(point * sample.value);
        } else {
            for (unsigned int i = 0; i < stock.vertexCount; ++i) {
                const auto& point = stock.positions[i];
                box.expand(MPoint(point[0], point[1], point[2]) * sample.value);
            }
        }
        return box;
    }
};

struct CrossLineDeformationAttributes;
using DeformableCrossLineNode = DeformableLineNode<CrossLineDeformationAttributes>;
struct CrossLine3AxisDeformationAttributes;
using DeformableCrossLine3AxisNode = DeformableLineNode<CrossLine3AxisDeformationAttributes>;

enum class ItemKind { line, fillStroke, face, templateStroke, templateFace };

bool isFace(ItemKind kind) { return kind == ItemKind::face || kind == ItemKind::templateFace; }
bool isTemplate(ItemKind kind) { return kind == ItemKind::templateStroke || kind == ItemKind::templateFace; }
bool usesLineWidth(ItemKind kind, bool fill) {
    return kind == ItemKind::line || (kind == ItemKind::templateStroke && !fill);
}

const MString& itemName(ItemKind kind) {
    if (kind == ItemKind::face) return faceItemName;
    if (kind == ItemKind::templateFace) return templateFaceItemName;
    if (kind == ItemKind::templateStroke) return templateStrokeItemName;
    return kind == ItemKind::fillStroke ? fillStrokeItemName : lineItemName;
}

MRenderItem* createItem(ItemKind kind) {
    const bool stroke = !isFace(kind);
    auto* item = MRenderItem::Create(itemName(kind), MRenderItem::NonMaterialSceneItem,
        stroke ? MGeometry::kLines : MGeometry::kTriangles);
    if (item) {
        filledCube::configureItem(*item, stroke);
        item->setDrawMode(MGeometry::kAll);
    }
    return item;
}

bool writePositions(MVertexBuffer& buffer, const StaticGeometry* shape, const StockGeometry& stock) {
    const auto count = shape ? static_cast<unsigned int>(shape->positions.size()) : stock.vertexCount;
    auto* values = static_cast<float*>(buffer.acquire(count, true));
    if (!values) return false;
    if (shape) {
        float* next = values;
        for (const auto& point : shape->positions) {
            *next++ = static_cast<float>(point.x);
            *next++ = static_cast<float>(point.y);
            *next++ = static_cast<float>(point.z);
        }
    } else {
        std::memcpy(values, stock.positions, count * sizeof(Position));
    }
    buffer.commit(values);
    return true;
}

struct IndexData {
    const unsigned int* source = nullptr;
    unsigned int count = 0;
};

IndexData indicesFor(const StaticGeometry* shape, const StockGeometry& stock, ItemKind kind) {
    if (shape) {
        const auto& source = isTemplate(kind)
            ? (isFace(kind) ? shape->templateTriangles : shape->templateIndices)
            : (isFace(kind) ? shape->triangles : shape->indices);
        return {source.data(), static_cast<unsigned int>(source.size())};
    }
    if (isFace(kind) || isTemplate(kind)) return {};
    return {stock.indices, stock.indexCount};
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
    GeometryOverride(const MObject& object, const StockGeometry& stock) : MPxGeometryOverride(object), stock_(stock) {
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
    bool requiresUpdateRenderItems(const MDagPath& path) const override {
        const auto* node = adjustment_.node;
        return (node && node->needsDrawUpdate(adjustment_.renderedDraw.load(std::memory_order_acquire))) ||
            MPxGeometryOverride::requiresUpdateRenderItems(path);
    }
    bool isStreamDirty(const MVertexBufferDescriptor&) override { return needsBuffers(); }
    bool isIndexingDirty(const MRenderItem&) override { return needsBuffers(); }
    void updateDG() override {
        const auto* node = adjustment_.node;
        if (!node) return;
        const bool wasTransparent = adjustment_.draw.values.transparency == 1.0f;
        node->readDrawSettings(adjustment_.draw);
        const bool fullyTransparent = adjustment_.draw.values.transparency == 1.0f;
        // 転送待ちは保持し、完全透過中の繰り返し要求だけを止める。
        if (fullyTransparent != wasTransparent)
            deferGeometryUploads_.store(fullyTransparent, std::memory_order_release);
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
            if (!indicesFor(shape, stock_, kind).count) return removeItem(items, kind);
            return updateItem(items, kind, display, dormant, adjustment_.draw.values, fill);
        };
        bool ready = fill ? update(ItemKind::face) && update(ItemKind::fillStroke) : update(ItemKind::line);
        const bool templateStroke = shape && !shape->templateIndices.empty();
        const bool templateFace = fill && shape && !shape->templateTriangles.empty();
        if (ready && (templateStroke || hasTemplateStroke_)) {
            ready = update(ItemKind::templateStroke);
            if (ready) hasTemplateStroke_ = templateStroke;
        }
        if (ready && (templateFace || hasTemplateFace_)) {
            ready = templateFace ? update(ItemKind::templateFace) : removeItem(items, ItemKind::templateFace);
            if (ready) hasTemplateFace_ = templateFace;
        }
        if (ready) {
            adjustment_.renderedStyle.store(style, std::memory_order_release);
            adjustment_.renderedDraw.store(adjustment_.draw.revision, std::memory_order_release);
        }
    }

    void populateGeometry(const MGeometryRequirements& requirements, const MRenderItemList& items,
        MGeometry& geometry) override {
        const auto* shape = adjustment_.geometry.get();
        const bool fill = isFill(adjustment_.style.load(std::memory_order_acquire));
        if (shape && shape->indices.empty() && shape->templateIndices.empty() &&
            (!fill || (shape->triangles.empty() && shape->templateTriangles.empty()))) {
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
            if (!vertices || !writePositions(*vertices, shape, stock_)) return;
        }
        const auto bind = [&](ItemKind kind) {
            const int index = items.indexOf(itemName(kind));
            if (index < 0) return true;
            const auto* item = items.itemAt(index);
            const auto data = indicesFor(shape, stock_, kind);
            auto* buffer = item && data.count ? geometry.createIndexBuffer(MGeometry::kUnsignedInt32) : nullptr;
            return buffer && writeIndices(*buffer, data) && item->associateWithIndexBuffer(buffer);
        };
        if (fill ? !bind(ItemKind::face) || !bind(ItemKind::fillStroke) : !bind(ItemKind::line)) return;
        if (shape && !shape->templateIndices.empty() && !bind(ItemKind::templateStroke)) return;
        if (fill && shape && !shape->templateTriangles.empty() && !bind(ItemKind::templateFace)) return;
        buffersDirty_.store(false, std::memory_order_relaxed);
    }

private:
    bool needsBuffers() const {
        if (const auto* node = adjustment_.node) {
            if (adjustment_.revision.load(std::memory_order_acquire) != node->geometryRevision() ||
                adjustment_.style.load(std::memory_order_acquire) != node->styleRevision()) return true;
        }
        return buffersDirty_.load(std::memory_order_relaxed) &&
            !deferGeometryUploads_.load(std::memory_order_acquire);
    }

    static bool removeItem(MRenderItemList& items, ItemKind kind) {
        const int index = items.indexOf(itemName(kind));
        if (index < 0 || items.removeAt(index)) return true;
        if (auto* item = items.itemAt(index)) item->enable(false);
        return false;
    }

    bool updateItem(MRenderItemList& items, ItemKind kind, const DisplayState& display,
        const MColor& dormant, const DrawSettings& settings, bool fill) {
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
        const bool templated = isTemplate(kind);
        item->setSelectionMask(selectionMask(display.selectable && drawable && !templated));
        item->setHideOnPlayback(display.hideOnPlayback);
        auto color = display.color;
        auto alternate = dormant;
        if (templated && show) color = alternate = controllerTemplate::displayColor(dormant);
        if (settings.transparency > 0.0f) {
            color = cubeDisplay::withTransparency(color, settings.transparency);
            alternate = cubeDisplay::withTransparency(alternate, settings.transparency);
        }
        const bool ready = !show || filledCube::setItemShader(*item, color, !isFace(kind), false,
            &alternate, usesLineWidth(kind, fill) ? settings.lineWidth : 1.0f);
        item->enable(show && ready);
        return ready;
    }

    const StockGeometry& stock_;
    GeometryAdjustment adjustment_;
    std::atomic<bool> buffersDirty_{true};
    std::atomic<bool> deferGeometryUploads_{false};
    bool hasTemplateStroke_ = false;
    bool hasTemplateFace_ = false;
};

struct TemplateBuffers {
    std::unique_ptr<MIndexBuffer> strokes;
    std::unique_ptr<MIndexBuffer> faces;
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
    std::unique_ptr<TemplateBuffers> templateBuffers;
    bool hasStrokes = false;
};

std::mutex buffersMutex;

std::shared_ptr<Buffers> createBuffers(MRenderer& renderer, const std::shared_ptr<const StaticGeometry>& shape,
    const StockGeometry& stock) {
    auto buffers = std::make_shared<Buffers>(renderer, shape);
    if (!writePositions(buffers->positions, shape.get(), stock)) return nullptr;
    const auto strokes = indicesFor(shape.get(), stock, ItemKind::line);
    if (strokes.count) {
        if (!writeIndices(buffers->edges, strokes)) return nullptr;
        buffers->hasStrokes = true;
    }
    const auto faces = indicesFor(shape.get(), stock, ItemKind::face);
    if (faces.count) {
        buffers->faces = std::make_unique<MIndexBuffer>(MGeometry::kUnsignedInt32);
        if (!writeIndices(*buffers->faces, faces)) return nullptr;
    }
    if (shape && (!shape->templateIndices.empty() || !shape->templateTriangles.empty())) {
        buffers->templateBuffers = std::make_unique<TemplateBuffers>();
        for (const auto kind : {ItemKind::templateStroke, ItemKind::templateFace}) {
            const auto data = indicesFor(shape.get(), stock, kind);
            if (!data.count) continue;
            auto& buffer = isFace(kind) ? buffers->templateBuffers->faces : buffers->templateBuffers->strokes;
            buffer = std::make_unique<MIndexBuffer>(MGeometry::kUnsignedInt32);
            if (!writeIndices(*buffer, data)) return nullptr;
        }
    }
    return buffers;
}

std::shared_ptr<Buffers> buffersFor(MRenderer* renderer, const std::shared_ptr<const StaticGeometry>& shape,
    const StockGeometry& stock) {
    if (!renderer || !renderer->getShaderManager()) return nullptr;
    if (shape) return createBuffers(*renderer, shape, stock);
    const std::lock_guard<std::mutex> lock(buffersMutex);
    auto buffers = stock.sharedBuffers.lock();
    if (buffers && buffers->matches(renderer)) return buffers;
    buffers = createBuffers(*renderer, nullptr, stock);
    stock.sharedBuffers = buffers;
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

template<class DeformableNode>
struct Deformation {
    const DeformableNode* node = nullptr;
    typename DeformableNode::MatrixSample sample;
    StaticShapeSample shape;
    DrawSample draw;
    DrawSettings appliedDraw;
    std::uint64_t style = 0;
    std::uint64_t appliedStyle = 0;
    MUint64 faceId = 0;
    bool drawDirty = false;
    bool mirrored = false;
};

struct TemplateItems {
    void setGeometry(const StaticGeometry* shape, bool fill) {
        const bool strokes = shape && !shape->templateIndices.empty();
        const bool faces = fill && shape && !shape->templateTriangles.empty();
        active = strokes || faces;
        count = shape ? static_cast<unsigned int>(!shape->indices.empty()) +
            (fill && !shape->triangles.empty()) + strokes + faces : 1;
    }

    void readColor(const displayCache::DisplayMonitor* monitor, const MColor& fallback) {
        const auto revision = monitor && monitor->ready() ? monitor->displayRevision() : 0;
        if (!revision || colorRevision != revision) {
            pendingColor = controllerTemplate::displayColor(fallback);
            colorRevision = revision;
        }
    }

    MUint64 strokeId = 0;
    MUint64 faceId = 0;
    std::uint64_t colorRevision = 0;
    MColor pendingColor;
    MColor appliedColor;
    unsigned int count = 1;
    bool active = false;
};

template<class DeformableNode>
class SubSceneOverride final : public MPxSubSceneOverride {
public:
    SubSceneOverride(const MObject& object, const StockGeometry& stock)
        : MPxSubSceneOverride(object), stock_(stock), object_(object) {
        deformation_.node = static_cast<DeformableNode*>(MFnDependencyNode(object).userNode());
    }
    DrawAPI supportedDrawAPIs() const override { return kAllDevices; }

    bool requiresUpdate(const MSubSceneContainer& container, const MFrameContext& frame) const override {
        // 初回描画前に削除されたノードは Undo 履歴に残っていても描画しない
        if (!object_.isValid()) return ready_ || container.count() != 0;
        const auto* node = deformation_.node;
        const bool readDrawEarly = node && deformation_.draw.values.transparency == 1.0f &&
            !current_.display.visible && !current_.display.selectable;
        if (readDrawEarly) {
            if (node->readDrawSettings(deformation_.draw)) deformation_.drawDirty = drawChanged(currentFill());
            if (deformation_.draw.values.transparency == 1.0f && transparentItemsAreCurrent(container, *node)) {
                // 再表示時に、非表示中のパスと変形を読み直す。
                pathRevision_ = 0;
                deformation_.sample.revision = 0;
                pending_.display.visible = pending_.display.selectable = false;
                return false;
            }
        }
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
        if (node) {
            const auto revision = node->geometryRevision();
            const auto style = node->styleRevision();
            const bool styleChanged = style != deformation_.style;
            if (styleChanged || deformation_.shape.revision != revision) {
                auto next = node->geometry(revision, isFill(style));
                if (next.revision == revision) {
                    deformation_.shape = std::move(next);
                    deformation_.style = style;
                    templateItems_.setGeometry(deformation_.shape.geometry.get(), isFill(style));
                }
            }
            const bool fill = currentFill();
            if ((!readDrawEarly && node->readDrawSettings(deformation_.draw)) || styleChanged)
                deformation_.drawDirty = drawChanged(fill);
            if (!templateItems_.count || deformation_.draw.values.transparency >= 1.0f) {
                pending_.display.visible = false;
                pending_.display.selectable = false;
                return current_.display.visible && container.count() != 0;
            }
            node->applyDeformation(pending_.matrix, deformation_.sample);
            if (templateItems_.active) {
                templateItems_.readColor(monitor, pending_.display.color);
                if (templateItems_.pendingColor != templateItems_.appliedColor) return true;
            }
            if (deformation_.style != deformation_.appliedStyle || deformation_.drawDirty ||
                (buffers_ && buffers_->geometry != deformation_.shape.geometry)) return true;
        }
        return !ready_ || !(pending_ == current_) || container.count() != templateItems_.count ||
            !buffers_->matches(MRenderer::theRenderer());
    }

    void update(MSubSceneContainer& container, const MFrameContext&) override {
        // Undo で復帰するときはパス・表示状態・変形を再取得する
        if (!object_.isValid()) {
            container.clear();
            ready_ = false;
            pathRevision_ = 0;
            display_ = {};
            deformation_.sample.revision = 0;
            return;
        }
        if (!pending_.display.visible) {
            disableItems(container);
            current_ = pending_;
            return;
        }

        const auto shape = deformation_.shape.geometry;
        auto* renderer = MRenderer::theRenderer();
        if (!buffers_ || !buffers_->matches(renderer) || buffers_->geometry != shape) {
            auto next = buffersFor(renderer, shape, stock_);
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
        const auto* templated = buffers_->templateBuffers.get();
        const bool fill = currentFill();
        const bool mirrored = fill && (buffers_->faces || (templated && templated->faces)) &&
            pending_.matrix.det3x3() < 0.0;
        bool applied;
        if (fill) {
            applied = (!buffers_->faces || updateItem(container, ItemKind::face, *buffers_->faces,
                deformation_.faceId, rebuild, mirrored)) &&
                (!buffers_->hasStrokes || updateItem(container, ItemKind::fillStroke, buffers_->edges,
                    itemId_, rebuild, false));
        } else {
            applied = !buffers_->hasStrokes ||
                updateItem(container, ItemKind::line, buffers_->edges, itemId_, rebuild, false);
        }
        if (applied && templated) {
            applied = (!templated->faces || updateItem(container, ItemKind::templateFace, *templated->faces,
                templateItems_.faceId, rebuild, mirrored)) &&
                (!templated->strokes || updateItem(container, ItemKind::templateStroke, *templated->strokes,
                    templateItems_.strokeId, rebuild, false));
            if (applied) templateItems_.appliedColor = templateItems_.pendingColor;
        }
        if (!applied) {
            disableItems(container);
            ready_ = false;
            return;
        }
        if (fill) deformation_.mirrored = mirrored;
        deformation_.appliedStyle = deformation_.style;
        if (deformation_.drawDirty) {
            deformation_.appliedDraw = deformation_.draw.values;
            deformation_.drawDirty = false;
        }
        current_ = pending_;
        ready_ = true;
    }

    bool getSelectionPath(const MRenderItem& item, MDagPath& path) const override {
        if (!object_.isValid()) {
            path = MDagPath();
            return true;
        }
        const auto name = item.name();
        if (name == templateStrokeItemName || name == templateFaceItemName) {
            path = MDagPath();
            return true;
        }
        path = ready_ && current_.display.selectable ? current_.path : MDagPath();
        if ((deformation_.node && deformation_.appliedStyle != deformation_.node->styleRevision()) ||
            (isFill(deformation_.appliedStyle) && path.isValid() && !path.pop())) path = MDagPath();
        return true;
    }

private:
    bool currentFill() const { return isFill(deformation_.style); }

    bool transparentItemsAreCurrent(const MSubSceneContainer& container, const DeformableNode& node) const {
        const auto count = container.count();
        if (count == 0) return true;
        if (!ready_ || !buffers_ || !buffers_->matches(MRenderer::theRenderer()) ||
            buffers_->geometry != deformation_.shape.geometry ||
            node.geometryRevision() != deformation_.shape.revision ||
            node.styleRevision() != deformation_.appliedStyle) return false;

        const auto disabled = [&](const MString& name, MUint64 id) {
            const auto* item = container.find(name);
            return item && item->InternalObjectId() == id && !item->isEnabled();
        };
        if (count != templateItems_.count) return false;
        const bool fill = isFill(deformation_.appliedStyle);
        const auto* templated = buffers_->templateBuffers.get();
        return (!templated ||
                ((!templated->faces || disabled(templateFaceItemName, templateItems_.faceId)) &&
                 (!templated->strokes || disabled(templateStrokeItemName, templateItems_.strokeId)))) &&
            (!buffers_->faces || disabled(faceItemName, deformation_.faceId)) &&
            (!buffers_->hasStrokes || disabled(fill ? fillStrokeItemName : lineItemName, itemId_));
    }

    bool drawChanged(bool fill) const {
        const auto& next = deformation_.draw.values;
        const auto& applied = deformation_.appliedDraw;
        return next.drawOnTop != applied.drawOnTop || next.transparency != applied.transparency ||
            (!fill && next.lineWidth != applied.lineWidth);
    }

    void disableItems(MSubSceneContainer& container) const {
        if (auto* item = container.find(lineItemName)) item->enable(false);
        if (auto* item = container.find(faceItemName)) item->enable(false);
        if (auto* item = container.find(fillStrokeItemName)) item->enable(false);
        if (buffers_ && buffers_->templateBuffers) {
            if (auto* item = container.find(templateStrokeItemName)) item->enable(false);
            if (auto* item = container.find(templateFaceItemName)) item->enable(false);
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
        if (!MDagPath::getAPathTo(object_.object(), pending_.path)) return false;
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
        const bool templated = isTemplate(kind);
        const bool face = isFace(kind);
        const bool lineWidth = usesLineWidth(kind, currentFill());
        auto color = templated ? templateItems_.pendingColor : pending_.display.color;
        const auto& appliedColor = templated ? templateItems_.appliedColor : current_.display.color;
        bool shaderChanged = rebuild || color != appliedColor;
        const auto& next = deformation_.draw.values;
        if (deformation_.drawDirty) {
            const auto& applied = deformation_.appliedDraw;
            bindGeometry |= next.drawOnTop != applied.drawOnTop;
            shaderChanged |= next.transparency != applied.transparency ||
                (lineWidth && next.lineWidth != applied.lineWidth);
        }
        if (bindGeometry && item.isDrawLast() != next.drawOnTop) item.setDrawLast(next.drawOnTop);
        if (face && mirrored != deformation_.mirrored) shaderChanged = true;
        if (shaderChanged) {
            if (next.transparency > 0.0f) color = cubeDisplay::withTransparency(color, next.transparency);
            if (!filledCube::setItemShader(item, color, !face, mirrored, nullptr,
                    lineWidth ? next.lineWidth : 1.0f)) return false;
        }
        if ((rebuild || pending_.matrix != current_.matrix) && !item.setMatrix(&pending_.matrix)) return false;
        if (bindGeometry) {
            MVertexBufferArray vertices;
            vertices.addBuffer("positions", &buffers_->positions);
            const auto& box = buffers_->geometry ? buffers_->geometry->bounds : stock_.bounds;
            if (!setGeometryForRenderItem(item, vertices, indexBuffer, &box)) return false;
        }
        if (rebuild || pending_.display.selectable != current_.display.selectable)
            item.setSelectionMask(selectionMask(pending_.display.selectable && !templated));
        if (rebuild || pending_.display.hideOnPlayback != current_.display.hideOnPlayback)
            item.setHideOnPlayback(pending_.display.hideOnPlayback);
        if (!item.isEnabled()) item.enable(true);
        return true;
    }

    const StockGeometry& stock_;
    const MObjectHandle object_;
    mutable SceneState pending_;
    mutable displayCache::DisplayCache<DisplayState> display_;
    mutable std::uint64_t pathRevision_ = 0;
    SceneState current_;
    std::shared_ptr<Buffers> buffers_;
    MUint64 itemId_ = 0;
    bool ready_ = false;
    mutable Deformation<DeformableNode> deformation_;
    mutable TemplateItems templateItems_;
};

}

void* createFixedNode() { return new AdjustableLineNode(lineStock, fixedAttributes, fixedDrawAttributes, true); }
MStatus initializeFixedNode() {
    const auto status = fixedAttributes.initialize();
    return status ? fixedDrawAttributes.initialize() : status;
}
void* createDeformableNode() {
    return new DeformableLineNode<>(lineStock, deformableAttributes, deformableDrawAttributes, false);
}
MStatus initializeDeformableNode() {
    return DeformableLineNode<>::initialize(deformableAttributes, deformableDrawAttributes);
}
MPxGeometryOverride* createFixedGeometryOverride(const MObject& object) { return new GeometryOverride(object, lineStock); }
MPxSubSceneOverride* createDeformableSubSceneOverride(const MObject& object) {
    return new SubSceneOverride<DeformableLineNode<>>(object, lineStock);
}

void* createFixedCrossLineNode() {
    return new AdjustableLineNode(crossLineStock, fixedCrossLineAttributes, fixedCrossLineDrawAttributes, true);
}
MStatus initializeFixedCrossLineNode() {
    const auto status = fixedCrossLineAttributes.initialize();
    return status ? fixedCrossLineDrawAttributes.initialize() : status;
}
void* createDeformableCrossLineNode() {
    return new DeformableCrossLineNode(crossLineStock, deformableCrossLineAttributes, deformableCrossLineDrawAttributes, false);
}
MStatus initializeDeformableCrossLineNode() {
    return DeformableCrossLineNode::initialize(deformableCrossLineAttributes, deformableCrossLineDrawAttributes);
}
MPxGeometryOverride* createCrossLineGeometryOverride(const MObject& object) {
    return new GeometryOverride(object, crossLineStock);
}
MPxSubSceneOverride* createDeformableCrossLineSubSceneOverride(const MObject& object) {
    return new SubSceneOverride<DeformableCrossLineNode>(object, crossLineStock);
}

void* createFixedCrossLine3AxisNode() {
    return new AdjustableLineNode(crossLine3AxisStock, fixedCrossLine3AxisAttributes, fixedCrossLine3AxisDrawAttributes, true);
}
MStatus initializeFixedCrossLine3AxisNode() {
    const auto status = fixedCrossLine3AxisAttributes.initialize();
    return status ? fixedCrossLine3AxisDrawAttributes.initialize() : status;
}
void* createDeformableCrossLine3AxisNode() {
    return new DeformableCrossLine3AxisNode(crossLine3AxisStock, deformableCrossLine3AxisAttributes,
        deformableCrossLine3AxisDrawAttributes, false);
}
MStatus initializeDeformableCrossLine3AxisNode() {
    return DeformableCrossLine3AxisNode::initialize(deformableCrossLine3AxisAttributes, deformableCrossLine3AxisDrawAttributes);
}
MPxGeometryOverride* createCrossLine3AxisGeometryOverride(const MObject& object) {
    return new GeometryOverride(object, crossLine3AxisStock);
}
MPxSubSceneOverride* createDeformableCrossLine3AxisSubSceneOverride(const MObject& object) {
    return new SubSceneOverride<DeformableCrossLine3AxisNode>(object, crossLine3AxisStock);
}

void cleanupDrawResources() {
    const std::lock_guard<std::mutex> lock(buffersMutex);
    lineStock.sharedBuffers.reset();
    crossLineStock.sharedBuffers.reset();
    crossLine3AxisStock.sharedBuffers.reset();
}

}
