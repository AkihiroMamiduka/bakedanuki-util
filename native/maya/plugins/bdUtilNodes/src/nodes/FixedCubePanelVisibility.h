#pragma once

#include <atomic>
#include <thread>
#include <utility>
#include <vector>

#include <maya/M3dView.h>
#include <maya/MEventMessage.h>
#include <maya/MGlobal.h>
#include <maya/MStringArray.h>
#include <maya/MUiMessage.h>

namespace bdUtilNodes::cubeDisplay {

enum class HighlightMode { mixed, allOn, allOff };

// modelEditorChanged が通知しないウィンドウの表示変更を補う。ビューは保持せず毎回名前で解決する。
class FixedCubePanelVisibility {
public:
    struct Editor {
        MString name;
        bool visible;
        bool highlighting;
    };

    void start(MMessage::MBasicFunction refresh, void (*publishMode)(HighlightMode)) {
        refresh_ = refresh;
        publishMode_ = publishMode;
        uiThread_ = std::this_thread::get_id();
    }

    HighlightMode setEditors(std::vector<Editor> editors) {
        editors_ = std::move(editors);
        const auto visibleMode = classify(editors_, true);
        if (!refresh_ || editors_.empty() || classify(editors_, false) != HighlightMode::mixed) {
            removePanelCallbacks();
            return visibleMode;
        }
        MStringArray panels;
        if (!MGlobal::executeCommand("getPanel -type modelPanel", panels)) return visibleMode;
        bool samePanels = panels.length() == callbacks_.size();
        for (unsigned int i = 0; samePanels && i < panels.length(); ++i) {
            samePanels = callbacks_[i].first == panels[i] && callbacks_[i].second != 0;
        }
        if (samePanels) return visibleMode;
        removePanelCallbacks();
        for (unsigned int i = 0; i < panels.length(); ++i) {
            MStatus status;
            const auto id = MUiMessage::add3dViewPostRenderMsgCallback(panels[i], afterRender, this, &status);
            callbacks_.emplace_back(panels[i], status ? id : 0);
        }
        return visibleMode;
    }

    void setInUse(bool inUse) { inUse_.store(inUse, std::memory_order_relaxed); }

    // 新しい standalone modelEditor など、一覧を更新する前に描画された場合にも1回だけ確認する。
    void unexpectedViewport(const MString& destination) {
        if (std::this_thread::get_id() != uiThread_ || checkedMismatch_ || !refresh_) return;
        for (const auto& callback : callbacks_) {
            if (callback.second && callback.first == destination) return;
        }
        checkedMismatch_ = true;
        scheduleRefresh();
    }

    void editorChanged() { checkedMismatch_ = false; }

    void stop() {
        if (idle_) MMessage::removeCallback(idle_);
        idle_ = 0;
        removePanelCallbacks();
        editors_.clear();
        refresh_ = nullptr;
        publishMode_ = nullptr;
        checkedMismatch_ = false;
        setInUse(false);
    }

private:
    static HighlightMode classify(const std::vector<Editor>& editors, bool visibleOnly) {
        bool hasOn = false;
        bool hasOff = false;
        for (const auto& editor : editors) {
            if (visibleOnly && !editor.visible) continue;
            if (editor.highlighting) hasOn = true;
            else hasOff = true;
        }
        if (hasOn != hasOff) return hasOn ? HighlightMode::allOn : HighlightMode::allOff;
        return HighlightMode::mixed;
    }

    static void afterRender(const MString&, void* data) {
        auto& self = *static_cast<FixedCubePanelVisibility*>(data);
        if (std::this_thread::get_id() != self.uiThread_ || !self.inUse_.load(std::memory_order_relaxed)) return;
        // 全エディタの設定が同じ場合、このコールバック自体を登録しない。
        bool changed = false;
        for (auto& editor : self.editors_) {
            M3dView view;
            MStatus status;
            const bool exists = M3dView::getM3dViewFromModelEditor(editor.name, view);
            const bool visible = exists && (view.isVisible(&status) || !status);
            if (visible != editor.visible) {
                editor.visible = visible;
                changed = true;
            }
            if (!exists) self.scheduleRefresh();
        }
        if (changed) {
            // 描画中の項目には触れず、選択中の Cube の更新だけを次回の refresh に予約する。
            self.publishMode_(classify(self.editors_, true));
        }
    }

    void scheduleRefresh() {
        if (idle_) return;
        MStatus status;
        idle_ = MEventMessage::addEventCallback("idle", onIdle, this, &status);
        if (!status) idle_ = 0;
    }

    static void onIdle(void* data) {
        auto& self = *static_cast<FixedCubePanelVisibility*>(data);
        MMessage::removeCallback(self.idle_);
        self.idle_ = 0;
        self.refresh_(nullptr);
    }

    void removePanelCallbacks() {
        for (const auto& callback : callbacks_) {
            if (callback.second) MMessage::removeCallback(callback.second);
        }
        callbacks_.clear();
    }

    std::vector<Editor> editors_;
    std::vector<std::pair<MString, MCallbackId>> callbacks_;
    MMessage::MBasicFunction refresh_ = nullptr;
    void (*publishMode_)(HighlightMode) = nullptr;
    MCallbackId idle_ = 0;
    std::thread::id uiThread_;
    std::atomic<bool> inUse_{false};
    bool checkedMismatch_ = false;
};

}  // namespace bdUtilNodes::cubeDisplay
