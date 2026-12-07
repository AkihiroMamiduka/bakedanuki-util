#pragma once

#include <maya/MString.h>

#include "ControllerDrawAttributes.h"

#include <atomic>
#include <cstdint>
#include <limits>
#include <optional>
#include <utility>

#include <maya/MAnimControl.h>
#include <maya/MDGContext.h>
#include <maya/MEvaluationNode.h>
#include <maya/MTime.h>

namespace bdUtilNodes::colorCube::detail {

using DrawAttributes = controllerDraw::DrawAttributes;

struct DrawSample {
    fixedCube::DrawSettings values;
    std::uint64_t stamp = 0;
    std::optional<MTime> time;
};

class DrawState {
public:
    bool hasConnections() const {
        return connectedInputs(stamp_.load(std::memory_order_acquire)) != 0;
    }

    bool needsUpdate(std::uint64_t appliedStamp) const {
        const auto stamp = stamp_.load(std::memory_order_acquire);
        return stamp != appliedStamp || connectedInputs(stamp) != 0;
    }

    bool read(const MObject& node, const DrawAttributes& attributes, DrawSample& sample) const {
        const auto stamp = stamp_.load(std::memory_order_acquire);
        const auto connected = connectedInputs(stamp);
        const auto inputs = stamp != sample.stamp ? DrawAttributes::all : connected;
        if (!inputs || reading_ == this) return false;

        const bool cacheable = !connected || MDGContext::current().isNormal();
        const auto time = connected && cacheable ? std::optional<MTime>(MAnimControl::currentTime()) : std::nullopt;
        if (stamp == sample.stamp && time && sample.time == time) return false;

        auto values = sample.values;
        {
            const ReadScope scope(this);
            if (!attributes.read(node, inputs, values)) return false;
        }
        const bool current = cacheable && stamp_.load(std::memory_order_acquire) == stamp &&
            (!time || MAnimControl::currentTime() == *time);
        sample = {values, current ? stamp : invalidStamp, time};
        return true;
    }

    bool setInternalValue(unsigned int input) {
        // 接続値の同期取得で呼ばれたときは、新たな描画更新を要求しない。
        if (!input || reading_ == this) return false;
        invalidate();
        return true;
    }

    bool setConnection(unsigned int input, bool connected) {
        if (!input) return false;
        auto stamp = stamp_.load(std::memory_order_relaxed);
        while (true) {
            const auto updated = connected ? stamp | input : stamp & ~std::uint64_t{input};
            if (stamp_.compare_exchange_weak(stamp, updated + revisionStep,
                    std::memory_order_release, std::memory_order_relaxed)) return true;
        }
    }

    void setDependentsDirty(unsigned int input) {
        if (input & connectedInputs(stamp_.load(std::memory_order_relaxed))) invalidate();
    }

    void postEvaluation(const MDGContext& context, const MEvaluationNode& evaluation,
        MPxNode::PostEvaluationType type, const DrawAttributes& attributes) {
        const auto connected = connectedInputs(stamp_.load(std::memory_order_acquire));
        if (!connected || !context.isNormal()) return;
        if (type == MPxNode::kLeaveDirty) {
            invalidate();
            return;
        }
        for (const auto& attribute : {attributes.drawOnTop, attributes.transparency, attributes.drawWidth}) {
            if (!(connected & attributes.input(attribute))) continue;
            MStatus status;
            if (evaluation.dirtyPlugExists(attribute, &status) || !status) {
                invalidate();
                return;
            }
        }
    }

    void configCache(const DrawAttributes& attributes, MCacheSchema& schema) const {
        const auto connected = connectedInputs(stamp_.load(std::memory_order_acquire));
        if (connected) attributes.configCache(connected, schema, "Could not cache ColorCube draw input");
    }

    void invalidate() { stamp_.fetch_add(revisionStep, std::memory_order_release); }

private:
    class ReadScope {
    public:
        explicit ReadScope(const DrawState* owner) : previous_(std::exchange(reading_, owner)) {}
        ~ReadScope() { reading_ = previous_; }

    private:
        const DrawState* previous_;
    };

    static unsigned int connectedInputs(std::uint64_t stamp) {
        return static_cast<unsigned int>(stamp & DrawAttributes::all);
    }

    static constexpr std::uint64_t revisionStep = std::uint64_t{DrawAttributes::all} + 1;
    static constexpr std::uint64_t invalidStamp = (std::numeric_limits<std::uint64_t>::max)();
    inline static thread_local const DrawState* reading_ = nullptr;

    // 接続ビットと更新番号を一度に取得し、既定値の描画でプラグを評価しない。
    std::atomic<std::uint64_t> stamp_{0};
};

}
