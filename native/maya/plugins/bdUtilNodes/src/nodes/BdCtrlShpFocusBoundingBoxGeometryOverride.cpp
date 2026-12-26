#include "bdUtilNodes/nodes/BdCtrlShpFocusBoundingBoxNode.h"
#include "bdUtilNodes/draw/FixedCubeGeometry.h"
#include "FilledCubeSubSceneBuffers.h"
#include "DeformableCubeDisplayStateCache.h"
#include "PlanarDeformationNode.h"

#include <atomic>
#include <cstring>
#include <iterator>
#include <memory>
#include <vector>

#include <maya/M3dView.h>
#include <maya/MColor.h>
#include <maya/MDagPath.h>
#include <maya/MDagPathArray.h>
#include <maya/MFnDependencyNode.h>
#include <maya/MFrameContext.h>
#include <maya/MHWGeometry.h>
#include <maya/MHWGeometryUtilities.h>
#include <maya/MObjectHandle.h>
#include <maya/MPxGeometryOverride.h>
#include <maya/MPxSubSceneOverride.h>
#include <maya/MSelectionMask.h>
#include <maya/MShaderManager.h>
#include <maya/MViewport2Renderer.h>

namespace {
using namespace MHWRender;
namespace cube = bdUtilNodes::fixedCube;
namespace display = bdUtilNodes::deformableCubeDisplay;

const MString& itemName() {
    static const MString name("bdFocusBoundingBoxWire");
    return name;
}

MRenderItem* createWire(const MString& name) {
    auto* renderer = MRenderer::theRenderer();
    const auto* shaders = renderer ? renderer->getShaderManager() : nullptr;
    if (!shaders) return nullptr;
    auto* shader = shaders->getStockShader(MShaderManager::k3dSolidShader);
    if (!shader) return nullptr;

    auto color = M3dView::templateColor();
    color.a = 1.0f;
    MRenderItem* item = nullptr;
    if (shader->setParameter("solidColor", &color.r)) {
        item = MRenderItem::Create(name, MRenderItem::NonMaterialSceneItem, MGeometry::kLines);
    }
    const bool bound = item && item->setShader(shader);
    shaders->releaseShader(shader);
    if (!bound) {
        if (item) MRenderItem::Destroy(item);
        return nullptr;
    }

    item->setDrawMode(MGeometry::kAll);
    item->setWantConsolidation(true);
    item->castsShadows(false);
    item->receivesShadows(false);
    item->setExcludedFromPostEffects(true);
    item->setExcludedFromDefaultMaterialOverride(true);
    item->setObjectTypeExclusionFlag(MFrameContext::kExcludePluginShapes);
    item->depthPriority(MRenderItem::sDormantWireDepthPriority);
    item->setSelectionMask(MSelectionMask());
    return item;
}

MRenderItem* createItem(MRenderItemList& list) {
    auto* item = createWire(itemName());
    if (!item) return nullptr;
    if (!list.append(item)) {
        MRenderItem::Destroy(item);
        return nullptr;
    }
    return item;
}

struct Visibility {
    bool visible = false;
    bool hideOnPlayback = false;
};

Visibility readVisibility(const MDagPath& path, DisplayStatus status) {
    const auto overrides = path.getDrawOverrideInfo();
    return {
        path.isVisible() && status != kInvisible && status != kIntermediateObject &&
            (!overrides.fOverrideEnabled || overrides.fEnableVisible),
        overrides.fOverrideEnabled && !overrides.fPlaybackVisible};
}

class FocusBoundingBoxGeometryOverride final : public MPxGeometryOverride {
    using Node = BdCtrlShpFocusBoundingBoxNode;

public:
    explicit FocusBoundingBoxGeometryOverride(const MObject& node)
        : MPxGeometryOverride(node),
          node_(static_cast<Node*>(MFnDependencyNode(node).userNode())) {}

    DrawAPI supportedDrawAPIs() const override { return kAllDevices; }
    bool hasUIDrawables() const override { return false; }
    bool supportsEvaluationManagerParallelUpdate() const override { return true; }
    bool supportsVP2CustomCaching() const override { return false; }

    bool requiresGeometryUpdate() const override {
        return buffersDirty_.load(std::memory_order_relaxed) ||
            previewNeedsUpdate(previewRevision_);
    }
    bool requiresUpdateRenderItems(const MDagPath&) const override {
        return previewNeedsUpdate(itemsRevision_);
    }

    void updateDG() override {
        if (!previewNeedsUpdate(previewRevision_)) return;
        const auto geometry = node_->previewGeometry();
        if (!geometry.visible || !geometry_.visible ||
            std::memcmp(geometry.vertices, geometry_.vertices, sizeof(geometry.vertices)) != 0) {
            buffersDirty_.store(geometry.visible, std::memory_order_relaxed);
        }
        geometry_ = geometry;
        previewRevision_.store(geometry_.revision, std::memory_order_release);
    }
    void cleanUp() override {}

    bool isStreamDirty(const MVertexBufferDescriptor&) override {
        return buffersDirty_.load(std::memory_order_relaxed);
    }
    bool isIndexingDirty(const MRenderItem&) override {
        // 寸法の編集時は、既存の render item に対しても頂点と辺を一緒に更新する。
        return buffersDirty_.load(std::memory_order_relaxed);
    }

    void updateRenderItems(const MDagPath& path, MRenderItemList& list) override {
        if (!geometry_.visible) {
            // 通常使用時は DAG の境界だけを保持する。
            if (list.length() != 0) {
                const int index = list.indexOf(itemName());
                if (index >= 0 && !list.removeAt(index)) return;
            }
            itemsRevision_.store(geometry_.revision, std::memory_order_release);
            return;
        }

        const int index = list.indexOf(itemName());
        auto* item = index >= 0 ? list.itemAt(index) : nullptr;
        if (!item) {
            item = createItem(list);
            if (!item) return;
            buffersDirty_.store(true, std::memory_order_relaxed);
        }
        if (item->setBoundingBox(geometry_.bounds)) {
            itemsRevision_.store(geometry_.revision, std::memory_order_release);
        }

        const auto state = readVisibility(path, MGeometryUtilities::displayStatus(path));
        item->enable(state.visible);
        item->setHideOnPlayback(state.hideOnPlayback);
    }

    void populateGeometry(
        const MGeometryRequirements& requirements, const MRenderItemList& items, MGeometry& data
    ) override {
        if (!geometry_.visible) return;
        const int index = items.indexOf(itemName());
        const auto* item = index >= 0 ? items.itemAt(index) : nullptr;
        if (!item) return;

        const auto& descriptors = requirements.vertexRequirements();
        bool positionsReady = false;
        for (int i = 0; i < descriptors.length(); ++i) {
            MVertexBufferDescriptor descriptor;
            if (!descriptors.getDescriptor(i, descriptor)) return;
            if (descriptor.semantic() != MGeometry::kPosition) continue;
            if (descriptor.dataType() != MGeometry::kFloat || descriptor.dimension() != 3) return;
            auto* buffer = data.createVertexBuffer(descriptor);
            if (!buffer) return;
            auto* values = static_cast<float*>(buffer->acquire(Node::VertexCount, true));
            if (!values) return;
            std::memcpy(values, geometry_.vertices, sizeof(geometry_.vertices));
            buffer->commit(values);
            positionsReady = true;
        }
        if (!positionsReady) return;

        auto* buffer = data.createIndexBuffer(MGeometry::kUnsignedInt32);
        if (!buffer) return;
        auto* values = buffer->acquire(std::size(cube::indices), true);
        if (!values) return;
        std::memcpy(values, cube::indices, sizeof(cube::indices));
        buffer->commit(values);
        if (item->associateWithIndexBuffer(buffer)) {
            buffersDirty_.store(false, std::memory_order_relaxed);
        }
    }

private:
    bool previewNeedsUpdate(const std::atomic<std::uint64_t>& revision) const {
        return node_ && node_->previewNeedsUpdate(revision.load(std::memory_order_acquire));
    }

    Node* node_;
    Node::Geometry geometry_;
    std::atomic<std::uint64_t> previewRevision_{0}, itemsRevision_{0};
    std::atomic<bool> buffersDirty_{false};
};

// 本体と同じ変形入力を使い、頂点を変形前のローカル座標のまま保持する。
class FocusSubScene final : public MPxSubSceneOverride {
    using Node = bdUtilNodes::deform::PlanarDeformationNode<BdCtrlShpFocusBoundingBoxNode>;
    using Buffers = bdUtilNodes::filledCube::subScene::Buffers;

    struct Instance {
        MMatrix matrix;
        Visibility display;
        bool operator==(const Instance& other) const {
            return display.visible == other.display.visible &&
                display.hideOnPlayback == other.display.hideOnPlayback && matrix == other.matrix;
        }
    };

public:
    explicit FocusSubScene(const MObject& object)
        : MPxSubSceneOverride(object), object_(object),
          node_(static_cast<Node*>(MFnDependencyNode(object).userNode())) {}

    DrawAPI supportedDrawAPIs() const override { return kAllDevices; }

    bool requiresUpdate(const MSubSceneContainer& container, const MFrameContext& frame) const override {
        // 初回描画前に削除されたノードは Undo 履歴に残っていても描画しない
        if (!object_.isValid()) return buffers_ || container.count() != 0;
        // 非表示時はパスや行列を読まない。DAG 境界はノード側で独立に計算する。
        if (node_ && node_->previewNeedsUpdate(geometry_.revision))
            geometry_ = node_->previewGeometry();
        if (!node_ || !geometry_.visible) return buffers_ || container.count() != 0;

        // インスタンスは同じ頂点を共有し、パス別に親行列と表示状態を反映する。
        auto* monitor = display::activeSubSceneDisplayMonitor();
        const auto graph = monitor && monitor->ready() ? monitor->graphRevision() : 0;
        if (!readPaths(graph)) return buffers_ || container.count() != 0;
        const auto style = frame.getDisplayStyle();
        for (unsigned int i = 0; i < paths_.length(); ++i) {
            const auto& path = paths_[i];
            auto& next = pending_[i];
            const auto status = [&] { return MGeometryUtilities::displayStatus(path); };
            const auto read = [&](DisplayStatus value) { return readVisibility(path, value); };
            next.display = visibility_[i].read(monitor, path, style, status, read);
            if (!next.display.visible) continue;
            MStatus valid;
            next.matrix = path.inclusiveMatrix(&valid);
            if (!valid) {
                pathRevision_ = 0;
                next.display.visible = false;
                continue;
            }
            node_->applyDeformation(next.matrix, sample_);
        }
        return !buffers_ || !buffers_->matches(MRenderer::theRenderer()) ||
            geometry_.revision != bound_ || container.count() != pending_.size() || pending_ != current_;
    }

    void update(MSubSceneContainer& container, const MFrameContext&) override {
        if (!object_.isValid() || !node_ || !geometry_.visible || pending_.empty()) {
            clear(container);
            visibility_.clear();
            paths_.clear();
            pending_.clear();
            pathRevision_ = 0;
            sample_.revision = 0;
            return;
        }
        // 寸法や描画環境が変わった場合だけ、枠の8頂点と12辺を転送し直す。
        auto* renderer = MRenderer::theRenderer();
        if (!buffers_ || !buffers_->matches(renderer) || geometry_.revision != bound_) {
            clear(container);
            auto shape = std::make_shared<bdUtilNodes::filledCube::ShapeGeometry>();
            for (const auto& point : geometry_.vertices)
                shape->vertices.emplace_back(point[0], point[1], point[2]);
            shape->lines.assign(std::begin(cube::indices), std::end(cube::indices));
            shape->box = geometry_.bounds;
            buffers_ = bdUtilNodes::filledCube::subScene::buffersFor(renderer, shape);
            if (!buffers_) return;
            bound_ = geometry_.revision;
        }
        if (container.count() != pending_.size()) {
            container.clear();
            current_.clear();
        }
        for (unsigned int i = 0; i < pending_.size(); ++i) {
            MString name = itemName();
            if (i) name += static_cast<int>(i);
            auto* item = container.find(name);
            const bool create = !item;
            if (create) {
                item = createWire(name);
                if (!item || !container.add(item)) {
                    if (item) MRenderItem::Destroy(item);
                    container.clear();
                    return;
                }
                MVertexBufferArray streams;
                streams.addBuffer("positions", &buffers_->vertices);
                if (!setGeometryForRenderItem(*item, streams, buffers_->edges, &geometry_.bounds)) {
                    container.clear();
                    return;
                }
            }
            // 再生中の変形と親の移動は行列にまとめ、既存の描画項目に反映する。
            auto& next = pending_[i];
            const bool init = create || i >= current_.size();
            if (next.display.visible && (init || !current_[i].display.visible ||
                    next.matrix != current_[i].matrix) && !item->setMatrix(&next.matrix)) {
                container.clear();
                return;
            }
            if (item->isEnabled() != next.display.visible) item->enable(next.display.visible);
            if (init || next.display.hideOnPlayback != current_[i].display.hideOnPlayback)
                item->setHideOnPlayback(next.display.hideOnPlayback);
        }
        current_ = pending_;
    }

    bool getSelectionPath(const MRenderItem&, MDagPath& path) const override {
        path = MDagPath();
        return true;
    }

private:
    bool readPaths(std::uint64_t graph) const {
        // DAG の変更を監視できない場合は、毎回 Maya から取得する。
        if (graph && graph == pathRevision_) return true;
        paths_.clear();
        if (!MDagPath::getAllPathsTo(object_.object(), paths_) || !paths_.length()) {
            pathRevision_ = 0;
            pending_.clear();
            return false;
        }
        pathRevision_ = graph;
        visibility_.resize(paths_.length());
        pending_.resize(paths_.length());
        return true;
    }

    void clear(MSubSceneContainer& container) {
        // VP2 が参照を解放した後にバッファを破棄する。
        container.clear();
        buffers_.reset();
        current_.clear();
    }

    const MObjectHandle object_;
    Node* node_;
    mutable Node::Geometry geometry_;
    mutable Node::MatrixSample sample_;
    mutable MDagPathArray paths_;
    mutable std::uint64_t pathRevision_ = 0;
    mutable std::vector<display::DisplayCache<Visibility>> visibility_;
    mutable std::vector<Instance> pending_;
    std::vector<Instance> current_;
    std::shared_ptr<Buffers> buffers_;
    std::uint64_t bound_ = 0;
};

}  // namespace

MHWRender::MPxSubSceneOverride* bdUtilNodes::deformableFocus::createSubSceneOverride(const MObject& node) {
    return new FocusSubScene(node);
}

MHWRender::MPxGeometryOverride* BdCtrlShpFocusBoundingBoxNode::createGeometryOverride(const MObject& node) {
    return new FocusBoundingBoxGeometryOverride(node);
}
