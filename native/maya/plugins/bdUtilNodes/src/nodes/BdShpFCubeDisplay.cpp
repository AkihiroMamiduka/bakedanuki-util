#include "bdUtilNodes/draw/CubeDisplayColor.h"
#include "bdUtilNodes/draw/CubeDrawSettings.h"
#include "bdUtilNodes/draw/FilledCubeDraw.h"

#include <atomic>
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
    return displayState(path, highlighting, MGeometryUtilities::displayStatus(path));
}

DisplayState displayState(const MDagPath& path, bool highlighting, DisplayStatus status) {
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
void releaseManagedShader(MRenderer* renderer, const MShaderManager* manager, MShaderInstance* shader) {
    auto* current = MRenderer::theRenderer(false);
    if (shader && current == renderer && current && current->getShaderManager() == manager)
        manager->releaseShader(shader);
}

struct ShaderData final : public MUserData {
    MRenderer* renderer = nullptr;
    const MShaderManager* manager = nullptr;
    DrawAPI api = kNone;
    MShaderInstance* shader = nullptr;
    MColor color, dormant;
    float lineWidth = 1.0f;
    bool edges = false, mirrored = false, dagGeometry = false;
    ~ShaderData() override { releaseManagedShader(renderer, manager, shader); }
};

struct CPVShaderData final : public MUserData {
    MRenderer* renderer = nullptr;
    const MShaderManager* manager = nullptr;
    DrawAPI api = kNone;
    MShaderInstance* shader = nullptr;
    bool edges = false, mirrored = false, dagGeometry = false;
    ~CPVShaderData() override { releaseManagedShader(renderer, manager, shader); }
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

struct SavedDepth {
    const MDepthStencilState* previous = nullptr;
    const MDepthStencilState* blocked = nullptr;
    bool retry = false;
};

thread_local std::vector<SavedDepth> suppressedPasses;

bool restoreDepth(MStateManager* manager) {
    auto& saved = suppressedPasses.back();
    if (saved.blocked) {
        if (!manager || !manager->setDepthStencilState(saved.previous)) {
            saved.retry = true;
            return false;
        }
        MStateManager::releaseDepthStencilState(saved.blocked);
        MStateManager::releaseDepthStencilState(saved.previous);
        activeReplacements.fetch_sub(1, std::memory_order_release);
    }
    suppressedPasses.pop_back();
    return true;
}

void suppressDepth(MStateManager* manager) {
    suppressedPasses.push_back({});
    if (!manager) return;
    const auto* previous = manager->getDepthStencilState();
    if (!previous) return;
    MDepthStencilStateDesc description;
    description.depthEnable = true;
    description.depthWriteEnable = false;
    description.depthFunc = MStateManager::kCompareNever;
    description.stencilEnable = false;
    const auto* blocked = MStateManager::acquireDepthStencilState(description);
    if (blocked && manager->setDepthStencilState(blocked)) {
        suppressedPasses.back() = {previous, blocked, false};
        activeReplacements.fetch_add(1, std::memory_order_release);
    } else {
        if (blocked) MStateManager::releaseDepthStencilState(blocked);
        MStateManager::releaseDepthStencilState(previous);
    }
}

template<bool mirrored, bool changeColor, bool restore, bool dagGeometry>
void drawTranslucentFace(MDrawContext& context, const MRenderItemList& items, MShaderInstance* shader) {
    auto* manager = context.getStateManager();
    if constexpr (!restore) {
        while (!suppressedPasses.empty() && suppressedPasses.back().retry && restoreDepth(manager)) {}
    }
    const auto& semantics = context.getPassContext().passSemantics();
    for (unsigned int index = 0; index < semantics.length(); ++index) {
        if (semantics[index] != MPassContext::kCullFrontSemantic) continue;
        // 前面と背面の分割描画で、表面だけを合成する。
        if constexpr (restore) {
            if (!suppressedPasses.empty()) restoreDepth(manager);
        } else {
            suppressDepth(manager);
        }
        return;
    }
    drawState<false, mirrored, changeColor, restore, dagGeometry>(context, items, shader);
}

template<bool edges, bool mirrored, bool dagGeometry = false>
MShaderInstance* createShader(const MShaderManager& manager, bool changeColor, bool translucent, bool thickLine) {
    const auto shader = thickLine ? MShaderManager::k3dThickLineShader : MShaderManager::k3dSolidShader;
    if constexpr (!edges) {
        if (translucent) return manager.getStockShader(shader,
            changeColor ? drawTranslucentFace<mirrored, true, false, dagGeometry>
                        : drawTranslucentFace<mirrored, false, false, dagGeometry>,
            changeColor ? drawTranslucentFace<mirrored, true, true, dagGeometry>
                        : drawTranslucentFace<mirrored, false, true, dagGeometry>);
    }
    if (changeColor) return manager.getStockShader(shader,
        drawState<edges, mirrored, true, false, dagGeometry>, drawState<edges, mirrored, true, true, dagGeometry>);
    if constexpr (edges) {
        return manager.getStockShader(shader);
    } else {
        return manager.getStockShader(MShaderManager::k3dSolidShader,
            drawState<false, mirrored, false, false, dagGeometry>, drawState<false, mirrored, false, true, dagGeometry>);
    }
}

std::mutex shaderMutex;
std::vector<MSharedPtr<ShaderData>> shaderCache;
std::vector<MSharedPtr<CPVShaderData>> cpvShaderCache;

template<bool mirrored, bool dagGeometry>
MShaderInstance* createCPVFaceShader(const MShaderManager& manager) {
    return manager.getStockShader(MShaderManager::k3dCPVSolidShader,
        drawState<false, mirrored, false, false, dagGeometry>, drawState<false, mirrored, false, true, dagGeometry>);
}

MColor premultiplied(const MColor& color) {
    return MColor(color.r * color.a, color.g * color.a, color.b * color.a, color.a);
}
}

bool setItemShader(MRenderItem& item, const MColor& color, bool edges, bool mirrored, const MColor* dormantColor,
    float lineWidth) {
    auto* renderer = MRenderer::theRenderer();
    const auto* manager = renderer ? renderer->getShaderManager() : nullptr;
    if (!manager) return false;
    const auto api = renderer->drawAPI();
    const auto& dormant = dormantColor ? *dormantColor : color;
    const bool translucent = color.a < 1.0f;
    lineWidth = edges ? fixedCube::validLineWidth(lineWidth) : 1.0f;
    const bool thickLine = edges && (translucent || lineWidth > 1.0f);
    const auto solidColor = translucent && !edges ? premultiplied(color) : color;
    const auto dormantSolidColor = translucent && !edges ? premultiplied(dormant) : dormant;
    const bool dagGeometry = !edges && dormantColor != nullptr;
    mirrored = !edges && mirrored;
    const auto match = [&](const ShaderData& s) {
        return s.renderer == renderer && s.manager == manager && s.api == api &&
            s.color == solidColor && s.dormant == dormantSolidColor && s.edges == edges && s.mirrored == mirrored &&
            s.dagGeometry == dagGeometry && s.lineWidth == lineWidth;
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
        entry->color = solidColor;
        entry->dormant = dormantSolidColor;
        entry->lineWidth = lineWidth;
        const bool changeColor = solidColor != dormantSolidColor;
        if (edges) entry->shader = createShader<true, false>(*manager, changeColor, translucent, thickLine);
        else if (dagGeometry) entry->shader = mirrored ? createShader<false, true, true>(*manager, changeColor, translucent, false)
                                                      : createShader<false, false, true>(*manager, changeColor, translucent, false);
        else entry->shader = mirrored ? createShader<false, true>(*manager, changeColor, translucent, false)
                                     : createShader<false, false>(*manager, changeColor, translucent, false);
        const float widths[] = {lineWidth, lineWidth};
        if (!entry->shader || !entry->shader->setParameter("solidColor", &solidColor.r) ||
            (translucent && !entry->shader->setIsTransparent(true)) ||
            (thickLine && !entry->shader->setParameter("lineWidth", widths))) return false;
        // アニメーションする色が履歴として残り続けないよう、検索用の参照に上限を設ける。
        if (shaderCache.size() == 128) shaderCache.erase(shaderCache.begin());
        shaderCache.push_back(entry);
    }
    if (!item.setShader(entry->shader)) return false;
    if (translucent || (applied && applied->color.a < 1.0f)) item.setTreatAsTransparent(translucent);
    item.setCustomData(MSharedPtr<MUserData>(entry));
    return true;
}

bool setItemCPVShader(MRenderItem& item, bool edges, bool mirrored, bool dagGeometry) {
    auto* renderer = MRenderer::theRenderer();
    const auto* manager = renderer ? renderer->getShaderManager() : nullptr;
    if (!manager) return false;
    const auto api = renderer->drawAPI();
    mirrored = !edges && mirrored;
    dagGeometry = !edges && dagGeometry;
    const auto match = [&](const CPVShaderData& data) {
        return data.renderer == renderer && data.manager == manager && data.api == api &&
            data.edges == edges && data.mirrored == mirrored && data.dagGeometry == dagGeometry;
    };
    const auto applied = item.getCustomData();
    const auto bound = MSharedPtr<CPVShaderData>::dynamic_pointer_cast(applied);
    if (bound && match(*bound)) return true;

    const std::lock_guard<std::mutex> lock(shaderMutex);
    MSharedPtr<CPVShaderData> entry;
    for (const auto& cached : cpvShaderCache) if (match(*cached)) { entry = cached; break; }
    if (!entry) {
        entry = MSharedPtr<CPVShaderData>::make();
        entry->renderer = renderer;
        entry->manager = manager;
        entry->api = api;
        entry->edges = edges;
        entry->mirrored = mirrored;
        entry->dagGeometry = dagGeometry;
        if (edges) entry->shader = manager->getStockShader(MShaderManager::k3dCPVSolidShader);
        else if (dagGeometry) entry->shader = mirrored ? createCPVFaceShader<true, true>(*manager)
                                                       : createCPVFaceShader<false, true>(*manager);
        else entry->shader = mirrored ? createCPVFaceShader<true, false>(*manager)
                                      : createCPVFaceShader<false, false>(*manager);
        if (!entry->shader) return false;
        if (cpvShaderCache.size() == 128) cpvShaderCache.erase(cpvShaderCache.begin());
        cpvShaderCache.push_back(entry);
    }
    if (!item.setShader(entry->shader)) return false;
    const auto uniform = MSharedPtr<ShaderData>::dynamic_pointer_cast(applied);
    if (uniform && uniform->color.a < 1.0f) item.setTreatAsTransparent(false);
    item.setCustomData(MSharedPtr<MUserData>(entry));
    return true;
}

void cleanupShaders() {
    {
        const std::lock_guard<std::mutex> lock(shaderMutex);
        shaderCache.clear();
        cpvShaderCache.clear();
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
