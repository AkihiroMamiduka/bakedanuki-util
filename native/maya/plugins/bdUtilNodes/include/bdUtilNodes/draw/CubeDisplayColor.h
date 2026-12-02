#pragma once

#include <maya/M3dView.h>
#include <maya/MDagPath.h>
#include <maya/MFnDagNode.h>
#include <maya/MHWGeometryUtilities.h>

namespace bdUtilNodes::cubeDisplay {
inline MColor withTransparency(MColor color, float transparency) {
    color.a = 1.0f - transparency;
    return color;
}

inline bool selected(MHWRender::DisplayStatus status) {
    return status == MHWRender::kActive || status == MHWRender::kLead ||
        status == MHWRender::kActiveComponent || status == MHWRender::kHilite;
}

inline MColor dormantNormalColor(const MDagPath& path, const MDAGDrawOverrideInfo& overrides,
                                 const MColor& fallback) {
    MStatus status;
    MFnDagNode dagNode(path, &status);
    if (!status) return fallback;
    MColor color = dagNode.dormantColor(&status);
    if (!status) return fallback;
    if (overrides.fOverrideEnabled) {
        // 同じ DAG パスで最初に有効な override が非選択色を決める。
        auto overridePath = path;
        while (overridePath.length() != 0) {
            MFnDagNode overrideNode(overridePath, &status);
            if (!status) break;
            const bool enabled = overrideNode.drawOverrideEnabled(&status);
            if (!status) break;
            if (enabled) {
                MColor overrideColor;
                if (overrideNode.drawOverrideColor(overrideColor, &status) && status) {
                    color = overrideColor;
                }
                break;
            }
            if (!overridePath.pop()) break;
        }
    }
    return color;
}

inline MColor wireColor(const MDagPath& path, MHWRender::DisplayStatus status,
                        MDAGDrawOverrideInfo::DrawOverrideDisplayType displayType,
                        const MDAGDrawOverrideInfo& overrides, bool highlighting) {
    MColor color;
    if (displayType == MDAGDrawOverrideInfo::kDisplayTypeTemplate) {
        color = M3dView::templateColor();
    } else if (displayType == MDAGDrawOverrideInfo::kDisplayTypeReference) {
        color = M3dView::referenceLayerColor();
    } else {
        color = MHWRender::MGeometryUtilities::wireframeColor(path);
        if (!highlighting && selected(status)) color = dormantNormalColor(path, overrides, color);
    }
    color.a = 1.0f;
    return color;
}
}
