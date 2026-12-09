#pragma once

#include "ColorCubeGeometry.h"

#include <algorithm>
#include <optional>

#include <maya/MHWGeometry.h>

namespace bdUtilNodes::colorCube::detail {

struct MeshView {
    const Point* positions = nullptr;
    unsigned int positionCount = 0;
    const unsigned int* indices = nullptr;
    std::array<IndexRange, groupCount> groups{};
    IndexRange templateRange;
};

constexpr IndexRange rgbIndices(const MeshView& mesh) {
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

inline void writeAxisColors(float* values, const MeshView& mesh, unsigned int dimension) {
    for (unsigned int group = axisX; group < groupCount; ++group) {
        const auto range = mesh.groups[group];
        for (unsigned int index = range.start; index < range.start + range.count; ++index) {
            auto* color = values + mesh.indices[index] * dimension;
            for (unsigned int axis = 0; axis < 3; ++axis)
                color[axis] = group == axisX + axis ? 1.0f : 0.0f;
        }
    }
}

inline bool writeVertexColors(MHWRender::MVertexBuffer& buffer, const MeshView& mesh, unsigned int dimension,
    const MeshView& additional = {}) {
    auto* values = static_cast<float*>(buffer.acquire(mesh.positionCount, true));
    if (!values) return false;
    std::fill_n(values, mesh.positionCount * dimension, 1.0f);
    writeAxisColors(values, mesh, dimension);
    writeAxisColors(values, additional, dimension);
    buffer.commit(values);
    return true;
}

}
