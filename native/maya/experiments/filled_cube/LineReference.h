#pragma once

#include "bdUtilNodes/draw/FixedCubeGeometry.h"
#include "bdUtilNodes/nodes/BdShpFCubeNode.h"

#include <cstdlib>
#include <cstring>
#include <iterator>
#include <maya/MShaderManager.h>

namespace bdUtilNodes::lineReference {
enum class Mode { line, triangles, cull };

inline Mode mode() {
    static const auto value = [] {
        char setting[16]{};
        std::size_t size = 0;
        if (getenv_s(&size, setting, sizeof(setting), "BD_FILLED_CUBE_L_REFERENCE") == 0 && size) {
            if (std::strcmp(setting, "Triangles") == 0) return Mode::triangles;
            if (std::strcmp(setting, "Cull") == 0) return Mode::cull;
        }
        return Mode::line;
    }();
    return value;
}

inline unsigned int indexCount(const fixedCube::Geometry& geometry) {
    return mode() == Mode::line ? fixedCube::drawIndexCount(geometry) :
        static_cast<unsigned int>(std::size(filledCube::triangles));
}

inline void writeIndices(const fixedCube::Geometry& geometry, void* destination) {
    if (mode() == Mode::line) fixedCube::writeDrawIndices(geometry, destination);
    else std::memcpy(destination, filledCube::triangles, sizeof(filledCube::triangles));
}

// 表示用の別頂点列を生成する L 独自の Part や Wide でも、面の index は本体の8頂点を参照する。
inline bool needsBodyVertices(const fixedCube::Geometry& geometry) {
    return mode() != Mode::line && geometry.indexedLines();
}

void beginCull(MHWRender::MDrawContext&, const MHWRender::MRenderItemList&, MHWRender::MShaderInstance*);
void endCull(MHWRender::MDrawContext&, const MHWRender::MRenderItemList&, MHWRender::MShaderInstance*);

template<MHWRender::MShaderInstance::DrawCallback color, bool restore>
void cullAndColor(MHWRender::MDrawContext& context, const MHWRender::MRenderItemList& items,
    MHWRender::MShaderInstance* shader) {
    if constexpr (restore) endCull(context, items, shader);
    if constexpr (color != nullptr) color(context, items, shader);
    if constexpr (!restore) beginCull(context, items, shader);
}
}
