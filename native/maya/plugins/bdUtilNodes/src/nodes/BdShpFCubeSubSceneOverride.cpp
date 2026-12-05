#include "bdUtilNodes/nodes/BdShpFCubeNode.h"
#include "bdUtilNodes/draw/FixedCubeGeometry.h"

#ifdef BD_FILLED_CUBE_ITEM_STUDY
#include <cstdlib>
#endif
#include <cstring>
#include <memory>
#include <mutex>
#include <utility>

#include <maya/MFnDagNode.h>
#include <maya/MFrameContext.h>
#include <maya/MHWGeometry.h>
#include <maya/MPxSubSceneOverride.h>
#include <maya/MSelectionMask.h>
#include <maya/MViewport2Renderer.h>

namespace bdUtilNodes::filledCube {
namespace {
using namespace MHWRender;

struct Buffers {
    MRenderer* renderer;
    const MShaderManager* manager;
    DrawAPI api;
    MVertexBuffer vertices;
    MIndexBuffer faces{MGeometry::kUnsignedInt32};
    MIndexBuffer edges{MGeometry::kUnsignedInt32};
    std::shared_ptr<const ShapeGeometry> geometry;

    explicit Buffers(MRenderer* value, std::shared_ptr<const ShapeGeometry> shape = {})
        : renderer(value), manager(value->getShaderManager()), api(value->drawAPI()),
          vertices(MVertexBufferDescriptor("", MGeometry::kPosition, MGeometry::kFloat, 3)),
          geometry(std::move(shape)) {}

    bool matches(MRenderer* value) const {
        return value && value == renderer && value->getShaderManager() == manager && value->drawAPI() == api;
    }

    bool initialize() {
        if (geometry) return initializeShape();
        auto* positions = vertices.acquire(fixedCube::bodyVertexCount, true);
        if (!positions) return false;
        std::memcpy(positions, fixedCube::vertices, fixedCube::bodyVertexCount * 3 * sizeof(float));
        vertices.commit(positions);
        return upload(faces, triangles, 36) && (!usesWireEdges() || upload(edges, fixedCube::indices, 24));
    }

private:
    bool initializeShape() {
        const auto& shape = *geometry;
        if (shape.triangles.empty() && shape.lines.empty()) return true;
        auto* storage = vertices.acquire(static_cast<unsigned int>(shape.vertices.size()), true);
        if (!storage) return false;
        auto* values = static_cast<float*>(storage);
        for (const auto& vertex : shape.vertices) {
            *values++ = static_cast<float>(vertex.x);
            *values++ = static_cast<float>(vertex.y);
            *values++ = static_cast<float>(vertex.z);
        }
        vertices.commit(storage);
        return (shape.triangles.empty() || upload(faces, shape.triangles.data(),
                    static_cast<unsigned int>(shape.triangles.size()))) &&
            (shape.lines.empty() || upload(edges, shape.lines.data(), static_cast<unsigned int>(shape.lines.size())));
    }

    static bool upload(MIndexBuffer& buffer, const unsigned int* source, unsigned int count) {
        auto* indices = buffer.acquire(count, true);
        if (!indices) return false;
        std::memcpy(indices, source, count * sizeof(unsigned int));
        buffer.commit(indices);
        return true;
    }
};

std::weak_ptr<Buffers> sharedBuffers;
std::mutex buffersMutex;

std::shared_ptr<Buffers> buffersFor(MRenderer* renderer, const std::shared_ptr<const ShapeGeometry>& geometry) {
    if (!renderer || !renderer->getShaderManager()) return {};
    if (geometry) {
        auto buffers = std::make_shared<Buffers>(renderer, geometry);
        return buffers->initialize() ? buffers : nullptr;
    }
    const std::lock_guard<std::mutex> lock(buffersMutex);
    auto buffers = sharedBuffers.lock();
    if (buffers && buffers->matches(renderer)) return buffers;
    buffers = std::make_shared<Buffers>(renderer);
    if (!buffers->initialize()) return {};
    sharedBuffers = buffers;
    return buffers;
}

const MString& itemName(bool edges) {
    static const MString facesName("bdFilledCubeSurface");
    static const MString edgesName("bdFilledCubeEdges");
    return edges ? edgesName : facesName;
}

#ifdef BD_FILLED_CUBE_ITEM_STUDY
bool replaceItemOnSwitch() {
    static const bool enabled = [] {
        const char* value = std::getenv("BD_FILLED_CUBE_REPLACE_ITEM");
        return value && std::strcmp(value, "1") == 0;
    }();
    return enabled;
}
#endif

struct DrawState {
    MDagPath path;
    MMatrix matrix;
    DisplayState display{};
    bool edges = false;
    DrawSettings settings;

    bool operator==(const DrawState& other) const {
        return path == other.path && matrix == other.matrix && edges == other.edges &&
            settings.drawOnTop == other.settings.drawOnTop && settings.transparency == other.settings.transparency &&
            display.color == other.display.color && display.visible == other.display.visible &&
            display.selectable == other.display.selectable && display.hideOnPlayback == other.display.hideOnPlayback;
    }
};

class FilledCubeSubScene final : public MPxSubSceneOverride {
public:
    explicit FilledCubeSubScene(const MObject& object)
        : MPxSubSceneOverride(object), node_(object), matrixNode_(matrixNode(object)), shapeNode_(shapeNode(object)) {}

    DrawAPI supportedDrawAPIs() const override { return kOpenGL | kOpenGLCoreProfile | kDirectX11; }

    // 別パネルの表示直後でも、選択中のビューに合う面または辺で交差判定する。
    bool enableUpdateForSelection() const override { return usesWireEdges(); }

    bool requiresUpdate(const MSubSceneContainer& container, const MFrameContext& frame) const override {
        const bool drawReadFailed = shapeNode_ && needsDrawSettingsUpdate(*shapeNode_, drawSample_.stamp) &&
            !readDrawSettings(*shapeNode_, drawSample_);
        pending_ = readState(frame);
        if (drawReadFailed || (shapeNode_ && shapeRevision(*shapeNode_) != shape_.revision)) return true;
        if (!ready_ || !(pending_ == current_) || !buffers_ ||
            !buffers_->matches(MRenderer::theRenderer())) return true;
        const auto* geometry = shape_.geometry.get();
        if (!geometry) return !itemIsCurrent(container, current_.edges);
        return (!geometry->triangles.empty() && !itemIsCurrent(container, false)) ||
            (!geometry->lines.empty() && !itemIsCurrent(container, true));
    }

    void update(MSubSceneContainer& container, const MFrameContext& frame) override {
        if (shapeNode_ && shapeRevision(*shapeNode_) != shape_.revision && !readGeometry(*shapeNode_, shape_)) return;
        const bool drawSettingsChanged = shapeNode_ && !drawSettingsStampIsCurrent(*shapeNode_, drawSample_.stamp);
        if (drawSettingsChanged && !readDrawSettings(*shapeNode_, drawSample_)) return;
        if (drawSettingsChanged || (matrixNode_ && matrixSample_.revision && !isCurrent(*matrixNode_, matrixSample_)))
            pending_ = readState(frame);
        auto* renderer = MRenderer::theRenderer();
        if (!buffers_ || buffers_->geometry != shape_.geometry || !buffers_->matches(renderer)) {
            // 描画項目の幾何参照を解放してから、それまでのバッファを破棄する。
            auto buffers = buffersFor(renderer, shape_.geometry);
            container.clear();
            buffers_ = std::move(buffers);
            itemIds_[0] = itemIds_[1] = 0;
            bound_[0] = bound_[1] = false;
            ready_ = false;
        }
        if (!buffers_) return;
        const bool edges = pending_.edges;
        const bool switched = !shape_.geometry && ready_ && edges != current_.edges;
        if (switched) {
            const auto& previousName = itemName(current_.edges);
            if (auto* previous = container.find(previousName)) {
#ifdef BD_FILLED_CUBE_ITEM_STUDY
                if (replaceItemOnSwitch()) {
                    if (!container.remove(previousName)) return;
                    bound_[current_.edges] = false;
                } else
#endif
                {
                    previous->enable(false);
                }
            }
        }
        const bool matrixChanged = !ready_ || current_.matrix != pending_.matrix;
        const bool mirrored = matrixChanged ? pending_.matrix.det3x3() < 0.0 : mirrored_;
        if (const auto* geometry = shape_.geometry.get()) {
            if ((!geometry->triangles.empty() && !updateItem(container, false, false, matrixChanged, mirrored)) ||
                (!geometry->lines.empty() && !updateItem(container, true, false, matrixChanged, mirrored))) {
                for (const bool line : {false, true}) {
                    if (auto* item = container.find(itemName(line))) item->enable(false);
                }
                ready_ = false;
                return;
            }
        } else if (!updateItem(container, edges, switched, matrixChanged, mirrored)) {
            ready_ = false;
            return;
        }
        mirrored_ = mirrored;
        current_ = pending_;
        ready_ = true;
    }

    bool getSelectionPath(const MRenderItem& item, MDagPath& path) const override {
        path = MDagPath();
        if (ready_ && current_.display.selectable &&
            (item.name() == itemName(current_.edges) ||
                (shape_.geometry && item.name() == itemName(true)))) {
            path = current_.path;
            if (!path.pop()) path = MDagPath();
        }
        return true;
    }

private:
    bool itemIsCurrent(const MSubSceneContainer& container, bool edges) const {
        const auto* item = container.find(itemName(edges));
        return item && item->InternalObjectId() == itemIds_[edges] &&
            item->isEnabled() == current_.display.visible;
    }

    bool updateItem(MSubSceneContainer& container, bool edges, bool switched, bool matrixChanged, bool mirrored) {
        auto* item = container.find(itemName(edges));
        if (!item) {
            item = MRenderItem::Create(itemName(edges), MRenderItem::NonMaterialSceneItem,
                edges ? MGeometry::kLines : MGeometry::kTriangles);
            if (!item) return false;
            configureItem(*item, edges);
            if (shape_.geometry) item->setDrawMode(MGeometry::kAll);
            if (!container.add(item)) {
                MRenderItem::Destroy(item);
                return false;
            }
            bound_[edges] = false;
        }
        const auto id = item->InternalObjectId();
        const bool needsBinding = !bound_[edges] || itemIds_[edges] != id;
        const bool applyAll = needsBinding || !ready_ || switched;
        const auto fail = [&] {
            item->enable(false);
            return false;
        };
        const auto& display = pending_.display;
        const auto& settings = pending_.settings;
        const bool orderChanged = current_.settings.drawOnTop != settings.drawOnTop;
        if ((orderChanged || (applyAll && settings.drawOnTop)) && item->isDrawLast() != settings.drawOnTop)
            item->setDrawLast(settings.drawOnTop);
        if (settings.transparency < 1.0f && (applyAll || current_.display.color != display.color ||
            current_.settings.transparency != settings.transparency || (!edges && mirrored != mirrored_))) {
            auto color = display.color;
            if (settings.transparency > 0.0f) color.a = 1.0f - settings.transparency;
            if (!setItemShader(*item, color, edges, mirrored)) return fail();
        }
        // 描画順を切り替えるときだけ、既存のバッファを再関連付けする。
        if (needsBinding || orderChanged) {
            MVertexBufferArray streams;
            streams.addBuffer("positions", &buffers_->vertices);
            const auto box = shape_.geometry ? shape_.geometry->box : bounds(MMatrix::identity);
            if (!setGeometryForRenderItem(*item, streams, edges ? buffers_->edges : buffers_->faces, &box)) {
                return fail();
            }
            bound_[edges] = true;
            itemIds_[edges] = id;
        }
        if ((applyAll || matrixChanged) && !item->setMatrix(&pending_.matrix)) {
            return fail();
        }
        if (applyAll || current_.display.selectable != display.selectable) {
            item->setSelectionMask(display.selectable ? MSelectionMask(MSelectionMask::kSelectLocators)
                                                      : MSelectionMask());
        }
        if (applyAll || current_.display.hideOnPlayback != display.hideOnPlayback)
            item->setHideOnPlayback(display.hideOnPlayback);
        if (item->isEnabled() != display.visible) item->enable(display.visible);
        return true;
    }

    DrawState readState(const MFrameContext& frame) const {
        DrawState result;
        MStatus status;
        MFnDagNode dag(node_, &status);
        if (!status || !dag.getPath(result.path)) return result;
        const auto world = result.path.inclusiveMatrix(&status);
        if (!status) return result;
        result.matrix = matrixNode_ ? localMatrix(*matrixNode_, matrixSample_) * world : world;
        const auto style = frame.getDisplayStyle();
        result.display = displayState(result.path, (style & MFrameContext::kSelectionHighlighting) != 0);
        result.settings = drawSample_.settings;
        if (result.settings.transparency == 1.0f) {
            result.display.visible = false;
            result.display.selectable = false;
        }
        result.edges = usesWireEdges() && (style & MFrameContext::kWireFrame) &&
            !(style & (MFrameContext::kGouraudShaded | MFrameContext::kFlatShaded | MFrameContext::kTextured));
        return result;
    }

    MObject node_;
    const MatrixNode* matrixNode_;
    const ShapeNodeState* shapeNode_;
    ShapeSample shape_;
    std::shared_ptr<Buffers> buffers_;
    MUint64 itemIds_[2]{};
    bool bound_[2]{};
    DrawState current_;
    mutable DrawState pending_;
    mutable MatrixSample matrixSample_;
    mutable DrawSettingsSample drawSample_;
    bool mirrored_ = false;
    bool ready_ = false;
};
}

MHWRender::MPxSubSceneOverride* createSubSceneOverride(const MObject& object) {
    return new FilledCubeSubScene(object);
}

void cleanupSubSceneResources() {
    const std::lock_guard<std::mutex> lock(buffersMutex);
    sharedBuffers.reset();
}
}
