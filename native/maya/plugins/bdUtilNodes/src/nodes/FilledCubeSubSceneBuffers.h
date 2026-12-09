#pragma once

#include "bdUtilNodes/draw/FilledCubeDraw.h"

#include <maya/MHWGeometry.h>
#include <maya/MViewport2Renderer.h>

namespace bdUtilNodes::filledCube::subScene {

struct Buffers {
    MHWRender::MRenderer* renderer;
    const MHWRender::MShaderManager* manager;
    MHWRender::DrawAPI api;
    MHWRender::MVertexBuffer vertices;
    MHWRender::MIndexBuffer faces{MHWRender::MGeometry::kUnsignedInt32};
    MHWRender::MIndexBuffer edges{MHWRender::MGeometry::kUnsignedInt32};
    std::unique_ptr<MHWRender::MIndexBuffer> templateFaces;
    std::unique_ptr<MHWRender::MIndexBuffer> templateEdges;
    std::shared_ptr<const ShapeGeometry> geometry;

    explicit Buffers(MHWRender::MRenderer* value, std::shared_ptr<const ShapeGeometry> shape = {});

    bool matches(MHWRender::MRenderer* value) const {
        return value && value == renderer && value->getShaderManager() == manager && value->drawAPI() == api;
    }

    bool initialize();

private:
    bool initializeShape();
    static bool upload(MHWRender::MIndexBuffer& buffer, const unsigned int* source, unsigned int count);
};

std::shared_ptr<Buffers> buffersFor(MHWRender::MRenderer* renderer,
    const std::shared_ptr<const ShapeGeometry>& geometry);

}
