#pragma once

#include "bdUtilNodes/draw/FilledCubeDraw.h"

#include <atomic>
#include <mutex>
#include <maya/MPxLocatorNode.h>
#include <maya/MStatus.h>
#include <maya/MString.h>
#include <maya/MTypeId.h>

namespace bdUtilNodes::fixedCube {
struct ShapeAttributes;
}

namespace bdUtilNodes::unifiedCube {

class StyleState {
public:
    std::uint64_t revision() const { return style_.load(std::memory_order_acquire); }
    static bool isFill(std::uint64_t snapshot) { return (snapshot & 1) != 0; }
    bool isFill() const { return isFill(revision()); }
    bool readFillGeometry(filledCube::ShapeSample& output) const;

protected:
    StyleState(const MPxLocatorNode& owner, const fixedCube::ShapeAttributes& attributes,
        const std::atomic<std::uint64_t>& shapeRevision);
    void setFill(bool fill);

private:
    const MPxLocatorNode& owner_;
    const fixedCube::ShapeAttributes& attributes_;
    const std::atomic<std::uint64_t>& shapeRevision_;
    // 下位ビットと更新世代をまとめ、描画側から同じ状態を参照できるようにする。
    std::atomic<std::uint64_t> style_{0};
    mutable std::mutex fillMutex_;
    mutable filledCube::ShapeSample fillGeometry_{1, nullptr};
};

const StyleState* styleNode(const MObject&);

extern const MString fixedName, deformableName, fixedClassification, deformableClassification, registrant;
extern const MTypeId fixedId, deformableId;
extern const MString baseBoundsCommandName;
void* createBaseBoundsCommand();
void* createFixed();
void* createDeformable();
MStatus initializeFixed();
MStatus initializeDeformable();

}
