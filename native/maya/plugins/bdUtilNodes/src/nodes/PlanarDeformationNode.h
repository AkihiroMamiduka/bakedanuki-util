#pragma once

#include "ControllerDeformationInputs.h"
#include "bdUtilNodes/nodes/CubeDeformEvaluation.h"
#include "bdUtilNodes/nodes/FixedCubeShape.h"

#include <array>
#include <atomic>
#include <cstdint>
#include <mutex>
#include <optional>

#include <maya/MObjectArray.h>
#include <maya/MViewport2Renderer.h>

namespace bdUtilNodes::deform {

template<class Base, class AttributeTag = void>
class PlanarDeformationNode : public Base {
public:
    using Base::Base;

    struct MatrixSample {
        MatrixSample() = default;
        MatrixSample(const MMatrix& value, std::uint64_t revision, std::optional<MTime> time = {})
            : value(value), revision(revision), time(time), identity(value == MMatrix::identity) {}

        MMatrix value;
        std::uint64_t revision = 0;
        std::optional<MTime> time;
        bool identity = true;
    };

    void postConstructor() override {
        Base::postConstructor();
        MPlug(this->thisMObject(), separatorAttribute_).setLocked(true);
    }

    void copyInternalData(MPxNode* source) override {
        Base::copyInternalData(source);
        if (const auto* original = dynamic_cast<const PlanarDeformationNode*>(source))
            setMode(modeOf(original->revision_.load(std::memory_order_acquire)));
        else
            revision_.fetch_add(1, std::memory_order_release);
        // 複製先の接続を、最初に使うときに Maya から取り直す。
        for (auto& connection : connections_)
            connection.fetch_or(InputGroup::unknown, std::memory_order_release);
    }

    MStatus setDependentsDirty(const MPlug& plug, MPlugArray& affected) override {
        const auto mode = modeOf(revision_.load(std::memory_order_relaxed));
        const auto attribute = plug.attribute();
        const bool relevant = mode == Mode::matrix ? attribute == matrixAttribute_ : group(mode).contains(attribute);
        if (relevant) revision_.fetch_add(1, std::memory_order_release);
        return Base::setDependentsDirty(plug, affected);
    }

    MStatus postEvaluation(const MDGContext& context, const MEvaluationNode& evaluation,
        MPxNode::PostEvaluationType type) override {
        const auto revision = revision_.load(std::memory_order_acquire);
        if ((revision & (modeMask | matrixConnectionBit)) == matrixConnectionBit) {
            return fixedCube::evaluateDeformMatrix(
                context, evaluation, type, matrixAttribute_, true, evaluated_, revision_,
                [&] { return Base::postEvaluation(context, evaluation, type); },
                [&] { return this->forceCache(); }, modeMask, matrixConnectionBit);
        }
        const auto mode = modeOf(revision);
        if (mode != Mode::matrix && context.isNormal()) {
            const auto state = connection(mode).load(std::memory_order_acquire);
            if (state & (InputGroup::inputMask | InputGroup::unknown))
                return evaluateCompound(context, evaluation, type, mode);
        }
        return Base::postEvaluation(context, evaluation, type);
    }

    bool setInternalValue(const MPlug& plug, const MDataHandle& data) override {
        const auto attribute = plug.attribute();
        if (attribute == matrixAttribute_) {
            if (modeOf(revision_.load(std::memory_order_relaxed)) != Mode::matrix) return false;
            const auto revision = revision_.fetch_add(1, std::memory_order_release) + 1;
            if (modeOf(revision) == Mode::matrix && !evaluated_.readActive()) {
                if ((revision & matrixConnectionBit) && MDGContext::current().isNormal())
                    evaluated_.stage(data, revision, revision_);
                requestDraw();
            }
            return false;
        }
        if (attribute == modeAttribute_) {
            const auto mode = static_cast<Mode>(data.asShort());
            setMode(mode >= Mode::matrix && mode <= Mode::rotate ? mode : Mode::matrix);
            requestDraw();
            return false;
        }
        const auto mode = modeOf(revision_.load(std::memory_order_relaxed));
        if (mode != Mode::matrix && group(mode).contains(attribute)) {
            if (evaluated_.readActive()) return false;
            const auto revision = revision_.fetch_add(1, std::memory_order_release) + 1;
            if (modeOf(revision) != mode) return false;
            if (mode != Mode::rotate && attribute == group(mode).compound && canPublish(mode) &&
                MDGContext::current().isNormal()) {
                const auto time = MAnimControl::currentTime();
                evaluated_.stageValue(group(mode).matrixValue(data), time, revision, revision_);
            }
            requestDraw();
            return false;
        }
        return Base::setInternalValue(plug, data);
    }

    MStatus legalConnection(const MPlug& plug, const MPlug& other, bool asSrc, bool& legal) const override {
        if (!asSrc && plug.attribute() == modeAttribute_) {
            legal = false;
            return MS::kSuccess;
        }
        return Base::legalConnection(plug, other, asSrc, legal);
    }

    MStatus connectionMade(const MPlug& plug, const MPlug& other, bool asSrc) override {
        if (!asSrc) connectionChanged(plug.attribute(), true);
        return Base::connectionMade(plug, other, asSrc);
    }

    MStatus connectionBroken(const MPlug& plug, const MPlug& other, bool asSrc) override {
        if (!asSrc) connectionChanged(plug.attribute(), false);
        return Base::connectionBroken(plug, other, asSrc);
    }

    void getCacheSetup(const MEvaluationNode& evaluation, MNodeCacheDisablingInfo& disabling,
        MNodeCacheSetupInfo& setup, MObjectArray& monitored) const override {
        Base::getCacheSetup(evaluation, disabling, setup, monitored);
        monitored.append(modeAttribute_);
    }

    void configCache(const MEvaluationNode& evaluation, MCacheSchema& schema) const override {
        Base::configCache(evaluation, schema);
        const auto revision = revision_.load(std::memory_order_acquire);
        const auto mode = modeOf(revision);
        if (mode != Mode::matrix) {
            group(mode).configureCache(connectedInputs(mode), schema);
        } else if (revision & matrixConnectionBit) {
            const auto status = schema.add(matrixAttribute_);
            if (!status) status.perror("Could not cache deformMatrix");
        }
    }

    void applyDeformation(MMatrix& world, MatrixSample& sample) const {
        const auto revision = revision_.load(std::memory_order_acquire);
        if (sample.revision != revision ||
            (sample.time && (!MDGContext::current().isNormal() || MAnimControl::currentTime() != *sample.time)))
            sample = readDeformation(revision);
        if (!sample.identity) world = sample.value * world;
    }

protected:
    static MStatus initializeMode(const char* separatorName) {
        MStatus status;
        MFnEnumAttribute enumeration;
        modeAttribute_ = enumeration.create("deformType", "deformType", 0, &status);
        if (!status) return status;
        for (const auto flag : {enumeration.addField("Matrix", 0), enumeration.addField("Scale", 1),
                enumeration.addField("Quat", 2), enumeration.addField("Rotate", 3),
                fixedCube::configureStaticShapeAttribute(modeAttribute_)}) {
            if (!flag) return flag;
        }
        status = MPxNode::addAttribute(modeAttribute_);
        if (!status) return status;
        status = fixedCube::ShapeAttributes::createSeparator(enumeration, separatorName, separatorAttribute_);
        return status ? MPxNode::addAttribute(separatorAttribute_) : status;
    }

    static MStatus initializeInputs() {
        if (const auto status = fixedCube::createDeformMatrixAttribute(matrixAttribute_); !status) return status;
        if (const auto status = scale_.createScale(); !status) return status;
        if (const auto status = quat_.createQuat(); !status) return status;
        if (const auto status = rotate_.createEuler(); !status) return status;
        for (const auto& attribute : {matrixAttribute_, scale_.compound, quat_.compound, rotate_.compound, rotate_.order}) {
            if (const auto status = MPxNode::addAttribute(attribute); !status) return status;
        }
        return MS::kSuccess;
    }

    std::uint64_t deformationRevision() const { return revision_.load(std::memory_order_acquire); }

    bool hasIdentityDeformation(std::uint64_t revision) const {
        return identityRevision_.load(std::memory_order_acquire) == revision;
    }

    static bool usesScale(const MatrixSample& sample) { return modeOf(sample.revision) == Mode::scale; }

    MatrixSample readDeformation(std::uint64_t revision) const {
        const auto mode = modeOf(revision);
        return mode == Mode::matrix ? readMatrix(revision) : readCompound(revision, mode);
    }

private:
    enum class Mode : short { matrix, scale, quat, rotate };
    using InputGroup = fixedCube::CompoundDeformInputs;
    static constexpr unsigned int modeShift = 62;
    static constexpr std::uint64_t modeMask = std::uint64_t{3} << modeShift;
    static constexpr std::uint64_t matrixConnectionBit = std::uint64_t{1} << 61;
    static constexpr std::uint64_t revisionMask = ~(modeMask | matrixConnectionBit);

    inline static MObject modeAttribute_;
    inline static MObject separatorAttribute_;
    inline static MObject matrixAttribute_;
    inline static InputGroup scale_, quat_, rotate_;

    static Mode modeOf(std::uint64_t revision) { return static_cast<Mode>(revision >> modeShift); }

    static const InputGroup& group(Mode mode) {
        if (mode == Mode::scale) return scale_;
        return mode == Mode::quat ? quat_ : rotate_;
    }

    void requestDraw() { MHWRender::MRenderer::setGeometryDrawDirty(this->thisMObject(), false); }

    void setMode(Mode mode) {
        auto revision = revision_.load(std::memory_order_relaxed);
        const auto flags = static_cast<std::uint64_t>(mode) << modeShift;
        while (!revision_.compare_exchange_weak(revision,
                flags | (revision & matrixConnectionBit) | ((revision + 1) & revisionMask),
                std::memory_order_release, std::memory_order_relaxed)) {}
    }

    std::atomic<std::uint64_t>& connection(Mode mode) const {
        return connections_[static_cast<unsigned int>(mode) - 1];
    }

    void connectionChanged(const MObject& attribute, bool made) {
        if (attribute == matrixAttribute_) {
            auto revision = revision_.load(std::memory_order_relaxed);
            const auto connected = made ? matrixConnectionBit : 0;
            for (;;) {
                const bool active = modeOf(revision) == Mode::matrix;
                const auto next = (revision & modeMask) | connected | ((revision + active) & revisionMask);
                if (revision_.compare_exchange_weak(revision, next, std::memory_order_release,
                        std::memory_order_relaxed)) {
                    if (active) requestDraw();
                    return;
                }
            }
        }
        for (const auto mode : {Mode::scale, Mode::quat, Mode::rotate}) {
            if (!group(mode).contains(attribute)) continue;
            auto& state = connection(mode);
            auto stamp = state.load(std::memory_order_relaxed);
            while (!state.compare_exchange_weak(stamp, (stamp + InputGroup::generationStep) | InputGroup::unknown,
                    std::memory_order_release, std::memory_order_relaxed)) {}
            if (modeOf(revision_.load(std::memory_order_relaxed)) == mode) {
                revision_.fetch_add(1, std::memory_order_release);
                requestDraw();
            }
            return;
        }
    }

    unsigned int connectedInputs(Mode mode) const {
        auto& state = connection(mode);
        auto stamp = state.load(std::memory_order_acquire);
        if (!(stamp & InputGroup::unknown)) return static_cast<unsigned int>(stamp) & InputGroup::inputMask;
        const auto inputs = group(mode).connectedInputs(this->thisMObject());
        const auto resolved = (stamp & ~std::uint64_t(InputGroup::inputMask | InputGroup::unknown)) | inputs;
        state.compare_exchange_strong(stamp, resolved, std::memory_order_acq_rel);
        return inputs;
    }

    static bool canPublish(Mode mode, unsigned int inputs) {
        return mode == Mode::rotate ? inputs != 0 : (inputs & InputGroup::compoundInput) != 0;
    }

    bool canPublish(Mode mode) const {
        const auto state = static_cast<unsigned int>(connection(mode).load(std::memory_order_acquire));
        return !(state & InputGroup::unknown) && canPublish(mode, state & InputGroup::inputMask);
    }

    MStatus evaluateCompound(const MDGContext& context, const MEvaluationNode& evaluation,
        MPxNode::PostEvaluationType type, Mode mode) {
        const auto& input = group(mode);
        const bool dirty = type == MPxNode::kLeaveDirty || input.isDirty(evaluation);
        const auto previous = dirty ? revision_.fetch_add(1, std::memory_order_release) :
            revision_.load(std::memory_order_acquire);
        const auto result = Base::postEvaluation(context, evaluation, type);
        if (modeOf(previous) != mode) return result;
        if (result && dirty && mode != Mode::rotate && type == MPxNode::kEvaluatedIndirectly &&
            MDGContext::current().isNormal() && evaluated_.hasPending(previous) &&
            evaluated_.publishPending(previous, revision_)) return result;
        evaluated_.discard(previous);

        const auto revision = previous + 1;
        const bool evaluated = type == MPxNode::kEvaluatedDirectly ||
            (mode == Mode::rotate && type == MPxNode::kEvaluatedIndirectly);
        if (!result || !dirty || !evaluated || !MDGContext::current().isNormal() ||
            revision_.load(std::memory_order_acquire) != revision || !canPublish(mode)) return result;

        const fixedCube::EvaluationMatrixCache::ReadScope read(evaluated_, true, true);
        if (!read.active()) return result;
        const auto time = MAnimControl::currentTime();
        const auto inputs = static_cast<unsigned int>(connection(mode).load(std::memory_order_acquire)) &
            InputGroup::inputMask;
        auto block = this->forceCache();
        MMatrix value;
        if (input.readEvaluated(block, inputs, value) && MDGContext::current().isNormal() &&
            MAnimControl::currentTime() == time)
            evaluated_.publishDirect(value, time, revision, revision_);
        return result;
    }

    MatrixSample readMatrix(std::uint64_t revision) const {
        const bool connected = (revision & matrixConnectionBit) != 0;
        const bool normal = MDGContext::current().isNormal();
        if (normal && !connected) {
            if (identityRevision_.load(std::memory_order_acquire) == revision)
                return {MMatrix::identity, revision};
            const std::lock_guard<std::mutex> lock(matrixMutex_);
            if (cachedMatrix_.revision == revision) return cachedMatrix_;
        }
        if (normal && connected) {
            if (const auto published = evaluated_.lookup(revision, revision_))
                return {published->matrix, revision, published->time};
        }
        const auto time = normal && connected ? std::optional<MTime>(MAnimControl::currentTime()) : std::nullopt;

        MMatrix value;
        {
            const fixedCube::EvaluationMatrixCache::ReadScope read(evaluated_, connected);
            MStatus status;
            const auto data = MPlug(this->thisMObject(), matrixAttribute_).asMObject(&status);
            if (!status || !fixedCube::readAffineMatrix(data, value)) return {};
        }
        return finishSample(value, revision, normal, time, !connected);
    }

    MatrixSample readCompound(std::uint64_t revision, Mode mode) const {
        const bool normal = MDGContext::current().isNormal();
        if (normal && identityRevision_.load(std::memory_order_acquire) == revision)
            return {MMatrix::identity, revision};
        const auto inputs = connectedInputs(mode);
        if (normal && canPublish(mode, inputs)) {
            if (const auto published = evaluated_.lookup(revision, revision_))
                return {published->matrix, revision, published->time};
        }
        const auto time = normal && inputs ? std::optional<MTime>(MAnimControl::currentTime()) : std::nullopt;
        if (normal) {
            const std::lock_guard<std::mutex> lock(matrixMutex_);
            if (cachedMatrix_.revision == revision && cachedMatrix_.time == time) return cachedMatrix_;
        }
        MMatrix value;
        {
            const fixedCube::EvaluationMatrixCache::ReadScope read(evaluated_, inputs != 0);
            if (!group(mode).readPlug(this->thisMObject(), inputs, value)) return {};
        }
        return finishSample(value, revision, normal, time, true);
    }

    MatrixSample finishSample(const MMatrix& value, std::uint64_t revision, bool normal,
        const std::optional<MTime>& time, bool store) const {
        // 時刻または世代が変わった値を、次の描画へ持ち越さない。
        MatrixSample sample(value, 0, time);
        if (!normal || revision_.load(std::memory_order_acquire) != revision ||
            (time && MAnimControl::currentTime() != *time)) return sample;
        sample.revision = revision;
        if (store) {
            if (!time && sample.identity) {
                identityRevision_.store(revision, std::memory_order_release);
            } else {
                const std::lock_guard<std::mutex> lock(matrixMutex_);
                if (revision_.load(std::memory_order_acquire) == revision) cachedMatrix_ = sample;
            }
        }
        return sample;
    }

    std::atomic<std::uint64_t> revision_{1};
    mutable fixedCube::EvaluationMatrixCache evaluated_;
    mutable std::atomic<std::uint64_t> identityRevision_{0};
    mutable std::mutex matrixMutex_;
    mutable MatrixSample cachedMatrix_;
    mutable std::atomic<std::uint64_t> connections_[3] = {{0}, {0}, {0}};
};

}  // namespace bdUtilNodes::deform
