#pragma once

#include <array>
#include <atomic>
#include <mutex>
#include <sstream>
#include <unordered_set>

#include <maya/MArgDatabase.h>
#include <maya/MHWGeometry.h>
#include <maya/MObjectHandle.h>
#include <maya/MPxCommand.h>
#include <maya/MSyntax.h>
#ifdef BD_CUBE_FRAME_DRAW_TRACE
#include "CubeFrameDrawTrace.h"
#endif
#ifdef BD_CUBE_FRAME_PROGRESS
#include "CubeFrameProgress.h"
#endif

namespace cubeResearch::frameTrace {

enum Metric {
    reqGeometryNo, reqGeometryYes, reqItemsNo, reqItemsYes, updateDG,
    indexClean, indexDirty, streamClean, streamDirty,
    itemUpdates, visible, invisible, transparent, inputAbsent, inputEnabled,
    inputDisabled, outputAbsent, outputEnabled, outputDisabled, outputHasShader,
    populate, vertexCommitted, indexAssociated, vertexFailure, indexFailure,
    metricCount
};
inline constexpr const char* names[] = {
    "reqGeometryNo", "reqGeometryYes", "reqItemsNo", "reqItemsYes", "updateDG",
    "indexClean", "indexDirty", "streamClean", "streamDirty",
    "itemUpdates", "visible", "invisible", "transparent", "inputAbsent", "inputEnabled",
    "inputDisabled", "outputAbsent", "outputEnabled", "outputDisabled", "outputHasShader",
    "populate", "vertexCommitted", "indexAssociated", "vertexFailure", "indexFailure"
};
static_assert(sizeof(names) / sizeof(names[0]) == metricCount);

class Record;
inline std::atomic<bool> recording{false};
inline std::atomic<unsigned int> nextOverrideId{1};
inline std::mutex registryMutex;
inline std::unordered_set<Record*> registry;

// 描画中は各 override の atomic にだけ書き、DAG の照会・ファイル出力・ロックを避ける。
class Record final {
public:
    Record(const MObject& shape, const std::atomic<unsigned int>& pending)
        : shapeHash_(MObjectHandle(shape).hashCode()), pending_(pending),
          overrideId_(nextOverrideId.fetch_add(1, std::memory_order_relaxed)) {
        clear();
        pendingBefore_ = -1;
        std::lock_guard<std::mutex> lock(registryMutex);
        registry.insert(this);
    }
    ~Record() {
        std::lock_guard<std::mutex> lock(registryMutex);
        registry.erase(this);
    }
    void count(Metric metric) const {
#ifdef BD_CUBE_FRAME_PROGRESS
        std::shared_lock<std::shared_mutex> lock(frameProgress::gate);
#endif
        if (recording.load(std::memory_order_relaxed)) {
            counts_[metric].fetch_add(1, std::memory_order_relaxed);
#ifdef BD_CUBE_FRAME_PROGRESS
            switch (metric) {
            case updateDG: frameProgress::file.add(0); break;
            case itemUpdates: frameProgress::file.add(1); break;
            case outputEnabled: frameProgress::file.add(2); break;
            case outputDisabled: frameProgress::file.add(3); break;
            case outputAbsent: frameProgress::file.add(4); break;
            case populate: frameProgress::file.add(5); break;
            default: break;
            }
#endif
        }
    }
    void input(const MHWRender::MRenderItem* item) const {
        if (!recording.load(std::memory_order_relaxed)) return;
        count(item ? (item->isEnabled() ? inputEnabled : inputDisabled) : inputAbsent);
        if (item) inputId_.store(item->InternalObjectId(), std::memory_order_relaxed);
    }
    void output(const MHWRender::MRenderItem* item) const {
        if (!recording.load(std::memory_order_relaxed)) return;
        count(item ? (item->isEnabled() ? outputEnabled : outputDisabled) : outputAbsent);
        if (!item) return;
        outputId_.store(item->InternalObjectId(), std::memory_order_relaxed);
        // const overload は Maya 所有のシェーダーを借りる。
        if (item->getShader()) count(outputHasShader);
    }
    void clear() {
        for (auto& count : counts_) count.store(0, std::memory_order_relaxed);
        inputId_.store(0, std::memory_order_relaxed);
        outputId_.store(0, std::memory_order_relaxed);
        pendingBefore_ = static_cast<int>(pending_.load(std::memory_order_relaxed));
    }
    void write(std::ostream& result) const {
        result << '[' << shapeHash_;
        for (const auto& count : counts_) result << ',' << count.load(std::memory_order_relaxed);
        result << ',' << inputId_.load(std::memory_order_relaxed)
               << ',' << outputId_.load(std::memory_order_relaxed) << ',' << overrideId_
               << ',' << pendingBefore_ << ',' << pending_.load(std::memory_order_relaxed) << ']';
    }
private:
    unsigned int shapeHash_;
    const std::atomic<unsigned int>& pending_;
    unsigned int overrideId_;
    int pendingBefore_;
    mutable std::array<std::atomic<unsigned int>, metricCount> counts_;
    mutable std::atomic<MUint64> inputId_, outputId_;
};

class Command final : public MPxCommand {
public:
    static void* creator() { return new Command; }
    static MSyntax syntaxCreator() {
        MSyntax value;
        value.addFlag("-r", "-reset");
#ifdef BD_CUBE_FRAME_PROGRESS
        value.addFlag("-pf", "-progressFile", MSyntax::kString);
#endif
        return value;
    }
    MStatus doIt(const MArgList& arguments) override {
        MStatus status;
        MArgDatabase args(syntax(), arguments, &status);
        if (!status) return status;
        std::lock_guard<std::mutex> lock(registryMutex);
#ifdef BD_CUBE_FRAME_PROGRESS
        std::unique_lock<std::shared_mutex> progressLock(frameProgress::gate);
        const bool makeFile = args.isFlagSet("-pf");
        if (makeFile && !args.isFlagSet("-r")) return MS::kInvalidParameter;
#endif
        recording.store(false, std::memory_order_relaxed);
#ifdef BD_CUBE_FRAME_PROGRESS
        if (!frameProgress::file.close()) return MS::kFailure;
        if (makeFile) {
            MString path;
            status = args.getFlagArgument("-pf", 0, path);
            if (!status) return status;
            if (!frameProgress::file.open(path.asWChar())) return MS::kFailure;
        }
#endif
        if (args.isFlagSet("-r")) {
            for (auto* record : registry) record->clear();
#ifdef BD_CUBE_FRAME_DRAW_TRACE
            frameDrawTrace::begin();
#endif
            recording.store(true, std::memory_order_relaxed);
            return MS::kSuccess;
        }
        std::ostringstream result;
        result << "{\"columns\":[\"shapeHash\"";
        for (const char* name : names) result << ",\"" << name << '"';
        result << ",\"inputItemId\",\"outputItemId\",\"overrideId\",\"pendingBefore\",\"pendingAfter\"],\"rows\":[";
        bool first = true;
        for (const auto* record : registry) {
            if (!first) result << ',';
            record->write(result);
            first = false;
        }
        result << ']';
#ifdef BD_CUBE_FRAME_DRAW_TRACE
        frameDrawTrace::write(result);
#endif
        result << '}';
        setResult(MString(result.str().c_str()));
        return MS::kSuccess;
    }
};
}
