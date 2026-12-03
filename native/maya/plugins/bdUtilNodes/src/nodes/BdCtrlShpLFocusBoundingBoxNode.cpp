#include "bdUtilNodes/nodes/BdCtrlShpLFocusBoundingBoxNode.h"
#include "bdUtilNodes/draw/FixedCubeGeometry.h"
#include "bdUtilNodes/nodes/FixedCubeBaseSpace.h"
#include "bdUtilNodes/nodes/LocatorChannelBox.h"

#include <maya/MFnAttribute.h>
#include <maya/MFnDependencyNode.h>
#include <maya/MFnNumericAttribute.h>
#include <maya/MNodeCacheSetupInfo.h>
#include <maya/MObjectArray.h>
#include <maya/MPlug.h>
#include <maya/MViewport2Renderer.h>

const MString BdCtrlShpLFocusBoundingBoxNode::typeName("bdCtrlShpL_FocusBoundingBox");
const MTypeId BdCtrlShpLFocusBoundingBoxNode::typeId(0x00142721);
const MString BdCtrlShpLFocusBoundingBoxNode::drawClassification("drawdb/geometry/bdCtrlShpL_FocusBoundingBox");
const MString BdCtrlShpLFocusBoundingBoxNode::drawRegistrantId("bdCtrlShpLFocusBoundingBoxGeometryOverride");

MObject BdCtrlShpLFocusBoundingBoxNode::showShape;
bdUtilNodes::fixedCube::BaseSpaceAttributes BdCtrlShpLFocusBoundingBoxNode::baseSpace;

BdCtrlShpLFocusBoundingBoxNode::BdCtrlShpLFocusBoundingBoxNode() {
    preview_.bounds = bdUtilNodes::fixedCube::bounds();
    preview_.revision = previewRevision_.load(std::memory_order_relaxed);
}

void* BdCtrlShpLFocusBoundingBoxNode::creator() {
    return new BdCtrlShpLFocusBoundingBoxNode;
}

void BdCtrlShpLFocusBoundingBoxNode::postConstructor() {
    MPxLocatorNode::postConstructor();
    const auto node = thisMObject();
    bdUtilNodes::hideLocatorPositionAndScale(node);

    MStatus status;
    auto overrideEnabled = MFnDependencyNode(node).findPlug("overrideEnabled", false, &status);
    if (status) status = overrideEnabled.setBool(false);
    if (status) status = overrideEnabled.setLocked(true);
    if (!status) status.perror("Failed to set the focus bounding shape drawing override default");
}

void BdCtrlShpLFocusBoundingBoxNode::copyInternalData(MPxNode* source) {
    MPxLocatorNode::copyInternalData(source);
    // Maya がコピーした入力値で、初期化済みの境界を作り直す。
    previewRevision_.fetch_add(1, std::memory_order_release);
}

MStatus BdCtrlShpLFocusBoundingBoxNode::initialize() {
    MStatus status;
    MFnNumericAttribute numericFn;
    showShape = numericFn.create("showShape", "ss", MFnNumericData::kBoolean, false, &status);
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

bool BdCtrlShpLFocusBoundingBoxNode::isPreviewAttribute(const MObject& attribute) {
    return attribute == showShape || baseSpace.contains(attribute);
}

bool BdCtrlShpLFocusBoundingBoxNode::setInternalValue(const MPlug& plug, const MDataHandle& data) {
    const auto attribute = plug.attribute();
    if (isPreviewAttribute(attribute)) {
        dirtyPreview(attribute == showShape);
        // Maya に値の保存を委ね、編集後の再描画だけを要求する。
        return false;
    }
    return MPxLocatorNode::setInternalValue(plug, data);
}

MStatus BdCtrlShpLFocusBoundingBoxNode::legalConnection(
    const MPlug& plug, const MPlug& otherPlug, bool asSrc, bool& isLegal
) const {
    if (!asSrc && isPreviewAttribute(plug.attribute())) {
        isLegal = false;
        return MS::kSuccess;
    }
    return MPxLocatorNode::legalConnection(plug, otherPlug, asSrc, isLegal);
}

void BdCtrlShpLFocusBoundingBoxNode::dirtyPreview(bool topologyChanged) {
    previewRevision_.fetch_add(1, std::memory_order_release);
    MHWRender::MRenderer::setGeometryDrawDirty(thisMObject(), topologyChanged);
}

BdCtrlShpLFocusBoundingBoxNode::Preview BdCtrlShpLFocusBoundingBoxNode::preview() const {
    std::unique_lock<std::mutex> lock(previewMutex_);
    const auto revision = previewRevision_.load(std::memory_order_acquire);
    if (preview_.revision == revision) return preview_;
    const auto previous = preview_;
    // DG 評価が境界を問い合わせても、同じキャッシュロックを待たせない。
    lock.unlock();

    MStatus status;
    const auto object = thisMObject();
    const bool visible = MPlug(object, showShape).asBool(&status);
    if (!status) return previous;

    short first, second;
    double endpoints[3][2];
    if (!baseSpace.read(object, first, second, endpoints)) return previous;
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

BdCtrlShpLFocusBoundingBoxNode::Geometry BdCtrlShpLFocusBoundingBoxNode::previewGeometry() const {
    const auto base = preview();
    Geometry geometry;
    geometry.visible = base.visible;
    geometry.revision = base.revision;
    if (!base.visible) return geometry;

    geometry.bounds = base.bounds;
    const auto lower = base.bounds.min();
    const auto upper = base.bounds.max();
    for (unsigned int index = 0; index < VertexCount; ++index) {
        const auto& unit = bdUtilNodes::fixedCube::vertices[index];
        const MPoint point(unit[0] < 0 ? lower.x : upper.x, unit[1] < 0 ? lower.y : upper.y,
            unit[2] < 0 ? lower.z : upper.z);
        for (unsigned int axis = 0; axis < 3; ++axis) {
            geometry.vertices[index][axis] = static_cast<float>(point[axis]);
        }
    }
    return geometry;
}

bool BdCtrlShpLFocusBoundingBoxNode::isBounded() const {
    return true;
}

MBoundingBox BdCtrlShpLFocusBoundingBoxNode::boundingBox() const {
    return preview().bounds;
}

bool BdCtrlShpLFocusBoundingBoxNode::excludeAsLocator() const {
    return false;
}

void BdCtrlShpLFocusBoundingBoxNode::getCacheSetup(
    const MEvaluationNode& evalNode,
    MNodeCacheDisablingInfo& disablingInfo,
    MNodeCacheSetupInfo& cacheSetupInfo,
    MObjectArray& monitoredAttributes
) const {
    MPxLocatorNode::getCacheSetup(evalNode, disablingInfo, cacheSetupInfo, monitoredAttributes);
    // プレビュー表示中は、キャッシュから親の姿勢を復元するフレームでも描画更新する。
    monitoredAttributes.append(showShape);
    cacheSetupInfo.setPreference(MNodeCacheSetupInfo::kWantToCacheByDefault,
        MPlug(thisMObject(), showShape).asBool());
}
