#include "bdUtilNodes/nodes/BdShpFCubeNode.h"
#include "bdUtilNodes/draw/FixedCubeGeometry.h"

#include <atomic>
#include <cstring>
#include <iterator>

#include <maya/MHWGeometry.h>
#include <maya/MHWGeometryUtilities.h>
#include <maya/MSelectionMask.h>
#include <maya/MPxGeometryOverride.h>

namespace bdUtilNodes::filledCube {
namespace {
using namespace MHWRender;
const MString faceName("bdFilledCubeFaces"), edgeName("bdFilledCubeEdges");
constexpr unsigned int positions = 1, faces = 2, edges = 4;

class GeometryOverride final : public MPxGeometryOverride {
public:
    explicit GeometryOverride(const MObject& object)
        : MPxGeometryOverride(object), object_(object), revision_(matrixRevision(object)) {}
    DrawAPI supportedDrawAPIs() const override { return kAllDevices; }
    bool hasUIDrawables() const override { return false; }
    bool supportsEvaluationManagerParallelUpdate() const override {
#ifdef BD_FILLED_CUBE_PARALLEL_GEOMETRY
        return true;
#else
        return false;
#endif
    }
    bool supportsVP2CustomCaching() const override { return false; }
    bool requiresGeometryUpdate() const override {
#ifdef BD_FILLED_CUBE_ON_DEMAND_WIRE
        if (onDemandWire_)
            return (dirty_.load() & positions) != 0 || retryIndices_.load() != 0 || matrixChanged();
#endif
        return dirty_.load() != 0 || matrixChanged();
    }
    bool requiresUpdateRenderItems(const MDagPath& path) const override {
        return updateBounds_.load() || matrixChanged() ||
            appliedStatus_.load() != MGeometryUtilities::displayStatus(path);
    }
    void updateDG() override {
        if (!matrixChanged()) return;
        const auto revision = revision_->load(std::memory_order_acquire);
        const auto current = localMatrix(object_);
        // 評価中に別の編集が入ったときは、次回も入力を読み直す。
        appliedRevision_.store(revision, std::memory_order_release);
        if (matrix_ == current) return;
        matrix_ = current;
        dirty_.fetch_or(positions);
        updateBounds_.store(true);
    }
    void cleanUp() override {}
    bool isStreamDirty(const MVertexBufferDescriptor&) override { return (dirty_.load() & positions) != 0; }
    bool isIndexingDirty(const MRenderItem& item) override {
        return (dirty_.load() & (item.name() == edgeName ? edges : faces)) != 0;
    }
    void updateRenderItems(const MDagPath& path, MRenderItemList& items) override {
        const auto visible = displayState(path, true);
        const auto dormant = visible.selectable ? displayState(path, false).color : visible.color;
        const auto box = bounds(matrix_);
        // 頂点へ焼き込む変形行列と、VP2 が描画時に適用する親行列の反転を区別する。
        const bool mirrored = matrix_.det3x3() < 0.0;
        bool allBoundsApplied = true;
        for (unsigned int i = 0; i < (usesWireEdges() ? 2U : 1U); ++i) {
            const bool edge = i != 0;
            const auto& name = edge ? edgeName : faceName;
            const int index = items.indexOf(name);
            auto* item = index >= 0 ? items.itemAt(index) : nullptr;
            if (!item) {
                item = MRenderItem::Create(name, MRenderItem::NonMaterialSceneItem,
                    edge ? MGeometry::kLines : MGeometry::kTriangles);
                if (!item) return;
                configureItem(*item, edge);
#ifdef BD_FILLED_CUBE_GEOMETRY_WORLD_MATRIX
                // 面ごとの world 行列を描画時に参照するため、面の統合を要求しない。
                if (!edge) item->setWantConsolidation(false);
#endif
                if (!items.append(item)) {
                    MRenderItem::Destroy(item);
                    updateBounds_.store(true);
                    return;
                }
                dirty_.fetch_or(positions | (edge ? edges : faces));
            }
            // geometry が未構築でもシェーダーは設定し、位置ストリームの初回要求を受ける。
            const auto boundsStatus = item->setBoundingBox(box);
            item->setSelectionMask(visible.selectable ? MSelectionMask(MSelectionMask::kSelectLocators) : MSelectionMask());
            item->setHideOnPlayback(visible.hideOnPlayback);
            const bool enabled = visible.visible && setItemShader(*item, visible.color, edge, mirrored, &dormant);
            item->enable(enabled);
            if (!boundsStatus) {
#ifdef BD_FILLED_CUBE_ON_DEMAND_WIRE
                // 非表示モードの項目には geometry がない。index が割り当てられた時に境界を再設定する。
                if (onDemandWire_ && (dirty_.load() & (edge ? edges : faces)) != 0) continue;
#endif
                allBoundsApplied = false;
            }
        }
        appliedStatus_.store(MGeometryUtilities::displayStatus(path));
        updateBounds_.store(!allBoundsApplied);
    }

    void populateGeometry(const MGeometryRequirements& requirements, const MRenderItemList& items,
        MGeometry& data) override {
        const auto& descriptors = requirements.vertexRequirements();
        for (int i = 0; i < descriptors.length(); ++i) {
            MVertexBufferDescriptor desc;
            if (!descriptors.getDescriptor(i, desc)) return;
            if (desc.semantic() != MGeometry::kPosition) continue;
            if (desc.dataType() != MGeometry::kFloat || desc.dimension() != 3) return;
            auto* buffer = data.createVertexBuffer(desc);
            auto* points = buffer ? static_cast<float*>(buffer->acquire(fixedCube::bodyVertexCount, true)) : nullptr;
            if (!points) return;
            if (!revision_ || matrix_ == MMatrix::identity) {
                std::memcpy(points, fixedCube::vertices, fixedCube::bodyVertexCount * 3 * sizeof(float));
            } else {
                for (unsigned int v = 0; v < fixedCube::bodyVertexCount; ++v) {
                    const auto& p = fixedCube::vertices[v];
                    const auto transformed = MPoint(p[0], p[1], p[2]) * matrix_;
                    for (unsigned int axis = 0; axis < 3; ++axis)
                        points[3 * v + axis] = static_cast<float>(transformed[axis]);
                }
            }
            buffer->commit(points);
            dirty_.fetch_and(~positions);
        }
        // VP2 が index を要求した項目だけが渡る。位置だけの更新ではこのリストは空になる。
        for (int i = 0; i < items.length(); ++i) {
            const auto* item = items.itemAt(i);
            if (!item || (item->name() != faceName && item->name() != edgeName)) continue;
            const bool edge = item->name() == edgeName;
            const auto count = static_cast<unsigned int>(edge ? std::size(fixedCube::indices) : std::size(triangles));
            auto* buffer = data.createIndexBuffer(MGeometry::kUnsignedInt32);
            auto* indices = buffer ? buffer->acquire(count, true) : nullptr;
            const auto indexBit = edge ? edges : faces;
            if (indices) {
                std::memcpy(indices, edge ? fixedCube::indices : triangles, count * sizeof(unsigned int));
                buffer->commit(indices);
                if (item->associateWithIndexBuffer(buffer)) {
                    const auto previous = dirty_.fetch_and(~indexBit);
#ifdef BD_FILLED_CUBE_ON_DEMAND_WIRE
                    if (onDemandWire_) {
                        retryIndices_.fetch_and(~indexBit);
                        if (previous & indexBit) updateBounds_.store(true);
                    }
#else
                    (void)previous;
#endif
                    continue;
                }
            }
#ifdef BD_FILLED_CUBE_ON_DEMAND_WIRE
            if (onDemandWire_) retryIndices_.fetch_or(indexBit);
#endif
            return;
        }
    }
private:
    bool matrixChanged() const {
        return revision_ && revision_->load(std::memory_order_acquire) != appliedRevision_.load(std::memory_order_acquire);
    }
    MObject object_;
    const std::atomic<std::uint64_t>* revision_;
    std::atomic<std::uint64_t> appliedRevision_{0};
    std::atomic<DisplayStatus> appliedStatus_{kNoStatus};
    MMatrix matrix_;
    std::atomic<unsigned int> dirty_{positions | faces};
    std::atomic<bool> updateBounds_{true};
#ifdef BD_FILLED_CUBE_ON_DEMAND_WIRE
    const bool onDemandWire_ = usesWireEdges();
    std::atomic<unsigned int> retryIndices_{0};
#endif
};
}

MHWRender::MPxGeometryOverride* createGeometryOverride(const MObject& object) {
    return new GeometryOverride(object);
}
}
