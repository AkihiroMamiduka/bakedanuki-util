#include "bdUtilNodes/nodes/SquareShape.h"
#include "bdUtilNodes/nodes/ArcAdjustment.h"
#include "bdUtilNodes/nodes/ArcGeometry.h"
#include "bdUtilNodes/nodes/ArcShape.h"
#include "bdUtilNodes/nodes/ArrowPlanarAdjustment.h"
#include "bdUtilNodes/nodes/ArrowPlanarGeometry.h"
#include "bdUtilNodes/nodes/ArrowPlanarShape.h"
#include "bdUtilNodes/nodes/ArrowSpatialAdjustment.h"
#include "bdUtilNodes/nodes/ArrowSpatialShape.h"
#include "bdUtilNodes/nodes/CapsuleAdjustment.h"
#include "bdUtilNodes/nodes/CapsuleShape.h"
#include "bdUtilNodes/nodes/CircleAdjustment.h"
#include "bdUtilNodes/nodes/CircleArrowAxialAdjustment.h"
#include "bdUtilNodes/nodes/CircleArrowAxialShape.h"
#include "bdUtilNodes/nodes/CircleArrowPlanarAdjustment.h"
#include "bdUtilNodes/nodes/CircleArrowPlanarGeometry.h"
#include "bdUtilNodes/nodes/CircleArrowPlanarShape.h"
#include "bdUtilNodes/nodes/CircleArrowSpatialAdjustment.h"
#include "bdUtilNodes/nodes/CircleArrowSpatialShape.h"
#include "bdUtilNodes/nodes/CircleShape.h"
#include "bdUtilNodes/nodes/CrossArcAxialShape.h"
#include "bdUtilNodes/nodes/CrossArcRadialShape.h"
#include "bdUtilNodes/nodes/CtrlShpLocator.h"
#include "bdUtilNodes/draw/CubeDisplayColor.h"
#include "bdUtilNodes/draw/CubeDrawSettings.h"
#include "bdUtilNodes/draw/FilledCubeDraw.h"
#include "bdUtilNodes/nodes/CylinderAdjustment.h"
#include "bdUtilNodes/nodes/CylinderShape.h"
#include "bdUtilNodes/nodes/DiamondAdjustment.h"
#include "bdUtilNodes/nodes/DiamondArrowAxialAdjustment.h"
#include "bdUtilNodes/nodes/DiamondArrowAxialShape.h"
#include "bdUtilNodes/nodes/DiamondArrowPlanarAdjustment.h"
#include "bdUtilNodes/nodes/DiamondArrowPlanarGeometry.h"
#include "bdUtilNodes/nodes/DiamondArrowPlanarShape.h"
#include "bdUtilNodes/nodes/DiamondArrowSpatialAdjustment.h"
#include "bdUtilNodes/nodes/DiamondArrowSpatialShape.h"
#include "bdUtilNodes/nodes/DiamondShape.h"
#include "bdUtilNodes/nodes/GearAdjustment.h"
#include "bdUtilNodes/nodes/GearShape.h"
#include "bdUtilNodes/nodes/LocatorChannelBox.h"
#include "bdUtilNodes/nodes/OctahedronAdjustment.h"
#include "bdUtilNodes/nodes/OctahedronShape.h"
#include "bdUtilNodes/nodes/SphereAdjustment.h"
#include "bdUtilNodes/nodes/SphereShape.h"
#include "bdUtilNodes/nodes/SquareAdjustment.h"
#include "bdUtilNodes/nodes/SquareArrowAxialAdjustment.h"
#include "bdUtilNodes/nodes/SquareArrowAxialShape.h"
#include "bdUtilNodes/nodes/SquareArrowPlanarAdjustment.h"
#include "bdUtilNodes/nodes/SquareArrowPlanarGeometry.h"
#include "bdUtilNodes/nodes/SquareArrowPlanarShape.h"
#include "bdUtilNodes/nodes/SquareArrowSpatialAdjustment.h"
#include "bdUtilNodes/nodes/SquareArrowSpatialShape.h"
#include "bdUtilNodes/nodes/TriangleAdjustment.h"
#include "bdUtilNodes/nodes/TriangleShape.h"
#include "ControllerDrawAttributes.h"
#include "PlanarDeformationNode.h"
#include "DeformableCubeDisplayStateCache.h"

#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <iterator>
#include <memory>
#include <mutex>
#include <type_traits>

#include <maya/MBoundingBox.h>
#include <maya/M3dView.h>
#include <maya/MCacheSchema.h>
#include <maya/MDagPath.h>
#include <maya/MFnDependencyNode.h>
#include <maya/MFrameContext.h>
#include <maya/MHWGeometry.h>
#include <maya/MNodeCacheSetupInfo.h>
#include <maya/MObjectHandle.h>
#include <maya/MPxGeometryOverride.h>
#include <maya/MPxLocatorNode.h>
#include <maya/MPxSubSceneOverride.h>
#include <maya/MPlug.h>
#include <maya/MSelectionMask.h>
#include <maya/MVector.h>
#include <maya/MViewport2Renderer.h>

namespace bdUtilNodes::squareShape {

const ShapeType fixed{"bdCtrlShp_Square", MTypeId(0x00142723), "drawdb/geometry/bdCtrlShp_Square"};
const ShapeType deformable{"bdCtrlShp_DeformableSquare", MTypeId(0x00142724),
    "drawdb/subscene/bdCtrlShp_DeformableSquare"};
const MString registrant("bdSquareShape");

namespace {
using namespace MHWRender;
using filledCube::DisplayState;
using fixedCube::DrawSettings;
using arcShape::ArcAttributes;
using arrowPlanarShape::ArrowPlanarAttributes;
using arrowSpatialShape::ArrowSpatialAttributes;
using capsuleShape::CapsuleAttributes;
using circleArrowAxialShape::CircleArrowAxialAttributes;
using circleArrowPlanarShape::CircleArrowPlanarAttributes;
using circleArrowSpatialShape::CircleArrowSpatialAttributes;
using circleShape::CircleAttributes;
using crossArcAxialShape::CrossArcAxialAttributes;
using crossArcRadialShape::CrossArcRadialAttributes;
using cylinderShape::CylinderAttributes;
using diamondArrowAxialShape::DiamondArrowAxialAttributes;
using diamondArrowPlanarShape::DiamondArrowPlanarAttributes;
using diamondArrowSpatialShape::DiamondArrowSpatialAttributes;
using diamondShape::DiamondAttributes;
using gearShape::GearAttributes;
using octahedronShape::OctahedronAttributes;
using sphereShape::SphereAttributes;
using squareArrowAxialShape::SquareArrowAxialAttributes;
using squareArrowPlanarShape::SquareArrowPlanarAttributes;
using squareArrowSpatialShape::SquareArrowSpatialAttributes;
using triangleShape::TriangleAttributes;
namespace displayCache = bdUtilNodes::deformableCubeDisplay;

constexpr float points[][3] = {
    {-0.5f, 0.0f, -0.5f}, {0.5f, 0.0f, -0.5f}, {0.5f, 0.0f, 0.5f}, {-0.5f, 0.0f, 0.5f},
};
constexpr unsigned int edges[] = {0, 1, 1, 2, 2, 3, 3, 0};
const MString lineItemName("bdSquareLines");
const MString faceItemName("bdSquareFillFaces");
const MString fillLineItemName("bdSquareFillLines");
const MString arcLineItemName("bdArcLines");
const MString arcFaceItemName("bdArcFillFaces");
const MString arcFillLineItemName("bdArcFillLines");
const MString arrowPlanarLineItemName("bdArrowPlanarLines");
const MString arrowPlanarFaceItemName("bdArrowPlanarFillFaces");
const MString arrowPlanarFillLineItemName("bdArrowPlanarFillLines");
const MString arrowSpatialLineItemName("bdArrowSpatialLines");
const MString arrowSpatialFaceItemName("bdArrowSpatialFillFaces");
const MString arrowSpatialFillLineItemName("bdArrowSpatialFillLines");
const MString capsuleLineItemName("bdCapsuleLines");
const MString capsuleFaceItemName("bdCapsuleFillFaces");
const MString capsuleFillLineItemName("bdCapsuleFillLines");
const MString circleLineItemName("bdCircleLines");
const MString circleFaceItemName("bdCircleFillFaces");
const MString circleFillLineItemName("bdCircleFillLines");
const MString circleArrowAxialLineItemName("bdCircleArrowAxialLines");
const MString circleArrowAxialFaceItemName("bdCircleArrowAxialFillFaces");
const MString circleArrowAxialFillLineItemName("bdCircleArrowAxialFillLines");
const MString circleArrowPlanarLineItemName("bdCircleArrowPlanarLines");
const MString circleArrowPlanarFaceItemName("bdCircleArrowPlanarFillFaces");
const MString circleArrowPlanarFillLineItemName("bdCircleArrowPlanarFillLines");
const MString circleArrowSpatialLineItemName("bdCircleArrowSpatialLines");
const MString circleArrowSpatialFaceItemName("bdCircleArrowSpatialFillFaces");
const MString circleArrowSpatialFillLineItemName("bdCircleArrowSpatialFillLines");
const MString crossArcAxialLineItemName("bdCrossArcAxialLines");
const MString crossArcAxialFaceItemName("bdCrossArcAxialFillFaces");
const MString crossArcAxialFillLineItemName("bdCrossArcAxialFillLines");
const MString crossArcRadialLineItemName("bdCrossArcRadialLines");
const MString crossArcRadialFaceItemName("bdCrossArcRadialFillFaces");
const MString crossArcRadialFillLineItemName("bdCrossArcRadialFillLines");
const MString cylinderLineItemName("bdCylinderLines");
const MString cylinderFaceItemName("bdCylinderFillFaces");
const MString cylinderFillLineItemName("bdCylinderFillLines");
const MString diamondLineItemName("bdDiamondLines");
const MString diamondFaceItemName("bdDiamondFillFaces");
const MString diamondFillLineItemName("bdDiamondFillLines");
const MString diamondArrowAxialLineItemName("bdDiamondArrowAxialLines");
const MString diamondArrowAxialFaceItemName("bdDiamondArrowAxialFillFaces");
const MString diamondArrowAxialFillLineItemName("bdDiamondArrowAxialFillLines");
const MString diamondArrowPlanarLineItemName("bdDiamondArrowPlanarLines");
const MString diamondArrowPlanarFaceItemName("bdDiamondArrowPlanarFillFaces");
const MString diamondArrowPlanarFillLineItemName("bdDiamondArrowPlanarFillLines");
const MString diamondArrowSpatialLineItemName("bdDiamondArrowSpatialLines");
const MString diamondArrowSpatialFaceItemName("bdDiamondArrowSpatialFillFaces");
const MString diamondArrowSpatialFillLineItemName("bdDiamondArrowSpatialFillLines");
const MString gearLineItemName("bdGearLines");
const MString gearFaceItemName("bdGearFillFaces");
const MString gearFillLineItemName("bdGearFillLines");
const MString octahedronLineItemName("bdOctahedronLines");
const MString octahedronFaceItemName("bdOctahedronFillFaces");
const MString octahedronFillLineItemName("bdOctahedronFillLines");
const MString sphereLineItemName("bdSphereLines");
const MString sphereFaceItemName("bdSphereFillFaces");
const MString sphereFillLineItemName("bdSphereFillLines");
const MString squareArrowAxialLineItemName("bdSquareArrowAxialLines");
const MString squareArrowAxialFaceItemName("bdSquareArrowAxialFillFaces");
const MString squareArrowAxialFillLineItemName("bdSquareArrowAxialFillLines");
const MString squareArrowPlanarLineItemName("bdSquareArrowPlanarLines");
const MString squareArrowPlanarFaceItemName("bdSquareArrowPlanarFillFaces");
const MString squareArrowPlanarFillLineItemName("bdSquareArrowPlanarFillLines");
const MString squareArrowSpatialLineItemName("bdSquareArrowSpatialLines");
const MString squareArrowSpatialFaceItemName("bdSquareArrowSpatialFillFaces");
const MString squareArrowSpatialFillLineItemName("bdSquareArrowSpatialFillLines");
const MString triangleLineItemName("bdTriangleLines");
const MString triangleFaceItemName("bdTriangleFillFaces");
const MString triangleFillLineItemName("bdTriangleFillLines");
const MString templateStrokeItemName("bdSquareTemplateStroke");
const MString templateFaceItemName("bdSquareTemplateFace");
constexpr unsigned int faces[] = {0, 1, 2, 0, 2, 3, 0, 2, 1, 0, 3, 2};
SquareAttributes fixedAttributes;
SquareAttributes deformableAttributes;
ArcAttributes fixedRadialAttributes(false);
ArcAttributes deformableRadialAttributes(false);
ArcAttributes fixedAxialAttributes(true);
ArcAttributes deformableAxialAttributes(true);
ArrowPlanarAttributes fixedArrowPlanarAttributes;
ArrowPlanarAttributes deformableArrowPlanarAttributes;
ArrowSpatialAttributes fixedArrowSpatialAttributes;
ArrowSpatialAttributes deformableArrowSpatialAttributes;
CapsuleAttributes fixedCapsuleAttributes;
CapsuleAttributes deformableCapsuleAttributes;
CircleAttributes fixedCircleAttributes;
CircleAttributes deformableCircleAttributes;
CircleArrowAxialAttributes fixedCircleArrowAxialAttributes;
CircleArrowAxialAttributes deformableCircleArrowAxialAttributes;
CircleArrowPlanarAttributes fixedCircleArrowPlanarAttributes;
CircleArrowPlanarAttributes deformableCircleArrowPlanarAttributes;
CircleArrowSpatialAttributes fixedCircleArrowSpatialAttributes;
CircleArrowSpatialAttributes deformableCircleArrowSpatialAttributes;
CrossArcAxialAttributes fixedCrossArcAxialAttributes;
CrossArcAxialAttributes deformableCrossArcAxialAttributes;
CrossArcRadialAttributes fixedCrossArcRadialAttributes;
CrossArcRadialAttributes deformableCrossArcRadialAttributes;
CylinderAttributes fixedCylinderAttributes;
CylinderAttributes deformableCylinderAttributes;
DiamondAttributes fixedDiamondAttributes;
DiamondAttributes deformableDiamondAttributes;
DiamondArrowAxialAttributes fixedDiamondArrowAxialAttributes;
DiamondArrowAxialAttributes deformableDiamondArrowAxialAttributes;
DiamondArrowPlanarAttributes fixedDiamondArrowPlanarAttributes;
DiamondArrowPlanarAttributes deformableDiamondArrowPlanarAttributes;
DiamondArrowSpatialAttributes fixedDiamondArrowSpatialAttributes;
DiamondArrowSpatialAttributes deformableDiamondArrowSpatialAttributes;
GearAttributes fixedGearAttributes;
GearAttributes deformableGearAttributes;
OctahedronAttributes fixedOctahedronAttributes;
OctahedronAttributes deformableOctahedronAttributes;
SphereAttributes fixedSphereAttributes;
SphereAttributes deformableSphereAttributes;
SquareArrowAxialAttributes fixedSquareArrowAxialAttributes;
SquareArrowAxialAttributes deformableSquareArrowAxialAttributes;
SquareArrowPlanarAttributes fixedSquareArrowPlanarAttributes;
SquareArrowPlanarAttributes deformableSquareArrowPlanarAttributes;
SquareArrowSpatialAttributes fixedSquareArrowSpatialAttributes;
SquareArrowSpatialAttributes deformableSquareArrowSpatialAttributes;
TriangleAttributes fixedTriangleAttributes;
TriangleAttributes deformableTriangleAttributes;

template<class Attributes>
MBoundingBox stockBounds() {
    if constexpr (std::is_same_v<Attributes, ArcAttributes>) {
        return arcShape::stockGeometry()->bounds;
    } else if constexpr (std::is_same_v<Attributes, ArrowPlanarAttributes>) {
        return arrowPlanarShape::stockGeometry(false).bounds;
    } else if constexpr (std::is_same_v<Attributes, ArrowSpatialAttributes>) {
        return arrowSpatialShape::stockGeometry(false).bounds;
    } else if constexpr (std::is_same_v<Attributes, CapsuleAttributes>) {
        return capsuleShape::stockGeometry(false).bounds;
    } else if constexpr (std::is_same_v<Attributes, CircleArrowAxialAttributes>) {
        return circleArrowAxialShape::stockGeometry(false).bounds;
    } else if constexpr (std::is_same_v<Attributes, CircleArrowPlanarAttributes>) {
        return circleArrowPlanarShape::stockGeometry(false).bounds;
    } else if constexpr (std::is_same_v<Attributes, CircleArrowSpatialAttributes>) {
        return circleArrowSpatialShape::stockGeometry(false).bounds;
    } else if constexpr (std::is_same_v<Attributes, CrossArcAxialAttributes>) {
        return crossArcAxialShape::stockGeometry()->bounds;
    } else if constexpr (std::is_same_v<Attributes, CrossArcRadialAttributes>) {
        return crossArcRadialShape::stockGeometry()->bounds;
    } else if constexpr (std::is_same_v<Attributes, CylinderAttributes>) {
        return cylinderShape::stockGeometry(false).bounds;
    } else if constexpr (std::is_same_v<Attributes, DiamondArrowAxialAttributes>) {
        return diamondArrowAxialShape::stockGeometry(false).bounds;
    } else if constexpr (std::is_same_v<Attributes, DiamondArrowPlanarAttributes>) {
        return diamondArrowPlanarShape::stockGeometry(false).bounds;
    } else if constexpr (std::is_same_v<Attributes, DiamondArrowSpatialAttributes>) {
        return diamondArrowSpatialShape::stockGeometry(false).bounds;
    } else if constexpr (std::is_same_v<Attributes, GearAttributes>) {
        return gearShape::stockGeometry(false).bounds;
    } else if constexpr (std::is_same_v<Attributes, OctahedronAttributes>) {
        return octahedronShape::stockGeometry(false).bounds;
    } else if constexpr (std::is_same_v<Attributes, SphereAttributes>) {
        return sphereShape::stockGeometry(false).bounds;
    } else if constexpr (std::is_same_v<Attributes, SquareArrowAxialAttributes>) {
        return squareArrowAxialShape::stockGeometry(false).bounds;
    } else if constexpr (std::is_same_v<Attributes, SquareArrowPlanarAttributes>) {
        return squareArrowPlanarShape::stockGeometry(false).bounds;
    } else if constexpr (std::is_same_v<Attributes, SquareArrowSpatialAttributes>) {
        return squareArrowSpatialShape::stockGeometry(false).bounds;
    } else if constexpr (std::is_same_v<Attributes, TriangleAttributes>) {
        return triangleShape::stockGeometry(false).bounds;
    } else {
        return MBoundingBox(MPoint(-0.5, 0.0, -0.5), MPoint(0.5, 0.0, 0.5));
    }
}

template<class Attributes>
const StaticGeometry* stockShape(bool fill = false) {
    if constexpr (std::is_same_v<Attributes, ArcAttributes>) {
        return arcShape::stockGeometry().get();
    } else if constexpr (std::is_same_v<Attributes, ArrowPlanarAttributes>) {
        return &arrowPlanarShape::stockGeometry(fill);
    } else if constexpr (std::is_same_v<Attributes, ArrowSpatialAttributes>) {
        return &arrowSpatialShape::stockGeometry(fill);
    } else if constexpr (std::is_same_v<Attributes, CapsuleAttributes>) {
        return &capsuleShape::stockGeometry(fill);
    } else if constexpr (std::is_same_v<Attributes, CircleAttributes>) {
        return &circleShape::stockGeometry(fill);
    } else if constexpr (std::is_same_v<Attributes, CircleArrowAxialAttributes>) {
        return &circleArrowAxialShape::stockGeometry(fill);
    } else if constexpr (std::is_same_v<Attributes, CircleArrowPlanarAttributes>) {
        return &circleArrowPlanarShape::stockGeometry(fill);
    } else if constexpr (std::is_same_v<Attributes, CircleArrowSpatialAttributes>) {
        return &circleArrowSpatialShape::stockGeometry(fill);
    } else if constexpr (std::is_same_v<Attributes, CrossArcAxialAttributes>) {
        return crossArcAxialShape::stockGeometry().get();
    } else if constexpr (std::is_same_v<Attributes, CrossArcRadialAttributes>) {
        return crossArcRadialShape::stockGeometry().get();
    } else if constexpr (std::is_same_v<Attributes, CylinderAttributes>) {
        return &cylinderShape::stockGeometry(fill);
    } else if constexpr (std::is_same_v<Attributes, DiamondArrowAxialAttributes>) {
        return &diamondArrowAxialShape::stockGeometry(fill);
    } else if constexpr (std::is_same_v<Attributes, DiamondArrowPlanarAttributes>) {
        return &diamondArrowPlanarShape::stockGeometry(fill);
    } else if constexpr (std::is_same_v<Attributes, DiamondArrowSpatialAttributes>) {
        return &diamondArrowSpatialShape::stockGeometry(fill);
    } else if constexpr (std::is_same_v<Attributes, DiamondAttributes>) {
        return &diamondShape::stockGeometry(fill);
    } else if constexpr (std::is_same_v<Attributes, GearAttributes>) {
        return &gearShape::stockGeometry(fill);
    } else if constexpr (std::is_same_v<Attributes, OctahedronAttributes>) {
        return &octahedronShape::stockGeometry(fill);
    } else if constexpr (std::is_same_v<Attributes, SphereAttributes>) {
        return &sphereShape::stockGeometry(fill);
    } else if constexpr (std::is_same_v<Attributes, SquareArrowAxialAttributes>) {
        return &squareArrowAxialShape::stockGeometry(fill);
    } else if constexpr (std::is_same_v<Attributes, SquareArrowPlanarAttributes>) {
        return &squareArrowPlanarShape::stockGeometry(fill);
    } else if constexpr (std::is_same_v<Attributes, SquareArrowSpatialAttributes>) {
        return &squareArrowSpatialShape::stockGeometry(fill);
    } else if constexpr (std::is_same_v<Attributes, TriangleAttributes>) {
        return &triangleShape::stockGeometry(fill);
    } else {
        return nullptr;
    }
}

template<class Attributes, bool SeparateStyles =
    std::is_same_v<Attributes, ArrowPlanarAttributes> || std::is_same_v<Attributes, ArrowSpatialAttributes> ||
    std::is_same_v<Attributes, CapsuleAttributes> ||
    std::is_same_v<Attributes, CircleArrowAxialAttributes> || std::is_same_v<Attributes, CircleArrowPlanarAttributes> ||
    std::is_same_v<Attributes, CircleArrowSpatialAttributes> || std::is_same_v<Attributes, CircleAttributes> ||
    std::is_same_v<Attributes, CylinderAttributes> ||
    std::is_same_v<Attributes, DiamondArrowAxialAttributes> ||
    std::is_same_v<Attributes, DiamondArrowPlanarAttributes> ||
    std::is_same_v<Attributes, DiamondArrowSpatialAttributes> || std::is_same_v<Attributes, DiamondAttributes> ||
    std::is_same_v<Attributes, GearAttributes> || std::is_same_v<Attributes, OctahedronAttributes> ||
    std::is_same_v<Attributes, SphereAttributes> ||
    std::is_same_v<Attributes, SquareArrowAxialAttributes> || std::is_same_v<Attributes, SquareArrowPlanarAttributes> ||
    std::is_same_v<Attributes, SquareArrowSpatialAttributes> || std::is_same_v<Attributes, TriangleAttributes>>
struct StockShapes {
    const StaticGeometry* get(bool) const { return shape; }
    const StaticGeometry* const shape = stockShape<Attributes>();
};

template<class Attributes>
struct StockShapes<Attributes, true> {
    const StaticGeometry* get(bool fill) const { return shapes[fill]; }
    const StaticGeometry* const shapes[2] = {stockShape<Attributes>(), stockShape<Attributes>(true)};
};

MSelectionMask selectionMask(bool selectable) {
    return selectable ? MSelectionMask(MSelectionMask::kSelectLocators) : MSelectionMask();
}

class PlanarLocatorNode : public CtrlShpLocator {
public:
    bool isBounded() const override { return true; }
    MSelectionMask getShapeSelectionMask() const override { return selectionMask(true); }

    void getCacheSetup(
        const MEvaluationNode& evaluationNode,
        MNodeCacheDisablingInfo& disablingInfo,
        MNodeCacheSetupInfo& setupInfo,
        MObjectArray& monitoredAttributes
    ) const override {
        MPxLocatorNode::getCacheSetup(evaluationNode, disablingInfo, setupInfo, monitoredAttributes);
        // キャッシュ復元時にも親の姿勢をビューポートへ反映する。
        setupInfo.setPreference(MNodeCacheSetupInfo::kWantToCacheByDefault, true);
    }
};

struct StaticShapeSample {
    std::shared_ptr<const StaticGeometry> geometry;
    std::uint64_t revision = 0;
};

struct DrawAttributes : controllerDraw::DrawAttributes {
    MStatus initialize(const char* separatorName = "_________") {
        return controllerDraw::DrawAttributes::initialize(separatorName);
    }

    void configCache(unsigned int connected, MCacheSchema& schema) const {
        controllerDraw::DrawAttributes::configCache(connected, schema, "Could not cache planar shape draw input");
    }
};

DrawAttributes fixedDrawAttributes;
DrawAttributes deformableDrawAttributes;
DrawAttributes fixedRadialDrawAttributes;
DrawAttributes deformableRadialDrawAttributes;
DrawAttributes fixedAxialDrawAttributes;
DrawAttributes deformableAxialDrawAttributes;
DrawAttributes fixedArrowPlanarDrawAttributes;
DrawAttributes deformableArrowPlanarDrawAttributes;
DrawAttributes fixedArrowSpatialDrawAttributes;
DrawAttributes deformableArrowSpatialDrawAttributes;
DrawAttributes fixedCircleArrowPlanarDrawAttributes;
DrawAttributes deformableCircleArrowPlanarDrawAttributes;
DrawAttributes fixedCircleArrowSpatialDrawAttributes;
DrawAttributes deformableCircleArrowSpatialDrawAttributes;
DrawAttributes fixedCapsuleDrawAttributes;
DrawAttributes deformableCapsuleDrawAttributes;
DrawAttributes fixedCircleDrawAttributes;
DrawAttributes deformableCircleDrawAttributes;
DrawAttributes fixedCircleArrowAxialDrawAttributes;
DrawAttributes deformableCircleArrowAxialDrawAttributes;
DrawAttributes fixedCrossArcAxialDrawAttributes;
DrawAttributes deformableCrossArcAxialDrawAttributes;
DrawAttributes fixedCrossArcRadialDrawAttributes;
DrawAttributes deformableCrossArcRadialDrawAttributes;
DrawAttributes fixedCylinderDrawAttributes;
DrawAttributes deformableCylinderDrawAttributes;
DrawAttributes fixedDiamondDrawAttributes;
DrawAttributes deformableDiamondDrawAttributes;
DrawAttributes fixedDiamondArrowAxialDrawAttributes;
DrawAttributes deformableDiamondArrowAxialDrawAttributes;
DrawAttributes fixedDiamondArrowPlanarDrawAttributes;
DrawAttributes deformableDiamondArrowPlanarDrawAttributes;
DrawAttributes fixedDiamondArrowSpatialDrawAttributes;
DrawAttributes deformableDiamondArrowSpatialDrawAttributes;
DrawAttributes fixedGearDrawAttributes;
DrawAttributes deformableGearDrawAttributes;
DrawAttributes fixedOctahedronDrawAttributes;
DrawAttributes deformableOctahedronDrawAttributes;
DrawAttributes fixedSphereDrawAttributes;
DrawAttributes deformableSphereDrawAttributes;
DrawAttributes fixedSquareArrowAxialDrawAttributes;
DrawAttributes deformableSquareArrowAxialDrawAttributes;
DrawAttributes fixedSquareArrowPlanarDrawAttributes;
DrawAttributes deformableSquareArrowPlanarDrawAttributes;
DrawAttributes fixedSquareArrowSpatialDrawAttributes;
DrawAttributes deformableSquareArrowSpatialDrawAttributes;
DrawAttributes fixedTriangleDrawAttributes;
DrawAttributes deformableTriangleDrawAttributes;

struct DrawSample {
    DrawSettings values;
    std::uint64_t revision = 0;
};

bool isFill(std::uint64_t style) { return (style & 1) != 0; }

template<class Attributes>
class AdjustablePlanarNode : public PlanarLocatorNode {
public:
    using ShapeAttributes = Attributes;

    AdjustablePlanarNode(const Attributes& attributes, const DrawAttributes& drawAttributes, bool topologyChanged)
        : attributes_(attributes), drawAttributes_(drawAttributes), topologyChanged_(topologyChanged) {}

    void postConstructor() override {
        PlanarLocatorNode::postConstructor();
        hideLocatorPositionAndScale(thisMObject());
        attributes_.lockSeparators(thisMObject());
        MPlug(thisMObject(), drawAttributes_.separator).setLocked(true);
    }

    void copyInternalData(MPxNode* source) override {
        PlanarLocatorNode::copyInternalData(source);
        geometryRevision_.fetch_add(1, std::memory_order_release);
        drawRevision_.fetch_add(1, std::memory_order_release);
        if (const auto* original = dynamic_cast<const AdjustablePlanarNode*>(source))
            setFill(isFill(original->styleRevision()));
    }

    bool setInternalValue(const MPlug& plug, const MDataHandle& data) override {
        const auto attribute = plug.attribute();
        if (attribute == drawAttributes_.drawStyle) {
            setFill(data.asShort() == 1);
            return false;
        }
        if (const auto input = drawAttributes_.input(attribute)) {
            // 接続値を読む間は次の描画更新を要求しない。
            if (!(connectedDrawInputs_.load(std::memory_order_relaxed) & input)) dirtyDraw();
            return false;
        }
        if (!attributes_.contains(attribute)) return PlanarLocatorNode::setInternalValue(plug, data);
        geometryRevision_.fetch_add(1, std::memory_order_release);
        MRenderer::setGeometryDrawDirty(thisMObject(), topologyChanged_);
        return false;
    }

    MStatus legalConnection(const MPlug& plug, const MPlug& other, bool asSrc, bool& isLegal) const override {
        if (!asSrc && (plug.attribute() == drawAttributes_.drawStyle || attributes_.contains(plug.attribute()))) {
            isLegal = false;
            return MS::kSuccess;
        }
        return PlanarLocatorNode::legalConnection(plug, other, asSrc, isLegal);
    }

    MStatus connectionMade(const MPlug& plug, const MPlug& other, bool asSrc) override {
        if (!asSrc) setDrawConnection(plug.attribute(), true);
        return PlanarLocatorNode::connectionMade(plug, other, asSrc);
    }

    MStatus connectionBroken(const MPlug& plug, const MPlug& other, bool asSrc) override {
        if (!asSrc) setDrawConnection(plug.attribute(), false);
        return PlanarLocatorNode::connectionBroken(plug, other, asSrc);
    }

    void configCache(const MEvaluationNode& evaluation, MCacheSchema& schema) const override {
        PlanarLocatorNode::configCache(evaluation, schema);
        drawAttributes_.configCache(connectedDrawInputs_.load(std::memory_order_acquire), schema);
    }

    std::uint64_t styleRevision() const { return style_.load(std::memory_order_acquire); }

    bool needsDrawUpdate(std::uint64_t applied) const {
        return drawRevision_.load(std::memory_order_acquire) != applied ||
            connectedDrawInputs_.load(std::memory_order_acquire) != 0;
    }

    void readDrawSettings(DrawSample& sample) const {
        const auto revision = drawRevision_.load(std::memory_order_acquire);
        const auto inputs = revision != sample.revision ? DrawAttributes::all :
            connectedDrawInputs_.load(std::memory_order_acquire);
        if (!inputs) return;
        auto values = sample.values;
        if (drawAttributes_.read(thisMObject(), inputs, values)) sample = {values, revision};
    }

    std::uint64_t geometryRevision() const { return geometryRevision_.load(std::memory_order_acquire); }

    StaticShapeSample geometry(bool fill) const {
        const auto revision = geometryRevision();
        if (defaultRevisions_[fill].load(std::memory_order_acquire) == revision) return {nullptr, revision};

        const std::lock_guard<std::mutex> lock(geometryMutex_);
        auto& geometry = shapes_[fill];
        if (geometry.revision != revision) {
            std::shared_ptr<const StaticGeometry> next;
            if (attributes_.read(thisMObject(), next, fill) && geometryRevision() == revision) {
                geometry = {std::move(next), revision};
                if (!geometry.geometry) defaultRevisions_[fill].store(revision, std::memory_order_release);
            }
        }
        return geometry;
    }

    StaticShapeSample geometry() const {
        return geometry(isFill(styleRevision()));
    }

    MBoundingBox boundingBox() const override { return baseBounds(); }

    MBoundingBox baseBounds() const final {
        const auto shape = geometry().geometry;
        return shape ? shape->bounds : stockBounds<Attributes>();
    }

private:
    void dirtyDraw() {
        drawRevision_.fetch_add(1, std::memory_order_release);
        MRenderer::setGeometryDrawDirty(thisMObject(), false);
    }

    void setDrawConnection(const MObject& attribute, bool connected) {
        const auto input = drawAttributes_.input(attribute);
        if (!input) return;
        if (connected) connectedDrawInputs_.fetch_or(input, std::memory_order_release);
        else connectedDrawInputs_.fetch_and(~input, std::memory_order_release);
        dirtyDraw();
    }

    void setFill(bool fill) {
        auto style = style_.load(std::memory_order_relaxed);
        while (isFill(style) != fill) {
            const auto next = ((style & ~std::uint64_t{1}) + 2) | static_cast<std::uint64_t>(fill);
            if (style_.compare_exchange_weak(style, next, std::memory_order_release, std::memory_order_relaxed)) {
                MRenderer::setGeometryDrawDirty(thisMObject(), false);
                return;
            }
        }
    }

    const Attributes& attributes_;
    const DrawAttributes& drawAttributes_;
    const bool topologyChanged_;
    std::atomic<std::uint64_t> geometryRevision_{1};
    std::atomic<std::uint64_t> style_{0};
    std::atomic<std::uint64_t> drawRevision_{1};
    std::atomic<unsigned int> connectedDrawInputs_{0};
    mutable std::atomic<std::uint64_t> defaultRevisions_[2] = {{0}, {0}};
    mutable std::mutex geometryMutex_;
    mutable StaticShapeSample shapes_[2];
};

template<class Attributes, class AttributeTag = void>
class DeformablePlanarNode final : public deform::PlanarDeformationNode<AdjustablePlanarNode<Attributes>, AttributeTag> {
    using Base = deform::PlanarDeformationNode<AdjustablePlanarNode<Attributes>, AttributeTag>;
public:
    DeformablePlanarNode(const Attributes& attributes, const DrawAttributes& drawAttributes)
        : Base(attributes, drawAttributes, false) {}

    static MStatus initialize(Attributes& attributes, DrawAttributes& drawAttributes,
        const char* modeSeparator, const char* drawSeparator) {
        if (const auto status = Base::initializeMode(modeSeparator); !status) return status;
        if (const auto status = attributes.initialize(); !status) return status;
        if (const auto status = drawAttributes.initialize(drawSeparator); !status) return status;
        return Base::initializeInputs();
    }

    MBoundingBox boundingBox() const override {
        const auto shape = this->geometry().geometry;
        const auto revision = this->deformationRevision();
        if (this->hasIdentityDeformation(revision)) return shape ? shape->bounds : stockBounds<Attributes>();
        const auto sample = this->readDeformation(revision);
        if (sample.identity) return shape ? shape->bounds : stockBounds<Attributes>();
        if (Base::usesScale(sample))
            return fixedCube::scaledBounds(shape ? shape->bounds : stockBounds<Attributes>(), sample.value);

        if constexpr (std::is_same_v<Attributes, SphereAttributes> || std::is_same_v<Attributes, CapsuleAttributes>) {
            if (!shape) {
                const auto& matrix = sample.value;
                const MPoint center(matrix[3][0], matrix[3][1], matrix[3][2]);
                // 円弧や曲面の分割数に依存せず、軸ごとの投影距離を求める。
                const auto halfExtent = [&](unsigned int axis) {
                    const auto radius = 0.5 * std::hypot(matrix[0][axis], matrix[1][axis], matrix[2][axis]);
                    if constexpr (std::is_same_v<Attributes, CapsuleAttributes>)
                        return radius + 0.5 * std::abs(matrix[0][axis]);
                    return radius;
                };
                const MVector extent(halfExtent(0), halfExtent(1), halfExtent(2));
                return MBoundingBox(center - extent, center + extent);
            }
        }

        MBoundingBox box;
        const auto* source = shape ? shape.get() : stockShape<Attributes>();
        if (source) {
            for (const auto& point : source->positions) box.expand(point * sample.value);
        } else {
            for (const auto& point : points) box.expand(MPoint(point[0], point[1], point[2]) * sample.value);
        }
        return box;
    }
};

struct AxialDeformationAttributes;
using AdjustableSquareNode = AdjustablePlanarNode<SquareAttributes>;
using DeformableSquareNode = DeformablePlanarNode<SquareAttributes>;
using AdjustableArcNode = AdjustablePlanarNode<ArcAttributes>;
using DeformableRadialNode = DeformablePlanarNode<ArcAttributes>;
using DeformableAxialNode = DeformablePlanarNode<ArcAttributes, AxialDeformationAttributes>;
using AdjustableArrowPlanarNode = AdjustablePlanarNode<ArrowPlanarAttributes>;
using DeformableArrowPlanarNode = DeformablePlanarNode<ArrowPlanarAttributes>;
using AdjustableArrowSpatialNode = AdjustablePlanarNode<ArrowSpatialAttributes>;
using DeformableArrowSpatialNode = DeformablePlanarNode<ArrowSpatialAttributes>;
using AdjustableCapsuleNode = AdjustablePlanarNode<CapsuleAttributes>;
using DeformableCapsuleNode = DeformablePlanarNode<CapsuleAttributes>;
using AdjustableCircleNode = AdjustablePlanarNode<CircleAttributes>;
using DeformableCircleNode = DeformablePlanarNode<CircleAttributes>;
using AdjustableCircleArrowAxialNode = AdjustablePlanarNode<CircleArrowAxialAttributes>;
using DeformableCircleArrowAxialNode = DeformablePlanarNode<CircleArrowAxialAttributes>;
using AdjustableCircleArrowPlanarNode = AdjustablePlanarNode<CircleArrowPlanarAttributes>;
using DeformableCircleArrowPlanarNode = DeformablePlanarNode<CircleArrowPlanarAttributes>;
using AdjustableCircleArrowSpatialNode = AdjustablePlanarNode<CircleArrowSpatialAttributes>;
using DeformableCircleArrowSpatialNode = DeformablePlanarNode<CircleArrowSpatialAttributes>;
using AdjustableCrossArcAxialNode = AdjustablePlanarNode<CrossArcAxialAttributes>;
using DeformableCrossArcAxialNode = DeformablePlanarNode<CrossArcAxialAttributes>;
using AdjustableCrossArcRadialNode = AdjustablePlanarNode<CrossArcRadialAttributes>;
using DeformableCrossArcRadialNode = DeformablePlanarNode<CrossArcRadialAttributes>;
using AdjustableCylinderNode = AdjustablePlanarNode<CylinderAttributes>;
using DeformableCylinderNode = DeformablePlanarNode<CylinderAttributes>;
using AdjustableDiamondNode = AdjustablePlanarNode<DiamondAttributes>;
using DeformableDiamondNode = DeformablePlanarNode<DiamondAttributes>;
using AdjustableDiamondArrowAxialNode = AdjustablePlanarNode<DiamondArrowAxialAttributes>;
using DeformableDiamondArrowAxialNode = DeformablePlanarNode<DiamondArrowAxialAttributes>;
using AdjustableDiamondArrowPlanarNode = AdjustablePlanarNode<DiamondArrowPlanarAttributes>;
using DeformableDiamondArrowPlanarNode = DeformablePlanarNode<DiamondArrowPlanarAttributes>;
using AdjustableDiamondArrowSpatialNode = AdjustablePlanarNode<DiamondArrowSpatialAttributes>;
using DeformableDiamondArrowSpatialNode = DeformablePlanarNode<DiamondArrowSpatialAttributes>;
using AdjustableGearNode = AdjustablePlanarNode<GearAttributes>;
using DeformableGearNode = DeformablePlanarNode<GearAttributes>;
using AdjustableOctahedronNode = AdjustablePlanarNode<OctahedronAttributes>;
using DeformableOctahedronNode = DeformablePlanarNode<OctahedronAttributes>;
using AdjustableSphereNode = AdjustablePlanarNode<SphereAttributes>;
using DeformableSphereNode = DeformablePlanarNode<SphereAttributes>;
using AdjustableSquareArrowAxialNode = AdjustablePlanarNode<SquareArrowAxialAttributes>;
using DeformableSquareArrowAxialNode = DeformablePlanarNode<SquareArrowAxialAttributes>;
using AdjustableSquareArrowPlanarNode = AdjustablePlanarNode<SquareArrowPlanarAttributes>;
using DeformableSquareArrowPlanarNode = DeformablePlanarNode<SquareArrowPlanarAttributes>;
using AdjustableSquareArrowSpatialNode = AdjustablePlanarNode<SquareArrowSpatialAttributes>;
using DeformableSquareArrowSpatialNode = DeformablePlanarNode<SquareArrowSpatialAttributes>;
using AdjustableTriangleNode = AdjustablePlanarNode<TriangleAttributes>;
using DeformableTriangleNode = DeformablePlanarNode<TriangleAttributes>;

enum class ItemKind { line, fillFace, fillLine, templateStroke, templateFace };

bool isTemplateItem(ItemKind kind) {
    return kind == ItemKind::templateStroke || kind == ItemKind::templateFace;
}

bool isFaceItem(ItemKind kind) {
    return kind == ItemKind::fillFace || kind == ItemKind::templateFace;
}

bool usesLineWidth(ItemKind kind, bool fill) {
    return kind == ItemKind::line || (!fill && kind == ItemKind::templateStroke);
}

template<class Attributes>
const MString& shapeItemName(ItemKind kind) {
    if (kind == ItemKind::templateStroke) return templateStrokeItemName;
    if (kind == ItemKind::templateFace) return templateFaceItemName;
    if constexpr (std::is_same_v<Attributes, ArcAttributes>) {
        if (kind == ItemKind::fillFace) return arcFaceItemName;
        return kind == ItemKind::fillLine ? arcFillLineItemName : arcLineItemName;
    } else if constexpr (std::is_same_v<Attributes, ArrowPlanarAttributes>) {
        if (kind == ItemKind::fillFace) return arrowPlanarFaceItemName;
        return kind == ItemKind::fillLine ? arrowPlanarFillLineItemName : arrowPlanarLineItemName;
    } else if constexpr (std::is_same_v<Attributes, ArrowSpatialAttributes>) {
        if (kind == ItemKind::fillFace) return arrowSpatialFaceItemName;
        return kind == ItemKind::fillLine ? arrowSpatialFillLineItemName : arrowSpatialLineItemName;
    } else if constexpr (std::is_same_v<Attributes, CapsuleAttributes>) {
        if (kind == ItemKind::fillFace) return capsuleFaceItemName;
        return kind == ItemKind::fillLine ? capsuleFillLineItemName : capsuleLineItemName;
    } else if constexpr (std::is_same_v<Attributes, CircleAttributes>) {
        if (kind == ItemKind::fillFace) return circleFaceItemName;
        return kind == ItemKind::fillLine ? circleFillLineItemName : circleLineItemName;
    } else if constexpr (std::is_same_v<Attributes, CircleArrowAxialAttributes>) {
        if (kind == ItemKind::fillFace) return circleArrowAxialFaceItemName;
        return kind == ItemKind::fillLine ? circleArrowAxialFillLineItemName : circleArrowAxialLineItemName;
    } else if constexpr (std::is_same_v<Attributes, CircleArrowPlanarAttributes>) {
        if (kind == ItemKind::fillFace) return circleArrowPlanarFaceItemName;
        return kind == ItemKind::fillLine ? circleArrowPlanarFillLineItemName : circleArrowPlanarLineItemName;
    } else if constexpr (std::is_same_v<Attributes, CircleArrowSpatialAttributes>) {
        if (kind == ItemKind::fillFace) return circleArrowSpatialFaceItemName;
        return kind == ItemKind::fillLine ? circleArrowSpatialFillLineItemName : circleArrowSpatialLineItemName;
    } else if constexpr (std::is_same_v<Attributes, CrossArcAxialAttributes>) {
        if (kind == ItemKind::fillFace) return crossArcAxialFaceItemName;
        return kind == ItemKind::fillLine ? crossArcAxialFillLineItemName : crossArcAxialLineItemName;
    } else if constexpr (std::is_same_v<Attributes, CrossArcRadialAttributes>) {
        if (kind == ItemKind::fillFace) return crossArcRadialFaceItemName;
        return kind == ItemKind::fillLine ? crossArcRadialFillLineItemName : crossArcRadialLineItemName;
    } else if constexpr (std::is_same_v<Attributes, CylinderAttributes>) {
        if (kind == ItemKind::fillFace) return cylinderFaceItemName;
        return kind == ItemKind::fillLine ? cylinderFillLineItemName : cylinderLineItemName;
    } else if constexpr (std::is_same_v<Attributes, DiamondAttributes>) {
        if (kind == ItemKind::fillFace) return diamondFaceItemName;
        return kind == ItemKind::fillLine ? diamondFillLineItemName : diamondLineItemName;
    } else if constexpr (std::is_same_v<Attributes, DiamondArrowAxialAttributes>) {
        if (kind == ItemKind::fillFace) return diamondArrowAxialFaceItemName;
        return kind == ItemKind::fillLine ? diamondArrowAxialFillLineItemName : diamondArrowAxialLineItemName;
    } else if constexpr (std::is_same_v<Attributes, DiamondArrowPlanarAttributes>) {
        if (kind == ItemKind::fillFace) return diamondArrowPlanarFaceItemName;
        return kind == ItemKind::fillLine ? diamondArrowPlanarFillLineItemName : diamondArrowPlanarLineItemName;
    } else if constexpr (std::is_same_v<Attributes, DiamondArrowSpatialAttributes>) {
        if (kind == ItemKind::fillFace) return diamondArrowSpatialFaceItemName;
        return kind == ItemKind::fillLine ? diamondArrowSpatialFillLineItemName : diamondArrowSpatialLineItemName;
    } else if constexpr (std::is_same_v<Attributes, GearAttributes>) {
        if (kind == ItemKind::fillFace) return gearFaceItemName;
        return kind == ItemKind::fillLine ? gearFillLineItemName : gearLineItemName;
    } else if constexpr (std::is_same_v<Attributes, OctahedronAttributes>) {
        if (kind == ItemKind::fillFace) return octahedronFaceItemName;
        return kind == ItemKind::fillLine ? octahedronFillLineItemName : octahedronLineItemName;
    } else if constexpr (std::is_same_v<Attributes, SphereAttributes>) {
        if (kind == ItemKind::fillFace) return sphereFaceItemName;
        return kind == ItemKind::fillLine ? sphereFillLineItemName : sphereLineItemName;
    } else if constexpr (std::is_same_v<Attributes, SquareArrowAxialAttributes>) {
        if (kind == ItemKind::fillFace) return squareArrowAxialFaceItemName;
        return kind == ItemKind::fillLine ? squareArrowAxialFillLineItemName : squareArrowAxialLineItemName;
    } else if constexpr (std::is_same_v<Attributes, SquareArrowPlanarAttributes>) {
        if (kind == ItemKind::fillFace) return squareArrowPlanarFaceItemName;
        return kind == ItemKind::fillLine ? squareArrowPlanarFillLineItemName : squareArrowPlanarLineItemName;
    } else if constexpr (std::is_same_v<Attributes, SquareArrowSpatialAttributes>) {
        if (kind == ItemKind::fillFace) return squareArrowSpatialFaceItemName;
        return kind == ItemKind::fillLine ? squareArrowSpatialFillLineItemName : squareArrowSpatialLineItemName;
    } else if constexpr (std::is_same_v<Attributes, TriangleAttributes>) {
        if (kind == ItemKind::fillFace) return triangleFaceItemName;
        return kind == ItemKind::fillLine ? triangleFillLineItemName : triangleLineItemName;
    } else {
        if (kind == ItemKind::fillFace) return faceItemName;
        return kind == ItemKind::fillLine ? fillLineItemName : lineItemName;
    }
}

template<class Attributes>
MRenderItem* createItem(ItemKind kind) {
    const bool lines = !isFaceItem(kind);
    auto* item = MRenderItem::Create(shapeItemName<Attributes>(kind), MRenderItem::NonMaterialSceneItem,
        lines ? MGeometry::kLines : MGeometry::kTriangles);
    if (!item) return nullptr;
    filledCube::configureItem(*item, lines);
    item->setDrawMode(MGeometry::kAll);
    return item;
}

bool writePositions(MVertexBuffer& buffer, const StaticGeometry* shape = nullptr) {
    const auto count = shape ? shape->positions.size() : std::size(points);
    auto* values = static_cast<float*>(buffer.acquire(static_cast<unsigned int>(count), true));
    if (!values) return false;
    if (shape) {
        auto* destination = values;
        for (const auto& point : shape->positions) {
            *destination++ = static_cast<float>(point.x);
            *destination++ = static_cast<float>(point.y);
            *destination++ = static_cast<float>(point.z);
        }
    } else {
        std::memcpy(values, points, sizeof(points));
    }
    buffer.commit(values);
    return true;
}

struct IndexData {
    const unsigned int* source = nullptr;
    unsigned int count = 0;
};

template<class Attributes>
const StaticGeometry* renderShape(const StaticGeometry* shape, const StaticGeometry* stock) {
    if constexpr (!std::is_same_v<Attributes, SquareAttributes>) {
        return shape ? shape : stock;
    } else {
        return shape;
    }
}

IndexData indicesFor(const StaticGeometry* shape, ItemKind kind) {
    if (isTemplateItem(kind)) {
        if (!shape) return {};
        const auto& indices = kind == ItemKind::templateFace ? shape->templateTriangles : shape->templateIndices;
        return {indices.data(), static_cast<unsigned int>(indices.size())};
    }
    if (shape) {
        const auto& indices = kind == ItemKind::fillFace ? shape->triangles : shape->indices;
        return {indices.data(), static_cast<unsigned int>(indices.size())};
    }
    if (kind == ItemKind::fillFace) return {faces, static_cast<unsigned int>(std::size(faces))};
    if (kind == ItemKind::line) return {edges, static_cast<unsigned int>(std::size(edges))};
    return {};
}

MColor readTemplateColor(const MColor& fallback) {
    return controllerTemplate::displayColor(fallback);
}

struct GeometryTemplateItems {
    bool stroke = false;
    bool face = false;
};

bool writeIndices(MIndexBuffer& buffer, IndexData data) {
    auto* values = buffer.acquire(data.count, true);
    if (!values) return false;
    std::memcpy(values, data.source, data.count * sizeof(*data.source));
    buffer.commit(values);
    return true;
}

template<class Attributes>
struct GeometryAdjustment {
    const AdjustablePlanarNode<Attributes>* node = nullptr;
    std::shared_ptr<const StaticGeometry> geometry;
    std::atomic<std::uint64_t> revision{0};
    std::atomic<std::uint64_t> style{0};
    std::atomic<std::uint64_t> renderedStyle{0};
    std::atomic<std::uint64_t> renderedDraw{0};
    DrawSample draw;
};

template<class Attributes>
class GeometryOverride final : public MPxGeometryOverride {
public:
    explicit GeometryOverride(const MObject& object) : MPxGeometryOverride(object) {
        adjustment_.node = static_cast<AdjustablePlanarNode<Attributes>*>(MFnDependencyNode(object).userNode());
    }
    DrawAPI supportedDrawAPIs() const override { return kAllDevices; }
    bool supportsEvaluationManagerParallelUpdate() const override { return true; }
    bool supportsVP2CustomCaching() const override { return false; }

    bool requiresGeometryUpdate() const override {
        const auto* node = adjustment_.node;
        if (node && (node->styleRevision() != adjustment_.renderedStyle.load(std::memory_order_acquire) ||
            node->needsDrawUpdate(adjustment_.renderedDraw.load(std::memory_order_acquire)))) {
            return true;
        }
        return needsBuffers();
    }
    bool requiresUpdateRenderItems(const MDagPath& path) const override {
        const auto* node = adjustment_.node;
        return (node && node->needsDrawUpdate(adjustment_.renderedDraw.load(std::memory_order_acquire))) ||
            MPxGeometryOverride::requiresUpdateRenderItems(path);
    }
    bool isStreamDirty(const MVertexBufferDescriptor&) override { return needsBuffers(); }
    bool isIndexingDirty(const MRenderItem&) override { return needsBuffers(); }

    void updateDG() override {
        const auto* node = adjustment_.node;
        if (!node) return;
        const bool wasTransparent = adjustment_.draw.values.transparency == 1.0f;
        node->readDrawSettings(adjustment_.draw);
        const bool fullyTransparent = adjustment_.draw.values.transparency == 1.0f;
        // 転送待ちは保持し、完全透過中の繰り返し要求だけを止める。
        if (fullyTransparent != wasTransparent)
            deferGeometryUploads_.store(fullyTransparent, std::memory_order_release);
        const auto style = node->styleRevision();
        const bool styleChanged = style != adjustment_.style.load(std::memory_order_relaxed);
        const auto revision = adjustment_.revision.load(std::memory_order_relaxed);
        if (!styleChanged && revision == node->geometryRevision()) return;
        auto next = node->geometry(isFill(style));
        if (!next.revision) return;
        if (styleChanged || next.geometry != adjustment_.geometry) {
            adjustment_.geometry = std::move(next.geometry);
            buffersDirty_.store(true, std::memory_order_relaxed);
        }
        adjustment_.revision.store(next.revision, std::memory_order_release);
        adjustment_.style.store(style, std::memory_order_release);
    }
    void cleanUp() override {}

    void updateRenderItems(const MDagPath& path, MRenderItemList& items) override {
        const auto style = adjustment_.style.load(std::memory_order_acquire);
        const bool fill = isFill(style);
        const bool styleChanged = style != adjustment_.renderedStyle.load(std::memory_order_relaxed);
        if (styleChanged) {
            if (fill) {
                if (!removeItem(items, itemName(ItemKind::line))) return;
            } else if (!removeItem(items, itemName(ItemKind::fillFace)) || !removeItem(items, itemName(ItemKind::fillLine))) {
                return;
            }
        }
        const auto settings = adjustment_.draw.values;
        const auto status = MGeometryUtilities::displayStatus(path);
        const auto visible = filledCube::displayState(path, true, status);
        const auto dormant = cubeDisplay::selected(status) ? filledCube::displayState(path, false, status).color
                                                          : visible.color;
        const auto* shape = renderShape<Attributes>(adjustment_.geometry.get(), stock_.get(fill));
        const auto update = [&](ItemKind kind) {
            if (!indicesFor(shape, kind).count) return removeItem(items, itemName(kind));
            return updateItem(items, kind, visible, dormant, settings, fill);
        };
        bool ready = fill ? update(ItemKind::fillFace) && update(ItemKind::fillLine) : update(ItemKind::line);
        const bool stroke = shape && !shape->templateIndices.empty();
        const bool face = fill && shape && !shape->templateTriangles.empty();
        if (ready && (stroke || templateItems_.stroke)) {
            ready = update(ItemKind::templateStroke);
            if (ready) templateItems_.stroke = stroke;
        }
        if (ready && (face || templateItems_.face)) {
            ready = face ? update(ItemKind::templateFace) : removeItem(items, itemName(ItemKind::templateFace));
            if (ready) templateItems_.face = face;
        }
        if (ready) {
            adjustment_.renderedStyle.store(style, std::memory_order_release);
            adjustment_.renderedDraw.store(adjustment_.draw.revision, std::memory_order_release);
        }
    }

    void populateGeometry(const MGeometryRequirements& requirements, const MRenderItemList& items,
        MGeometry& geometry) override {
        const bool fill = isFill(adjustment_.style.load(std::memory_order_acquire));
        const auto* shape = renderShape<Attributes>(adjustment_.geometry.get(), stock_.get(fill));
        if (shape && shape->indices.empty() && shape->templateIndices.empty() &&
            (!fill || (shape->triangles.empty() && shape->templateTriangles.empty()))) {
            buffersDirty_.store(false, std::memory_order_relaxed);
            return;
        }
        const auto& descriptors = requirements.vertexRequirements();
        for (int i = 0; i < descriptors.length(); ++i) {
            MVertexBufferDescriptor descriptor;
            if (!descriptors.getDescriptor(i, descriptor)) return;
            if (descriptor.semantic() != MGeometry::kPosition) continue;
            if (descriptor.dataType() != MGeometry::kFloat || descriptor.dimension() != 3) return;
            auto* vertices = geometry.createVertexBuffer(descriptor);
            if (!vertices || !writePositions(*vertices, shape)) return;
        }
        const auto bind = [&](ItemKind kind) {
            const int index = items.indexOf(itemName(kind));
            if (index < 0) return true;
            const auto* item = items.itemAt(index);
            const auto data = indicesFor(shape, kind);
            auto* indices = item && data.count ? geometry.createIndexBuffer(MGeometry::kUnsignedInt32) : nullptr;
            return indices && writeIndices(*indices, data) && item->associateWithIndexBuffer(indices);
        };
        if (fill ? !bind(ItemKind::fillFace) || !bind(ItemKind::fillLine) : !bind(ItemKind::line)) return;
        if (shape && !shape->templateIndices.empty() && !bind(ItemKind::templateStroke)) return;
        if (fill && shape && !shape->templateTriangles.empty() && !bind(ItemKind::templateFace)) return;
        buffersDirty_.store(false, std::memory_order_relaxed);
    }

private:
    static const MString& itemName(ItemKind kind) { return shapeItemName<Attributes>(kind); }

    bool needsBuffers() const {
        if (const auto* node = adjustment_.node) {
            if (adjustment_.revision.load(std::memory_order_acquire) != node->geometryRevision() ||
                adjustment_.style.load(std::memory_order_acquire) != node->styleRevision()) return true;
        }
        return buffersDirty_.load(std::memory_order_relaxed) &&
            !deferGeometryUploads_.load(std::memory_order_acquire);
    }

    static bool removeItem(MRenderItemList& items, const MString& name) {
        const int index = items.indexOf(name);
        if (index < 0 || items.removeAt(index)) return true;
        if (auto* item = items.itemAt(index)) item->enable(false);
        return false;
    }

    bool updateItem(MRenderItemList& items, ItemKind kind, const DisplayState& display, const MColor& dormant,
        const DrawSettings& settings, bool fill) {
        const int index = items.indexOf(itemName(kind));
        auto* item = index < 0 ? nullptr : items.itemAt(index);
        if (!item) {
            item = createItem<Attributes>(kind);
            if (!item) return false;
            if (!items.append(item)) {
                MRenderItem::Destroy(item);
                return false;
            }
            buffersDirty_.store(true, std::memory_order_relaxed);
        }
        if (item->isDrawLast() != settings.drawOnTop) item->setDrawLast(settings.drawOnTop);
        const bool drawable = settings.transparency < 1.0f;
        const bool show = display.visible && drawable;
        const bool templated = isTemplateItem(kind);
        item->setSelectionMask(selectionMask(display.selectable && drawable && !templated));
        item->setHideOnPlayback(display.hideOnPlayback);
        auto color = display.color;
        auto alternate = dormant;
        if (templated && show) color = alternate = readTemplateColor(dormant);
        if (settings.transparency > 0.0f) {
            color = cubeDisplay::withTransparency(color, settings.transparency);
            alternate = cubeDisplay::withTransparency(alternate, settings.transparency);
        }
        const bool ready = !show || filledCube::setItemShader(*item, color, !isFaceItem(kind), false,
            &alternate, usesLineWidth(kind, fill) ? settings.lineWidth : 1.0f);
        item->enable(show && ready);
        return ready;
    }

    GeometryAdjustment<Attributes> adjustment_;
    const StockShapes<Attributes> stock_;
    std::atomic<bool> buffersDirty_{true};
    std::atomic<bool> deferGeometryUploads_{false};
    GeometryTemplateItems templateItems_;
};

struct TemplateIndexBuffers {
    std::unique_ptr<MIndexBuffer> stroke;
    std::unique_ptr<MIndexBuffer> face;
};

struct Buffers {
    Buffers(MRenderer& renderer, std::shared_ptr<const StaticGeometry> shape, bool fill)
        : renderer(&renderer), manager(renderer.getShaderManager()), api(renderer.drawAPI()),
          positions(MVertexBufferDescriptor("", MGeometry::kPosition, MGeometry::kFloat, 3)),
          indices(MGeometry::kUnsignedInt32), geometry(std::move(shape)), fill(fill) {}

    bool matches(MRenderer* current) const {
        return current && renderer == current && manager == current->getShaderManager() &&
            api == current->drawAPI();
    }

    const MRenderer* renderer;
    const MShaderManager* manager;
    const DrawAPI api;
    MVertexBuffer positions;
    MIndexBuffer indices;
    std::shared_ptr<const StaticGeometry> geometry;
    std::unique_ptr<MIndexBuffer> faceIndices;
    std::unique_ptr<TemplateIndexBuffers> templateIndices;
    bool fill;
};

template<class Attributes>
std::weak_ptr<Buffers> sharedBuffers[2];
std::mutex buffersMutex;

template<class Attributes>
std::shared_ptr<Buffers> createBuffers(MRenderer& renderer, const std::shared_ptr<const StaticGeometry>& shape,
    const StaticGeometry* stock, bool fill) {
    auto buffers = std::make_shared<Buffers>(renderer, shape, fill);
    const auto* source = renderShape<Attributes>(shape.get(), stock);
    if (!writePositions(buffers->positions, source)) return nullptr;
    const auto lines = indicesFor(source, fill ? ItemKind::fillLine : ItemKind::line);
    if (lines.count && !writeIndices(buffers->indices, lines)) return nullptr;
    if (fill) {
        const auto triangles = indicesFor(source, ItemKind::fillFace);
        if (triangles.count) {
            buffers->faceIndices = std::make_unique<MIndexBuffer>(MGeometry::kUnsignedInt32);
            if (!writeIndices(*buffers->faceIndices, triangles)) return nullptr;
        }
    }
    const auto stroke = indicesFor(source, ItemKind::templateStroke);
    const auto face = fill ? indicesFor(source, ItemKind::templateFace) : IndexData{};
    if (stroke.count || face.count) {
        buffers->templateIndices = std::make_unique<TemplateIndexBuffers>();
        if (stroke.count) {
            auto& indices = buffers->templateIndices->stroke;
            indices = std::make_unique<MIndexBuffer>(MGeometry::kUnsignedInt32);
            if (!writeIndices(*indices, stroke)) return nullptr;
        }
        if (face.count) {
            auto& indices = buffers->templateIndices->face;
            indices = std::make_unique<MIndexBuffer>(MGeometry::kUnsignedInt32);
            if (!writeIndices(*indices, face)) return nullptr;
        }
    }
    return buffers;
}

template<class Attributes>
std::shared_ptr<Buffers> buffersFor(MRenderer* renderer, const std::shared_ptr<const StaticGeometry>& shape,
    const StaticGeometry* stock, bool fill) {
    if (!renderer || !renderer->getShaderManager()) return nullptr;
    if (shape) return createBuffers<Attributes>(*renderer, shape, stock, fill);
    const std::lock_guard<std::mutex> lock(buffersMutex);
    auto& shared = sharedBuffers<Attributes>[fill];
    auto buffers = shared.lock();
    if (buffers && buffers->matches(renderer)) return buffers;
    buffers = createBuffers<Attributes>(*renderer, nullptr, stock, fill);
    shared = buffers;
    return buffers;
}

struct SceneState {
    MDagPath path;
    MMatrix matrix;
    DisplayState display{};

    bool operator==(const SceneState& other) const {
        return path == other.path && matrix == other.matrix &&
            display.visible == other.display.visible && display.selectable == other.display.selectable &&
            display.hideOnPlayback == other.display.hideOnPlayback && display.color == other.display.color;
    }
};

struct SubSceneTemplateItems {
    void setGeometry(const StaticGeometry* shape, bool fill) {
        hasNormalLines = indicesFor(shape, fill ? ItemKind::fillLine : ItemKind::line).count != 0;
        const bool hasNormalFace = fill && indicesFor(shape, ItemKind::fillFace).count != 0;
        const bool hasTemplateStroke = shape && !shape->templateIndices.empty();
        const bool hasTemplateFace = fill && shape && !shape->templateTriangles.empty();
        count = static_cast<unsigned int>(hasNormalLines) + hasNormalFace + hasTemplateStroke + hasTemplateFace;
        active = hasTemplateStroke || hasTemplateFace;
    }

    void readColor(const displayCache::DisplayMonitor* monitor, const MColor& dormant) {
        const auto revision = monitor && monitor->ready() ? monitor->displayRevision() : 0;
        if (!revision || revision != colorRevision) {
            pendingColor = readTemplateColor(dormant);
            colorRevision = revision;
        }
    }

    MUint64 strokeId = 0;
    MUint64 faceId = 0;
    std::uint64_t colorRevision = 0;
    MColor pendingColor;
    MColor appliedColor;
    unsigned int count = 1;
    bool hasNormalLines = true;
    bool active = false;
};

template<class Node>
struct Deformation {
    const Node* node = nullptr;
    typename Node::MatrixSample sample;
    StaticShapeSample shape;
    DrawSample draw;
    std::uint64_t style = 0;
    std::uint64_t appliedStyle = 0;
    DrawSettings appliedDraw;
    MUint64 faceId = 0;
    bool mirrored = false;
};

template<class Node>
class SubSceneOverride final : public MPxSubSceneOverride {
    using Attributes = typename Node::ShapeAttributes;

public:
    explicit SubSceneOverride(const MObject& object) : MPxSubSceneOverride(object), object_(object) {
        deformation_.node = static_cast<Node*>(MFnDependencyNode(object).userNode());
    }
    DrawAPI supportedDrawAPIs() const override { return kAllDevices; }

    bool requiresUpdate(const MSubSceneContainer& container, const MFrameContext& frame) const override {
        // 初回描画前に削除されたノードは Undo 履歴に残っていても描画しない
        if (!object_.isValid()) return ready_ || container.count() != 0;
        const auto* node = deformation_.node;
        const bool readDrawEarly = node && deformation_.draw.values.transparency == 1.0f &&
            !current_.display.visible && !current_.display.selectable;
        if (readDrawEarly) {
            node->readDrawSettings(deformation_.draw);
            if (deformation_.draw.values.transparency == 1.0f && transparentItemsAreCurrent(container, *node)) {
                // 再表示時に、非表示中のパスと変形を読み直す。
                pathRevision_ = 0;
                deformation_.sample.revision = 0;
                pending_.display.visible = pending_.display.selectable = false;
                return false;
            }
        }
        auto* monitor = displayCache::activeSubSceneDisplayMonitor();
        const auto graph = monitor && monitor->ready() ? monitor->graphRevision() : 0;
        if (readPathAndMatrix(graph)) {
            const auto style = frame.getDisplayStyle();
            const bool highlighting = (style & MFrameContext::kSelectionHighlighting) != 0;
            const auto status = [&] { return MGeometryUtilities::displayStatus(pending_.path); };
            const auto read = [&](DisplayStatus value) {
                return filledCube::displayState(pending_.path, highlighting, value);
            };
            pending_.display = display_.read(monitor, pending_.path, style, status, read);
        } else {
            pending_ = {};
        }
        if (!pending_.display.visible) return current_.display.visible && container.count() != 0;
        unsigned int expectedItems = 1;
        if (node) {
            const auto style = node->styleRevision();
            if (style != deformation_.style || deformation_.shape.revision != node->geometryRevision()) {
                const bool fill = isFill(style);
                auto next = node->geometry(fill);
                if (next.revision) {
                    deformation_.shape = std::move(next);
                    deformation_.style = style;
                    templateItems_.setGeometry(
                        renderShape<Attributes>(deformation_.shape.geometry.get(), stock_.get(fill)), fill);
                }
            }
            if (!readDrawEarly) node->readDrawSettings(deformation_.draw);
            const bool fill = isFill(deformation_.style);
            expectedItems = templateItems_.count;
            if (!expectedItems || deformation_.draw.values.transparency == 1.0f) {
                pending_.display.visible = false;
                pending_.display.selectable = false;
                return current_.display.visible && container.count() != 0;
            }
            node->applyDeformation(pending_.matrix, deformation_.sample);
            if (templateItems_.active) {
                templateItems_.readColor(monitor, pending_.display.color);
                if (templateItems_.pendingColor != templateItems_.appliedColor) return true;
            }
            if (deformation_.style != deformation_.appliedStyle || drawChanged(fill) ||
                (buffers_ && buffers_->geometry != deformation_.shape.geometry)) return true;
        }
        return !ready_ || !(pending_ == current_) || container.count() != expectedItems ||
            !buffers_->matches(MRenderer::theRenderer());
    }

    void update(MSubSceneContainer& container, const MFrameContext&) override {
        // Undo で復帰するときはパス・表示状態・変形を再取得する
        if (!object_.isValid()) {
            container.clear();
            ready_ = false;
            pathRevision_ = 0;
            display_ = {};
            deformation_.sample.revision = 0;
            return;
        }
        if (!pending_.display.visible) {
            disableItems(container);
            current_ = pending_;
            return;
        }
        const bool fill = currentFill();
        const auto& shape = deformation_.shape.geometry;
        auto* renderer = MRenderer::theRenderer();
        // 幅のない既定の CrossArc は両スタイルで同じ線バッファを使う。
        constexpr bool sharesStockStroke = std::is_same_v<Attributes, CrossArcAxialAttributes> ||
            std::is_same_v<Attributes, CrossArcRadialAttributes>;
        const bool sharedStroke = sharesStockStroke && !shape;
        const bool bufferFill = fill && !sharedStroke;
        if (!buffers_ || !buffers_->matches(renderer) || buffers_->fill != bufferFill || buffers_->geometry != shape) {
            auto next = buffersFor<Attributes>(renderer, shape, stock_.get(fill), bufferFill);
            // 項目を破棄してから、関連付けられていたバッファを解放する。
            container.clear();
            buffers_ = std::move(next);
            ready_ = false;
            if (!buffers_) return;
        } else if (sharedStroke && fill != isFill(deformation_.appliedStyle)) {
            container.clear();
            ready_ = false;
        }

        const bool rebuild = !ready_ || !current_.display.visible;
        const bool hasLines = templateItems_.hasNormalLines;
        // 既定形状では、外向き片面の Fill に反転専用のシェーダーを使う。
        constexpr bool stockSingleSided = std::is_same_v<Attributes, CapsuleAttributes> ||
            std::is_same_v<Attributes, CircleArrowAxialAttributes> || std::is_same_v<Attributes, CircleArrowSpatialAttributes> ||
            std::is_same_v<Attributes, CylinderAttributes> || std::is_same_v<Attributes, DiamondArrowAxialAttributes> ||
            std::is_same_v<Attributes, DiamondArrowSpatialAttributes> ||
            std::is_same_v<Attributes, OctahedronAttributes> || std::is_same_v<Attributes, SphereAttributes> ||
            std::is_same_v<Attributes, SquareArrowAxialAttributes> ||
            std::is_same_v<Attributes, SquareArrowSpatialAttributes>;
        const bool mirrored = fill && (shape || stockSingleSided) && pending_.matrix.det3x3() < 0.0;
        bool applied = false;
        if (fill) {
            applied = (!buffers_->faceIndices || updateItem(container, ItemKind::fillFace, *buffers_->faceIndices,
                deformation_.faceId, rebuild, mirrored)) &&
                (!hasLines || updateItem(container, ItemKind::fillLine, buffers_->indices, itemId_, rebuild, false));
        } else {
            applied = !hasLines || updateItem(container, ItemKind::line, buffers_->indices, itemId_, rebuild, false);
        }
        if (applied && buffers_->templateIndices) {
            const auto& indices = *buffers_->templateIndices;
            applied = (!indices.face || updateItem(container, ItemKind::templateFace, *indices.face,
                templateItems_.faceId, rebuild, mirrored)) &&
                (!indices.stroke || updateItem(container, ItemKind::templateStroke, *indices.stroke,
                templateItems_.strokeId, rebuild, false));
            if (applied) templateItems_.appliedColor = templateItems_.pendingColor;
        }
        if (!applied) {
            disableItems(container);
            ready_ = false;
            return;
        }
        deformation_.appliedStyle = deformation_.style;
        deformation_.appliedDraw = deformation_.draw.values;
        if (fill) deformation_.mirrored = mirrored;
        current_ = pending_;
        ready_ = true;
    }

    bool getSelectionPath(const MRenderItem& item, MDagPath& path) const override {
        if (!object_.isValid()) {
            path = MDagPath();
            return true;
        }
        const auto name = item.name();
        if (name == templateStrokeItemName || name == templateFaceItemName) {
            path = MDagPath();
            return true;
        }
        path = ready_ && current_.display.selectable ? current_.path : MDagPath();
        if ((deformation_.node && deformation_.appliedStyle != deformation_.node->styleRevision()) ||
            (currentFill() && path.isValid() && !path.pop())) path = MDagPath();
        return true;
    }

private:
    static const MString& itemName(ItemKind kind) { return shapeItemName<Attributes>(kind); }

    bool currentFill() const {
        return isFill(deformation_.style);
    }

    bool transparentItemsAreCurrent(const MSubSceneContainer& container, const Node& node) const {
        const auto count = container.count();
        if (count == 0) return true;
        if (!ready_ || !buffers_ || !buffers_->matches(MRenderer::theRenderer()) ||
            buffers_->geometry != deformation_.shape.geometry ||
            node.geometryRevision() != deformation_.shape.revision ||
            node.styleRevision() != deformation_.appliedStyle) return false;

        const auto disabled = [&](const MString& name, MUint64 id) {
            const auto* item = container.find(name);
            return item && item->InternalObjectId() == id && !item->isEnabled();
        };
        if (count != templateItems_.count) return false;
        const auto normalLines = isFill(deformation_.appliedStyle) ? ItemKind::fillLine : ItemKind::line;
        if (templateItems_.hasNormalLines && !disabled(itemName(normalLines), itemId_)) return false;
        if (buffers_->faceIndices && !disabled(itemName(ItemKind::fillFace), deformation_.faceId)) return false;
        const auto* indices = buffers_->templateIndices.get();
        return !indices || ((!indices->stroke || disabled(templateStrokeItemName, templateItems_.strokeId)) &&
            (!indices->face || disabled(templateFaceItemName, templateItems_.faceId)));
    }

    bool drawChanged(bool fill) const {
        const auto& next = deformation_.draw.values;
        const auto& applied = deformation_.appliedDraw;
        return next.drawOnTop != applied.drawOnTop || next.transparency != applied.transparency ||
            (!fill && next.lineWidth != applied.lineWidth);
    }

    void disableItems(MSubSceneContainer& container) {
        if (auto* item = container.find(itemName(ItemKind::line))) item->enable(false);
        if (auto* item = container.find(itemName(ItemKind::fillFace))) item->enable(false);
        if (auto* item = container.find(itemName(ItemKind::fillLine))) item->enable(false);
        if (buffers_ && buffers_->templateIndices) {
            if (auto* item = container.find(templateStrokeItemName)) item->enable(false);
            if (auto* item = container.find(templateFaceItemName)) item->enable(false);
        }
    }

    bool readPathAndMatrix(std::uint64_t graph) const {
        MStatus status;
        // DAG の構成が同じ間はパスを再利用し、親行列はフレームごとに取得する。
        if (graph != 0 && graph == pathRevision_) {
            pending_.matrix = pending_.path.inclusiveMatrix(&status);
            if (status) return true;
        }
        pathRevision_ = 0;
        if (!MDagPath::getAPathTo(object_.object(), pending_.path)) return false;
        pending_.matrix = pending_.path.inclusiveMatrix(&status);
        if (!status) return false;
        pathRevision_ = graph;
        return true;
    }

    bool updateItem(MSubSceneContainer& container, ItemKind kind, MIndexBuffer& indices,
        MUint64& lastId, bool rebuild, bool mirrored) {
        auto* item = container.find(itemName(kind));
        if (!item) {
            item = createItem<Attributes>(kind);
            if (!item) return false;
            if (!container.add(item)) {
                MRenderItem::Destroy(item);
                return false;
            }
            rebuild = true;
        }
        const auto id = item->InternalObjectId();
        rebuild |= id != lastId;
        const auto& next = deformation_.draw.values;
        const auto& applied = deformation_.appliedDraw;
        const bool orderChanged = next.drawOnTop != applied.drawOnTop;
        bool shaderChanged = rebuild || pending_.display.color != current_.display.color;
        auto color = pending_.display.color;
        const bool templated = isTemplateItem(kind);
        if (templated) {
            color = templateItems_.pendingColor;
            shaderChanged = rebuild || color != templateItems_.appliedColor;
        }
        const bool hasWidth = usesLineWidth(kind, currentFill());
        const bool face = isFaceItem(kind);
        const float width = hasWidth ? next.lineWidth : 1.0f;
        if ((rebuild || orderChanged) && item->isDrawLast() != next.drawOnTop) item->setDrawLast(next.drawOnTop);
        shaderChanged |= next.transparency != applied.transparency ||
            (hasWidth && next.lineWidth != applied.lineWidth) ||
            (face && mirrored != deformation_.mirrored);
        if (shaderChanged && next.transparency > 0.0f) color = cubeDisplay::withTransparency(color, next.transparency);
        if (shaderChanged && !filledCube::setItemShader(*item, color, !face, mirrored,
                nullptr, width)) return false;
        if ((rebuild || pending_.matrix != current_.matrix) && !item->setMatrix(&pending_.matrix)) return false;
        if (rebuild || orderChanged) {
            // SubScene は奥行き設定を変えたときも、既存バッファの再関連付けが必要。
            MVertexBufferArray vertices;
            vertices.addBuffer("positions", &buffers_->positions);
            const auto box = buffers_->geometry ? buffers_->geometry->bounds : stockBounds<Attributes>();
            if (!setGeometryForRenderItem(*item, vertices, indices, &box)) return false;
        }
        if (rebuild || pending_.display.selectable != current_.display.selectable)
            item->setSelectionMask(selectionMask(pending_.display.selectable && !templated));
        if (rebuild || pending_.display.hideOnPlayback != current_.display.hideOnPlayback)
            item->setHideOnPlayback(pending_.display.hideOnPlayback);
        if (!item->isEnabled()) item->enable(true);
        lastId = id;
        return true;
    }

    const MObjectHandle object_;
    mutable SceneState pending_;
    mutable displayCache::DisplayCache<DisplayState> display_;
    mutable std::uint64_t pathRevision_ = 0;
    mutable Deformation<Node> deformation_;
    SceneState current_;
    std::shared_ptr<Buffers> buffers_;
    const StockShapes<Attributes> stock_;
    mutable SubSceneTemplateItems templateItems_;
    MUint64 itemId_ = 0;
    bool ready_ = false;
};

}

void* createFixedNode() { return new AdjustableSquareNode(fixedAttributes, fixedDrawAttributes, true); }
MStatus initializeFixedNode() {
    const auto status = fixedAttributes.initialize();
    return status ? fixedDrawAttributes.initialize() : status;
}
void* createDeformableNode() { return new DeformableSquareNode(deformableAttributes, deformableDrawAttributes); }
MStatus initializeDeformableNode() {
    return DeformableSquareNode::initialize(deformableAttributes, deformableDrawAttributes, "__________", "_________");
}
MPxGeometryOverride* createFixedGeometryOverride(const MObject& object) { return new GeometryOverride<SquareAttributes>(object); }
MPxSubSceneOverride* createDeformableSubSceneOverride(const MObject& object) {
    return new SubSceneOverride<DeformableSquareNode>(object);
}
void cleanupDrawResources() {
    const std::lock_guard<std::mutex> lock(buffersMutex);
    for (auto& buffers : sharedBuffers<SquareAttributes>) buffers.reset();
}

}

namespace bdUtilNodes::arcShape {

using namespace squareShape;

const ShapeType fixedRadial{"bdCtrlShp_ArcRadial", MTypeId(0x00142729), "drawdb/geometry/bdCtrlShp_ArcRadial"};
const ShapeType deformableRadial{"bdCtrlShp_DeformableArcRadial", MTypeId(0x0014272A),
    "drawdb/subscene/bdCtrlShp_DeformableArcRadial"};
const ShapeType fixedAxial{"bdCtrlShp_ArcAxial", MTypeId(0x0014272B), "drawdb/geometry/bdCtrlShp_ArcAxial"};
const ShapeType deformableAxial{"bdCtrlShp_DeformableArcAxial", MTypeId(0x0014272C),
    "drawdb/subscene/bdCtrlShp_DeformableArcAxial"};
const MString registrant("bdArcShape");

void* createFixedRadialNode() { return new AdjustableArcNode(fixedRadialAttributes, fixedRadialDrawAttributes, true); }
MStatus initializeFixedRadialNode() {
    const auto status = fixedRadialAttributes.initialize();
    return status ? fixedRadialDrawAttributes.initialize("________") : status;
}
void* createDeformableRadialNode() { return new DeformableRadialNode(deformableRadialAttributes, deformableRadialDrawAttributes); }
MStatus initializeDeformableRadialNode() {
    return DeformableRadialNode::initialize(deformableRadialAttributes, deformableRadialDrawAttributes, "_________", "________");
}
void* createFixedAxialNode() { return new AdjustableArcNode(fixedAxialAttributes, fixedAxialDrawAttributes, true); }
MStatus initializeFixedAxialNode() {
    const auto status = fixedAxialAttributes.initialize();
    return status ? fixedAxialDrawAttributes.initialize("________") : status;
}
void* createDeformableAxialNode() { return new DeformableAxialNode(deformableAxialAttributes, deformableAxialDrawAttributes); }
MStatus initializeDeformableAxialNode() {
    return DeformableAxialNode::initialize(deformableAxialAttributes, deformableAxialDrawAttributes, "_________", "________");
}
MHWRender::MPxGeometryOverride* createGeometryOverride(const MObject& object) { return new GeometryOverride<ArcAttributes>(object); }
MHWRender::MPxSubSceneOverride* createRadialSubSceneOverride(const MObject& object) {
    return new SubSceneOverride<DeformableRadialNode>(object);
}
MHWRender::MPxSubSceneOverride* createAxialSubSceneOverride(const MObject& object) {
    return new SubSceneOverride<DeformableAxialNode>(object);
}
void cleanupDrawResources() {
    const std::lock_guard<std::mutex> lock(buffersMutex);
    for (auto& buffers : sharedBuffers<ArcAttributes>) buffers.reset();
}

}

namespace bdUtilNodes::circleShape {

using squareShape::ShapeType;

const ShapeType fixed{"bdCtrlShp_Circle", MTypeId(0x00142737), "drawdb/geometry/bdCtrlShp_Circle"};
const ShapeType deformable{"bdCtrlShp_DeformableCircle", MTypeId(0x00142738),
    "drawdb/subscene/bdCtrlShp_DeformableCircle"};
const MString registrant("bdCircleShape");

void* createFixedNode() {
    return new squareShape::AdjustableCircleNode(squareShape::fixedCircleAttributes,
        squareShape::fixedCircleDrawAttributes, true);
}
MStatus initializeFixedNode() {
    const auto status = squareShape::fixedCircleAttributes.initialize();
    return status ? squareShape::fixedCircleDrawAttributes.initialize() : status;
}
void* createDeformableNode() {
    return new squareShape::DeformableCircleNode(squareShape::deformableCircleAttributes,
        squareShape::deformableCircleDrawAttributes);
}
MStatus initializeDeformableNode() {
    return squareShape::DeformableCircleNode::initialize(squareShape::deformableCircleAttributes,
        squareShape::deformableCircleDrawAttributes, "__________", "_________");
}
MHWRender::MPxGeometryOverride* createFixedGeometryOverride(const MObject& object) {
    return new squareShape::GeometryOverride<CircleAttributes>(object);
}
MHWRender::MPxSubSceneOverride* createDeformableSubSceneOverride(const MObject& object) {
    return new squareShape::SubSceneOverride<squareShape::DeformableCircleNode>(object);
}
void cleanupDrawResources() {
    const std::lock_guard<std::mutex> lock(squareShape::buffersMutex);
    for (auto& buffers : squareShape::sharedBuffers<CircleAttributes>) buffers.reset();
}

}

namespace bdUtilNodes::sphereShape {

using squareShape::ShapeType;

const ShapeType fixed{"bdCtrlShp_Sphere", MTypeId(0x00142739), "drawdb/geometry/bdCtrlShp_Sphere"};
const ShapeType deformable{"bdCtrlShp_DeformableSphere", MTypeId(0x0014273A),
    "drawdb/subscene/bdCtrlShp_DeformableSphere"};
const MString registrant("bdSphereShape");

void* createFixedNode() {
    return new squareShape::AdjustableSphereNode(squareShape::fixedSphereAttributes,
        squareShape::fixedSphereDrawAttributes, true);
}
MStatus initializeFixedNode() {
    const auto status = squareShape::fixedSphereAttributes.initialize();
    return status ? squareShape::fixedSphereDrawAttributes.initialize() : status;
}
void* createDeformableNode() {
    return new squareShape::DeformableSphereNode(squareShape::deformableSphereAttributes,
        squareShape::deformableSphereDrawAttributes);
}
MStatus initializeDeformableNode() {
    return squareShape::DeformableSphereNode::initialize(squareShape::deformableSphereAttributes,
        squareShape::deformableSphereDrawAttributes, "__________", "_________");
}
MHWRender::MPxGeometryOverride* createFixedGeometryOverride(const MObject& object) {
    return new squareShape::GeometryOverride<SphereAttributes>(object);
}
MHWRender::MPxSubSceneOverride* createDeformableSubSceneOverride(const MObject& object) {
    return new squareShape::SubSceneOverride<squareShape::DeformableSphereNode>(object);
}
void cleanupDrawResources() {
    const std::lock_guard<std::mutex> lock(squareShape::buffersMutex);
    for (auto& buffers : squareShape::sharedBuffers<SphereAttributes>) buffers.reset();
}

}

namespace bdUtilNodes::diamondShape {

using squareShape::ShapeType;

const ShapeType fixed{"bdCtrlShp_Diamond", MTypeId(0x0014273B), "drawdb/geometry/bdCtrlShp_Diamond"};
const ShapeType deformable{"bdCtrlShp_DeformableDiamond", MTypeId(0x0014273C),
    "drawdb/subscene/bdCtrlShp_DeformableDiamond"};
const MString registrant("bdDiamondShape");

void* createFixedNode() {
    return new squareShape::AdjustableDiamondNode(squareShape::fixedDiamondAttributes,
        squareShape::fixedDiamondDrawAttributes, true);
}
MStatus initializeFixedNode() {
    const auto status = squareShape::fixedDiamondAttributes.initialize();
    return status ? squareShape::fixedDiamondDrawAttributes.initialize() : status;
}
void* createDeformableNode() {
    return new squareShape::DeformableDiamondNode(squareShape::deformableDiamondAttributes,
        squareShape::deformableDiamondDrawAttributes);
}
MStatus initializeDeformableNode() {
    return squareShape::DeformableDiamondNode::initialize(squareShape::deformableDiamondAttributes,
        squareShape::deformableDiamondDrawAttributes, "__________", "_________");
}
MHWRender::MPxGeometryOverride* createFixedGeometryOverride(const MObject& object) {
    return new squareShape::GeometryOverride<DiamondAttributes>(object);
}
MHWRender::MPxSubSceneOverride* createDeformableSubSceneOverride(const MObject& object) {
    return new squareShape::SubSceneOverride<squareShape::DeformableDiamondNode>(object);
}
void cleanupDrawResources() {
    const std::lock_guard<std::mutex> lock(squareShape::buffersMutex);
    for (auto& buffers : squareShape::sharedBuffers<DiamondAttributes>) buffers.reset();
}

}

namespace bdUtilNodes::triangleShape {

using squareShape::ShapeType;

const ShapeType fixed{"bdCtrlShp_Triangle", MTypeId(0x0014273D), "drawdb/geometry/bdCtrlShp_Triangle"};
const ShapeType deformable{"bdCtrlShp_DeformableTriangle", MTypeId(0x0014273E),
    "drawdb/subscene/bdCtrlShp_DeformableTriangle"};
const MString registrant("bdTriangleShape");

void* createFixedNode() {
    return new squareShape::AdjustableTriangleNode(squareShape::fixedTriangleAttributes,
        squareShape::fixedTriangleDrawAttributes, true);
}
MStatus initializeFixedNode() {
    const auto status = squareShape::fixedTriangleAttributes.initialize();
    return status ? squareShape::fixedTriangleDrawAttributes.initialize() : status;
}
void* createDeformableNode() {
    return new squareShape::DeformableTriangleNode(squareShape::deformableTriangleAttributes,
        squareShape::deformableTriangleDrawAttributes);
}
MStatus initializeDeformableNode() {
    return squareShape::DeformableTriangleNode::initialize(squareShape::deformableTriangleAttributes,
        squareShape::deformableTriangleDrawAttributes, "__________", "_________");
}
MHWRender::MPxGeometryOverride* createFixedGeometryOverride(const MObject& object) {
    return new squareShape::GeometryOverride<TriangleAttributes>(object);
}
MHWRender::MPxSubSceneOverride* createDeformableSubSceneOverride(const MObject& object) {
    return new squareShape::SubSceneOverride<squareShape::DeformableTriangleNode>(object);
}
void cleanupDrawResources() {
    const std::lock_guard<std::mutex> lock(squareShape::buffersMutex);
    for (auto& buffers : squareShape::sharedBuffers<TriangleAttributes>) buffers.reset();
}

}

namespace bdUtilNodes::octahedronShape {

using squareShape::ShapeType;

const ShapeType fixed{"bdCtrlShp_Octahedron", MTypeId(0x0014273F), "drawdb/geometry/bdCtrlShp_Octahedron"};
const ShapeType deformable{"bdCtrlShp_DeformableOctahedron", MTypeId(0x00142740),
    "drawdb/subscene/bdCtrlShp_DeformableOctahedron"};
const MString registrant("bdOctahedronShape");

void* createFixedNode() {
    return new squareShape::AdjustableOctahedronNode(squareShape::fixedOctahedronAttributes,
        squareShape::fixedOctahedronDrawAttributes, true);
}
MStatus initializeFixedNode() {
    const auto status = squareShape::fixedOctahedronAttributes.initialize();
    return status ? squareShape::fixedOctahedronDrawAttributes.initialize() : status;
}
void* createDeformableNode() {
    return new squareShape::DeformableOctahedronNode(squareShape::deformableOctahedronAttributes,
        squareShape::deformableOctahedronDrawAttributes);
}
MStatus initializeDeformableNode() {
    return squareShape::DeformableOctahedronNode::initialize(squareShape::deformableOctahedronAttributes,
        squareShape::deformableOctahedronDrawAttributes, "__________", "_________");
}
MHWRender::MPxGeometryOverride* createFixedGeometryOverride(const MObject& object) {
    return new squareShape::GeometryOverride<OctahedronAttributes>(object);
}
MHWRender::MPxSubSceneOverride* createDeformableSubSceneOverride(const MObject& object) {
    return new squareShape::SubSceneOverride<squareShape::DeformableOctahedronNode>(object);
}
void cleanupDrawResources() {
    const std::lock_guard<std::mutex> lock(squareShape::buffersMutex);
    for (auto& buffers : squareShape::sharedBuffers<OctahedronAttributes>) buffers.reset();
}

}

namespace bdUtilNodes::cylinderShape {

using squareShape::ShapeType;

const ShapeType fixed{"bdCtrlShp_Cylinder", MTypeId(0x00142741), "drawdb/geometry/bdCtrlShp_Cylinder"};
const ShapeType deformable{"bdCtrlShp_DeformableCylinder", MTypeId(0x00142742),
    "drawdb/subscene/bdCtrlShp_DeformableCylinder"};
const MString registrant("bdCylinderShape");

void* createFixedNode() {
    return new squareShape::AdjustableCylinderNode(squareShape::fixedCylinderAttributes,
        squareShape::fixedCylinderDrawAttributes, true);
}
MStatus initializeFixedNode() {
    const auto status = squareShape::fixedCylinderAttributes.initialize();
    return status ? squareShape::fixedCylinderDrawAttributes.initialize() : status;
}
void* createDeformableNode() {
    return new squareShape::DeformableCylinderNode(squareShape::deformableCylinderAttributes,
        squareShape::deformableCylinderDrawAttributes);
}
MStatus initializeDeformableNode() {
    return squareShape::DeformableCylinderNode::initialize(squareShape::deformableCylinderAttributes,
        squareShape::deformableCylinderDrawAttributes, "__________", "_________");
}
MHWRender::MPxGeometryOverride* createFixedGeometryOverride(const MObject& object) {
    return new squareShape::GeometryOverride<CylinderAttributes>(object);
}
MHWRender::MPxSubSceneOverride* createDeformableSubSceneOverride(const MObject& object) {
    return new squareShape::SubSceneOverride<squareShape::DeformableCylinderNode>(object);
}
void cleanupDrawResources() {
    const std::lock_guard<std::mutex> lock(squareShape::buffersMutex);
    for (auto& buffers : squareShape::sharedBuffers<CylinderAttributes>) buffers.reset();
}

}

namespace bdUtilNodes::capsuleShape {

using squareShape::ShapeType;

const ShapeType fixed{"bdCtrlShp_Capsule", MTypeId(0x00142743), "drawdb/geometry/bdCtrlShp_Capsule"};
const ShapeType deformable{"bdCtrlShp_DeformableCapsule", MTypeId(0x00142744),
    "drawdb/subscene/bdCtrlShp_DeformableCapsule"};
const MString registrant("bdCapsuleShape");

void* createFixedNode() {
    return new squareShape::AdjustableCapsuleNode(squareShape::fixedCapsuleAttributes,
        squareShape::fixedCapsuleDrawAttributes, true);
}
MStatus initializeFixedNode() {
    const auto status = squareShape::fixedCapsuleAttributes.initialize();
    return status ? squareShape::fixedCapsuleDrawAttributes.initialize() : status;
}
void* createDeformableNode() {
    return new squareShape::DeformableCapsuleNode(squareShape::deformableCapsuleAttributes,
        squareShape::deformableCapsuleDrawAttributes);
}
MStatus initializeDeformableNode() {
    return squareShape::DeformableCapsuleNode::initialize(squareShape::deformableCapsuleAttributes,
        squareShape::deformableCapsuleDrawAttributes, "__________", "_________");
}
MHWRender::MPxGeometryOverride* createFixedGeometryOverride(const MObject& object) {
    return new squareShape::GeometryOverride<CapsuleAttributes>(object);
}
MHWRender::MPxSubSceneOverride* createDeformableSubSceneOverride(const MObject& object) {
    return new squareShape::SubSceneOverride<squareShape::DeformableCapsuleNode>(object);
}
void cleanupDrawResources() {
    const std::lock_guard<std::mutex> lock(squareShape::buffersMutex);
    for (auto& buffers : squareShape::sharedBuffers<CapsuleAttributes>) buffers.reset();
}

}

namespace bdUtilNodes::crossArcRadialShape {

using squareShape::ShapeType;

const ShapeType fixed{"bdCtrlShp_CrossArcRadial", MTypeId(0x00142745), "drawdb/geometry/bdCtrlShp_CrossArcRadial"};
const ShapeType deformable{"bdCtrlShp_DeformableCrossArcRadial", MTypeId(0x00142746),
    "drawdb/subscene/bdCtrlShp_DeformableCrossArcRadial"};
const MString registrant("bdCrossArcRadialShape");

void* createFixedNode() {
    return new squareShape::AdjustableCrossArcRadialNode(squareShape::fixedCrossArcRadialAttributes,
        squareShape::fixedCrossArcRadialDrawAttributes, true);
}
MStatus initializeFixedNode() {
    const auto status = squareShape::fixedCrossArcRadialAttributes.initialize();
    return status ? squareShape::fixedCrossArcRadialDrawAttributes.initialize("________") : status;
}
void* createDeformableNode() {
    return new squareShape::DeformableCrossArcRadialNode(squareShape::deformableCrossArcRadialAttributes,
        squareShape::deformableCrossArcRadialDrawAttributes);
}
MStatus initializeDeformableNode() {
    return squareShape::DeformableCrossArcRadialNode::initialize(squareShape::deformableCrossArcRadialAttributes,
        squareShape::deformableCrossArcRadialDrawAttributes, "_________", "________");
}
MHWRender::MPxGeometryOverride* createFixedGeometryOverride(const MObject& object) {
    return new squareShape::GeometryOverride<CrossArcRadialAttributes>(object);
}
MHWRender::MPxSubSceneOverride* createDeformableSubSceneOverride(const MObject& object) {
    return new squareShape::SubSceneOverride<squareShape::DeformableCrossArcRadialNode>(object);
}
void cleanupDrawResources() {
    const std::lock_guard<std::mutex> lock(squareShape::buffersMutex);
    for (auto& buffers : squareShape::sharedBuffers<CrossArcRadialAttributes>) buffers.reset();
}

}

namespace bdUtilNodes::crossArcAxialShape {

using squareShape::ShapeType;

const ShapeType fixed{"bdCtrlShp_CrossArcAxial", MTypeId(0x00142747), "drawdb/geometry/bdCtrlShp_CrossArcAxial"};
const ShapeType deformable{"bdCtrlShp_DeformableCrossArcAxial", MTypeId(0x00142748),
    "drawdb/subscene/bdCtrlShp_DeformableCrossArcAxial"};
const MString registrant("bdCrossArcAxialShape");

void* createFixedNode() {
    return new squareShape::AdjustableCrossArcAxialNode(squareShape::fixedCrossArcAxialAttributes,
        squareShape::fixedCrossArcAxialDrawAttributes, true);
}
MStatus initializeFixedNode() {
    const auto status = squareShape::fixedCrossArcAxialAttributes.initialize();
    return status ? squareShape::fixedCrossArcAxialDrawAttributes.initialize("________") : status;
}
void* createDeformableNode() {
    return new squareShape::DeformableCrossArcAxialNode(squareShape::deformableCrossArcAxialAttributes,
        squareShape::deformableCrossArcAxialDrawAttributes);
}
MStatus initializeDeformableNode() {
    return squareShape::DeformableCrossArcAxialNode::initialize(squareShape::deformableCrossArcAxialAttributes,
        squareShape::deformableCrossArcAxialDrawAttributes, "_________", "________");
}
MHWRender::MPxGeometryOverride* createFixedGeometryOverride(const MObject& object) {
    return new squareShape::GeometryOverride<CrossArcAxialAttributes>(object);
}
MHWRender::MPxSubSceneOverride* createDeformableSubSceneOverride(const MObject& object) {
    return new squareShape::SubSceneOverride<squareShape::DeformableCrossArcAxialNode>(object);
}
void cleanupDrawResources() {
    const std::lock_guard<std::mutex> lock(squareShape::buffersMutex);
    for (auto& buffers : squareShape::sharedBuffers<CrossArcAxialAttributes>) buffers.reset();
}

}

namespace bdUtilNodes::arrowPlanarShape {

using squareShape::ShapeType;

const ShapeType fixed{"bdCtrlShp_ArrowPlanar", MTypeId(0x00142749), "drawdb/geometry/bdCtrlShp_ArrowPlanar"};
const ShapeType deformable{"bdCtrlShp_DeformableArrowPlanar", MTypeId(0x0014274A),
    "drawdb/subscene/bdCtrlShp_DeformableArrowPlanar"};
const MString registrant("bdArrowPlanarShape");

void* createFixedNode() {
    return new squareShape::AdjustableArrowPlanarNode(squareShape::fixedArrowPlanarAttributes,
        squareShape::fixedArrowPlanarDrawAttributes, true);
}
MStatus initializeFixedNode() {
    const auto status = squareShape::fixedArrowPlanarAttributes.initialize();
    return status ? squareShape::fixedArrowPlanarDrawAttributes.initialize() : status;
}
void* createDeformableNode() {
    return new squareShape::DeformableArrowPlanarNode(squareShape::deformableArrowPlanarAttributes,
        squareShape::deformableArrowPlanarDrawAttributes);
}
MStatus initializeDeformableNode() {
    return squareShape::DeformableArrowPlanarNode::initialize(squareShape::deformableArrowPlanarAttributes,
        squareShape::deformableArrowPlanarDrawAttributes, "__________", "_________");
}
MHWRender::MPxGeometryOverride* createFixedGeometryOverride(const MObject& object) {
    return new squareShape::GeometryOverride<ArrowPlanarAttributes>(object);
}
MHWRender::MPxSubSceneOverride* createDeformableSubSceneOverride(const MObject& object) {
    return new squareShape::SubSceneOverride<squareShape::DeformableArrowPlanarNode>(object);
}
void cleanupDrawResources() {
    const std::lock_guard<std::mutex> lock(squareShape::buffersMutex);
    for (auto& buffers : squareShape::sharedBuffers<ArrowPlanarAttributes>) buffers.reset();
}

}

namespace bdUtilNodes::squareArrowPlanarShape {

using squareShape::ShapeType;

const ShapeType fixed{"bdCtrlShp_SquareArrowPlanar", MTypeId(0x0014274B),
    "drawdb/geometry/bdCtrlShp_SquareArrowPlanar"};
const ShapeType deformable{"bdCtrlShp_DeformableSquareArrowPlanar", MTypeId(0x0014274C),
    "drawdb/subscene/bdCtrlShp_DeformableSquareArrowPlanar"};
const MString registrant("bdSquareArrowPlanarShape");

void* createFixedNode() {
    return new squareShape::AdjustableSquareArrowPlanarNode(squareShape::fixedSquareArrowPlanarAttributes,
        squareShape::fixedSquareArrowPlanarDrawAttributes, true);
}
MStatus initializeFixedNode() {
    const auto status = squareShape::fixedSquareArrowPlanarAttributes.initialize();
    return status ? squareShape::fixedSquareArrowPlanarDrawAttributes.initialize() : status;
}
void* createDeformableNode() {
    return new squareShape::DeformableSquareArrowPlanarNode(squareShape::deformableSquareArrowPlanarAttributes,
        squareShape::deformableSquareArrowPlanarDrawAttributes);
}
MStatus initializeDeformableNode() {
    return squareShape::DeformableSquareArrowPlanarNode::initialize(squareShape::deformableSquareArrowPlanarAttributes,
        squareShape::deformableSquareArrowPlanarDrawAttributes, "__________", "_________");
}
MHWRender::MPxGeometryOverride* createFixedGeometryOverride(const MObject& object) {
    return new squareShape::GeometryOverride<SquareArrowPlanarAttributes>(object);
}
MHWRender::MPxSubSceneOverride* createDeformableSubSceneOverride(const MObject& object) {
    return new squareShape::SubSceneOverride<squareShape::DeformableSquareArrowPlanarNode>(object);
}
void cleanupDrawResources() {
    const std::lock_guard<std::mutex> lock(squareShape::buffersMutex);
    for (auto& buffers : squareShape::sharedBuffers<SquareArrowPlanarAttributes>) buffers.reset();
}

}

namespace bdUtilNodes::diamondArrowPlanarShape {

using squareShape::ShapeType;

const ShapeType fixed{"bdCtrlShp_DiamondArrowPlanar", MTypeId(0x0014274D),
    "drawdb/geometry/bdCtrlShp_DiamondArrowPlanar"};
const ShapeType deformable{"bdCtrlShp_DeformableDiamondArrowPlanar", MTypeId(0x0014274E),
    "drawdb/subscene/bdCtrlShp_DeformableDiamondArrowPlanar"};
const MString registrant("bdDiamondArrowPlanarShape");

void* createFixedNode() {
    return new squareShape::AdjustableDiamondArrowPlanarNode(squareShape::fixedDiamondArrowPlanarAttributes,
        squareShape::fixedDiamondArrowPlanarDrawAttributes, true);
}
MStatus initializeFixedNode() {
    const auto status = squareShape::fixedDiamondArrowPlanarAttributes.initialize();
    return status ? squareShape::fixedDiamondArrowPlanarDrawAttributes.initialize() : status;
}
void* createDeformableNode() {
    return new squareShape::DeformableDiamondArrowPlanarNode(squareShape::deformableDiamondArrowPlanarAttributes,
        squareShape::deformableDiamondArrowPlanarDrawAttributes);
}
MStatus initializeDeformableNode() {
    return squareShape::DeformableDiamondArrowPlanarNode::initialize(squareShape::deformableDiamondArrowPlanarAttributes,
        squareShape::deformableDiamondArrowPlanarDrawAttributes, "__________", "_________");
}
MHWRender::MPxGeometryOverride* createFixedGeometryOverride(const MObject& object) {
    return new squareShape::GeometryOverride<DiamondArrowPlanarAttributes>(object);
}
MHWRender::MPxSubSceneOverride* createDeformableSubSceneOverride(const MObject& object) {
    return new squareShape::SubSceneOverride<squareShape::DeformableDiamondArrowPlanarNode>(object);
}
void cleanupDrawResources() {
    const std::lock_guard<std::mutex> lock(squareShape::buffersMutex);
    for (auto& buffers : squareShape::sharedBuffers<DiamondArrowPlanarAttributes>) buffers.reset();
}

}

namespace bdUtilNodes::circleArrowPlanarShape {

using squareShape::ShapeType;

const ShapeType fixed{"bdCtrlShp_CircleArrowPlanar", MTypeId(0x0014274F),
    "drawdb/geometry/bdCtrlShp_CircleArrowPlanar"};
const ShapeType deformable{"bdCtrlShp_DeformableCircleArrowPlanar", MTypeId(0x00142750),
    "drawdb/subscene/bdCtrlShp_DeformableCircleArrowPlanar"};
const MString registrant("bdCircleArrowPlanarShape");

void* createFixedNode() {
    return new squareShape::AdjustableCircleArrowPlanarNode(squareShape::fixedCircleArrowPlanarAttributes,
        squareShape::fixedCircleArrowPlanarDrawAttributes, true);
}
MStatus initializeFixedNode() {
    const auto status = squareShape::fixedCircleArrowPlanarAttributes.initialize();
    return status ? squareShape::fixedCircleArrowPlanarDrawAttributes.initialize() : status;
}
void* createDeformableNode() {
    return new squareShape::DeformableCircleArrowPlanarNode(squareShape::deformableCircleArrowPlanarAttributes,
        squareShape::deformableCircleArrowPlanarDrawAttributes);
}
MStatus initializeDeformableNode() {
    return squareShape::DeformableCircleArrowPlanarNode::initialize(squareShape::deformableCircleArrowPlanarAttributes,
        squareShape::deformableCircleArrowPlanarDrawAttributes, "__________", "_________");
}
MHWRender::MPxGeometryOverride* createFixedGeometryOverride(const MObject& object) {
    return new squareShape::GeometryOverride<CircleArrowPlanarAttributes>(object);
}
MHWRender::MPxSubSceneOverride* createDeformableSubSceneOverride(const MObject& object) {
    return new squareShape::SubSceneOverride<squareShape::DeformableCircleArrowPlanarNode>(object);
}
void cleanupDrawResources() {
    const std::lock_guard<std::mutex> lock(squareShape::buffersMutex);
    for (auto& buffers : squareShape::sharedBuffers<CircleArrowPlanarAttributes>) buffers.reset();
}

}

namespace bdUtilNodes::squareArrowAxialShape {

using squareShape::ShapeType;

const ShapeType fixed{"bdCtrlShp_SquareArrowAxial", MTypeId(0x00142751),
    "drawdb/geometry/bdCtrlShp_SquareArrowAxial"};
const ShapeType deformable{"bdCtrlShp_DeformableSquareArrowAxial", MTypeId(0x00142752),
    "drawdb/subscene/bdCtrlShp_DeformableSquareArrowAxial"};
const MString registrant("bdSquareArrowAxialShape");

void* createFixedNode() {
    return new squareShape::AdjustableSquareArrowAxialNode(squareShape::fixedSquareArrowAxialAttributes,
        squareShape::fixedSquareArrowAxialDrawAttributes, true);
}
MStatus initializeFixedNode() {
    const auto status = squareShape::fixedSquareArrowAxialAttributes.initialize();
    return status ? squareShape::fixedSquareArrowAxialDrawAttributes.initialize() : status;
}
void* createDeformableNode() {
    return new squareShape::DeformableSquareArrowAxialNode(squareShape::deformableSquareArrowAxialAttributes,
        squareShape::deformableSquareArrowAxialDrawAttributes);
}
MStatus initializeDeformableNode() {
    return squareShape::DeformableSquareArrowAxialNode::initialize(squareShape::deformableSquareArrowAxialAttributes,
        squareShape::deformableSquareArrowAxialDrawAttributes, "__________", "_________");
}
MHWRender::MPxGeometryOverride* createFixedGeometryOverride(const MObject& object) {
    return new squareShape::GeometryOverride<SquareArrowAxialAttributes>(object);
}
MHWRender::MPxSubSceneOverride* createDeformableSubSceneOverride(const MObject& object) {
    return new squareShape::SubSceneOverride<squareShape::DeformableSquareArrowAxialNode>(object);
}
void cleanupDrawResources() {
    const std::lock_guard<std::mutex> lock(squareShape::buffersMutex);
    for (auto& buffers : squareShape::sharedBuffers<SquareArrowAxialAttributes>) buffers.reset();
}

}

namespace bdUtilNodes::diamondArrowAxialShape {

using squareShape::ShapeType;

const ShapeType fixed{"bdCtrlShp_DiamondArrowAxial", MTypeId(0x00142753),
    "drawdb/geometry/bdCtrlShp_DiamondArrowAxial"};
const ShapeType deformable{"bdCtrlShp_DeformableDiamondArrowAxial", MTypeId(0x00142754),
    "drawdb/subscene/bdCtrlShp_DeformableDiamondArrowAxial"};
const MString registrant("bdDiamondArrowAxialShape");

void* createFixedNode() {
    return new squareShape::AdjustableDiamondArrowAxialNode(squareShape::fixedDiamondArrowAxialAttributes,
        squareShape::fixedDiamondArrowAxialDrawAttributes, true);
}
MStatus initializeFixedNode() {
    const auto status = squareShape::fixedDiamondArrowAxialAttributes.initialize();
    return status ? squareShape::fixedDiamondArrowAxialDrawAttributes.initialize() : status;
}
void* createDeformableNode() {
    return new squareShape::DeformableDiamondArrowAxialNode(squareShape::deformableDiamondArrowAxialAttributes,
        squareShape::deformableDiamondArrowAxialDrawAttributes);
}
MStatus initializeDeformableNode() {
    return squareShape::DeformableDiamondArrowAxialNode::initialize(squareShape::deformableDiamondArrowAxialAttributes,
        squareShape::deformableDiamondArrowAxialDrawAttributes, "__________", "_________");
}
MHWRender::MPxGeometryOverride* createFixedGeometryOverride(const MObject& object) {
    return new squareShape::GeometryOverride<DiamondArrowAxialAttributes>(object);
}
MHWRender::MPxSubSceneOverride* createDeformableSubSceneOverride(const MObject& object) {
    return new squareShape::SubSceneOverride<squareShape::DeformableDiamondArrowAxialNode>(object);
}
void cleanupDrawResources() {
    const std::lock_guard<std::mutex> lock(squareShape::buffersMutex);
    for (auto& buffers : squareShape::sharedBuffers<DiamondArrowAxialAttributes>) buffers.reset();
}

}

namespace bdUtilNodes::circleArrowAxialShape {

using squareShape::ShapeType;

const ShapeType fixed{"bdCtrlShp_CircleArrowAxial", MTypeId(0x00142755),
    "drawdb/geometry/bdCtrlShp_CircleArrowAxial"};
const ShapeType deformable{"bdCtrlShp_DeformableCircleArrowAxial", MTypeId(0x00142756),
    "drawdb/subscene/bdCtrlShp_DeformableCircleArrowAxial"};
const MString registrant("bdCircleArrowAxialShape");

void* createFixedNode() {
    return new squareShape::AdjustableCircleArrowAxialNode(squareShape::fixedCircleArrowAxialAttributes,
        squareShape::fixedCircleArrowAxialDrawAttributes, true);
}
MStatus initializeFixedNode() {
    const auto status = squareShape::fixedCircleArrowAxialAttributes.initialize();
    return status ? squareShape::fixedCircleArrowAxialDrawAttributes.initialize() : status;
}
void* createDeformableNode() {
    return new squareShape::DeformableCircleArrowAxialNode(squareShape::deformableCircleArrowAxialAttributes,
        squareShape::deformableCircleArrowAxialDrawAttributes);
}
MStatus initializeDeformableNode() {
    return squareShape::DeformableCircleArrowAxialNode::initialize(squareShape::deformableCircleArrowAxialAttributes,
        squareShape::deformableCircleArrowAxialDrawAttributes, "__________", "_________");
}
MHWRender::MPxGeometryOverride* createFixedGeometryOverride(const MObject& object) {
    return new squareShape::GeometryOverride<CircleArrowAxialAttributes>(object);
}
MHWRender::MPxSubSceneOverride* createDeformableSubSceneOverride(const MObject& object) {
    return new squareShape::SubSceneOverride<squareShape::DeformableCircleArrowAxialNode>(object);
}
void cleanupDrawResources() {
    const std::lock_guard<std::mutex> lock(squareShape::buffersMutex);
    for (auto& buffers : squareShape::sharedBuffers<CircleArrowAxialAttributes>) buffers.reset();
}

}

namespace bdUtilNodes::arrowSpatialShape {

using squareShape::ShapeType;

const ShapeType fixed{"bdCtrlShp_ArrowSpatial", MTypeId(0x00142757),
    "drawdb/geometry/bdCtrlShp_ArrowSpatial"};
const ShapeType deformable{"bdCtrlShp_DeformableArrowSpatial", MTypeId(0x00142758),
    "drawdb/subscene/bdCtrlShp_DeformableArrowSpatial"};
const MString registrant("bdArrowSpatialShape");

void* createFixedNode() {
    return new squareShape::AdjustableArrowSpatialNode(squareShape::fixedArrowSpatialAttributes,
        squareShape::fixedArrowSpatialDrawAttributes, true);
}
MStatus initializeFixedNode() {
    const auto status = squareShape::fixedArrowSpatialAttributes.initialize();
    return status ? squareShape::fixedArrowSpatialDrawAttributes.initialize() : status;
}
void* createDeformableNode() {
    return new squareShape::DeformableArrowSpatialNode(squareShape::deformableArrowSpatialAttributes,
        squareShape::deformableArrowSpatialDrawAttributes);
}
MStatus initializeDeformableNode() {
    return squareShape::DeformableArrowSpatialNode::initialize(squareShape::deformableArrowSpatialAttributes,
        squareShape::deformableArrowSpatialDrawAttributes, "__________", "_________");
}
MHWRender::MPxGeometryOverride* createFixedGeometryOverride(const MObject& object) {
    return new squareShape::GeometryOverride<ArrowSpatialAttributes>(object);
}
MHWRender::MPxSubSceneOverride* createDeformableSubSceneOverride(const MObject& object) {
    return new squareShape::SubSceneOverride<squareShape::DeformableArrowSpatialNode>(object);
}
void cleanupDrawResources() {
    const std::lock_guard<std::mutex> lock(squareShape::buffersMutex);
    for (auto& buffers : squareShape::sharedBuffers<ArrowSpatialAttributes>) buffers.reset();
}

}

namespace bdUtilNodes::squareArrowSpatialShape {

using squareShape::ShapeType;

const ShapeType fixed{"bdCtrlShp_SquareArrowSpatial", MTypeId(0x00142759),
    "drawdb/geometry/bdCtrlShp_SquareArrowSpatial"};
const ShapeType deformable{"bdCtrlShp_DeformableSquareArrowSpatial", MTypeId(0x0014275A),
    "drawdb/subscene/bdCtrlShp_DeformableSquareArrowSpatial"};
const MString registrant("bdSquareArrowSpatialShape");

void* createFixedNode() {
    return new squareShape::AdjustableSquareArrowSpatialNode(squareShape::fixedSquareArrowSpatialAttributes,
        squareShape::fixedSquareArrowSpatialDrawAttributes, true);
}
MStatus initializeFixedNode() {
    const auto status = squareShape::fixedSquareArrowSpatialAttributes.initialize();
    return status ? squareShape::fixedSquareArrowSpatialDrawAttributes.initialize() : status;
}
void* createDeformableNode() {
    return new squareShape::DeformableSquareArrowSpatialNode(squareShape::deformableSquareArrowSpatialAttributes,
        squareShape::deformableSquareArrowSpatialDrawAttributes);
}
MStatus initializeDeformableNode() {
    return squareShape::DeformableSquareArrowSpatialNode::initialize(squareShape::deformableSquareArrowSpatialAttributes,
        squareShape::deformableSquareArrowSpatialDrawAttributes, "__________", "_________");
}
MHWRender::MPxGeometryOverride* createFixedGeometryOverride(const MObject& object) {
    return new squareShape::GeometryOverride<SquareArrowSpatialAttributes>(object);
}
MHWRender::MPxSubSceneOverride* createDeformableSubSceneOverride(const MObject& object) {
    return new squareShape::SubSceneOverride<squareShape::DeformableSquareArrowSpatialNode>(object);
}
void cleanupDrawResources() {
    const std::lock_guard<std::mutex> lock(squareShape::buffersMutex);
    for (auto& buffers : squareShape::sharedBuffers<SquareArrowSpatialAttributes>) buffers.reset();
}

}

namespace bdUtilNodes::diamondArrowSpatialShape {

using squareShape::ShapeType;

const ShapeType fixed{"bdCtrlShp_DiamondArrowSpatial", MTypeId(0x0014275B),
    "drawdb/geometry/bdCtrlShp_DiamondArrowSpatial"};
const ShapeType deformable{"bdCtrlShp_DeformableDiamondArrowSpatial", MTypeId(0x0014275C),
    "drawdb/subscene/bdCtrlShp_DeformableDiamondArrowSpatial"};
const MString registrant("bdDiamondArrowSpatialShape");

void* createFixedNode() {
    return new squareShape::AdjustableDiamondArrowSpatialNode(squareShape::fixedDiamondArrowSpatialAttributes,
        squareShape::fixedDiamondArrowSpatialDrawAttributes, true);
}
MStatus initializeFixedNode() {
    const auto status = squareShape::fixedDiamondArrowSpatialAttributes.initialize();
    return status ? squareShape::fixedDiamondArrowSpatialDrawAttributes.initialize() : status;
}
void* createDeformableNode() {
    return new squareShape::DeformableDiamondArrowSpatialNode(squareShape::deformableDiamondArrowSpatialAttributes,
        squareShape::deformableDiamondArrowSpatialDrawAttributes);
}
MStatus initializeDeformableNode() {
    return squareShape::DeformableDiamondArrowSpatialNode::initialize(squareShape::deformableDiamondArrowSpatialAttributes,
        squareShape::deformableDiamondArrowSpatialDrawAttributes, "__________", "_________");
}
MHWRender::MPxGeometryOverride* createFixedGeometryOverride(const MObject& object) {
    return new squareShape::GeometryOverride<DiamondArrowSpatialAttributes>(object);
}
MHWRender::MPxSubSceneOverride* createDeformableSubSceneOverride(const MObject& object) {
    return new squareShape::SubSceneOverride<squareShape::DeformableDiamondArrowSpatialNode>(object);
}
void cleanupDrawResources() {
    const std::lock_guard<std::mutex> lock(squareShape::buffersMutex);
    for (auto& buffers : squareShape::sharedBuffers<DiamondArrowSpatialAttributes>) buffers.reset();
}

}

namespace bdUtilNodes::circleArrowSpatialShape {

using squareShape::ShapeType;

const ShapeType fixed{"bdCtrlShp_CircleArrowSpatial", MTypeId(0x0014275D),
    "drawdb/geometry/bdCtrlShp_CircleArrowSpatial"};
const ShapeType deformable{"bdCtrlShp_DeformableCircleArrowSpatial", MTypeId(0x0014275E),
    "drawdb/subscene/bdCtrlShp_DeformableCircleArrowSpatial"};
const MString registrant("bdCircleArrowSpatialShape");

void* createFixedNode() {
    return new squareShape::AdjustableCircleArrowSpatialNode(squareShape::fixedCircleArrowSpatialAttributes,
        squareShape::fixedCircleArrowSpatialDrawAttributes, true);
}
MStatus initializeFixedNode() {
    const auto status = squareShape::fixedCircleArrowSpatialAttributes.initialize();
    return status ? squareShape::fixedCircleArrowSpatialDrawAttributes.initialize() : status;
}
void* createDeformableNode() {
    return new squareShape::DeformableCircleArrowSpatialNode(squareShape::deformableCircleArrowSpatialAttributes,
        squareShape::deformableCircleArrowSpatialDrawAttributes);
}
MStatus initializeDeformableNode() {
    return squareShape::DeformableCircleArrowSpatialNode::initialize(squareShape::deformableCircleArrowSpatialAttributes,
        squareShape::deformableCircleArrowSpatialDrawAttributes, "__________", "_________");
}
MHWRender::MPxGeometryOverride* createFixedGeometryOverride(const MObject& object) {
    return new squareShape::GeometryOverride<CircleArrowSpatialAttributes>(object);
}
MHWRender::MPxSubSceneOverride* createDeformableSubSceneOverride(const MObject& object) {
    return new squareShape::SubSceneOverride<squareShape::DeformableCircleArrowSpatialNode>(object);
}
void cleanupDrawResources() {
    const std::lock_guard<std::mutex> lock(squareShape::buffersMutex);
    for (auto& buffers : squareShape::sharedBuffers<CircleArrowSpatialAttributes>) buffers.reset();
}

}

namespace bdUtilNodes::gearShape {

using squareShape::ShapeType;

const ShapeType fixed{"bdCtrlShp_Gear", MTypeId(0x0014275F), "drawdb/geometry/bdCtrlShp_Gear"};
const ShapeType deformable{"bdCtrlShp_DeformableGear", MTypeId(0x00142760),
    "drawdb/subscene/bdCtrlShp_DeformableGear"};
const MString registrant("bdGearShape");

void* createFixedNode() {
    return new squareShape::AdjustableGearNode(squareShape::fixedGearAttributes,
        squareShape::fixedGearDrawAttributes, true);
}
MStatus initializeFixedNode() {
    const auto status = squareShape::fixedGearAttributes.initialize();
    return status ? squareShape::fixedGearDrawAttributes.initialize() : status;
}
void* createDeformableNode() {
    return new squareShape::DeformableGearNode(squareShape::deformableGearAttributes,
        squareShape::deformableGearDrawAttributes);
}
MStatus initializeDeformableNode() {
    return squareShape::DeformableGearNode::initialize(squareShape::deformableGearAttributes,
        squareShape::deformableGearDrawAttributes, "__________", "_________");
}
MHWRender::MPxGeometryOverride* createFixedGeometryOverride(const MObject& object) {
    return new squareShape::GeometryOverride<GearAttributes>(object);
}
MHWRender::MPxSubSceneOverride* createDeformableSubSceneOverride(const MObject& object) {
    return new squareShape::SubSceneOverride<squareShape::DeformableGearNode>(object);
}
void cleanupDrawResources() {
    const std::lock_guard<std::mutex> lock(squareShape::buffersMutex);
    for (auto& buffers : squareShape::sharedBuffers<GearAttributes>) buffers.reset();
}

}
