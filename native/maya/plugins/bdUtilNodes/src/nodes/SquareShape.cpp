#include "bdUtilNodes/nodes/SquareShape.h"
#include "bdUtilNodes/draw/CubeDisplayColor.h"
#include "bdUtilNodes/draw/FilledCubeDraw.h"
#include "DeformableCubeDisplayStateCache.h"

#include <atomic>
#include <cstdint>
#include <cstring>
#include <iterator>
#include <memory>
#include <mutex>

#include <maya/MBoundingBox.h>
#include <maya/MDagPath.h>
#include <maya/MFrameContext.h>
#include <maya/MHWGeometry.h>
#include <maya/MNodeCacheSetupInfo.h>
#include <maya/MPxGeometryOverride.h>
#include <maya/MPxLocatorNode.h>
#include <maya/MPxSubSceneOverride.h>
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

MBoundingBox bounds() {
    return MBoundingBox(MPoint(-0.5, 0.0, -0.5), MPoint(0.5, 0.0, 0.5));
}

MSelectionMask selectionMask(bool selectable) {
    return selectable ? MSelectionMask(MSelectionMask::kSelectLocators) : MSelectionMask();
}

class SquareNode final : public MPxLocatorNode {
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

MRenderItem* createLineItem() {
    auto* item = MRenderItem::Create(lineItemName, MRenderItem::NonMaterialSceneItem, MGeometry::kLines);
    if (!item) return nullptr;
    filledCube::configureItem(*item, true);
    item->setDrawMode(MGeometry::kAll);
    return item;
}

bool writePositions(MVertexBuffer& buffer) {
    auto* values = buffer.acquire(std::size(points), true);
    if (!values) return false;
    std::memcpy(values, points, sizeof(points));
    buffer.commit(values);
    return true;
}

bool writeIndices(MIndexBuffer& buffer) {
    auto* values = buffer.acquire(std::size(edges), true);
    if (!values) return false;
    std::memcpy(values, edges, sizeof(edges));
    buffer.commit(values);
    return true;
}

class GeometryOverride final : public MPxGeometryOverride {
public:
    explicit GeometryOverride(const MObject& object) : MPxGeometryOverride(object) {}
    DrawAPI supportedDrawAPIs() const override { return kAllDevices; }
    bool supportsEvaluationManagerParallelUpdate() const override { return true; }
    bool supportsVP2CustomCaching() const override { return false; }
    bool requiresGeometryUpdate() const override { return buffersDirty_.load(std::memory_order_relaxed); }
    bool isStreamDirty(const MVertexBufferDescriptor&) override { return requiresGeometryUpdate(); }
    bool isIndexingDirty(const MRenderItem&) override { return requiresGeometryUpdate(); }
    void updateDG() override {}
    void cleanUp() override {}

    void updateRenderItems(const MDagPath& path, MRenderItemList& items) override {
        const int index = items.indexOf(lineItemName);
        auto* item = index < 0 ? nullptr : items.itemAt(index);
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
        const auto& descriptors = requirements.vertexRequirements();
        for (int i = 0; i < descriptors.length(); ++i) {
            MVertexBufferDescriptor descriptor;
            if (!descriptors.getDescriptor(i, descriptor)) return;
            if (descriptor.semantic() != MGeometry::kPosition) continue;
            if (descriptor.dataType() != MGeometry::kFloat || descriptor.dimension() != 3) return;
            auto* vertices = geometry.createVertexBuffer(descriptor);
            if (!vertices || !writePositions(*vertices)) return;
        }
        const int index = items.indexOf(lineItemName);
        if (index >= 0) {
            const auto* item = items.itemAt(index);
            auto* indices = item ? geometry.createIndexBuffer(MGeometry::kUnsignedInt32) : nullptr;
            if (!indices || !writeIndices(*indices) || !item->associateWithIndexBuffer(indices)) return;
        }
        buffersDirty_.store(false, std::memory_order_relaxed);
    }

private:
    std::atomic<bool> buffersDirty_{true};
};

struct Buffers {
    explicit Buffers(MRenderer& renderer)
        : renderer(&renderer), manager(renderer.getShaderManager()), api(renderer.drawAPI()),
          positions(MVertexBufferDescriptor("", MGeometry::kPosition, MGeometry::kFloat, 3)),
          indices(MGeometry::kUnsignedInt32) {}

    bool matches(MRenderer* current) const {
        return current && renderer == current && manager == current->getShaderManager() &&
            api == current->drawAPI();
    }

    const MRenderer* renderer;
    const MShaderManager* manager;
    const DrawAPI api;
    MVertexBuffer positions;
    MIndexBuffer indices;
};

std::weak_ptr<Buffers> sharedBuffers;
std::mutex buffersMutex;

std::shared_ptr<Buffers> buffersFor(MRenderer* renderer) {
    if (!renderer || !renderer->getShaderManager()) return nullptr;
    const std::lock_guard<std::mutex> lock(buffersMutex);
    auto buffers = sharedBuffers.lock();
    if (buffers && buffers->matches(renderer)) return buffers;
    buffers = std::make_shared<Buffers>(*renderer);
    if (!writePositions(buffers->positions) || !writeIndices(buffers->indices)) return nullptr;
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

class SubSceneOverride final : public MPxSubSceneOverride {
public:
    explicit SubSceneOverride(const MObject& object) : MPxSubSceneOverride(object), object_(object) {}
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
        auto buffers = buffers_ && buffers_->matches(renderer) ? buffers_ : buffersFor(renderer);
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
            const auto box = bounds();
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
    SceneState current_;
    std::shared_ptr<Buffers> buffers_;
    MUint64 itemId_ = 0;
    bool ready_ = false;
};

}

void* createNode() { return new SquareNode; }
MStatus initializeNode() { return MS::kSuccess; }
MPxGeometryOverride* createGeometryOverride(const MObject& object) { return new GeometryOverride(object); }
MPxSubSceneOverride* createSubSceneOverride(const MObject& object) { return new SubSceneOverride(object); }
void cleanupDrawResources() {
    const std::lock_guard<std::mutex> lock(buffersMutex);
    sharedBuffers.reset();
}

}
