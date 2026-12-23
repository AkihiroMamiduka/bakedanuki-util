#pragma once

#include <atomic>
#include <cstdint>
#include <mutex>

#include <maya/MBoundingBox.h>
#include <maya/MMatrix.h>
#include <maya/MPxLocatorNode.h>

namespace MHWRender {
class MPxGeometryOverride;
}

class BdCtrlShpFocusBoundingBoxNode : public MPxLocatorNode {
public:
    static constexpr unsigned int VertexCount = 8;

    struct Geometry {
        MBoundingBox bounds;
        float vertices[VertexCount][3]{};
        bool visible = false;
        std::uint64_t revision = 0;
        std::uint64_t deformation = 0;
    };

    static void* creator();
    static MStatus initialize();
    static MHWRender::MPxGeometryOverride* createGeometryOverride(const MObject& node);

    void postConstructor() override;
    void copyInternalData(MPxNode* source) override;
    bool isBounded() const override;
    MBoundingBox boundingBox() const override;
    bool excludeAsLocator() const override;
    void getCacheSetup(
        const MEvaluationNode& evalNode,
        MNodeCacheDisablingInfo& disablingInfo,
        MNodeCacheSetupInfo& cacheSetupInfo,
        MObjectArray& monitoredAttributes
    ) const override;
    bool setInternalValue(const MPlug& plug, const MDataHandle& data) override;
    MStatus legalConnection(
        const MPlug& plug, const MPlug& otherPlug, bool asSrc, bool& isLegal
    ) const override;
    virtual Geometry previewGeometry() const;
    bool previewNeedsUpdate(std::uint64_t preparedRevision, std::uint64_t deformation) const {
        // 非表示の枠と通常版では、変形だけが変わっても VP2 の更新は不要。
        return previewRevision_.load(std::memory_order_acquire) != preparedRevision ||
            (deformation && deformationStamp() != deformation);
    }

    static const MString typeName;
    static const MTypeId typeId;
    static const MString drawClassification;
    static const MString drawRegistrantId;

protected:
    struct Attributes;
    explicit BdCtrlShpFocusBoundingBoxNode(const Attributes& attributes);
    static MStatus initializeAttributes(Attributes& attributes, MStatus (*initializeMode)(const char*));

    struct Preview {
        MBoundingBox bounds;
        bool visible = false;
        std::uint64_t revision = 0;
    };

    Preview preview() const;
    static Geometry geometry(const Preview& base, const MMatrix* deformation);

private:
    virtual std::uint64_t deformationStamp() const { return 0; }
    void dirtyPreview(bool topologyChanged);

    static Attributes fixedAttributes_;
    const Attributes& attributes_;
    std::atomic<std::uint64_t> previewRevision_{1};
    mutable std::mutex previewMutex_;
    mutable Preview preview_;
};

namespace bdUtilNodes::deformableFocus {
extern const MString typeName, drawClassification, drawRegistrantId;
extern const MTypeId typeId;
void* creator();
MStatus initialize();
}
