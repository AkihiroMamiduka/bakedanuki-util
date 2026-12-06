#pragma once

#include "bdUtilNodes/nodes/FixedCubeAttributeNames.h"

#include <atomic>
#include <cstdint>
#include <mutex>
#include <optional>

#include <maya/MAnimControl.h>
#include <maya/MDataBlock.h>
#include <maya/MDataHandle.h>
#include <maya/MDGContext.h>
#include <maya/MEvaluationNode.h>
#include <maya/MFnMatrixData.h>
#include <maya/MFnTypedAttribute.h>
#include <maya/MPxNode.h>

namespace bdUtilNodes::fixedCube {

inline bool readAffineMatrix(const MObject& object, MMatrix& matrix) {
    MStatus status;
    MFnMatrixData matrixData(object, &status);
    if (!status) return false;
    matrix = matrixData.matrix(&status);
    if (!status) return false;

    // 描画と境界の両方に同じローカルのアフィン変換を適用する。
    matrix[0][3] = matrix[1][3] = matrix[2][3] = 0.0;
    matrix[3][3] = 1.0;
    return true;
}

inline MStatus createDeformMatrixAttribute(MObject& matrixAttribute) {
    MStatus status;
    MFnMatrixData matrixData;
    const auto identity = matrixData.create(MMatrix::identity, &status);
    if (!status) return status;
    MFnTypedAttribute attribute;
    matrixAttribute = attribute.create("deformMatrix", attributeShortName("deformMatrix", "dm"),
        MFnData::kMatrix, identity, &status);
    if (!status) return status;
    status = attribute.setKeyable(false);
    if (!status) return status;
    status = attribute.setChannelBox(false);
    if (!status) return status;
    status = attribute.setInternal(true);
    if (!status) return status;
    status = attribute.setAffectsAppearance(true);
    if (!status) return status;
    status = attribute.setAffectsWorldSpace(true);
    if (!status) return status;
    return MS::kSuccess;
}

class EvaluationMatrixCache {
public:
    using Revision = std::atomic<std::uint64_t>;

    struct Value {
        MMatrix matrix;
        MTime time;
    };

    class ReadScope {
    public:
        ReadScope(EvaluationMatrixCache& cache, bool track, bool exclusive = false);
        ~ReadScope();
        ReadScope(const ReadScope&) = delete;
        ReadScope& operator=(const ReadScope&) = delete;

        bool active() const { return active_; }

    private:
        EvaluationMatrixCache& cache_;
        bool active_;
    };

    bool readActive() const;
    bool hasPending(std::uint64_t revision) const;
    void stage(MDataHandle data, std::uint64_t revision, const Revision& current);
    void discard(std::uint64_t revision);
    bool publishPending(std::uint64_t previous, const Revision& current);
    void publishDirect(const MMatrix& deformMatrix, const MTime& time, std::uint64_t revision, const Revision& current);
    std::optional<Value> lookup(std::uint64_t revision, const Revision& current) const;

private:
    std::atomic<unsigned> activeReads_{0};
    Revision pendingRevision_{0};
    Revision publishedRevision_{0};
    mutable std::mutex mutex_;
    Value pending_;
    Value published_;
};

inline EvaluationMatrixCache::ReadScope::ReadScope(
    EvaluationMatrixCache& cache, bool track, bool exclusive
) : cache_(cache), active_(track) {
    if (!active_) return;
    if (exclusive) {
        unsigned expected = 0;
        active_ = cache_.activeReads_.compare_exchange_strong(expected, 1, std::memory_order_acq_rel);
    } else {
        cache_.activeReads_.fetch_add(1, std::memory_order_acq_rel);
    }
}

inline EvaluationMatrixCache::ReadScope::~ReadScope() {
    if (active_) cache_.activeReads_.fetch_sub(1, std::memory_order_acq_rel);
}

inline bool EvaluationMatrixCache::readActive() const {
    return activeReads_.load(std::memory_order_acquire) != 0;
}

inline bool EvaluationMatrixCache::hasPending(std::uint64_t revision) const {
    return revision != 0 && pendingRevision_.load(std::memory_order_acquire) == revision;
}

inline void EvaluationMatrixCache::stage(
    MDataHandle data, std::uint64_t revision, const Revision& current
) {
    const auto time = MAnimControl::currentTime();
    MMatrix deformMatrix;
    if (!readAffineMatrix(data.data(), deformMatrix)) return;
    // 評価のコールバックでは、同じノードを参照する描画のロックを待たない。
    const std::unique_lock<std::mutex> lock(mutex_, std::try_to_lock);
    if (!lock || revision == 0 || current.load(std::memory_order_acquire) != revision || readActive()) return;
    pending_.matrix = deformMatrix;
    pending_.time = time;
    pendingRevision_.store(revision, std::memory_order_release);
}

inline void EvaluationMatrixCache::discard(std::uint64_t revision) {
    pendingRevision_.compare_exchange_strong(revision, 0, std::memory_order_acq_rel);
}

inline bool EvaluationMatrixCache::publishPending(std::uint64_t previous, const Revision& current) {
    const auto time = MAnimControl::currentTime();
    const std::unique_lock<std::mutex> lock(mutex_, std::try_to_lock);
    if (!lock) return false;
    const auto revision = previous + 1;
    if (!pendingRevision_.compare_exchange_strong(previous, 0, std::memory_order_acq_rel)) return false;
    if (revision == 0 || current.load(std::memory_order_acquire) != revision || time != pending_.time) return false;
    published_ = {pending_.matrix, time};
    publishedRevision_.store(revision, std::memory_order_release);
    return true;
}

inline void EvaluationMatrixCache::publishDirect(
    const MMatrix& deformMatrix, const MTime& time, std::uint64_t revision, const Revision& current
) {
    const std::unique_lock<std::mutex> lock(mutex_, std::try_to_lock);
    if (!lock || revision == 0 || current.load(std::memory_order_acquire) != revision) return;
    published_ = {deformMatrix, time};
    publishedRevision_.store(revision, std::memory_order_release);
}

inline std::optional<EvaluationMatrixCache::Value>
EvaluationMatrixCache::lookup(std::uint64_t revision, const Revision& current) const {
    if (revision == 0 || publishedRevision_.load(std::memory_order_acquire) != revision) return {};
    const auto time = MAnimControl::currentTime();
    const std::lock_guard<std::mutex> lock(mutex_);
    if (publishedRevision_.load(std::memory_order_relaxed) != revision
        || current.load(std::memory_order_acquire) != revision || time != published_.time) return {};
    return published_;
}

template <typename PostEvaluation, typename ForceCache>
MStatus evaluateDeformMatrix(
    const MDGContext& context, const MEvaluationNode& evaluationNode, MPxNode::PostEvaluationType evalType,
    const MObject& matrixAttribute, const std::atomic<bool>& connected, EvaluationMatrixCache& cache,
    EvaluationMatrixCache::Revision& revision, PostEvaluation basePostEvaluation, ForceCache forceCache
) {
    std::uint64_t pendingRevision = 0;
    std::uint64_t directRevision = 0;
    if (connected.load(std::memory_order_acquire) && context.isNormal()) {
        MStatus status;
        const bool dirty = evaluationNode.dirtyPlugExists(matrixAttribute, &status);
        if (dirty || !status || evalType == MPxNode::kLeaveDirty) {
            const auto previous = revision.fetch_add(1, std::memory_order_release);
            if (dirty && status && evalType == MPxNode::kEvaluatedIndirectly && cache.hasPending(previous)
                && MDGContext::current().isNormal()) {
                pendingRevision = previous;
            } else {
                cache.discard(previous);
                if (dirty && status && evalType == MPxNode::kEvaluatedDirectly && MDGContext::current().isNormal()) {
                    directRevision = previous + 1;
                }
            }
        } else {
            cache.discard(revision.load(std::memory_order_acquire));
        }
    }

    const auto result = basePostEvaluation();
    if (pendingRevision != 0 && (!result || !cache.publishPending(pendingRevision, revision))) {
        cache.discard(pendingRevision);
    }
    if (result && directRevision != 0 && connected.load(std::memory_order_acquire)
        && MDGContext::current().isNormal() && revision.load(std::memory_order_acquire) == directRevision) {
        const EvaluationMatrixCache::ReadScope read(cache, true, true);
        if (read.active()) {
            // 評価済みの入力だけを取得し、読み取り中に時刻や世代が変わった値は使わない。
            const auto time = MAnimControl::currentTime();
            MStatus status;
            auto block = forceCache();
            if (block.isClean(matrixAttribute, &status) && status) {
                auto data = block.inputValue(matrixAttribute, &status);
                MMatrix deformMatrix;
                const bool valid = status && readAffineMatrix(data.data(), deformMatrix);
                if (revision.load(std::memory_order_acquire) == directRevision && MAnimControl::currentTime() == time
                    && MDGContext::current().isNormal() && valid) {
                    cache.publishDirect(deformMatrix, time, directRevision, revision);
                }
            }
        }
    }
    return result;
}

}
