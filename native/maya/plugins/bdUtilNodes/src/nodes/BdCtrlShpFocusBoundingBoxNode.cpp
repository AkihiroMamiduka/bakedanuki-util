#include "bdUtilNodes/nodes/BdCtrlShpFocusBoundingBoxNode.h"
#include "bdUtilNodes/draw/FixedCubeGeometry.h"
#include "bdUtilNodes/nodes/FixedCubeBaseSpace.h"
#include "bdUtilNodes/nodes/LocatorChannelBox.h"
#include "PlanarDeformationNode.h"

#include <maya/MFnAttribute.h>
#include <maya/MFnDependencyNode.h>
#include <maya/MFnNumericAttribute.h>
#include <maya/MNodeCacheSetupInfo.h>
#include <maya/MObjectArray.h>
#include <maya/MPlug.h>
#include <maya/MViewport2Renderer.h>

const MString BdCtrlShpFocusBoundingBoxNode::typeName("bdCtrlShp_FocusBoundingBox");
const MTypeId BdCtrlShpFocusBoundingBoxNode::typeId(0x00142720);
const MString BdCtrlShpFocusBoundingBoxNode::drawClassification("drawdb/geometry/bdCtrlShp_FocusBoundingBox");
const MString BdCtrlShpFocusBoundingBoxNode::drawRegistrantId("bdCtrlShpFocusBoundingBoxGeometryOverride");

// 同じ表示・境界の処理を使い、属性のハンドルは Maya の登録型ごとに保持する。
struct BdCtrlShpFocusBoundingBoxNode::Attributes {
    MObject showShape;
    bdUtilNodes::fixedCube::BaseSpaceAttributes baseSpace;

    bool contains(const MObject& attribute) const {
        return attribute == showShape || baseSpace.contains(attribute);
    }
};

BdCtrlShpFocusBoundingBoxNode::Attributes BdCtrlShpFocusBoundingBoxNode::fixedAttributes_;

BdCtrlShpFocusBoundingBoxNode::BdCtrlShpFocusBoundingBoxNode(const Attributes& attributes)
    : attributes_(attributes) {
    preview_.bounds = bdUtilNodes::fixedCube::bounds();
    preview_.revision = previewRevision_.load(std::memory_order_relaxed);
}

void* BdCtrlShpFocusBoundingBoxNode::creator() {
    return new BdCtrlShpFocusBoundingBoxNode(fixedAttributes_);
}

void BdCtrlShpFocusBoundingBoxNode::postConstructor() {
    MPxLocatorNode::postConstructor();
    const auto node = thisMObject();
    bdUtilNodes::hideLocatorPositionAndScale(node);

    MStatus status;
    auto overrideEnabled = MFnDependencyNode(node).findPlug("overrideEnabled", false, &status);
    if (status) status = overrideEnabled.setBool(false);
    if (status) status = overrideEnabled.setLocked(true);
    if (!status) status.perror("Failed to set the focus bounding shape drawing override default");
}

void BdCtrlShpFocusBoundingBoxNode::copyInternalData(MPxNode* source) {
    MPxLocatorNode::copyInternalData(source);
    // Maya がコピーした入力値で、初期化済みの境界を作り直す。
    previewRevision_.fetch_add(1, std::memory_order_release);
}

MStatus BdCtrlShpFocusBoundingBoxNode::initialize() {
    return initializeAttributes(fixedAttributes_, nullptr);
}

MStatus BdCtrlShpFocusBoundingBoxNode::initializeAttributes(
    Attributes& attributes, MStatus (*initializeMode)(const char*)
) {
    auto& showShape = attributes.showShape;
    auto& baseSpace = attributes.baseSpace;
    MStatus status;
    MFnNumericAttribute numericFn;
    showShape = numericFn.create("showShape", "showShape", MFnNumericData::kBoolean, false, &status);
    if (!status) return status;

    const auto registerPreviewAttribute = [&status](const MObject& attribute, bool affectsBounds) {
        MFnAttribute fn(attribute, &status);
        if (!status) return status;
        status = fn.setKeyable(false);
        if (!status) return status;
        status = fn.setConnectable(false);
        if (!status) return status;
        status = fn.setChannelBox(true);
        if (!status) return status;
        status = fn.setInternal(true);
        if (!status) return status;
        status = fn.setAffectsAppearance(true);
        if (!status) return status;
        status = fn.setAffectsWorldSpace(affectsBounds);
        if (!status) return status;
        return addAttribute(attribute);
    };
    status = registerPreviewAttribute(showShape, false);
    if (!status) return status;

    if (initializeMode) {
        status = initializeMode("_");
        if (!status) return status;
    }
    status = baseSpace.create();
    if (!status) return status;
    for (const auto& axis : {baseSpace.firstAxis, baseSpace.secondAxis}) {
        status = registerPreviewAttribute(axis, true);
        if (!status) return status;
    }
    for (const auto& sides : baseSpace.limits) {
        for (unsigned int side : {1U, 0U}) {
            status = registerPreviewAttribute(sides[side], true);
            if (!status) return status;
        }
    }
    return MS::kSuccess;
}

bool BdCtrlShpFocusBoundingBoxNode::setInternalValue(const MPlug& plug, const MDataHandle& data) {
    const auto attribute = plug.attribute();
    if (attributes_.contains(attribute)) {
        dirtyPreview(attribute == attributes_.showShape);
        // Maya に値の保存を委ね、編集後の再描画だけを要求する。
        return false;
    }
    return MPxLocatorNode::setInternalValue(plug, data);
}

MStatus BdCtrlShpFocusBoundingBoxNode::legalConnection(
    const MPlug& plug, const MPlug& otherPlug, bool asSrc, bool& isLegal
) const {
    if (!asSrc && attributes_.contains(plug.attribute())) {
        isLegal = false;
        return MS::kSuccess;
    }
    return MPxLocatorNode::legalConnection(plug, otherPlug, asSrc, isLegal);
}

void BdCtrlShpFocusBoundingBoxNode::dirtyPreview(bool topologyChanged) {
    previewRevision_.fetch_add(1, std::memory_order_release);
    MHWRender::MRenderer::setGeometryDrawDirty(thisMObject(), topologyChanged);
}

BdCtrlShpFocusBoundingBoxNode::Preview BdCtrlShpFocusBoundingBoxNode::preview() const {
    std::unique_lock<std::mutex> lock(previewMutex_);
    const auto revision = previewRevision_.load(std::memory_order_acquire);
    if (preview_.revision == revision) return preview_;
    const auto previous = preview_;
    // DG 評価が境界を問い合わせても、同じキャッシュロックを待たせない。
    lock.unlock();

    MStatus status;
    const auto object = thisMObject();
    const bool visible = MPlug(object, attributes_.showShape).asBool(&status);
    if (!status) return previous;

    short first, second;
    double endpoints[3][2];
    if (!attributes_.baseSpace.read(object, first, second, endpoints)) return previous;
    const auto axes = bdUtilNodes::resolveSignedShapeAxes(first, second);
    const auto firstVector = axes.first.vector();
    const auto secondVector = axes.second.vector();
    const auto thirdVector = firstVector ^ secondVector;
    MBoundingBox bounds;
    // 軸が符号付きの直交座標軸なので、対角の2点でローカル境界が決まる。
    for (unsigned int side = 0; side < 2; ++side) {
        bounds.expand(MPoint::origin + firstVector * endpoints[0][side] +
            secondVector * endpoints[1][side] + thirdVector * endpoints[2][side]);
    }
    lock.lock();
    if (previewRevision_.load(std::memory_order_acquire) == revision) {
        preview_ = {bounds, visible, revision};
    }
    return preview_;
}

BdCtrlShpFocusBoundingBoxNode::Geometry BdCtrlShpFocusBoundingBoxNode::previewGeometry() const {
    return geometry(preview(), nullptr);
}

BdCtrlShpFocusBoundingBoxNode::Geometry BdCtrlShpFocusBoundingBoxNode::geometry(
    const Preview& base, const MMatrix* deformation
) {
    Geometry geometry;
    geometry.visible = base.visible;
    geometry.revision = base.revision;
    if (!base.visible) return geometry;

    if (!deformation) geometry.bounds = base.bounds;
    const auto lower = base.bounds.min();
    const auto upper = base.bounds.max();
    for (unsigned int index = 0; index < VertexCount; ++index) {
        const auto& unit = bdUtilNodes::fixedCube::vertices[index];
        MPoint point(unit[0] < 0 ? lower.x : upper.x, unit[1] < 0 ? lower.y : upper.y,
            unit[2] < 0 ? lower.z : upper.z);
        // ローカル境界で枠を作り直さず、元の12辺のつながりを保つ。
        if (deformation) {
            point *= *deformation;
            geometry.bounds.expand(point);
        }
        for (unsigned int axis = 0; axis < 3; ++axis) {
            geometry.vertices[index][axis] = static_cast<float>(point[axis]);
        }
    }
    return geometry;
}

bool BdCtrlShpFocusBoundingBoxNode::isBounded() const {
    return true;
}

MBoundingBox BdCtrlShpFocusBoundingBoxNode::boundingBox() const {
    return preview().bounds;
}

bool BdCtrlShpFocusBoundingBoxNode::excludeAsLocator() const {
    return false;
}

void BdCtrlShpFocusBoundingBoxNode::getCacheSetup(
    const MEvaluationNode& evalNode,
    MNodeCacheDisablingInfo& disablingInfo,
    MNodeCacheSetupInfo& cacheSetupInfo,
    MObjectArray& monitoredAttributes
) const {
    MPxLocatorNode::getCacheSetup(evalNode, disablingInfo, cacheSetupInfo, monitoredAttributes);
    // プレビュー表示中は、キャッシュから親の姿勢を復元するフレームでも描画更新する。
    monitoredAttributes.append(attributes_.showShape);
    cacheSetupInfo.setPreference(MNodeCacheSetupInfo::kWantToCacheByDefault,
        MPlug(thisMObject(), attributes_.showShape).asBool());
}

namespace bdUtilNodes::deformableFocus {

const MString typeName("bdCtrlShp_DeformableFocusBoundingBox");
const MTypeId typeId(0x00142761);
const MString drawClassification("drawdb/geometry/bdCtrlShp_DeformableFocusBoundingBox");
const MString drawRegistrantId("bdCtrlShpDeformableFocusBoundingBoxGeometryOverride");

using Base = deform::PlanarDeformationNode<BdCtrlShpFocusBoundingBoxNode>;

class Node final : public Base {
public:
    Node() : Base(deformableAttributes_) {}

    static MStatus initialize() {
        const auto status = initializeAttributes(deformableAttributes_, initializeMode);
        return status ? initializeInputs() : status;
    }

    MBoundingBox boundingBox() const override {
        auto bounds = preview().bounds;
        const auto revision = deformationRevision();
        if (hasIdentityDeformation(revision)) return bounds;
        const auto sample = readDeformation(revision);
        // 表示の有無によらず、変形した8頂点のローカル境界を返す。
        if (!sample.identity) bounds.transformUsing(sample.value);
        return bounds;
    }

    Geometry previewGeometry() const override {
        const auto base = preview();
        if (!base.visible) return geometry(base, nullptr);
        const auto revision = deformationRevision();
        const auto sample = readDeformation(revision);
        auto result = geometry(base, sample.identity ? nullptr : &sample.value);
        // 読み取り中に時刻や入力が変わった場合は、次の更新でもう一度評価する。
        if (sample.revision != revision) result.revision = 0;
        result.deformation = sample.revision;
        return result;
    }

private:
    std::uint64_t deformationStamp() const override { return deformationRevision(); }
    inline static Attributes deformableAttributes_;
};

void* creator() { return new Node; }
MStatus initialize() { return Node::initialize(); }

}  // namespace bdUtilNodes::deformableFocus
