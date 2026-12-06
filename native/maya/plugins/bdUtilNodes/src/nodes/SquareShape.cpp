#include "bdUtilNodes/nodes/SquareShape.h"
#include "bdUtilNodes/draw/CubeDisplayColor.h"
#include "bdUtilNodes/draw/CubeDrawSettings.h"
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
#include <maya/MFnAttribute.h>
#include <maya/MFnDependencyNode.h>
#include <maya/MFnEnumAttribute.h>
#include <maya/MFnNumericAttribute.h>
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
using fixedCube::DrawSettings;
namespace displayCache = bdUtilNodes::deformableCubeDisplay;

constexpr float points[][3] = {
    {-0.5f, 0.0f, -0.5f}, {0.5f, 0.0f, -0.5f}, {0.5f, 0.0f, 0.5f}, {-0.5f, 0.0f, 0.5f},
};
constexpr unsigned int edges[] = {0, 1, 1, 2, 2, 3, 3, 0};
const MString lineItemName("bdSquareLines");
const MString faceItemName("bdSquareFillFaces");
const MString fillLineItemName("bdSquareFillLines");
constexpr unsigned int faces[] = {0, 1, 2, 0, 2, 3, 0, 2, 1, 0, 3, 2};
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

struct DrawAttributes {
    enum Input : unsigned int { onTop = 1, alpha = 2, width = 4, all = onTop | alpha | width };
    MObject separator, drawOnTop, transparency, drawStyle, drawWidth;

    MStatus initialize() {
        MStatus status;
        MFnEnumAttribute enumeration;
        separator = enumeration.create("_________", "_________", 0, &status);
        if (!status) return status;
        for (const auto flag : {enumeration.addField("-----------------------------------", 0), enumeration.setStorable(false),
            enumeration.setConnectable(false), enumeration.setKeyable(false), enumeration.setChannelBox(true)}) {
            if (!flag) return flag;
        }
        status = MPxNode::addAttribute(separator);
        if (!status) return status;

        MFnNumericAttribute numeric;
        drawOnTop = numeric.create("drawOnTop", "dot", MFnNumericData::kBoolean, false, &status);
        if (!status) return status;
        transparency = numeric.create("transparency", "tp", MFnNumericData::kFloat, 0.0f, &status);
        if (!status) return status;
        status = numeric.setMin(0.0f);
        if (!status) return status;
        status = numeric.setMax(1.0f);
        if (!status) return status;
        drawStyle = enumeration.create("drawStyle", "dst", 0, &status);
        if (!status) return status;
        status = enumeration.addField("Line", 0);
        if (!status) return status;
        status = enumeration.addField("Fill", 1);
        if (!status) return status;
        status = fixedCube::configureStaticShapeAttribute(drawStyle);
        if (!status) return status;
        drawWidth = numeric.create("drawWidth", "dw", MFnNumericData::kFloat, 1.0f, &status);
        if (!status) return status;
        status = numeric.setMin(1.0f);
        if (!status) return status;

        for (const auto& input : {drawOnTop, transparency, drawWidth}) {
            MFnAttribute attribute(input, &status);
            if (!status) return status;
            for (const auto flag : {attribute.setChannelBox(true), attribute.setInternal(true),
                attribute.setAffectsAppearance(true)}) {
                if (!flag) return flag;
            }
        }
        for (const auto& attribute : {drawOnTop, transparency, drawStyle, drawWidth}) {
            status = MPxNode::addAttribute(attribute);
            if (!status) return status;
        }
        return MS::kSuccess;
    }

    unsigned int input(const MObject& attribute) const {
        if (attribute == drawOnTop) return onTop;
        if (attribute == transparency) return alpha;
        if (attribute == drawWidth) return width;
        return 0;
    }

    bool read(const MObject& node, unsigned int inputs, DrawSettings& settings) const {
        MStatus status;
        if (inputs & onTop) {
            settings.drawOnTop = MPlug(node, drawOnTop).asBool(&status);
            if (!status) return false;
        }
        if (inputs & alpha) {
            settings.transparency = fixedCube::validTransparency(MPlug(node, transparency).asFloat(&status));
            if (!status) return false;
        }
        if (inputs & width) {
            settings.lineWidth = fixedCube::validLineWidth(MPlug(node, drawWidth).asFloat(&status));
            if (!status) return false;
        }
        return true;
    }

    void configCache(unsigned int connected, MCacheSchema& schema) const {
        for (const auto& attribute : {drawOnTop, transparency, drawWidth}) {
            if (connected & input(attribute)) {
                const auto status = schema.add(attribute);
                if (!status) status.perror("Could not cache Square draw input");
            }
        }
    }
};

DrawAttributes fixedDrawAttributes;
DrawAttributes deformableDrawAttributes;

struct DrawSample {
    DrawSettings values;
    std::uint64_t revision = 0;
};

bool isFill(std::uint64_t style) { return (style & 1) != 0; }

class AdjustableSquareNode : public SquareNode {
public:
    AdjustableSquareNode(const SquareAttributes& attributes, const DrawAttributes& drawAttributes, bool topologyChanged)
        : attributes_(attributes), drawAttributes_(drawAttributes), topologyChanged_(topologyChanged) {}

    void postConstructor() override {
        SquareNode::postConstructor();
        hideLocatorPositionAndScale(thisMObject());
        attributes_.lockSeparators(thisMObject());
        MPlug(thisMObject(), drawAttributes_.separator).setLocked(true);
    }

    void copyInternalData(MPxNode* source) override {
        SquareNode::copyInternalData(source);
        geometryRevision_.fetch_add(1, std::memory_order_release);
        drawRevision_.fetch_add(1, std::memory_order_release);
        if (const auto* original = dynamic_cast<const AdjustableSquareNode*>(source))
            setFill(isFill(original->styleRevision()));
    }

    bool setInternalValue(const MPlug& plug, const MDataHandle& data) override {
        const auto attribute = plug.attribute();
        if (attribute == drawAttributes_.drawStyle) {
            setFill(data.asShort() == 1);
            return false;
        }
        if (const auto input = drawAttributes_.input(attribute)) {
            // 接続値を読む間は次の描画更新を要求しない。
            if (!(connectedDrawInputs_.load(std::memory_order_relaxed) & input)) dirtyDraw();
            return false;
        }
        if (!attributes_.contains(attribute)) return SquareNode::setInternalValue(plug, data);
        geometryRevision_.fetch_add(1, std::memory_order_release);
        MRenderer::setGeometryDrawDirty(thisMObject(), topologyChanged_);
        return false;
    }

    MStatus legalConnection(const MPlug& plug, const MPlug& other, bool asSrc, bool& isLegal) const override {
        if (!asSrc && (plug.attribute() == drawAttributes_.drawStyle || attributes_.contains(plug.attribute()))) {
            isLegal = false;
            return MS::kSuccess;
        }
        return SquareNode::legalConnection(plug, other, asSrc, isLegal);
    }

    MStatus connectionMade(const MPlug& plug, const MPlug& other, bool asSrc) override {
        if (!asSrc) setDrawConnection(plug.attribute(), true);
        return SquareNode::connectionMade(plug, other, asSrc);
    }

    MStatus connectionBroken(const MPlug& plug, const MPlug& other, bool asSrc) override {
        if (!asSrc) setDrawConnection(plug.attribute(), false);
        return SquareNode::connectionBroken(plug, other, asSrc);
    }

    void configCache(const MEvaluationNode& evaluation, MCacheSchema& schema) const override {
        SquareNode::configCache(evaluation, schema);
        drawAttributes_.configCache(connectedDrawInputs_.load(std::memory_order_acquire), schema);
    }

    std::uint64_t styleRevision() const { return style_.load(std::memory_order_acquire); }

    bool needsDrawUpdate(std::uint64_t applied) const {
        return drawRevision_.load(std::memory_order_acquire) != applied ||
            connectedDrawInputs_.load(std::memory_order_acquire) != 0;
    }

    void readDrawSettings(DrawSample& sample) const {
        const auto revision = drawRevision_.load(std::memory_order_acquire);
        const auto inputs = revision != sample.revision ? DrawAttributes::all :
            connectedDrawInputs_.load(std::memory_order_acquire);
        if (!inputs) return;
        auto values = sample.values;
        if (drawAttributes_.read(thisMObject(), inputs, values)) sample = {values, revision};
    }

    std::uint64_t geometryRevision() const { return geometryRevision_.load(std::memory_order_acquire); }

    StaticShapeSample geometry(bool fill) const {
        const auto revision = geometryRevision();
        if (defaultRevisions_[fill].load(std::memory_order_acquire) == revision) return {nullptr, revision};

        const std::lock_guard<std::mutex> lock(geometryMutex_);
        auto& geometry = shapes_[fill];
        if (geometry.revision != revision) {
            std::shared_ptr<const StaticGeometry> next;
            if (attributes_.read(thisMObject(), next, fill) && geometryRevision() == revision) {
                geometry = {std::move(next), revision};
                if (!geometry.geometry) defaultRevisions_[fill].store(revision, std::memory_order_release);
            }
        }
        return geometry;
    }

    StaticShapeSample geometry() const {
        return geometry(isFill(styleRevision()));
    }

    MBoundingBox boundingBox() const override {
        const auto shape = geometry().geometry;
        return shape ? shape->bounds : bounds();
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

    const SquareAttributes& attributes_;
    const DrawAttributes& drawAttributes_;
    const bool topologyChanged_;
    std::atomic<std::uint64_t> geometryRevision_{1};
    std::atomic<std::uint64_t> style_{0};
    std::atomic<std::uint64_t> drawRevision_{1};
    std::atomic<unsigned int> connectedDrawInputs_{0};
    mutable std::atomic<std::uint64_t> defaultRevisions_[2] = {{0}, {0}};
    mutable std::mutex geometryMutex_;
    mutable StaticShapeSample shapes_[2];
};

class DeformableSquareNode final : public AdjustableSquareNode {
public:
    DeformableSquareNode() : AdjustableSquareNode(deformableAttributes, deformableDrawAttributes, false) {}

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
        status = deformableDrawAttributes.initialize();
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
        return AdjustableSquareNode::connectionMade(plug, other, asSrc);
    }

    MStatus connectionBroken(const MPlug& plug, const MPlug& other, bool asSrc) override {
        if (!asSrc && plug.attribute() == matrixAttribute_) updateConnection(false);
        return AdjustableSquareNode::connectionBroken(plug, other, asSrc);
    }

    void configCache(const MEvaluationNode& evaluation, MCacheSchema& schema) const override {
        AdjustableSquareNode::configCache(evaluation, schema);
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

enum class ItemKind { line, fillFace, fillLine };

const MString& itemName(ItemKind kind) {
    if (kind == ItemKind::fillFace) return faceItemName;
    return kind == ItemKind::fillLine ? fillLineItemName : lineItemName;
}

MRenderItem* createItem(ItemKind kind) {
    const bool lines = kind != ItemKind::fillFace;
    auto* item = MRenderItem::Create(itemName(kind), MRenderItem::NonMaterialSceneItem,
        lines ? MGeometry::kLines : MGeometry::kTriangles);
    if (!item) return nullptr;
    filledCube::configureItem(*item, lines);
    item->setDrawMode(MGeometry::kAll);
    return item;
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

struct IndexData {
    const unsigned int* source = nullptr;
    unsigned int count = 0;
};

IndexData indicesFor(const StaticGeometry* shape, ItemKind kind) {
    if (shape) {
        const auto& indices = kind == ItemKind::fillFace ? shape->triangles : shape->indices;
        return {indices.data(), static_cast<unsigned int>(indices.size())};
    }
    if (kind == ItemKind::fillFace) return {faces, static_cast<unsigned int>(std::size(faces))};
    if (kind == ItemKind::line) return {edges, static_cast<unsigned int>(std::size(edges))};
    return {};
}

bool writeIndices(MIndexBuffer& buffer, IndexData data) {
    auto* values = buffer.acquire(data.count, true);
    if (!values) return false;
    std::memcpy(values, data.source, data.count * sizeof(*data.source));
    buffer.commit(values);
    return true;
}

struct EmptyShapeState {};

struct GeometryAdjustment {
    const AdjustableSquareNode* node = nullptr;
    std::shared_ptr<const StaticGeometry> geometry;
    std::atomic<std::uint64_t> revision{0};
    std::atomic<std::uint64_t> style{0};
    std::atomic<std::uint64_t> renderedStyle{0};
    std::atomic<std::uint64_t> renderedDraw{0};
    DrawSample draw;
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
            const auto* node = adjustment_.node;
            if (node && (node->styleRevision() != adjustment_.renderedStyle.load(std::memory_order_acquire) ||
                node->needsDrawUpdate(adjustment_.renderedDraw.load(std::memory_order_acquire)))) {
                return true;
            }
        }
        return needsBuffers();
    }
    bool isStreamDirty(const MVertexBufferDescriptor&) override { return needsBuffers(); }
    bool isIndexingDirty(const MRenderItem&) override { return needsBuffers(); }

    void updateDG() override {
        if constexpr (Adjustable) {
            const auto* node = adjustment_.node;
            if (!node) return;
            node->readDrawSettings(adjustment_.draw);
            const auto style = node->styleRevision();
            const bool styleChanged = style != adjustment_.style.load(std::memory_order_relaxed);
            const auto revision = adjustment_.revision.load(std::memory_order_relaxed);
            if (!styleChanged && revision == node->geometryRevision()) return;
            auto next = node->geometry(isFill(style));
            if (!next.revision) return;
            if (styleChanged || next.geometry != adjustment_.geometry) {
                adjustment_.geometry = std::move(next.geometry);
                buffersDirty_.store(true, std::memory_order_relaxed);
            }
            adjustment_.revision.store(next.revision, std::memory_order_release);
            adjustment_.style.store(style, std::memory_order_release);
        }
    }
    void cleanUp() override {}

    void updateRenderItems(const MDagPath& path, MRenderItemList& items) override {
        auto settings = DrawSettings{};
        std::uint64_t style = 0;
        if constexpr (Adjustable) {
            style = adjustment_.style.load(std::memory_order_acquire);
            const bool styleChanged = style != adjustment_.renderedStyle.load(std::memory_order_relaxed);
            if (styleChanged) {
                if (isFill(style)) {
                    if (!removeItem(items, lineItemName)) return;
                } else if (!removeItem(items, faceItemName) || !removeItem(items, fillLineItemName)) {
                    return;
                }
            }
            settings = adjustment_.draw.values;
        }
        const auto status = MGeometryUtilities::displayStatus(path);
        const auto visible = filledCube::displayState(path, true, status);
        const auto dormant = cubeDisplay::selected(status) ? filledCube::displayState(path, false, status).color
                                                          : visible.color;
        const auto* shape = adjustedGeometry();
        const auto update = [&](ItemKind kind) {
            if (!indicesFor(shape, kind).count) return removeItem(items, itemName(kind));
            return updateItem(items, kind, visible, dormant, settings);
        };
        const bool ready = isFill(style) ? update(ItemKind::fillFace) && update(ItemKind::fillLine) : update(ItemKind::line);
        if constexpr (Adjustable) if (ready) {
            adjustment_.renderedStyle.store(style, std::memory_order_release);
            adjustment_.renderedDraw.store(adjustment_.draw.revision, std::memory_order_release);
        }
    }

    void populateGeometry(const MGeometryRequirements& requirements, const MRenderItemList& items,
        MGeometry& geometry) override {
        const auto* shape = adjustedGeometry();
        const bool fill = isFill(currentStyle());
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
            auto* indices = item && data.count ? geometry.createIndexBuffer(MGeometry::kUnsignedInt32) : nullptr;
            return indices && writeIndices(*indices, data) && item->associateWithIndexBuffer(indices);
        };
        if (fill ? !bind(ItemKind::fillFace) || !bind(ItemKind::fillLine) : !bind(ItemKind::line)) return;
        buffersDirty_.store(false, std::memory_order_relaxed);
    }

private:
    bool needsBuffers() const {
        if constexpr (Adjustable) {
            if (const auto* node = adjustment_.node) {
                if (adjustment_.revision.load(std::memory_order_acquire) != node->geometryRevision() ||
                    adjustment_.style.load(std::memory_order_acquire) != node->styleRevision()) return true;
            }
        }
        return buffersDirty_.load(std::memory_order_relaxed);
    }

    std::uint64_t currentStyle() const {
        if constexpr (Adjustable) {
            return adjustment_.style.load(std::memory_order_acquire);
        } else {
            return 0;
        }
    }

    static bool removeItem(MRenderItemList& items, const MString& name) {
        const int index = items.indexOf(name);
        if (index < 0 || items.removeAt(index)) return true;
        if (auto* item = items.itemAt(index)) item->enable(false);
        return false;
    }

    bool updateItem(MRenderItemList& items, ItemKind kind, const DisplayState& display, const MColor& dormant,
        const DrawSettings& settings) {
        const int index = items.indexOf(itemName(kind));
        auto* item = index < 0 ? nullptr : items.itemAt(index);
        if (!item) {
            item = createItem(kind);
            if (!item) return false;
            if (!items.append(item)) {
                MRenderItem::Destroy(item);
                return false;
            }
            buffersDirty_.store(true, std::memory_order_relaxed);
        }
        if constexpr (Adjustable) {
            if (item->isDrawLast() != settings.drawOnTop) item->setDrawLast(settings.drawOnTop);
        }
        const bool drawable = settings.transparency < 1.0f;
        const bool show = display.visible && drawable;
        item->setSelectionMask(selectionMask(display.selectable && drawable));
        item->setHideOnPlayback(display.hideOnPlayback);
        auto color = display.color;
        auto alternate = dormant;
        if constexpr (Adjustable) if (settings.transparency > 0.0f) {
            color = cubeDisplay::withTransparency(color, settings.transparency);
            alternate = cubeDisplay::withTransparency(alternate, settings.transparency);
        }
        const bool ready = !show || filledCube::setItemShader(*item, color, kind != ItemKind::fillFace, false,
            &alternate, kind == ItemKind::line ? settings.lineWidth : 1.0f);
        item->enable(show && ready);
        return ready;
    }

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
    Buffers(MRenderer& renderer, std::shared_ptr<const StaticGeometry> shape, bool fill)
        : renderer(&renderer), manager(renderer.getShaderManager()), api(renderer.drawAPI()),
          positions(MVertexBufferDescriptor("", MGeometry::kPosition, MGeometry::kFloat, 3)),
          indices(MGeometry::kUnsignedInt32), geometry(std::move(shape)), fill(fill) {}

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
    std::unique_ptr<MIndexBuffer> faceIndices;
    bool fill;
};

std::weak_ptr<Buffers> sharedBuffers[2];
std::mutex buffersMutex;

std::shared_ptr<Buffers> createBuffers(MRenderer& renderer, const std::shared_ptr<const StaticGeometry>& shape, bool fill) {
    auto buffers = std::make_shared<Buffers>(renderer, shape, fill);
    if (!writePositions(buffers->positions, shape.get())) return nullptr;
    const auto lines = indicesFor(shape.get(), fill ? ItemKind::fillLine : ItemKind::line);
    if (lines.count && !writeIndices(buffers->indices, lines)) return nullptr;
    if (fill) {
        const auto triangles = indicesFor(shape.get(), ItemKind::fillFace);
        if (triangles.count) {
            buffers->faceIndices = std::make_unique<MIndexBuffer>(MGeometry::kUnsignedInt32);
            if (!writeIndices(*buffers->faceIndices, triangles)) return nullptr;
        }
    }
    return buffers;
}

std::shared_ptr<Buffers> buffersFor(MRenderer* renderer, const std::shared_ptr<const StaticGeometry>& shape, bool fill) {
    if (!renderer || !renderer->getShaderManager()) return nullptr;
    if (shape) return createBuffers(*renderer, shape, fill);
    const std::lock_guard<std::mutex> lock(buffersMutex);
    auto& shared = sharedBuffers[fill];
    auto buffers = shared.lock();
    if (buffers && buffers->matches(renderer)) return buffers;
    buffers = createBuffers(*renderer, nullptr, fill);
    shared = buffers;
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
    DrawSample draw;
    std::uint64_t style = 0;
    std::uint64_t appliedStyle = 0;
    DrawSettings appliedDraw;
    MUint64 faceId = 0;
    bool mirrored = false;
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
        unsigned int expectedItems = 1;
        if constexpr (Deformable) {
            if (const auto* node = deformation_.node) {
                const auto style = node->styleRevision();
                if (style != deformation_.style || deformation_.shape.revision != node->geometryRevision()) {
                    auto next = node->geometry(isFill(style));
                    if (next.revision) {
                        deformation_.shape = std::move(next);
                        deformation_.style = style;
                    }
                }
                node->readDrawSettings(deformation_.draw);
                const auto* shape = deformation_.shape.geometry.get();
                const bool fill = isFill(deformation_.style);
                expectedItems = static_cast<unsigned int>(indicesFor(shape, fill ? ItemKind::fillLine : ItemKind::line).count != 0);
                if (fill) expectedItems += static_cast<unsigned int>(indicesFor(shape, ItemKind::fillFace).count != 0);
                if (!expectedItems || deformation_.draw.values.transparency == 1.0f) {
                    pending_.display.visible = false;
                    pending_.display.selectable = false;
                    return current_.display.visible && container.count() != 0;
                }
                node->applyDeformation(pending_.matrix, deformation_.sample);
                if (deformation_.style != deformation_.appliedStyle || drawChanged(fill) ||
                    (buffers_ && buffers_->geometry != deformation_.shape.geometry)) return true;
            }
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
        const bool fill = currentFill();
        const auto& shape = currentShape();
        auto* renderer = MRenderer::theRenderer();
        if (!buffers_ || !buffers_->matches(renderer) || buffers_->fill != fill || buffers_->geometry != shape) {
            auto next = buffersFor(renderer, shape, fill);
            // 項目を破棄してから、関連付けられていたバッファを解放する。
            container.clear();
            buffers_ = std::move(next);
            ready_ = false;
            if (!buffers_) return;
        }

        const bool rebuild = !ready_ || !current_.display.visible;
        bool applied = false;
        if constexpr (Deformable) {
            if (fill) {
                // 既定の両面四角形には反転専用のシェーダーが不要。
                const bool mirrored = shape && pending_.matrix.det3x3() < 0.0;
                applied = (!buffers_->faceIndices || updateItem(container, ItemKind::fillFace, *buffers_->faceIndices,
                    deformation_.faceId, rebuild, mirrored)) &&
                    (!indicesFor(shape.get(), ItemKind::fillLine).count ||
                    updateItem(container, ItemKind::fillLine, buffers_->indices, itemId_, rebuild, false));
                if (applied) deformation_.mirrored = mirrored;
            } else {
                applied = updateItem(container, ItemKind::line, buffers_->indices, itemId_, rebuild, false);
            }
        } else {
            applied = updateItem(container, ItemKind::line, buffers_->indices, itemId_, rebuild, false);
        }
        if (!applied) {
            disableItems(container);
            ready_ = false;
            return;
        }
        if constexpr (Deformable) {
            deformation_.appliedStyle = deformation_.style;
            deformation_.appliedDraw = deformation_.draw.values;
        }
        current_ = pending_;
        ready_ = true;
    }

    bool getSelectionPath(const MRenderItem&, MDagPath& path) const override {
        path = ready_ && current_.display.selectable ? current_.path : MDagPath();
        if constexpr (Deformable) {
            if ((deformation_.node && deformation_.appliedStyle != deformation_.node->styleRevision()) ||
                (currentFill() && path.isValid() && !path.pop())) path = MDagPath();
        }
        return true;
    }

private:
    bool currentFill() const {
        if constexpr (Deformable) {
            return isFill(deformation_.style);
        } else {
            return false;
        }
    }

    const std::shared_ptr<const StaticGeometry>& currentShape() const {
        if constexpr (Deformable) {
            return deformation_.shape.geometry;
        } else {
            static const std::shared_ptr<const StaticGeometry> stock;
            return stock;
        }
    }

    bool drawChanged(bool fill) const {
        if constexpr (Deformable) {
            const auto& next = deformation_.draw.values;
            const auto& applied = deformation_.appliedDraw;
            return next.drawOnTop != applied.drawOnTop || next.transparency != applied.transparency ||
                (!fill && next.lineWidth != applied.lineWidth);
        } else {
            return false;
        }
    }

    void disableItems(MSubSceneContainer& container) {
        if (auto* item = container.find(lineItemName)) item->enable(false);
        if constexpr (Deformable) {
            if (auto* item = container.find(faceItemName)) item->enable(false);
            if (auto* item = container.find(fillLineItemName)) item->enable(false);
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

    bool updateItem(MSubSceneContainer& container, ItemKind kind, MIndexBuffer& indices,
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
        bool orderChanged = false;
        bool shaderChanged = rebuild || pending_.display.color != current_.display.color;
        auto color = pending_.display.color;
        float width = 1.0f;
        if constexpr (Deformable) {
            const auto& next = deformation_.draw.values;
            const auto& applied = deformation_.appliedDraw;
            orderChanged = next.drawOnTop != applied.drawOnTop;
            if ((rebuild || orderChanged) && item->isDrawLast() != next.drawOnTop) item->setDrawLast(next.drawOnTop);
            shaderChanged |= next.transparency != applied.transparency ||
                (kind == ItemKind::line && next.lineWidth != applied.lineWidth) ||
                (kind == ItemKind::fillFace && mirrored != deformation_.mirrored);
            if (shaderChanged && next.transparency > 0.0f) color = cubeDisplay::withTransparency(color, next.transparency);
            if (kind == ItemKind::line) width = next.lineWidth;
        }
        if (shaderChanged && !filledCube::setItemShader(*item, color, kind != ItemKind::fillFace, mirrored,
                nullptr, width)) return false;
        if ((rebuild || pending_.matrix != current_.matrix) && !item->setMatrix(&pending_.matrix)) return false;
        if (rebuild || orderChanged) {
            // SubScene は奥行き設定を変えたときも、既存バッファの再関連付けが必要。
            MVertexBufferArray vertices;
            vertices.addBuffer("positions", &buffers_->positions);
            const auto box = buffers_->geometry ? buffers_->geometry->bounds : bounds();
            if (!setGeometryForRenderItem(*item, vertices, indices, &box)) return false;
        }
        if (rebuild || pending_.display.selectable != current_.display.selectable)
            item->setSelectionMask(selectionMask(pending_.display.selectable));
        if (rebuild || pending_.display.hideOnPlayback != current_.display.hideOnPlayback)
            item->setHideOnPlayback(pending_.display.hideOnPlayback);
        if (!item->isEnabled()) item->enable(true);
        lastId = id;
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
void* createFixedNode() { return new AdjustableSquareNode(fixedAttributes, fixedDrawAttributes, true); }
MStatus initializeFixedNode() {
    const auto status = fixedAttributes.initialize();
    return status ? fixedDrawAttributes.initialize() : status;
}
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
    for (auto& buffers : sharedBuffers) buffers.reset();
}

}
