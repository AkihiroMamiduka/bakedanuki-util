#include "bdUtilNodes/nodes/ColorCubeShape.h"
#include "bdUtilNodes/attributes/Double3Attribute.h"
#include "bdUtilNodes/draw/CubeDisplayColor.h"
#include "bdUtilNodes/draw/FilledCubeDraw.h"
#include "bdUtilNodes/nodes/CtrlShpLocator.h"
#include "bdUtilNodes/nodes/LocatorChannelBox.h"
#include "ColorCubeAttributes.h"
#include "ColorCubeDrawSettings.h"
#include "ColorCubeGeometry.h"
#include "ColorCubeStaticGeometry.h"
#include "ColorCubeVertexColors.h"
#include "DeformableCubeDisplayStateCache.h"

#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <memory>
#include <mutex>
#include <optional>
#include <utility>

#include <maya/MAnimControl.h>
#include <maya/MBoundingBox.h>
#include <maya/MCacheSchema.h>
#include <maya/MDataHandle.h>
#include <maya/MDGContext.h>
#include <maya/MDagPath.h>
#include <maya/MEvaluationNode.h>
#include <maya/MFnAttribute.h>
#include <maya/MFnDependencyNode.h>
#include <maya/MFnNumericAttribute.h>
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

namespace bdUtilNodes::colorCube {

const ShapeType fixed{"bdCtrlShp_ColorCube", MTypeId(0x00142727), "drawdb/geometry/bdCtrlShp_ColorCube"};
const ShapeType deformable{"bdCtrlShp_DeformableColorCube", MTypeId(0x00142728),
    "drawdb/subscene/bdCtrlShp_DeformableColorCube"};
const ShapeType fixedCorner{"bdCtrlShp_ColorCornerCube", MTypeId(0x00142731), "drawdb/geometry/bdCtrlShp_ColorCornerCube"};
const ShapeType deformableCorner{"bdCtrlShp_DeformableColorCornerCube", MTypeId(0x00142732),
    "drawdb/subscene/bdCtrlShp_DeformableColorCornerCube"};
const ShapeType fixedCrossLine3Axis{"bdCtrlShp_ColorCrossLine3Axis", MTypeId(0x00142733),
    "drawdb/geometry/bdCtrlShp_ColorCrossLine3Axis"};
const ShapeType deformableCrossLine3Axis{"bdCtrlShp_DeformableColorCrossLine3Axis", MTypeId(0x00142734),
    "drawdb/subscene/bdCtrlShp_DeformableColorCrossLine3Axis"};
const ShapeType fixedSphere{"bdCtrlShp_ColorSphere", MTypeId(0x00142735), "drawdb/geometry/bdCtrlShp_ColorSphere"};
const ShapeType deformableSphere{"bdCtrlShp_DeformableColorSphere", MTypeId(0x00142736),
    "drawdb/subscene/bdCtrlShp_DeformableColorSphere"};
const MString registrant("bdColorCubeShape");

namespace {
using namespace MHWRender;
using filledCube::DisplayState;
using fixedCube::DrawSettings;
namespace displayCache = bdUtilNodes::deformableCubeDisplay;
using detail::groupCount;
using detail::MeshView;
using detail::ShapeKind;

constexpr unsigned int rgbGroup = groupCount;
constexpr unsigned int templateItemGroup = rgbGroup + 1;
constexpr unsigned int itemCount = templateItemGroup + 1;
template<ShapeKind Kind>
constexpr unsigned int renderGroupCount = Kind == ShapeKind::sphere ? groupCount : detail::primaryGroupCount;

enum ItemSet : unsigned int { lineItems, fillItems, fillLineItems };
const MString itemNames[3][itemCount] = {
    {"bdColorCubeLine", "bdColorCubeLineX", "bdColorCubeLineY", "bdColorCubeLineZ", "bdColorCubeLineXY",
        "bdColorCubeLineXZ", "bdColorCubeLineYZ", "bdColorCubeLineXYZ", "bdColorCubeLineRGB", "bdColorCubeLineTemplate"},
    {"bdColorCubeFill", "bdColorCubeFillX", "bdColorCubeFillY", "bdColorCubeFillZ", "bdColorCubeFillXY",
        "bdColorCubeFillXZ", "bdColorCubeFillYZ", "bdColorCubeFillXYZ", "bdColorCubeFillRGB", "bdColorCubeFillTemplate"},
    {"bdColorCubeFillLine", "bdColorCubeFillLineX", "bdColorCubeFillLineY", "bdColorCubeFillLineZ", "bdColorCubeFillLineXY",
        "bdColorCubeFillLineXZ", "bdColorCubeFillLineYZ", "bdColorCubeFillLineXYZ", "bdColorCubeFillLineRGB",
        "bdColorCubeFillLineTemplate"},
};
const auto axisColors = [] {
    std::array<MColor, groupCount - detail::axisX> colors;
    for (unsigned int group = detail::axisX; group < groupCount; ++group) {
        const auto rgb = detail::axisColor(group);
        colors[group - detail::axisX] = MColor(rgb[0], rgb[1], rgb[2]);
    }
    return colors;
}();
template<ShapeKind Kind>
struct AttributeSet {
    inline static detail::ShapeAttributes fixedShape{Kind}, deformableShape{Kind};
    inline static detail::DrawAttributes fixedDraw, deformableDraw;
};

MBoundingBox stockBounds() {
    return MBoundingBox(MPoint(-0.5, -0.5, -0.5), MPoint(0.5, 0.5, 0.5));
}

MSelectionMask selectionMask(bool selectable) {
    return selectable ? MSelectionMask(MSelectionMask::kSelectLocators) : MSelectionMask();
}

class ColorCubeNode : public CtrlShpLocator {
    enum DrawFlag : std::uint8_t { fillFlag = 1, drawEditedFlag = 2 };

public:
    ColorCubeNode(const detail::ShapeAttributes& attributes, const detail::DrawAttributes& drawAttributes,
        bool geometryOverride)
        : attributes_(attributes), drawAttributes_(drawAttributes), usesGeometryOverride_(geometryOverride) {}

    static MStatus initialize(detail::ShapeAttributes& shapeAttributes, detail::DrawAttributes& drawAttributes) {
        const auto status = shapeAttributes.initialize();
        return status ? drawAttributes.initialize() : status;
    }

    void postConstructor() override {
        MPxLocatorNode::postConstructor();
        hideLocatorPositionAndScale(thisMObject());
        attributes_.lockSeparators(thisMObject());
    }

    bool isBounded() const override { return true; }
    MBoundingBox boundingBox() const override { return baseBounds(); }
    MBoundingBox baseBounds() const final {
        const auto revision = geometryRevision();
        if (revision) {
            if (const auto geometry = staticGeometry(revision)) return geometry->bounds;
        }
        return stockBounds();
    }
    MSelectionMask getShapeSelectionMask() const override { return selectionMask(true); }
    std::uint8_t drawFlags() const { return drawFlags_.load(std::memory_order_acquire); }
    static bool isFilled(std::uint8_t flags) { return (flags & fillFlag) != 0; }
    bool filled() const { return isFilled(drawFlags()); }
    std::uint64_t geometryRevision() const { return geometryRevision_.load(std::memory_order_acquire); }
    bool needsDrawUpdate(std::uint64_t stamp) const { return drawState_.needsUpdate(stamp); }
    bool needsGeometryDrawUpdate(std::uint8_t flags, const std::atomic<std::uint64_t>& applied) const {
        // 既定の間は、描画属性の更新番号を毎回比較しない。
        return (flags & drawEditedFlag) && needsDrawUpdate(applied.load(std::memory_order_acquire));
    }
    bool readDrawSettings(detail::DrawSample& values) const {
        return needsDrawUpdate(values.stamp) && drawState_.read(thisMObject(), drawAttributes_, values);
    }

    std::shared_ptr<const detail::StaticGeometry> staticGeometry(std::uint64_t revision) const {
        if (!revision) return nullptr;
        const std::lock_guard<std::mutex> lock(geometryMutex_);
        if (cachedRevision_ != revision) {
            detail::ShapeSettings settings;
            if (attributes_.read(thisMObject(), settings)) {
                geometry_ = detail::makeStaticGeometry(settings);
                cachedRevision_ = revision;
            }
        }
        return geometry_;
    }

    bool setInternalValue(const MPlug& plug, const MDataHandle& data) override {
        const auto attribute = plug.attribute();
        if (attribute == drawAttributes_.drawStyle) {
            setFill(data.asShort() == 1);
            return false;
        }
        if (const auto input = drawAttributes_.input(attribute)) {
            if (drawState_.setInternalValue(input)) dirtyDraw();
            return false;
        }
        if (attributes_.contains(attribute)) {
            geometryRevision_.fetch_add(1, std::memory_order_release);
            MRenderer::setGeometryDrawDirty(thisMObject(), usesGeometryOverride_);
            return false;
        }
        return MPxLocatorNode::setInternalValue(plug, data);
    }

    void copyInternalData(MPxNode* source) override {
        MPxLocatorNode::copyInternalData(source);
        geometryRevision_.fetch_add(1, std::memory_order_release);
        drawState_.invalidate();
        drawFlags_.fetch_or(drawEditedFlag, std::memory_order_release);
        if (const auto* original = dynamic_cast<ColorCubeNode*>(source)) setFill(original->filled());
    }

    MStatus legalConnection(const MPlug& plug, const MPlug& other, bool asSrc, bool& legal) const override {
        if (!asSrc && (plug.attribute() == drawAttributes_.drawStyle || attributes_.contains(plug.attribute()))) {
            legal = false;
            return MS::kSuccess;
        }
        return MPxLocatorNode::legalConnection(plug, other, asSrc, legal);
    }

    MStatus setDependentsDirty(const MPlug& plug, MPlugArray& affected) override {
        if (drawState_.hasConnections()) drawState_.setDependentsDirty(drawAttributes_.input(plug.attribute()));
        return MPxLocatorNode::setDependentsDirty(plug, affected);
    }

    MStatus postEvaluation(const MDGContext& context, const MEvaluationNode& evaluation,
        PostEvaluationType type) override {
        drawState_.postEvaluation(context, evaluation, type, drawAttributes_);
        return MPxLocatorNode::postEvaluation(context, evaluation, type);
    }

    MStatus connectionMade(const MPlug& plug, const MPlug& other, bool asSrc) override {
        if (!asSrc && drawState_.setConnection(drawAttributes_.input(plug.attribute()), true)) dirtyDraw();
        return MPxLocatorNode::connectionMade(plug, other, asSrc);
    }

    MStatus connectionBroken(const MPlug& plug, const MPlug& other, bool asSrc) override {
        if (!asSrc && drawState_.setConnection(drawAttributes_.input(plug.attribute()), false)) dirtyDraw();
        return MPxLocatorNode::connectionBroken(plug, other, asSrc);
    }

    void configCache(const MEvaluationNode& evaluation, MCacheSchema& schema) const override {
        MPxLocatorNode::configCache(evaluation, schema);
        drawState_.configCache(drawAttributes_, schema);
    }

    void getCacheSetup(const MEvaluationNode& evaluationNode, MNodeCacheDisablingInfo& disablingInfo,
        MNodeCacheSetupInfo& setupInfo, MObjectArray& monitoredAttributes) const override {
        MPxLocatorNode::getCacheSetup(evaluationNode, disablingInfo, setupInfo, monitoredAttributes);
        setupInfo.setPreference(MNodeCacheSetupInfo::kWantToCacheByDefault, true);
    }

private:
    void dirtyDraw() {
        drawFlags_.fetch_or(drawEditedFlag, std::memory_order_release);
        MRenderer::setGeometryDrawDirty(thisMObject(), false);
    }

    void setFill(bool fill) {
        const auto previous = fill ? drawFlags_.fetch_or(fillFlag, std::memory_order_acq_rel) :
            drawFlags_.fetch_and(static_cast<std::uint8_t>(~fillFlag), std::memory_order_acq_rel);
        if (isFilled(previous) != fill)
            MRenderer::setGeometryDrawDirty(thisMObject(), false);
    }

    const detail::ShapeAttributes& attributes_;
    const detail::DrawAttributes& drawAttributes_;
    const bool usesGeometryOverride_;
    std::atomic<std::uint8_t> drawFlags_{0};
    std::atomic<std::uint64_t> geometryRevision_{0};
    detail::DrawState drawState_;
    mutable std::mutex geometryMutex_;
    mutable std::uint64_t cachedRevision_ = 0;
    mutable std::shared_ptr<const detail::StaticGeometry> geometry_;
};

template<ShapeKind Kind = ShapeKind::cube>
class DeformableColorCubeNode final : public ColorCubeNode {
    static constexpr unsigned int compoundInput = 1;
    static constexpr unsigned int inputMask = 0x0f;
    static constexpr unsigned int connectionsUnknown = 0x10;
    static constexpr std::uint64_t generationStep = 0x20;
    static constexpr std::uint64_t connectionBits = inputMask | connectionsUnknown;

public:
    DeformableColorCubeNode() : ColorCubeNode(AttributeSet<Kind>::deformableShape,
        AttributeSet<Kind>::deformableDraw, false) {}

    struct ScaleSample {
        std::array<double, 3> values{1.0, 1.0, 1.0};
        std::uint64_t stamp = generationStep;
        std::optional<MTime> time;
        bool identity = true;
        bool mirrored = false;
    };

    static MStatus initialize() {
        auto status = ColorCubeNode::initialize(AttributeSet<Kind>::deformableShape, AttributeSet<Kind>::deformableDraw);
        if (!status) return status;
        MFnNumericAttribute attribute;
        status = bd_util_nodes::createDouble3Attribute(attribute, scale_, children_[0], children_[1], children_[2],
            "deformScale", "deformScale", "deformScaleX", "deformScaleX", "deformScaleY", "deformScaleY",
            "deformScaleZ", "deformScaleZ", 1.0);
        if (!status) return status;
        for (const auto& object : {scale_, children_[0], children_[1], children_[2]}) {
            MFnAttribute input(object, &status);
            if (!status) return status;
            for (const auto flag : {input.setInternal(true), input.setAffectsAppearance(true),
                    input.setAffectsWorldSpace(true)}) {
                if (!flag) return flag;
            }
        }
        return addAttribute(scale_);
    }

    void copyInternalData(MPxNode* source) override {
        ColorCubeNode::copyInternalData(source);
        scaleStamp_.fetch_add(generationStep, std::memory_order_release);
    }

    bool setInternalValue(const MPlug& plug, const MDataHandle& data) override {
        if (const auto input = scaleInput(plug.attribute())) {
            // 接続プラグを同期取得したときの内部設定から描画を再入させない。
            const auto connected = scaleStamp_.load(std::memory_order_acquire) & inputMask;
            if (readingScale_ == this && (connected & (compoundInput | input) ||
                    (connected && input == compoundInput))) return false;
            scaleStamp_.fetch_add(generationStep, std::memory_order_release);
            MRenderer::setGeometryDrawDirty(thisMObject(), false);
            return false;
        }
        return ColorCubeNode::setInternalValue(plug, data);
    }

    MStatus setDependentsDirty(const MPlug& plug, MPlugArray& affected) override {
        if (scaleInput(plug.attribute())) scaleStamp_.fetch_add(generationStep, std::memory_order_release);
        return ColorCubeNode::setDependentsDirty(plug, affected);
    }

    MStatus postEvaluation(const MDGContext& context, const MEvaluationNode& evaluation,
        PostEvaluationType type) override {
        if ((scaleStamp_.load(std::memory_order_acquire) & connectionBits) && context.isNormal()) {
            bool dirty = type == kLeaveDirty;
            for (const auto& attribute : {scale_, children_[0], children_[1], children_[2]}) {
                if (dirty) break;
                MStatus status;
                dirty = evaluation.dirtyPlugExists(attribute, &status) || !status;
            }
            if (dirty) scaleStamp_.fetch_add(generationStep, std::memory_order_release);
        }
        return ColorCubeNode::postEvaluation(context, evaluation, type);
    }

    MStatus connectionMade(const MPlug& plug, const MPlug& other, bool asSrc) override {
        if (!asSrc && scaleInput(plug.attribute())) dirtyConnections();
        return ColorCubeNode::connectionMade(plug, other, asSrc);
    }

    MStatus connectionBroken(const MPlug& plug, const MPlug& other, bool asSrc) override {
        if (!asSrc && scaleInput(plug.attribute())) dirtyConnections();
        return ColorCubeNode::connectionBroken(plug, other, asSrc);
    }

    void configCache(const MEvaluationNode& evaluation, MCacheSchema& schema) const override {
        ColorCubeNode::configCache(evaluation, schema);
        const auto stamp = scaleStamp_.load(std::memory_order_acquire);
        if (!(stamp & connectionBits)) return;
        const auto inputs = connectedInputs();
        if (inputs & compoundInput) {
            const auto status = schema.add(scale_);
            if (!status) status.perror("Could not cache deformScale");
            return;
        }
        for (unsigned int axis = 0; axis < children_.size(); ++axis) {
            if (inputs & childInput(axis)) {
                const auto status = schema.add(children_[axis]);
                if (!status) status.perror("Could not cache deformScale component");
            }
        }
    }

    MBoundingBox boundingBox() const override {
        const auto box = baseBounds();
        const auto stamp = scaleStamp_.load(std::memory_order_acquire);
        if (identityStamp_.load(std::memory_order_acquire) == stamp) return box;
        const auto sample = readScale(stamp);
        if (!sample || sample->identity) return box;
        auto minimum = box.min();
        auto maximum = box.max();
        for (unsigned int axis = 0; axis < sample->values.size(); ++axis) {
            const auto scale = sample->values[axis];
            minimum[axis] *= scale;
            maximum[axis] *= scale;
            if (scale < 0.0) std::swap(minimum[axis], maximum[axis]);
        }
        return MBoundingBox(minimum, maximum);
    }

    std::uint64_t scaleStamp() const { return scaleStamp_.load(std::memory_order_acquire); }

    bool applyScale(MMatrix& world, bool fill, ScaleSample& sample, std::uint64_t stamp) const {
        if (sample.stamp != stamp ||
            (sample.time && (!MDGContext::current().isNormal() || MAnimControl::currentTime() != *sample.time))) {
            if (const auto next = readScale(stamp)) sample = *next;
        }
        if (sample.identity) return false;

        // 倍率が 0 の軸があっても、DAG の向きに負の倍率の偶奇を反映する。
        const bool mirrored = fill && ((world.det3x3() < 0.0) != sample.mirrored);
        for (unsigned int axis = 0; axis < sample.values.size(); ++axis) {
            for (auto& value : world.matrix[axis]) value *= sample.values[axis];
        }
        return mirrored;
    }

private:
    struct ReadScope {
        explicit ReadScope(const DeformableColorCubeNode* node) : previous(std::exchange(readingScale_, node)) {}
        ~ReadScope() { readingScale_ = previous; }
        const DeformableColorCubeNode* previous;
    };

    static constexpr unsigned int childInput(unsigned int axis) { return 2U << axis; }

    static unsigned int scaleInput(const MObject& attribute) {
        if (attribute == scale_) return compoundInput;
        for (unsigned int axis = 0; axis < children_.size(); ++axis)
            if (attribute == children_[axis]) return childInput(axis);
        return 0;
    }

    unsigned int connectedInputs() const {
        const auto object = thisMObject();
        if (MPlug(object, scale_).isDestination()) return compoundInput;
        unsigned int inputs = 0;
        for (unsigned int axis = 0; axis < children_.size(); ++axis)
            if (MPlug(object, children_[axis]).isDestination()) inputs |= childInput(axis);
        return inputs;
    }

    void dirtyConnections() {
        auto stamp = scaleStamp_.load(std::memory_order_relaxed);
        while (!scaleStamp_.compare_exchange_weak(stamp, (stamp + generationStep) | connectionsUnknown,
                std::memory_order_release, std::memory_order_relaxed)) {}
        MRenderer::setGeometryDrawDirty(thisMObject(), false);
    }

    std::optional<ScaleSample> readScale(std::uint64_t stamp) const {
        if (identityStamp_.load(std::memory_order_acquire) == stamp) {
            ScaleSample sample;
            sample.stamp = stamp;
            return sample;
        }
        if (readingScale_ == this) return {};
        if (stamp & connectionsUnknown) {
            const auto resolved = (stamp & ~connectionBits) | connectedInputs();
            if (!scaleStamp_.compare_exchange_strong(stamp, resolved, std::memory_order_acq_rel)) return {};
            stamp = resolved;
        }
        const bool normal = MDGContext::current().isNormal();
        const auto time = normal && (stamp & inputMask) ? std::optional<MTime>(MAnimControl::currentTime()) : std::nullopt;
        if (normal) {
            const std::lock_guard<std::mutex> lock(scaleMutex_);
            if (cachedScale_.stamp == stamp && cachedScale_.time == time) return cachedScale_;
        }

        ScaleSample sample;
        {
            const ReadScope reading(this);
            const auto object = thisMObject();
            for (unsigned int axis = 0; axis < children_.size(); ++axis) {
                MStatus status;
                const double value = MPlug(object, children_[axis]).asDouble(&status);
                if (!status) return {};
                sample.values[axis] = std::isfinite(value) ? value : 1.0;
                sample.identity &= sample.values[axis] == 1.0;
                sample.mirrored ^= sample.values[axis] < 0.0;
            }
        }
        sample.stamp = 0;
        sample.time = time;
        if (!normal || scaleStamp_.load(std::memory_order_acquire) != stamp ||
            (time && MAnimControl::currentTime() != *time)) return sample;
        sample.stamp = stamp;
        if (!time && sample.identity) {
            identityStamp_.store(stamp, std::memory_order_release);
        } else {
            const std::lock_guard<std::mutex> lock(scaleMutex_);
            if (scaleStamp_.load(std::memory_order_acquire) == stamp) cachedScale_ = sample;
        }
        return sample;
    }

    inline static MObject scale_;
    inline static std::array<MObject, 3> children_;
    inline static thread_local const DeformableColorCubeNode* readingScale_ = nullptr;
    mutable std::atomic<std::uint64_t> scaleStamp_{generationStep};
    mutable std::atomic<std::uint64_t> identityStamp_{generationStep};
    mutable std::mutex scaleMutex_;
    mutable ScaleSample cachedScale_;
};

MColor groupColor(unsigned int group, const DisplayState& display, bool highlighted) {
    return group == detail::normal || highlighted || !display.selectable ? display.color :
        axisColors[group - detail::axisX];
}

ItemSet bodyItems(bool fill) { return fill ? fillItems : lineItems; }

template<ShapeKind Kind>
ItemSet extraItems(bool fill) { return Kind == ShapeKind::cornerCube && !fill ? fillItems : fillLineItems; }

template<ShapeKind Kind>
ItemSet stockItems(bool fill) {
    if constexpr (Kind == ShapeKind::crossLine3Axis || Kind == ShapeKind::sphere)
        return fill ? fillLineItems : lineItems;
    else return bodyItems(fill);
}

template<ShapeKind Kind>
unsigned int stockItemCount(bool fill, bool compact) {
    if constexpr (Kind == ShapeKind::sphere) {
        if (!fill) return compact ? 1U : detail::primaryGroupCount - 1;
    }
    return compact ? 2U : detail::primaryGroupCount;
}

float lineWidth(ItemSet set, const DrawSettings& settings) {
    return set == lineItems ? settings.lineWidth : 1.0f;
}

bool canUseVertexColors(ItemSet set, const DrawSettings& settings) {
    return settings.transparency == 0.0f && lineWidth(set, settings) == 1.0f;
}

MColor withDrawTransparency(MColor color, const DrawSettings& settings) {
    return settings.transparency > 0.0f ? cubeDisplay::withTransparency(color, settings.transparency) : color;
}

void setDrawOrder(MRenderItem& item, bool drawOnTop) {
    if (item.isDrawLast() != drawOnTop) item.setDrawLast(drawOnTop);
}

MRenderItem* createItem(ItemSet set, unsigned int group) {
    const bool edges = set != fillItems;
    auto* item = MRenderItem::Create(itemNames[set][group], MRenderItem::NonMaterialSceneItem,
        edges ? MGeometry::kLines : MGeometry::kTriangles);
    if (item) {
        filledCube::configureItem(*item, edges);
        item->setDrawMode(MGeometry::kAll);
    }
    return item;
}

template<typename Buffer, typename Value>
bool writeBuffer(Buffer& buffer, const Value* values, unsigned int count) {
    auto* destination = buffer.acquire(count, true);
    if (!destination) return false;
    std::memcpy(destination, values, count * sizeof(Value));
    buffer.commit(destination);
    return true;
}

template<ShapeKind Kind>
const detail::StaticGeometry* renderGeometry(const detail::StaticGeometry* geometry) {
    if constexpr (Kind == ShapeKind::cornerCube) return geometry ? geometry : &detail::cornerStockGeometry();
    else if constexpr (Kind == ShapeKind::crossLine3Axis)
        return geometry ? geometry : &detail::crossLine3AxisStockGeometry();
    else if constexpr (Kind == ShapeKind::sphere)
        return geometry ? geometry : &detail::sphereStockGeometry();
    else return geometry;
}

template<ShapeKind Kind>
MeshView bodyMesh(bool fill, const detail::StaticGeometry* geometry) {
    geometry = renderGeometry<Kind>(geometry);
    if (geometry) {
        const auto& mesh = fill ? geometry->fill : geometry->line;
        return {mesh.positions.data(), static_cast<unsigned int>(mesh.positions.size()), mesh.indices.data(),
            mesh.groups, mesh.templateRange};
    }
    const auto& mesh = detail::mesh(fill);
    return {mesh.positions.data(), mesh.positionCount, mesh.indices.data(), mesh.groups};
}

template<ShapeKind Kind>
MeshView extraMesh(bool fill, const detail::StaticGeometry* geometry) {
    if constexpr (Kind != ShapeKind::cornerCube) {
        if (!fill) return {};
    }
    geometry = renderGeometry<Kind>(geometry);
    if (!geometry) return {};
    const auto& extra = fill ? geometry->fillLines : geometry->lineFaces;
    if (extra.indices.empty()) return {};
    const auto& body = fill ? geometry->fill : geometry->line;
    return {body.positions.data(), static_cast<unsigned int>(body.positions.size()), extra.indices.data(),
        extra.groups, extra.templateRange};
}

template<ShapeKind Kind>
detail::IndexRange indexRange(const MeshView& mesh, unsigned int group) {
    if (group == templateItemGroup) return mesh.templateRange;
    return group == rgbGroup ? detail::rgbIndices<renderGroupCount<Kind>>(mesh) : mesh.groups[group];
}

bool writePositions(MVertexBuffer& buffer, const MeshView& mesh) {
    static_assert(sizeof(detail::Point) == 3 * sizeof(float));
    return writeBuffer(buffer, mesh.positions, mesh.positionCount);
}

template<ShapeKind Kind>
bool writeIndices(MIndexBuffer& buffer, const MeshView& mesh, unsigned int group) {
    const auto range = indexRange<Kind>(mesh, group);
    return range.count && writeBuffer(buffer, mesh.indices + range.start, range.count);
}

template<ShapeKind Kind = ShapeKind::cube>
class GeometryOverride final : public MPxGeometryOverride {
    static constexpr bool corner = Kind == ShapeKind::cornerCube;

public:
    explicit GeometryOverride(const MObject& object) : MPxGeometryOverride(object),
        node_(static_cast<ColorCubeNode*>(MFnDependencyNode(object).userNode())) {}

    DrawAPI supportedDrawAPIs() const override { return kAllDevices; }
    bool supportsEvaluationManagerParallelUpdate() const override { return true; }
    bool supportsVP2CustomCaching() const override { return false; }
    bool requiresGeometryUpdate() const override {
        const auto flags = node_ ? node_->drawFlags() : std::uint8_t{0};
        const bool desired = ColorCubeNode::isFilled(flags);
        return uploadsPending() ||
            desired != fill_.load(std::memory_order_acquire) ||
            static_cast<int>(desired) != renderedStyle_.load(std::memory_order_acquire) ||
            geometryChanged() || (node_ && node_->needsGeometryDrawUpdate(flags, renderedDraw_));
    }
    bool requiresUpdateRenderItems(const MDagPath&) const override {
        return node_ && node_->needsGeometryDrawUpdate(node_->drawFlags(), renderedDraw_);
    }
    bool isStreamDirty(const MVertexBufferDescriptor&) override { return needsBuffers(); }
    bool isIndexingDirty(const MRenderItem&) override { return needsBuffers(); }

    void updateDG() override {
        const bool desired = node_ && node_->filled();
        const bool wasTransparent = draw_.values.transparency == 1.0f;
        if (node_) node_->readDrawSettings(draw_);
        const bool fullyTransparent = draw_.values.transparency == 1.0f;
        // 転送待ちは保持し、完全透過中の繰り返し要求だけを止める。
        if (fullyTransparent != wasTransparent)
            deferGeometryUploads_.store(fullyTransparent, std::memory_order_release);
        if (fill_.exchange(desired, std::memory_order_acq_rel) != desired)
            buffersDirty_.store(true, std::memory_order_relaxed);
        const auto revision = node_ ? node_->geometryRevision() : 0;
        if (revision != geometryRevision_.load(std::memory_order_acquire)) {
            std::atomic_store_explicit(&geometry_, node_->staticGeometry(revision), std::memory_order_release);
            geometryRevision_.store(revision, std::memory_order_release);
            buffersDirty_.store(true, std::memory_order_relaxed);
        }
    }
    void cleanUp() override {}

    void updateRenderItems(const MDagPath& path, MRenderItemList& items) override {
        const bool fill = fill_.load(std::memory_order_acquire);
        if (renderedStyle_.load(std::memory_order_relaxed) != static_cast<int>(fill)) {
            // 角の面は Line でも Fill でも塗り項目を使い、切り替え時に索引だけを差し替える。
            const auto unused = corner && !fill ? fillLineItems : bodyItems(!fill);
            if (!removeItems(items, unused)) return;
        }
        const auto& settings = draw_.values;
        if (settings.transparency >= 1.0f) {
            for (int index = 0; index < items.length(); ++index) {
                if (auto* item = items.itemAt(index)) {
                    item->setSelectionMask(selectionMask(false));
                    item->enable(false);
                }
            }
            renderedStyle_.store(static_cast<int>(fill), std::memory_order_release);
            renderedDraw_.store(draw_.stamp, std::memory_order_release);
            return;
        }
        const auto status = MGeometryUtilities::displayStatus(path);
        const auto display = filledCube::displayState(path, true, status);
        const bool highlighted = cubeDisplay::selected(status);
        const auto dormant = highlighted ? filledCube::displayState(path, false, status) : display;
        const auto geometry = std::atomic_load_explicit(&geometry_, std::memory_order_acquire);
        const auto overlay = extraMesh<Kind>(fill, geometry.get());
        const bool changeOrder = settings.drawOnTop || renderedOnTop_.load(std::memory_order_relaxed);
        const bool ready = updateItems(items, bodyItems(fill), bodyMesh<Kind>(fill, geometry.get()), display, dormant,
            highlighted, settings, changeOrder) &&
            updateItems(items, extraItems<Kind>(fill), overlay, display, dormant, highlighted, settings, changeOrder);
        renderedStyle_.store(ready ? static_cast<int>(fill) : -1, std::memory_order_release);
        if (ready) {
            renderedDraw_.store(draw_.stamp, std::memory_order_release);
            renderedOnTop_.store(settings.drawOnTop, std::memory_order_relaxed);
        }
    }

    void populateGeometry(const MGeometryRequirements& requirements, const MRenderItemList& items,
        MGeometry& geometry) override {
        const bool fill = fill_.load(std::memory_order_acquire);
        const auto snapshot = std::atomic_load_explicit(&geometry_, std::memory_order_acquire);
        const auto mesh = bodyMesh<Kind>(fill, snapshot.get());
        const auto overlay = extraMesh<Kind>(fill, snapshot.get());
        if (!mesh.positionCount) {
            buffersDirty_.store(false, std::memory_order_relaxed);
            return;
        }
        const auto& descriptors = requirements.vertexRequirements();
        for (int i = 0; i < descriptors.length(); ++i) {
            MVertexBufferDescriptor descriptor;
            if (!descriptors.getDescriptor(i, descriptor)) return;
            if (descriptor.semantic() == MGeometry::kPosition) {
                if (descriptor.dataType() != MGeometry::kFloat || descriptor.dimension() != 3) return;
                auto* vertices = geometry.createVertexBuffer(descriptor);
                if (!vertices || !writePositions(*vertices, mesh)) return;
            } else if (detail::isColorDescriptor(descriptor)) {
                auto* colors = geometry.createVertexBuffer(descriptor);
                if (!colors || !detail::writeVertexColors<renderGroupCount<Kind>>(
                    *colors, mesh, descriptor.dimension(), overlay)) return;
            }
        }
        const auto bind = [&](ItemSet set, const MeshView& source) {
            const auto bindGroup = [&](unsigned int group) {
                const int index = items.indexOf(itemNames[set][group]);
                if (index < 0) return true;
                const auto* item = items.itemAt(index);
                auto* buffer = item ? geometry.createIndexBuffer(MGeometry::kUnsignedInt32) : nullptr;
                return buffer && writeIndices<Kind>(*buffer, source, group) && item->associateWithIndexBuffer(buffer);
            };
            for (unsigned int group = 0; group < renderGroupCount<Kind>; ++group)
                if (!bindGroup(group)) return false;
            return bindGroup(rgbGroup) && (!source.templateRange.count || bindGroup(templateItemGroup));
        };
        if (!bind(bodyItems(fill), mesh) || !bind(extraItems<Kind>(fill), overlay)) return;
        buffersDirty_.store(false, std::memory_order_relaxed);
    }

private:
    bool geometryChanged() const {
        return node_ && node_->geometryRevision() != geometryRevision_.load(std::memory_order_acquire);
    }

    bool needsBuffers() const {
        return uploadsPending() || geometryChanged() ||
            (node_ && node_->filled() != fill_.load(std::memory_order_acquire));
    }

    bool uploadsPending() const {
        return buffersDirty_.load(std::memory_order_relaxed) &&
            !deferGeometryUploads_.load(std::memory_order_acquire);
    }

    bool updateItems(MRenderItemList& items, ItemSet set, const MeshView& mesh, const DisplayState& display,
        const DisplayState& dormant, bool highlighted, const DrawSettings& settings, bool changeOrder) {
        auto* rgb = display.selectable && !highlighted && detail::rgbIndices<renderGroupCount<Kind>>(mesh).count &&
            canUseVertexColors(set, settings) ?
            ensureRgbItem(items, set) : nullptr;
        if (rgb) {
            if (changeOrder) setDrawOrder(*rgb, settings.drawOnTop);
            rgb->setSelectionMask(selectionMask(display.selectable));
            rgb->setHideOnPlayback(display.hideOnPlayback);
            rgb->enable(display.visible);
        } else if (!removeItem(items, set, rgbGroup)) {
            return false;
        }
        bool ready = true;
        for (unsigned int group = 0; group < renderGroupCount<Kind>; ++group) {
            if (!mesh.groups[group].count || (rgb && group != detail::normal)) {
                if (!removeItem(items, set, group)) return false;
                continue;
            }
            auto* item = ensureItem(items, set, group);
            if (!item) {
                ready = false;
                continue;
            }
            const auto color = withDrawTransparency(groupColor(group, display, highlighted), settings);
            const auto alternate = withDrawTransparency(groupColor(group, dormant, false), settings);
            const bool shader = !display.visible ||
                filledCube::setItemShader(*item, color, set != fillItems, false, &alternate, lineWidth(set, settings));
            if (changeOrder) setDrawOrder(*item, settings.drawOnTop);
            item->setSelectionMask(selectionMask(display.selectable));
            item->setHideOnPlayback(display.hideOnPlayback);
            item->enable(display.visible && shader);
            ready &= shader;
        }
        if (mesh.templateRange.count) {
            auto* item = ensureItem(items, set, templateItemGroup);
            if (!item) return false;
            templateItems_[set] = true;
            const auto color = withDrawTransparency(controllerTemplate::displayColor(dormant.color), settings);
            const bool shader = !display.visible ||
                filledCube::setItemShader(*item, color, set != fillItems, false, Kind != ShapeKind::cube ? &color : nullptr,
                    lineWidth(set, settings));
            if (changeOrder) setDrawOrder(*item, settings.drawOnTop);
            item->setSelectionMask(selectionMask(false));
            item->setHideOnPlayback(display.hideOnPlayback);
            item->enable(display.visible && shader);
            return ready && shader;
        }
        if (templateItems_[set]) {
            if (!removeItem(items, set, templateItemGroup)) return false;
            templateItems_[set] = false;
        }
        return ready;
    }

    static bool removeItem(MRenderItemList& items, ItemSet set, unsigned int group) {
        const int index = items.indexOf(itemNames[set][group]);
        if (index >= 0 && !items.removeAt(index)) {
            if (auto* item = items.itemAt(index)) item->enable(false);
            return false;
        }
        return true;
    }

    bool removeItems(MRenderItemList& items, ItemSet set) {
        for (unsigned int group = 0; group < renderGroupCount<Kind>; ++group)
            if (!removeItem(items, set, group)) return false;
        if (!removeItem(items, set, rgbGroup) ||
            (templateItems_[set] && !removeItem(items, set, templateItemGroup))) return false;
        templateItems_[set] = false;
        return true;
    }

    MRenderItem* ensureRgbItem(MRenderItemList& items, ItemSet set) {
        const bool edges = set != fillItems;
        const int index = items.indexOf(itemNames[set][rgbGroup]);
        if (index >= 0) {
            auto* item = items.itemAt(index);
            return item && filledCube::setItemCPVShader(*item, edges, false, true) ? item : nullptr;
        }
        auto* item = createItem(set, rgbGroup);
        if (!item) return nullptr;
        if (!filledCube::setItemCPVShader(*item, edges, false, true) || !detail::cpvDescriptor(*item) ||
            !items.append(item)) {
            MRenderItem::Destroy(item);
            return nullptr;
        }
        buffersDirty_.store(true, std::memory_order_relaxed);
        return item;
    }

    MRenderItem* ensureItem(MRenderItemList& items, ItemSet set, unsigned int group) {
        const int index = items.indexOf(itemNames[set][group]);
        if (index >= 0) return items.itemAt(index);
        auto* item = createItem(set, group);
        if (!item) return nullptr;
        if (!items.append(item)) {
            MRenderItem::Destroy(item);
            return nullptr;
        }
        buffersDirty_.store(true, std::memory_order_relaxed);
        return item;
    }

    const ColorCubeNode* node_;
    std::atomic<bool> fill_{false};
    std::atomic<bool> buffersDirty_{true};
    std::atomic<bool> deferGeometryUploads_{false};
    std::atomic<int> renderedStyle_{-1};
    std::atomic<std::uint64_t> renderedDraw_{0};
    std::atomic<bool> renderedOnTop_{false};
    std::array<bool, 3> templateItems_{};
    detail::DrawSample draw_;
    std::atomic<std::uint64_t> geometryRevision_{0};
    std::shared_ptr<const detail::StaticGeometry> geometry_;
};

struct ColorBuffers {
    explicit ColorBuffers(const MVertexBufferDescriptor& descriptor)
        : colors(descriptor), indices(MGeometry::kUnsignedInt32) {}

    MVertexBuffer colors;
    MIndexBuffer indices;
};

struct Buffers {
    explicit Buffers(MRenderer& owner)
        : renderer(&owner), manager(owner.getShaderManager()), api(owner.drawAPI()),
          positions(MVertexBufferDescriptor("", MGeometry::kPosition, MGeometry::kFloat, 3)) {}

    bool matches(MRenderer* current) const {
        return current == renderer && current->getShaderManager() == manager && current->drawAPI() == api;
    }

    const MRenderer* renderer;
    const MShaderManager* manager;
    DrawAPI api;
    MVertexBuffer positions;
    std::array<std::unique_ptr<MIndexBuffer>, groupCount> indices;
    std::array<std::unique_ptr<MIndexBuffer>, groupCount> extraIndices;
    std::unique_ptr<MIndexBuffer> templateIndices;
    std::unique_ptr<MIndexBuffer> extraTemplateIndices;
    std::shared_ptr<ColorBuffers> rgb;
    std::shared_ptr<ColorBuffers> extraRgb;
};

std::mutex buffersMutex;
std::weak_ptr<Buffers> sharedBuffers[static_cast<unsigned int>(ShapeKind::sphere) + 1][2];

template<ShapeKind Kind>
std::shared_ptr<Buffers> createBuffers(MRenderer& renderer, const MeshView& mesh, const MeshView& extra) {
    auto buffers = std::make_shared<Buffers>(renderer);
    if (mesh.positionCount && !writePositions(buffers->positions, mesh)) return nullptr;
    const auto buildIndices = [](auto& indices, const MeshView& source) {
        for (unsigned int group = 0; group < renderGroupCount<Kind>; ++group) {
            if (!source.groups[group].count) continue;
            auto buffer = std::make_unique<MIndexBuffer>(MGeometry::kUnsignedInt32);
            if (!writeIndices<Kind>(*buffer, source, group)) return false;
            indices[group] = std::move(buffer);
        }
        return true;
    };
    if (!buildIndices(buffers->indices, mesh) || !buildIndices(buffers->extraIndices, extra)) return nullptr;
    const auto buildTemplateIndices = [](auto& target, const MeshView& source) {
        if (!source.templateRange.count) return true;
        target = std::make_unique<MIndexBuffer>(MGeometry::kUnsignedInt32);
        return writeIndices<Kind>(*target, source, templateItemGroup);
    };
    if (!buildTemplateIndices(buffers->templateIndices, mesh) ||
        !buildTemplateIndices(buffers->extraTemplateIndices, extra)) return nullptr;
    return buffers;
}

template<ShapeKind Kind>
std::shared_ptr<Buffers> buffersFor(MRenderer* renderer, bool fill) {
    if (!renderer || !renderer->getShaderManager()) return nullptr;
    const std::lock_guard<std::mutex> lock(buffersMutex);
    auto& shared = sharedBuffers[static_cast<unsigned int>(Kind)][fill];
    auto buffers = shared.lock();
    if (buffers && buffers->matches(renderer)) return buffers;
    buffers = createBuffers<Kind>(*renderer, bodyMesh<Kind>(fill, nullptr), extraMesh<Kind>(fill, nullptr));
    shared = buffers;
    return buffers;
}

template<ShapeKind Kind>
std::shared_ptr<ColorBuffers> colorBuffersFor(std::shared_ptr<ColorBuffers>& cached, const MeshView& mesh,
    const MVertexBufferDescriptor& descriptor) {
    const std::lock_guard<std::mutex> lock(buffersMutex);
    if (cached) {
        const auto& previous = cached->colors.descriptor();
        if (previous.dimension() == descriptor.dimension() && previous.name() == descriptor.name()) return cached;
    }
    auto colors = std::make_shared<ColorBuffers>(descriptor);
    if (!detail::writeVertexColors<renderGroupCount<Kind>>(colors->colors, mesh, descriptor.dimension()) ||
        !writeIndices<Kind>(colors->indices, mesh, rgbGroup)) return nullptr;
    cached = colors;
    return colors;
}

template<ShapeKind Kind>
unsigned int drawableItemCount(const MeshView& mesh, bool compact) {
    unsigned int count = mesh.templateRange.count ? 1U : 0U;
    if (compact) return count + (mesh.groups[detail::normal].count ? 1U : 0U) +
        (detail::rgbIndices<renderGroupCount<Kind>>(mesh).count ? 1U : 0U);
    for (unsigned int group = 0; group < renderGroupCount<Kind>; ++group)
        if (mesh.groups[group].count) ++count;
    return count;
}

template<ShapeKind Kind>
bool hasColorIndices(const std::array<std::unique_ptr<MIndexBuffer>, groupCount>& indices) {
    if constexpr (Kind == ShapeKind::sphere) {
        return std::any_of(indices.begin() + detail::axisX, indices.end(), [](const auto& index) { return bool(index); });
    } else {
        return indices[detail::axisX] || indices[detail::axisY] || indices[detail::axisZ];
    }
}

struct Appearance {
    DisplayState display{};
    bool highlighted = false;
    bool selected = false;

    bool operator==(const Appearance& other) const {
        return display.visible == other.display.visible && display.selectable == other.display.selectable &&
            display.hideOnPlayback == other.display.hideOnPlayback && display.color == other.display.color &&
            highlighted == other.highlighted && selected == other.selected;
    }
};

struct SceneState {
    MDagPath path;
    MMatrix matrix;
    Appearance appearance;
    bool fill = false;
    bool mirroredWithScale = false;

    bool operator==(const SceneState& other) const {
        return path == other.path && matrix == other.matrix && fill == other.fill &&
            mirroredWithScale == other.mirroredWithScale && appearance == other.appearance;
    }
};

template<ShapeKind Kind = ShapeKind::cube>
class SubSceneOverride final : public MPxSubSceneOverride {
    using Node = DeformableColorCubeNode<Kind>;
    static constexpr bool corner = Kind == ShapeKind::cornerCube;

public:
    explicit SubSceneOverride(const MObject& object) : MPxSubSceneOverride(object),
        object_(object), node_(static_cast<Node*>(MFnDependencyNode(object).userNode())) {}

    DrawAPI supportedDrawAPIs() const override { return kAllDevices; }

    bool requiresUpdate(const MSubSceneContainer& container, const MFrameContext& frame) const override {
        // 初回描画前に削除されたノードは Undo 履歴に残っていても描画しない
        if (!object_.isValid()) return ready_ || container.count() != 0;
        const bool readDrawEarly = node_ && draw_.values.transparency == 1.0f &&
            !current_.appearance.display.visible && !current_.appearance.display.selectable;
        if (readDrawEarly) {
            const bool fill = node_->filled();
            refreshDrawSettings(fill);
            if (draw_.values.transparency == 1.0f && transparentItemsAreCurrent(container, fill)) {
                // 再表示時に、非表示中のパスと変形を読み直す。
                pathRevision_ = 0;
                scale_.stamp = 0;
                pending_.appearance.display.visible = pending_.appearance.display.selectable = false;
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
                const bool selected = cubeDisplay::selected(value);
                return Appearance{filledCube::displayState(pending_.path, highlighting, value),
                    highlighting && selected, selected};
            };
            pending_.appearance = display_.read(monitor, pending_.path, style, status, read);
        } else {
            pending_ = {};
        }
        if (!pending_.appearance.display.visible)
            return current_.appearance.display.visible && container.count() != 0;
        pending_.fill = node_ && node_->filled();
        if (node_ && !readDrawEarly) refreshDrawSettings(pending_.fill);
        if (draw_.values.transparency >= 1.0f) {
            pending_.appearance.display.visible = false;
            pending_.appearance.display.selectable = false;
            return current_.appearance.display.visible && container.count() != 0;
        }
        const auto revision = node_ ? node_->geometryRevision() : 0;
        if (revision != geometryRevision_) refreshGeometry(revision);
        const auto stamp = node_ ? node_->scaleStamp() : 0;
        pending_.mirroredWithScale = node_ &&
            (scale_.stamp != stamp || !scale_.identity || scale_.time.has_value()) &&
            node_->applyScale(pending_.matrix, corner || pending_.fill, scale_, stamp);
        const bool compact = wantsCompact();
        const auto expected = geometry_ ? itemCounts_[pending_.fill][compact] : stockItemCount<Kind>(pending_.fill, compact);
        if (geometry_ && (pending_.fill ? geometry_->fill.templateRange.count || geometry_->fillLines.templateRange.count :
            geometry_->line.templateRange.count)) {
            pendingTemplateColor_ = controllerTemplate::displayColor(pending_.appearance.display.color);
            if (pendingTemplateColor_ != appliedTemplateColor_) return true;
        }
        return !ready_ || drawDirty_ || bufferRevision_ != revision || !(pending_ == current_) ||
            container.count() != expected || !buffers_->matches(MRenderer::theRenderer());
    }

    void update(MSubSceneContainer& container, const MFrameContext&) override {
        // Undo で復帰するときはパス・表示状態・変形を再取得する
        if (!object_.isValid()) {
            container.clear();
            ready_ = false;
            pathRevision_ = 0;
            display_ = {};
            scale_.stamp = 0;
            return;
        }
        const auto& display = pending_.appearance.display;
        if (!display.visible) {
            disableItems(container, bufferFill_);
            current_ = pending_;
            return;
        }
        const bool fill = pending_.fill;
        auto* renderer = MRenderer::theRenderer();
        if (!buffers_ || !buffers_->matches(renderer) || fill != bufferFill_ || bufferRevision_ != geometryRevision_) {
            if (!buffers_ || !buffers_->matches(renderer)) compactAllowed_ = true;
            auto next = geometry_ ?
                (renderer && renderer->getShaderManager() ? createBuffers<Kind>(*renderer,
                    bodyMesh<Kind>(fill, geometry_.get()), extraMesh<Kind>(fill, geometry_.get())) : nullptr) :
                buffersFor<Kind>(renderer, fill);
            // 描画項目を破棄してから、関連付けていたバッファを解放する。
            container.clear();
            rgbBuffers_.reset();
            extraRgbBuffers_.reset();
            buffers_ = std::move(next);
            bufferFill_ = fill;
            bufferRevision_ = geometryRevision_;
            ready_ = false;
            if (!buffers_) return;
        }

        if (wantsCompact() != compactActive_) {
            container.clear();
            compactActive_ = wantsCompact();
            ready_ = false;
        }
        const bool rebuild = !ready_ || !current_.appearance.display.visible;
        const bool matrixChanged = rebuild || pending_.matrix != current_.matrix;
        const bool mirrored = (corner || fill) &&
            (scale_.identity ? pending_.matrix.det3x3() < 0.0 : pending_.mirroredWithScale);
        const bool appearanceChanged = rebuild || mirrored != mirrored_ || !(pending_.appearance == current_.appearance);
        if (compactActive_) {
            const bool drawn = (corner || geometry_) ? applyMeshItems(container, rebuild, matrixChanged, appearanceChanged,
                mirrored) : applyStockItems(container, true, rebuild, matrixChanged, appearanceChanged, mirrored);
            if (drawn) {
                commitUpdate(mirrored);
                return;
            }
            container.clear();
            rgbBuffers_.reset();
            extraRgbBuffers_.reset();
            compactActive_ = false;
            compactAllowed_ = false;
            ready_ = false;
        }
        const bool drawn = (corner || geometry_) ? applyMeshItems(container, rebuild || !ready_, matrixChanged,
            appearanceChanged, mirrored) : applyStockItems(container, false, rebuild || !ready_, matrixChanged,
            appearanceChanged, mirrored);
        if (!drawn) {
            disableItems(container, fill);
            ready_ = false;
            return;
        }
        commitUpdate(mirrored);
    }

    bool getSelectionPath(const MRenderItem& item, MDagPath& path) const override {
        if (!object_.isValid()) {
            path = MDagPath();
            return true;
        }
        const auto id = item.InternalObjectId();
        if (id != 0 && (id == itemIds_[templateItemGroup] || id == itemIds_[itemCount + templateItemGroup])) {
            path = MDagPath();
            return true;
        }
        path = ready_ && current_.appearance.display.selectable ? current_.path : MDagPath();
        bool face = current_.fill;
        if constexpr (corner) {
            if (!face && id != 0) {
                // Line の色面は補助項目にあるが、Fill と同じ transform を選択する。
                const auto extra = itemIds_.begin() + itemCount;
                face = std::find(extra, itemIds_.end(), id) != itemIds_.end();
            }
        }
        if ((node_ && node_->filled() != current_.fill) || (face && path.isValid() && !path.pop()))
            path = MDagPath();
        return true;
    }

private:
    void refreshDrawSettings(bool fill) const {
        if (!node_->readDrawSettings(draw_)) return;
        const auto& settings = draw_.values;
        drawDirty_ = settings.drawOnTop != appliedDraw_.drawOnTop ||
            settings.transparency != appliedDraw_.transparency ||
            (!fill && settings.lineWidth != appliedDraw_.lineWidth);
    }

    bool transparentItemsAreCurrent(const MSubSceneContainer& container, bool fill) const {
        const auto count = container.count();
        if (count == 0) return true;
        if (!ready_ || !buffers_ || !buffers_->matches(MRenderer::theRenderer()) || fill != bufferFill_ ||
            node_->geometryRevision() != bufferRevision_ || geometryRevision_ != bufferRevision_) return false;
        const auto expected = geometry_ ? itemCounts_[fill][compactActive_] : stockItemCount<Kind>(fill, compactActive_);
        if (count != expected) return false;

        const auto disabled = [&](ItemSet set, unsigned int group) {
            const auto* item = container.find(itemNames[set][group]);
            const auto slot = (set != bodyItems(fill) ? itemCount : 0U) + group;
            return item && item->InternalObjectId() == itemIds_[slot] && !item->isEnabled();
        };
        const auto allDisabled = [&](ItemSet set, const auto& indices) {
            if (compactActive_) {
                return (!indices[detail::normal] || disabled(set, detail::normal)) &&
                    (!hasColorIndices<Kind>(indices) || disabled(set, rgbGroup));
            }
            for (unsigned int group = 0; group < renderGroupCount<Kind>; ++group)
                if (indices[group] && !disabled(set, group)) return false;
            return true;
        };
        return allDisabled(bodyItems(fill), buffers_->indices) &&
            (!buffers_->templateIndices || disabled(bodyItems(fill), templateItemGroup)) &&
            (!(corner || fill) || (allDisabled(extraItems<Kind>(fill), buffers_->extraIndices) &&
                (!buffers_->extraTemplateIndices || disabled(extraItems<Kind>(fill), templateItemGroup))));
    }

    void commitUpdate(bool mirrored) {
        if (drawDirty_ || pending_.fill != current_.fill || !ready_) {
            appliedDraw_ = draw_.values;
            drawDirty_ = false;
        }
        mirrored_ = mirrored;
        appliedTemplateColor_ = pendingTemplateColor_;
        current_ = pending_;
        ready_ = true;
    }

    void refreshGeometry(std::uint64_t revision) const {
        geometry_ = node_ ? node_->staticGeometry(revision) : nullptr;
        geometryRevision_ = revision;
        if (!geometry_) return;
        const auto line = bodyMesh<Kind>(false, geometry_.get());
        const auto fill = bodyMesh<Kind>(true, geometry_.get());
        const auto overlay = extraMesh<Kind>(true, geometry_.get());
        const auto lineFaces = extraMesh<Kind>(false, geometry_.get());
        for (const bool compact : {false, true}) {
            itemCounts_[false][compact] = drawableItemCount<Kind>(line, compact) + drawableItemCount<Kind>(lineFaces, compact);
            itemCounts_[true][compact] = drawableItemCount<Kind>(fill, compact) + drawableItemCount<Kind>(overlay, compact);
        }
    }

    bool wantsCompact() const {
        return compactAllowed_ && pending_.appearance.display.selectable && !pending_.appearance.selected &&
            canUseVertexColors(corner ? fillItems : bodyItems(pending_.fill), draw_.values);
    }

    bool readPathAndMatrix(std::uint64_t graph) const {
        MStatus status;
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

    static void disableItems(MSubSceneContainer& container, bool fill) {
        const auto disable = [&](ItemSet set) {
            const auto disableGroup = [&](unsigned int group) {
                if (auto* item = container.find(itemNames[set][group])) {
                    item->setSelectionMask(selectionMask(false));
                    item->enable(false);
                }
            };
            for (unsigned int group = 0; group < renderGroupCount<Kind>; ++group) disableGroup(group);
            disableGroup(rgbGroup);
            disableGroup(templateItemGroup);
        };
        disable(bodyItems(fill));
        if constexpr (corner) disable(extraItems<Kind>(fill));
        else if (fill) disable(fillLineItems);
    }

    bool applyStockItems(MSubSceneContainer& container, bool compact, bool rebuild, bool matrixChanged,
        bool appearanceChanged, bool mirrored) {
        const bool fill = pending_.fill;
        const auto set = stockItems<Kind>(fill);
        const auto apply = [&](ItemSet items, unsigned int group) {
            return applyItem(container, items, group, rebuild, matrixChanged, appearanceChanged, mirrored);
        };
        if constexpr (Kind == ShapeKind::sphere) {
            // 既定の球は塗り面と大円を分け、輪郭の RGB は 1 項目へまとめる。
            if (fill && !apply(fillItems, detail::normal)) return false;
        } else {
            if (!apply(set, detail::normal)) return false;
        }
        if (compact) return apply(set, rgbGroup);
        for (unsigned int group = detail::axisX; group < detail::primaryGroupCount; ++group)
            if (!apply(set, group)) return false;
        return true;
    }

    bool applyMeshItems(MSubSceneContainer& container, bool rebuild, bool matrixChanged,
        bool appearanceChanged, bool mirrored) {
        const auto apply = [&](ItemSet set, const auto& indices) {
            const auto bind = [&](unsigned int group) {
                return applyItem(container, set, group, rebuild, matrixChanged, appearanceChanged, mirrored);
            };
            if (compactActive_) {
                return (!indices[detail::normal] || bind(detail::normal)) &&
                    (!hasColorIndices<Kind>(indices) || bind(rgbGroup));
            }
            for (unsigned int group = 0; group < renderGroupCount<Kind>; ++group)
                if (indices[group] && !bind(group)) return false;
            return true;
        };
        const bool fill = pending_.fill;
        const auto extra = extraItems<Kind>(fill);
        return apply(bodyItems(fill), buffers_->indices) &&
            (!buffers_->templateIndices || applyItem(container, bodyItems(fill), templateItemGroup,
                rebuild, matrixChanged, appearanceChanged, mirrored)) &&
            (!(corner || fill) || (apply(extra, buffers_->extraIndices) &&
                (!buffers_->extraTemplateIndices || applyItem(container, extra, templateItemGroup,
                    rebuild, matrixChanged, appearanceChanged, mirrored))));
    }

    bool applyItem(MSubSceneContainer& container, ItemSet set, unsigned int group, bool rebuild, bool matrixChanged,
        bool appearanceChanged, bool mirrored) {
        const bool edges = set != fillItems;
        const bool extra = set != bodyItems(pending_.fill);
        const bool useTemplate = group == templateItemGroup;
        const auto slot = (extra ? itemCount : 0U) + group;
        auto* item = container.find(itemNames[set][group]);
        if (!item) {
            item = createItem(set, group);
            if (!item) return false;
            if (!container.add(item)) {
                MRenderItem::Destroy(item);
                return false;
            }
            rebuild = true;
        }
        const auto id = item->InternalObjectId();
        rebuild |= id != itemIds_[slot];
        const auto& display = pending_.appearance.display;
        const auto& settings = draw_.values;
        const bool orderChanged = drawDirty_ && settings.drawOnTop != appliedDraw_.drawOnTop;
        const bool shaderChanged = drawDirty_ && (settings.transparency != appliedDraw_.transparency ||
            lineWidth(set, settings) != lineWidth(set, appliedDraw_));
        if (orderChanged || (rebuild && settings.drawOnTop)) setDrawOrder(*item, settings.drawOnTop);
        if (rebuild || appearanceChanged || shaderChanged || (useTemplate && pendingTemplateColor_ != appliedTemplateColor_)) {
            if (group == rgbGroup) {
                if (!filledCube::setItemCPVShader(*item, edges, mirrored, false)) return false;
            } else {
                const auto color = withDrawTransparency(useTemplate ? pendingTemplateColor_ :
                    groupColor(group, display, pending_.appearance.highlighted), settings);
                if (!filledCube::setItemShader(*item, color, edges, mirrored, nullptr, lineWidth(set, settings)))
                    return false;
            }
        }
        if (rebuild || appearanceChanged) {
            item->setSelectionMask(selectionMask(display.selectable && !useTemplate));
            item->setHideOnPlayback(display.hideOnPlayback);
        }
        if ((rebuild || matrixChanged) && !item->setMatrix(&pending_.matrix)) return false;
        if (rebuild || orderChanged) {
            MVertexBufferArray vertices;
            vertices.addBuffer("positions", &buffers_->positions);
            const auto box = geometry_ ? geometry_->bounds : stockBounds();
            if (group == rgbGroup) {
                const auto descriptor = detail::cpvDescriptor(*item);
                if (!descriptor) return false;
                auto& colorBuffers = extra ? extraRgbBuffers_ : rgbBuffers_;
                const auto mesh = extra ? extraMesh<Kind>(pending_.fill, geometry_.get()) :
                    bodyMesh<Kind>(pending_.fill, geometry_.get());
                colorBuffers = colorBuffersFor<Kind>(extra ? buffers_->extraRgb : buffers_->rgb, mesh, *descriptor);
                if (!colorBuffers) return false;
                vertices.addBuffer("colors", &colorBuffers->colors);
                if (!setGeometryForRenderItem(*item, vertices, colorBuffers->indices, &box)) return false;
            } else if (useTemplate) {
                const auto& indices = extra ? buffers_->extraTemplateIndices : buffers_->templateIndices;
                if (!setGeometryForRenderItem(*item, vertices, *indices, &box)) return false;
            } else {
                const auto& indices = extra ? buffers_->extraIndices : buffers_->indices;
                if (!setGeometryForRenderItem(*item, vertices, *indices[group], &box)) return false;
            }
        }
        if (!item->isEnabled()) item->enable(true);
        itemIds_[slot] = id;
        return true;
    }

    const MObjectHandle object_;
    const Node* node_;
    mutable SceneState pending_;
    mutable typename Node::ScaleSample scale_;
    mutable displayCache::DisplayCache<Appearance> display_;
    mutable detail::DrawSample draw_;
    mutable bool drawDirty_ = false;
    mutable std::uint64_t pathRevision_ = 0;
    mutable std::uint64_t geometryRevision_ = 0;
    mutable std::shared_ptr<const detail::StaticGeometry> geometry_;
    mutable MColor pendingTemplateColor_;
    MColor appliedTemplateColor_;
    mutable unsigned int itemCounts_[2][2]{};
    SceneState current_;
    DrawSettings appliedDraw_;
    std::shared_ptr<Buffers> buffers_;
    std::shared_ptr<ColorBuffers> rgbBuffers_;
    std::shared_ptr<ColorBuffers> extraRgbBuffers_;
    std::array<MUint64, itemCount * 2> itemIds_{};
    std::uint64_t bufferRevision_ = 0;
    bool bufferFill_ = false;
    bool compactAllowed_ = true;
    bool compactActive_ = false;
    bool mirrored_ = false;
    bool ready_ = false;
};

}

void* createFixedNode() {
    using Attributes = AttributeSet<ShapeKind::cube>;
    return new ColorCubeNode(Attributes::fixedShape, Attributes::fixedDraw, true);
}
MStatus initializeFixedNode() {
    using Attributes = AttributeSet<ShapeKind::cube>;
    return ColorCubeNode::initialize(Attributes::fixedShape, Attributes::fixedDraw);
}
void* createDeformableNode() { return new DeformableColorCubeNode<>; }
MStatus initializeDeformableNode() { return DeformableColorCubeNode<>::initialize(); }
MPxGeometryOverride* createFixedGeometryOverride(const MObject& object) { return new GeometryOverride<>(object); }
MPxSubSceneOverride* createDeformableSubSceneOverride(const MObject& object) { return new SubSceneOverride<>(object); }

void* createFixedCornerNode() {
    using Attributes = AttributeSet<ShapeKind::cornerCube>;
    return new ColorCubeNode(Attributes::fixedShape, Attributes::fixedDraw, true);
}
MStatus initializeFixedCornerNode() {
    using Attributes = AttributeSet<ShapeKind::cornerCube>;
    return ColorCubeNode::initialize(Attributes::fixedShape, Attributes::fixedDraw);
}
void* createDeformableCornerNode() { return new DeformableColorCubeNode<ShapeKind::cornerCube>; }
MStatus initializeDeformableCornerNode() { return DeformableColorCubeNode<ShapeKind::cornerCube>::initialize(); }
MPxGeometryOverride* createFixedCornerGeometryOverride(const MObject& object) {
    return new GeometryOverride<ShapeKind::cornerCube>(object);
}
MPxSubSceneOverride* createDeformableCornerSubSceneOverride(const MObject& object) {
    return new SubSceneOverride<ShapeKind::cornerCube>(object);
}

void* createFixedCrossLine3AxisNode() {
    using Attributes = AttributeSet<ShapeKind::crossLine3Axis>;
    return new ColorCubeNode(Attributes::fixedShape, Attributes::fixedDraw, true);
}
MStatus initializeFixedCrossLine3AxisNode() {
    using Attributes = AttributeSet<ShapeKind::crossLine3Axis>;
    return ColorCubeNode::initialize(Attributes::fixedShape, Attributes::fixedDraw);
}
void* createDeformableCrossLine3AxisNode() { return new DeformableColorCubeNode<ShapeKind::crossLine3Axis>; }
MStatus initializeDeformableCrossLine3AxisNode() { return DeformableColorCubeNode<ShapeKind::crossLine3Axis>::initialize(); }
MPxGeometryOverride* createFixedCrossLine3AxisGeometryOverride(const MObject& object) {
    return new GeometryOverride<ShapeKind::crossLine3Axis>(object);
}
MPxSubSceneOverride* createDeformableCrossLine3AxisSubSceneOverride(const MObject& object) {
    return new SubSceneOverride<ShapeKind::crossLine3Axis>(object);
}

void* createFixedSphereNode() {
    using Attributes = AttributeSet<ShapeKind::sphere>;
    return new ColorCubeNode(Attributes::fixedShape, Attributes::fixedDraw, true);
}
MStatus initializeFixedSphereNode() {
    using Attributes = AttributeSet<ShapeKind::sphere>;
    return ColorCubeNode::initialize(Attributes::fixedShape, Attributes::fixedDraw);
}
void* createDeformableSphereNode() { return new DeformableColorCubeNode<ShapeKind::sphere>; }
MStatus initializeDeformableSphereNode() { return DeformableColorCubeNode<ShapeKind::sphere>::initialize(); }
MPxGeometryOverride* createFixedSphereGeometryOverride(const MObject& object) {
    return new GeometryOverride<ShapeKind::sphere>(object);
}
MPxSubSceneOverride* createDeformableSphereSubSceneOverride(const MObject& object) {
    return new SubSceneOverride<ShapeKind::sphere>(object);
}

void cleanupDrawResources() {
    const std::lock_guard<std::mutex> lock(buffersMutex);
    for (auto& variant : sharedBuffers)
        for (auto& shared : variant) shared.reset();
}

}
