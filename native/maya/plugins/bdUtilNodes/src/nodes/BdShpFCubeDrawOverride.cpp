#include "bdUtilNodes/nodes/BdShpFCubeNode.h"
#include "bdUtilNodes/draw/FixedCubeGeometry.h"

#include <cmath>

#include <maya/MAnimControl.h>
#include <maya/MFrameContext.h>
#include <maya/MHWGeometry.h>
#include <maya/MPointArray.h>
#include <maya/MPxDrawOverride.h>
#include <maya/MUIDrawManager.h>
#include <maya/MUintArray.h>
#include <maya/MUserData.h>

namespace bdUtilNodes::filledCube {
namespace {
using namespace MHWRender;

struct CubeDrawData final : MUserData {
    CubeDrawData() : edges(fixedCube::indices, 24) {
        points.setLength(fixedCube::bodyVertexCount);
        for (unsigned int i = 0; i < fixedCube::bodyVertexCount; ++i) {
            const auto& p = fixedCube::vertices[i];
            points[i] = MPoint(p[0], p[1], p[2]);
        }
    }

    void updateFacing(const MMatrix& toView, bool perspective) {
        if (facingReady && toView == lastView && perspective == lastPerspective) return;
        MPoint transformed[fixedCube::bodyVertexCount];
        for (unsigned int i = 0; i < fixedCube::bodyVertexCount; ++i) transformed[i] = points[i] * toView;
        const double parity = toView.det3x3() < 0.0 ? -1.0 : 1.0;
        faces.setLength(36);
        unsigned int count = 0;
        // 各四角面の2三角形は固定 Cube とそのアフィン変換では常に同じ向きになる。
        for (unsigned int i = 0; i < 36; i += 6) {
            const auto& a = transformed[triangles[i]];
            const auto& b = transformed[triangles[i + 1]];
            const auto& c = transformed[triangles[i + 2]];
            const auto camera = perspective ? MPoint::origin - a : MVector(0, 0, 1);
            if ((((b - a) ^ (c - a)) * camera) * parity <= 0.0) continue;
            for (unsigned int j = 0; j < 6; ++j) faces[count++] = triangles[i + j];
        }
        faces.setLength(count);
        lastView = toView;
        lastPerspective = perspective;
        facingReady = true;
    }

    MPointArray points;
    MUintArray edges;
    MUintArray faces;
    MMatrix lastView;
    bool lastPerspective = false;
    bool facingReady = false;
    bool drawEdges = false;
    DisplayState display{};
};

class FilledCubeDraw final : public MPxDrawOverride {
public:
    explicit FilledCubeDraw(const MObject& object)
        : MPxDrawOverride(object, nullptr, true), node_(object), deformable_(hasDeformMatrix(object)) {}

    DrawAPI supportedDrawAPIs() const override { return kOpenGL | kOpenGLCoreProfile | kDirectX11; }
    bool hasUIDrawables() const override { return true; }
    bool isBounded(const MDagPath&, const MDagPath&) const override { return true; }
    MBoundingBox boundingBox(const MDagPath&, const MDagPath&) const override { return bounds(MMatrix::identity); }

    MMatrix transform(const MDagPath& path, const MDagPath&) const override {
        const auto world = path.inclusiveMatrix();
        return deformable_ ? localMatrix(node_) * world : world;
    }

    MUserData* prepareForDraw(const MDagPath& path, const MDagPath& camera,
                              const MFrameContext& frame, MUserData* oldData) override {
        auto* data = oldData ? static_cast<CubeDrawData*>(oldData) : new CubeDrawData();
        const auto style = frame.getDisplayStyle();
        data->display = displayState(path, (style & MFrameContext::kSelectionHighlighting) != 0);
        if (data->display.hideOnPlayback && MAnimControl::isPlaying()) data->display.visible = false;
        data->drawEdges = usesWireEdges() && (style & MFrameContext::kWireFrame) &&
            !(style & (MFrameContext::kGouraudShaded | MFrameContext::kFlatShaded | MFrameContext::kTextured));
        if (data->display.visible && !data->drawEdges) {
            MStatus viewStatus, projectionStatus;
            const auto view = frame.getMatrix(MFrameContext::kViewMtx, &viewStatus);
            const auto projection = frame.getMatrix(MFrameContext::kProjectionMtx, &projectionStatus);
            if (viewStatus && projectionStatus)
                data->updateFacing(transform(path, camera) * view, std::abs(projection[3][3]) < 1e-12);
            else
                data->display.visible = false;
        }
        return data;
    }

    void addUIDrawables(const MDagPath&, MUIDrawManager& draw, const MFrameContext& frame,
                        const MUserData* userData) override {
        const auto* data = static_cast<const CubeDrawData*>(userData);
        if (!data || !data->display.visible || (frame.objectTypeExclusions() & MFrameContext::kExcludePluginShapes) ||
            (frame.getDisplayStyle() & MFrameContext::kBoundingBox)) return;
        const auto& indices = data->drawEdges ? data->edges : data->faces;
        if (!indices.length()) return;
        draw.beginDrawable(data->display.selectable ? MUIDrawManager::kSelectable : MUIDrawManager::kNonSelectable);
        draw.setColor(data->display.color);
        draw.setPaintStyle(MUIDrawManager::kFlat);
        draw.setDepthPriority(data->drawEdges ? MRenderItem::sDormantWireDepthPriority
                                             : MRenderItem::sDormantFilledDepthPriority);
        draw.mesh(data->drawEdges ? MUIDrawManager::kLines : MUIDrawManager::kTriangles,
                  data->points, nullptr, nullptr, &indices);
        draw.endDrawable();
    }

private:
    MObject node_;
    bool deformable_;
};
}

MHWRender::MPxDrawOverride* createDrawOverride(const MObject& object) {
    return new FilledCubeDraw(object);
}
}
