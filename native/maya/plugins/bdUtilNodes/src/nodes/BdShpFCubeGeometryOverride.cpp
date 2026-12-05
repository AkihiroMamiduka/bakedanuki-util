#include "bdUtilNodes/nodes/BdShpFCubeNode.h"
#include "bdUtilNodes/draw/FixedCubeGeometry.h"

#include <atomic>
#include <cstring>
#include <iterator>
#include <utility>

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
        : MPxGeometryOverride(object), object_(object), revision_(matrixRevision(object)),
          shapeState_(shapeNode(object)) {}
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
        return dirty_.load() != 0 || matrixChanged() || shapeChanged() || drawSettingsChanged();
    }
    bool requiresUpdateRenderItems(const MDagPath& path) const override {
        return updateBounds_.load() || matrixChanged() || shapeChanged() || drawSettingsChanged() ||
            appliedStatus_.load() != MGeometryUtilities::displayStatus(path);
    }
    void updateDG() override {
        if (drawSettingsChanged()) readDrawSettings(*shapeState_, drawSample_);
        if (shapeChanged()) {
            ShapeSample next;
            if (readGeometry(*shapeState_, next)) {
                if (shape_.geometry != next.geometry) {
                    dirty_.fetch_or(positions | faces | edges);
                    updateBounds_.store(true);
                }
                shape_ = std::move(next);
                appliedShapeRevision_.store(shape_.revision, std::memory_order_release);
            }
        }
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
        auto color = visible.color;
        auto dormant = visible.selectable ? displayState(path, false).color : color;
        const bool fullyTransparent = drawSample_.settings.transparency == 1.0f;
        const bool selectable = visible.selectable && !fullyTransparent;
        if (drawSample_.settings.transparency > 0.0f)
            color.a = dormant.a = 1.0f - drawSample_.settings.transparency;
        const auto* shape = shape_.geometry.get();
        const auto box = shape ? shape->box : bounds(matrix_);
        const bool drawFaces = !shape || !shape->triangles.empty();
        const bool drawEdges = shape ? !shape->lines.empty() : usesWireEdges();
        // 頂点へ焼き込む変形行列と、VP2 が描画時に適用する親行列の反転を区別する。
        const bool mirrored = matrix_.det3x3() < 0.0;
        bool allBoundsApplied = true;
        for (unsigned int i = 0; i < (drawEdges || usedShapeEdges_ ? 2U : 1U); ++i) {
            const bool edge = i != 0;
            const auto& name = edge ? edgeName : faceName;
            const int index = items.indexOf(name);
            auto* item = index >= 0 ? items.itemAt(index) : nullptr;
            if (!(edge ? drawEdges : drawFaces)) {
                if (item && !items.removeAt(index)) {
                    item->enable(false);
                    updateBounds_.store(true);
                    return;
                }
                continue;
            }
            if (!item) {
                item = MRenderItem::Create(name, MRenderItem::NonMaterialSceneItem,
                    edge ? MGeometry::kLines : MGeometry::kTriangles);
                if (!item) return;
                configureItem(*item, edge);
                // 補助線は Shaded と Wireframe の両方で表示する。
                if (edge && shape) item->setDrawMode(MGeometry::kAll);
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
            if (edge && shape) usedShapeEdges_ = true;
            // geometry が未構築でもシェーダーは設定し、位置ストリームの初回要求を受ける。
            const auto boundsStatus = item->setBoundingBox(box);
            if (shapeState_ && item->isDrawLast() != drawSample_.settings.drawOnTop)
                item->setDrawLast(drawSample_.settings.drawOnTop);
            item->setSelectionMask(selectable ? MSelectionMask(MSelectionMask::kSelectLocators) : MSelectionMask());
            item->setHideOnPlayback(visible.hideOnPlayback);
            const bool enabled = visible.visible && !fullyTransparent &&
                setItemShader(*item, color, edge, mirrored, &dormant);
            item->enable(enabled);
            if (!boundsStatus) {
#ifdef BD_FILLED_CUBE_ON_DEMAND_WIRE
                // 非表示モードの項目には geometry がない。index が割り当てられた時に境界を再設定する。
                if (onDemandWire_ && (dirty_.load() & (edge ? edges : faces)) != 0) continue;
#endif
                allBoundsApplied = false;
            }
        }
        if (shapeState_) {
            // 面積がなくなった項目と、既定へ戻る際の補助線の更新要求を取り消す。
            unsigned int remaining = 0;
            if (drawFaces) remaining |= positions | faces;
            if (drawEdges) remaining |= positions | edges;
            dirty_.fetch_and(remaining);
            usedShapeEdges_ = shape && drawEdges;
        }
        appliedDrawStamp_.store(drawSample_.stamp, std::memory_order_release);
        appliedStatus_.store(MGeometryUtilities::displayStatus(path));
        updateBounds_.store(!allBoundsApplied);
    }

    void populateGeometry(const MGeometryRequirements& requirements, const MRenderItemList& items,
        MGeometry& data) override {
        const auto* shape = shape_.geometry.get();
        const auto vertexCount = shape ? static_cast<unsigned int>(shape->vertices.size()) : fixedCube::bodyVertexCount;
        if (!vertexCount) return;
        const auto& descriptors = requirements.vertexRequirements();
        for (int i = 0; i < descriptors.length(); ++i) {
            MVertexBufferDescriptor desc;
            if (!descriptors.getDescriptor(i, desc)) return;
            if (desc.semantic() != MGeometry::kPosition) continue;
            if (desc.dataType() != MGeometry::kFloat || desc.dimension() != 3) return;
            auto* buffer = data.createVertexBuffer(desc);
            auto* points = buffer ? static_cast<float*>(buffer->acquire(vertexCount, true)) : nullptr;
            if (!points) return;
            if (shape) {
                for (unsigned int v = 0; v < vertexCount; ++v) {
                    const auto& point = shape->vertices[v];
                    for (unsigned int axis = 0; axis < 3; ++axis)
                        points[3 * v + axis] = static_cast<float>(point[axis]);
                }
            } else if (!revision_ || matrix_ == MMatrix::identity) {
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
            const auto* source = edge ? fixedCube::indices : triangles;
            auto count = static_cast<unsigned int>(edge ? std::size(fixedCube::indices) : std::size(triangles));
            if (shape) {
                const auto& indices = edge ? shape->lines : shape->triangles;
                source = indices.data();
                count = static_cast<unsigned int>(indices.size());
            }
            if (!count) continue;
            auto* buffer = data.createIndexBuffer(MGeometry::kUnsignedInt32);
            auto* indices = buffer ? buffer->acquire(count, true) : nullptr;
            const auto indexBit = edge ? edges : faces;
            if (indices) {
                std::memcpy(indices, source, count * sizeof(unsigned int));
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
    bool shapeChanged() const {
        return shapeState_ && shapeRevision(*shapeState_) != appliedShapeRevision_.load(std::memory_order_acquire);
    }
    bool drawSettingsChanged() const {
        return shapeState_ && needsDrawSettingsUpdate(*shapeState_, appliedDrawStamp_.load(std::memory_order_acquire));
    }
    MObject object_;
    const std::atomic<std::uint64_t>* revision_;
    const ShapeNodeState* shapeState_;
    std::atomic<std::uint64_t> appliedRevision_{0};
    std::atomic<std::uint64_t> appliedShapeRevision_{0};
    std::atomic<std::uint64_t> appliedDrawStamp_{0};
    std::atomic<DisplayStatus> appliedStatus_{kNoStatus};
    MMatrix matrix_;
    ShapeSample shape_;
    DrawSettingsSample drawSample_;
    bool usedShapeEdges_ = false;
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
