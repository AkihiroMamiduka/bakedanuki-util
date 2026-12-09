#pragma once

#include <cstdint>
#include <memory>
#include <vector>
#include <maya/MBoundingBox.h>
#include <maya/MColor.h>
#include <maya/MDagPath.h>
#include <maya/MHWGeometryUtilities.h>
#include <maya/MPoint.h>

namespace MHWRender {
class MRenderItem;
}

namespace bdUtilNodes::filledCube {

inline constexpr unsigned int triangles[] = {
    1, 2, 6, 1, 6, 5, 4, 7, 3, 4, 3, 0,
    3, 7, 6, 3, 6, 2, 4, 0, 1, 4, 1, 5,
    4, 5, 6, 4, 6, 7, 1, 0, 3, 1, 3, 2,
};

struct DisplayState {
    MColor color;
    bool visible;
    bool selectable;
    bool hideOnPlayback;
};

struct ShapeGeometry {
    std::vector<MPoint> vertices;
    std::vector<unsigned int> triangles;
    std::vector<unsigned int> lines;
    std::vector<unsigned int> templateTriangles;
    std::vector<unsigned int> templateLines;
    MBoundingBox box;
};

struct ShapeSample {
    std::uint64_t revision = 0;
    std::shared_ptr<const ShapeGeometry> geometry;
};

#ifdef BD_FILLED_CUBE_RESEARCH
bool usesWireEdges();
#else
inline constexpr bool usesWireEdges() { return false; }
#endif

DisplayState displayState(const MDagPath&, bool highlighting);
DisplayState displayState(const MDagPath&, bool highlighting, MHWRender::DisplayStatus status);
void configureItem(MHWRender::MRenderItem&, bool edges);
bool setItemShader(MHWRender::MRenderItem&, const MColor&, bool edges, bool mirrored,
    const MColor* dormantColor = nullptr, float lineWidth = 1.0f);
bool setItemCPVShader(MHWRender::MRenderItem&, bool edges, bool mirrored, bool dagGeometry);
void cleanupShaders();
bool drawStatesReadyForUnload();
void cleanupSubSceneResources();

}
