#pragma once

#include <array>
#include <atomic>
#include <cmath>
#include <iomanip>
#include <mutex>
#include <optional>
#include <ostream>
#include <utility>
#include <vector>

#include <maya/MDagPath.h>
#include <maya/MDrawContext.h>
#include <maya/MHWGeometry.h>
#include <maya/MMatrix.h>
#include <maya/MObjectHandle.h>
#include <maya/MShaderManager.h>
#include <maya/MStringArray.h>

namespace cubeResearch::frameDrawTrace {

struct Source {
    MDagPath path;
    MUint64 itemId = 0;
    MUint64 sourceItemId = 0;
    bool consolidated = false;
    bool multiDraw = false;
    std::optional<int> indexLength;
    std::optional<std::array<double, 3>> translation;
};

struct Callback {
    MString panel;
    MStringArray semantics;
    MUint64 stamp = 0;
    bool viewport = false;
    bool color = false;
    bool multiDraw = false;
    int nullItems = 0;
    int emptyMappings = 0;
    std::vector<Source> sources;
};

inline std::mutex mutex;
inline std::atomic<unsigned long long> epoch{0};
inline std::vector<Callback> callbacks;
inline unsigned int droppedCallbacks = 0;
inline std::size_t sourceCount = 0;

// シェーダーに渡されたパスはコピーに留める。ノードと名前の照会はコマンド内で行う。
inline void capture(MHWRender::MDrawContext& context, const MHWRender::MRenderItemList& items,
                    MHWRender::MShaderInstance*) {
    const auto interval = epoch.load(std::memory_order_acquire);
    if (!(interval & 1)) return;
    Callback sample;
    sample.stamp = context.getFrameStamp();
    sample.viewport = context.renderingDestination(sample.panel) == MHWRender::MFrameContext::k3dViewport;
    sample.semantics = context.getPassContext().passSemantics();
    sample.multiDraw = context.isMultiDraw();
    for (unsigned int i = 0; i < sample.semantics.length(); ++i) {
        if (sample.semantics[i] == MHWRender::MPassContext::kColorPassSemantic) sample.color = true;
    }
    for (int i = 0; i < items.length(); ++i) {
        const auto* item = items.itemAt(i);
        if (!item) {
            ++sample.nullItems;
            continue;
        }
        Source source;
        source.itemId = item->InternalObjectId();
        source.multiDraw = item->isMultiDraw();
        source.consolidated = item->isConsolidated();
        if (source.consolidated) {
            MHWRender::MGeometryIndexMapping mapping;
            item->sourceIndexMapping(mapping);
            const int count = mapping.geometryCount();
            if (count <= 0) ++sample.emptyMappings;
            for (int j = 0; j < count; ++j) {
                source.path = mapping.dagPath(j);
                const int length = mapping.indexLength(j);
                source.indexLength = length >= 0 ? std::optional<int>(length) : std::nullopt;
                const auto* original = mapping.sourceRenderItem(j);
                source.sourceItemId = original ? original->InternalObjectId() : 0;
                sample.sources.push_back(source);
            }
        } else {
            source.path = item->sourceDagPath();
            source.sourceItemId = source.itemId;
            MMatrix world;
            if (item->getMatrix(world) && std::isfinite(world[3][0]) &&
                    std::isfinite(world[3][1]) && std::isfinite(world[3][2])) {
                source.translation = {{world[3][0], world[3][1], world[3][2]}};
            }
            sample.sources.push_back(std::move(source));
        }
    }
    std::lock_guard<std::mutex> lock(mutex);
    if (epoch.load(std::memory_order_relaxed) != interval) return;
    if (sourceCount + sample.sources.size() > 65536 || callbacks.size() >= 65536) {
        ++droppedCallbacks;
        return;
    }
    sourceCount += sample.sources.size();
    callbacks.push_back(std::move(sample));
}

inline void begin() {
    std::lock_guard<std::mutex> lock(mutex);
    callbacks.clear();
    sourceCount = 0;
    droppedCallbacks = 0;
    // 奇数だけを計測区間とし、前区間から遅れて戻った callback は記録しない。
    const auto next = (epoch.load(std::memory_order_relaxed) | 1ULL) + 2;
    epoch.store(next, std::memory_order_release);
}

inline void writeString(std::ostream& out, const MString& value) {
    out << '"';
    for (const auto* p = value.asUTF8(); *p; ++p) {
        const auto ch = static_cast<unsigned char>(*p);
        if (ch == '"' || ch == '\\') out << '\\';
        if (ch < 32) {
            constexpr char hex[] = "0123456789abcdef";
            out << "\\u00" << hex[ch >> 4] << hex[ch & 15];
        } else out << *p;
    }
    out << '"';
}

inline void write(std::ostream& out) {
    std::vector<Callback> samples;
    unsigned int dropped;
    {
        std::lock_guard<std::mutex> lock(mutex);
        epoch.store(epoch.load(std::memory_order_relaxed) & ~1ULL, std::memory_order_release);
        samples.swap(callbacks);
        dropped = droppedCallbacks;
    }
    out << ",\"draw\":{\"sourceColumns\":[\"shapeHash\",\"itemId\",\"sourceItemId\",\"consolidated\","
           "\"indexLength\",\"worldX\",\"worldY\",\"worldZ\",\"multiDrawItem\",\"sourceDagPath\"],"
           "\"droppedCallbacks\":" << dropped << ",\"callbacks\":[" << std::boolalpha;
    for (std::size_t i = 0; i < samples.size(); ++i) {
        const auto& sample = samples[i];
        if (i) out << ',';
        out << "{\"panel\":";
        writeString(out, sample.panel);
        out << ",\"viewport\":" << sample.viewport << ",\"color\":" << sample.color
            << ",\"stamp\":" << sample.stamp << ",\"multiDraw\":" << sample.multiDraw
            << ",\"nullItems\":" << sample.nullItems << ",\"emptyMappings\":" << sample.emptyMappings
            << ",\"semantics\":[";
        for (unsigned int j = 0; j < sample.semantics.length(); ++j) {
            if (j) out << ',';
            writeString(out, sample.semantics[j]);
        }
        out << "],\"sources\":[";
        for (std::size_t j = 0; j < sample.sources.size(); ++j) {
            const auto& source = sample.sources[j];
            if (j) out << ',';
            MStatus status;
            const auto object = source.path.isValid() ? source.path.node(&status) : MObject::kNullObj;
            const bool hasPath = !object.isNull() && status;
            out << '[';
            if (hasPath) out << MObjectHandle(object).hashCode(); else out << "null";
            out << ',' << source.itemId << ',' << source.sourceItemId << ',' << source.consolidated << ',';
            if (source.indexLength) out << *source.indexLength; else out << "null";
            if (source.translation) {
                for (const auto value : *source.translation) out << ',' << std::setprecision(17) << value;
            } else out << ",null,null,null";
            out << ',' << source.multiDraw << ',';
            if (hasPath) writeString(out, source.path.fullPathName()); else out << "null";
            out << ']';
        }
        out << "]}";
    }
    out << "]}";
}
}
