#include "bdUtilNodes/nodes/SquareAdjustment.h"

#include <algorithm>
#include <cmath>
#include <initializer_list>
#include <limits>
#include <map>
#include <optional>
#include <set>
#include <string>
#include <tuple>
#include <utility>

namespace bdUtilNodes::squareShape {
namespace {
using namespace fixedCube;
using detail::Corners;
using detail::LineGroups;
using detail::LineSegment;
using detail::TemplateSettings;

constexpr const char* offsetNames[] = {"offset1P", "offset1N", "offset2", "offset3P", "offset3N"};
constexpr std::array<double, 5> defaultOffsets{0.5, 0.5, 0, 0.5, 0.5};
constexpr const char* scaleNames[] = {"scale1P3", "scale1N3", "scale3P1", "scale3N1"};
constexpr double epsilon = 1e-10;

MStatus addStaticAttribute(const MObject& attribute) {
    const auto status = configureStaticShapeAttribute(attribute);
    return status ? MPxNode::addAttribute(attribute) : status;
}

MStatus addStaticAttributes(std::initializer_list<MObject> attributes) {
    for (const auto& attribute : attributes) {
        const auto status = addStaticAttribute(attribute);
        if (!status) return status;
    }
    return MS::kSuccess;
}

MStatus createSeparator(MObject& attribute, const std::string& name) {
    MFnEnumAttribute enumeration;
    MStatus status;
    attribute = enumeration.create(name.c_str(), name.c_str(), 0, &status);
    if (!status) return status;
    for (const auto flag : {
        enumeration.addField("-----------------------------------", 0), enumeration.setStorable(false),
        enumeration.setConnectable(false), enumeration.setKeyable(false), enumeration.setChannelBox(true),
    }) if (!flag) return flag;
    return MPxNode::addAttribute(attribute);
}

MStatus addToggle(MObject& attribute, const char* name) {
    MFnNumericAttribute numeric;
    MStatus status;
    attribute = numeric.create(name, name, MFnNumericData::kBoolean, false, &status);
    return status ? addStaticAttribute(attribute) : status;
}

struct Settings {
    short firstAxis = 0;
    short secondAxis = 2;
    std::array<double, 5> offsets = defaultOffsets;
    AdjustmentSettings adjustment;
    std::optional<FinSettings> fin;
    std::optional<PartSettings> part;
    bool wide = false;
    double wideWidth = 0;
    bool guideLine = false;
    bool offsetLine = false;

    bool usesStockGeometry(bool filled) const {
        return firstAxis == 0 && secondAxis == 2 && offsets == defaultOffsets &&
            !adjustment.hasFaceScale() && !adjustment.hasTransform() &&
            !fin && !part && wideWidth == 0 && (!filled || !wide) && !guideLine && !offsetLine;
    }
};

MPoint midpoint(const MPoint& a, const MPoint& b) {
    return a + (b - a) * 0.5;
}

double crossXZ(const MVector& a, const MVector& b) {
    return a.x * b.z - a.z * b.x;
}

double signedArea(const std::vector<MPoint>& polygon) {
    double area = 0;
    for (std::size_t i = 1; i + 1 < polygon.size(); ++i)
        area += crossXZ(polygon[i] - polygon.front(), polygon[i + 1] - polygon.front());
    return area * 0.5;
}

bool crosses(const MPoint& a, const MPoint& b, const MPoint& c, const MPoint& d) {
    const double abC = crossXZ(b - a, c - a), abD = crossXZ(b - a, d - a);
    const double cdA = crossXZ(d - c, a - c), cdB = crossXZ(d - c, b - c);
    return abC * abD < 0 && cdA * cdB < 0;
}

bool inside(const Corners& polygon, const MPoint& point) {
    bool result = false;
    for (std::size_t i = 0; i < polygon.size(); ++i) {
        const auto& a = polygon[i];
        const auto& b = polygon[(i + 1) % polygon.size()];
        if ((a.z > point.z) != (b.z > point.z) &&
            point.x < a.x + (b.x - a.x) * (point.z - a.z) / (b.z - a.z)) result = !result;
    }
    return result;
}

std::vector<MPoint> clipInset(std::vector<MPoint> polygon, const MPoint& edge, const MVector& inward, double width) {
    std::vector<MPoint> result;
    for (std::size_t i = 0; i < polygon.size(); ++i) {
        const auto& a = polygon[i];
        const auto& b = polygon[(i + 1) % polygon.size()];
        const double da = (a - edge) * inward - width, db = (b - edge) * inward - width;
        if (da >= 0) result.push_back(a);
        if ((da > 0 && db < 0) || (da < 0 && db > 0)) result.push_back(a + (b - a) * (da / (da - db)));
    }
    return result;
}

std::vector<MPoint> inset(const Corners& corners, double width) {
    std::vector<MPoint> loop(corners.begin(), corners.end());
    const double area = signedArea(loop);
    if (!std::isfinite(area) || std::abs(area) <= epsilon * epsilon ||
        crosses(corners[0], corners[1], corners[2], corners[3]) ||
        crosses(corners[1], corners[2], corners[3], corners[0])) return {};

    const auto count = corners.size();
    std::array<MVector, 4> inward;
    bool convex = true;
    const double sign = area > 0 ? 1 : -1;
    for (std::size_t i = 0; i < count; ++i) {
        const auto direction = corners[(i + 1) % count] - corners[i];
        const auto nextDirection = corners[(i + 2) % count] - corners[(i + 1) % count];
        const double length = direction.length();
        if (!(length > epsilon) || !std::isfinite(length)) return {};
        inward[i] = MVector(-direction.z, 0, direction.x) * (sign / length);
        convex &= sign * crossXZ(direction, nextDirection) >= -epsilon * epsilon;
    }
    if (convex) {
        for (std::size_t i = 0; i < count && !loop.empty(); ++i)
            loop = clipInset(std::move(loop), corners[i], inward[i], width);
    } else {
        // 凹形の四辺では隣接する内側平行線を結び、閉じた内枠だけを残す。
        for (std::size_t i = 0; i < count; ++i) {
            const auto& previous = inward[(i + count - 1) % count];
            const double divisor = 1 + previous * inward[i];
            if (divisor <= epsilon) return {};
            loop[i] = corners[i] + (previous + inward[i]) * (width / divisor);
            if (!inside(corners, loop[i])) return {};
        }
        if (crosses(loop[0], loop[1], loop[2], loop[3]) || crosses(loop[1], loop[2], loop[3], loop[0])) return {};
        for (std::size_t i = 0; i < count; ++i) {
            const auto next = (i + 1) % count;
            if ((loop[next] - loop[i]) * (corners[next] - corners[i]) <= 0) return {};
            for (std::size_t j = 0; j < count; ++j) {
                if (crosses(loop[i], loop[next], corners[j], corners[(j + 1) % count])) return {};
            }
        }
    }
    if (loop.size() < 3 || sign * signedArea(loop) <= epsilon * epsilon) return {};
    return loop;
}

LineSegment parallelBodyEdge(const Corners& corners, const LineSegment& line) {
    LineSegment closest = line;
    double closestDistance = std::numeric_limits<double>::infinity();
    for (std::size_t i = 0; i < corners.size(); ++i) {
        const auto& a = corners[i];
        const auto& b = corners[(i + 1) % corners.size()];
        const auto direction = b - a;
        const double squaredLength = direction * direction;
        if (!(squaredLength > epsilon * epsilon) ||
            (((line[1] - line[0]) ^ direction) / std::sqrt(squaredLength)).length() >= 1e-8) continue;
        double distance = 0;
        for (const auto& point : line) {
            const double parameter = std::clamp(((point - a) * direction) / squaredLength, 0.0, 1.0);
            const auto delta = point - (a + direction * parameter);
            distance += delta * delta;
        }
        if (distance < closestDistance) {
            closest = {a, b};
            closestDistance = distance;
        }
    }
    return closest;
}

void appendTemplateEdge(LineGroups& groups, const LineSegment& line, const LineSegment& edge,
    const TemplateSettings& settings) {
    if (settings.rate == 0 || settings.rate == 1) {
        ((settings.rate == 1) != settings.invert ? groups.templateBody : groups.body).push_back(line);
        return;
    }
    const auto direction = edge[1] - edge[0];
    const auto delta = line[1] - line[0];
    const double squaredLength = direction * direction;
    if (!(squaredLength > epsilon * epsilon)) {
        groups.body.push_back(line);
        return;
    }
    const double first = ((line[0] - edge[0]) * direction) / squaredLength;
    const double span = (delta * direction) / squaredLength;
    const double endRate = settings.rate * 0.5;
    std::array<double, 4> cuts{0, 1};
    std::size_t count = 2;
    if (std::abs(span) > epsilon) {
        for (const double boundary : {endRate, 1 - endRate}) {
            const double cut = (boundary - first) / span;
            if (cut > epsilon && cut < 1 - epsilon) cuts[count++] = cut;
        }
    }
    std::sort(cuts.begin(), cuts.begin() + count);
    auto start = line[0];
    for (std::size_t i = 1; i < count; ++i) {
        const auto end = i + 1 == count ? line[1] : line[0] + delta * cuts[i];
        const double middle = first + span * (cuts[i - 1] + cuts[i]) * 0.5;
        const bool atEnd = middle < endRate || middle > 1 - endRate;
        (atEnd != settings.invert ? groups.templateBody : groups.body).push_back({start, end});
        start = end;
    }
}

template<typename Loop>
void appendBodyLoop(LineGroups& groups, const Loop& loop, const TemplateSettings& settings,
    const Corners* outer = nullptr) {
    for (std::size_t i = 0; i < loop.size(); ++i) {
        const LineSegment line{loop[i], loop[(i + 1) % loop.size()]};
        if (settings.body) appendTemplateEdge(groups, line, outer ? parallelBodyEdge(*outer, line) : line, settings);
        else groups.body.push_back(line);
    }
}

Corners finCorners(const Corners& sides, const FinSettings& fin) {
    const auto center = midpoint(sides[3], sides[1]);
    const auto half = (sides[1] - sides[3]) * 0.5;
    const auto scaled = half * fin.widthScale;
    const auto root = fin.tapered ? half * std::clamp(fin.widthScale, -1.0, 1.0) : scaled;
    const MVector rise(0, fin.height, 0);
    return {center - root, center - scaled + rise,
        center + scaled + (fin.tapered ? MVector::zero : rise), center + root};
}

bool validPoint(const MPoint& point) {
    constexpr auto limit = std::numeric_limits<float>::max();
    return std::abs(point.x) <= limit && std::abs(point.y) <= limit && std::abs(point.z) <= limit;
}

class GeometryBuilder {
public:
    explicit GeometryBuilder(StaticGeometry& geometry) : geometry_(geometry) {}

    void appendLine(const MPoint& a, const MPoint& b, bool templated) {
        if (!validPoint(a) || !validPoint(b) || a == b) return;
        const auto first = appendPoint(a), second = appendPoint(b);
        const auto edge = std::minmax(first, second);
        if (edges_.emplace(edge.first, edge.second).second) {
            auto& lineIndices = templated ? geometry_.templateIndices : geometry_.indices;
            lineIndices.insert(lineIndices.end(), {first, second});
        }
    }

    unsigned int appendPoint(const MPoint& point) {
        const auto result = vertices_.try_emplace(std::make_tuple(point.x, point.y, point.z),
            static_cast<unsigned int>(geometry_.positions.size()));
        if (result.second) {
            geometry_.positions.push_back(point);
            geometry_.bounds.expand(point);
        }
        return result.first->second;
    }

private:
    StaticGeometry& geometry_;
    std::map<std::tuple<double, double, double>, unsigned int> vertices_;
    std::set<std::pair<unsigned int, unsigned int>> edges_;
};

std::shared_ptr<StaticGeometry> buildGeometry(const Settings& settings, bool filled,
    const TemplateSettings& templateSettings) {
    const auto& offset = settings.offsets;
    const double endpoints[3][2] = {{-offset[1], offset[0]}, {offset[2], offset[2]}, {-offset[4], offset[3]}};
    const FaceWarp warp(settings.adjustment, endpoints);
    const double first = endpoints[0][0], last = endpoints[0][1];
    const double lower = endpoints[2][0], upper = endpoints[2][1], depth = offset[2];
    const Corners corners{
        warp.point(MPoint(first, depth, lower)), warp.point(MPoint(last, depth, lower)),
        warp.point(MPoint(last, depth, upper)), warp.point(MPoint(first, depth, upper)),
    };
    const Corners sides{
        midpoint(corners[0], corners[1]), midpoint(corners[1], corners[2]),
        midpoint(corners[2], corners[3]), midpoint(corners[3], corners[0]),
    };
    auto opening = settings.wideWidth > 0 ? inset(corners, settings.wideWidth * 0.5) : std::vector<MPoint>{};
    const auto fin = settings.fin ? std::optional(finCorners(sides, *settings.fin)) : std::nullopt;
    const auto axes = resolveSignedShapeAxes(settings.firstAxis, settings.secondAxis);
    const auto x = axes.first.vector(), y = axes.second.vector();
    const AdjustmentTransform transform(settings.adjustment, x, y, x ^ y);
    auto geometry = std::make_shared<StaticGeometry>();

    LineGroups lines;
    if (!filled) {
        // 内枠も外周の辺と同じ境界で分け、Part に覆われた範囲を取り除く。
        appendBodyLoop(lines, corners, templateSettings);
        appendBodyLoop(lines, opening, templateSettings, &corners);
    }
    if (settings.guideLine) {
        lines.guides.push_back({sides[3], sides[1]});
        lines.guides.push_back({sides[0], sides[2]});
    }
    const auto offsetEndpoint = settings.offsetLine
        ? std::optional(transform.point(MPoint::origin + warp.center)) : std::nullopt;
    if (filled) {
        detail::buildFilledGeometry(*geometry, corners, lines.guides, transform, {
            std::move(opening), fin, offsetEndpoint, settings.part ? &*settings.part : nullptr,
            settings.wide && settings.wideWidth == 0, templateSettings,
        });
        return geometry;
    }

    if (fin) lines.fin = {{(*fin)[0], (*fin)[1]}, {(*fin)[1], (*fin)[2]}, {(*fin)[2], (*fin)[3]}};
    if (settings.part) detail::appendPartLines(*settings.part, corners, lines);
    GeometryBuilder builder(*geometry);
    const auto appendSegments = [&](const std::vector<LineSegment>& segments, bool templated) {
        for (const auto& line : segments) builder.appendLine(transform.point(line[0]), transform.point(line[1]), templated);
    };
    appendSegments(lines.body, false);
    for (const bool templated : {false, true}) {
        if (templated) appendSegments(lines.templateBody, true);
        if (templateSettings.guideLine == templated) appendSegments(lines.guides, templated);
        if (templateSettings.part == templated) appendSegments(lines.part, templated);
        if (templateSettings.fin == templated) appendSegments(lines.fin, templated);
        if (offsetEndpoint && templateSettings.offsetLine == templated)
            builder.appendLine(MPoint::origin, *offsetEndpoint, templated);
    }

    if (geometry->positions.empty()) {
        // 輪郭が点に縮退しても有限なフレーム範囲を返す。
        for (const auto& corner : corners) {
            const auto point = transform.point(corner);
            if (validPoint(point)) builder.appendPoint(point);
        }
        if (geometry->positions.empty()) builder.appendPoint(MPoint::origin);
    }
    return geometry;
}

}

MStatus SquareAttributes::initialize() {
    using Kind = fixedCube::AdjustmentAttributes::Kind;
    MStatus status;
    MFnNumericAttribute numeric;
    MFnUnitAttribute unit;

    std::size_t separatorIndex = 0;
    const auto addSeparator = [&] {
        const auto name = std::string(separatorIndex + 1, '_');
        return createSeparator(separators_[separatorIndex++], name);
    };

    axes_[0] = createSignedAxisAttribute("axis1", "axis1", 0, status);
    if (!status) return status;
    axes_[1] = createSignedAxisAttribute("axis2", "axis2", 2, status);
    if (!status) return status;
    status = addStaticAttributes({axes_[0], axes_[1]});
    if (!status) return status;
    status = addSeparator();
    if (!status) return status;

    for (std::size_t i = 0; i < offsets_.size(); ++i) {
        offsets_[i] = unit.create(offsetNames[i], offsetNames[i],
            MDistance(defaultOffsets[i], MDistance::kCentimeters), &status);
        if (!status) return status;
        status = addStaticAttribute(offsets_[i]);
        if (!status) return status;
    }
    status = addSeparator();
    if (!status) return status;

    for (std::size_t i = 0; i < scales_.size(); ++i) {
        scales_[i] = numeric.create(scaleNames[i], scaleNames[i], MFnNumericData::kDouble, 1.0, &status);
        if (!status) return status;
        status = addStaticAttribute(scales_[i]);
        if (!status) return status;
    }
    status = addSeparator();
    if (!status) return status;

    status = addToggle(fin_, "fin");
    if (!status) return status;
    status = finAttributes_.create();
    if (!status) return status;
    status = addStaticAttributes({finAttributes_.type, finAttributes_.height, finAttributes_.widthScale});
    if (!status) return status;
    status = addSeparator();
    if (!status) return status;

    status = partAttributes_.create();
    if (!status) return status;
    for (const auto& attribute : partAttributes_.inputs()) {
        status = addStaticAttribute(attribute);
        if (!status) return status;
    }
    status = addSeparator();
    if (!status) return status;

    status = addToggle(wide_, "wide");
    if (!status) return status;
    wideWidth_ = unit.create("wideWidth", "wideWidth", MDistance(0.05, MDistance::kCentimeters), &status);
    if (!status) return status;
    status = unit.setMin(0.0);
    if (!status) return status;
    status = addStaticAttribute(wideWidth_);
    if (!status) return status;
    status = addSeparator();
    if (!status) return status;
    status = addToggle(guideLine_, "guideLine");
    if (!status) return status;
    status = addSeparator();
    if (!status) return status;
    status = addToggle(offsetLine_, "offsetLine");
    if (!status) return status;
    status = addSeparator();
    if (!status) return status;

    rootSize_ = numeric.create("rootSize", "rootSize", MFnNumericData::kDouble, 1.0, &status);
    if (!status) return status;
    size_ = numeric.create("size", "size", MFnNumericData::kDouble, 1.0, &status);
    if (!status) return status;
    for (const auto result : {
        geoOffset_.create("geoOffset", "geoOffset", Kind::distance),
        geoRotate_.create("geoRotate", "geoRotate", Kind::angle),
        geoScale_.create("geoScale", "geoScale", Kind::number),
        axisOffset_.create("axisOffset", "axisOffset", Kind::distance, "123", "123"),
        axisRotate_.create("axisRotate", "axisRotate", Kind::angle, "123", "123"),
        axisScale_.create("axisScale", "axisScale", Kind::number, "123", "123"),
    }) if (!result) return result;
    return addStaticAttributes({rootSize_, geoOffset_.parent, geoRotate_.parent, geoScale_.parent,
        axisOffset_.parent, axisRotate_.parent, axisScale_.parent, size_});
}

MStatus SquareAttributes::lockSeparators(const MObject& node) const {
    for (const auto& attribute : separators_) {
        const auto status = MPlug(node, attribute).setLocked(true);
        if (!status) return status;
    }
    return MS::kSuccess;
}

bool SquareAttributes::contains(const MObject& attribute) const {
    for (const auto& input : axes_) if (input == attribute) return true;
    for (const auto& input : offsets_) if (input == attribute) return true;
    for (const auto& input : scales_) if (input == attribute) return true;
    return attribute == fin_ || finAttributes_.contains(attribute) ||
        partAttributes_.contains(attribute) || attribute == wide_ || attribute == wideWidth_ ||
        attribute == guideLine_ || attribute == offsetLine_ || attribute == rootSize_ || attribute == size_ ||
        geoOffset_.contains(attribute) || geoRotate_.contains(attribute) || geoScale_.contains(attribute) ||
        axisOffset_.contains(attribute) || axisRotate_.contains(attribute) || axisScale_.contains(attribute);
}

bool SquareAttributes::read(const MObject& node, std::shared_ptr<const StaticGeometry>& output, bool filled) const {
    return readGeometry(node, output, filled, {});
}

bool SquareAttributes::readGeometry(const MObject& node, std::shared_ptr<const StaticGeometry>& output, bool filled,
    const TemplateSettings& templateSettings) const {
    MStatus status;
    Settings settings;
    settings.firstAxis = MPlug(node, axes_[0]).asShort(&status);
    if (!status) return false;
    settings.secondAxis = MPlug(node, axes_[1]).asShort(&status);
    if (!status) return false;
    for (std::size_t i = 0; i < offsets_.size(); ++i) {
        settings.offsets[i] = MPlug(node, offsets_[i]).asMDistance(&status).asCentimeters();
        if (!status) return false;
    }

    // 第1軸側の辺は第3軸、第3軸側の辺は第1軸の倍率を FaceWarp へ渡す。
    constexpr unsigned int faceIndex[] = {1, 3, 8, 10};
    auto& adjustment = settings.adjustment;
    for (std::size_t i = 0; i < scales_.size(); ++i) {
        adjustment.faceScale[faceIndex[i]] = MPlug(node, scales_[i]).asDouble(&status);
        if (!status) return false;
    }

    adjustment.rootSize = MPlug(node, rootSize_).asDouble(&status);
    if (!status) return false;
    adjustment.size = MPlug(node, size_).asDouble(&status);
    if (!status || !geoOffset_.read(node, adjustment.translate) || !geoRotate_.read(node, adjustment.rotate) ||
        !geoScale_.read(node, adjustment.scale) || !axisOffset_.read(node, adjustment.axisTranslate) ||
        !axisRotate_.read(node, adjustment.axisRotate) || !axisScale_.read(node, adjustment.axisScale)) return false;

    if (MPlug(node, fin_).asBool(&status)) {
        if (!finAttributes_.read(node, settings.fin.emplace())) return false;
        if (settings.fin->height == 0) settings.fin.reset();
    }
    if (!status) return false;
    if (MPlug(node, partAttributes_.enabled).asBool(&status)) {
        if (!partAttributes_.read(node, settings.part.emplace())) return false;
        const auto& part = *settings.part;
        if (part.size == 0 || (part.type == 1 && part.primarySizeScale == 0 && part.otherSizeScale == 0))
            settings.part.reset();
    }
    if (!status) return false;
    settings.wide = MPlug(node, wide_).asBool(&status);
    if (settings.wide) {
        settings.wideWidth = MPlug(node, wideWidth_).asMDistance(&status).asCentimeters();
        if (!status) return false;
        if (!std::isfinite(settings.wideWidth) || settings.wideWidth < 0) settings.wideWidth = 0;
    }
    if (!status) return false;
    settings.guideLine = MPlug(node, guideLine_).asBool(&status);
    if (!status) return false;
    settings.offsetLine = MPlug(node, offsetLine_).asBool(&status);
    if (!status) return false;

    if (settings.usesStockGeometry(filled) && !templateSettings.body) output.reset();
    else output = buildGeometry(settings, filled, templateSettings);
    return true;
}

MStatus TemplateSquareAttributes::initialize() {
    auto status = SquareAttributes::initialize();
    if (!status) return status;
    status = createSeparator(separator_, "___________");
    if (!status) return status;
    status = addToggle(bodyTemplate_, "bodyTmp");
    if (!status) return status;

    MFnNumericAttribute numeric;
    rate_ = numeric.create("rateTmp", "rateTmp", MFnNumericData::kDouble, 0.7, &status);
    if (!status) return status;
    status = numeric.setMin(0.0);
    if (!status) return status;
    status = numeric.setMax(1.0);
    if (!status) return status;
    status = addStaticAttribute(rate_);
    if (!status) return status;
    status = addToggle(invert_, "invertTmp");
    if (!status) return status;
    status = addToggle(part_, "partTmp");
    if (!status) return status;
    status = addToggle(fin_, "finTmp");
    if (!status) return status;
    status = addToggle(guideLine_, "guideTmp");
    if (!status) return status;
    return addToggle(offsetLine_, "offsetTmp");
}

MStatus TemplateSquareAttributes::lockSeparators(const MObject& node) const {
    const auto status = SquareAttributes::lockSeparators(node);
    return status ? MPlug(node, separator_).setLocked(true) : status;
}

bool TemplateSquareAttributes::contains(const MObject& attribute) const {
    return SquareAttributes::contains(attribute) || attribute == bodyTemplate_ || attribute == rate_ ||
        attribute == invert_ || attribute == part_ || attribute == fin_ || attribute == guideLine_ ||
        attribute == offsetLine_;
}

bool TemplateSquareAttributes::read(const MObject& node, std::shared_ptr<const StaticGeometry>& output, bool filled) const {
    MStatus status;
    TemplateSettings settings;
    settings.body = MPlug(node, bodyTemplate_).asBool(&status);
    if (!status) return false;
    if (settings.body && !filled) {
        const double rate = MPlug(node, rate_).asDouble(&status);
        if (!status) return false;
        if (std::isfinite(rate)) settings.rate = std::clamp(rate, 0.0, 1.0);
        settings.invert = MPlug(node, invert_).asBool(&status);
        if (!status) return false;
        settings.body = settings.invert ? settings.rate < 1 : settings.rate > 0;
    }
    settings.part = MPlug(node, part_).asBool(&status);
    if (!status) return false;
    settings.fin = MPlug(node, fin_).asBool(&status);
    if (!status) return false;
    settings.guideLine = MPlug(node, guideLine_).asBool(&status);
    if (!status) return false;
    settings.offsetLine = MPlug(node, offsetLine_).asBool(&status);
    return status && readGeometry(node, output, filled, settings);
}

}
