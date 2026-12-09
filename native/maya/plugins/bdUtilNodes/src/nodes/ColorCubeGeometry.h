#pragma once

#include <array>

namespace bdUtilNodes::colorCube::detail {

using Point = std::array<float, 3>;
enum Group : unsigned int { normal, axisX, axisY, axisZ, axisXY, axisXZ, axisYZ, axisXYZ, groupCount,
    templated = groupCount };
inline constexpr unsigned int primaryGroupCount = axisZ + 1;

constexpr Point axisColor(unsigned int group) {
    constexpr Point colors[] = {
        {1.0f, 0.0f, 0.0f}, {0.0f, 1.0f, 0.0f}, {0.0f, 0.0f, 1.0f},
        {1.0f, 1.0f, 0.0f}, {1.0f, 0.0f, 1.0f}, {0.0f, 1.0f, 1.0f}, {1.0f, 1.0f, 1.0f},
    };
    return colors[group - axisX];
}

struct IndexRange {
    unsigned int start = 0;
    unsigned int count = 0;
};

struct Mesh {
    std::array<Point, 24> positions{};
    unsigned int positionCount = 0;
    std::array<unsigned int, 36> indices{};
    std::array<IndexRange, groupCount> groups{};
};

constexpr Point facePoint(unsigned int axis, float position, float u, float v) {
    Point point{};
    point[axis] = position;
    point[(axis + 1) % 3] = u;
    point[(axis + 2) % 3] = v;
    return point;
}

template<unsigned int Count>
constexpr void appendIndices(Mesh& mesh, Group group, unsigned int first, const unsigned int (&indices)[Count]) {
    auto& range = mesh.groups[group];
    for (auto index : indices) mesh.indices[range.start + range.count++] = first + index;
}

constexpr unsigned int appendRect(Mesh& mesh, unsigned int axis, float side, float extent) {
    const auto first = mesh.positionCount;
    mesh.positions[mesh.positionCount++] = facePoint(axis, side, -extent, -extent);
    mesh.positions[mesh.positionCount++] = facePoint(axis, side, extent, -extent);
    mesh.positions[mesh.positionCount++] = facePoint(axis, side, extent, extent);
    mesh.positions[mesh.positionCount++] = facePoint(axis, side, -extent, extent);
    return first;
}

constexpr Mesh makeLineMesh() {
    constexpr unsigned int cornerEdges[] = {0, 1, 0, 2, 0, 3};
    constexpr unsigned int rectEdges[] = {0, 1, 1, 2, 2, 3, 3, 0};
    Mesh mesh;
    mesh.positions[mesh.positionCount++] = {-0.5f, -0.5f, -0.5f};
    for (unsigned int axis = 0; axis < 3; ++axis)
        mesh.positions[mesh.positionCount++] = facePoint(axis, 0.5f, -0.5f, -0.5f);
    appendIndices(mesh, normal, 0, cornerEdges);
    for (unsigned int axis = 0; axis < 3; ++axis) {
        const auto group = static_cast<Group>(axisX + axis);
        mesh.groups[group].start = 6 + 8 * axis;
        appendIndices(mesh, group, appendRect(mesh, axis, 0.5f, 0.495f), rectEdges);
    }
    return mesh;
}

constexpr Mesh makeFillMesh() {
    constexpr unsigned int negativeFaces[] = {0, 2, 1, 0, 3, 2};
    constexpr unsigned int positiveFaces[] = {0, 1, 2, 0, 2, 3};
    Mesh mesh;
    for (unsigned int axis = 0; axis < 3; ++axis)
        appendIndices(mesh, normal, appendRect(mesh, axis, -0.5f, 0.5f), negativeFaces);
    for (unsigned int axis = 0; axis < 3; ++axis) {
        const auto group = static_cast<Group>(axisX + axis);
        mesh.groups[group].start = 18 + 6 * axis;
        appendIndices(mesh, group, appendRect(mesh, axis, 0.5f, 0.5f), positiveFaces);
    }
    return mesh;
}

inline constexpr Mesh lineMesh = makeLineMesh();
inline constexpr Mesh fillMesh = makeFillMesh();

constexpr const Mesh& mesh(bool fill) { return fill ? fillMesh : lineMesh; }

}
