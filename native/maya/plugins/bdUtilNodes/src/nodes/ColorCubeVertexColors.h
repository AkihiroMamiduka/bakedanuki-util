#pragma once

#include "ColorCubeGeometry.h"

#include <optional>

#include <maya/MHWGeometry.h>

namespace bdUtilNodes::colorCube::detail {

constexpr IndexRange rgbIndices(const Mesh& mesh) {
    const auto first = mesh.groups[axisX].start;
    const auto last = mesh.groups[axisZ];
    return {first, last.start + last.count - first};
}

inline bool isColorDescriptor(const MHWRender::MVertexBufferDescriptor& descriptor) {
    return descriptor.semantic() == MHWRender::MGeometry::kColor &&
        descriptor.dataType() == MHWRender::MGeometry::kFloat &&
        (descriptor.dimension() == 3 || descriptor.dimension() == 4);
}

inline std::optional<MHWRender::MVertexBufferDescriptor> cpvDescriptor(const MHWRender::MRenderItem& item) {
    const auto& descriptors = item.requiredVertexBuffers();
    for (int i = 0; i < descriptors.length(); ++i) {
        MHWRender::MVertexBufferDescriptor descriptor;
        if (descriptors.getDescriptor(i, descriptor) && isColorDescriptor(descriptor)) return descriptor;
    }
    return {};
}

inline bool writeVertexColors(MHWRender::MVertexBuffer& buffer, const Mesh& mesh, unsigned int dimension) {
    auto* values = static_cast<float*>(buffer.acquire(mesh.positionCount, true));
    if (!values) return false;
    for (unsigned int group = 0; group < groupCount; ++group) {
        const auto range = mesh.groups[group];
        for (unsigned int index = range.start; index < range.start + range.count; ++index) {
            auto* color = values + mesh.indices[index] * dimension;
            for (unsigned int axis = 0; axis < 3; ++axis)
                color[axis] = group == normal || group == axisX + axis ? 1.0f : 0.0f;
            if (dimension == 4) color[3] = 1.0f;
        }
    }
    buffer.commit(values);
    return true;
}

}
