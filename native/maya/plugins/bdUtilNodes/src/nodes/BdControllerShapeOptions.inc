// 本体と部品を独立した設定から作り、最後に共通座標で接合する。
struct OptionClipPlane {
    MVector normal;
    double distance;
    double value(const MPoint& point) const { return (point - MPoint::origin) * normal - distance; }
};

using OptionClipVolume = std::vector<OptionClipPlane>;

void addOptionClipPlane(OptionClipVolume& volume, MVector normal, const MPoint& point, const MPoint& inside) {
    if (normal.length() < 1e-12) return;
    normal.normalize();
    if ((inside - point) * normal > 0) normal = -normal;
    const double distance = (point - MPoint::origin) * normal;
    for (const auto& plane : volume) {
        if ((plane.normal - normal).length() < 1e-9 && std::abs(plane.distance - distance) < 1e-9) return;
    }
    volume.push_back({normal, distance});
}

OptionClipVolume optionPlanarVolume(const std::vector<MPoint>& points) {
    OptionClipVolume volume;
    if (points.size() < 3) return volume;
    MVector normal;
    MPoint center;
    for (std::size_t i = 0; i < points.size(); ++i) {
        normal += (points[i] - points[0]) ^ (points[(i + 1) % points.size()] - points[0]);
        center += (points[i] - MPoint::origin) / static_cast<double>(points.size());
    }
    if (normal.length() < 1e-12) return volume;
    normal.normalize();
    for (std::size_t i = 0; i < points.size(); ++i) {
        addOptionClipPlane(volume, (points[(i + 1) % points.size()] - points[i]) ^ normal, points[i], center);
    }
    const double distance = (points[0] - MPoint::origin) * normal;
    volume.push_back({normal, distance});
    volume.push_back({-normal, -distance});
    return volume;
}

PartPolygons outsideOptionVolume(std::vector<MPoint> polygon, const OptionClipVolume& volume, bool keepCoincident = false) {
    if (keepCoincident && polygon.size() >= 3) {
        const auto normal = (polygon[1] - polygon[0]) ^ (polygon[2] - polygon[0]);
        for (const auto& plane : volume) {
            if (normal * plane.normal <= 0) continue;
            if (std::all_of(polygon.begin(), polygon.end(), [&](const MPoint& p) { return std::abs(plane.value(p)) < 1e-10; })) return {std::move(polygon)};
        }
    }
    for (const auto& plane : volume) {
        bool outside = true;
        for (const auto& p : polygon) outside = outside && plane.value(p) > 1e-10;
        if (outside) return {std::move(polygon)};
    }
    PartPolygons result;
    for (const auto& plane : volume) {
        if (polygon.empty()) break;
        std::vector<MPoint> inside;
        std::vector<MPoint> outside;
        bool positive = false;
        for (std::size_t i = 0; i < polygon.size(); ++i) {
            const auto a = polygon[i];
            const auto b = polygon[(i + 1) % polygon.size()];
            double da = plane.value(a);
            double db = plane.value(b);
            if (std::abs(da) < 1e-10) da = 0;
            if (std::abs(db) < 1e-10) db = 0;
            positive = positive || da > 0;
            if (da <= 0) inside.push_back(a);
            if (da >= 0) outside.push_back(a);
            if ((da < 0 && db > 0) || (da > 0 && db < 0)) {
                const auto p = a + (b - a) * (da / (da - db));
                inside.push_back(p);
                outside.push_back(p);
            }
        }
        if (positive && outside.size() >= 3) result.push_back(std::move(outside));
        polygon = std::move(inside);
    }
    return result;
}

using OptionSegment = std::array<MPoint, 2>;

enum class CoincidentLines { Cut, Keep, KeepOnFirstPlane };

bool cutOptionSegment(const OptionSegment& segment, const OptionClipVolume& volume, CoincidentLines coincident,
    std::vector<OptionSegment>& outside) {
    if (coincident != CoincidentLines::Cut) {
        const auto end = coincident == CoincidentLines::KeepOnFirstPlane && !volume.empty()
            ? volume.begin() + 1 : volume.end();
        if (std::any_of(volume.begin(), end, [&](const OptionClipPlane& plane) {
            return std::abs(plane.value(segment[0])) < 1e-10 && std::abs(plane.value(segment[1])) < 1e-10;
        })) return false;
    }
    double enter = 0, leave = 1;
    for (const auto& plane : volume) {
        const double a = plane.value(segment[0]);
        const double delta = plane.value(segment[1]) - a;
        if (std::abs(delta) < 1e-14) {
            if (a > 1e-10) return false;
        } else if (delta > 0) leave = std::min(leave, -a / delta);
        else enter = std::max(enter, -a / delta);
        if (leave < enter) return false;
    }
    const auto point = [&](double t) { return segment[0] + (segment[1] - segment[0]) * t; };
    if (enter > 1e-10) outside.push_back({segment[0], point(enter)});
    if (leave < 1 - 1e-10) outside.push_back({point(leave), segment[1]});
    return true;
}

template<typename Emit>
void visitOutsideOptionSegments(const OptionSegment& source, const std::vector<OptionClipVolume>& volumes,
    CoincidentLines coincident, const Emit& emit) {
    // 交差がない辺は元の両端をそのまま渡す。分割結果の領域は最初の交差で確保する。
    std::vector<OptionSegment> visible;
    auto volume = volumes.begin();
    for (; volume != volumes.end(); ++volume) {
        if (cutOptionSegment(source, *volume, coincident, visible)) break;
    }
    if (volume == volumes.end()) {
        emit(source);
        return;
    }
    std::vector<OptionSegment> next;
    for (++volume; volume != volumes.end() && !visible.empty(); ++volume) {
        next.clear();
        for (const auto& segment : visible) {
            if (!cutOptionSegment(segment, *volume, coincident, next)) next.push_back(segment);
        }
        visible.swap(next);
    }
    for (const auto& segment : visible) emit(segment);
}

template<typename Emit>
void visitOutsideOptionSegments(const OptionSegment& segment, const std::vector<OptionClipVolume>& volumes,
    bool keepCoincident, const Emit& emit) {
    visitOutsideOptionSegments(segment, volumes, keepCoincident ? CoincidentLines::Keep : CoincidentLines::Cut, emit);
}

bool containsDirectedOptionSegment(const OptionSegment& line, const OptionSegment& segment) {
    const auto direction = line[1] - line[0];
    const double length = direction.length();
    if (length <= 1e-10) return false;
    const auto unit = direction / length;
    // 長さ0の矢印では斜辺が根元線を逆向きにたどる。
    if ((segment[1] - segment[0]) * unit <= 0.0) return false;
    return std::all_of(segment.begin(), segment.end(), [&](const MPoint& point) {
        const auto delta = point - line[0];
        const double along = delta * unit;
        return along >= -1e-10 && along <= length + 1e-10 && (delta - unit * along).length() < 1e-10;
    });
}

void trimOptionGeometry(PartGeometry& geometry, const std::vector<OptionClipVolume>& volumes, bool filled,
    bool keepCoincident = false, const std::vector<OptionSegment>& exteriorLines = {},
    CoincidentLines exteriorCoincidence = CoincidentLines::Keep) {
    if (volumes.empty()) return;
    PartBuilder trimmed(filled);
    for (std::size_t strokeIndex = 0; strokeIndex < geometry.strokes.size(); ++strokeIndex) {
        const auto style = geometry.strokeStyles[strokeIndex];
        const auto& stroke = geometry.strokes[strokeIndex];
        for (unsigned int i = 1; i < stroke.length(); ++i) {
            const OptionSegment source{stroke[i - 1], stroke[i]};
            auto coincident = keepCoincident ? CoincidentLines::Keep : CoincidentLines::Cut;
            if (!keepCoincident && std::any_of(exteriorLines.begin(), exteriorLines.end(), [&](const auto& line) {
                return containsDirectedOptionSegment(line, source);
            })) coincident = exteriorCoincidence;
            visitOutsideOptionSegments(source, volumes, coincident, [&](const auto& segment) {
                if ((segment[1] - segment[0]).length() > 1e-10) trimmed.stroke({segment[0], segment[1]}, style);
            });
        }
    }
    for (const auto& part : geometry.fillParts) {
        PartBuilder faces(filled || part.marker);
        for (unsigned int i = 0; i < part.triangles.length(); i += 3) {
            PartPolygons pieces = {{part.triangles[i], part.triangles[i + 1], part.triangles[i + 2]}};
            for (const auto& volume : volumes) {
                PartPolygons next;
                for (const auto& piece : pieces) {
                    for (auto& p : outsideOptionVolume(piece, volume, keepCoincident)) next.push_back(std::move(p));
                }
                pieces = std::move(next);
            }
            for (const auto& piece : pieces) faces.polygon(piece, part.style);
        }
        for (auto& face : faces.geometry.fillParts) {
            face.marker = part.marker;
            face.singleSided = part.singleSided;
            trimmed.geometry.fillParts.push_back(std::move(face));
        }
    }
    trimmed.geometry.bodyCaps = std::move(geometry.bodyCaps);
    geometry = std::move(trimmed.geometry);
}

void mergeOptionGeometry(PartGeometry& target, PartGeometry source) {
    for (auto& cap : source.bodyCaps) target.bodyCaps.push_back(std::move(cap));
    for (std::size_t i = 0; i < source.strokes.size(); ++i) {
        target.strokes.push_back(std::move(source.strokes[i]));
        target.strokeStyles.push_back(source.strokeStyles[i]);
    }
    for (auto& part : source.fillParts) target.fillParts.push_back(std::move(part));
}

OptionClipVolume optionSolidVolume(const PartGeometry& geometry) {
    MPoint inside;
    double count = 0;
    for (const auto& part : geometry.fillParts) for (const auto& p : part.triangles) {
        inside += p - MPoint::origin;
        count += 1;
    }
    if (count == 0) return {};
    inside = MPoint::origin + (inside - MPoint::origin) / count;
    OptionClipVolume volume;
    for (const auto& part : geometry.fillParts) for (unsigned int i = 0; i < part.triangles.length(); i += 3) {
        const auto a = part.triangles[i], b = part.triangles[i + 1], c = part.triangles[i + 2];
        addOptionClipPlane(volume, (b - a) ^ (c - a), a, inside);
    }
    return volume.size() >= 4 ? volume : OptionClipVolume{};
}

void trimOptionStrokes(PartGeometry& geometry, const std::vector<OptionClipVolume>& volumes) {
    auto faces = std::move(geometry.fillParts);
    trimOptionGeometry(geometry, volumes, false);
    geometry.fillParts = std::move(faces);
}

#include "BdControllerShapeWide.inc"
#include "BdControllerShapePlanarCircle.inc"

bool optionVertexPartOutline(short outline);

bool useCagePartGeometry(const ShapeSettings& settings) {
    const short outline = outlinePresetIndex(settings.shape);
    return settings.part && (optionVertexPartOutline(outline) || outline == 50 || outline == 51);
}

bool optionPartSupported(short outline) {
    return outline == 1 || outline == 4 || outline == 5 || outline == 8 || outline == 19 ||
        outline == 27 || outline == 33 || outline == 45 || outline == 46 || outline == 47 ||
        outline == 50 || outline == 51 || outline == 52 || outline == 53 ||
        optionVertexPartOutline(outline) || (outline >= 104 && outline <= 119) || isArcOutline(outline);
}

short optionNarrowOutline(short outline) {
    if (outline == 104) return 1;
    if (outline == 105) return 52;
    if (outline == 106) return 53;
    if (outline == 107) return 4;
    if (outline == 118) return 5;
    if (outline == 119) return 45;
    return outline;
}

bool optionWideOutline(short outline) {
    return (outline >= 104 && outline <= 107) || outline == 118 || outline == 119;
}

bool optionAxialWrapped(const ShapeSettings& settings) {
    return settings.part && isAxialArcOutline(outlinePresetIndex(settings.shape)) &&
        settings.partType != 2 && settings.partShape <= 5;
}

bool optionRadialWrapped(const ShapeSettings& settings) {
    const short outline = outlinePresetIndex(settings.shape);
    return settings.part && (outline == 27 || outline == 111) &&
        settings.partType != 2 && settings.partShape <= 5;
}

double axialWideHalfWidth(const ShapeSettings& settings) {
    return settings.wideWidth * 0.5 / std::max(std::abs(baseSpaceScale(settings).x), 1e-12);
}

double crossAxialHalfWidth(const ShapeSettings& settings) {
    const auto scale = baseSpaceScale(settings);
    return settings.wideWidth * 0.5 /
        std::max(std::min(std::abs(scale.x), std::abs(scale.z)), 1e-12);
}

double crossAxialJoinHeight(const ShapeSettings& settings) {
    const double halfWidth = crossAxialHalfWidth(settings);
    return std::sqrt(std::max(0.0, 0.25 - halfWidth * halfWidth));
}

MPoint axialJoinedPoint(MPoint point, double baseY, const ShapeSettings& settings) {
    if (!settings.crossAxialJoinTop && !settings.crossAxialJoinBottom) return point;
    const double height = crossAxialJoinHeight(settings);
    if (settings.crossAxialJoinTop && baseY > height) point.y += height - baseY;
    if (settings.crossAxialJoinBottom && baseY < -height) point.y -= height + baseY;
    return point;
}

void appendAxialJoinAngles(std::vector<double>& angles, const ShapeSettings& settings,
    double first, double last, double scale = 1.0) {
    const double alpha = std::asin(std::clamp(crossAxialHalfWidth(settings) * 2.0, 0.0, 1.0));
    for (int pole = 0; pole < 2; ++pole) {
        if (!(pole == 0 ? settings.crossAxialJoinTop : settings.crossAxialJoinBottom)) continue;
        for (int turn = -1; turn <= 1; ++turn) for (double side : {-1.0, 1.0}) {
            const double angle = ((pole == 0 ? 0.5 : 1.5) * kPi + side * alpha + turn * 2.0 * kPi) * scale;
            if (angle > first + 1e-12 && angle < last - 1e-12) angles.push_back(angle);
        }
    }
}

std::vector<OptionClipVolume> axialWrappedPartClipVolumes(const ShapeSettings& settings);
std::vector<OptionClipVolume> radialWrappedPartClipVolumes(const ShapeSettings& settings);

struct OptionSite {
    MPoint endpoint;
    MVector along;
    MVector side;
    bool attached = false;
    double sizeScale = 1.0;
    double upSign = 1.0;
};

MVector optionPartAlong(const OptionSite& site, const ShapeSettings& settings) {
    return baseSpacePartDirection(site.along, settings);
}

MPoint optionPartTip(const OptionSite& site, const ShapeSettings& settings) {
    const double tip = site.attached ? 0.125 * site.sizeScale * partLength(settings) : 0.0;
    return site.endpoint + optionPartAlong(site, settings) * (tip + settings.partOffset);
}

// X/Z方向の部品はXZ平面、Y方向はYZ平面へ置く。
MVector directionalPartSide(unsigned int axis) {
    if (axis == 0) return -nativeAxis(2);
    return nativeAxis(axis == 1 ? 2 : 0);
}

#include "BdControllerShapeVertexSites.inc"
#include "BdControllerShapeAxialHead.inc"
#include "BdControllerShapeRadialHead.inc"

OptionSite radialCircleEndSite(double angle, bool first) {
    const auto radial = semicircleRadial(angle);
    const auto tangent = semicircleOutward(angle, first);
    return {kSemicirclePlane.point(MPoint::origin + radial * 0.5),
        nativeAxis(2) * tangent.x + nativeAxis(1) * tangent.y,
        nativeAxis(2) * radial.x + nativeAxis(1) * radial.y, false};
}

OptionSite axialCircleEndSite(double angle, bool first) {
    const auto radial = semicircleRadial(angle);
    const auto tangent = semicircleOutward(angle, first);
    return {kSemicirclePlane.point(MPoint::origin + radial * 0.5),
        nativeAxis(2) * tangent.x + nativeAxis(1) * tangent.y,
        nativeAxis(0) * (first ? 1.0 : -1.0), false};
}

std::vector<OptionSite> baseOptionPartSites(const ShapeSettings& settings) {
    const short outline = outlinePresetIndex(settings.shape);
    if (!settings.part || !optionPartSupported(outline)) return {};
    const bool all = settings.partType == 1;
    if (optionVertexPartOutline(outline)) return optionVertexPartSites(settings);
    std::vector<OptionSite> sites;
    const auto add = [&](MVector along, MVector side, bool attached) {
        sites.push_back({MPoint::origin + along * 0.5, along, side, attached});
    };
    if (outline == 27 || outline == 111 || isAxialArcOutline(outline)) {
        const double sweep = std::clamp(settings.circleAngle, 0.0, 2.0 * kPi);
        if (sweep < 1e-12) return sites;
        if (settings.partType == 2) {
            add(nativeAxis(1), isAxialArcOutline(outline) ? -nativeAxis(0) : nativeAxis(2), true);
            if (isAxialArcOutline(outline) && settings.crossAxialJoinTop) sites.back().endpoint.y = crossAxialJoinHeight(settings);
            return sites;
        }
        const double start = 0.5 * (kPi - sweep);
        const double end = 0.5 * (kPi + sweep);
        for (double angle : all ? std::vector<double>{start, end} : std::vector<double>{start}) {
            const bool first = angle == start;
            if (isAxialArcOutline(outline)) {
                const auto site = axialCircleEndSite(angle, first);
                sites.push_back(optionAxialWrapped(settings) ? site : axialHeadPlacement(settings, site, start, end).site);
                continue;
            }
            const auto site = radialCircleEndSite(angle, first);
            sites.push_back(optionRadialWrapped(settings) ? site :
                radialHeadPlacement(settings, site, start, end, first).site);
        }
        return sites;
    }
    if (outline == 8 || outline == 108 || outline == 109 || outline == 110 || isPlanarCircleOutline(outline)) {
        add(nativeAxis(1), nativeAxis(2), true);
        if (all) {
            add(-nativeAxis(1), -nativeAxis(2), true);
            add(nativeAxis(2), -nativeAxis(1), true);
            add(-nativeAxis(2), nativeAxis(1), true);
        }
        if (outline == 117) {
            for (auto& site : sites) site.endpoint += baseSpacePartDirection(site.along, settings) * (settings.wideWidth * 0.5);
        }
        return sites;
    }
    if (outline == 19 || outline == 33 || outline == 46 || outline == 47 || outline == 50 || outline == 51) {
        add(nativeAxis(0), -nativeAxis(2), true);
        if (all) {
            add(-nativeAxis(0), nativeAxis(2), true);
            add(nativeAxis(1), nativeAxis(2), true);
            add(-nativeAxis(1), -nativeAxis(2), true);
            add(nativeAxis(2), nativeAxis(0), true);
            add(-nativeAxis(2), -nativeAxis(0), true);
        }
        return sites;
    }
    const short base = optionNarrowOutline(outline);
    const auto axes = base == 5 || base == 45 ? std::vector<unsigned int>{0, 1, 2} : straightLineAxes(base);
    for (auto axis : axes) {
        const auto side = axes.size() == 2
            ? nativeAxis(axis == axes[0] ? axes[1] : axes[0]) : directionalPartSide(axis);
        add(nativeAxis(axis), side, false);
        if (!all) break;
        add(-nativeAxis(axis), -side, false);
    }
    return sites;
}

std::vector<OptionSite> optionPartSites(const ShapeSettings& settings) {
    auto sites = baseOptionPartSites(settings);
    const short outline = outlinePresetIndex(settings.shape);
    for (std::size_t index = 0; index < sites.size(); ++index) {
        auto& site = sites[index];
        if (!isArcOutline(outline) && settings.partType == 1) {
            site.sizeScale = index == 0 ? settings.partPrimarySizeScale : settings.partOtherSizeScale;
        }
        if (site.sizeScale == 0.0) continue;
        const auto up = site.along ^ site.side;
        if (settings.partShape == 1 && !isAxialArcOutline(outline) && up.x + up.y + up.z < 0) site.upSign = -1.0;
        site.endpoint = colorAttachmentPoint(site.endpoint, settings);
        site.along = colorAttachmentVector(site.along, settings);
        site.side = colorAttachmentVector(site.side, settings);
    }
    // 元の配置順で代表を確定してから省略し、接合側も同じsite列を使う。
    sites.erase(std::remove_if(sites.begin(), sites.end(), [](const auto& site) {
        return site.sizeScale == 0.0;
    }), sites.end());
    return sites;
}

struct OptionHeads {
    PartGeometry geometry;
    std::vector<OptionClipVolume> volumes;
    std::vector<double> stops;
};

OptionClipVolume optionTemplateWireVolume(const std::vector<MPoint>& points) {
    if (points.empty()) return {};
    const auto origin = points.front();
    MVector along = MVector::zero;
    for (const auto& point : points) {
        const auto delta = point - origin;
        if (delta.length() > along.length()) along = delta;
    }
    if (along.length() <= 1e-10) along = nativeAxis(0);
    else along.normalize();
    MVector normal = MVector::zero;
    for (const auto& point : points) {
        const auto candidate = along ^ (point - origin);
        if (candidate.length() > normal.length()) normal = candidate;
    }
    const bool planar = normal.length() > 1e-10;
    if (!planar) {
        const auto helper = std::abs(along.x) < 0.9 ? nativeAxis(0) : nativeAxis(1);
        normal = along ^ helper;
    }
    normal.normalize();
    const auto side = normal ^ along;
    const bool flat = std::all_of(points.begin(), points.end(), [&](const auto& point) {
        return std::abs((point - origin) * normal) <= 1e-10;
    });
    if (planar && flat) {
        std::vector<MPoint> projected;
        for (const auto& point : points) {
            const auto delta = point - origin;
            projected.emplace_back(delta * along, delta * side, 0.0);
        }
        const auto hull = genericWideConvexHull(std::move(projected));
        if (hull.size() >= 3) {
            std::vector<MPoint> boundary;
            for (const auto& point : hull) boundary.push_back(origin + along * point.x + side * point.y);
            auto volume = optionPlanarVolume(boundary);
            for (auto& plane : volume) plane.distance += 1e-10;
            if (!volume.empty()) return volume;
        }
    }
    OptionClipVolume volume;
    for (const auto& direction : {along, -along, side, -side, normal, -normal}) {
        double support = (points.front() - MPoint::origin) * direction;
        for (const auto& point : points) support = std::max(support, (point - MPoint::origin) * direction);
        volume.push_back({direction, support + 1e-10});
    }
    return volume;
}

// Templateの分類だけは実線の頂点を包み、物理的な接合用の境界から独立させる。
OptionClipVolume optionTemplateSolidVolume(const PartGeometry& geometry, OptionClipVolume volume) {
    std::vector<MPoint> points;
    for (const auto& stroke : geometry.strokes) for (const auto& point : stroke) points.push_back(point);
    if (volume.size() < 4) return optionTemplateWireVolume(points);
    for (auto& plane : volume) {
        for (const auto& point : points) {
            plane.distance = std::max(plane.distance, (point - MPoint::origin) * plane.normal);
        }
    }
    return volume;
}

OptionHeads makeOptionHeads(const ShapeSettings& settings, bool forTemplate = false,
    const std::vector<OptionSite>* siteOverride = nullptr, std::optional<OptionSegment>* attachedArrowRise = nullptr) {
    OptionHeads result;
    if (!siteOverride && (optionAxialWrapped(settings) || optionRadialWrapped(settings))) return result;
    std::vector<std::vector<MPoint>> signatures;
    const short outline = outlinePresetIndex(settings.shape);
    const bool round = !siteOverride && (outline == 27 || outline == 33 || outline == 46 || outline == 47 || outline == 111);
    for (const auto& site : siteOverride ? *siteOverride : optionPartSites(settings)) {
        PartBuilder head(settings.fill || settings.crossAxialJoinTop || settings.crossAxialJoinBottom);
        const auto volumeStart = result.volumes.size();
        const MVector up = (site.along ^ site.side) * site.upSign;
        const double length = partLength(settings) * site.sizeScale;
        const double widthScale = partWidth(settings) * site.sizeScale;
        const double heightScale = partHeight(settings) * site.sizeScale;
        const auto frame = baseSpacePartFrame(site.along, site.side, up, settings);
        const auto point = [&](const MPoint& p) {
            return site.endpoint + frame.along * (p.x * length + settings.partOffset)
                + frame.side * (p.y * widthScale) + frame.up * (p.z * heightScale);
        };
        double stop = 1e100;
        const auto remember = [&](const MPoint& p) { stop = std::min(stop, (p - MPoint::origin) * site.along); };
        const auto planarPoints = [&](const std::vector<MPoint>& points, bool open) {
            for (const auto& p : points) remember(p);
            auto stroke = points;
            if (!open) stroke.push_back(stroke.front());
            head.stroke(stroke);
            head.polygon(points);
            auto volume = optionPlanarVolume(points);
            if (forTemplate && volume.empty()) volume = optionTemplateWireVolume(points);
            if (!volume.empty()) result.volumes.push_back(std::move(volume));
        };
        const auto planar = [&](const std::vector<MPoint>& profile, bool open) {
            std::vector<MPoint> points;
            for (const auto& p : profile) points.push_back(point(p));
            planarPoints(points, open);
        };
        if (settings.partShape <= 1) {
            const double depth = (site.attached ? 0.125 : 0.1 * std::cos(kPi / 6.0));
            const double width = site.attached ? (outline == 19 || outline == 50 || outline == 51 || outline == 8 || (outline >= 108 && outline <= 110) || isPlanarCircleOutline(outline) ? 0.072 : 0.075) : 0.05;
            const double shoulder = site.attached ? (round ? -0.004903810568 : 0.0) : -depth;
            const double tip = site.attached ? depth : 0.0;
            if (site.attached) {
                const bool planarCircle = !siteOverride && isPlanarCircleOutline(outline);
                const double rootLimit = siteOverride ? 1e100 : isAxialArcOutline(outline) ? axialWideHalfWidth(settings) :
                    (outline == 117 ? 0.5 + settings.wideWidth * 0.5 /
                        std::max(baseSpaceDirectionLength(site.along, settings), 1e-12) : 0.5);
                const double rootWidth = std::clamp(width * widthScale * (frame.side * site.side), -rootLimit, rootLimit);
                const double rootY = planarCircle ? planarCircleMappedSurfaceOffset(site.endpoint, site.along,
                    site.side, rootWidth, settings) :
                    (round ? partSurfaceY(partRoundSection(), rootWidth) : 0.0);
                const auto shoulderPoint = [&](double sign) {
                    return point(MPoint(shoulder, sign * width, 0)) +
                        site.along * (planarCircle ? rootY : 0.0);
                };
                if (planarCircle && (settings.partOffset < 0.0 || tip * length * (frame.along * site.along) < rootY)) {
                    // 内向きの矢印は固定根元への折り返しを作らず、円との交差で接合する。
                    planarPoints({shoulderPoint(1.0), point(MPoint(tip, 0, 0)), shoulderPoint(-1.0)}, true);
                } else {
                    planarPoints({site.endpoint + site.side * rootWidth + site.along * rootY,
                        shoulderPoint(1.0), point(MPoint(tip, 0, 0)), shoulderPoint(-1.0),
                        site.endpoint - site.side * rootWidth + site.along * rootY}, true);
                }
            } else planar({MPoint(shoulder, width, 0), MPoint(tip, 0, 0), MPoint(shoulder, -width, 0)},
                    !optionWideOutline(outline) && !isWideArcOutline(outline));
            if (settings.partShape == 1 && heightScale != 0.0) {
                if (site.attached) {
                    const std::vector<MPoint> points{point(MPoint::origin), point(MPoint(0, 0, 0.0625)),
                        point(MPoint(tip, 0, 0))};
                    if (attachedArrowRise) *attachedArrowRise = OptionSegment{points[0], points[1]};
                    planarPoints(points, true);
                } else {
                    planar({MPoint(shoulder, 0, 0), MPoint(shoulder, 0, width), MPoint(tip, 0, 0)}, true);
                }
            }
        } else if (settings.partShape <= 5) {
            const unsigned int kind = settings.partShape == 2 ? 3 : settings.partShape - 3;
            std::vector<MPoint> profile;
            for (const auto& p : planarEndProfile(kind)) profile.emplace_back(0.1 * p.x + (kind == 3 ? (site.attached ? 0.05 : -0.05) : 0), 0.1 * p.y, 0);
            planar(profile, false);
        } else {
            constexpr std::array<short, 5> outlines = {19, 24, 33, 41, 43};
            ShapeSettings component;
            component.shape = partPreset(outlines[settings.partShape - 6]);
            component.fill = settings.fill && length != 0.0 && widthScale != 0.0 && heightScale != 0.0;
            std::vector<StrokeStyle> styles;
            const auto strokes = makeStrokes(ShapeTransform(component), styles);
            component.fill = true;
            const auto sourceParts = makeFillParts(ShapeTransform(component));
            head.singleSided = true;
            const auto mapped = [&](const MPoint& p) {
                return point(MPoint(0.1 * p.x + (settings.partShape >= 9 ? (site.attached ? 0.05 : -0.05) : 0), 0.1 * p.y, 0.1 * p.z));
            };
            for (const auto& stroke : strokes) {
                std::vector<MPoint> points;
                for (const auto& p : stroke) { points.push_back(mapped(p)); remember(points.back()); }
                head.stroke(points);
            }
            MPoint inside;
            double count = 0;
            for (const auto& part : sourceParts) for (const auto& p : part.triangles) {
                const auto position = mapped(p);
                remember(position);
                inside += position - MPoint::origin;
                count += 1;
            }
            if (count != 0) inside = MPoint::origin + (inside - MPoint::origin) / count;
            OptionClipVolume volume;
            for (const auto& part : sourceParts) for (unsigned int i = 0; i < part.triangles.length(); i += 3) {
                const auto a = mapped(part.triangles[i]);
                auto b = mapped(part.triangles[i + 1]);
                auto c = mapped(part.triangles[i + 2]);
                if (((b - a) ^ (c - a)) * (a - inside) < 0) std::swap(b, c);
                if (length != 0.0 && widthScale != 0.0 && heightScale != 0.0) head.triangle(a, b, c);
                addOptionClipPlane(volume, (b - a) ^ (c - a), a, inside);
            }
            if (forTemplate) volume = optionTemplateSolidVolume(head.geometry, std::move(volume));
            if (volume.size() >= 4) result.volumes.push_back(std::move(volume));
        }
        result.stops.push_back(stop == 1e100 ? 0.5 : stop);
        std::vector<MPoint> signature;
        for (const auto& stroke : head.geometry.strokes) for (const auto& p : stroke) signature.push_back(p);
        bool duplicate = false;
        for (const auto& previous : signatures) {
            if (previous.size() != signature.size()) continue;
            duplicate = std::all_of(signature.begin(), signature.end(), [&](const MPoint& p) {
                return std::any_of(previous.begin(), previous.end(), [&](const MPoint& q) { return (p - q).length() < 1e-9; });
            });
            if (duplicate) break;
        }
        if (duplicate) { result.volumes.resize(volumeStart); continue; }
        signatures.push_back(std::move(signature));
        if (volumeStart != 0) {
            const std::vector<OptionClipVolume> previous(result.volumes.begin(), result.volumes.begin() + volumeStart);
            const std::vector<OptionClipVolume> current(result.volumes.begin() + volumeStart, result.volumes.end());
            if (settings.partShape >= 6) trimOptionGeometry(result.geometry, current, settings.fill);
            else trimOptionStrokes(result.geometry, current);
            trimOptionGeometry(head.geometry, previous, settings.fill, settings.partShape >= 6);
        }
        mergeOptionGeometry(result.geometry, std::move(head.geometry));
    }
    return result;
}

std::vector<OptionClipVolume> optionPartClipVolumes(const ShapeSettings& settings, bool forTemplate = false) {
    if (optionAxialWrapped(settings)) return axialWrappedPartClipVolumes(settings);
    if (optionRadialWrapped(settings)) return radialWrappedPartClipVolumes(settings);
    return makeOptionHeads(settings, forTemplate).volumes;
}

void appendOptionSquare(PartBuilder& builder, short outline) {
    const PartPlane plane{MPoint::origin, nativeAxis(2), nativeAxis(1)};
    const auto style = outline == 110 ? StrokeStyle::Template : StrokeStyle::Normal;
    builder.polygon(plane.points({MPoint(-0.5, -0.5, 0), MPoint(0.5, -0.5, 0), MPoint(0.5, 0.5, 0), MPoint(-0.5, 0.5, 0)}), style);
    for (unsigned int axis = 0; axis < 4; ++axis) {
        const double angle = axis * kPi / 2;
        const MVector along = nativeAxis(1) * std::cos(angle) - nativeAxis(2) * std::sin(angle);
        const MVector side = nativeAxis(2) * std::cos(angle) + nativeAxis(1) * std::sin(angle);
        const auto p = [&](double value) { return MPoint::origin + along * 0.5 + side * value; };
        if (outline == 110) {
            builder.stroke({p(-0.5), p(-0.15)}, StrokeStyle::Template);
            builder.stroke({p(-0.15), p(0.15)});
            builder.stroke({p(0.15), p(0.5)}, StrokeStyle::Template);
        } else builder.stroke({p(-0.5), p(0.5)});
    }
    if (outline == 108 || outline == 109) {
        const auto crossStyle = outline == 109 ? StrokeStyle::Template : StrokeStyle::Normal;
        builder.stroke({MPoint(0, -0.5, 0), MPoint(0, 0.5, 0)}, crossStyle);
        builder.stroke({MPoint(0, 0, -0.5), MPoint(0, 0, 0.5)}, crossStyle);
    }
}

#include "BdControllerShapeRadialCircle.inc"

void appendOptionCircle(PartBuilder& builder, const ShapeSettings& settings,
    const OptionHeads& heads, const std::vector<OptionSite>& sites,
    std::vector<OptionClipVolume>& bodyVolumes) {
    if (appendAdjustedRadialCircle(builder, settings, bodyVolumes)) return;
    const double sweep = std::clamp(settings.circleAngle, 0.0, 2.0 * kPi);
    if (sweep < 1e-12) return;
    const bool wideBase = outlinePresetIndex(settings.shape) == 111;
    const bool wide = wideBase && settings.wideWidth > 1e-12;
    const double start = (kPi - sweep) * 0.5;
    const double end = (kPi + sweep) * 0.5;
    const double outer = wide ? 0.5 + settings.wideWidth * 0.5 : 0.5;
    const auto angles = semicircleSampleAngles(start, end);
    std::vector<MPoint> outerPoints, innerPoints;
    for (double angle : angles) {
        const auto center = kSemicirclePlane.point(MPoint::origin + semicircleRadial(angle) * 0.5);
        outerPoints.push_back(baseSpaceCircleOffsetPoint(center, wide ? settings.wideWidth * 0.5 : 0.0, settings));
        innerPoints.push_back(baseSpaceCircleOffsetPoint(center, wide ? -settings.wideWidth * 0.5 : -0.5, settings));
    }
    PartBuilder arc(true);
    for (std::size_t i = 1; i < angles.size(); ++i) {
        if (wide) arc.quad(outerPoints[i - 1], outerPoints[i], innerPoints[i], innerPoints[i - 1]);
    }
    if (!wide) {
        builder.stroke(outerPoints);
        for (std::size_t i = 0; i < sites.size(); ++i) {
            if (sites[i].attached) continue;
            const bool openArrow = !settings.fill && settings.partShape <= 1 && !wideBase;
            const double stop = openArrow ? settings.partOffset * (optionPartAlong(sites[i], settings) * sites[i].along) : heads.stops[i];
            if ((openArrow && std::abs(stop) > 1e-12) || stop > 1e-12) {
                builder.stroke({sites[i].endpoint, sites[i].endpoint + sites[i].along * stop});
            }
        }
        return;
    }
    // 帯の幅を維持し、円弧と移動後の頭部を同じ断面で接続する。
    for (std::size_t i = 0; i < sites.size(); ++i) {
        const auto& site = sites[i];
        if (site.attached) continue;
        const double stop = heads.stops[i];
        const double maxDepth = std::sqrt(std::max(0.0, outer * outer - 0.25));
        const double cut = std::clamp(stop, -maxDepth, 0.0);
        if (cut < -1e-12) {
            const auto at = site.endpoint + site.along * cut;
            const OptionClipVolume clip = {
                {-site.along, -(at - MPoint::origin) * site.along},
                {site.along, (site.endpoint - MPoint::origin) * site.along},
                {-site.side, 0.0},
            };
            trimOptionGeometry(arc.geometry, {clip}, true);
        }
        double minSide = 1e100, maxSide = -1e100;
        for (const auto& part : arc.geometry.fillParts) for (const auto& p : part.triangles) {
            if (std::abs((p - site.endpoint) * site.along - cut) > 1e-8 || (p - MPoint::origin) * site.side < 0) continue;
            const double side = (p - MPoint::origin) * site.side;
            minSide = std::min(minSide, side);
            maxSide = std::max(maxSide, side);
        }
        if (minSide == 1e100) continue;
        const auto arcOuter = MPoint::origin + site.along * cut + site.side * maxSide;
        const auto arcInner = MPoint::origin + site.along * cut + site.side * minSide;
        const auto headSide = baseSpacePartDirection(site.side, settings) * (settings.wideWidth * 0.5);
        const auto headOuter = site.endpoint + site.along * stop + headSide;
        const auto headInner = site.endpoint + site.along * stop - headSide;
        arc.quad(arcOuter, arcInner, headInner, headOuter);
    }
    WideEndArrowGeometry band;
    for (const auto& part : arc.geometry.fillParts) for (unsigned int i = 0; i < part.triangles.length(); i += 3) {
        const std::vector<MPoint> face = {part.triangles[i], part.triangles[i + 1], part.triangles[i + 2]};
        auto volume = optionPlanarVolume(face);
        if (!volume.empty()) bodyVolumes.push_back(std::move(volume));
        band.triangles.push_back({face[0], face[1], face[2]});
    }
    appendPartTriangleUnion(builder, band, kSemicirclePlane);
}

#include "BdControllerShapeAxialCircle.inc"
#include "BdControllerShapeAxialWrap.inc"
#include "BdControllerShapeRadialWrap.inc"

bool makeCrossCircleGeometry(const ShapeSettings& settings, PartGeometry& geometry);

#include "BdControllerShapeWideCross3Axis.inc"

struct GuideBodyGeometry {
    std::vector<OptionClipVolume> volumes;
    Strokes strokes;
};

void omitCrossLineFilledOutline(bool omit, PartGeometry& geometry) {
    if (!omit || geometry.fillParts.empty()) return;
    for (const auto& part : geometry.fillParts) {
        for (unsigned int i = 0; i + 2 < part.triangles.length(); i += 3) {
            const auto first = part.triangles[i];
            const auto normal = (part.triangles[i + 1] - first) ^ (part.triangles[i + 2] - first);
            if (normal == MVector::zero) continue;
            geometry.strokes.clear();
            geometry.strokeStyles.clear();
            return;
        }
    }
}

bool makeOptionShapeGeometry(const ShapeSettings& settings, PartGeometry& geometry,
    GuideBodyGeometry* guideBody = nullptr) {
    const short outline = outlinePresetIndex(settings.shape);
    if (!optionPartSupported(outline)) return false;
    if (optionVertexPartOutline(outline) || outline == 50 || outline == 51) return false;
    if (crossCircleBaseOutline(outline) >= 0) return makeCrossCircleGeometry(settings, geometry);
    if (optionAxialWrapped(settings)) {
        geometry = makeAxialWrappedGeometry(settings);
        return true;
    }
    if (optionRadialWrapped(settings)) {
        geometry = makeRadialWrappedGeometry(settings);
        return true;
    }
    PartBuilder builder(settings.fill || settings.crossAxialJoinTop || settings.crossAxialJoinBottom);
    auto heads = makeOptionHeads(settings);
    const auto sites = optionPartSites(settings);
    std::vector<OptionClipVolume> bodyVolumes;
    const short narrow = optionNarrowOutline(outline);
    const bool straight = narrow == 1 || narrow == 4 || narrow == 5 || narrow == 45 || narrow == 52 || narrow == 53;
    if (outline == 118 || outline == 119) {
        appendOptionWideCross3Axis(builder, settings, heads, sites, bodyVolumes);
    } else if (isPlanarCircleOutline(outline)) {
        appendOptionPlanarCircle(builder, settings, bodyVolumes);
    } else if (straight) {
        const auto axes = narrow == 5 || narrow == 45 ? std::vector<unsigned int>{0, 1, 2} : straightLineAxes(narrow);
        WideEndArrowGeometry bands;
        const PartPlane bandPlane{MPoint::origin, nativeAxis(axes.front()),
            nativeAxis(axes.size() == 2 ? axes.back() : (narrow == 1 ? 2 : 1))};
        if (narrow == 1) {
            MPoint first(-0.5, 0, 0);
            MPoint last(0.5, 0, 0);
            for (std::size_t i = 0; i < sites.size(); ++i) {
                const auto endpoint = MPoint::origin + sites[i].along * heads.stops[i];
                if (sites[i].along.x > 0) last = endpoint;
                else first = endpoint;
            }
            if (optionWideOutline(outline) && settings.wideWidth > 1e-12) {
                const auto side = baseSpacePartDirection(nativeAxis(2), settings) * (settings.wideWidth * 0.5);
                auto volume = optionPlanarVolume(
                    {first - side, last - side, last + side, first + side});
                if (!volume.empty()) bodyVolumes.push_back(std::move(volume));
                bands.triangles.push_back({first - side, last - side, last + side});
                bands.triangles.push_back({first - side, last + side, first + side});
            } else if ((last - first).length() > 1e-12) {
                builder.stroke({first, last});
            }
        } else for (auto axis : axes) for (double sign : {-1.0, 1.0}) {
            const auto direction = nativeAxis(axis) * sign;
            double stop = 0.5;
            for (std::size_t i = 0; i < sites.size(); ++i) {
                if ((sites[i].along - direction).length() < 1e-10) stop = std::max(0.0, heads.stops[i]);
            }
            const auto style = narrow == 45 && sign > 0 ? kAxisStyles[axis] : StrokeStyle::Normal;
            if (optionWideOutline(outline) && settings.wideWidth > 1e-12) {
                const unsigned int other = axes.size() == 2 ? (axis == axes.front() ? axes.back() : axes.front()) : 1;
                const auto side = baseSpacePartDirection(nativeAxis(other), settings) * (0.5 * settings.wideWidth);
                const auto p = MPoint::origin + direction * stop;
                builder.geometry.bodyCaps.push_back({p, axis, 0.5 * settings.wideWidth});
                auto volume = optionPlanarVolume({MPoint::origin - side, p - side, p + side, MPoint::origin + side});
                if (!volume.empty()) bodyVolumes.push_back(std::move(volume));
                bands.triangles.push_back({MPoint::origin - side, p - side, p + side});
                bands.triangles.push_back({MPoint::origin - side, p + side, MPoint::origin + side});
            } else if (stop > 1e-12) builder.stroke({MPoint::origin, MPoint::origin + direction * stop}, style);
        }
        if (optionWideOutline(outline)) appendPartTriangleUnion(builder, bands, bandPlane);
    } else if (isAxialArcOutline(outline)) {
        appendOptionAxialCircle(builder, settings, heads, sites, bodyVolumes);
    } else if (outline == 27 || outline == 111) {
        appendOptionCircle(builder, settings, heads, sites, bodyVolumes);
    } else if (outline >= 108 && outline <= 110) appendOptionSquare(builder, outline);
    else builder.body(outline);
    applyGenericWideBody(settings, builder.geometry, &bodyVolumes);
    if (settings.part && (outline == 19 || outline == 33 || outline == 46 || outline == 47)) {
        PartBuilder body(true);
        body.body(outline);
        auto volume = optionSolidVolume(body.geometry);
        if (!volume.empty()) trimOptionGeometry(heads.geometry, {std::move(volume)}, settings.fill, settings.partShape >= 6);
    } else if (!bodyVolumes.empty()) {
        if (outline == 118 || outline == 119) {
            trimOptionGeometry(heads.geometry, bodyVolumes, settings.fill, settings.partShape >= 6);
        } else trimOptionStrokes(heads.geometry, bodyVolumes);
    }
    // 開いた矢印では、円弧または接合後の軸線を先端まで残す。
    const bool openCircleArrow = outline == 27 && !settings.fill && settings.partShape <= 1 && settings.partType != 2;
    if (!openCircleArrow && !isAxialArcOutline(outline)) trimOptionGeometry(builder.geometry, heads.volumes, settings.fill);
    // Squareの中央ガイドは塗り面にも通す。通常の軸線は面を表示しない場合だけ延長する。
    if (settings.partShape <= 1 &&
        ((!settings.fill && straight && !optionWideOutline(outline)) || outline == 108 || outline == 109)) {
        for (std::size_t i = 0; i < sites.size(); ++i) {
            const auto& site = sites[i];
            const auto end = optionPartTip(site, settings);
            const double stop = straight && narrow != 1 ? std::max(0.0, heads.stops[i]) : heads.stops[i];
            const auto start = MPoint::origin + site.along * stop;
            StrokeStyle style = outline == 109 ? StrokeStyle::Template : StrokeStyle::Normal;
            if (narrow == 45) for (unsigned int axis = 0; axis < 3; ++axis) {
                if ((site.along - nativeAxis(axis)).length() < 1e-10) style = kAxisStyles[axis];
            }
            if ((end - start).length() > 1e-10) builder.stroke({start, end}, style);
        }
    }
    if (guideBody) {
        guideBody->volumes = std::move(bodyVolumes);
        guideBody->strokes = builder.geometry.strokes;
    }
    omitCrossLineFilledOutline(settings.fill && settings.crossLineBodyFacesOnly, builder.geometry);
    omitCrossLineFilledOutline(settings.fill && settings.crossLinePartFacesOnly, heads.geometry);
    mergeOptionGeometry(builder.geometry, std::move(heads.geometry));
    geometry = std::move(builder.geometry);
    return true;
}

#include "BdControllerShapeCrossCircle.inc"
