#include "ColorCubeAttributes.h"
#include "ColorCubeStaticGeometry.h"

namespace bdUtilNodes::colorCube::detail {
namespace {

namespace cube = bdUtilNodes::fixedCube;
using GroupIndices = std::array<std::vector<unsigned int>, groupCount + 1>;

Group colorGroup(StrokeStyle style) {
    switch (style) {
    case StrokeStyle::AxisX: return axisX;
    case StrokeStyle::AxisY: return axisY;
    case StrokeStyle::AxisZ: return axisZ;
    default: return normal;
    }
}

class StaticMeshBuilder {
public:
    StaticMeshBuilder(StaticMesh& mesh, StaticMesh& lines, MBoundingBox& bounds,
        const cube::AdjustmentTransform& transform)
        : mesh_(mesh), lines_(lines), bounds_(bounds), transform_(transform) {}

    bool appendFaces(const PartGeometry& geometry, bool useTemplate = false) {
        bool hasFaces = false;
        for (const auto& part : geometry.fillParts) {
            const auto group = useTemplate ? templated : colorGroup(part.style);
            auto& indices = filledGroups_[group];
            for (unsigned int i = 0; i + 2 < part.triangles.length(); i += 3) {
                const auto a = transform_.point(part.triangles[i]);
                const auto b = transform_.point(part.triangles[i + 1]);
                const auto c = transform_.point(part.triangles[i + 2]);
                if (!valid(a) || !valid(b) || !valid(c) || ((b - a) ^ (c - a)).length() == 0.0) continue;
                const auto first = vertex(a, group), second = vertex(b, group), third = vertex(c, group);
                indices.insert(indices.end(), {first, second, third});
                if (!part.singleSided) indices.insert(indices.end(), {first, third, second});
                hasFaces = true;
            }
        }
        return hasFaces;
    }

    void appendLine(const OptionSegment& segment, Group group) {
        appendTransformedLine(transform_.point(segment[0]), transform_.point(segment[1]), group);
    }

    void appendTransformedLine(const MPoint& a, const MPoint& b, Group group) {
        if (!valid(a) || !valid(b) || a == b) return;
        auto& indices = lineGroups_[group];
        indices.insert(indices.end(), {vertex(a, group), vertex(b, group)});
    }

    void includeInBounds(const MPoint& point) {
        if (valid(point)) bounds_.expand(point);
    }

    void finish() {
        if (&mesh_ != &lines_) appendGroups(mesh_, filledGroups_);
        appendGroups(lines_, lineGroups_);
    }

private:
    static bool valid(const MPoint& point) {
        constexpr auto limit = std::numeric_limits<float>::max();
        return std::abs(point.x) <= limit && std::abs(point.y) <= limit && std::abs(point.z) <= limit;
    }

    static void appendGroups(StaticMesh& mesh, const GroupIndices& groups) {
        for (unsigned int group = 0; group < groupCount; ++group) {
            const auto& values = groups[group];
            mesh.groups[group] = {
                static_cast<unsigned int>(mesh.indices.size()), static_cast<unsigned int>(values.size())};
            mesh.indices.insert(mesh.indices.end(), values.begin(), values.end());
        }
        const auto& values = groups[templated];
        mesh.templateRange = {
            static_cast<unsigned int>(mesh.indices.size()), static_cast<unsigned int>(values.size())};
        mesh.indices.insert(mesh.indices.end(), values.begin(), values.end());
    }

    unsigned int vertex(const MPoint& point, Group group) {
        auto& lookup = vertices_[group];
        const auto entry = lookup.emplace(drawPointBits(point), static_cast<unsigned int>(mesh_.positions.size()));
        if (entry.second) {
            mesh_.positions.push_back({static_cast<float>(point.x), static_cast<float>(point.y), static_cast<float>(point.z)});
            bounds_.expand(point);
        }
        return entry.first->second;
    }

    StaticMesh& mesh_;
    StaticMesh& lines_;
    MBoundingBox& bounds_;
    const cube::AdjustmentTransform& transform_;
    std::array<std::unordered_map<DrawPointBits, unsigned int, DrawPointBitsHash>, groupCount + 1> vertices_;
    GroupIndices filledGroups_;
    GroupIndices lineGroups_;
};

MPoint bodyPoint(const Point& point, const cube::FaceWarp& warp) {
    auto source = MPoint::origin + warp.center;
    for (unsigned int axis = 0; axis < 3; ++axis) source[axis] += point[axis] * warp.span[axis];
    return warp.point(source);
}

PartGeometry bodySurface(const cube::FaceWarp& warp) {
    PartBuilder builder(true);
    builder.singleSided = true;
    for (unsigned int group = 0; group < groupCount; ++group) {
        const auto range = fillMesh.groups[group];
        const auto style = group == normal ? StrokeStyle::Normal : kAxisStyles[group - 1];
        for (unsigned int i = range.start; i < range.start + range.count; i += 3) {
            builder.triangle(bodyPoint(fillMesh.positions[fillMesh.indices[i]], warp),
                bodyPoint(fillMesh.positions[fillMesh.indices[i + 1]], warp),
                bodyPoint(fillMesh.positions[fillMesh.indices[i + 2]], warp), style);
        }
    }
    for (auto& part : builder.geometry.fillParts) orientSolidFill(part, MPoint::origin + warp.center);
    return std::move(builder.geometry);
}

::ShapeSettings attachmentSettings(const ShapeSettings& settings, bool fill) {
    auto result = fixedCubeSettings(settings.endpoints, settings.adjustment.faceScale, settings.axisSwap);
    result.shape = partPreset(50);
    result.fill = fill;
    result.attachmentFirstAxis = settings.firstAxis;
    result.attachmentSecondAxis = settings.secondAxis;
    return result;
}

void finPositions(const ShapeSettings& settings, MPoint (&points)[cube::finVertexCount]) {
    auto axes = resolveSignedShapeAxes(settings.firstAxis, settings.secondAxis);
    if (settings.axisSwap) std::swap(axes.first, axes.second);
    const auto first = axes.first.vector(), second = axes.second.vector(), third = first ^ second;
    const auto thirdAxis = 3U - axes.first.component - axes.second.component;
    const std::array<SignedShapeAxis, 3> basis{axes.first, axes.second, {thirdAxis, third[thirdAxis]}};
    double endpoints[3][2];
    cube::AdjustmentSettings facing;
    const cube::FaceWarp source(settings.adjustment, settings.endpoints);
    for (unsigned int axis = 0; axis < 3; ++axis) {
        const auto [component, sign] = basis[axis];
        const bool forward = sign > 0.0;
        endpoints[axis][0] = settings.endpoints[component][!forward] * sign;
        endpoints[axis][1] = settings.endpoints[component][forward] * sign;
        for (unsigned int along = 0; along < 3; ++along) {
            if (along == axis) continue;
            const auto ordinal = along < axis ? along : along - 1;
            facing.faceScale[axis * 4 + ordinal] = source.faceScale(component, basis[along].component, forward);
            facing.faceScale[axis * 4 + 2 + ordinal] = source.faceScale(component, basis[along].component, !forward);
        }
    }
    const cube::FaceWarp warp(facing, endpoints);
    cube::writeWarpedFinPositions(points, *settings.fin, warp, endpoints);
    for (auto& point : points) point = MPoint::origin + first * point.x + second * point.y + third * point.z;
}

void appendVisibleLine(StaticMeshBuilder& builder, const OptionSegment& segment, Group group,
    const std::vector<OptionClipVolume>& volumes, bool keepCoincident = false) {
    visitOutsideOptionSegments(segment, volumes, keepCoincident,
        [&](const auto& visible) { builder.appendLine(visible, group); });
}

void appendBodyEdge(StaticMeshBuilder& builder, const OptionSegment& segment, Group group,
    const std::vector<OptionClipVolume>& volumes, const controllerTemplate::Settings& settings,
    bool fill, bool fillBodyTemplate) {
    if (fill || !settings.body) {
        appendVisibleLine(builder, segment, fill && fillBodyTemplate ? templated : group, volumes);
        return;
    }
    const auto delta = segment[1] - segment[0];
    const auto boundary = settings.rate * 0.5;
    const std::array<MPoint, 4> points{segment[0], segment[0] + delta * boundary,
        segment[1] - delta * boundary, segment[1]};
    for (std::size_t index = 0; index + 1 < points.size(); ++index) {
        const bool useTemplate = (index != 1) != settings.invert;
        if (points[index] != points[index + 1])
            appendVisibleLine(builder, {points[index], points[index + 1]}, useTemplate ? templated : group, volumes);
    }
}

void appendStrokes(StaticMeshBuilder& builder, const PartGeometry& geometry,
    const std::vector<OptionClipVolume>& volumes = {}, bool useTemplate = false,
    const controllerTemplate::Settings* bodyTemplate = nullptr) {
    for (std::size_t i = 0; i < geometry.strokes.size(); ++i) {
        const auto group = useTemplate ? templated : colorGroup(geometry.strokeStyles[i]);
        const auto& stroke = geometry.strokes[i];
        for (unsigned int j = 1; j < stroke.length(); ++j) {
            const OptionSegment segment{stroke[j - 1], stroke[j]};
            if (bodyTemplate) appendBodyEdge(builder, segment, group, volumes, *bodyTemplate, false, false);
            else appendVisibleLine(builder, segment, group, volumes);
        }
    }
}

void appendBodyLines(StaticMeshBuilder& builder, const cube::FaceWarp& warp,
    const std::vector<OptionClipVolume>& volumes, const ShapeSettings& settings, bool fill) {
    for (unsigned int group = 0; group < groupCount; ++group) {
        const auto range = lineMesh.groups[group];
        for (unsigned int i = range.start; i < range.start + range.count; i += 2) {
            appendBodyEdge(builder, {bodyPoint(lineMesh.positions[lineMesh.indices[i]], warp),
                bodyPoint(lineMesh.positions[lineMesh.indices[i + 1]], warp)}, static_cast<Group>(group), volumes,
                settings.templateSettings, fill, settings.fillBodyTemplate);
        }
    }
}

void appendFin(StaticMeshBuilder& builder, const MPoint (&points)[cube::finVertexCount], bool fill,
    const std::vector<OptionClipVolume>& volumes, bool useTemplate) {
    if (fill) {
        PartBuilder surface(true);
        surface.quad(points[0], points[1], points[2], points[3]);
        const bool hadFaces = !surface.geometry.fillParts.empty();
        trimOptionGeometry(surface.geometry, volumes, true, true);
        const bool clipped = hadFaces && surface.geometry.fillParts.empty();
        if (builder.appendFaces(surface.geometry, useTemplate) || clipped) return;
    }
    for (unsigned int i = 0; i < cube::finIndexCount; i += 2) {
        const auto& a = points[cube::finIndices[i]], b = points[cube::finIndices[i + 1]];
        if (i == 4 && a == points[1] && b == points[0]) continue;
        appendVisibleLine(builder, {a, b}, useTemplate ? templated : normal, volumes, true);
    }
}

void appendGuides(StaticMeshBuilder& builder, const MPoint (&corners)[cube::bodyVertexCount],
    const std::vector<OptionClipVolume>& volumes, bool useTemplate) {
    const auto centers = fixedCubeFaceCenters(corners);
    for (unsigned int axis = 0; axis < 3; ++axis) {
        const auto& minus = centers[axis * 2];
        const auto& plus = centers[axis * 2 + 1];
        const auto center = minus + (plus - minus) * 0.5;
        appendVisibleLine(builder, {minus, center}, useTemplate ? templated : normal, volumes);
        appendVisibleLine(builder, {center, plus}, useTemplate ? templated : static_cast<Group>(axisX + axis), volumes);
    }
}

void buildMode(StaticMeshBuilder& builder, const ShapeSettings& settings, const cube::FaceWarp& warp,
    const cube::AdjustmentTransform& transform, const PartGeometry& surface,
    const MPoint (&corners)[cube::bodyVertexCount], const MPoint (&fin)[cube::finVertexCount], bool fill) {
    const auto attachment = attachmentSettings(settings, fill);
    const auto heads = settings.part ? makeFixedCubePartHeads(attachment, *settings.part,
        surface, corners, !fill || !settings.wide) : OptionHeads{};
    const bool wide = settings.wide && settings.wideWidth > 1e-12;
    const auto& templates = settings.templateSettings;
    if (!fill || (settings.wide && !wide)) appendBodyLines(builder, warp, heads.volumes, settings, fill);
    if (fill && (!settings.wide || wide)) {
        auto body = wide ? makeFixedCubeWide(attachment, surface, settings.wideWidth) : surface;
        if (settings.part && settings.part->shape >= 6) trimOptionGeometry(body, heads.volumes, true);
        builder.appendFaces(body, settings.fillBodyTemplate);
    }
    if (fill) builder.appendFaces(heads.geometry, templates.part);
    else {
        if (wide) appendStrokes(builder, makeFixedCubeWide(attachment, surface, settings.wideWidth), heads.volumes,
            false, templates.body ? &templates : nullptr);
        appendStrokes(builder, heads.geometry, {}, templates.part);
    }
    if (settings.fin) appendFin(builder, fin, fill, heads.volumes, templates.fin);
    if (settings.guideLine) appendGuides(builder, corners, heads.volumes, templates.guideLine);
    if (settings.offsetLine) {
        builder.appendTransformedLine(MPoint::origin, transform.point(MPoint::origin + warp.center),
            templates.offsetLine ? templated : normal);
    }
    builder.finish();
}

}  // namespace

std::shared_ptr<const StaticGeometry> makeStaticGeometry(const ShapeSettings& settings) {
    if (settings.isDefault()) return {};
    const cube::FaceWarp warp(settings.adjustment, settings.endpoints);
    const cube::AdjustmentTransform transform(settings.adjustment, MVector::xAxis, MVector::yAxis, MVector::zAxis);
    auto geometry = std::make_shared<StaticGeometry>();
    StaticMeshBuilder line(geometry->line, geometry->line, geometry->bounds, transform);
    StaticMeshBuilder fill(geometry->fill, geometry->fillLines, geometry->bounds, transform);
    MPoint corners[cube::bodyVertexCount];
    for (unsigned int i = 0; i < cube::bodyVertexCount; ++i) {
        const auto& point = cube::vertices[i];
        corners[i] = bodyPoint({point[0], point[1], point[2]}, warp);
        line.includeInBounds(transform.point(corners[i]));
    }
    MPoint fin[cube::finVertexCount];
    if (settings.fin) finPositions(settings, fin);
    const auto surface = bodySurface(warp);
    buildMode(line, settings, warp, transform, surface, corners, fin, false);
    buildMode(fill, settings, warp, transform, surface, corners, fin, true);
    if (geometry->line.positions.empty() && geometry->fill.positions.empty()) {
        // 幅と高さが全て0のシェイプにはフォーカス位置を残す。
        line.includeInBounds(transform.point(MPoint::origin + warp.center));
    }
    return geometry;
}

}  // namespace bdUtilNodes::colorCube::detail
