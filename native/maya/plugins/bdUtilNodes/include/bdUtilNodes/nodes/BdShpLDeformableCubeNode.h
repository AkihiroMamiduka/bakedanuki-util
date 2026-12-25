#pragma once

#include "bdUtilNodes/draw/CubeDrawSettings.h"
#include "bdUtilNodes/draw/FixedCubeGeometry.h"
#include "bdUtilNodes/nodes/CtrlShpLocator.h"
#include "bdUtilNodes/nodes/CubeDeformEvaluation.h"

#include <array>
#include <atomic>
#include <cstdint>
#include <mutex>
#include <optional>

#include <maya/MAnimControl.h>
#include <maya/MDGContext.h>
#include <maya/MMatrix.h>
#include <maya/MObject.h>
#include <maya/MStatus.h>
#include <maya/MString.h>
#include <maya/MTime.h>
#include <maya/MTypeId.h>

namespace MHWRender {
class MPxSubSceneOverride;
}

namespace bdUtilNodes::fixedCube {
struct CompoundDeformInputs;
struct ShapeAttributes;
}

class BdShpLDeformableCubeNode : public bdUtilNodes::CtrlShpLocator {
public:
    using Geometry = bdUtilNodes::fixedCube::Geometry;

    struct DrawSettingsCache {
        bdUtilNodes::fixedCube::DrawSettings values;
        std::uint64_t readRevision = 0;
        std::uint64_t appliedStaticRevision = 0;
        unsigned liveInputs = 0;

        void markApplied() {
            appliedStaticRevision = liveInputs ? 0 : readRevision;
        }
    };

    struct DrawMatrixCache {
        MMatrix matrix;
        std::uint64_t revision = 0;
        std::optional<MTime> publicationTime;

        bool validAtCurrentTime() const {
            return !publicationTime ||
                (MDGContext::current().isNormal() && MAnimControl::currentTime() == *publicationTime);
        }
    };

    BdShpLDeformableCubeNode();
    static void* creator();
    static MStatus initialize();
    static MHWRender::MPxSubSceneOverride* createSubSceneOverride(const MObject& node);
    static void startDisplayStateMonitoring();
    static void cleanupDrawResources();

    void postConstructor() override;
    void copyInternalData(MPxNode* source) override;
    bool isBounded() const override;
    MBoundingBox boundingBox() const override;
    MBoundingBox baseBounds() const override {
        return bdUtilNodes::fixedCube::staticLineBounds(baseDrawGeometry());
    }
    bool excludeAsLocator() const override;

    MStatus setDependentsDirty(const MPlug& plug, MPlugArray& affected) override;
    MStatus postEvaluation(
        const MDGContext& context, const MEvaluationNode& evaluationNode, PostEvaluationType evalType
    ) override;
    bool setInternalValue(const MPlug& plug, const MDataHandle& data) override;
    MStatus legalConnection(
        const MPlug& plug, const MPlug& otherPlug, bool asSrc, bool& isLegal
    ) const override;
    MStatus connectionMade(const MPlug& plug, const MPlug& otherPlug, bool asSrc) override;
    MStatus connectionBroken(const MPlug& plug, const MPlug& otherPlug, bool asSrc) override;

    void getCacheSetup(
        const MEvaluationNode& evalNode,
        MNodeCacheDisablingInfo& disablingInfo,
        MNodeCacheSetupInfo& cacheSetupInfo,
        MObjectArray& monitoredAttributes
    ) const override;
    void configCache(const MEvaluationNode& evalNode, MCacheSchema& schema) const override;

    Geometry baseDrawGeometry() const;
    std::uint64_t geometryRevision() const;
    bool updateDrawSettings(DrawSettingsCache& cache, const bdUtilNodes::fixedCube::DrawSettings& applied) const {
        const auto revision = drawSettingsRevision_.load(std::memory_order_acquire);
        return revision != cache.appliedStaticRevision && readDrawSettings(cache, revision, applied);
    }
    std::uint64_t shapeMatrixRevision() const {
        return matrixRevision_.load(std::memory_order_acquire);
    }
    static bool usesScale(std::uint64_t revision) { return deformMode(revision) == DeformMode::scale; }
    bool tryPublishedShapeMatrix(std::uint64_t revision, MMatrix& local, MTime& time) const;
    MMatrix shapeDrawMatrix(
        DrawMatrixCache* drawCache = nullptr, std::uint64_t* connectedReadRevision = nullptr,
        std::optional<MTime>* publicationTime = nullptr
    ) const {
        return shapeDrawMatrixAtRevision(shapeMatrixRevision(), drawCache, connectedReadRevision, publicationTime);
    }

    static const MString typeName;
    static const MTypeId typeId;
    static const MString drawClassification;
    static const MString drawRegistrantId;

protected:
    static MStatus initializeAttributes(const MObject& drawStyle);
    static const bdUtilNodes::fixedCube::ShapeAttributes& shapeAttributes() { return attributes_; }
    const std::atomic<std::uint64_t>& geometryGeneration() const { return geometryRevision_; }
    MMatrix shapeDrawMatrixAtRevision(std::uint64_t revision, DrawMatrixCache* drawCache = nullptr,
        std::uint64_t* connectedReadRevision = nullptr, std::optional<MTime>* publicationTime = nullptr
    ) const;

private:
    using EvaluationMatrixCache = bdUtilNodes::fixedCube::EvaluationMatrixCache;

    static bdUtilNodes::fixedCube::ShapeAttributes attributes_;
    static MObject matrixAttribute_;
    static MObject deformTypeAttribute_;
    static MObject deformSeparator_;
    static MObject scaleAttribute_;
    static std::array<MObject, 3> scaleChildren_;
    enum class DeformMode : short { matrix, scale, quat, rotate };
    using RotationInputs = bdUtilNodes::fixedCube::CompoundDeformInputs;
    static RotationInputs quaternionAttributes_;
    static RotationInputs eulerAttributes_;
    static constexpr unsigned int modeShift = 62;
    static constexpr std::uint64_t modeMask = std::uint64_t{3} << modeShift;
    static constexpr std::uint64_t matrixConnectionBit = std::uint64_t{1} << 61;
    static constexpr std::uint64_t matrixGenerationMask = ~(modeMask | matrixConnectionBit);
    static constexpr std::uint64_t scaleCompoundInput = 1;
    static constexpr std::uint64_t scaleInputMask = 0xF;
    static constexpr std::uint64_t scaleConnectionsUnknown = 0x10;
    static constexpr std::uint64_t scaleConnectionStep = 0x20;

    void dirtyMatrix();
    void setMatrixConnection(bool connected);
    void setDeformMode(DeformMode mode);
    static DeformMode deformMode(std::uint64_t revision) { return static_cast<DeformMode>(revision >> modeShift); }
    static const RotationInputs& rotationInputs(DeformMode mode);
    std::atomic<std::uint64_t>& rotationConnections(DeformMode mode) const;
    unsigned int connectedRotationInputs(DeformMode mode) const;
    bool rotationCanPublish(DeformMode mode) const;
    void dirtyRotationConnections(const MObject& attribute);
    MStatus evaluateRotation(const MDGContext&, const MEvaluationNode&, PostEvaluationType, DeformMode);
    MMatrix shapeDrawRotation(DeformMode mode, std::uint64_t revision, DrawMatrixCache* drawCache,
        std::uint64_t* connectedReadRevision, std::optional<MTime>* publicationTime) const;
    void dirtyScaleConnections();
    std::uint64_t scaleConnectedInputs() const;
    bool scaleCompoundConnected() const;
    static bool isScaleInput(const MObject& attribute);
    MStatus evaluateScale(const MDGContext&, const MEvaluationNode&, PostEvaluationType);
    MMatrix shapeDrawScale(std::uint64_t revision, DrawMatrixCache* drawCache, std::uint64_t* connectedReadRevision,
        std::optional<MTime>* publicationTime) const;
    void dirtyDrawSettings();
    bool isDrawSetting(const MObject& attribute) const;
    bool readDrawSettings(DrawSettingsCache& cache, std::uint64_t revision,
        const bdUtilNodes::fixedCube::DrawSettings& applied) const;
    bool readShapeMatrix(MMatrix& deformMatrix) const;

    std::atomic<std::uint64_t> geometryRevision_{1};
    std::atomic<std::uint64_t> drawSettingsRevision_{1};
    std::atomic<std::uint64_t> matrixRevision_{1};
    mutable std::atomic<std::uint64_t> scaleConnections_{0};
    mutable std::mutex dataMutex_;
    mutable EvaluationMatrixCache evaluationMatrixCache_;
    mutable Geometry baseGeometry_;
    mutable MMatrix cachedMatrix_;
    mutable std::uint64_t cachedMatrixRevision_ = 0;
    mutable std::optional<MTime> cachedNonMatrixTime_;
    mutable std::atomic<std::uint64_t> rotationConnections_[2] = {{0}, {0}};
};
