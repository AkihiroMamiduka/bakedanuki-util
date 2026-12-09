#include "bdUtilNodes/nodes/BdShpLCubeNode.h"
#include "bdUtilNodes/draw/CubeDisplayColor.h"
#include "bdUtilNodes/draw/FixedCubeGeometry.h"
#include "FixedCubePanelVisibility.h"

#ifdef BD_CUBE_UNIFIED_DRAW
#include "bdUtilNodes/nodes/BdShpUnifiedCubeNode.h"
#include "bdUtilNodes/nodes/ControllerTemplate.h"
#include <iterator>
#endif
#ifdef BD_FILLED_CUBE_L_REFERENCE
#include "LineReference.h"
#endif
#ifdef BD_CUBE_PROFILE
#include "CubeDiagnostics.h"
#endif
#ifdef BD_CUBE_FRAME_TRACE
#include "CubeFrameTrace.h"
namespace frameTrace = cubeResearch::frameTrace;
#endif

#include <atomic>
#include <cstring>
#include <memory>
#include <mutex>
#include <unordered_map>
#include <vector>

#include <maya/M3dView.h>
#include <maya/MColor.h>
#include <maya/MDagPath.h>
#include <maya/MDrawContext.h>
#include <maya/MEventMessage.h>
#include <maya/MFnDependencyNode.h>
#include <maya/MFrameContext.h>
#include <maya/MGlobal.h>
#include <maya/MHWGeometry.h>
#include <maya/MHWGeometryUtilities.h>
#include <maya/MObjectHandle.h>
#include <maya/MPxGeometryOverride.h>
#include <maya/MSelectionMask.h>
#include <maya/MShaderManager.h>
#include <maya/MSharedPtr.h>
#include <maya/MStringArray.h>
#include <maya/MUserData.h>
#include <maya/MViewport2Renderer.h>

namespace {

using bdUtilNodes::cubeDisplay::HighlightMode;
std::atomic<HighlightMode> panelMode{HighlightMode::mixed};
MCallbackId editorCallback = 0;
bool panelQueryPending = false;
bdUtilNodes::cubeDisplay::FixedCubePanelVisibility panelVisibility;

// 主スレッドで UI 設定を照会する。設定を取得できない場合は VP2 が各パネルで項目を選ぶ。
HighlightMode queryModelEditors() {
    MStringArray editors;
    if (!MGlobal::executeCommand("lsUI -editors", editors)) return panelVisibility.setEditors({});
    std::vector<bdUtilNodes::cubeDisplay::FixedCubePanelVisibility::Editor> editorVisibility;
    for (unsigned int i = 0; i < editors.length(); ++i) {
        M3dView view;
        if (!M3dView::getM3dViewFromModelEditor(editors[i], view)) continue;
        MStatus visibility;
        const bool visible = view.isVisible(&visibility) || !visibility;
        MString name = editors[i];
        name.substitute("\\", "\\\\");
        name.substitute("\"", "\\\"");
        name = MString("\"") + name + "\"";
        int enabled = 0;
        if (!MGlobal::executeCommand(MString("modelEditor -q -selectionHiliteDisplay ") + name, enabled)) {
            return panelVisibility.setEditors({});
        }
        editorVisibility.push_back({editors[i], visible, enabled != 0});
    }
    return panelVisibility.setEditors(std::move(editorVisibility));
}

// 選択色を使う固定 Cube のみを記録する。シーン全体の列挙は不要。
std::mutex watchedMutex;
std::unordered_map<const MHWRender::MPxGeometryOverride*, MObjectHandle> watchedCubes;

void publishPanelMode(HighlightMode mode) {
    if (panelMode.exchange(mode, std::memory_order_relaxed) == mode) return;

    std::vector<MObjectHandle> affected;
    {
        const std::lock_guard<std::mutex> lock(watchedMutex);
        affected.reserve(watchedCubes.size());
        for (const auto& entry : watchedCubes) affected.push_back(entry.second);
    }
    for (const auto& node : affected) {
        if (node.isValid()) MHWRender::MRenderer::setGeometryDrawDirty(node.object(), false);
    }
}

void refreshModelEditors(void*) {
    static bool querying = false;
    if (querying) return;
    {
        const std::lock_guard<std::mutex> lock(watchedMutex);
        if (watchedCubes.empty()) {
            panelQueryPending = true;
            return;
        }
    }
    querying = true;
    const auto mode = queryModelEditors();
    querying = false;
    panelQueryPending = false;
    publishPanelMode(mode);
}

void modelEditorsChanged(void*) {
    panelVisibility.editorChanged();
    refreshModelEditors(nullptr);
}

struct PanelColors final : public MUserData {
    PanelColors(const MColor& base, const MColor& alternate) : base(base), alternate(alternate) {}
    const MColor base;
    const MColor alternate;
};

// 新規・再表示直後のパネルは変更通知を伴わない場合がある。その描画だけ色を補い、元に戻す。
template<bool baseHighlighting, bool restore>
void usePanelColor(MHWRender::MDrawContext& context, const MHWRender::MRenderItemList& items,
                   MHWRender::MShaderInstance* shader) {
#ifdef BD_CUBE_FRAME_DRAW_TRACE
    if constexpr (!restore) cubeResearch::frameDrawTrace::capture(context, items, shader);
#endif
#ifdef BD_CUBE_DRAW_PROFILE
    if constexpr (!restore) cubeResearch::profiling::recordDraw(context, items, shader);
#endif
    const bool highlighting = (context.getDisplayStyle() & MHWRender::MFrameContext::kSelectionHighlighting) != 0;
    if (highlighting == baseHighlighting || !shader || !items.length()) return;
    if constexpr (!restore) {
        MString destination;
        if (context.renderingDestination(destination) == MHWRender::MFrameContext::k3dViewport) {
            panelVisibility.unexpectedViewport(destination);
        }
    }
    const auto* item = items.itemAt(0);
    if (!item) return;
    const auto colors = MSharedPtr<PanelColors>::dynamic_pointer_cast(item->getCustomData());
    if (colors) shader->setParameter("solidColor", restore ? &colors->base.r : &colors->alternate.r);
}

struct CubeShader {
    MHWRender::MRenderer* renderer = nullptr;
    const MHWRender::MShaderManager* manager = nullptr;
    MHWRender::MShaderInstance* shader = nullptr;
    MHWRender::DrawAPI api = MHWRender::kNone;
    MSharedPtr<PanelColors> colors;
    bool baseHighlighting = false;
    float lineWidth = 1.0f;

    ~CubeShader() {
        auto* current = MHWRender::MRenderer::theRenderer(false);
        if (shader && current == renderer && current &&
            current->getShaderManager() == manager) {
            manager->releaseShader(shader);
        }
    }
};

// shaderをDLL終了時のstatic破棄へ残さず、unload時に明示解放する。
struct CubeShaderCache {
    std::vector<std::shared_ptr<CubeShader>> opaqueThin;
    std::vector<std::shared_ptr<CubeShader>> styled;
    std::size_t nextStyled = 0;
};
CubeShaderCache* shaderCache = nullptr;

std::shared_ptr<CubeShader> cubeShader(
    const MColor& color, const MColor& alternate, bool baseHighlighting, float lineWidth
) {
    auto* renderer = MHWRender::MRenderer::theRenderer();
    const auto* manager = renderer ? renderer->getShaderManager() : nullptr;
    if (!manager) return nullptr;
    if (!shaderCache) shaderCache = new CubeShaderCache;
    const bool translucent = color.a < 1.0f;
    // VP2 の透明描画で細線も一度だけ合成されるよう、画面幅を持つ帯として描く。
    const bool styled = lineWidth > 1.0f || translucent;
    auto& shaders = styled ? shaderCache->styled : shaderCache->opaqueThin;
    for (const auto& value : shaders) {
        if (value->renderer == renderer && value->manager == manager &&
            value->api == renderer->drawAPI() && value->colors->base == color &&
            value->colors->alternate == alternate && value->baseHighlighting == baseHighlighting &&
            value->lineWidth == lineWidth && value->colors->base.a == color.a) {
            return value;
        }
    }
    const auto type = styled ? MHWRender::MShaderManager::k3dThickLineShader
                             : MHWRender::MShaderManager::k3dSolidShader;
    MHWRender::MShaderInstance* shader = nullptr;
#ifdef BD_FILLED_CUBE_L_REFERENCE
    using namespace bdUtilNodes::lineReference;
    if (mode() == Mode::cull) {
        if (color == alternate) shader = manager->getStockShader(type, beginCull, endCull);
        else if (baseHighlighting) shader = manager->getStockShader(type,
            cullAndColor<usePanelColor<true, false>, false>, cullAndColor<usePanelColor<true, true>, true>);
        else shader = manager->getStockShader(type,
            cullAndColor<usePanelColor<false, false>, false>, cullAndColor<usePanelColor<false, true>, true>);
    } else
#endif
    if (color == alternate) {
#ifdef BD_CUBE_FRAME_DRAW_TRACE
        shader = manager->getStockShader(type, cubeResearch::frameDrawTrace::capture, nullptr);
#elif defined(BD_CUBE_DRAW_PROFILE)
        shader = manager->getStockShader(type, cubeResearch::profiling::recordDraw, nullptr);
#else
        shader = manager->getStockShader(type);
#endif
    } else if (baseHighlighting) {
        shader = manager->getStockShader(type, usePanelColor<true, false>, usePanelColor<true, true>);
    } else {
        shader = manager->getStockShader(type, usePanelColor<false, false>, usePanelColor<false, true>);
    }
    if (!shader) return nullptr;
    const float width[2] = {lineWidth, lineWidth};
    if (!shader->setParameter("solidColor", &color.r) ||
        (translucent && !shader->setIsTransparent(true)) ||
        (styled && !shader->setParameter("lineWidth", width))) {
        manager->releaseShader(shader);
        return nullptr;
    }
    auto value = std::make_shared<CubeShader>();
    value->renderer = renderer;
    value->manager = manager;
    value->shader = shader;
    value->api = renderer->drawAPI();
    value->colors = MSharedPtr<PanelColors>::make(color, alternate);
    value->baseHighlighting = baseHighlighting;
    value->lineWidth = lineWidth;
    // 線幅・透明度のアニメーションで過去の全設定を保持しない。割当済みの項目は VP2 が所有する。
    constexpr std::size_t maxStyledShaders = 64;
    if (styled && shaders.size() == maxStyledShaders) {
        shaders[shaderCache->nextStyled] = value;
        shaderCache->nextStyled = (shaderCache->nextStyled + 1) % maxStyledShaders;
    } else {
        shaders.push_back(value);
    }
    return value;
}

class CubeGeometryOverride final : public MHWRender::MPxGeometryOverride {
public:
    explicit CubeGeometryOverride(const MObject& node)
        : MPxGeometryOverride(node),
          node_(static_cast<BdShpLCubeNode*>(MFnDependencyNode(node).userNode()))
#ifdef BD_CUBE_UNIFIED_DRAW
          , style_(bdUtilNodes::unifiedCube::styleNode(node))
#endif
#ifdef BD_CUBE_FRAME_TRACE
          , trace_(node, pendingBuffers_)
#endif
    {
        std::memcpy(geometry_.vertices, bdUtilNodes::fixedCube::vertices, sizeof(geometry_.vertices));
        geometry_.bounds = bdUtilNodes::fixedCube::bounds();
    }

    ~CubeGeometryOverride() override {
        if (watchingPanels_.load(std::memory_order_relaxed)) {
            const std::lock_guard<std::mutex> lock(watchedMutex);
            watchedCubes.erase(this);
            panelVisibility.setInUse(!watchedCubes.empty());
        }
    }

    MHWRender::DrawAPI supportedDrawAPIs() const override {
        return MHWRender::kAllDevices;
    }

    bool hasUIDrawables() const override { return false; }
    bool requiresGeometryUpdate() const override {
#ifdef BD_CUBE_PROFILE
        cubeResearch::profiling::Scope scope(cubeResearch::profiling::Method::requiresGeometry);
#endif
        const bool uploadPending = pendingBuffers_.load(std::memory_order_relaxed) != 0 &&
            !deferGeometryUploads_.load(std::memory_order_acquire);
        bool required = uploadPending ||
            (node_ && (node_->geometryRevision() != geometryRevision_.load(std::memory_order_acquire) ||
                node_->needsDrawSettingsUpdate(appliedDrawSettingsRevision_.load(std::memory_order_acquire))));
#ifdef BD_CUBE_UNIFIED_DRAW
        required = required || needsGeometryStyleUpdate();
#endif
#ifdef BD_CUBE_FRAME_TRACE
        trace_.count(required ? frameTrace::reqGeometryYes : frameTrace::reqGeometryNo);
#endif
        return required;
    }
    bool requiresUpdateRenderItems([[maybe_unused]] const MDagPath& path) const override {
#ifdef BD_CUBE_PROFILE
        cubeResearch::profiling::Scope scope(cubeResearch::profiling::Method::requiresRenderItems);
#endif
        bool required = node_ && (node_->geometryRevision() != renderItemsRevision_.load(std::memory_order_acquire) ||
            node_->needsDrawSettingsUpdate(appliedDrawSettingsRevision_.load(std::memory_order_acquire)) ||
            (watchingPanels_.load(std::memory_order_relaxed) &&
             appliedMode_.load(std::memory_order_relaxed) != panelMode.load(std::memory_order_relaxed)));
#ifdef BD_CUBE_UNIFIED_DRAW
        required = required || needsRenderStyleUpdate(path);
#endif
#ifdef BD_CUBE_FRAME_TRACE
        trace_.count(required ? frameTrace::reqItemsYes : frameTrace::reqItemsNo);
#endif
        return required;
    }
    bool supportsEvaluationManagerParallelUpdate() const override { return true; }
    bool supportsVP2CustomCaching() const override { return false; }

    void updateDG() override {
#ifdef BD_CUBE_FRAME_TRACE
        trace_.count(frameTrace::updateDG);
#endif
#ifdef BD_CUBE_PROFILE
        cubeResearch::profiling::Scope scope(cubeResearch::profiling::Method::updateDG);
#endif
        if (!node_) return;
        const bool wasTransparent = drawSettings_.transparency == 1.0f;
        node_->readDrawSettings(drawSettings_, drawSettingsRevision_);
        const bool fullyTransparent = drawSettings_.transparency == 1.0f;
        // 無効な描画項目への転送を再試行せず、再表示に必要な更新ビットを保持する。
        if (fullyTransparent != wasTransparent)
            deferGeometryUploads_.store(fullyTransparent, std::memory_order_release);
#ifdef BD_CUBE_UNIFIED_DRAW
        if (const auto styleRevision = style_ ? style_->revision() : 0) {
            if (bdUtilNodes::unifiedCube::StyleState::isFill(styleRevision)) {
                updateFillGeometry(styleRevision);
                return;
            }
            const auto previous = geometryStyleRevision_.load(std::memory_order_relaxed);
            if (styleRevision != previous) {
                if (bdUtilNodes::unifiedCube::StyleState::isFill(previous)) {
                    fillSample_ = {};
                    pendingBuffers_.store(kAllBuffers, std::memory_order_relaxed);
                    geometryRevision_.store(0, std::memory_order_relaxed);
                }
                geometryStyleRevision_.store(styleRevision, std::memory_order_release);
            }
        }
#endif
        if (node_->geometryRevision() == geometryRevision_.load(std::memory_order_relaxed)) return;
        const auto geometry = node_->geometry();
        const bool topologyChanged = !bdUtilNodes::fixedCube::sameDrawTopology(geometry, geometry_);
        if (topologyChanged) {
#ifdef BD_CUBE_UNIFIED_DRAW
            const auto templateMask = bdUtilNodes::fixedCube::drawIndexCount(geometry, true) ? kTemplateLine : 0u;
            pendingBuffers_.store(kAllBuffers | templateMask, std::memory_order_relaxed);
#else
            pendingBuffers_.store(kAllBuffers, std::memory_order_relaxed);
#endif
        } else if (!bdUtilNodes::fixedCube::sameDrawVertices(geometry, geometry_)) {
            pendingBuffers_.fetch_or(kPositions, std::memory_order_relaxed);
        }
        geometry_ = geometry;
        geometryRevision_.store(geometry.revision, std::memory_order_release);
    }
    void cleanUp() override {}

    bool isIndexingDirty([[maybe_unused]] const MHWRender::MRenderItem& item) override {
#ifdef BD_CUBE_PROFILE
        cubeResearch::profiling::Scope scope(cubeResearch::profiling::Method::indexingDirty);
#endif
#ifdef BD_CUBE_UNIFIED_DRAW
        if (style_ && bdUtilNodes::unifiedCube::StyleState::isFill(
                geometryStyleRevision_.load(std::memory_order_acquire))) {
            const auto name = item.name();
            const auto mask = name == fillFaceName() ? kFillFaces : name == fillLineName() ? kFillLines :
                name == templateFillFaceName() ? kTemplateFillFaces : kTemplateFillLines;
            return (pendingBuffers_.load(std::memory_order_relaxed) & mask) != 0;
        }
        if (pendingBuffers_.load(std::memory_order_relaxed) & kTemplateLine) {
            if (item.name() == templateLineName()) return true;
        }
#endif
        const bool dirty = (pendingBuffers_.load(std::memory_order_relaxed) & kIndices) != 0;
#ifdef BD_CUBE_FRAME_TRACE
        trace_.count(dirty ? frameTrace::indexDirty : frameTrace::indexClean);
#endif
        return dirty;
    }

    bool isStreamDirty(const MHWRender::MVertexBufferDescriptor&) override {
#ifdef BD_CUBE_PROFILE
        cubeResearch::profiling::Scope scope(cubeResearch::profiling::Method::streamDirty);
#endif
        const bool dirty = (pendingBuffers_.load(std::memory_order_relaxed) & kPositions) != 0;
#ifdef BD_CUBE_FRAME_TRACE
        trace_.count(dirty ? frameTrace::streamDirty : frameTrace::streamClean);
#endif
        return dirty;
    }

    void updateRenderItems(
        const MDagPath& path, MHWRender::MRenderItemList& list
    ) override {
#ifdef BD_CUBE_PROFILE
        cubeResearch::profiling::Scope scope(cubeResearch::profiling::Method::updateRenderItems);
#endif
#ifdef BD_CUBE_UNIFIED_DRAW
        const auto styleRevision = style_ ? geometryStyleRevision_.load(std::memory_order_acquire) : 0;
        if (styleRevision) {
            if (bdUtilNodes::unifiedCube::StyleState::isFill(styleRevision)) {
                stopWatchingLineSelection();
                const bool removedLine = removeRenderItem(list, itemName());
                const bool removedHighlight = removeRenderItem(list, highlightItemName());
                const bool removedTemplate = !templateLinePublished_ || removeRenderItem(list, templateLineName());
                if (removedTemplate) templateLinePublished_ = false;
                if (removedLine && removedHighlight && removedTemplate) updateFillRenderItems(path, list, styleRevision);
                return;
            }
            const bool removedFaces = removeRenderItem(list, fillFaceName());
            const bool removedLines = removeRenderItem(list, fillLineName());
            if (!removedFaces || !removedLines) return;
            if (templateFillFacesPublished_ && !removeRenderItem(list, templateFillFaceName())) return;
            if (templateFillLinesPublished_ && !removeRenderItem(list, templateFillLineName())) return;
            templateFillFacesPublished_ = templateFillLinesPublished_ = false;
        }
#endif
        const auto status = MHWRender::MGeometryUtilities::displayStatus(path);
        const auto overrides = path.getDrawOverrideInfo();
        const bool templated = path.isTemplated() ||
            status == MHWRender::kTemplate || status == MHWRender::kActiveTemplate;
        const auto displayType = templated ? MDAGDrawOverrideInfo::kDisplayTypeTemplate
            : (overrides.fOverrideEnabled ? overrides.fDisplayType
                : MDAGDrawOverrideInfo::kDisplayTypeNormal);
        const bool fullyTransparent = drawSettings_.transparency == 1.0f;
        const bool selectable = displayType == MDAGDrawOverrideInfo::kDisplayTypeNormal && !fullyTransparent;
        const bool hideOnPlayback = overrides.fOverrideEnabled && !overrides.fPlaybackVisible;
        const bool visible = path.isVisible() && status != MHWRender::kInvisible &&
            status != MHWRender::kIntermediateObject &&
            (!overrides.fOverrideEnabled || overrides.fEnableVisible);
#ifdef BD_CUBE_FRAME_TRACE
        trace_.count(frameTrace::itemUpdates);
        trace_.count(visible ? frameTrace::visible : frameTrace::invisible);
        if (fullyTransparent) trace_.count(frameTrace::transparent);
        const int inputIndex = list.indexOf(itemName());
        trace_.input(inputIndex >= 0 ? list.itemAt(inputIndex) : nullptr);
#endif
        const auto bounds = bdUtilNodes::fixedCube::transformedBounds(geometry_, MMatrix::identity);
#ifdef BD_CUBE_UNIFIED_DRAW
        const bool drawTemplate = bdUtilNodes::fixedCube::drawIndexCount(geometry_, true) != 0;
        if (drawTemplate || templateLinePublished_) {
            templateLinePublished_ |= drawTemplate;
            const auto display = bdUtilNodes::filledCube::DisplayState{
                bdUtilNodes::cubeDisplay::wireColor(path, status, displayType, overrides, false),
                visible, false, hideOnPlayback};
            if (!updateTemplateItem(list, templateLineName(), drawTemplate, true, display,
                    bounds, kTemplateLine, drawSettings_.lineWidth)) return;
            templateLinePublished_ = drawTemplate;
            if (!bdUtilNodes::fixedCube::drawIndexCount(geometry_)) {
                if (!removeRenderItem(list, itemName()) || !removeRenderItem(list, highlightItemName())) return;
                stopWatchingLineSelection();
                pendingBuffers_.fetch_and(~kIndices, std::memory_order_relaxed);
                renderItemsRevision_.store(geometry_.revision, std::memory_order_release);
                renderStyleRevision_.store(styleRevision, std::memory_order_release);
                appliedDrawSettingsRevision_.store(drawSettingsRevision_, std::memory_order_release);
                return;
            }
        }
#endif
        auto* item = ensureItem(list, false);
#ifdef BD_CUBE_FRAME_TRACE
        if (!item) trace_.output(nullptr);
#endif
        if (!item) return;
#ifdef BD_CUBE_UNIFIED_DRAW
        if (styleRevision && styleRevision != renderStyleRevision_.load(std::memory_order_relaxed))
            renderStyleRevision_.store(styleRevision, std::memory_order_release);
#endif
        if (item->isDrawLast() != drawSettings_.drawOnTop) item->setDrawLast(drawSettings_.drawOnTop);
        appliedDrawSettingsRevision_.store(drawSettingsRevision_, std::memory_order_release);
        if (item->setBoundingBox(bounds)) {
            renderItemsRevision_.store(geometry_.revision, std::memory_order_release);
        }
        item->setSelectionMask(selectable
            ? MSelectionMask(MSelectionMask::kSelectLocators) : MSelectionMask());
        item->setHideOnPlayback(hideOnPlayback);
        const int highlightIndex = list.indexOf(highlightItemName());
        auto* highlight = highlightIndex >= 0 ? list.itemAt(highlightIndex) : nullptr;
        if (!visible || fullyTransparent) {
            watchPanelChanges(path, false);
            item->enable(false);
            if (highlight) highlight->enable(false);
#ifdef BD_CUBE_FRAME_TRACE
            trace_.output(item);
#endif
            return;
        }
        const bool selected = selectable && bdUtilNodes::cubeDisplay::selected(status);
        auto dormant = bdUtilNodes::cubeDisplay::wireColor(path, status, displayType, overrides, false);
        auto active = selected
            ? bdUtilNodes::cubeDisplay::wireColor(path, status, displayType, overrides, true) : dormant;
        const bool usesSelectionColor = active != dormant;
        const bool translucent = drawSettings_.transparency > 0.0f;
        if (translucent) {
            dormant = bdUtilNodes::cubeDisplay::withTransparency(dormant, drawSettings_.transparency);
            active = bdUtilNodes::cubeDisplay::withTransparency(active, drawSettings_.transparency);
        }
        watchPanelChanges(path, usesSelectionColor);
        const auto mode = panelMode.load(std::memory_order_relaxed);
        appliedMode_.store(mode, std::memory_order_relaxed);
        // 混在パネルの半透明線は1項目の色を切り替え、強調色を二重に合成しない。
        if ((mode == HighlightMode::allOn || (mode == HighlightMode::mixed && translucent)) && usesSelectionColor) {
            setItemColor(item, active, dormant, true);
        } else {
            setItemColor(item, dormant, mode == HighlightMode::allOff ? active : dormant, false);
        }
        if (mode == HighlightMode::mixed && usesSelectionColor && !translucent) {
            if (!highlight) highlight = ensureItem(list, true);
            if (highlight) {
                if (highlight->isDrawLast() != drawSettings_.drawOnTop) highlight->setDrawLast(drawSettings_.drawOnTop);
                highlight->setBoundingBox(bounds);
                highlight->setHideOnPlayback(hideOnPlayback);
                setItemColor(highlight, active, active, false);
            }
        } else if (highlight) {
            highlight->enable(false);
        }
#ifdef BD_CUBE_FRAME_TRACE
        trace_.output(item);
#endif
        // 親階層の最終行列はMayaが適用し、ローカル頂点を変換しない。
    }

private:
#ifdef BD_CUBE_UNIFIED_DRAW
    bool needsGeometryStyleUpdate() const {
        // 世代 0 は描画方式を切り替えたことのない Line。
        const auto styleRevision = style_ ? style_->revision() : 0;
        return styleRevision && styleRevision != geometryStyleRevision_.load(std::memory_order_acquire);
    }

    bool needsRenderStyleUpdate(const MDagPath& path) const {
        const auto styleRevision = style_ ? style_->revision() : 0;
        return styleRevision && (styleRevision != renderStyleRevision_.load(std::memory_order_acquire) ||
            (bdUtilNodes::unifiedCube::StyleState::isFill(styleRevision) &&
             fillDisplayStatus_.load(std::memory_order_relaxed) != MHWRender::MGeometryUtilities::displayStatus(path)));
    }

    void updateFillGeometry(std::uint64_t styleRevision) {
        const bool changedMode = styleRevision != geometryStyleRevision_.load(std::memory_order_relaxed);
        if (changedMode || node_->geometryRevision() != geometryRevision_.load(std::memory_order_relaxed)) {
            bdUtilNodes::filledCube::ShapeSample next;
            if (!style_->readFillGeometry(next)) return;
            if (changedMode || next.geometry != fillSample_.geometry)
                pendingBuffers_.store(kAllFillBuffers, std::memory_order_relaxed);
            fillSample_ = std::move(next);
            geometryRevision_.store(fillSample_.revision, std::memory_order_release);
        }
        if (changedMode) geometryStyleRevision_.store(styleRevision, std::memory_order_release);
    }

    void stopWatchingLineSelection() {
        if (!watchingPanels_.exchange(false, std::memory_order_relaxed)) return;
        const std::lock_guard<std::mutex> lock(watchedMutex);
        watchedCubes.erase(this);
        panelVisibility.setInUse(!watchedCubes.empty());
    }

    static bool removeRenderItem(MHWRender::MRenderItemList& list, const MString& name) {
        const int index = list.indexOf(name);
        if (index < 0 || list.removeAt(index)) return true;
        if (auto* item = list.itemAt(index)) {
            item->enable(false);
            item->setSelectionMask(MSelectionMask());
        }
        return false;
    }

    bool updateTemplateItem(MHWRender::MRenderItemList& list, const MString& name, bool draw, bool lines,
        const bdUtilNodes::filledCube::DisplayState& display, const MBoundingBox& bounds, unsigned int bit,
        float width = 1.0f) {
        using namespace MHWRender;
        if (!draw) {
            if (!removeRenderItem(list, name)) return false;
            pendingBuffers_.fetch_and(~bit, std::memory_order_relaxed);
            return true;
        }
        const int index = list.indexOf(name);
        auto* item = index >= 0 ? list.itemAt(index) : nullptr;
        if (!item) {
            item = MRenderItem::Create(name, MRenderItem::NonMaterialSceneItem,
                lines ? MGeometry::kLines : MGeometry::kTriangles);
            if (!item) return false;
            bdUtilNodes::filledCube::configureItem(*item, lines);
            if (lines) item->setDrawMode(MGeometry::kAll);
            if (!list.append(item)) {
                MRenderItem::Destroy(item);
                return false;
            }
            pendingBuffers_.fetch_or(kPositions | bit, std::memory_order_relaxed);
        }
        item->setBoundingBox(bounds);
        if (item->isDrawLast() != drawSettings_.drawOnTop) item->setDrawLast(drawSettings_.drawOnTop);
        item->setSelectionMask(MSelectionMask());
        item->setHideOnPlayback(display.hideOnPlayback);
        const bool show = display.visible && drawSettings_.transparency < 1.0f;
        bool ready = true;
        if (show) {
            const auto color = bdUtilNodes::cubeDisplay::withTransparency(
                bdUtilNodes::controllerTemplate::displayColor(display.color), drawSettings_.transparency);
            if (bit == kTemplateLine) {
                setItemColor(item, color, color, false);
                ready = item->isEnabled();
            } else {
                ready = bdUtilNodes::filledCube::setItemShader(*item, color, lines, false, &color, width);
            }
        }
        item->enable(show && ready);
        return ready;
    }

    MHWRender::MRenderItem* ensureFillItem(MHWRender::MRenderItemList& list, bool lines) {
        using namespace MHWRender;
        const auto& name = lines ? fillLineName() : fillFaceName();
        const int index = list.indexOf(name);
        if (index >= 0) return list.itemAt(index);
        auto* item = MRenderItem::Create(name, MRenderItem::NonMaterialSceneItem,
            lines ? MGeometry::kLines : MGeometry::kTriangles);
        if (!item) return nullptr;
        bdUtilNodes::filledCube::configureItem(*item, lines);
        if (lines) item->setDrawMode(MGeometry::kAll);
        if (!list.append(item)) {
            MRenderItem::Destroy(item);
            return nullptr;
        }
        pendingBuffers_.fetch_or(kPositions | (lines ? kFillLines : kFillFaces), std::memory_order_relaxed);
        return item;
    }

    void updateFillRenderItems(const MDagPath& path, MHWRender::MRenderItemList& list, std::uint64_t styleRevision) {
        namespace filled = bdUtilNodes::filledCube;
        const auto visible = filled::displayState(path, true);
        const bool fullyTransparent = drawSettings_.transparency == 1.0f;
        const bool selectable = visible.selectable && !fullyTransparent;
        const auto color = bdUtilNodes::cubeDisplay::withTransparency(visible.color, drawSettings_.transparency);
        const auto dormant = selectable ? bdUtilNodes::cubeDisplay::withTransparency(
            filled::displayState(path, false).color, drawSettings_.transparency) : color;
        const auto* geometry = fillSample_.geometry.get();
        const auto bounds = geometry ? geometry->box : bdUtilNodes::fixedCube::bounds();
        const bool drawFaces = !geometry || !geometry->triangles.empty();
        const bool drawLines = geometry && !geometry->lines.empty();
        const bool drawTemplateFaces = geometry && !geometry->templateTriangles.empty();
        const bool drawTemplateLines = geometry && !geometry->templateLines.empty();
        const auto update = [&](bool lines, bool draw) {
            if (!draw) return removeRenderItem(list, lines ? fillLineName() : fillFaceName());
            auto* item = ensureFillItem(list, lines);
            if (!item) return false;
            const auto boundsStatus = item->setBoundingBox(bounds);
            if (item->isDrawLast() != drawSettings_.drawOnTop) item->setDrawLast(drawSettings_.drawOnTop);
            item->setSelectionMask(selectable ? MSelectionMask(MSelectionMask::kSelectLocators) : MSelectionMask());
            item->setHideOnPlayback(visible.hideOnPlayback);
            const bool show = visible.visible && !fullyTransparent;
            const bool shaderReady = !show || filled::setItemShader(*item, color, lines, false, &dormant);
            item->enable(show && shaderReady);
            return boundsStatus && shaderReady;
        };
        const bool facesReady = update(false, drawFaces);
        const bool linesReady = update(true, drawLines);
        bool templateReady = true;
        if (drawTemplateFaces || templateFillFacesPublished_) {
            templateFillFacesPublished_ |= drawTemplateFaces;
            templateReady = updateTemplateItem(list, templateFillFaceName(), drawTemplateFaces, false,
                visible, bounds, kTemplateFillFaces);
            if (templateReady) templateFillFacesPublished_ = drawTemplateFaces;
        }
        if (templateReady && (drawTemplateLines || templateFillLinesPublished_)) {
            templateFillLinesPublished_ |= drawTemplateLines;
            templateReady = updateTemplateItem(list, templateFillLineName(), drawTemplateLines, true,
                visible, bounds, kTemplateFillLines);
            if (templateReady) templateFillLinesPublished_ = drawTemplateLines;
        }
        const auto mask = (drawFaces || drawLines || drawTemplateFaces || drawTemplateLines ? kPositions : 0u) |
            (drawFaces ? kFillFaces : 0u) | (drawLines ? kFillLines : 0u) |
            (drawTemplateFaces ? kTemplateFillFaces : 0u) | (drawTemplateLines ? kTemplateFillLines : 0u);
        pendingBuffers_.fetch_and(mask, std::memory_order_relaxed);
        renderItemsRevision_.store(facesReady && linesReady && templateReady ? fillSample_.revision : 0,
            std::memory_order_release);
        if (facesReady && linesReady && templateReady && styleRevision != renderStyleRevision_.load(std::memory_order_relaxed))
            renderStyleRevision_.store(styleRevision, std::memory_order_release);
        appliedDrawSettingsRevision_.store(drawSettingsRevision_, std::memory_order_release);
        fillDisplayStatus_.store(MHWRender::MGeometryUtilities::displayStatus(path), std::memory_order_relaxed);
    }

    void populateFillGeometry(const MHWRender::MGeometryRequirements& requirements,
        const MHWRender::MRenderItemList& items, MHWRender::MGeometry& data) {
        using namespace MHWRender;
        namespace filled = bdUtilNodes::filledCube;
        namespace fixed = bdUtilNodes::fixedCube;
        const auto* geometry = fillSample_.geometry.get();
        const auto vertexCount = geometry ? static_cast<unsigned int>(geometry->vertices.size()) : fixed::bodyVertexCount;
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
            if (geometry) {
                for (unsigned int v = 0; v < vertexCount; ++v) {
                    const auto& point = geometry->vertices[v];
                    for (unsigned int axis = 0; axis < 3; ++axis)
                        points[3 * v + axis] = static_cast<float>(point[axis]);
                }
            } else {
                std::memcpy(points, fixed::vertices, sizeof(fixed::vertices));
            }
            buffer->commit(points);
            pendingBuffers_.fetch_and(~kPositions, std::memory_order_relaxed);
        }
        for (int i = 0; i < items.length(); ++i) {
            const auto* item = items.itemAt(i);
            if (!item) continue;
            const auto name = item->name();
            const auto mask = name == fillFaceName() ? kFillFaces : name == fillLineName() ? kFillLines :
                name == templateFillFaceName() ? kTemplateFillFaces : name == templateFillLineName() ? kTemplateFillLines : 0u;
            if (!mask) continue;
            const auto* source = filled::triangles;
            auto count = static_cast<unsigned int>(std::size(filled::triangles));
            if (geometry) {
                const auto& indices = mask == kFillFaces ? geometry->triangles : mask == kFillLines ? geometry->lines :
                    mask == kTemplateFillFaces ? geometry->templateTriangles : geometry->templateLines;
                source = indices.data();
                count = static_cast<unsigned int>(indices.size());
            }
            if (!count) continue;
            auto* buffer = data.createIndexBuffer(MGeometry::kUnsignedInt32);
            auto* values = buffer ? buffer->acquire(count, true) : nullptr;
            if (!values) return;
            std::memcpy(values, source, count * sizeof(unsigned int));
            buffer->commit(values);
            if (!item->associateWithIndexBuffer(buffer)) return;
            pendingBuffers_.fetch_and(~mask, std::memory_order_relaxed);
        }
    }
#endif

    void watchPanelChanges(const MDagPath& path, bool selected) {
        const bool watching = watchingPanels_.load(std::memory_order_relaxed);
        if (watching == selected) return;
        // 1 個の override を複数の DAG パスが共有する場合、別パスの選択を維持する。
        if (!selected && path.isInstanced()) return;
        if (selected && panelQueryPending) {
            // 選択 Cube がない間の UI 変更を、最初の選択項目の作成時に一度だけ反映する。
            panelQueryPending = false;
            panelMode.store(queryModelEditors(), std::memory_order_relaxed);
        }
        const std::lock_guard<std::mutex> lock(watchedMutex);
        if (selected) watchedCubes.emplace(this, path.node());
        else watchedCubes.erase(this);
        panelVisibility.setInUse(!watchedCubes.empty());
        watchingPanels_.store(selected, std::memory_order_relaxed);
    }

    MHWRender::MRenderItem* ensureItem(MHWRender::MRenderItemList& list, bool highlight) {
        using namespace MHWRender;
        const auto& name = highlight ? highlightItemName() : itemName();
        const int index = list.indexOf(name);
        if (index >= 0) return list.itemAt(index);
        auto primitive = MGeometry::kLines;
#ifdef BD_FILLED_CUBE_L_REFERENCE
        if (bdUtilNodes::lineReference::mode() != bdUtilNodes::lineReference::Mode::line)
            primitive = MGeometry::kTriangles;
#endif
        auto* item = MRenderItem::Create(name, MRenderItem::NonMaterialSceneItem, primitive);
        if (!item) return nullptr;
        // 同じ Cube を映す各パネルのハイライト設定は VP2 が描画時に反映する。
        item->setDrawMode(highlight ? static_cast<MGeometry::DrawMode>(MGeometry::kAll | MGeometry::kSelectionHighlighting)
            : MGeometry::kAll);
        item->setWantConsolidation(true);
        item->castsShadows(false);
        item->receivesShadows(false);
        item->setExcludedFromPostEffects(true);
        item->setExcludedFromDefaultMaterialOverride(true);
        item->setObjectTypeExclusionFlag(MFrameContext::kExcludePluginShapes);
        item->depthPriority(highlight ? MRenderItem::sActiveWireDepthPriority : MRenderItem::sDormantWireDepthPriority);
        if (highlight) item->setSelectionMask(MSelectionMask());
        if (!list.append(item)) {
            MRenderItem::Destroy(item);
            return nullptr;
        }
        pendingBuffers_.fetch_or(highlight ? kIndices : kAllBuffers, std::memory_order_relaxed);
        return item;
    }

    void setItemColor(MHWRender::MRenderItem* item, const MColor& color, const MColor& alternate, bool baseHighlighting) {
        auto shader = cubeShader(color, alternate, baseHighlighting, drawSettings_.lineWidth);
        if (!shader) {
            item->enable(false);
            return;
        }
        if (renderer_ != shader->renderer || manager_ != shader->manager || api_ != shader->api) {
            renderer_ = shader->renderer;
            manager_ = shader->manager;
            api_ = shader->api;
#ifdef BD_CUBE_UNIFIED_DRAW
            pendingBuffers_.fetch_or(kAllBuffers, std::memory_order_relaxed);
#else
            pendingBuffers_.store(kAllBuffers, std::memory_order_relaxed);
#endif
        }
        if (item->getCustomData().get() != shader->colors.get()) {
            if (!item->setShader(shader->shader)) {
                item->enable(false);
                return;
            }
            item->setCustomData(MSharedPtr<MUserData>(shader->colors));
        }
        item->enable(true);
    }

public:
    void populateGeometry(
        const MHWRender::MGeometryRequirements& requirements,
        const MHWRender::MRenderItemList& renderItems,
        MHWRender::MGeometry& data
    ) override {
#ifdef BD_CUBE_PROFILE
        cubeResearch::profiling::Scope scope(cubeResearch::profiling::Method::populateGeometry);
#endif
#ifdef BD_CUBE_FRAME_TRACE
        trace_.count(frameTrace::populate);
#endif
#ifdef BD_CUBE_UNIFIED_DRAW
        if (style_ && bdUtilNodes::unifiedCube::StyleState::isFill(
                geometryStyleRevision_.load(std::memory_order_acquire))) {
            populateFillGeometry(requirements, renderItems, data);
            return;
        }
#endif
        // Maya が要求した位置ストリームと描画項目だけを、この更新用のバッファに書く。
        unsigned int uploaded = 0;
        unsigned int failed = 0;
        const auto& descriptors = requirements.vertexRequirements();
        for (int i = 0; i < descriptors.length(); ++i) {
            MHWRender::MVertexBufferDescriptor descriptor;
            if (!descriptors.getDescriptor(i, descriptor)) {
                failed |= kPositions;
                break;
            }
            if (descriptor.semantic() != MHWRender::MGeometry::kPosition) continue;
            if (descriptor.dataType() != MHWRender::MGeometry::kFloat || descriptor.dimension() != 3) {
                failed |= kPositions;
                break;
            }
            auto* buffer = data.createVertexBuffer(descriptor);
            auto vertexCount = bdUtilNodes::fixedCube::drawVertexCount(geometry_);
#ifdef BD_FILLED_CUBE_L_REFERENCE
            const bool bodyOnly = bdUtilNodes::lineReference::needsBodyVertices(geometry_);
            if (bodyOnly) vertexCount = bdUtilNodes::fixedCube::bodyVertexCount;
#endif
            auto* values = buffer ? buffer->acquire(vertexCount, true) : nullptr;
            if (!values) {
                failed |= kPositions;
                break;
            }
#ifdef BD_FILLED_CUBE_L_REFERENCE
            if (bodyOnly) std::memcpy(values, geometry_.vertices, sizeof(geometry_.vertices));
            else
#endif
                bdUtilNodes::fixedCube::writeDrawVertices(geometry_, values);
            {
#ifdef BD_CUBE_PROFILE
                cubeResearch::profiling::Scope commitScope(cubeResearch::profiling::Method::geometryVertexCommit);
#endif
                buffer->commit(values);
            }
#ifdef BD_CUBE_FRAME_TRACE
            trace_.count(frameTrace::vertexCommitted);
#endif
            uploaded |= kPositions;
        }
        MHWRender::MIndexBuffer* buffer = nullptr;
#ifdef BD_CUBE_UNIFIED_DRAW
        const auto templateCount = bdUtilNodes::fixedCube::drawIndexCount(geometry_, true);
        if (templateCount) {
            const int index = renderItems.indexOf(templateLineName());
            if (const auto* item = index >= 0 ? renderItems.itemAt(index) : nullptr) {
                auto* indices = data.createIndexBuffer(MHWRender::MGeometry::kUnsignedInt32);
                auto* values = indices ? indices->acquire(templateCount, true) : nullptr;
                if (values) {
                    bdUtilNodes::fixedCube::writeDrawIndices(geometry_, values, true);
                    indices->commit(values);
                    if (item->associateWithIndexBuffer(indices)) uploaded |= kTemplateLine;
                    else failed |= kTemplateLine;
                } else {
                    failed |= kTemplateLine;
                }
            }
        }
#endif
        for (int i = 0; i < renderItems.length(); ++i) {
            const auto* item = renderItems.itemAt(i);
            if (!item || (item->name() != itemName() && item->name() != highlightItemName())) continue;
            if (!buffer) {
                buffer = data.createIndexBuffer(MHWRender::MGeometry::kUnsignedInt32);
#ifdef BD_FILLED_CUBE_L_REFERENCE
                const auto count = bdUtilNodes::lineReference::indexCount(geometry_);
#else
                const auto count = bdUtilNodes::fixedCube::drawIndexCount(geometry_);
#endif
                auto* values = buffer ? buffer->acquire(count, true) : nullptr;
                if (!values) {
                    failed |= kIndices;
                    break;
                }
#ifdef BD_FILLED_CUBE_L_REFERENCE
                bdUtilNodes::lineReference::writeIndices(geometry_, values);
#else
                bdUtilNodes::fixedCube::writeDrawIndices(geometry_, values);
#endif
#ifdef BD_CUBE_PROFILE
                cubeResearch::profiling::Scope commitScope(cubeResearch::profiling::Method::geometryIndexCommit);
#endif
                buffer->commit(values);
            }
            if (!item->associateWithIndexBuffer(buffer)) {
                failed |= kIndices;
                break;
            }
#ifdef BD_CUBE_FRAME_TRACE
            trace_.count(frameTrace::indexAssociated);
#endif
            uploaded |= kIndices;
        }
        // 頂点だけを要求される場合もある。要求された同種の転送がすべて成功した時だけ完了にする。
        const auto completed = uploaded & ~failed;
#ifdef BD_CUBE_FRAME_TRACE
        if (failed & kPositions) trace_.count(frameTrace::vertexFailure);
        if (failed & kIndices) trace_.count(frameTrace::indexFailure);
#endif
        if (failed) pendingBuffers_.fetch_or(failed, std::memory_order_relaxed);
        if (completed) pendingBuffers_.fetch_and(~completed, std::memory_order_relaxed);
    }

private:
    static constexpr unsigned int kPositions = 1;
    static constexpr unsigned int kIndices = 2;
    static constexpr unsigned int kAllBuffers = kPositions | kIndices;
    static const MString& itemName() {
        static const MString name("bdCubeGeometryWire");
        return name;
    }
    static const MString& highlightItemName() {
        static const MString name("bdCubeGeometryHighlight");
        return name;
    }

    BdShpLCubeNode* node_;
#ifdef BD_CUBE_UNIFIED_DRAW
    static constexpr unsigned int kFillFaces = 4, kFillLines = 8, kTemplateLine = 16,
        kTemplateFillFaces = 32, kTemplateFillLines = 64;
    static constexpr unsigned int kAllFillBuffers = kPositions | kFillFaces | kFillLines |
        kTemplateFillFaces | kTemplateFillLines;
    static const MString& fillFaceName() {
        static const MString name("bdFilledCubeFaces");
        return name;
    }
    static const MString& fillLineName() {
        static const MString name("bdFilledCubeEdges");
        return name;
    }
    static const MString& templateLineName() {
        static const MString name("bdCubeTemplateWire");
        return name;
    }
    static const MString& templateFillLineName() {
        static const MString name("bdFilledCubeTemplateEdges");
        return name;
    }
    static const MString& templateFillFaceName() {
        static const MString name("bdFilledCubeTemplateFaces");
        return name;
    }

    const bdUtilNodes::unifiedCube::StyleState* style_;
    bool templateLinePublished_ = false;
    bool templateFillLinesPublished_ = false;
    bool templateFillFacesPublished_ = false;
    bdUtilNodes::filledCube::ShapeSample fillSample_;
    std::atomic<std::uint64_t> geometryStyleRevision_{0};
    std::atomic<std::uint64_t> renderStyleRevision_{0};
    std::atomic<MHWRender::DisplayStatus> fillDisplayStatus_{MHWRender::kNoStatus};
#endif
    std::atomic<bool> watchingPanels_{false};
    std::atomic<HighlightMode> appliedMode_{HighlightMode::mixed};
    BdShpLCubeNode::Geometry geometry_;
    std::atomic<std::uint64_t> geometryRevision_{0};
    std::atomic<std::uint64_t> renderItemsRevision_{0};
    bdUtilNodes::fixedCube::DrawSettings drawSettings_;
    std::uint64_t drawSettingsRevision_ = 0;
    std::atomic<std::uint64_t> appliedDrawSettingsRevision_{0};
    MHWRender::MRenderer* renderer_ = nullptr;
    const MHWRender::MShaderManager* manager_ = nullptr;
    MHWRender::DrawAPI api_ = MHWRender::kNone;
    std::atomic<unsigned int> pendingBuffers_{kAllBuffers};
    std::atomic<bool> deferGeometryUploads_{false};
#ifdef BD_CUBE_FRAME_TRACE
    frameTrace::Record trace_;
#endif
};

}  // namespace

void BdShpLCubeNode::startDisplayStateMonitoring() {
    if (editorCallback || MGlobal::mayaState() != MGlobal::kInteractive) return;
    MStatus status;
    editorCallback = MEventMessage::addEventCallback("modelEditorChanged", modelEditorsChanged, nullptr, &status);
    if (status) {
        panelVisibility.start(refreshModelEditors, publishPanelMode);
        panelQueryPending = true;
    } else {
        editorCallback = 0;
    }
}

MHWRender::MPxGeometryOverride* BdShpLCubeNode::createGeometryOverride(const MObject& node) {
    return new CubeGeometryOverride(node);
}

void BdShpLCubeNode::cleanupDrawResources() {
    if (editorCallback) MMessage::removeCallback(editorCallback);
    panelVisibility.stop();
    editorCallback = 0;
    panelQueryPending = false;
    panelMode.store(HighlightMode::mixed, std::memory_order_relaxed);
    delete shaderCache;
    shaderCache = nullptr;
}
