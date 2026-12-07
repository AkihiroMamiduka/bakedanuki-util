#include "bdUtilNodes/nodes/ColorCubeShape.h"
#include "bdUtilNodes/attributes/Double3Attribute.h"
#include "bdUtilNodes/draw/CubeDisplayColor.h"
#include "bdUtilNodes/draw/FilledCubeDraw.h"
#include "bdUtilNodes/nodes/FixedCubeAdjustment.h"
#include "bdUtilNodes/nodes/LocatorChannelBox.h"
#include "ColorCubeGeometry.h"
#include "ColorCubeVertexColors.h"
#include "DeformableCubeDisplayStateCache.h"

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
#include <maya/MFnEnumAttribute.h>
#include <maya/MFnNumericAttribute.h>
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

namespace bdUtilNodes::colorCube {

const ShapeType fixed{"bdCtrlShp_ColorCube", MTypeId(0x00142727), "drawdb/geometry/bdCtrlShp_ColorCube"};
const ShapeType deformable{"bdCtrlShp_DeformableColorCube", MTypeId(0x00142728),
    "drawdb/subscene/bdCtrlShp_DeformableColorCube"};
const MString registrant("bdColorCubeShape");

namespace {
using namespace MHWRender;
using filledCube::DisplayState;
namespace displayCache = bdUtilNodes::deformableCubeDisplay;
using detail::groupCount;

constexpr unsigned int rgbGroup = groupCount;
constexpr unsigned int itemCount = groupCount + 1;
const MString itemNames[2][groupCount + 1] = {
    {"bdColorCubeLine", "bdColorCubeLineX", "bdColorCubeLineY", "bdColorCubeLineZ", "bdColorCubeLineRGB"},
    {"bdColorCubeFill", "bdColorCubeFillX", "bdColorCubeFillY", "bdColorCubeFillZ", "bdColorCubeFillRGB"},
};
const MColor axisColors[] = {MColor(1.0f, 0.0f, 0.0f), MColor(0.0f, 1.0f, 0.0f), MColor(0.0f, 0.0f, 1.0f)};
MObject fixedStyle, deformableStyle;

MBoundingBox bounds() {
    return MBoundingBox(MPoint(-0.5, -0.5, -0.5), MPoint(0.5, 0.5, 0.5));
}

MSelectionMask selectionMask(bool selectable) {
    return selectable ? MSelectionMask(MSelectionMask::kSelectLocators) : MSelectionMask();
}

class ColorCubeNode : public MPxLocatorNode {
public:
    explicit ColorCubeNode(const MObject& attribute) : styleAttribute_(attribute) {}

    static MStatus initialize(MObject& attribute) {
        MStatus status;
        MFnEnumAttribute enumeration;
        attribute = enumeration.create("drawStyle", "drawStyle", 0, &status);
        if (!status) return status;
        status = enumeration.addField("Line", 0);
        if (!status) return status;
        status = enumeration.addField("Fill", 1);
        if (!status) return status;
        status = fixedCube::configureStaticShapeAttribute(attribute);
        return status ? addAttribute(attribute) : status;
    }

    void postConstructor() override {
        MPxLocatorNode::postConstructor();
        hideLocatorPositionAndScale(thisMObject());
    }

    bool isBounded() const override { return true; }
    MBoundingBox boundingBox() const override { return bounds(); }
    MSelectionMask getShapeSelectionMask() const override { return selectionMask(true); }
    bool filled() const { return fill_.load(std::memory_order_acquire); }

    bool setInternalValue(const MPlug& plug, const MDataHandle& data) override {
        if (plug.attribute() != styleAttribute_) return MPxLocatorNode::setInternalValue(plug, data);
        setFill(data.asShort() == 1);
        return false;
    }

    void copyInternalData(MPxNode* source) override {
        MPxLocatorNode::copyInternalData(source);
        if (const auto* original = dynamic_cast<ColorCubeNode*>(source)) setFill(original->filled());
    }

    MStatus legalConnection(const MPlug& plug, const MPlug& other, bool asSrc, bool& legal) const override {
        if (!asSrc && plug.attribute() == styleAttribute_) {
            legal = false;
            return MS::kSuccess;
        }
        return MPxLocatorNode::legalConnection(plug, other, asSrc, legal);
    }

    void getCacheSetup(const MEvaluationNode& evaluationNode, MNodeCacheDisablingInfo& disablingInfo,
        MNodeCacheSetupInfo& setupInfo, MObjectArray& monitoredAttributes) const override {
        MPxLocatorNode::getCacheSetup(evaluationNode, disablingInfo, setupInfo, monitoredAttributes);
        setupInfo.setPreference(MNodeCacheSetupInfo::kWantToCacheByDefault, true);
    }

private:
    void setFill(bool fill) {
        if (fill_.exchange(fill, std::memory_order_acq_rel) != fill)
            MRenderer::setGeometryDrawDirty(thisMObject(), false);
    }

    const MObject& styleAttribute_;
    std::atomic<bool> fill_{false};
};

class DeformableColorCubeNode final : public ColorCubeNode {
    static constexpr unsigned int compoundInput = 1;
    static constexpr unsigned int inputMask = 0x0f;
    static constexpr unsigned int connectionsUnknown = 0x10;
    static constexpr std::uint64_t generationStep = 0x20;
    static constexpr std::uint64_t connectionBits = inputMask | connectionsUnknown;

public:
    DeformableColorCubeNode() : ColorCubeNode(deformableStyle) {}

    struct ScaleSample {
        std::array<double, 3> values{1.0, 1.0, 1.0};
        std::uint64_t stamp = generationStep;
        std::optional<MTime> time;
        bool identity = true;
    };

    static MStatus initialize() {
        auto status = ColorCubeNode::initialize(deformableStyle);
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
        const auto stamp = scaleStamp_.load(std::memory_order_acquire);
        if (identityStamp_.load(std::memory_order_acquire) == stamp) return bounds();
        const auto sample = readScale(stamp);
        if (!sample || sample->identity) return bounds();
        const auto& values = sample->values;
        return MBoundingBox(MPoint(-0.5 * values[0], -0.5 * values[1], -0.5 * values[2]),
            MPoint(0.5 * values[0], 0.5 * values[1], 0.5 * values[2]));
    }

    std::uint64_t scaleStamp() const { return scaleStamp_.load(std::memory_order_acquire); }

    bool applyScale(MMatrix& world, bool fill, ScaleSample& sample, std::uint64_t stamp) const {
        if (sample.stamp != stamp ||
            (sample.time && (!MDGContext::current().isNormal() || MAnimControl::currentTime() != *sample.time))) {
            if (const auto next = readScale(stamp)) sample = *next;
        }
        if (sample.identity) return false;

        // 退化した拡縮でも、カリングの向きは元の DAG 行列から決める。
        const bool mirrored = fill && world.det3x3() < 0.0;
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
                sample.values[axis] = std::isfinite(value) ? std::abs(value) : 1.0;
                sample.identity &= sample.values[axis] == 1.0;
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

    static MObject scale_;
    static std::array<MObject, 3> children_;
    static thread_local const DeformableColorCubeNode* readingScale_;
    mutable std::atomic<std::uint64_t> scaleStamp_{generationStep};
    mutable std::atomic<std::uint64_t> identityStamp_{generationStep};
    mutable std::mutex scaleMutex_;
    mutable ScaleSample cachedScale_;
};

MObject DeformableColorCubeNode::scale_;
std::array<MObject, 3> DeformableColorCubeNode::children_;
thread_local const DeformableColorCubeNode* DeformableColorCubeNode::readingScale_ = nullptr;

MColor groupColor(unsigned int group, const DisplayState& display, bool highlighted) {
    return group == detail::normal || highlighted || !display.selectable ? display.color : axisColors[group - 1];
}

MRenderItem* createItem(bool fill, unsigned int group) {
    auto* item = MRenderItem::Create(itemNames[fill][group], MRenderItem::NonMaterialSceneItem,
        fill ? MGeometry::kTriangles : MGeometry::kLines);
    if (item) {
        filledCube::configureItem(*item, !fill);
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

bool writePositions(MVertexBuffer& buffer, const detail::Mesh& mesh) {
    static_assert(sizeof(detail::Point) == 3 * sizeof(float));
    return writeBuffer(buffer, mesh.positions.data(), mesh.positionCount);
}

bool writeIndices(MIndexBuffer& buffer, const detail::Mesh& mesh, unsigned int group) {
    const auto range = group == rgbGroup ? detail::rgbIndices(mesh) : mesh.groups[group];
    return writeBuffer(buffer, mesh.indices.data() + range.start, range.count);
}

class GeometryOverride final : public MPxGeometryOverride {
public:
    explicit GeometryOverride(const MObject& object) : MPxGeometryOverride(object),
        node_(static_cast<ColorCubeNode*>(MFnDependencyNode(object).userNode())) {}

    DrawAPI supportedDrawAPIs() const override { return kAllDevices; }
    bool supportsEvaluationManagerParallelUpdate() const override { return true; }
    bool supportsVP2CustomCaching() const override { return false; }
    bool requiresGeometryUpdate() const override {
        const bool desired = node_ && node_->filled();
        return buffersDirty_.load(std::memory_order_relaxed) ||
            desired != fill_.load(std::memory_order_acquire) ||
            static_cast<int>(desired) != renderedStyle_.load(std::memory_order_acquire);
    }
    bool isStreamDirty(const MVertexBufferDescriptor&) override { return needsBuffers(); }
    bool isIndexingDirty(const MRenderItem&) override { return needsBuffers(); }

    void updateDG() override {
        const bool desired = node_ && node_->filled();
        if (fill_.exchange(desired, std::memory_order_acq_rel) != desired)
            buffersDirty_.store(true, std::memory_order_relaxed);
    }
    void cleanUp() override {}

    void updateRenderItems(const MDagPath& path, MRenderItemList& items) override {
        const bool fill = fill_.load(std::memory_order_acquire);
        if (renderedStyle_.load(std::memory_order_relaxed) != static_cast<int>(fill) && !removeItems(items, !fill))
            return;
        const auto status = MGeometryUtilities::displayStatus(path);
        const auto display = filledCube::displayState(path, true, status);
        const bool highlighted = cubeDisplay::selected(status);
        const auto dormant = highlighted ? filledCube::displayState(path, false, status) : display;
        auto* rgb = display.selectable && !highlighted ? ensureRgbItem(items, fill) : nullptr;
        if (rgb) {
            for (unsigned int group = detail::axisX; group < groupCount; ++group)
                if (!removeItem(items, fill, group)) return;
            rgb->setSelectionMask(selectionMask(display.selectable));
            rgb->setHideOnPlayback(display.hideOnPlayback);
            rgb->enable(display.visible);
        } else if (!removeItem(items, fill, rgbGroup)) {
            return;
        }
        bool ready = true;
        const unsigned int uniformCount = rgb ? 1 : groupCount;
        for (unsigned int group = 0; group < uniformCount; ++group) {
            auto* item = ensureItem(items, fill, group);
            if (!item) {
                ready = false;
                continue;
            }
            const auto color = groupColor(group, display, highlighted);
            const auto alternate = groupColor(group, dormant, false);
            const bool shader = !display.visible || filledCube::setItemShader(*item, color, !fill, false, &alternate);
            item->setSelectionMask(selectionMask(display.selectable));
            item->setHideOnPlayback(display.hideOnPlayback);
            item->enable(display.visible && shader);
            ready &= shader;
        }
        renderedStyle_.store(ready ? static_cast<int>(fill) : -1, std::memory_order_release);
    }

    void populateGeometry(const MGeometryRequirements& requirements, const MRenderItemList& items,
        MGeometry& geometry) override {
        const bool fill = fill_.load(std::memory_order_acquire);
        const auto& mesh = detail::mesh(fill);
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
                if (!colors || !detail::writeVertexColors(*colors, mesh, descriptor.dimension())) return;
            }
        }
        const auto bind = [&](unsigned int group) {
            const int index = items.indexOf(itemNames[fill][group]);
            const auto* item = index < 0 ? nullptr : items.itemAt(index);
            auto* buffer = item ? geometry.createIndexBuffer(MGeometry::kUnsignedInt32) : nullptr;
            return buffer && writeIndices(*buffer, mesh, group) && item->associateWithIndexBuffer(buffer);
        };
        if (!bind(detail::normal)) return;
        if (items.indexOf(itemNames[fill][rgbGroup]) >= 0) {
            if (!bind(rgbGroup)) return;
        } else {
            for (unsigned int group = detail::axisX; group < groupCount; ++group)
                if (!bind(group)) return;
        }
        buffersDirty_.store(false, std::memory_order_relaxed);
    }

private:
    bool needsBuffers() const {
        return buffersDirty_.load(std::memory_order_relaxed) ||
            (node_ && node_->filled() != fill_.load(std::memory_order_acquire));
    }

    static bool removeItem(MRenderItemList& items, bool fill, unsigned int group) {
        const int index = items.indexOf(itemNames[fill][group]);
        if (index >= 0 && !items.removeAt(index)) {
            if (auto* item = items.itemAt(index)) item->enable(false);
            return false;
        }
        return true;
    }

    static bool removeItems(MRenderItemList& items, bool fill) {
        for (unsigned int group = 0; group < itemCount; ++group)
            if (!removeItem(items, fill, group)) return false;
        return true;
    }

    MRenderItem* ensureRgbItem(MRenderItemList& items, bool fill) {
        const int index = items.indexOf(itemNames[fill][rgbGroup]);
        if (index >= 0) {
            auto* item = items.itemAt(index);
            return item && filledCube::setItemCPVShader(*item, !fill, false, true) ? item : nullptr;
        }
        auto* item = createItem(fill, rgbGroup);
        if (!item) return nullptr;
        if (!filledCube::setItemCPVShader(*item, !fill, false, true) || !detail::cpvDescriptor(*item) ||
            !items.append(item)) {
            MRenderItem::Destroy(item);
            return nullptr;
        }
        buffersDirty_.store(true, std::memory_order_relaxed);
        return item;
    }

    MRenderItem* ensureItem(MRenderItemList& items, bool fill, unsigned int group) {
        const int index = items.indexOf(itemNames[fill][group]);
        if (index >= 0) return items.itemAt(index);
        auto* item = createItem(fill, group);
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
    std::atomic<int> renderedStyle_{-1};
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
    std::shared_ptr<ColorBuffers> rgb;
};

std::mutex buffersMutex;
std::weak_ptr<Buffers> sharedBuffers[2];

std::shared_ptr<Buffers> buffersFor(MRenderer* renderer, bool fill) {
    if (!renderer || !renderer->getShaderManager()) return nullptr;
    const std::lock_guard<std::mutex> lock(buffersMutex);
    auto& shared = sharedBuffers[fill];
    auto buffers = shared.lock();
    if (buffers && buffers->matches(renderer)) return buffers;
    buffers = std::make_shared<Buffers>(*renderer);
    const auto& mesh = detail::mesh(fill);
    if (!writePositions(buffers->positions, mesh)) return nullptr;
    for (unsigned int group = 0; group < groupCount; ++group) {
        auto buffer = std::make_unique<MIndexBuffer>(MGeometry::kUnsignedInt32);
        if (!writeIndices(*buffer, mesh, group)) return nullptr;
        buffers->indices[group] = std::move(buffer);
    }
    shared = buffers;
    return buffers;
}

std::shared_ptr<ColorBuffers> colorBuffersFor(Buffers& buffers, bool fill, const MVertexBufferDescriptor& descriptor) {
    const std::lock_guard<std::mutex> lock(buffersMutex);
    if (buffers.rgb) {
        const auto& previous = buffers.rgb->colors.descriptor();
        if (previous.dimension() == descriptor.dimension() && previous.name() == descriptor.name()) return buffers.rgb;
    }
    auto colors = std::make_shared<ColorBuffers>(descriptor);
    const auto& mesh = detail::mesh(fill);
    if (!detail::writeVertexColors(colors->colors, mesh, descriptor.dimension()) ||
        !writeIndices(colors->indices, mesh, rgbGroup)) return nullptr;
    buffers.rgb = colors;
    return colors;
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

class SubSceneOverride final : public MPxSubSceneOverride {
public:
    explicit SubSceneOverride(const MObject& object) : MPxSubSceneOverride(object),
        object_(object), node_(static_cast<DeformableColorCubeNode*>(MFnDependencyNode(object).userNode())) {}

    DrawAPI supportedDrawAPIs() const override { return kAllDevices; }

    bool requiresUpdate(const MSubSceneContainer& container, const MFrameContext& frame) const override {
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
        const auto stamp = node_ ? node_->scaleStamp() : 0;
        pending_.mirroredWithScale = node_ &&
            (scale_.stamp != stamp || !scale_.identity || scale_.time.has_value()) &&
            node_->applyScale(pending_.matrix, pending_.fill, scale_, stamp);
        const auto expected = wantsCompact() ? 2U : groupCount;
        return !ready_ || !(pending_ == current_) || container.count() != expected ||
            !buffers_->matches(MRenderer::theRenderer());
    }

    void update(MSubSceneContainer& container, const MFrameContext&) override {
        const auto& display = pending_.appearance.display;
        if (!display.visible) {
            disableItems(container, bufferFill_);
            current_ = pending_;
            return;
        }
        const bool fill = pending_.fill;
        auto* renderer = MRenderer::theRenderer();
        if (!buffers_ || !buffers_->matches(renderer) || fill != bufferFill_) {
            if (!buffers_ || !buffers_->matches(renderer)) compactAllowed_ = true;
            auto next = buffersFor(renderer, fill);
            // 描画項目を破棄してから、関連付けていたバッファを解放する。
            container.clear();
            rgbBuffers_.reset();
            buffers_ = std::move(next);
            bufferFill_ = fill;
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
        const bool mirrored = fill && (scale_.identity ? pending_.matrix.det3x3() < 0.0 : pending_.mirroredWithScale);
        const bool appearanceChanged = rebuild || mirrored != mirrored_ || !(pending_.appearance == current_.appearance);
        if (compactActive_) {
            if (applyItem(container, detail::normal, rebuild, matrixChanged, appearanceChanged, mirrored) &&
                applyItem(container, rgbGroup, rebuild, matrixChanged, appearanceChanged, mirrored)) {
                mirrored_ = mirrored;
                current_ = pending_;
                ready_ = true;
                return;
            }
            container.clear();
            rgbBuffers_.reset();
            compactActive_ = false;
            compactAllowed_ = false;
            ready_ = false;
        }
        for (unsigned int group = 0; group < groupCount; ++group) {
            if (applyItem(container, group, rebuild || !ready_, matrixChanged, appearanceChanged, mirrored)) continue;
            disableItems(container, fill);
            ready_ = false;
            return;
        }
        mirrored_ = mirrored;
        current_ = pending_;
        ready_ = true;
    }

    bool getSelectionPath(const MRenderItem&, MDagPath& path) const override {
        path = ready_ && current_.appearance.display.selectable ? current_.path : MDagPath();
        if ((node_ && node_->filled() != current_.fill) || (current_.fill && path.isValid() && !path.pop()))
            path = MDagPath();
        return true;
    }

private:
    bool wantsCompact() const {
        return compactAllowed_ && pending_.appearance.display.selectable && !pending_.appearance.selected;
    }

    bool readPathAndMatrix(std::uint64_t graph) const {
        MStatus status;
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

    static void disableItems(MSubSceneContainer& container, bool fill) {
        for (unsigned int group = 0; group < itemCount; ++group)
            if (auto* item = container.find(itemNames[fill][group])) item->enable(false);
    }

    bool applyItem(MSubSceneContainer& container, unsigned int group, bool rebuild, bool matrixChanged,
        bool appearanceChanged, bool mirrored) {
        const bool fill = pending_.fill;
        auto* item = container.find(itemNames[fill][group]);
        if (!item) {
            item = createItem(fill, group);
            if (!item) return false;
            if (!container.add(item)) {
                MRenderItem::Destroy(item);
                return false;
            }
            rebuild = true;
        }
        const auto id = item->InternalObjectId();
        rebuild |= id != itemIds_[group];
        const auto& display = pending_.appearance.display;
        if (rebuild || appearanceChanged) {
            if (group == rgbGroup) {
                if (!filledCube::setItemCPVShader(*item, !fill, mirrored, false)) return false;
            } else {
                const auto color = groupColor(group, display, pending_.appearance.highlighted);
                if (!filledCube::setItemShader(*item, color, !fill, mirrored)) return false;
            }
            item->setSelectionMask(selectionMask(display.selectable));
            item->setHideOnPlayback(display.hideOnPlayback);
        }
        if ((rebuild || matrixChanged) && !item->setMatrix(&pending_.matrix)) return false;
        if (rebuild) {
            MVertexBufferArray vertices;
            vertices.addBuffer("positions", &buffers_->positions);
            const auto box = bounds();
            if (group == rgbGroup) {
                const auto descriptor = detail::cpvDescriptor(*item);
                if (!descriptor) return false;
                rgbBuffers_ = colorBuffersFor(*buffers_, fill, *descriptor);
                if (!rgbBuffers_) return false;
                vertices.addBuffer("colors", &rgbBuffers_->colors);
                if (!setGeometryForRenderItem(*item, vertices, rgbBuffers_->indices, &box)) return false;
            } else if (!setGeometryForRenderItem(*item, vertices, *buffers_->indices[group], &box)) {
                return false;
            }
        }
        if (!item->isEnabled()) item->enable(true);
        itemIds_[group] = id;
        return true;
    }

    const MObject object_;
    const DeformableColorCubeNode* node_;
    mutable SceneState pending_;
    mutable DeformableColorCubeNode::ScaleSample scale_;
    mutable displayCache::DisplayCache<Appearance> display_;
    mutable std::uint64_t pathRevision_ = 0;
    SceneState current_;
    std::shared_ptr<Buffers> buffers_;
    std::shared_ptr<ColorBuffers> rgbBuffers_;
    std::array<MUint64, itemCount> itemIds_{};
    bool bufferFill_ = false;
    bool compactAllowed_ = true;
    bool compactActive_ = false;
    bool mirrored_ = false;
    bool ready_ = false;
};

}

void* createFixedNode() { return new ColorCubeNode(fixedStyle); }
MStatus initializeFixedNode() { return ColorCubeNode::initialize(fixedStyle); }
void* createDeformableNode() { return new DeformableColorCubeNode; }
MStatus initializeDeformableNode() { return DeformableColorCubeNode::initialize(); }
MPxGeometryOverride* createFixedGeometryOverride(const MObject& object) { return new GeometryOverride(object); }
MPxSubSceneOverride* createDeformableSubSceneOverride(const MObject& object) { return new SubSceneOverride(object); }

void cleanupDrawResources() {
    const std::lock_guard<std::mutex> lock(buffersMutex);
    for (auto& shared : sharedBuffers) shared.reset();
}

}
