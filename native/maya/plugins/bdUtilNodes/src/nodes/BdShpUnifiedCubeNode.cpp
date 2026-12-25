#include "bdUtilNodes/nodes/BdShpUnifiedCubeNode.h"

#include "bdUtilNodes/draw/FixedCubeGeometry.h"
#include "bdUtilNodes/nodes/BdShpLCubeNode.h"
#include "bdUtilNodes/nodes/BdShpLDeformableCubeNode.h"
#include "bdUtilNodes/nodes/FixedCubeShape.h"

#include <type_traits>
#include <utility>

#include <maya/MDataHandle.h>
#include <maya/MFnDependencyNode.h>
#include <maya/MFnEnumAttribute.h>
#include <maya/MPlug.h>
#include <maya/MViewport2Renderer.h>

namespace bdUtilNodes::unifiedCube {

const MString fixedName("bdCtrlShp_Cube");
const MString deformableName("bdCtrlShp_DeformableCube");
const MString fixedClassification("drawdb/geometry/bdCtrlShp_Cube");
const MString deformableClassification("drawdb/subscene/bdCtrlShp_DeformableCube");
const MString registrant("bdCtrlShpCubeOverride");
const MTypeId fixedId(0x00142721);
const MTypeId deformableId(0x00142722);

StyleState::StyleState(const MPxLocatorNode& owner, const fixedCube::ShapeAttributes& attributes,
    const std::atomic<std::uint64_t>& shapeRevision)
    : owner_(owner), attributes_(attributes), shapeRevision_(shapeRevision) {}

void StyleState::setFill(bool fill) {
    const auto bit = static_cast<std::uint64_t>(fill);
    auto current = style_.load(std::memory_order_relaxed);
    while ((current & 1) != bit) {
        const auto next = ((current & ~std::uint64_t{1}) + 2) | bit;
        if (style_.compare_exchange_weak(current, next, std::memory_order_release,
                std::memory_order_relaxed)) {
            MHWRender::MRenderer::setGeometryDrawDirty(owner_.thisMObject(), false);
            return;
        }
    }
}

bool StyleState::readFillGeometry(filledCube::ShapeSample& output) const {
    const auto revision = shapeRevision_.load(std::memory_order_acquire);
    if (output.revision == revision) return true;
    {
        const std::lock_guard<std::mutex> lock(fillMutex_);
        if (fillGeometry_.revision == revision) {
            output = fillGeometry_;
            return true;
        }
    }

    // プラグの読み取りはロックの外で行い、世代を再確認してから共有する。
    auto geometry = std::make_shared<filledCube::ShapeGeometry>();
    if (!attributes_.readFilledGeometry(owner_.thisMObject(), *geometry)) return false;
    const std::lock_guard<std::mutex> lock(fillMutex_);
    if (shapeRevision_.load(std::memory_order_acquire) != revision) return false;
    if (fillGeometry_.revision != revision) {
        if (geometry->vertices.empty()) geometry.reset();
        fillGeometry_ = {revision, std::move(geometry)};
    }
    output = fillGeometry_;
    return true;
}

const StyleState* styleNode(const MObject& object) {
    MStatus status;
    const MFnDependencyNode fn(object, &status);
    return status ? dynamic_cast<const StyleState*>(fn.userNode()) : nullptr;
}

namespace {

template<typename Base>
class UnifiedNode final : public Base, public StyleState {
public:
    UnifiedNode() : StyleState(*this, Base::shapeAttributes(), Base::geometryGeneration()) {}

    static MStatus initialize() {
        MStatus status;
        MFnEnumAttribute attribute;
        styleAttribute_ = attribute.create("drawStyle", "drawStyle", 0, &status);
        if (!status) return status;
        status = attribute.addField("Line", 0);
        if (!status) return status;
        status = attribute.addField("Fill", 1);
        if (!status) return status;
        status = attribute.setChannelBox(true);
        if (!status) return status;
        status = attribute.setKeyable(false);
        if (!status) return status;
        status = attribute.setConnectable(false);
        if (!status) return status;
        status = attribute.setInternal(true);
        if (!status) return status;
        status = attribute.setAffectsAppearance(true);
        if (!status) return status;
        status = attribute.setAffectsWorldSpace(true);
        if (!status) return status;
        return Base::initializeAttributes(styleAttribute_);
    }

    void copyInternalData(MPxNode* source) override {
        Base::copyInternalData(source);
        if (const auto* original = dynamic_cast<const StyleState*>(source)) setFill(original->isFill());
    }

    bool setInternalValue(const MPlug& plug, const MDataHandle& data) override {
        if (plug.attribute() == styleAttribute_) {
            setFill(data.asShort() == 1);
            return false;
        }
        return Base::setInternalValue(plug, data);
    }

    MBoundingBox baseBounds() const override {
        if (isFill()) {
            filledCube::ShapeSample sample;
            if (readFillGeometry(sample) && sample.geometry) return sample.geometry->box;
        }
        return Base::baseBounds();
    }

    MBoundingBox boundingBox() const override {
        if (isFill()) {
            filledCube::ShapeSample sample;
            if (readFillGeometry(sample) && sample.geometry) {
                if constexpr (std::is_same_v<Base, BdShpLDeformableCubeNode>) {
                    const auto revision = this->shapeMatrixRevision();
                    const auto matrix = this->shapeDrawMatrixAtRevision(revision);
                    if (matrix == MMatrix::identity) return sample.geometry->box;
                    if (this->usesScale(revision) && this->shapeMatrixRevision() == revision) {
                        return fixedCube::scaledBounds(sample.geometry->box, matrix);
                    }
                    MBoundingBox result;
                    for (const auto& point : sample.geometry->vertices) result.expand(point * matrix);
                    return result;
                } else {
                    return sample.geometry->box;
                }
            }
        }
        return Base::boundingBox();
    }

private:
    inline static MObject styleAttribute_;
};

using FixedNode = UnifiedNode<BdShpLCubeNode>;
using DeformableNode = UnifiedNode<BdShpLDeformableCubeNode>;

}

void* createFixed() { return new FixedNode; }
void* createDeformable() { return new DeformableNode; }
MStatus initializeFixed() { return FixedNode::initialize(); }
MStatus initializeDeformable() { return DeformableNode::initialize(); }

}
