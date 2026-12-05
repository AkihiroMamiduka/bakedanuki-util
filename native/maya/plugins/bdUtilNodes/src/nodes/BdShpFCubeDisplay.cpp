#include "bdUtilNodes/nodes/BdShpFCubeNode.h"
#include "bdUtilNodes/draw/CubeDisplayColor.h"

#include <mutex>
#include <tuple>
#include <vector>

#include <maya/MDrawContext.h>
#include <maya/MHWGeometry.h>
#include <maya/MShaderManager.h>
#include <maya/MSharedPtr.h>
#include <maya/MStateManager.h>
#include <maya/MUserData.h>
#include <maya/MViewport2Renderer.h>

namespace bdUtilNodes::filledCube {
using namespace MHWRender;

DisplayState displayState(const MDagPath& path, bool highlighting) {
    const auto status = MGeometryUtilities::displayStatus(path);
    const auto overrides = path.getDrawOverrideInfo();
    const bool templated = path.isTemplated() || status == kTemplate || status == kActiveTemplate;
    const auto type = templated ? MDAGDrawOverrideInfo::kDisplayTypeTemplate :
        (overrides.fOverrideEnabled ? overrides.fDisplayType : MDAGDrawOverrideInfo::kDisplayTypeNormal);
    const bool visible = path.isVisible() && status != kInvisible && status != kIntermediateObject &&
        (!overrides.fOverrideEnabled || overrides.fEnableVisible);
    return {cubeDisplay::wireColor(path, status, type, overrides, highlighting), visible,
        visible && type == MDAGDrawOverrideInfo::kDisplayTypeNormal,
        overrides.fOverrideEnabled && !overrides.fPlaybackVisible};
}

void configureItem(MRenderItem& item, bool edges) {
    const auto mode = edges ? MGeometry::kWireframe : usesWireEdges() ?
        static_cast<MGeometry::DrawMode>(MGeometry::kShaded | MGeometry::kTextured) : MGeometry::kAll;
    item.setDrawMode(mode);
    item.setWantConsolidation(true);
    item.castsShadows(false);
    item.receivesShadows(false);
    item.setExcludedFromPostEffects(true);
    item.setExcludedFromDefaultMaterialOverride(true);
    item.setObjectTypeExclusionFlag(MFrameContext::kExcludePluginShapes);
    item.depthPriority(edges ? MRenderItem::sDormantWireDepthPriority : MRenderItem::sDormantFilledDepthPriority);
}

namespace {
struct ShaderData final : public MUserData {
    MRenderer* renderer = nullptr;
    const MShaderManager* manager = nullptr;
    DrawAPI api = kNone;
    MShaderInstance* shader = nullptr;
    MColor color, dormant;
    bool edges = false, mirrored = false, dagGeometry = false;
    ~ShaderData() override {
        auto* current = MRenderer::theRenderer(false);
        if (shader && current == renderer && current && current->getShaderManager() == manager)
            manager->releaseShader(shader);
    }
};

struct CachedRaster {
    MRenderer* renderer;
    const MShaderManager* shaderManager;
    DrawAPI api;
    MRasterizerStateDesc description;
    const MRasterizerState* state;
};

std::mutex rasterMutex;
std::vector<CachedRaster> rasterCache;

auto rasterKey(const MRasterizerStateDesc& desc) {
    return std::tie(desc.fillMode, desc.cullMode, desc.frontCounterClockwise, desc.depthBiasIsFloat,
        desc.depthBias, desc.depthBiasClamp, desc.slopeScaledDepthBias, desc.depthClipEnable,
        desc.scissorEnable, desc.multiSampleEnable, desc.antialiasedLineEnable);
}

const MRasterizerState* cachedRaster(const MRasterizerStateDesc& desc) {
    auto* renderer = MRenderer::theRenderer(false);
    if (!renderer) return nullptr;
    const auto api = renderer->drawAPI();
    const auto* shaderManager = renderer->getShaderManager();
    const std::lock_guard<std::mutex> lock(rasterMutex);
    for (const auto& entry : rasterCache) {
        if (entry.renderer == renderer && entry.api == api && entry.shaderManager == shaderManager &&
            rasterKey(entry.description) == rasterKey(desc)) return entry.state;
    }
    const auto* state = MStateManager::acquireRasterizerState(desc);
    if (state) rasterCache.push_back({renderer, shaderManager, api, desc, state});
    return state;
}

struct SavedRaster {
    const MRasterizerState* previous = nullptr;
    bool retry = false;
};

thread_local std::vector<SavedRaster> savedStates;
std::atomic<unsigned int> activeReplacements{0};

bool restoreRaster(MStateManager* manager) {
    auto& saved = savedStates.back();
    if (saved.previous) {
        if (!manager || !manager->setRasterizerState(saved.previous)) {
            saved.retry = true;
            return false;
        }
        MStateManager::releaseRasterizerState(saved.previous);
        activeReplacements.fetch_sub(1, std::memory_order_release);
    }
    savedStates.pop_back();
    return true;
}

template<bool edges, bool mirrored, bool changeColor, bool restore, bool dagGeometry>
void drawState(MDrawContext& context, const MRenderItemList& items, MShaderInstance* shader) {
    if constexpr (changeColor) {
        if (shader && items.length() && !(context.getDisplayStyle() & MFrameContext::kSelectionHighlighting)) {
            const auto* item = items.itemAt(0);
            const auto data = item ? MSharedPtr<ShaderData>::dynamic_pointer_cast(item->getCustomData()) : MSharedPtr<ShaderData>();
            if (data) shader->setParameter("solidColor", restore ? &data->color.r : &data->dormant.r);
        }
    }
    if constexpr (!edges) {
        auto* manager = context.getStateManager();
        if constexpr (restore) {
            // Maya の描画コンテキストと manager の C++ ラッパーは callback をまたいで比較しない。
            if (!savedStates.empty()) restoreRaster(manager);
        } else {
            // 復元失敗時は状態の所有権を保ち、次の描画で再試行する。
            while (!savedStates.empty() && savedStates.back().retry && restoreRaster(manager)) {}
            const bool pending = !savedStates.empty() && savedStates.back().retry;
            savedStates.push_back({});
            if (pending) return;
            const auto* previous = manager ? manager->getRasterizerState() : nullptr;
            if (!previous) return;
            auto description = previous->desc();
            bool reverse = mirrored;
            if constexpr (dagGeometry) {
                // 親 transform の変更では Geometry の updateRenderItems は呼ばれない。
                const bool worldMirrored = context.getMatrix(MFrameContext::kWorldMtx).det3x3() < 0.0;
#ifdef BD_FILLED_CUBE_GEOMETRY_WORLD_MATRIX
                reverse ^= worldMirrored;
#else
                const auto* item = items.length() ? items.itemAt(0) : nullptr;
                const auto path = item && item->isConsolidated() ? item->sourceDagPath() : MDagPath();
                reverse ^= path.isValid() ? path.inclusiveMatrix().det3x3() < 0.0 : worldMirrored;
#endif
            }
            const auto cull = reverse ? MRasterizerState::kCullFront : MRasterizerState::kCullBack;
            if (description.cullMode != cull || description.fillMode != MRasterizerState::kFillSolid) {
                description.cullMode = cull;
                description.fillMode = MRasterizerState::kFillSolid;
                const auto* replacement = cachedRaster(description);
                if (replacement && manager->setRasterizerState(replacement)) {
                    savedStates.back().previous = previous;
                    activeReplacements.fetch_add(1, std::memory_order_release);
                }
            }
            if (!savedStates.back().previous) MStateManager::releaseRasterizerState(previous);
        }
    }
}

template<bool edges, bool mirrored, bool dagGeometry = false>
MShaderInstance* createShader(const MShaderManager& manager, bool changeColor) {
    if (changeColor) return manager.getStockShader(MShaderManager::k3dSolidShader,
        drawState<edges, mirrored, true, false, dagGeometry>, drawState<edges, mirrored, true, true, dagGeometry>);
    if constexpr (edges) {
        return manager.getStockShader(MShaderManager::k3dSolidShader);
    } else {
        return manager.getStockShader(MShaderManager::k3dSolidShader,
            drawState<false, mirrored, false, false, dagGeometry>, drawState<false, mirrored, false, true, dagGeometry>);
    }
}

std::mutex shaderMutex;
std::vector<MSharedPtr<ShaderData>> shaderCache;
}

bool setItemShader(MRenderItem& item, const MColor& color, bool edges, bool mirrored, const MColor* dormantColor) {
    auto* renderer = MRenderer::theRenderer();
    const auto* manager = renderer ? renderer->getShaderManager() : nullptr;
    if (!manager) return false;
    const auto api = renderer->drawAPI();
    const auto& dormant = dormantColor ? *dormantColor : color;
    const bool dagGeometry = !edges && dormantColor != nullptr;
    mirrored = !edges && mirrored;
    const auto match = [&](const ShaderData& s) {
        return s.renderer == renderer && s.manager == manager && s.api == api &&
            s.color == color && s.dormant == dormant && s.edges == edges && s.mirrored == mirrored &&
            s.dagGeometry == dagGeometry;
    };
    const auto applied = MSharedPtr<ShaderData>::dynamic_pointer_cast(item.getCustomData());
    if (applied && match(*applied)) return true;
    const std::lock_guard<std::mutex> lock(shaderMutex);
    MSharedPtr<ShaderData> entry;
    for (const auto& cached : shaderCache) if (match(*cached)) { entry = cached; break; }
    if (!entry) {
        entry = MSharedPtr<ShaderData>::make();
        entry->renderer = renderer;
        entry->manager = manager;
        entry->api = api;
        entry->edges = edges;
        entry->mirrored = mirrored;
        entry->dagGeometry = dagGeometry;
        entry->color = color;
        entry->dormant = dormant;
        const bool changeColor = color != dormant;
        if (edges) entry->shader = createShader<true, false>(*manager, changeColor);
        else if (dagGeometry) entry->shader = mirrored ? createShader<false, true, true>(*manager, changeColor)
                                                      : createShader<false, false, true>(*manager, changeColor);
        else entry->shader = mirrored ? createShader<false, true>(*manager, changeColor)
                                     : createShader<false, false>(*manager, changeColor);
        if (!entry->shader || !entry->shader->setParameter("solidColor", &color.r)) return false;
        // アニメーションする色が履歴として残り続けないよう、検索用の参照に上限を設ける。
        if (shaderCache.size() == 128) shaderCache.erase(shaderCache.begin());
        shaderCache.push_back(entry);
    }
    if (!item.setShader(entry->shader)) return false;
    item.setCustomData(MSharedPtr<MUserData>(entry));
    return true;
}

void cleanupShaders() {
    {
        const std::lock_guard<std::mutex> lock(shaderMutex);
        shaderCache.clear();
    }
    const std::lock_guard<std::mutex> lock(rasterMutex);
    auto* renderer = MRenderer::theRenderer(false);
    for (const auto& entry : rasterCache) {
        if (renderer && entry.renderer == renderer && entry.api == renderer->drawAPI())
            MStateManager::releaseRasterizerState(entry.state);
    }
    rasterCache.clear();
}

bool drawStatesReadyForUnload() { return activeReplacements.load(std::memory_order_acquire) == 0; }
}

#ifdef BD_FILLED_CUBE_L_REFERENCE
namespace bdUtilNodes::lineReference {
using namespace MHWRender;
void beginCull(MDrawContext& context, const MRenderItemList& items, MShaderInstance* shader) {
    filledCube::drawState<false, false, false, false, true>(context, items, shader);
}
void endCull(MDrawContext& context, const MRenderItemList& items, MShaderInstance* shader) {
    filledCube::drawState<false, false, false, true, true>(context, items, shader);
}
}
#endif
