#include "bdUtilNodes/nodes/BdShpFCubeNode.h"
#include "bdUtilNodes/draw/FixedCubeGeometry.h"

#ifdef BD_FILLED_CUBE_ITEM_STUDY
#include <cstdlib>
#endif
#include <cstring>
#include <memory>
#include <mutex>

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

    explicit Buffers(MRenderer* value)
        : renderer(value), manager(value->getShaderManager()), api(value->drawAPI()),
          vertices(MVertexBufferDescriptor("", MGeometry::kPosition, MGeometry::kFloat, 3)) {}

    bool matches(MRenderer* value) const {
        return value && value == renderer && value->getShaderManager() == manager && value->drawAPI() == api;
    }

    bool initialize() {
        auto* positions = vertices.acquire(fixedCube::bodyVertexCount, true);
        if (!positions) return false;
        std::memcpy(positions, fixedCube::vertices, fixedCube::bodyVertexCount * 3 * sizeof(float));
        vertices.commit(positions);
        return upload(faces, triangles, 36) && (!usesWireEdges() || upload(edges, fixedCube::indices, 24));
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

std::shared_ptr<Buffers> buffersFor(MRenderer* renderer) {
    if (!renderer || !renderer->getShaderManager()) return {};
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

    bool operator==(const DrawState& other) const {
        return path == other.path && matrix == other.matrix && edges == other.edges &&
            display.color == other.display.color && display.visible == other.display.visible &&
            display.selectable == other.display.selectable && display.hideOnPlayback == other.display.hideOnPlayback;
    }
};

class FilledCubeSubScene final : public MPxSubSceneOverride {
public:
    explicit FilledCubeSubScene(const MObject& object)
        : MPxSubSceneOverride(object), node_(object), matrixNode_(matrixNode(object)) {}

    DrawAPI supportedDrawAPIs() const override { return kOpenGL | kOpenGLCoreProfile | kDirectX11; }

    // 別パネルの表示直後でも、選択中のビューに合う面または辺で交差判定する。
    bool enableUpdateForSelection() const override { return usesWireEdges(); }

    bool requiresUpdate(const MSubSceneContainer& container, const MFrameContext& frame) const override {
        pending_ = readState(frame);
        if (!ready_ || !(pending_ == current_) || !buffers_ ||
            !buffers_->matches(MRenderer::theRenderer())) return true;
        const auto* item = container.find(itemName(current_.edges));
        return !item || item->InternalObjectId() != itemIds_[current_.edges] ||
            item->isEnabled() != current_.display.visible;
    }

    void update(MSubSceneContainer& container, const MFrameContext& frame) override {
        if (matrixNode_ && matrixSample_.revision && !isCurrent(*matrixNode_, matrixSample_))
            pending_ = readState(frame);
        auto* renderer = MRenderer::theRenderer();
        if (!buffers_ || !buffers_->matches(renderer)) {
            container.clear();
            buffers_ = buffersFor(renderer);
            itemIds_[0] = itemIds_[1] = 0;
            ready_ = false;
        }
        if (!buffers_) return;
        const bool edges = pending_.edges;
        const bool switched = ready_ && edges != current_.edges;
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
        auto* item = container.find(itemName(edges));
        if (!item) {
            item = MRenderItem::Create(itemName(edges), MRenderItem::NonMaterialSceneItem,
                edges ? MGeometry::kLines : MGeometry::kTriangles);
            if (!item) { ready_ = false; return; }
            configureItem(*item, edges);
            if (!container.add(item)) {
                MRenderItem::Destroy(item);
                ready_ = false;
                return;
            }
            bound_[edges] = false;
        }
        const auto id = item->InternalObjectId();
        const bool needsBinding = !bound_[edges] || itemIds_[edges] != id;
        const bool applyAll = needsBinding || !ready_ || switched;
        const auto fail = [&] {
            item->enable(false);
            ready_ = false;
        };
        const auto& display = pending_.display;
        const bool matrixChanged = applyAll || current_.matrix != pending_.matrix;
        const bool mirrored = matrixChanged ? pending_.matrix.det3x3() < 0.0 : mirrored_;
        if ((applyAll || current_.display.color != display.color || (!edges && mirrored != mirrored_)) &&
            !setItemShader(*item, display.color, edges, mirrored)) {
            fail();
            return;
        }
        if (needsBinding) {
            MVertexBufferArray streams;
            streams.addBuffer("positions", &buffers_->vertices);
            const auto box = bounds(MMatrix::identity);
            if (!setGeometryForRenderItem(*item, streams, edges ? buffers_->edges : buffers_->faces, &box)) {
                fail();
                return;
            }
            bound_[edges] = true;
            itemIds_[edges] = id;
        }
        if (matrixChanged && !item->setMatrix(&pending_.matrix)) {
            fail();
            return;
        }
        if (applyAll || current_.display.selectable != display.selectable) {
            item->setSelectionMask(display.selectable ? MSelectionMask(MSelectionMask::kSelectLocators)
                                                      : MSelectionMask());
        }
        if (applyAll || current_.display.hideOnPlayback != display.hideOnPlayback)
            item->setHideOnPlayback(display.hideOnPlayback);
        if (item->isEnabled() != display.visible) item->enable(display.visible);
        mirrored_ = mirrored;
        current_ = pending_;
        ready_ = true;
    }

    bool getSelectionPath(const MRenderItem& item, MDagPath& path) const override {
        path = MDagPath();
        if (ready_ && current_.display.selectable && item.name() == itemName(current_.edges)) {
            path = current_.path;
            if (!path.pop()) path = MDagPath();
        }
        return true;
    }

private:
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
        result.edges = usesWireEdges() && (style & MFrameContext::kWireFrame) &&
            !(style & (MFrameContext::kGouraudShaded | MFrameContext::kFlatShaded | MFrameContext::kTextured));
        return result;
    }

    MObject node_;
    const MatrixNode* matrixNode_;
    std::shared_ptr<Buffers> buffers_;
    MUint64 itemIds_[2]{};
    bool bound_[2]{};
    DrawState current_;
    mutable DrawState pending_;
    mutable MatrixSample matrixSample_;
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
