#include "bdUtilNodes/nodes/BdShpLDeformableCubeNode.h"
#include "bdUtilNodes/draw/CubeDisplayColor.h"
#include "bdUtilNodes/draw/FixedCubeGeometry.h"
#ifdef BD_CUBE_UNIFIED_DRAW
#include "bdUtilNodes/nodes/BdShpUnifiedCubeNode.h"
#include "bdUtilNodes/nodes/ControllerTemplate.h"
#include "FilledCubeSubSceneBuffers.h"
#include <type_traits>
#endif
#ifdef BD_CUBE_PROFILE
#include "CubeDiagnostics.h"
#endif
#ifdef BD_CUBE_CACHE_DISPLAY_STATE
#include "DeformableCubeDisplayStateCache.h"
#endif

#include <map>
#include <array>
#include <memory>
#include <optional>
#include <utility>
#include <vector>

#ifdef BD_CUBE_CACHE_DISPLAY_STATE
#include <maya/MAnimControl.h>
#include <maya/MTime.h>
#endif
#include <maya/MColor.h>
#include <maya/MDagPath.h>
#include <maya/MDGContext.h>
#include <maya/MFnDagNode.h>
#include <maya/MFrameContext.h>
#include <maya/MHWGeometry.h>
#include <maya/MHWGeometryUtilities.h>
#include <maya/MMatrix.h>
#include <maya/MObjectHandle.h>
#include <maya/MPxSubSceneOverride.h>
#include <maya/MSelectionMask.h>
#include <maya/MShaderManager.h>
#include <maya/MViewport2Renderer.h>

namespace {
using namespace MHWRender;
namespace cube = bdUtilNodes::fixedCube;
#ifdef BD_CUBE_CACHE_DISPLAY_STATE
namespace display = bdUtilNodes::deformableCubeDisplay;
// Maya API を使う監視は plug-in の登録・解除処理で管理する。
display::DisplayMonitor* displayMonitor = nullptr;
#endif
#ifdef BD_CUBE_PROFILE
using cubeResearch::profiling::Method;
using cubeResearch::profiling::Scope;
#endif

const MString& itemName() {
    static const MString name("bdDeformableCubeLines");
    return name;
}

std::unique_ptr<MVertexBuffer> vertexBuffer(const cube::Geometry& geometry) {
    const MVertexBufferDescriptor descriptor("", MGeometry::kPosition, MGeometry::kFloat, 3);
    auto buffer = std::make_unique<MVertexBuffer>(descriptor);
    auto* positions = buffer->acquire(cube::drawVertexCount(geometry), true);
    if (!positions) return nullptr;
    cube::writeDrawVertices(geometry, positions);
#ifdef BD_CUBE_PROFILE
    Scope scope(Method::subSceneVertexCommit);
#endif
    buffer->commit(positions);
    return buffer;
}

std::unique_ptr<MIndexBuffer> indexBuffer(const cube::Geometry& geometry, bool templated = false) {
    auto buffer = std::make_unique<MIndexBuffer>(MGeometry::kUnsignedInt32);
    auto* indices = buffer->acquire(cube::drawIndexCount(geometry, templated), true);
    if (!indices) return nullptr;
    cube::writeDrawIndices(geometry, indices, templated);
#ifdef BD_CUBE_PROFILE
    Scope scope(Method::subSceneIndexCommit);
#endif
    buffer->commit(indices);
    return buffer;
}

struct ColorShader {
    MColor color;
    MShaderInstance* shader = nullptr;
};

struct SharedResources {
    MRenderer* renderer = nullptr;
    const MShaderManager* manager = nullptr;
    DrawAPI api = kNone;
    struct LineBuffers {
        std::unique_ptr<MVertexBuffer> vertices;
        std::unique_ptr<MIndexBuffer> indices;
    };
    LineBuffers lines[2][2][2];
    std::map<std::vector<unsigned int>, std::weak_ptr<MIndexBuffer>> indexedBuffers;
    std::vector<ColorShader> shaders;
    ColorShader lastAdjustedShader;
    float lastWidth = 1.0f;
    float lastTransparency = 0.0f;

    ~SharedResources() {
        if (manager && matches(MRenderer::theRenderer(false))) {
            for (const auto& entry : shaders) manager->releaseShader(entry.shader);
            if (lastAdjustedShader.shader) manager->releaseShader(lastAdjustedShader.shader);
        }
    }

    bool matches(MRenderer* value) const {
        return value && renderer == value && manager == value->getShaderManager() &&
            api == value->drawAPI();
    }

    bool initialize(MRenderer* value) {
        renderer = value;
        manager = renderer->getShaderManager();
        api = renderer->drawAPI();
        if (!manager) return false;
        return ensureLines(false, false, false);
    }

    bool ensureLines(bool guideLine, bool fin, bool offsetLine) {
        auto& buffers = lines[guideLine][fin][offsetLine];
        if (buffers.indices) return true;
        const auto geometry = cube::defaultDrawGeometry(guideLine, fin, offsetLine);
        auto newVertices = offsetLine ? nullptr : vertexBuffer(geometry);
        if (!offsetLine && !newVertices) return false;
        auto newIndices = indexBuffer(geometry);
        if (!newIndices) return false;
        buffers.vertices = std::move(newVertices);
        buffers.indices = std::move(newIndices);
        return true;
    }

    std::shared_ptr<MIndexBuffer> sharedIndexBuffer(const cube::Geometry& geometry) {
        // 頂点数が等しくても、切断位置が別の辺へ移れば接続順は変わる。
        std::vector<unsigned int> layout(cube::drawIndexCount(geometry));
        cube::writeDrawIndices(geometry, layout.data());
        const auto existing = indexedBuffers.find(layout);
        if (existing != indexedBuffers.end()) {
            if (auto buffer = existing->second.lock()) return buffer;
        }
        for (auto it = indexedBuffers.begin(); it != indexedBuffers.end();) {
            if (it->second.expired()) it = indexedBuffers.erase(it);
            else ++it;
        }
        std::shared_ptr<MIndexBuffer> buffer = indexBuffer(geometry);
        if (!buffer) return nullptr;
        indexedBuffers.emplace(std::move(layout), buffer);
        return buffer;
    }

    MShaderInstance* shader(const MColor& color, float width, float transparency) {
        const bool transparent = transparency > 0.0f;
        const bool useLineShader = width > 1.0f || transparent;
        if (useLineShader) {
            if (lastWidth == width && lastTransparency == transparency && lastAdjustedShader.color == color) {
                return lastAdjustedShader.shader;
            }
        } else {
            for (const auto& entry : shaders) {
                if (entry.color == color) return entry.shader;
            }
        }
        auto* result = manager->getStockShader(useLineShader ? MShaderManager::k3dThickLineShader : MShaderManager::k3dSolidShader);
        if (!result) return nullptr;
        const float widths[] = {width, width};
        const auto rgba = transparent ? bdUtilNodes::cubeDisplay::withTransparency(color, transparency) : color;
        if (!result->setParameter("solidColor", &rgba.r) || (useLineShader && !result->setParameter("lineWidth", widths)) ||
            (transparent && !result->setIsTransparent(true))) {
            manager->releaseShader(result);
            return nullptr;
        }
        if (useLineShader) {
            // setShader はインスタンスを複製する。連続する個体で共有し、過去のアニメーション値は蓄積しない。
            if (lastAdjustedShader.shader) manager->releaseShader(lastAdjustedShader.shader);
            lastAdjustedShader = {color, result};
            lastWidth = width;
            lastTransparency = transparency;
        } else {
            shaders.push_back({color, result});
        }
        return result;
    }
};

// GPU resource は plug-in の unload 時に明示的に解放する。
std::vector<std::shared_ptr<SharedResources>>* resourceCache = nullptr;

std::shared_ptr<SharedResources> resourcesFor(MRenderer* renderer) {
    if (!renderer) return nullptr;
    if (!resourceCache) resourceCache = new std::vector<std::shared_ptr<SharedResources>>;
    for (const auto& value : *resourceCache) {
        if (value->matches(renderer)) return value;
    }
    auto value = std::make_shared<SharedResources>();
    if (!value->initialize(renderer)) return nullptr;
    resourceCache->push_back(value);
    return value;
}

MRenderItem* createItem(MSubSceneContainer& container, bool drawOnTop, const MString& name = itemName()) {
    auto* item = MRenderItem::Create(name, MRenderItem::NonMaterialSceneItem, MGeometry::kLines);
    if (!item) return nullptr;
    item->setDrawMode(MGeometry::kAll);
    item->setDrawLast(drawOnTop);
    item->setWantConsolidation(true);
    item->castsShadows(false);
    item->receivesShadows(false);
    item->setExcludedFromPostEffects(true);
    item->setExcludedFromDefaultMaterialOverride(true);
    item->setObjectTypeExclusionFlag(MFrameContext::kExcludePluginShapes);
    item->depthPriority(MRenderItem::sDormantWireDepthPriority);
    if (container.add(item)) return item;
    MRenderItem::Destroy(item);
    return nullptr;
}

struct DisplayValues {
    MColor color;
    bool visible = false;
    bool selectable = false;
    bool hideOnPlayback = false;

    bool operator==(const DisplayValues& other) const {
        return color == other.color && visible == other.visible && selectable == other.selectable &&
            hideOnPlayback == other.hideOnPlayback;
    }
};

struct DrawState : DisplayValues {
    MDagPath path;
    MMatrix matrix;
    cube::DrawSettings settings;
    bool linesVisible = false;
    bool linesSelectable = false;

    bool sameSceneState(const DrawState& other) const {
        return path == other.path && matrix == other.matrix && DisplayValues::operator==(other);
    }
};

#ifdef BD_CUBE_UNIFIED_DRAW
namespace fill = bdUtilNodes::filledCube;
namespace unified = bdUtilNodes::unifiedCube;

const MString& fillItemName(bool lines, bool templated = false) {
    static const MString templateFacesName("bdDeformableCubeTemplateFaces");
    static const MString templateLinesName("bdDeformableCubeTemplateFillLines");
    static const MString facesName("bdDeformableCubeFaces");
    static const MString linesName("bdDeformableCubeFillLines");
    if (templated) return lines ? templateLinesName : templateFacesName;
    return lines ? linesName : facesName;
}

const MString& templateLineName() {
    static const MString name("bdDeformableCubeTemplateWire");
    return name;
}

struct FillModeState {
    const unified::StyleState* style = nullptr;
    std::uint64_t revision = 0;
    bool active = false;
    fill::ShapeSample shape;
    std::shared_ptr<fill::subScene::Buffers> buffers;
    std::array<MUint64, 4> itemIds{};
    std::array<bool, 4> bound{};
    bool mirrored = false;

    bool hasFaces() const { return itemMask & 1; }
    bool hasLines() const { return itemMask & 2; }
    bool hasTemplateFaces() const { return itemMask & 4; }
    bool hasTemplateLines() const { return itemMask & 8; }
    bool hasTemplate() const { return itemMask & 12; }
    unsigned int itemMask = 1;
    unsigned int itemCount = 1;

    void setGeometry(const fill::ShapeSample& sample) {
        shape = sample;
        const auto* geometry = shape.geometry.get();
        itemMask = !geometry ? 1 : static_cast<unsigned int>(!geometry->triangles.empty()) |
            (static_cast<unsigned int>(!geometry->lines.empty()) << 1) |
            (static_cast<unsigned int>(!geometry->templateTriangles.empty()) << 2) |
            (static_cast<unsigned int>(!geometry->templateLines.empty()) << 3);
        itemCount = static_cast<unsigned int>(hasFaces()) + hasLines() + hasTemplateFaces() + hasTemplateLines();
    }

    void resetBuffers() {
        buffers.reset();
        itemIds = {};
        bound = {};
    }
};

struct LineModeState {};
#endif

template<bool Unified = false>
class DeformableCubeSubSceneOverride final : public MPxSubSceneOverride {
public:
    explicit DeformableCubeSubSceneOverride(const MObject& object
#ifdef BD_CUBE_UNIFIED_DRAW
        , const unified::StyleState* style = nullptr
#endif
    )
        : MPxSubSceneOverride(object), object_(object),
          node_(static_cast<BdShpLDeformableCubeNode*>(MFnDagNode(object).userNode())) {
#ifdef BD_CUBE_UNIFIED_DRAW
        if constexpr (Unified) fill_.style = style;
#endif
    }

    DrawAPI supportedDrawAPIs() const override {
        return kOpenGL | kOpenGLCoreProfile | kDirectX11;
    }

    bool requiresUpdate(const MSubSceneContainer& container, const MFrameContext& frame) const override {
        // 初回描画前に削除されたノードは Undo 履歴に残っていても描画しない
        if (!object_.isValid()) return ready_ || container.count() != 0;
#ifdef BD_CUBE_PROFILE
        Scope scope(Method::subSceneRequiresUpdate);
#endif
        if (!node_) return false;
        const bool settingsChanged = node_->updateDrawSettings(drawSettings_, current_.settings);
#ifdef BD_CUBE_CACHE_DISPLAY_STATE
        matrixUpdate_ = MatrixUpdate::none;
        transientRevision_ = 0;
        if (settingsChanged || modeChanged()) {
            readFullState(frame, nullptr, nullptr, graphRevision());
            return true;
        }
#ifdef BD_CUBE_UNIFIED_DRAW
        if constexpr (Unified) {
            if (drawSettings_.values.transparency == 1.0f && transparentItemsAreCurrent(container)) {
                // 再表示するフレームでは、非表示中に動いた親と変形入力を読み直す。
                drawMatrixCache_.revision = 0;
                localValid_ = false;
                canSkip_ = false;
                return false;
            }
            if (hasTemplateItems_ && refreshTemplateColor()) {
                readFullState(frame, nullptr, nullptr, graphRevision());
                return true;
            }
        }
#endif
        const bool deformChanged = drawMatrixCache_.revision != 0 &&
            (drawMatrixCache_.revision != node_->shapeMatrixRevision() ||
                !drawMatrixCache_.validAtCurrentTime());
        const auto graph = graphRevision();
        MStatus status;
        MMatrix world;
        const bool samePath = graph != 0 && graph == cachedPathRevision_;
        if (deformChanged && samePath && displayMonitor->isPlaying() &&
            prepareDeferred(container, frame, graph)) return true;
        if (samePath) world = cachedPath_.inclusiveMatrix(&status);
        const bool haveWorld = samePath && status;
        if (deformChanged) {
            std::optional<MMatrix> localForThisDraw;
            std::uint64_t connectedReadRevision = 0;
            if (canSkip_ && haveWorld && ready_ && geometryReady_ && activeResourcesMatch(MRenderer::theRenderer()) &&
                container.count() == 1 && activeGeometryIsCurrent() &&
                current_.path == cachedPath_ && MDGContext::current().isNormal()) {
                const auto displayStyle = frame.getDisplayStyle();
                const auto displayRevision = displayMonitor->displayRevision();
                if (displayCache_.canReuse(displayMonitor, displayStyle,
                        [&] { return MGeometryUtilities::displayStatus(cachedPath_); }) &&
                    displayCache_.cachedValue() == current_) {
                    const auto oldRevision = drawMatrixCache_.revision;
                    std::optional<MTime> publicationTime;
                    const auto local = node_->shapeDrawMatrix(
                        &drawMatrixCache_, &connectedReadRevision, &publicationTime);
                    const auto currentRevision = node_->shapeMatrixRevision();
                    const bool stable = drawMatrixCache_.revision != oldRevision &&
                        drawMatrixCache_.revision == currentRevision;
                    // 評価済みの値や読み取り中に世代が進んだ値は、対応する `update()` で照合する。
                    const bool transient = !stable && connectedReadRevision != 0 &&
                        currentRevision == connectedReadRevision && MDGContext::current().isNormal();
                    if ((stable || transient) &&
                        displayMonitor->displayRevision() == displayRevision &&
                        graphRevision() == graph && frame.getDisplayStyle() == displayStyle) {
                        pendingMatrix_ = local * world;
                        if (pendingMatrix_ != current_.matrix) {
                            localValid_ = false;
                            pendingWorld_ = world;
                            pendingDisplayStyle_ = displayStyle;
                            pendingDisplayRevision_ = displayRevision;
                            if (transient) {
                                transientRevision_ = connectedReadRevision;
                                transientTime_ = MAnimControl::currentTime();
                            }
                            matrixUpdate_ = MatrixUpdate::ready;
                            return true;
                        }
                        if (publicationTime) {
                            const auto* item = container.find(activeItemName());
                            if (item && item->InternalObjectId() == lastItemId_ &&
                                item->isEnabled() == current_.linesVisible &&
                                MDGContext::current().isNormal() &&
                                MAnimControl::currentTime() == *publicationTime &&
                                node_->shapeMatrixRevision() == connectedReadRevision &&
                                activeGeometryIsCurrent() &&
                                graphRevision() == graph &&
                                displayMonitor->displayRevision() == displayRevision &&
                                frame.getDisplayStyle() == displayStyle) {
                                // 描画済みの行列と一致する時刻では、取得済みのローカル行列を引き継ぐ。
                                drawMatrixCache_ = {local, connectedReadRevision, publicationTime};
                                cachedLocal_ = local;
                                lastWorld_ = world;
                                localValid_ = true;
                                return false;
                            }
                        }
                    }
                    if (connectedReadRevision != 0) localForThisDraw.emplace(local);
                }
            }

            // 読み取り中に世代が進んだ行列も、取得後の世代を照合してこの描画内でだけ使う。
            canSkip_ = false;
            localValid_ = false;
            const auto fallbackGraph = localForThisDraw ? graphRevision() : graph;
            const bool reusePath = haveWorld && fallbackGraph == graph;
            const bool reuseLocal = localForThisDraw && reusePath && MDGContext::current().isNormal() &&
                node_->shapeMatrixRevision() == connectedReadRevision;
            pending_ = readState(frame, reusePath ? &cachedPath_ : nullptr, reusePath ? &world : nullptr,
                reuseLocal ? &*localForThisDraw : nullptr);
            if (!reusePath) {
                cachedPathRevision_ = 0;
                if (fallbackGraph != 0 && pending_.path.isValid() && fallbackGraph == graphRevision()) {
                    cachedPath_ = pending_.path;
                    cachedPathRevision_ = fallbackGraph;
                }
            }
        } else {
            const bool available = ready_ && activeResourcesMatch(MRenderer::theRenderer()) &&
                container.count() == activeItemCount() && activeGeometryIsCurrent();
            if (available && haveWorld && localAndDisplayUnchanged(frame)) {
                if (world == lastWorld_) return false;
                pendingMatrix_ = cachedLocal_ * world;
                if (pendingMatrix_ == current_.matrix) {
                    lastWorld_ = world;
                    return false;
                }
#ifdef BD_CUBE_UNIFIED_DRAW
                if constexpr (Unified) {
                    // 面と付属線を同時に持つ場合は、通常の更新で両方の行列を更新する。
                    if (container.count() != 1) {
                        readFullState(frame, &cachedPath_, &world, graph);
                        return !pending_.sameSceneState(current_);
                    }
                }
#endif
                pendingWorld_ = world;
                pendingDisplayStyle_ = frame.getDisplayStyle();
                pendingDisplayRevision_ = displayMonitor->displayRevision();
                matrixUpdate_ = MatrixUpdate::ready;
                return true;
            }
            readFullState(frame, haveWorld ? &cachedPath_ : nullptr, haveWorld ? &world : nullptr, graph);
            const bool changed = !available || !pending_.sameSceneState(current_);
            canSkip_ = !changed && cachedPathRevision_ != 0;
            return changed;
        }
#else
        pending_ = readState(frame);
#endif
        return !ready_ || !activeResourcesMatch(MRenderer::theRenderer()) ||
            container.count() != activeItemCount() || settingsChanged || modeChanged() ||
            !pending_.sameSceneState(current_) || !activeGeometryIsCurrent();
    }

    void update(MSubSceneContainer& container, const MFrameContext& frame) override {
        // Undo で復帰するときはパス・表示状態・変形を再取得する
        if (!object_.isValid()) {
            container.clear();
            ready_ = geometryReady_ = false;
            drawMatrixCache_.revision = 0;
#ifdef BD_CUBE_CACHE_DISPLAY_STATE
            cachedPathRevision_ = 0;
            localValid_ = canSkip_ = false;
            displayCache_ = {};
#endif
            return;
        }
#ifdef BD_CUBE_PROFILE
        Scope scope(Method::subSceneUpdate);
#endif
#ifdef BD_CUBE_CACHE_DISPLAY_STATE
        const auto transientRevision = std::exchange(transientRevision_, 0);
        auto matrixUpdate = std::exchange(matrixUpdate_, MatrixUpdate::none);
#endif
        if (!node_) return;
        auto* renderer = MRenderer::theRenderer();
#ifdef BD_CUBE_UNIFIED_DRAW
        if constexpr (Unified) {
            if (modeChanged()) {
                const auto revision = fill_.style->revision();
                const bool active = unified::StyleState::isFill(revision);
                if (active != fill_.active) {
                    // 先に描画項目を除去し、それまで参照されていたバッファを解放する。
                    container.clear();
                    ownedVertices_.reset();
                    sharedIndices_.reset();
                    templateLineIndices_.reset();
                    resources_.reset();
                    geometry_ = {};
                    fill_.setGeometry({});
                    fill_.resetBuffers();
                    fill_.active = active;
                    hasTemplateItems_ = false;
                    geometryReady_ = ready_ = false;
                }
                fill_.revision = revision;
#ifdef BD_CUBE_CACHE_DISPLAY_STATE
                matrixUpdate = MatrixUpdate::none;
                readFullState(frame, nullptr, nullptr, graphRevision());
#else
                pending_ = readState(frame);
#endif
            }
            if (fill_.active) {
#ifdef BD_CUBE_CACHE_DISPLAY_STATE
                if (matrixUpdate != MatrixUpdate::none) {
                    if (activeResourcesMatch(renderer)) {
                        if (tryMatrixUpdate(container, frame, container.find(activeItemName()), false, matrixUpdate,
                                transientRevision)) return;
                    } else {
                        readFullState(frame, nullptr, nullptr, graphRevision());
                    }
                }
#endif
                updateFill(container, renderer);
                return;
            }
        }
#endif
        if (!resources_ || !resources_->matches(renderer)) {
            container.clear();
            ownedVertices_.reset();
            sharedIndices_.reset();
#ifdef BD_CUBE_UNIFIED_DRAW
            if constexpr (Unified) templateLineIndices_.reset();
#endif
            resources_ = resourcesFor(renderer);
            ready_ = false;
        }
        if (!resources_) return;

        auto* item = container.find(activeItemName());

#ifdef BD_CUBE_CACHE_DISPLAY_STATE
        if (matrixUpdate != MatrixUpdate::none &&
            tryMatrixUpdate(container, frame, item, item == nullptr, matrixUpdate, transientRevision)) return;
#else
        (void)frame;
#endif
        bool geometryChanged = false;
        if (!geometryReady_ || node_->geometryRevision() != geometry_.revision) {
            const auto geometry = node_->baseDrawGeometry();
            geometryChanged = !geometryReady_ ||
                !cube::sameDrawTopology(geometry, geometry_) ||
                !cube::sameDrawVertices(geometry, geometry_) ||
                geometry.bounds.min() != geometry_.bounds.min() ||
                geometry.bounds.max() != geometry_.bounds.max();
            geometry_ = geometry;
            geometryReady_ = true;
        }

#ifdef BD_CUBE_UNIFIED_DRAW
        if constexpr (Unified) {
            const bool templated = geometry_.indexedLines() && geometry_.indexedLines()->hasTemplate();
            hasTemplateItems_ = templated;
            if (templated || templateLineIndices_) {
                if (geometryChanged || !ready_) {
                    container.clear();
                    ownedVertices_.reset();
                    sharedIndices_.reset();
                    templateLineIndices_.reset();
                    item = nullptr;
                    ready_ = false;
                }
                if (templated) {
                    updateLineTemplateItems(container);
                    return;
                }
            }
        }
#endif
        const bool created = item == nullptr;
        if (created) item = createItem(container, drawSettings_.values.drawOnTop);
        if (!item) return;
#ifdef BD_CUBE_CACHE_DISPLAY_STATE
        const bool reinitialize = created || !ready_ || item->InternalObjectId() != lastItemId_;
#else
        const bool reinitialize = created || !ready_;
#endif
        const auto fail = [&]() {
            item->enable(false);
            ready_ = false;
        };
        if (reinitialize || pending_.color != current_.color || pending_.settings.lineWidth != current_.settings.lineWidth ||
            pending_.settings.transparency != current_.settings.transparency) {
#ifdef BD_CUBE_PROFILE
            Scope shaderScope(Method::subSceneUpdateShader);
#endif
            auto* shader = resources_->shader(pending_.color, pending_.settings.lineWidth, pending_.settings.transparency);
            if (!shader || !item->setShader(shader)) {
                fail();
                return;
            }
        }
        const bool orderChanged = pending_.settings.drawOnTop != current_.settings.drawOnTop;
        if ((reinitialize || orderChanged) && item->isDrawLast() != pending_.settings.drawOnTop) {
            item->setDrawLast(pending_.settings.drawOnTop);
        }
        // SubScene では setDrawLast だけで遮蔽が切り替わらないため、既存バッファを再関連付けする。
        if ((reinitialize || geometryChanged || orderChanged) &&
            !bindGeometry(*item, orderChanged && ready_ && !geometryChanged)) {
            fail();
            return;
        }

        // 親階層を含む行列を明示し、変形中もローカル頂点バッファを再利用する。
        if (reinitialize || pending_.matrix != current_.matrix) {
#ifdef BD_CUBE_PROFILE
            Scope matrixScope(Method::subSceneSetMatrix);
#endif
            if (!item->setMatrix(&pending_.matrix)) {
                fail();
                return;
            }
        }
        if (reinitialize || pending_.linesSelectable != current_.linesSelectable) {
            item->setSelectionMask(pending_.linesSelectable
                ? MSelectionMask(MSelectionMask::kSelectLocators) : MSelectionMask());
        }
        if (reinitialize || pending_.hideOnPlayback != current_.hideOnPlayback) {
            item->setHideOnPlayback(pending_.hideOnPlayback);
        }
        if (item->isEnabled() != pending_.linesVisible) item->enable(pending_.linesVisible);
#ifdef BD_CUBE_CACHE_DISPLAY_STATE
        lastItemId_ = item->InternalObjectId();
        canSkip_ = cachedPathRevision_ != 0;
#endif
        current_ = pending_;
        drawSettings_.markApplied();
        ready_ = true;
    }

    bool getSelectionPath([[maybe_unused]] const MRenderItem& item, MDagPath& path) const override {
        if (!object_.isValid()) {
            path = MDagPath();
            return true;
        }
        path = ready_ && current_.linesSelectable ? current_.path : MDagPath();
#ifdef BD_CUBE_UNIFIED_DRAW
        if constexpr (Unified) {
            if (const auto name = item.name(); name == templateLineName() || name == fillItemName(false, true) ||
                name == fillItemName(true, true)) {
                path = MDagPath();
                return true;
            }
            if (modeChanged() || (fill_.active && path.isValid() && !path.pop())) path = MDagPath();
        }
#endif
        return true;
    }

private:
    bool modeChanged() const {
#ifdef BD_CUBE_UNIFIED_DRAW
        if constexpr (Unified) return fill_.revision != fill_.style->revision();
#endif
        return false;
    }

    bool activeResourcesMatch(MRenderer* renderer) const {
#ifdef BD_CUBE_UNIFIED_DRAW
        if constexpr (Unified) {
            if (fill_.active) return fill_.buffers && fill_.buffers->matches(renderer);
        }
#endif
        return resources_ && resources_->matches(renderer);
    }

    bool activeGeometryIsCurrent() const {
#ifdef BD_CUBE_UNIFIED_DRAW
        if constexpr (Unified) {
            if (fill_.active) return node_->geometryRevision() == fill_.shape.revision;
        }
#endif
        return node_->geometryRevision() == geometry_.revision;
    }

    unsigned int activeItemCount() const {
#ifdef BD_CUBE_UNIFIED_DRAW
        if constexpr (Unified) {
            if (fill_.active) return fill_.itemCount;
            if (templateLineIndices_) return sharedIndices_ ? 2 : 1;
        }
#endif
        return 1;
    }

#if defined(BD_CUBE_UNIFIED_DRAW) && defined(BD_CUBE_CACHE_DISPLAY_STATE)
    bool transparentItemsAreCurrent(const MSubSceneContainer& container) const {
        if (!ready_ || !geometryReady_ || current_.settings.transparency != 1.0f ||
            current_.linesVisible || current_.linesSelectable || !activeGeometryIsCurrent() ||
            !activeResourcesMatch(MRenderer::theRenderer())) return false;
        const auto count = container.count();
        if (count == 0 || count != activeItemCount()) return false;

        const auto disabled = [&](const MString& name, MUint64 id) {
            const auto* item = container.find(name);
            return item && item->InternalObjectId() == id && !item->isEnabled();
        };
        if constexpr (Unified) {
            if (fill_.active) {
                return (!fill_.hasFaces() || (fill_.bound[0] && disabled(fillItemName(false), fill_.itemIds[0]))) &&
                    (!fill_.hasLines() || (fill_.bound[1] && disabled(fillItemName(true), fill_.itemIds[1]))) &&
                    (!fill_.hasTemplateFaces() || (fill_.bound[2] && disabled(fillItemName(false, true), fill_.itemIds[2]))) &&
                    (!fill_.hasTemplateLines() || (fill_.bound[3] && disabled(fillItemName(true, true), fill_.itemIds[3])));
            }
            if (templateLineIndices_)
                return (!sharedIndices_ || disabled(itemName(), lastItemId_)) &&
                    disabled(templateLineName(), templateLineId_);
        }
        return disabled(itemName(), lastItemId_);
    }
#endif

    const MString& activeItemName() const {
#ifdef BD_CUBE_UNIFIED_DRAW
        if constexpr (Unified) {
            if (fill_.active) {
                if (fill_.hasFaces() || fill_.hasLines()) return fillItemName(!fill_.hasFaces());
                if (fill_.hasTemplate()) return fillItemName(!fill_.hasTemplateFaces(), true);
                return fillItemName(true);
            }
            if (templateLineIndices_ && !sharedIndices_) return templateLineName();
        }
#endif
        return itemName();
    }

#ifdef BD_CUBE_UNIFIED_DRAW
    void updateFill(MSubSceneContainer& container, MRenderer* renderer) {
        if (!geometryReady_ || !activeGeometryIsCurrent()) {
            auto sample = fill_.shape;
            if (!fill_.style->readFillGeometry(sample)) {
                ready_ = false;
                return;
            }
            fill_.setGeometry(sample);
            hasTemplateItems_ = fill_.hasTemplate();
            geometryReady_ = true;
        }
        if (!fill_.buffers || !fill_.buffers->matches(renderer) || fill_.buffers->geometry != fill_.shape.geometry) {
            auto buffers = fill::subScene::buffersFor(renderer, fill_.shape.geometry);
            container.clear();
            fill_.resetBuffers();
            fill_.buffers = std::move(buffers);
            ready_ = false;
        }
        if (!fill_.buffers) return;

        const bool matrixChanged = pending_.matrix != current_.matrix;
        const bool mirrored = (fill_.hasFaces() || fill_.hasTemplateFaces()) &&
            (matrixChanged || !ready_ ? pending_.matrix.det3x3() < 0.0 : fill_.mirrored);
        if (fill_.hasTemplate()) refreshTemplateColor();
        if ((fill_.hasFaces() && !updateFillItem(container, false, matrixChanged, mirrored)) ||
            (fill_.hasLines() && !updateFillItem(container, true, matrixChanged, mirrored)) ||
            (fill_.hasTemplateFaces() && !updateFillItem(container, false, matrixChanged, mirrored, true)) ||
            (fill_.hasTemplateLines() && !updateFillItem(container, true, matrixChanged, mirrored, true))) {
            for (const bool lines : {false, true}) {
                if (auto* item = container.find(fillItemName(lines))) item->enable(false);
                if (auto* item = container.find(fillItemName(lines, true))) item->enable(false);
            }
            ready_ = false;
            return;
        }

        fill_.mirrored = mirrored;
        if (fill_.hasTemplate()) appliedTemplateColor_ = pendingTemplateColor_;
#ifdef BD_CUBE_CACHE_DISPLAY_STATE
        lastItemId_ = fill_.itemIds[fill_.hasFaces() ? 0 : fill_.hasLines() ? 1 : fill_.hasTemplateFaces() ? 2 : 3];
        canSkip_ = cachedPathRevision_ != 0;
#endif
        current_ = pending_;
        drawSettings_.markApplied();
        ready_ = true;
    }

    bool updateFillItem(MSubSceneContainer& container, bool lines, bool matrixChanged, bool mirrored,
        bool templated = false) {
        const auto& name = fillItemName(lines, templated);
        const auto slot = static_cast<unsigned int>(lines) + 2 * templated;
        auto* item = container.find(name);
        if (!item) {
            item = MRenderItem::Create(name, MRenderItem::NonMaterialSceneItem,
                lines ? MGeometry::kLines : MGeometry::kTriangles);
            if (!item) return false;
            fill::configureItem(*item, lines);
            item->setDrawMode(MGeometry::kAll);
            if (!container.add(item)) {
                MRenderItem::Destroy(item);
                return false;
            }
            fill_.bound[slot] = false;
        }
        const auto id = item->InternalObjectId();
        const bool needsBinding = !fill_.bound[slot] || id != fill_.itemIds[slot];
        const bool reinitialize = needsBinding || !ready_;
        const bool orderChanged = pending_.settings.drawOnTop != current_.settings.drawOnTop;
        if ((reinitialize || orderChanged) && item->isDrawLast() != pending_.settings.drawOnTop)
            item->setDrawLast(pending_.settings.drawOnTop);

        if (pending_.settings.transparency < 1.0f &&
            (reinitialize || (templated ? pendingTemplateColor_ != appliedTemplateColor_ : pending_.color != current_.color) ||
             pending_.settings.transparency != current_.settings.transparency || (!lines && mirrored != fill_.mirrored))) {
            const auto color = bdUtilNodes::cubeDisplay::withTransparency(
                templated ? pendingTemplateColor_ : pending_.color, pending_.settings.transparency);
            if (!fill::setItemShader(*item, color, lines, mirrored)) return false;
        }
        if (needsBinding || orderChanged) {
            MVertexBufferArray streams;
            streams.addBuffer("positions", &fill_.buffers->vertices);
            const auto bounds = fill_.shape.geometry ? fill_.shape.geometry->box : cube::bounds();
            auto& indices = templated ? *(lines ? fill_.buffers->templateEdges : fill_.buffers->templateFaces) :
                lines ? fill_.buffers->edges : fill_.buffers->faces;
            if (!setGeometryForRenderItem(*item, streams, indices, &bounds)) return false;
            fill_.itemIds[slot] = id;
            fill_.bound[slot] = true;
        }
        if ((reinitialize || matrixChanged) && !item->setMatrix(&pending_.matrix)) return false;
        if (reinitialize || pending_.linesSelectable != current_.linesSelectable) {
            item->setSelectionMask(pending_.linesSelectable && !templated ? MSelectionMask(MSelectionMask::kSelectLocators)
                                                            : MSelectionMask());
        }
        if (reinitialize || pending_.hideOnPlayback != current_.hideOnPlayback)
            item->setHideOnPlayback(pending_.hideOnPlayback);
        if (item->isEnabled() != pending_.linesVisible) item->enable(pending_.linesVisible);
        return true;
    }

    bool refreshTemplateColor() const {
        std::uint64_t revision = 0;
#ifdef BD_CUBE_CACHE_DISPLAY_STATE
        if (displayMonitor && displayMonitor->ready()) revision = displayMonitor->displayRevision();
#endif
        if (!revision || revision != templateColorRevision_) {
            pendingTemplateColor_ = bdUtilNodes::controllerTemplate::displayColor(pending_.color);
            templateColorRevision_ = revision;
        }
        return pendingTemplateColor_ != appliedTemplateColor_;
    }

    void updateLineTemplateItems(MSubSceneContainer& container) {
        if (!ownedVertices_) {
            ownedVertices_ = vertexBuffer(geometry_);
            if (cube::drawIndexCount(geometry_)) sharedIndices_ = resources_->sharedIndexBuffer(geometry_);
            templateLineIndices_ = indexBuffer(geometry_, true);
            if (!ownedVertices_ || !templateLineIndices_ || (cube::drawIndexCount(geometry_) && !sharedIndices_)) {
                ownedVertices_.reset();
                return;
            }
        }
        if (pending_.linesVisible) refreshTemplateColor();
        const bool matrixChanged = pending_.matrix != current_.matrix;
        const bool orderChanged = pending_.settings.drawOnTop != current_.settings.drawOnTop;
        const auto update = [&](const MString& name, MIndexBuffer& indices, bool templated, MUint64& lastId) {
            auto* item = container.find(name);
            if (!item) item = createItem(container, pending_.settings.drawOnTop, name);
            if (!item) return false;
            const auto id = item->InternalObjectId();
            const bool rebuild = !ready_ || id != lastId;
            if ((rebuild || orderChanged) && item->isDrawLast() != pending_.settings.drawOnTop)
                item->setDrawLast(pending_.settings.drawOnTop);
            const auto color = templated ? pendingTemplateColor_ : pending_.color;
            if (pending_.settings.transparency < 1.0f &&
                (rebuild || color != (templated ? appliedTemplateColor_ : current_.color) ||
                    pending_.settings.lineWidth != current_.settings.lineWidth ||
                    pending_.settings.transparency != current_.settings.transparency)) {
                auto* shader = resources_->shader(color, pending_.settings.lineWidth, pending_.settings.transparency);
                if (!shader || !item->setShader(shader)) return false;
            }
            if (rebuild || orderChanged) {
                MVertexBufferArray streams;
                streams.addBuffer("positions", ownedVertices_.get());
                const auto bounds = cube::staticLineBounds(geometry_);
                if (!setGeometryForRenderItem(*item, streams, indices, &bounds)) return false;
            }
            if ((rebuild || matrixChanged) && !item->setMatrix(&pending_.matrix)) return false;
            if (rebuild || pending_.linesSelectable != current_.linesSelectable)
                item->setSelectionMask(pending_.linesSelectable && !templated ?
                    MSelectionMask(MSelectionMask::kSelectLocators) : MSelectionMask());
            if (rebuild || pending_.hideOnPlayback != current_.hideOnPlayback)
                item->setHideOnPlayback(pending_.hideOnPlayback);
            if (item->isEnabled() != pending_.linesVisible) item->enable(pending_.linesVisible);
            lastId = id;
            return true;
        };
        if ((sharedIndices_ && !update(itemName(), *sharedIndices_, false, normalLineId_)) ||
            !update(templateLineName(), *templateLineIndices_, true, templateLineId_)) {
            if (auto* item = container.find(itemName())) item->enable(false);
            if (auto* item = container.find(templateLineName())) item->enable(false);
            ready_ = false;
            return;
        }
#ifdef BD_CUBE_CACHE_DISPLAY_STATE
        lastItemId_ = sharedIndices_ ? normalLineId_ : templateLineId_;
        canSkip_ = cachedPathRevision_ != 0;
#endif
        appliedTemplateColor_ = pendingTemplateColor_;
        current_ = pending_;
        drawSettings_.markApplied();
        ready_ = true;
    }
#endif

    bool bindGeometry(MRenderItem& item, bool reuseBuffers) {
        std::unique_ptr<MVertexBuffer> replacement;
        auto sharedIndices = reuseBuffers ? sharedIndices_ : nullptr;
        MVertexBuffer* vertices = reuseBuffers ? ownedVertices_.get() : nullptr;
        MIndexBuffer* indices = nullptr;
        if (geometry_.indexedLines()) {
            if (!sharedIndices) sharedIndices = resources_->sharedIndexBuffer(geometry_);
            if (!sharedIndices) return false;
            indices = sharedIndices.get();
        } else {
            const bool guide = geometry_.guideLine;
            const bool fin = geometry_.fin() != nullptr;
            const bool offset = cube::hasDrawOffsetLine(geometry_);
            if (!resources_->ensureLines(guide, fin, offset)) return false;
            const auto& shared = resources_->lines[guide][fin][offset];
            indices = shared.indices.get();
            if (cube::hasDefaultDrawVertices(geometry_)) vertices = shared.vertices.get();
        }
        if (!vertices) {
            replacement = vertexBuffer(geometry_);
            if (!replacement) return false;
            vertices = replacement.get();
        }
        MVertexBufferArray buffers;
        buffers.addBuffer("positions", vertices);
        {
#ifdef BD_CUBE_PROFILE
            Scope bindScope(Method::subSceneBindGeometry);
#endif
            const auto bounds = cube::transformedBounds(geometry_, MMatrix::identity);
            if (!setGeometryForRenderItem(item, buffers, *indices, &bounds)) {
                return false;
            }
        }
        // 描画との関連付けが完了するまで旧バッファを保持する。
        if (!reuseBuffers || replacement) ownedVertices_ = std::move(replacement);
        sharedIndices_ = std::move(sharedIndices);
        return true;
    }

#ifdef BD_CUBE_CACHE_DISPLAY_STATE
    static std::uint64_t graphRevision() {
        return displayMonitor && displayMonitor->ready() ? displayMonitor->graphRevision() : 0;
    }

    enum class MatrixUpdate { none, ready, deferred };
    enum class DeferredResult { rejected, sameMatrix, ready };

    bool tryMatrixUpdate(MSubSceneContainer& container, const MFrameContext& frame, MRenderItem* item,
        bool created, MatrixUpdate matrixUpdate, std::uint64_t transientRevision) {
        const auto graph = graphRevision();
        const bool deferred = matrixUpdate == MatrixUpdate::deferred;
        const bool currentItem = item && ready_ && geometryReady_ && !created && container.count() == 1 &&
            item->InternalObjectId() == lastItemId_ && graph != 0 && graph == cachedPathRevision_ &&
            activeGeometryIsCurrent() && displayMonitor->displayRevision() == pendingDisplayRevision_ &&
            frame.getDisplayStyle() == pendingDisplayStyle_ && item->isEnabled() == current_.linesVisible;
        const auto resolved = deferred && currentItem ? resolveDeferred(frame, transientRevision, graph)
                                                      : DeferredResult::rejected;
        if (resolved == DeferredResult::sameMatrix) return true;
        bool sameWinding = true;
#ifdef BD_CUBE_UNIFIED_DRAW
        if constexpr (Unified) {
            if (fill_.active && (fill_.hasFaces() || fill_.hasTemplateFaces()))
                sameWinding = (pendingMatrix_.det3x3() < 0.0) == fill_.mirrored;
        }
#endif
        if (currentItem && sameWinding && (deferred ? resolved == DeferredResult::ready
            : (transientRevision ? transientStillCurrent(frame, transientRevision)
                : (drawMatrixCache_.revision == node_->shapeMatrixRevision() && drawMatrixCache_.validAtCurrentTime())))) {
#ifdef BD_CUBE_PROFILE
            Scope matrixScope(Method::subSceneSetMatrix);
#endif
            if (item->setMatrix(&pendingMatrix_)) {
                current_.matrix = pendingMatrix_;
                lastWorld_ = pendingWorld_;
            } else {
                item->enable(false);
                ready_ = false;
                canSkip_ = false;
            }
            return true;
        }
        // 判定後にコンテナや表示状態が変わった場合は、現在の状態で描画項目を構成する。
        readFullState(frame, nullptr, nullptr, graphRevision());
        return false;
    }

    bool prepareDeferred(const MSubSceneContainer& container, const MFrameContext& frame,
        std::uint64_t graph) const {
        if (!canSkip_ || !ready_ || !geometryReady_ || !activeResourcesMatch(MRenderer::theRenderer()) ||
            container.count() != 1 || !activeGeometryIsCurrent() || !(current_.path == cachedPath_) ||
            !MDGContext::current().isNormal()) return false;
        const auto displayStyle = frame.getDisplayStyle();
        const auto displayRevision = displayMonitor->displayRevision();
        if (!displayCache_.canReuseWithoutStatus(displayMonitor, displayStyle) ||
            !(displayCache_.cachedValue() == current_)) return false;

        const auto revision = node_->shapeMatrixRevision();
        MTime time;
        // プラグへ読みに行かず、評価済みの接続値を取得できた時だけ保留する。
        if (!node_->tryPublishedShapeMatrix(revision, pendingMatrix_, time)) return false;
        if (lastDeferredTime_ && time == *lastDeferredTime_) return false;
        if (graphRevision() != graph || displayMonitor->displayRevision() != displayRevision ||
            node_->shapeMatrixRevision() != revision) return false;

        pendingDisplayStyle_ = displayStyle;
        pendingDisplayRevision_ = displayRevision;
        transientRevision_ = revision;
        transientTime_ = time;
        lastDeferredTime_ = time;
        // 保留中の pendingMatrix_ はローカル行列。ワールド行列と表示状態は update で取得する。
        matrixUpdate_ = MatrixUpdate::deferred;
        return true;
    }

    DeferredResult resolveDeferred(const MFrameContext& frame, std::uint64_t revision, std::uint64_t graph) {
        if (!displayMonitor->isPlaying() || !MDGContext::current().isNormal() ||
            MAnimControl::currentTime() != transientTime_ || node_->shapeMatrixRevision() != revision)
            return DeferredResult::rejected;

        MStatus status;
        const auto world = cachedPath_.inclusiveMatrix(&status);
        if (!status || graphRevision() != graph ||
            !displayCache_.canReuse(displayMonitor, frame.getDisplayStyle(),
                [&] { return MGeometryUtilities::displayStatus(cachedPath_); }) ||
            !(displayCache_.cachedValue() == current_) ||
            !MDGContext::current().isNormal() || MAnimControl::currentTime() != transientTime_ ||
            node_->shapeMatrixRevision() != revision || !activeGeometryIsCurrent() ||
            graphRevision() != graph || displayMonitor->displayRevision() != pendingDisplayRevision_ ||
            frame.getDisplayStyle() != pendingDisplayStyle_) return DeferredResult::rejected;

        const auto composite = pendingMatrix_ * world;
        if (composite == current_.matrix) {
            drawMatrixCache_ = {pendingMatrix_, revision, transientTime_};
            cachedLocal_ = pendingMatrix_;
            lastWorld_ = world;
            localValid_ = true;
            return DeferredResult::sameMatrix;
        }
        pendingWorld_ = world;
        pendingMatrix_ = composite;
        localValid_ = false;
        return DeferredResult::ready;
    }

    bool transientStillCurrent(const MFrameContext& frame, std::uint64_t revision) const {
        if (!MDGContext::current().isNormal() || MAnimControl::currentTime() != transientTime_) return false;
        MStatus status;
        const auto world = cachedPath_.inclusiveMatrix(&status);
        return status && world == pendingWorld_ &&
            displayCache_.canReuse(displayMonitor, frame.getDisplayStyle(),
                [&] { return MGeometryUtilities::displayStatus(cachedPath_); }) &&
            displayCache_.cachedValue() == current_ && node_->shapeMatrixRevision() == revision &&
            activeGeometryIsCurrent() && graphRevision() == cachedPathRevision_ &&
            displayMonitor->displayRevision() == pendingDisplayRevision_;
    }

    bool localAndDisplayUnchanged(const MFrameContext& frame) const {
        return canSkip_ && localValid_ && drawMatrixCache_.revision == node_->shapeMatrixRevision() &&
            drawMatrixCache_.validAtCurrentTime() && MDGContext::current().isNormal() &&
            displayCache_.canReuse(displayMonitor, frame.getDisplayStyle(),
                [&] { return MGeometryUtilities::displayStatus(cachedPath_); });
    }

    void readFullState(const MFrameContext& frame, const MDagPath* path, const MMatrix* world,
        std::uint64_t graph) const {
        localValid_ = false;
        pending_ = readState<true>(frame, path, world);
        cachedPath_ = pending_.path;
        cachedPathRevision_ = cachedPath_.isValid() ? graph : 0;
    }
#endif

    template<bool cacheTransforms = false>
    DrawState readState(const MFrameContext& frame, const MDagPath* knownPath = nullptr,
        const MMatrix* knownWorld = nullptr, const MMatrix* localForThisDraw = nullptr) const {
#ifdef BD_CUBE_PROFILE
        Scope scope(Method::subSceneReadState);
#endif
        DrawState state;
        state.settings = drawSettings_.values;
        MStatus status;
        if (knownPath) {
            state.path = *knownPath;
        } else {
            const MFnDagNode node(object_.object(), &status);
            if (!status || !node.getPath(state.path) || !state.path.isValid()) {
                state.path = MDagPath();
                return state;
            }
        }
        const auto parentMatrix = knownWorld ? *knownWorld : state.path.inclusiveMatrix(&status);
        if (!status) {
            state.path = MDagPath();
            return state;
        }
        const auto local = localForThisDraw ? *localForThisDraw : node_->shapeDrawMatrix(&drawMatrixCache_);
        state.matrix = local * parentMatrix;
        const auto displayStyle = frame.getDisplayStyle();
        const auto displayStatus = [&] {
#ifdef BD_CUBE_PROFILE
            Scope scope(Method::subSceneProbeDisplayStatus);
#endif
            return MGeometryUtilities::displayStatus(state.path);
        };
        const auto readValues = [&](DisplayStatus status) {
            return readDisplay(state.path, MFnDagNode(object_.object()), status,
                (displayStyle & MFrameContext::kSelectionHighlighting) != 0);
        };
#ifdef BD_CUBE_CACHE_DISPLAY_STATE
        if constexpr (cacheTransforms) {
            lastWorld_ = parentMatrix;
            cachedLocal_ = local;
            localValid_ = MDGContext::current().isNormal() && drawMatrixCache_.revision != 0 &&
                drawMatrixCache_.revision == node_->shapeMatrixRevision() &&
                drawMatrixCache_.validAtCurrentTime();
        }
        static_cast<DisplayValues&>(state) = displayCache_.read(
            displayMonitor, state.path, displayStyle, displayStatus, readValues
        );
#else
        static_cast<DisplayValues&>(state) = readValues(displayStatus());
#endif
        const bool hasVisibleLines = state.settings.transparency < 1.0f;
        state.linesVisible = state.visible && hasVisibleLines;
        state.linesSelectable = state.selectable && hasVisibleLines;
        return state;
    }

    static DisplayValues readDisplay(const MDagPath& path, const MFnDagNode& node,
        DisplayStatus displayStatus, bool highlighting) {
#ifdef BD_CUBE_PROFILE
        Scope displayScope(Method::subSceneReadDisplayState);
#endif
        DisplayValues state;
        MStatus status;
        state.visible = path.isVisible(&status) && status && !node.isIntermediateObject();
        const auto overrides = path.getDrawOverrideInfo();
        const auto type = path.isTemplated() ? MDAGDrawOverrideInfo::kDisplayTypeTemplate
            : (overrides.fOverrideEnabled ? overrides.fDisplayType : MDAGDrawOverrideInfo::kDisplayTypeNormal);
        if (overrides.fOverrideEnabled) state.visible = state.visible && overrides.fEnableVisible;
        state.hideOnPlayback = overrides.fOverrideEnabled && !overrides.fPlaybackVisible;
        state.selectable = state.visible && type == MDAGDrawOverrideInfo::kDisplayTypeNormal;
        state.color = bdUtilNodes::cubeDisplay::wireColor(path, displayStatus, type, overrides, highlighting);
        return state;
    }

    const MObjectHandle object_;
    BdShpLDeformableCubeNode* node_;
    std::shared_ptr<SharedResources> resources_;
    std::unique_ptr<MVertexBuffer> ownedVertices_;
    std::shared_ptr<MIndexBuffer> sharedIndices_;
#ifdef BD_CUBE_UNIFIED_DRAW
    std::unique_ptr<MIndexBuffer> templateLineIndices_;
    MUint64 normalLineId_ = 0;
    MUint64 templateLineId_ = 0;
    bool hasTemplateItems_ = false;
    mutable std::uint64_t templateColorRevision_ = 0;
    mutable MColor pendingTemplateColor_;
    MColor appliedTemplateColor_;
#endif
    BdShpLDeformableCubeNode::Geometry geometry_{};
    DrawState current_;
    mutable DrawState pending_;
    mutable BdShpLDeformableCubeNode::DrawSettingsCache drawSettings_;
    mutable BdShpLDeformableCubeNode::DrawMatrixCache drawMatrixCache_;
#ifdef BD_CUBE_UNIFIED_DRAW
    std::conditional_t<Unified, FillModeState, LineModeState> fill_;
#endif
#ifdef BD_CUBE_CACHE_DISPLAY_STATE
    mutable display::DisplayCache<DisplayValues> displayCache_;
    mutable MDagPath cachedPath_;
    mutable std::uint64_t cachedPathRevision_ = 0;
    mutable MMatrix lastWorld_;
    mutable MMatrix cachedLocal_;
    mutable MMatrix pendingWorld_;
    mutable MMatrix pendingMatrix_;
    mutable std::uint64_t pendingDisplayRevision_ = 0;
    mutable unsigned int pendingDisplayStyle_ = 0;
    mutable bool localValid_ = false;
    mutable MatrixUpdate matrixUpdate_ = MatrixUpdate::none;
    mutable std::optional<MTime> lastDeferredTime_;
    mutable std::uint64_t transientRevision_ = 0;
    mutable MTime transientTime_;
    MUint64 lastItemId_ = 0;
    mutable bool canSkip_ = false;
#endif
    bool geometryReady_ = false;
    bool ready_ = false;
};
}

MHWRender::MPxSubSceneOverride* BdShpLDeformableCubeNode::createSubSceneOverride(const MObject& object) {
#ifdef BD_CUBE_UNIFIED_DRAW
    if (const auto* style = unified::styleNode(object)) return new DeformableCubeSubSceneOverride<true>(object, style);
#endif
    return new DeformableCubeSubSceneOverride<>(object);
}

#ifdef BD_CUBE_CACHE_DISPLAY_STATE
display::DisplayMonitor* display::activeSubSceneDisplayMonitor() {
    return displayMonitor;
}

void BdShpLDeformableCubeNode::startDisplayStateMonitoring() {
    displayMonitor = new display::DisplayMonitor();
}
#endif

void BdShpLDeformableCubeNode::cleanupDrawResources() {
#ifdef BD_CUBE_CACHE_DISPLAY_STATE
    delete std::exchange(displayMonitor, nullptr);
#endif
    delete resourceCache;
    resourceCache = nullptr;
}
