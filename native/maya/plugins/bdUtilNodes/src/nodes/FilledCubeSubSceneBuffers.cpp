#include "FilledCubeSubSceneBuffers.h"
#include "bdUtilNodes/draw/FixedCubeGeometry.h"

#include <cstring>
#include <mutex>
#include <utility>

namespace bdUtilNodes::filledCube::subScene {
using namespace MHWRender;

Buffers::Buffers(MRenderer* value, std::shared_ptr<const ShapeGeometry> shape)
    : renderer(value), manager(value->getShaderManager()), api(value->drawAPI()),
      vertices(MVertexBufferDescriptor("", MGeometry::kPosition, MGeometry::kFloat, 3)),
      geometry(std::move(shape)) {}

bool Buffers::initialize() {
    if (geometry) return initializeShape();
    auto* positions = vertices.acquire(fixedCube::bodyVertexCount, true);
    if (!positions) return false;
    std::memcpy(positions, fixedCube::vertices, fixedCube::bodyVertexCount * 3 * sizeof(float));
    vertices.commit(positions);
    return upload(faces, triangles, 36) && (!usesWireEdges() || upload(edges, fixedCube::indices, 24));
}

bool Buffers::initializeShape() {
    const auto& shape = *geometry;
    if (shape.triangles.empty() && shape.lines.empty() &&
        shape.templateTriangles.empty() && shape.templateLines.empty()) return true;
    auto* storage = vertices.acquire(static_cast<unsigned int>(shape.vertices.size()), true);
    if (!storage) return false;
    auto* values = static_cast<float*>(storage);
    for (const auto& vertex : shape.vertices) {
        *values++ = static_cast<float>(vertex.x);
        *values++ = static_cast<float>(vertex.y);
        *values++ = static_cast<float>(vertex.z);
    }
    vertices.commit(storage);
    const auto addTemplate = [](const std::vector<unsigned int>& indices, std::unique_ptr<MIndexBuffer>& buffer) {
        if (indices.empty()) return true;
        buffer = std::make_unique<MIndexBuffer>(MGeometry::kUnsignedInt32);
        return upload(*buffer, indices.data(), static_cast<unsigned int>(indices.size()));
    };
    return (shape.triangles.empty() || upload(faces, shape.triangles.data(),
                static_cast<unsigned int>(shape.triangles.size()))) &&
        (shape.lines.empty() || upload(edges, shape.lines.data(), static_cast<unsigned int>(shape.lines.size()))) &&
        addTemplate(shape.templateTriangles, templateFaces) && addTemplate(shape.templateLines, templateEdges);
}

bool Buffers::upload(MIndexBuffer& buffer, const unsigned int* source, unsigned int count) {
    auto* indices = buffer.acquire(count, true);
    if (!indices) return false;
    std::memcpy(indices, source, count * sizeof(unsigned int));
    buffer.commit(indices);
    return true;
}

namespace {
std::weak_ptr<Buffers> sharedBuffers;
std::mutex buffersMutex;
}

std::shared_ptr<Buffers> buffersFor(MRenderer* renderer, const std::shared_ptr<const ShapeGeometry>& geometry) {
    if (!renderer || !renderer->getShaderManager()) return {};
    if (geometry) {
        auto buffers = std::make_shared<Buffers>(renderer, geometry);
        return buffers->initialize() ? buffers : nullptr;
    }
    const std::lock_guard<std::mutex> lock(buffersMutex);
    auto buffers = sharedBuffers.lock();
    if (buffers && buffers->matches(renderer)) return buffers;
    buffers = std::make_shared<Buffers>(renderer);
    if (!buffers->initialize()) return {};
    sharedBuffers = buffers;
    return buffers;
}

}

namespace bdUtilNodes::filledCube {

void cleanupSubSceneResources() {
    const std::lock_guard<std::mutex> lock(subScene::buffersMutex);
    subScene::sharedBuffers.reset();
}

}
