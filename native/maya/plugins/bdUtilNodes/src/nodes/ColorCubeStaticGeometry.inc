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
    case StrokeStyle::AxisXY: return axisXY;
    case StrokeStyle::AxisXZ: return axisXZ;
    case StrokeStyle::AxisYZ: return axisYZ;
    case StrokeStyle::AxisXYZ: return axisXYZ;
    case StrokeStyle::Template: return templated;
    default: return normal;
    }
}

class StaticMeshBuilder {
public:
    StaticMeshBuilder(StaticMesh& mesh, StaticMesh& lines, MBoundingBox& bounds,
        const cube::AdjustmentTransform& transform, StaticMesh* faces = nullptr)
        : mesh_(mesh), lines_(lines), faces_(faces ? *faces : mesh), bounds_(bounds), transform_(transform) {}

    bool appendFaces(const PartGeometry& geometry, bool useTemplate = false, bool forceDoubleSided = false) {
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
                if (forceDoubleSided || !part.singleSided) indices.insert(indices.end(), {first, third, second});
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
        if (&faces_ != &lines_) appendGroups(faces_, filledGroups_);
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
    StaticMesh& faces_;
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

PartGeometry bodySurface(const cube::FaceWarp& warp, bool corner) {
    PartBuilder builder(true);
    builder.singleSided = true;
    for (unsigned int group = 0; group < primaryGroupCount; ++group) {
        const auto range = fillMesh.groups[group];
        const auto style = corner || group == normal ? StrokeStyle::Normal : kAxisStyles[group - 1];
        for (unsigned int i = range.start; i < range.start + range.count; i += 3) {
            builder.triangle(bodyPoint(fillMesh.positions[fillMesh.indices[i]], warp),
                bodyPoint(fillMesh.positions[fillMesh.indices[i + 1]], warp),
                bodyPoint(fillMesh.positions[fillMesh.indices[i + 2]], warp), style);
        }
    }
    for (auto& part : builder.geometry.fillParts) orientSolidFill(part, MPoint::origin + warp.center);
    return std::move(builder.geometry);
}

struct CornerMarkers {
    PartGeometry faces;
    std::vector<OptionClipVolume> volumes;
};

CornerMarkers makeCornerMarkers(const cube::FaceWarp& warp, double width) {
    if (!std::isfinite(width) || width <= 0.0) return {};
    const auto tip = bodyPoint(Point{0.5f, 0.5f, 0.5f}, warp);
    std::array<double, 3> minimum;
    for (unsigned int axis = 0; axis < 3; ++axis) {
        Point opposite{0.5f, 0.5f, 0.5f};
        opposite[axis] = -0.5f;
        const auto length = (tip - bodyPoint(opposite, warp)).length();
        if (!std::isfinite(length)) return {};
        minimum[axis] = length <= width ? -0.5 : 0.5 - width / length;
    }

    CornerMarkers result;
    PartBuilder builder(true);
    builder.singleSided = true;
    for (unsigned int axis = 0; axis < 3; ++axis) {
        const unsigned int uAxis = (axis + 1) % 3, vAxis = (axis + 2) % 3;
        const std::array<MPoint, 4> square{
            cubeFacePoint(axis, 0.5, -0.5, -0.5), cubeFacePoint(axis, 0.5, 0.5, -0.5),
            cubeFacePoint(axis, 0.5, 0.5, 0.5), cubeFacePoint(axis, 0.5, -0.5, 0.5),
        };
        std::array<MPoint, 4> points;
        for (std::size_t i = 0; i < square.size(); ++i) {
            points[i] = bodyPoint(Point{static_cast<float>(square[i].x), static_cast<float>(square[i].y),
                static_cast<float>(square[i].z)}, warp);
        }
        const OptionClipVolume marker{{-nativeAxis(uAxis), -minimum[uAxis]}, {-nativeAxis(vAxis), -minimum[vAxis]}};
        for (const bool upperTriangle : {false, true}) {
            auto polygon = bodyTemplateInsidePolygon(upperTriangle
                ? std::vector<MPoint>{square[0], square[2], square[3]}
                : std::vector<MPoint>{square[0], square[1], square[2]}, marker);
            // ねじれた面でも本体の対角線を共有し、各マーカー片を同じ元三角面に置く。
            for (auto& point : polygon) {
                const double u = point[uAxis] + 0.5, v = point[vAxis] + 0.5;
                point = upperTriangle ? points[0] + (points[2] - points[0]) * u + (points[3] - points[0]) * (v - u)
                    : points[0] + (points[1] - points[0]) * (u - v) + (points[2] - points[0]) * v;
            }
            auto volume = optionPlanarVolume(polygon);
            if (volume.empty()) continue;
            builder.polygon(std::move(polygon), kAxisStyles[axis]);
            result.volumes.push_back(std::move(volume));
        }
    }
    result.faces = std::move(builder.geometry);
    for (auto& part : result.faces.fillParts) orientSolidFill(part, MPoint::origin + warp.center);
    return result;
}

const PartGeometry& cornerCanonicalSurface() {
    static const auto surface = [] {
        const cube::AdjustmentSettings adjustment;
        const double endpoints[3][2] = {{-0.5, 0.5}, {-0.5, 0.5}, {-0.5, 0.5}};
        return bodySurface(cube::FaceWarp(adjustment, endpoints), true);
    }();
    return surface;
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
    const MPoint (&corners)[cube::bodyVertexCount],
    const std::vector<OptionClipVolume>& volumes, const ShapeSettings& settings, bool fill) {
    if (settings.kind == ShapeKind::cornerCube) {
        for (unsigned int i = 0; i < cube::indexCount; i += 2) {
            appendBodyEdge(builder, {corners[cube::indices[i]], corners[cube::indices[i + 1]]}, normal,
                volumes, settings.templateSettings, fill, settings.fillBodyTemplate);
        }
        return;
    }
    for (unsigned int group = 0; group < primaryGroupCount; ++group) {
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
    const MPoint (&corners)[cube::bodyVertexCount], const MPoint (&fin)[cube::finVertexCount],
    const CornerMarkers& markers, bool fill) {
    const auto attachment = attachmentSettings(settings, fill);
    const auto heads = settings.part ? makeFixedCubePartHeads(attachment, *settings.part,
        surface, corners, !fill || !settings.wide) : OptionHeads{};
    const bool wide = settings.wide && settings.wideWidth > 1e-12;
    const auto& templates = settings.templateSettings;
    const bool drawBodyLines = !fill || (settings.wide && !wide);
    const auto* lineClips = &heads.volumes;
    std::vector<OptionClipVolume> allLineClips;
    if (drawBodyLines && !markers.volumes.empty()) {
        lineClips = &markers.volumes;
        if (!heads.volumes.empty()) {
            allLineClips = markers.volumes;
            allLineClips.insert(allLineClips.end(), heads.volumes.begin(), heads.volumes.end());
            lineClips = &allLineClips;
        }
    }
    const bool corner = settings.kind == ShapeKind::cornerCube;
    const auto* canonicalSurface = corner && wide ? &cornerCanonicalSurface() : nullptr;
    if (drawBodyLines) appendBodyLines(builder, warp, corners, *lineClips, settings, fill);
    if (fill && (!settings.wide || wide)) {
        auto body = wide ? makeFixedCubeWide(attachment, surface, settings.wideWidth, canonicalSurface) : surface;
        if (!markers.volumes.empty()) {
            body.strokes.clear();
            body.strokeStyles.clear();
            trimOptionGeometry(body, markers.volumes, true);
        }
        if (settings.part && settings.part->shape >= 6) trimOptionGeometry(body, heads.volumes, true);
        builder.appendFaces(body, settings.fillBodyTemplate);
    }
    if (fill) builder.appendFaces(heads.geometry, templates.part);
    else {
        if (wide) appendStrokes(builder, makeFixedCubeWide(attachment, surface, settings.wideWidth, canonicalSurface),
            *lineClips, false, templates.body ? &templates : nullptr);
        appendStrokes(builder, heads.geometry, {}, templates.part);
    }
    if (corner) {
        // Fill と共有する元の面は片面のまま、Line の角にだけ逆巻きのインデックスを加える
        if (heads.volumes.empty()) {
            builder.appendFaces(markers.faces, false, !fill);
        } else {
            auto visible = markers.faces;
            trimOptionGeometry(visible, heads.volumes, true);
            builder.appendFaces(visible, false, !fill);
        }
    }
    if (settings.fin) appendFin(builder, fin, fill, heads.volumes, templates.fin);
    if (settings.guideLine) appendGuides(builder, corners, heads.volumes, templates.guideLine);
    if (settings.offsetLine) {
        builder.appendTransformedLine(MPoint::origin, transform.point(MPoint::origin + warp.center),
            templates.offsetLine ? templated : normal);
    }
    builder.finish();
}

void buildColorAxisGeometry(StaticMeshBuilder& builder, const ShapeSettings& settings, bool fill) {
    const bool sphere = settings.kind == ShapeKind::sphere;
    auto source = fixedCubeSettings(settings.endpoints, settings.adjustment.faceScale, settings.axisSwap);
    source.shape = partPreset(sphere ? 46 : 45);
    source.firstAxis = settings.firstAxis;
    source.secondAxis = settings.secondAxis;
    source.fill = fill;
    // 球の幅0は Gallery と同じく塗り面のない大円表示にする。
    source.wide = settings.wide && std::isfinite(settings.wideWidth) && (sphere || settings.wideWidth > 2e-12);
    source.wideWidth = source.wide ? settings.wideWidth : 0.0;
    source.guideLine = settings.guideLine && (sphere || source.wide);
    source.showOffsetLine = settings.offsetLine;
    const auto& templates = settings.templateSettings;
    source.templateLine = fill ? settings.fillBodyTemplate : templates.body;
    source.templateLineRate = fill ? 1.0 : templates.rate;
    source.templateLineInvert = !fill && templates.invert;
    source.templateFill = fill && settings.fillBodyTemplate;
    source.partTemplate = templates.part;
    source.finTemplate = templates.fin;
    source.guideLineTemplate = templates.guideLine;
    applyPlanarShapeAdjustment(source, settings.adjustment);
    applyPartAndFinSettings(source, settings.part, settings.fin);
    normalizeShapeSettings(source);

    if (fill && source.size != 0.0 && source.rootSize != 0.0) {
        std::array<bool, 3> retained{};
        for (unsigned int axis = 0; axis < retained.size(); ++axis) {
            retained[axis] = source.scale[axis] != 0.0 && source.axisScale[axis] != 0.0 &&
                source.baseSpaceMinus[axis] != source.baseSpacePlus[axis];
        }
        const auto rank = std::count(retained.begin(), retained.end(), true);
        // 球は狭幅の Fill でも3本の大円を表示する。
        source.crossLineBodyFacesOnly = rank >= 2 && (!sphere || source.wide);
        source.crossLinePartFacesOnly = rank == 3;
        // Fin の幅と高さは、本体の XYZ とは別に選択された取付け軸に従う。
        const auto retainsAttachmentAxis = [&](const MVector& axis) {
            const auto direction = colorAttachmentVector(axis, source);
            return direction.x != 0.0 ? retained[0] : direction.y != 0.0 ? retained[1] : retained[2];
        };
        source.crossLineFinFacesOnly = retainsAttachmentAxis(MVector::xAxis) &&
            retainsAttachmentAxis(MVector::yAxis);
    }

    const auto shape = makeBaseGeometry(source);
    if (fill) builder.appendFaces(*shape);
    appendStrokes(builder, *shape);
    if (shape->offsetLine.length() == 2) {
        builder.appendTransformedLine(shape->offsetLine[0], shape->offsetLine[1], templates.offsetLine ? templated : normal);
    }
    builder.finish();
}

std::shared_ptr<const StaticGeometry> buildStaticGeometry(const ShapeSettings& settings) {
    auto geometry = std::make_shared<StaticGeometry>();
    if (settings.kind == ShapeKind::crossLine3Axis || settings.kind == ShapeKind::sphere) {
        const auto finiteInterval = [](const auto& interval) {
            return std::isfinite(interval[0]) && std::isfinite(interval[1]) &&
                std::isfinite(interval[1] - interval[0]);
        };
        if (!std::all_of(std::begin(settings.endpoints), std::end(settings.endpoints), finiteInterval)) {
            geometry->bounds.expand(MPoint::origin);
            return geometry;
        }
        const cube::AdjustmentSettings identity;
        const cube::AdjustmentTransform transform(identity, MVector::xAxis, MVector::yAxis, MVector::zAxis);
        StaticMeshBuilder line(geometry->line, geometry->line, geometry->bounds, transform);
        StaticMeshBuilder fill(geometry->fill, geometry->fillLines, geometry->bounds, transform);
        buildColorAxisGeometry(line, settings, false);
        buildColorAxisGeometry(fill, settings, true);
        if (geometry->line.positions.empty() && geometry->fill.positions.empty()) {
            const cube::FaceWarp warp(settings.adjustment, settings.endpoints);
            const cube::AdjustmentTransform adjustment(settings.adjustment, MVector::xAxis, MVector::yAxis, MVector::zAxis);
            line.includeInBounds(adjustment.point(MPoint::origin + warp.center));
        }
        return geometry;
    }

    const bool corner = settings.kind == ShapeKind::cornerCube;
    const cube::FaceWarp warp(settings.adjustment, settings.endpoints);
    const cube::AdjustmentTransform transform(settings.adjustment, MVector::xAxis, MVector::yAxis, MVector::zAxis);
    StaticMeshBuilder line(geometry->line, geometry->line, geometry->bounds, transform,
        corner ? &geometry->lineFaces : nullptr);
    StaticMeshBuilder fill(geometry->fill, geometry->fillLines, geometry->bounds, transform);
    MPoint corners[cube::bodyVertexCount];
    for (unsigned int i = 0; i < cube::bodyVertexCount; ++i) {
        const auto& point = cube::vertices[i];
        corners[i] = bodyPoint({point[0], point[1], point[2]}, warp);
        line.includeInBounds(transform.point(corners[i]));
    }
    MPoint fin[cube::finVertexCount];
    if (settings.fin) finPositions(settings, fin);
    const auto surface = bodySurface(warp, corner);
    const auto markers = corner ? makeCornerMarkers(warp, settings.cornerWidth) : CornerMarkers{};
    buildMode(line, settings, warp, transform, surface, corners, fin, markers, false);
    buildMode(fill, settings, warp, transform, surface, corners, fin, markers, true);
    if (geometry->line.positions.empty() && geometry->fill.positions.empty()) {
        // 幅と高さが全て0のシェイプにはフォーカス位置を残す。
        line.includeInBounds(transform.point(MPoint::origin + warp.center));
    }
    return geometry;
}

}  // namespace

std::shared_ptr<const StaticGeometry> makeStaticGeometry(const ShapeSettings& settings) {
    return settings.isDefault() ? nullptr : buildStaticGeometry(settings);
}

const StaticGeometry& cornerStockGeometry() {
    static const auto geometry = [] {
        ShapeSettings settings;
        settings.kind = ShapeKind::cornerCube;
        return buildStaticGeometry(settings);
    }();
    return *geometry;
}

const StaticGeometry& crossLine3AxisStockGeometry() {
    static const auto geometry = [] {
        ShapeSettings settings;
        settings.kind = ShapeKind::crossLine3Axis;
        return buildStaticGeometry(settings);
    }();
    return *geometry;
}

const StaticGeometry& sphereStockGeometry() {
    static const auto geometry = [] {
        ShapeSettings settings;
        settings.kind = ShapeKind::sphere;
        return buildStaticGeometry(settings);
    }();
    return *geometry;
}

}  // namespace bdUtilNodes::colorCube::detail
