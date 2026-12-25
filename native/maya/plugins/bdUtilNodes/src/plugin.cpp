#include <array>

#include <maya/MFnPlugin.h>
#include <maya/MDrawRegistry.h>
#include <maya/MObject.h>
#include <maya/MStatus.h>

#include "bdUtilNodes/draw/FilledCubeDraw.h"
#include "bdUtilNodes/nodes/BdControllerShapeNode.h"
#include "bdUtilNodes/nodes/BdShpLCubeNode.h"
#include "bdUtilNodes/nodes/BdShpLDeformableCubeNode.h"
#include "bdUtilNodes/nodes/BdShpUnifiedCubeNode.h"
#include "bdUtilNodes/nodes/CtrlShpLocator.h"
#include "bdUtilNodes/nodes/ColorCubeShape.h"
#include "bdUtilNodes/nodes/SquareShape.h"
#include "bdUtilNodes/nodes/ArcShape.h"
#include "bdUtilNodes/nodes/ArrowPlanarShape.h"
#include "bdUtilNodes/nodes/ArrowSpatialShape.h"
#include "bdUtilNodes/nodes/CapsuleShape.h"
#include "bdUtilNodes/nodes/CircleArrowAxialShape.h"
#include "bdUtilNodes/nodes/CircleArrowPlanarShape.h"
#include "bdUtilNodes/nodes/CircleArrowSpatialShape.h"
#include "bdUtilNodes/nodes/CircleShape.h"
#include "bdUtilNodes/nodes/CrossArcAxialShape.h"
#include "bdUtilNodes/nodes/CrossArcRadialShape.h"
#include "bdUtilNodes/nodes/CylinderShape.h"
#include "bdUtilNodes/nodes/DiamondArrowAxialShape.h"
#include "bdUtilNodes/nodes/DiamondArrowPlanarShape.h"
#include "bdUtilNodes/nodes/DiamondArrowSpatialShape.h"
#include "bdUtilNodes/nodes/DiamondShape.h"
#include "bdUtilNodes/nodes/GearShape.h"
#include "bdUtilNodes/nodes/OctahedronShape.h"
#include "bdUtilNodes/nodes/SphereShape.h"
#include "bdUtilNodes/nodes/SquareArrowAxialShape.h"
#include "bdUtilNodes/nodes/SquareArrowPlanarShape.h"
#include "bdUtilNodes/nodes/SquareArrowSpatialShape.h"
#include "bdUtilNodes/nodes/TriangleShape.h"
#include "bdUtilNodes/nodes/LineShape.h"
#include "bdUtilNodes/nodes/BdCtrlShpFocusBoundingBoxNode.h"
#include "bdUtilNodes/nodes/BdDeleteWithOwnerNode.h"
#include "bdUtilNodes/nodes/BdAnyConditionDblLNode.h"
#include "bdUtilNodes/nodes/BdAnyConditionDblLMultiNode.h"
#include "bdUtilNodes/nodes/BdAnyConditionDblANode.h"
#include "bdUtilNodes/nodes/BdAnyConditionDblAMultiNode.h"
#include "bdUtilNodes/nodes/BdAnyConditionDblNode.h"
#include "bdUtilNodes/nodes/BdAnyConditionDblMultiNode.h"
#include "bdUtilNodes/nodes/BdConditionDblACaseComposeNode.h"
#include "bdUtilNodes/nodes/BdConditionDblAExtraComposeNode.h"
#include "bdUtilNodes/nodes/BdConditionDblCaseComposeNode.h"
#include "bdUtilNodes/nodes/BdConditionDblExtraComposeNode.h"
#include "bdUtilNodes/nodes/BdConditionDblLCaseComposeNode.h"
#include "bdUtilNodes/nodes/BdConditionDblLExtraComposeNode.h"
#include "bdUtilNodes/nodes/BdDbl3AbsNode.h"
#include "bdUtilNodes/nodes/BdDbl3AddNode.h"
#include "bdUtilNodes/nodes/BdDbl3AddMultiNode.h"
#include "bdUtilNodes/nodes/BdDbl3AverageMultiNode.h"
#include "bdUtilNodes/nodes/BdDbl3AverageNode.h"
#include "bdUtilNodes/nodes/BdDbl3ClampNode.h"
#include "bdUtilNodes/nodes/BdDbl3DivideNode.h"
#include "bdUtilNodes/nodes/BdDbl3DivideMultiNode.h"
#include "bdUtilNodes/nodes/BdDbl3LerpNode.h"
#include "bdUtilNodes/nodes/BdDbl3MapRangeNode.h"
#include "bdUtilNodes/nodes/BdDbl3MaxNode.h"
#include "bdUtilNodes/nodes/BdDbl3MaxMultiNode.h"
#include "bdUtilNodes/nodes/BdDbl3MinNode.h"
#include "bdUtilNodes/nodes/BdDbl3MinMultiNode.h"
#include "bdUtilNodes/nodes/BdDbl3NegateNode.h"
#include "bdUtilNodes/nodes/BdDblLerpNode.h"
#include "bdUtilNodes/nodes/BdDblMapRangeNode.h"
#include "bdUtilNodes/nodes/BdDblMaxNode.h"
#include "bdUtilNodes/nodes/BdDblMaxMultiNode.h"
#include "bdUtilNodes/nodes/BdDblMinNode.h"
#include "bdUtilNodes/nodes/BdDblMinMultiNode.h"
#include "bdUtilNodes/nodes/BdDbl3MultiplyNode.h"
#include "bdUtilNodes/nodes/BdDbl3MultiplyMultiNode.h"
#include "bdUtilNodes/nodes/BdDbl3PowerNode.h"
#include "bdUtilNodes/nodes/BdDbl3PowerMultiNode.h"
#include "bdUtilNodes/nodes/BdDbl3SubtractNode.h"
#include "bdUtilNodes/nodes/BdDbl3SubtractMultiNode.h"
#include "bdUtilNodes/nodes/BdDbl3WeightedAverageMultiNode.h"
#include "bdUtilNodes/nodes/BdDblAbsNode.h"
#include "bdUtilNodes/nodes/BdDblAddNode.h"
#include "bdUtilNodes/nodes/BdDblAddMultiNode.h"
#include "bdUtilNodes/nodes/BdDblAverageMultiNode.h"
#include "bdUtilNodes/nodes/BdDblAverageNode.h"
#include "bdUtilNodes/nodes/BdDblClampNode.h"
#include "bdUtilNodes/nodes/BdDblDivideNode.h"
#include "bdUtilNodes/nodes/BdDblDivideMultiNode.h"
#include "bdUtilNodes/nodes/BdDbl3ValueNode.h"
#include "bdUtilNodes/nodes/BdDblValueNode.h"
#include "bdUtilNodes/nodes/BdDblMultiplyNode.h"
#include "bdUtilNodes/nodes/BdDblMultiplyMultiNode.h"
#include "bdUtilNodes/nodes/BdDblNegateNode.h"
#include "bdUtilNodes/nodes/BdDblPowerNode.h"
#include "bdUtilNodes/nodes/BdDblPowerMultiNode.h"
#include "bdUtilNodes/nodes/BdDblSubtractNode.h"
#include "bdUtilNodes/nodes/BdDblSubtractMultiNode.h"
#include "bdUtilNodes/nodes/BdDblWeightedAverageMultiNode.h"
#include "bdUtilNodes/nodes/BdDbl3WeightedSumMultiNode.h"
#include "bdUtilNodes/nodes/BdDblWeightedSumMultiNode.h"

#include "bdUtilNodes/nodes/BdDblLValueNode.h"
#include "bdUtilNodes/nodes/BdDblL3ValueNode.h"
#include "bdUtilNodes/nodes/BdDblLAddNode.h"
#include "bdUtilNodes/nodes/BdDblLAddMultiNode.h"
#include "bdUtilNodes/nodes/BdDblL3AddNode.h"
#include "bdUtilNodes/nodes/BdDblL3AddMultiNode.h"
#include "bdUtilNodes/nodes/BdDblLSubtractNode.h"
#include "bdUtilNodes/nodes/BdDblLSubtractMultiNode.h"
#include "bdUtilNodes/nodes/BdDblL3SubtractNode.h"
#include "bdUtilNodes/nodes/BdDblL3SubtractMultiNode.h"
#include "bdUtilNodes/nodes/BdDblLAverageNode.h"
#include "bdUtilNodes/nodes/BdDblLAverageMultiNode.h"
#include "bdUtilNodes/nodes/BdDblL3AverageNode.h"
#include "bdUtilNodes/nodes/BdDblL3AverageMultiNode.h"
#include "bdUtilNodes/nodes/BdDblLMinNode.h"
#include "bdUtilNodes/nodes/BdDblLMinMultiNode.h"
#include "bdUtilNodes/nodes/BdDblL3MinNode.h"
#include "bdUtilNodes/nodes/BdDblL3MinMultiNode.h"
#include "bdUtilNodes/nodes/BdDblLMaxNode.h"
#include "bdUtilNodes/nodes/BdDblLMaxMultiNode.h"
#include "bdUtilNodes/nodes/BdDblL3MaxNode.h"
#include "bdUtilNodes/nodes/BdDblL3MaxMultiNode.h"
#include "bdUtilNodes/nodes/BdDblLClampNode.h"
#include "bdUtilNodes/nodes/BdDblL3ClampNode.h"
#include "bdUtilNodes/nodes/BdDblLAbsNode.h"
#include "bdUtilNodes/nodes/BdDblL3AbsNode.h"
#include "bdUtilNodes/nodes/BdDblLNegateNode.h"
#include "bdUtilNodes/nodes/BdDblL3NegateNode.h"
#include "bdUtilNodes/nodes/BdDblLLerpNode.h"
#include "bdUtilNodes/nodes/BdDblL3LerpNode.h"
#include "bdUtilNodes/nodes/BdDblLMapRangeNode.h"
#include "bdUtilNodes/nodes/BdDblL3MapRangeNode.h"
#include "bdUtilNodes/nodes/BdDblLWeightedSumMultiNode.h"
#include "bdUtilNodes/nodes/BdDblL3WeightedSumMultiNode.h"
#include "bdUtilNodes/nodes/BdDblLWeightedAverageMultiNode.h"
#include "bdUtilNodes/nodes/BdDblL3WeightedAverageMultiNode.h"
#include "bdUtilNodes/nodes/BdDblLMultiplyNode.h"
#include "bdUtilNodes/nodes/BdDblLMultiplyMultiNode.h"
#include "bdUtilNodes/nodes/BdDblL3MultiplyNode.h"
#include "bdUtilNodes/nodes/BdDblL3MultiplyMultiNode.h"
#include "bdUtilNodes/nodes/BdDblLDivideNode.h"
#include "bdUtilNodes/nodes/BdDblLDivideMultiNode.h"
#include "bdUtilNodes/nodes/BdDblL3DivideNode.h"
#include "bdUtilNodes/nodes/BdDblL3DivideMultiNode.h"
#include "bdUtilNodes/nodes/BdDblRatioDblLNode.h"
#include "bdUtilNodes/nodes/BdDbl3RatioDblL3Node.h"
#include "bdUtilNodes/nodes/BdDblLRightTriangleNode.h"
#include "bdUtilNodes/nodes/BdDblAValueNode.h"
#include "bdUtilNodes/nodes/BdDblAAddNode.h"
#include "bdUtilNodes/nodes/BdDblAAddMultiNode.h"
#include "bdUtilNodes/nodes/BdDblAAverageNode.h"
#include "bdUtilNodes/nodes/BdDblAAverageMultiNode.h"
#include "bdUtilNodes/nodes/BdDblASubtractNode.h"
#include "bdUtilNodes/nodes/BdDblASubtractMultiNode.h"
#include "bdUtilNodes/nodes/BdDblANegateNode.h"
#include "bdUtilNodes/nodes/BdDblAAbsNode.h"
#include "bdUtilNodes/nodes/BdDblAMultiplyNode.h"
#include "bdUtilNodes/nodes/BdDblAMultiplyMultiNode.h"
#include "bdUtilNodes/nodes/BdDblADivideNode.h"
#include "bdUtilNodes/nodes/BdDblADivideMultiNode.h"
#include "bdUtilNodes/nodes/BdDblAClampNode.h"
#include "bdUtilNodes/nodes/BdDblAMapRangeNode.h"
#include "bdUtilNodes/nodes/BdDblALerpNode.h"
#include "bdUtilNodes/nodes/BdDblALerpShortestNode.h"
#include "bdUtilNodes/nodes/BdDblAMinNode.h"
#include "bdUtilNodes/nodes/BdDblAMinMultiNode.h"
#include "bdUtilNodes/nodes/BdDblAMaxNode.h"
#include "bdUtilNodes/nodes/BdDblAMaxMultiNode.h"
#include "bdUtilNodes/nodes/BdDblAShortestDeltaNode.h"
#include "bdUtilNodes/nodes/BdDblAWeightedAverageMultiNode.h"
#include "bdUtilNodes/nodes/BdDblAWeightedSumMultiNode.h"
#include "bdUtilNodes/nodes/BdDblAWrapNode.h"
#include "bdUtilNodes/nodes/BdDblRatioDblANode.h"
#include "bdUtilNodes/nodes/BdEulerComposeBendTwistNode.h"
#include "bdUtilNodes/nodes/BdEulerDecomposeBendTwistNode.h"
#include "bdUtilNodes/nodes/BdEulerDecomposeTwistNode.h"
#include "bdUtilNodes/nodes/BdEulerLimitBendTwistNode.h"
#include "bdUtilNodes/nodes/BdEulerValueNode.h"
#include "bdUtilNodes/nodes/BdQuatChangeBasisNode.h"
#include "bdUtilNodes/nodes/BdQuatComposeBendTwistNode.h"
#include "bdUtilNodes/nodes/BdQuatDecomposeBendTwistNode.h"
#include "bdUtilNodes/nodes/BdQuatDecomposeTwistNode.h"
#include "bdUtilNodes/nodes/BdQuatLimitBendTwistNode.h"
#include "bdUtilNodes/nodes/BdQuatMultiplyMultiNode.h"
#include "bdUtilNodes/nodes/BdQuatValueNode.h"
#include "bdUtilNodes/nodes/BdRbfBendTwistFalloffWeightNode.h"
#include "bdUtilNodes/nodes/BdRbfMultiBendTwistFalloffWeightNode.h"
#include "bdUtilNodes/nodes/BdRbfMultiOrientationFalloffWeightNode.h"
#include "bdUtilNodes/nodes/BdRbfMultiOrientationWeightNode.h"
#include "bdUtilNodes/nodes/BdRbfMultiPositionFalloffWeightNode.h"
#include "bdUtilNodes/nodes/BdRbfMultiPositionWeightNode.h"
#include "bdUtilNodes/nodes/BdRbfPoseBlendNode.h"
#include "bdUtilNodes/nodes/BdRbfOrientationFalloffWeightNode.h"
#include "bdUtilNodes/nodes/BdRbfOrientationWeightNode.h"
#include "bdUtilNodes/nodes/BdRbfPositionFalloffWeightNode.h"
#include "bdUtilNodes/nodes/BdRbfPositionWeightNode.h"

#define BD_STRINGIFY_IMPL(value) #value
#define BD_STRINGIFY(value) BD_STRINGIFY_IMPL(value)

namespace {

constexpr char kMayaApiVersion[] = BD_STRINGIFY(MAYA_API_VERSION);

struct NodeRegistration {
    const MString& typeName;
    const MTypeId& typeId;
    MCreatorFunction creator;
    MInitializeFunction initialize;
    MPxNode::Type type = MPxNode::kDependNode;
    const MString* classification = nullptr;
};

struct DrawOverrideRegistration {
    const MString& classification;
    const MString& registrantId;
    MHWRender::MDrawRegistry::GeometryOverrideCreator geometryCreator = nullptr;
    MHWRender::MDrawRegistry::SubSceneOverrideCreator subSceneCreator = nullptr;

    MStatus registerCreator() const {
        if (subSceneCreator) {
            return MHWRender::MDrawRegistry::registerSubSceneOverrideCreator(
                classification, registrantId, subSceneCreator
            );
        }
        return MHWRender::MDrawRegistry::registerGeometryOverrideCreator(
            classification, registrantId, geometryCreator
        );
    }

    MStatus deregisterCreator() const {
        if (subSceneCreator) {
            return MHWRender::MDrawRegistry::deregisterSubSceneOverrideCreator(
                classification, registrantId
            );
        }
        return MHWRender::MDrawRegistry::deregisterGeometryOverrideCreator(
            classification, registrantId
        );
    }
};

namespace filled = bdUtilNodes::filledCube;
namespace unified = bdUtilNodes::unifiedCube;
namespace square = bdUtilNodes::squareShape;
namespace arc = bdUtilNodes::arcShape;
namespace arrowPlanar = bdUtilNodes::arrowPlanarShape;
namespace squareArrowPlanar = bdUtilNodes::squareArrowPlanarShape;
namespace diamondArrowPlanar = bdUtilNodes::diamondArrowPlanarShape;
namespace circleArrowPlanar = bdUtilNodes::circleArrowPlanarShape;
namespace squareArrowAxial = bdUtilNodes::squareArrowAxialShape;
namespace diamondArrowAxial = bdUtilNodes::diamondArrowAxialShape;
namespace circleArrowAxial = bdUtilNodes::circleArrowAxialShape;
namespace arrowSpatial = bdUtilNodes::arrowSpatialShape;
namespace squareArrowSpatial = bdUtilNodes::squareArrowSpatialShape;
namespace diamondArrowSpatial = bdUtilNodes::diamondArrowSpatialShape;
namespace circleArrowSpatial = bdUtilNodes::circleArrowSpatialShape;
namespace capsule = bdUtilNodes::capsuleShape;
namespace circle = bdUtilNodes::circleShape;
namespace crossArcAxial = bdUtilNodes::crossArcAxialShape;
namespace crossArcRadial = bdUtilNodes::crossArcRadialShape;
namespace cylinder = bdUtilNodes::cylinderShape;
namespace diamond = bdUtilNodes::diamondShape;
namespace gear = bdUtilNodes::gearShape;
namespace octahedron = bdUtilNodes::octahedronShape;
namespace sphere = bdUtilNodes::sphereShape;
namespace triangle = bdUtilNodes::triangleShape;
namespace line = bdUtilNodes::lineShape;
namespace colorCube = bdUtilNodes::colorCube;

const std::array<DrawOverrideRegistration, 67>& drawOverrides() {
    static const std::array<DrawOverrideRegistration, 67> overrides = {{
        {
            BdControllerShapeNode::drawClassification,
            BdControllerShapeNode::drawRegistrantId,
            nullptr,
            BdControllerShapeNode::createSubSceneOverride,
        },
        {
            BdCtrlShpFocusBoundingBoxNode::drawClassification,
            BdCtrlShpFocusBoundingBoxNode::drawRegistrantId,
            BdCtrlShpFocusBoundingBoxNode::createGeometryOverride,
        },
        {
            bdUtilNodes::deformableFocus::drawClassification,
            bdUtilNodes::deformableFocus::drawRegistrantId,
            nullptr,
            bdUtilNodes::deformableFocus::createSubSceneOverride,
        },
        {unified::fixedClassification, unified::registrant, BdShpLCubeNode::createGeometryOverride},
        {unified::deformableClassification, unified::registrant, nullptr,
            BdShpLDeformableCubeNode::createSubSceneOverride},
        {square::fixed.classification, square::registrant, square::createFixedGeometryOverride},
        {square::deformable.classification, square::registrant, nullptr, square::createDeformableSubSceneOverride},
        {circle::fixed.classification, circle::registrant, circle::createFixedGeometryOverride},
        {circle::deformable.classification, circle::registrant, nullptr, circle::createDeformableSubSceneOverride},
        {sphere::fixed.classification, sphere::registrant, sphere::createFixedGeometryOverride},
        {sphere::deformable.classification, sphere::registrant, nullptr, sphere::createDeformableSubSceneOverride},
        {diamond::fixed.classification, diamond::registrant, diamond::createFixedGeometryOverride},
        {diamond::deformable.classification, diamond::registrant, nullptr, diamond::createDeformableSubSceneOverride},
        {triangle::fixed.classification, triangle::registrant, triangle::createFixedGeometryOverride},
        {triangle::deformable.classification, triangle::registrant, nullptr, triangle::createDeformableSubSceneOverride},
        {octahedron::fixed.classification, octahedron::registrant, octahedron::createFixedGeometryOverride},
        {octahedron::deformable.classification, octahedron::registrant, nullptr,
            octahedron::createDeformableSubSceneOverride},
        {cylinder::fixed.classification, cylinder::registrant, cylinder::createFixedGeometryOverride},
        {cylinder::deformable.classification, cylinder::registrant, nullptr,
            cylinder::createDeformableSubSceneOverride},
        {capsule::fixed.classification, capsule::registrant, capsule::createFixedGeometryOverride},
        {capsule::deformable.classification, capsule::registrant, nullptr,
            capsule::createDeformableSubSceneOverride},
        {crossArcRadial::fixed.classification, crossArcRadial::registrant, crossArcRadial::createFixedGeometryOverride},
        {crossArcRadial::deformable.classification, crossArcRadial::registrant, nullptr,
            crossArcRadial::createDeformableSubSceneOverride},
        {crossArcAxial::fixed.classification, crossArcAxial::registrant, crossArcAxial::createFixedGeometryOverride},
        {crossArcAxial::deformable.classification, crossArcAxial::registrant, nullptr,
            crossArcAxial::createDeformableSubSceneOverride},
        {arrowPlanar::fixed.classification, arrowPlanar::registrant, arrowPlanar::createFixedGeometryOverride},
        {arrowPlanar::deformable.classification, arrowPlanar::registrant, nullptr,
            arrowPlanar::createDeformableSubSceneOverride},
        {squareArrowPlanar::fixed.classification, squareArrowPlanar::registrant,
            squareArrowPlanar::createFixedGeometryOverride},
        {squareArrowPlanar::deformable.classification, squareArrowPlanar::registrant, nullptr,
            squareArrowPlanar::createDeformableSubSceneOverride},
        {diamondArrowPlanar::fixed.classification, diamondArrowPlanar::registrant,
            diamondArrowPlanar::createFixedGeometryOverride},
        {diamondArrowPlanar::deformable.classification, diamondArrowPlanar::registrant, nullptr,
            diamondArrowPlanar::createDeformableSubSceneOverride},
        {circleArrowPlanar::fixed.classification, circleArrowPlanar::registrant,
            circleArrowPlanar::createFixedGeometryOverride},
        {circleArrowPlanar::deformable.classification, circleArrowPlanar::registrant, nullptr,
            circleArrowPlanar::createDeformableSubSceneOverride},
        {squareArrowAxial::fixed.classification, squareArrowAxial::registrant,
            squareArrowAxial::createFixedGeometryOverride},
        {squareArrowAxial::deformable.classification, squareArrowAxial::registrant, nullptr,
            squareArrowAxial::createDeformableSubSceneOverride},
        {diamondArrowAxial::fixed.classification, diamondArrowAxial::registrant,
            diamondArrowAxial::createFixedGeometryOverride},
        {diamondArrowAxial::deformable.classification, diamondArrowAxial::registrant, nullptr,
            diamondArrowAxial::createDeformableSubSceneOverride},
        {circleArrowAxial::fixed.classification, circleArrowAxial::registrant,
            circleArrowAxial::createFixedGeometryOverride},
        {circleArrowAxial::deformable.classification, circleArrowAxial::registrant, nullptr,
            circleArrowAxial::createDeformableSubSceneOverride},
        {arrowSpatial::fixed.classification, arrowSpatial::registrant,
            arrowSpatial::createFixedGeometryOverride},
        {arrowSpatial::deformable.classification, arrowSpatial::registrant, nullptr,
            arrowSpatial::createDeformableSubSceneOverride},
        {squareArrowSpatial::fixed.classification, squareArrowSpatial::registrant,
            squareArrowSpatial::createFixedGeometryOverride},
        {squareArrowSpatial::deformable.classification, squareArrowSpatial::registrant, nullptr,
            squareArrowSpatial::createDeformableSubSceneOverride},
        {diamondArrowSpatial::fixed.classification, diamondArrowSpatial::registrant,
            diamondArrowSpatial::createFixedGeometryOverride},
        {diamondArrowSpatial::deformable.classification, diamondArrowSpatial::registrant, nullptr,
            diamondArrowSpatial::createDeformableSubSceneOverride},
        {circleArrowSpatial::fixed.classification, circleArrowSpatial::registrant,
            circleArrowSpatial::createFixedGeometryOverride},
        {circleArrowSpatial::deformable.classification, circleArrowSpatial::registrant, nullptr,
            circleArrowSpatial::createDeformableSubSceneOverride},
        {gear::fixed.classification, gear::registrant, gear::createFixedGeometryOverride},
        {gear::deformable.classification, gear::registrant, nullptr, gear::createDeformableSubSceneOverride},
        {line::fixed.classification, line::registrant, line::createFixedGeometryOverride},
        {line::deformable.classification, line::registrant, nullptr, line::createDeformableSubSceneOverride},
        {colorCube::fixed.classification, colorCube::registrant, colorCube::createFixedGeometryOverride},
        {colorCube::deformable.classification, colorCube::registrant, nullptr, colorCube::createDeformableSubSceneOverride},
        {colorCube::fixedCorner.classification, colorCube::registrant, colorCube::createFixedCornerGeometryOverride},
        {colorCube::deformableCorner.classification, colorCube::registrant, nullptr,
            colorCube::createDeformableCornerSubSceneOverride},
        {colorCube::fixedCrossLine3Axis.classification, colorCube::registrant,
            colorCube::createFixedCrossLine3AxisGeometryOverride},
        {colorCube::deformableCrossLine3Axis.classification, colorCube::registrant, nullptr,
            colorCube::createDeformableCrossLine3AxisSubSceneOverride},
        {colorCube::fixedSphere.classification, colorCube::registrant, colorCube::createFixedSphereGeometryOverride},
        {colorCube::deformableSphere.classification, colorCube::registrant, nullptr,
            colorCube::createDeformableSphereSubSceneOverride},
        {arc::fixedRadial.classification, arc::registrant, arc::createGeometryOverride},
        {arc::deformableRadial.classification, arc::registrant, nullptr, arc::createRadialSubSceneOverride},
        {arc::fixedAxial.classification, arc::registrant, arc::createGeometryOverride},
        {arc::deformableAxial.classification, arc::registrant, nullptr, arc::createAxialSubSceneOverride},
        {line::fixedCrossLine.classification, line::registrant, line::createCrossLineGeometryOverride},
        {line::deformableCrossLine.classification, line::registrant, nullptr, line::createDeformableCrossLineSubSceneOverride},
        {line::fixedCrossLine3Axis.classification, line::registrant, line::createCrossLine3AxisGeometryOverride},
        {line::deformableCrossLine3Axis.classification, line::registrant, nullptr,
            line::createDeformableCrossLine3AxisSubSceneOverride},
    }};
    return overrides;
}

const std::array<NodeRegistration, 224>& nodeRegistrations() {
    static const std::array<NodeRegistration, 224> registrations = {{
        {
            unified::fixedName, unified::fixedId, unified::createFixed, unified::initializeFixed,
            MPxNode::kLocatorNode, &unified::fixedClassification,
        },
        {
            unified::deformableName, unified::deformableId, unified::createDeformable,
            unified::initializeDeformable, MPxNode::kLocatorNode, &unified::deformableClassification,
        },
        {
            square::fixed.name, square::fixed.id, square::createFixedNode, square::initializeFixedNode,
            MPxNode::kLocatorNode, &square::fixed.classification,
        },
        {
            square::deformable.name, square::deformable.id, square::createDeformableNode,
            square::initializeDeformableNode, MPxNode::kLocatorNode, &square::deformable.classification,
        },
        {
            circle::fixed.name, circle::fixed.id, circle::createFixedNode, circle::initializeFixedNode,
            MPxNode::kLocatorNode, &circle::fixed.classification,
        },
        {
            circle::deformable.name, circle::deformable.id, circle::createDeformableNode,
            circle::initializeDeformableNode, MPxNode::kLocatorNode, &circle::deformable.classification,
        },
        {
            sphere::fixed.name, sphere::fixed.id, sphere::createFixedNode, sphere::initializeFixedNode,
            MPxNode::kLocatorNode, &sphere::fixed.classification,
        },
        {
            sphere::deformable.name, sphere::deformable.id, sphere::createDeformableNode,
            sphere::initializeDeformableNode, MPxNode::kLocatorNode, &sphere::deformable.classification,
        },
        {
            diamond::fixed.name, diamond::fixed.id, diamond::createFixedNode, diamond::initializeFixedNode,
            MPxNode::kLocatorNode, &diamond::fixed.classification,
        },
        {
            diamond::deformable.name, diamond::deformable.id, diamond::createDeformableNode,
            diamond::initializeDeformableNode, MPxNode::kLocatorNode, &diamond::deformable.classification,
        },
        {
            triangle::fixed.name, triangle::fixed.id, triangle::createFixedNode, triangle::initializeFixedNode,
            MPxNode::kLocatorNode, &triangle::fixed.classification,
        },
        {
            triangle::deformable.name, triangle::deformable.id, triangle::createDeformableNode,
            triangle::initializeDeformableNode, MPxNode::kLocatorNode, &triangle::deformable.classification,
        },
        {
            octahedron::fixed.name, octahedron::fixed.id, octahedron::createFixedNode, octahedron::initializeFixedNode,
            MPxNode::kLocatorNode, &octahedron::fixed.classification,
        },
        {
            octahedron::deformable.name, octahedron::deformable.id, octahedron::createDeformableNode,
            octahedron::initializeDeformableNode, MPxNode::kLocatorNode, &octahedron::deformable.classification,
        },
        {
            cylinder::fixed.name, cylinder::fixed.id, cylinder::createFixedNode, cylinder::initializeFixedNode,
            MPxNode::kLocatorNode, &cylinder::fixed.classification,
        },
        {
            cylinder::deformable.name, cylinder::deformable.id, cylinder::createDeformableNode,
            cylinder::initializeDeformableNode, MPxNode::kLocatorNode, &cylinder::deformable.classification,
        },
        {
            capsule::fixed.name, capsule::fixed.id, capsule::createFixedNode, capsule::initializeFixedNode,
            MPxNode::kLocatorNode, &capsule::fixed.classification,
        },
        {
            capsule::deformable.name, capsule::deformable.id, capsule::createDeformableNode,
            capsule::initializeDeformableNode, MPxNode::kLocatorNode, &capsule::deformable.classification,
        },
        {
            crossArcRadial::fixed.name, crossArcRadial::fixed.id, crossArcRadial::createFixedNode,
            crossArcRadial::initializeFixedNode, MPxNode::kLocatorNode, &crossArcRadial::fixed.classification,
        },
        {
            crossArcRadial::deformable.name, crossArcRadial::deformable.id, crossArcRadial::createDeformableNode,
            crossArcRadial::initializeDeformableNode, MPxNode::kLocatorNode, &crossArcRadial::deformable.classification,
        },
        {
            crossArcAxial::fixed.name, crossArcAxial::fixed.id, crossArcAxial::createFixedNode,
            crossArcAxial::initializeFixedNode, MPxNode::kLocatorNode, &crossArcAxial::fixed.classification,
        },
        {
            crossArcAxial::deformable.name, crossArcAxial::deformable.id, crossArcAxial::createDeformableNode,
            crossArcAxial::initializeDeformableNode, MPxNode::kLocatorNode, &crossArcAxial::deformable.classification,
        },
        {
            arrowPlanar::fixed.name, arrowPlanar::fixed.id, arrowPlanar::createFixedNode,
            arrowPlanar::initializeFixedNode, MPxNode::kLocatorNode, &arrowPlanar::fixed.classification,
        },
        {
            arrowPlanar::deformable.name, arrowPlanar::deformable.id, arrowPlanar::createDeformableNode,
            arrowPlanar::initializeDeformableNode, MPxNode::kLocatorNode, &arrowPlanar::deformable.classification,
        },
        {
            squareArrowPlanar::fixed.name, squareArrowPlanar::fixed.id, squareArrowPlanar::createFixedNode,
            squareArrowPlanar::initializeFixedNode, MPxNode::kLocatorNode, &squareArrowPlanar::fixed.classification,
        },
        {
            squareArrowPlanar::deformable.name, squareArrowPlanar::deformable.id,
            squareArrowPlanar::createDeformableNode, squareArrowPlanar::initializeDeformableNode,
            MPxNode::kLocatorNode, &squareArrowPlanar::deformable.classification,
        },
        {
            diamondArrowPlanar::fixed.name, diamondArrowPlanar::fixed.id, diamondArrowPlanar::createFixedNode,
            diamondArrowPlanar::initializeFixedNode, MPxNode::kLocatorNode, &diamondArrowPlanar::fixed.classification,
        },
        {
            diamondArrowPlanar::deformable.name, diamondArrowPlanar::deformable.id,
            diamondArrowPlanar::createDeformableNode, diamondArrowPlanar::initializeDeformableNode,
            MPxNode::kLocatorNode, &diamondArrowPlanar::deformable.classification,
        },
        {
            circleArrowPlanar::fixed.name, circleArrowPlanar::fixed.id, circleArrowPlanar::createFixedNode,
            circleArrowPlanar::initializeFixedNode, MPxNode::kLocatorNode, &circleArrowPlanar::fixed.classification,
        },
        {
            circleArrowPlanar::deformable.name, circleArrowPlanar::deformable.id,
            circleArrowPlanar::createDeformableNode, circleArrowPlanar::initializeDeformableNode,
            MPxNode::kLocatorNode, &circleArrowPlanar::deformable.classification,
        },
        {
            squareArrowAxial::fixed.name, squareArrowAxial::fixed.id, squareArrowAxial::createFixedNode,
            squareArrowAxial::initializeFixedNode, MPxNode::kLocatorNode, &squareArrowAxial::fixed.classification,
        },
        {
            squareArrowAxial::deformable.name, squareArrowAxial::deformable.id,
            squareArrowAxial::createDeformableNode, squareArrowAxial::initializeDeformableNode,
            MPxNode::kLocatorNode, &squareArrowAxial::deformable.classification,
        },
        {
            diamondArrowAxial::fixed.name, diamondArrowAxial::fixed.id, diamondArrowAxial::createFixedNode,
            diamondArrowAxial::initializeFixedNode, MPxNode::kLocatorNode, &diamondArrowAxial::fixed.classification,
        },
        {
            diamondArrowAxial::deformable.name, diamondArrowAxial::deformable.id,
            diamondArrowAxial::createDeformableNode, diamondArrowAxial::initializeDeformableNode,
            MPxNode::kLocatorNode, &diamondArrowAxial::deformable.classification,
        },
        {
            circleArrowAxial::fixed.name, circleArrowAxial::fixed.id, circleArrowAxial::createFixedNode,
            circleArrowAxial::initializeFixedNode, MPxNode::kLocatorNode, &circleArrowAxial::fixed.classification,
        },
        {
            circleArrowAxial::deformable.name, circleArrowAxial::deformable.id,
            circleArrowAxial::createDeformableNode, circleArrowAxial::initializeDeformableNode,
            MPxNode::kLocatorNode, &circleArrowAxial::deformable.classification,
        },
        {
            arrowSpatial::fixed.name, arrowSpatial::fixed.id, arrowSpatial::createFixedNode,
            arrowSpatial::initializeFixedNode, MPxNode::kLocatorNode, &arrowSpatial::fixed.classification,
        },
        {
            arrowSpatial::deformable.name, arrowSpatial::deformable.id, arrowSpatial::createDeformableNode,
            arrowSpatial::initializeDeformableNode, MPxNode::kLocatorNode, &arrowSpatial::deformable.classification,
        },
        {
            squareArrowSpatial::fixed.name, squareArrowSpatial::fixed.id, squareArrowSpatial::createFixedNode,
            squareArrowSpatial::initializeFixedNode, MPxNode::kLocatorNode, &squareArrowSpatial::fixed.classification,
        },
        {
            squareArrowSpatial::deformable.name, squareArrowSpatial::deformable.id,
            squareArrowSpatial::createDeformableNode, squareArrowSpatial::initializeDeformableNode,
            MPxNode::kLocatorNode, &squareArrowSpatial::deformable.classification,
        },
        {
            diamondArrowSpatial::fixed.name, diamondArrowSpatial::fixed.id, diamondArrowSpatial::createFixedNode,
            diamondArrowSpatial::initializeFixedNode, MPxNode::kLocatorNode, &diamondArrowSpatial::fixed.classification,
        },
        {
            diamondArrowSpatial::deformable.name, diamondArrowSpatial::deformable.id,
            diamondArrowSpatial::createDeformableNode, diamondArrowSpatial::initializeDeformableNode,
            MPxNode::kLocatorNode, &diamondArrowSpatial::deformable.classification,
        },
        {
            circleArrowSpatial::fixed.name, circleArrowSpatial::fixed.id, circleArrowSpatial::createFixedNode,
            circleArrowSpatial::initializeFixedNode, MPxNode::kLocatorNode, &circleArrowSpatial::fixed.classification,
        },
        {
            circleArrowSpatial::deformable.name, circleArrowSpatial::deformable.id,
            circleArrowSpatial::createDeformableNode, circleArrowSpatial::initializeDeformableNode,
            MPxNode::kLocatorNode, &circleArrowSpatial::deformable.classification,
        },
        {
            gear::fixed.name, gear::fixed.id, gear::createFixedNode, gear::initializeFixedNode,
            MPxNode::kLocatorNode, &gear::fixed.classification,
        },
        {
            gear::deformable.name, gear::deformable.id, gear::createDeformableNode, gear::initializeDeformableNode,
            MPxNode::kLocatorNode, &gear::deformable.classification,
        },
        {
            line::fixed.name, line::fixed.id, line::createFixedNode, line::initializeFixedNode,
            MPxNode::kLocatorNode, &line::fixed.classification,
        },
        {
            line::deformable.name, line::deformable.id, line::createDeformableNode,
            line::initializeDeformableNode, MPxNode::kLocatorNode, &line::deformable.classification,
        },
        {
            colorCube::fixed.name, colorCube::fixed.id, colorCube::createFixedNode, colorCube::initializeFixedNode,
            MPxNode::kLocatorNode, &colorCube::fixed.classification,
        },
        {
            colorCube::deformable.name, colorCube::deformable.id, colorCube::createDeformableNode,
            colorCube::initializeDeformableNode, MPxNode::kLocatorNode, &colorCube::deformable.classification,
        },
        {
            colorCube::fixedCorner.name, colorCube::fixedCorner.id, colorCube::createFixedCornerNode,
            colorCube::initializeFixedCornerNode, MPxNode::kLocatorNode, &colorCube::fixedCorner.classification,
        },
        {
            colorCube::deformableCorner.name, colorCube::deformableCorner.id, colorCube::createDeformableCornerNode,
            colorCube::initializeDeformableCornerNode, MPxNode::kLocatorNode, &colorCube::deformableCorner.classification,
        },
        {
            colorCube::fixedCrossLine3Axis.name, colorCube::fixedCrossLine3Axis.id,
            colorCube::createFixedCrossLine3AxisNode, colorCube::initializeFixedCrossLine3AxisNode,
            MPxNode::kLocatorNode, &colorCube::fixedCrossLine3Axis.classification,
        },
        {
            colorCube::deformableCrossLine3Axis.name, colorCube::deformableCrossLine3Axis.id,
            colorCube::createDeformableCrossLine3AxisNode, colorCube::initializeDeformableCrossLine3AxisNode,
            MPxNode::kLocatorNode, &colorCube::deformableCrossLine3Axis.classification,
        },
        {
            colorCube::fixedSphere.name, colorCube::fixedSphere.id, colorCube::createFixedSphereNode,
            colorCube::initializeFixedSphereNode, MPxNode::kLocatorNode, &colorCube::fixedSphere.classification,
        },
        {
            colorCube::deformableSphere.name, colorCube::deformableSphere.id, colorCube::createDeformableSphereNode,
            colorCube::initializeDeformableSphereNode, MPxNode::kLocatorNode, &colorCube::deformableSphere.classification,
        },
        {
            arc::fixedRadial.name, arc::fixedRadial.id, arc::createFixedRadialNode, arc::initializeFixedRadialNode,
            MPxNode::kLocatorNode, &arc::fixedRadial.classification,
        },
        {
            arc::deformableRadial.name, arc::deformableRadial.id, arc::createDeformableRadialNode,
            arc::initializeDeformableRadialNode, MPxNode::kLocatorNode, &arc::deformableRadial.classification,
        },
        {
            arc::fixedAxial.name, arc::fixedAxial.id, arc::createFixedAxialNode, arc::initializeFixedAxialNode,
            MPxNode::kLocatorNode, &arc::fixedAxial.classification,
        },
        {
            arc::deformableAxial.name, arc::deformableAxial.id, arc::createDeformableAxialNode,
            arc::initializeDeformableAxialNode, MPxNode::kLocatorNode, &arc::deformableAxial.classification,
        },
        {
            line::fixedCrossLine.name, line::fixedCrossLine.id, line::createFixedCrossLineNode,
            line::initializeFixedCrossLineNode, MPxNode::kLocatorNode, &line::fixedCrossLine.classification,
        },
        {
            line::deformableCrossLine.name, line::deformableCrossLine.id, line::createDeformableCrossLineNode,
            line::initializeDeformableCrossLineNode, MPxNode::kLocatorNode, &line::deformableCrossLine.classification,
        },
        {
            line::fixedCrossLine3Axis.name, line::fixedCrossLine3Axis.id, line::createFixedCrossLine3AxisNode,
            line::initializeFixedCrossLine3AxisNode, MPxNode::kLocatorNode, &line::fixedCrossLine3Axis.classification,
        },
        {
            line::deformableCrossLine3Axis.name, line::deformableCrossLine3Axis.id, line::createDeformableCrossLine3AxisNode,
            line::initializeDeformableCrossLine3AxisNode, MPxNode::kLocatorNode, &line::deformableCrossLine3Axis.classification,
        },
        {
            BdCtrlShpFocusBoundingBoxNode::typeName,
            BdCtrlShpFocusBoundingBoxNode::typeId,
            BdCtrlShpFocusBoundingBoxNode::creator,
            BdCtrlShpFocusBoundingBoxNode::initialize,
            MPxNode::kLocatorNode,
            &BdCtrlShpFocusBoundingBoxNode::drawClassification,
        },
        {
            bdUtilNodes::deformableFocus::typeName,
            bdUtilNodes::deformableFocus::typeId,
            bdUtilNodes::deformableFocus::creator,
            bdUtilNodes::deformableFocus::initialize,
            MPxNode::kLocatorNode,
            &bdUtilNodes::deformableFocus::drawClassification,
        },
        {
            BdControllerShapeNode::typeName,
            BdControllerShapeNode::typeId,
            BdControllerShapeNode::creator,
            BdControllerShapeNode::initialize,
            MPxNode::kLocatorNode,
            &BdControllerShapeNode::drawClassification,
        },
        {
            BdDeleteWithOwnerNode::typeName,
            BdDeleteWithOwnerNode::typeId,
            BdDeleteWithOwnerNode::creator,
            BdDeleteWithOwnerNode::initialize,
        },
        {
            BdDbl3MultiplyMultiNode::typeName,
            BdDbl3MultiplyMultiNode::typeId,
            BdDbl3MultiplyMultiNode::creator,
            BdDbl3MultiplyMultiNode::initialize,
        },
        {
            BdDbl3MultiplyNode::typeName,
            BdDbl3MultiplyNode::typeId,
            BdDbl3MultiplyNode::creator,
            BdDbl3MultiplyNode::initialize,
        },
        {
            BdDblMultiplyMultiNode::typeName,
            BdDblMultiplyMultiNode::typeId,
            BdDblMultiplyMultiNode::creator,
            BdDblMultiplyMultiNode::initialize,
        },
        {
            BdDblMultiplyNode::typeName,
            BdDblMultiplyNode::typeId,
            BdDblMultiplyNode::creator,
            BdDblMultiplyNode::initialize,
        },
        {
            BdDbl3AddMultiNode::typeName,
            BdDbl3AddMultiNode::typeId,
            BdDbl3AddMultiNode::creator,
            BdDbl3AddMultiNode::initialize,
        },
        {
            BdDbl3AddNode::typeName,
            BdDbl3AddNode::typeId,
            BdDbl3AddNode::creator,
            BdDbl3AddNode::initialize,
        },
        {
            BdDblAddMultiNode::typeName,
            BdDblAddMultiNode::typeId,
            BdDblAddMultiNode::creator,
            BdDblAddMultiNode::initialize,
        },
        {
            BdDblAddNode::typeName,
            BdDblAddNode::typeId,
            BdDblAddNode::creator,
            BdDblAddNode::initialize,
        },
        {
            BdDbl3SubtractMultiNode::typeName,
            BdDbl3SubtractMultiNode::typeId,
            BdDbl3SubtractMultiNode::creator,
            BdDbl3SubtractMultiNode::initialize,
        },
        {
            BdDbl3SubtractNode::typeName,
            BdDbl3SubtractNode::typeId,
            BdDbl3SubtractNode::creator,
            BdDbl3SubtractNode::initialize,
        },
        {
            BdDblSubtractMultiNode::typeName,
            BdDblSubtractMultiNode::typeId,
            BdDblSubtractMultiNode::creator,
            BdDblSubtractMultiNode::initialize,
        },
        {
            BdDblSubtractNode::typeName,
            BdDblSubtractNode::typeId,
            BdDblSubtractNode::creator,
            BdDblSubtractNode::initialize,
        },
        {
            BdDbl3DivideMultiNode::typeName,
            BdDbl3DivideMultiNode::typeId,
            BdDbl3DivideMultiNode::creator,
            BdDbl3DivideMultiNode::initialize,
        },
        {
            BdDbl3DivideNode::typeName,
            BdDbl3DivideNode::typeId,
            BdDbl3DivideNode::creator,
            BdDbl3DivideNode::initialize,
        },
        {
            BdDblDivideMultiNode::typeName,
            BdDblDivideMultiNode::typeId,
            BdDblDivideMultiNode::creator,
            BdDblDivideMultiNode::initialize,
        },
        {
            BdDblDivideNode::typeName,
            BdDblDivideNode::typeId,
            BdDblDivideNode::creator,
            BdDblDivideNode::initialize,
        },
        {
            BdDbl3PowerMultiNode::typeName,
            BdDbl3PowerMultiNode::typeId,
            BdDbl3PowerMultiNode::creator,
            BdDbl3PowerMultiNode::initialize,
        },
        {
            BdDbl3PowerNode::typeName,
            BdDbl3PowerNode::typeId,
            BdDbl3PowerNode::creator,
            BdDbl3PowerNode::initialize,
        },
        {
            BdDblPowerMultiNode::typeName,
            BdDblPowerMultiNode::typeId,
            BdDblPowerMultiNode::creator,
            BdDblPowerMultiNode::initialize,
        },
        {
            BdDblPowerNode::typeName,
            BdDblPowerNode::typeId,
            BdDblPowerNode::creator,
            BdDblPowerNode::initialize,
        },
        {
            BdDbl3LerpNode::typeName,
            BdDbl3LerpNode::typeId,
            BdDbl3LerpNode::creator,
            BdDbl3LerpNode::initialize,
        },
        {
            BdDblLerpNode::typeName,
            BdDblLerpNode::typeId,
            BdDblLerpNode::creator,
            BdDblLerpNode::initialize,
        },
        {
            BdDbl3WeightedSumMultiNode::typeName,
            BdDbl3WeightedSumMultiNode::typeId,
            BdDbl3WeightedSumMultiNode::creator,
            BdDbl3WeightedSumMultiNode::initialize,
        },
        {
            BdDblWeightedSumMultiNode::typeName,
            BdDblWeightedSumMultiNode::typeId,
            BdDblWeightedSumMultiNode::creator,
            BdDblWeightedSumMultiNode::initialize,
        },
        {
            BdDbl3MinMultiNode::typeName,
            BdDbl3MinMultiNode::typeId,
            BdDbl3MinMultiNode::creator,
            BdDbl3MinMultiNode::initialize,
        },
        {
            BdDbl3MinNode::typeName,
            BdDbl3MinNode::typeId,
            BdDbl3MinNode::creator,
            BdDbl3MinNode::initialize,
        },
        {
            BdDblMinMultiNode::typeName,
            BdDblMinMultiNode::typeId,
            BdDblMinMultiNode::creator,
            BdDblMinMultiNode::initialize,
        },
        {
            BdDblMinNode::typeName,
            BdDblMinNode::typeId,
            BdDblMinNode::creator,
            BdDblMinNode::initialize,
        },
        {
            BdDbl3MaxMultiNode::typeName,
            BdDbl3MaxMultiNode::typeId,
            BdDbl3MaxMultiNode::creator,
            BdDbl3MaxMultiNode::initialize,
        },
        {
            BdDbl3MaxNode::typeName,
            BdDbl3MaxNode::typeId,
            BdDbl3MaxNode::creator,
            BdDbl3MaxNode::initialize,
        },
        {
            BdDblMaxMultiNode::typeName,
            BdDblMaxMultiNode::typeId,
            BdDblMaxMultiNode::creator,
            BdDblMaxMultiNode::initialize,
        },
        {
            BdDblMaxNode::typeName,
            BdDblMaxNode::typeId,
            BdDblMaxNode::creator,
            BdDblMaxNode::initialize,
        },
        {
            BdDbl3ClampNode::typeName,
            BdDbl3ClampNode::typeId,
            BdDbl3ClampNode::creator,
            BdDbl3ClampNode::initialize,
        },
        {
            BdDblClampNode::typeName,
            BdDblClampNode::typeId,
            BdDblClampNode::creator,
            BdDblClampNode::initialize,
        },
        {
            BdDbl3MapRangeNode::typeName,
            BdDbl3MapRangeNode::typeId,
            BdDbl3MapRangeNode::creator,
            BdDbl3MapRangeNode::initialize,
        },
        {
            BdDblMapRangeNode::typeName,
            BdDblMapRangeNode::typeId,
            BdDblMapRangeNode::creator,
            BdDblMapRangeNode::initialize,
        },
        {
            BdDbl3AbsNode::typeName,
            BdDbl3AbsNode::typeId,
            BdDbl3AbsNode::creator,
            BdDbl3AbsNode::initialize,
        },
        {
            BdDblAbsNode::typeName,
            BdDblAbsNode::typeId,
            BdDblAbsNode::creator,
            BdDblAbsNode::initialize,
        },
        {
            BdDbl3NegateNode::typeName,
            BdDbl3NegateNode::typeId,
            BdDbl3NegateNode::creator,
            BdDbl3NegateNode::initialize,
        },
        {
            BdDblNegateNode::typeName,
            BdDblNegateNode::typeId,
            BdDblNegateNode::creator,
            BdDblNegateNode::initialize,
        },
        {
            BdAnyConditionDblNode::typeName,
            BdAnyConditionDblNode::typeId,
            BdAnyConditionDblNode::creator,
            BdAnyConditionDblNode::initialize,
        },
        {
            BdAnyConditionDblMultiNode::typeName,
            BdAnyConditionDblMultiNode::typeId,
            BdAnyConditionDblMultiNode::creator,
            BdAnyConditionDblMultiNode::initialize,
        },
        {
            BdDbl3AverageMultiNode::typeName,
            BdDbl3AverageMultiNode::typeId,
            BdDbl3AverageMultiNode::creator,
            BdDbl3AverageMultiNode::initialize,
        },
        {
            BdDbl3AverageNode::typeName,
            BdDbl3AverageNode::typeId,
            BdDbl3AverageNode::creator,
            BdDbl3AverageNode::initialize,
        },
        {
            BdDblAverageMultiNode::typeName,
            BdDblAverageMultiNode::typeId,
            BdDblAverageMultiNode::creator,
            BdDblAverageMultiNode::initialize,
        },
        {
            BdDblAverageNode::typeName,
            BdDblAverageNode::typeId,
            BdDblAverageNode::creator,
            BdDblAverageNode::initialize,
        },
        {
            BdDbl3WeightedAverageMultiNode::typeName,
            BdDbl3WeightedAverageMultiNode::typeId,
            BdDbl3WeightedAverageMultiNode::creator,
            BdDbl3WeightedAverageMultiNode::initialize,
        },
        {
            BdDblWeightedAverageMultiNode::typeName,
            BdDblWeightedAverageMultiNode::typeId,
            BdDblWeightedAverageMultiNode::creator,
            BdDblWeightedAverageMultiNode::initialize,
        },
        {
            BdDblValueNode::typeName,
            BdDblValueNode::typeId,
            BdDblValueNode::creator,
            BdDblValueNode::initialize,
        },
        {
            BdDbl3ValueNode::typeName,
            BdDbl3ValueNode::typeId,
            BdDbl3ValueNode::creator,
            BdDbl3ValueNode::initialize,
        },
        {
            BdDblLValueNode::typeName,
            BdDblLValueNode::typeId,
            BdDblLValueNode::creator,
            BdDblLValueNode::initialize,
        },
        {
            BdDblL3ValueNode::typeName,
            BdDblL3ValueNode::typeId,
            BdDblL3ValueNode::creator,
            BdDblL3ValueNode::initialize,
        },
        {
            BdDblLAddNode::typeName,
            BdDblLAddNode::typeId,
            BdDblLAddNode::creator,
            BdDblLAddNode::initialize,
        },
        {
            BdDblLAddMultiNode::typeName,
            BdDblLAddMultiNode::typeId,
            BdDblLAddMultiNode::creator,
            BdDblLAddMultiNode::initialize,
        },
        {
            BdDblL3AddNode::typeName,
            BdDblL3AddNode::typeId,
            BdDblL3AddNode::creator,
            BdDblL3AddNode::initialize,
        },
        {
            BdDblL3AddMultiNode::typeName,
            BdDblL3AddMultiNode::typeId,
            BdDblL3AddMultiNode::creator,
            BdDblL3AddMultiNode::initialize,
        },
        {
            BdDblLSubtractNode::typeName,
            BdDblLSubtractNode::typeId,
            BdDblLSubtractNode::creator,
            BdDblLSubtractNode::initialize,
        },
        {
            BdDblLSubtractMultiNode::typeName,
            BdDblLSubtractMultiNode::typeId,
            BdDblLSubtractMultiNode::creator,
            BdDblLSubtractMultiNode::initialize,
        },
        {
            BdDblL3SubtractNode::typeName,
            BdDblL3SubtractNode::typeId,
            BdDblL3SubtractNode::creator,
            BdDblL3SubtractNode::initialize,
        },
        {
            BdDblL3SubtractMultiNode::typeName,
            BdDblL3SubtractMultiNode::typeId,
            BdDblL3SubtractMultiNode::creator,
            BdDblL3SubtractMultiNode::initialize,
        },
        {
            BdDblLAverageNode::typeName,
            BdDblLAverageNode::typeId,
            BdDblLAverageNode::creator,
            BdDblLAverageNode::initialize,
        },
        {
            BdDblLAverageMultiNode::typeName,
            BdDblLAverageMultiNode::typeId,
            BdDblLAverageMultiNode::creator,
            BdDblLAverageMultiNode::initialize,
        },
        {
            BdDblL3AverageNode::typeName,
            BdDblL3AverageNode::typeId,
            BdDblL3AverageNode::creator,
            BdDblL3AverageNode::initialize,
        },
        {
            BdDblL3AverageMultiNode::typeName,
            BdDblL3AverageMultiNode::typeId,
            BdDblL3AverageMultiNode::creator,
            BdDblL3AverageMultiNode::initialize,
        },
        {
            BdDblLMinNode::typeName,
            BdDblLMinNode::typeId,
            BdDblLMinNode::creator,
            BdDblLMinNode::initialize,
        },
        {
            BdDblLMinMultiNode::typeName,
            BdDblLMinMultiNode::typeId,
            BdDblLMinMultiNode::creator,
            BdDblLMinMultiNode::initialize,
        },
        {
            BdDblL3MinNode::typeName,
            BdDblL3MinNode::typeId,
            BdDblL3MinNode::creator,
            BdDblL3MinNode::initialize,
        },
        {
            BdDblL3MinMultiNode::typeName,
            BdDblL3MinMultiNode::typeId,
            BdDblL3MinMultiNode::creator,
            BdDblL3MinMultiNode::initialize,
        },
        {
            BdDblLMaxNode::typeName,
            BdDblLMaxNode::typeId,
            BdDblLMaxNode::creator,
            BdDblLMaxNode::initialize,
        },
        {
            BdDblLMaxMultiNode::typeName,
            BdDblLMaxMultiNode::typeId,
            BdDblLMaxMultiNode::creator,
            BdDblLMaxMultiNode::initialize,
        },
        {
            BdDblL3MaxNode::typeName,
            BdDblL3MaxNode::typeId,
            BdDblL3MaxNode::creator,
            BdDblL3MaxNode::initialize,
        },
        {
            BdDblL3MaxMultiNode::typeName,
            BdDblL3MaxMultiNode::typeId,
            BdDblL3MaxMultiNode::creator,
            BdDblL3MaxMultiNode::initialize,
        },
        {
            BdDblLClampNode::typeName,
            BdDblLClampNode::typeId,
            BdDblLClampNode::creator,
            BdDblLClampNode::initialize,
        },
        {
            BdDblL3ClampNode::typeName,
            BdDblL3ClampNode::typeId,
            BdDblL3ClampNode::creator,
            BdDblL3ClampNode::initialize,
        },
        {
            BdDblLAbsNode::typeName,
            BdDblLAbsNode::typeId,
            BdDblLAbsNode::creator,
            BdDblLAbsNode::initialize,
        },
        {
            BdDblL3AbsNode::typeName,
            BdDblL3AbsNode::typeId,
            BdDblL3AbsNode::creator,
            BdDblL3AbsNode::initialize,
        },
        {
            BdDblLNegateNode::typeName,
            BdDblLNegateNode::typeId,
            BdDblLNegateNode::creator,
            BdDblLNegateNode::initialize,
        },
        {
            BdDblL3NegateNode::typeName,
            BdDblL3NegateNode::typeId,
            BdDblL3NegateNode::creator,
            BdDblL3NegateNode::initialize,
        },
        {
            BdDblLLerpNode::typeName,
            BdDblLLerpNode::typeId,
            BdDblLLerpNode::creator,
            BdDblLLerpNode::initialize,
        },
        {
            BdDblL3LerpNode::typeName,
            BdDblL3LerpNode::typeId,
            BdDblL3LerpNode::creator,
            BdDblL3LerpNode::initialize,
        },
        {
            BdDblLMapRangeNode::typeName,
            BdDblLMapRangeNode::typeId,
            BdDblLMapRangeNode::creator,
            BdDblLMapRangeNode::initialize,
        },
        {
            BdDblL3MapRangeNode::typeName,
            BdDblL3MapRangeNode::typeId,
            BdDblL3MapRangeNode::creator,
            BdDblL3MapRangeNode::initialize,
        },
        {
            BdDblLWeightedSumMultiNode::typeName,
            BdDblLWeightedSumMultiNode::typeId,
            BdDblLWeightedSumMultiNode::creator,
            BdDblLWeightedSumMultiNode::initialize,
        },
        {
            BdDblL3WeightedSumMultiNode::typeName,
            BdDblL3WeightedSumMultiNode::typeId,
            BdDblL3WeightedSumMultiNode::creator,
            BdDblL3WeightedSumMultiNode::initialize,
        },
        {
            BdDblLWeightedAverageMultiNode::typeName,
            BdDblLWeightedAverageMultiNode::typeId,
            BdDblLWeightedAverageMultiNode::creator,
            BdDblLWeightedAverageMultiNode::initialize,
        },
        {
            BdDblL3WeightedAverageMultiNode::typeName,
            BdDblL3WeightedAverageMultiNode::typeId,
            BdDblL3WeightedAverageMultiNode::creator,
            BdDblL3WeightedAverageMultiNode::initialize,
        },
        {
            BdAnyConditionDblLNode::typeName,
            BdAnyConditionDblLNode::typeId,
            BdAnyConditionDblLNode::creator,
            BdAnyConditionDblLNode::initialize,
        },
        {
            BdAnyConditionDblLMultiNode::typeName,
            BdAnyConditionDblLMultiNode::typeId,
            BdAnyConditionDblLMultiNode::creator,
            BdAnyConditionDblLMultiNode::initialize,
        },
        {
            BdConditionDblExtraComposeNode::typeName,
            BdConditionDblExtraComposeNode::typeId,
            BdConditionDblExtraComposeNode::creator,
            BdConditionDblExtraComposeNode::initialize,
        },
        {
            BdConditionDblLExtraComposeNode::typeName,
            BdConditionDblLExtraComposeNode::typeId,
            BdConditionDblLExtraComposeNode::creator,
            BdConditionDblLExtraComposeNode::initialize,
        },
        {
            BdConditionDblCaseComposeNode::typeName,
            BdConditionDblCaseComposeNode::typeId,
            BdConditionDblCaseComposeNode::creator,
            BdConditionDblCaseComposeNode::initialize,
        },
        {
            BdConditionDblLCaseComposeNode::typeName,
            BdConditionDblLCaseComposeNode::typeId,
            BdConditionDblLCaseComposeNode::creator,
            BdConditionDblLCaseComposeNode::initialize,
        },
        {
            BdDblLMultiplyNode::typeName,
            BdDblLMultiplyNode::typeId,
            BdDblLMultiplyNode::creator,
            BdDblLMultiplyNode::initialize,
        },
        {
            BdDblLMultiplyMultiNode::typeName,
            BdDblLMultiplyMultiNode::typeId,
            BdDblLMultiplyMultiNode::creator,
            BdDblLMultiplyMultiNode::initialize,
        },
        {
            BdDblL3MultiplyNode::typeName,
            BdDblL3MultiplyNode::typeId,
            BdDblL3MultiplyNode::creator,
            BdDblL3MultiplyNode::initialize,
        },
        {
            BdDblL3MultiplyMultiNode::typeName,
            BdDblL3MultiplyMultiNode::typeId,
            BdDblL3MultiplyMultiNode::creator,
            BdDblL3MultiplyMultiNode::initialize,
        },
        {
            BdDblLDivideNode::typeName,
            BdDblLDivideNode::typeId,
            BdDblLDivideNode::creator,
            BdDblLDivideNode::initialize,
        },
        {
            BdDblLDivideMultiNode::typeName,
            BdDblLDivideMultiNode::typeId,
            BdDblLDivideMultiNode::creator,
            BdDblLDivideMultiNode::initialize,
        },
        {
            BdDblL3DivideNode::typeName,
            BdDblL3DivideNode::typeId,
            BdDblL3DivideNode::creator,
            BdDblL3DivideNode::initialize,
        },
        {
            BdDblL3DivideMultiNode::typeName,
            BdDblL3DivideMultiNode::typeId,
            BdDblL3DivideMultiNode::creator,
            BdDblL3DivideMultiNode::initialize,
        },
        {
            BdDblRatioDblLNode::typeName,
            BdDblRatioDblLNode::typeId,
            BdDblRatioDblLNode::creator,
            BdDblRatioDblLNode::initialize,
        },
        {
            BdDbl3RatioDblL3Node::typeName,
            BdDbl3RatioDblL3Node::typeId,
            BdDbl3RatioDblL3Node::creator,
            BdDbl3RatioDblL3Node::initialize,
        },
        {
            BdDblLRightTriangleNode::typeName,
            BdDblLRightTriangleNode::typeId,
            BdDblLRightTriangleNode::creator,
            BdDblLRightTriangleNode::initialize,
        },
        {
            BdDblAValueNode::typeName,
            BdDblAValueNode::typeId,
            BdDblAValueNode::creator,
            BdDblAValueNode::initialize,
        },
        {
            BdDblAAddNode::typeName,
            BdDblAAddNode::typeId,
            BdDblAAddNode::creator,
            BdDblAAddNode::initialize,
        },
        {
            BdDblAAddMultiNode::typeName,
            BdDblAAddMultiNode::typeId,
            BdDblAAddMultiNode::creator,
            BdDblAAddMultiNode::initialize,
        },
        {
            BdDblASubtractNode::typeName,
            BdDblASubtractNode::typeId,
            BdDblASubtractNode::creator,
            BdDblASubtractNode::initialize,
        },
        {
            BdDblASubtractMultiNode::typeName,
            BdDblASubtractMultiNode::typeId,
            BdDblASubtractMultiNode::creator,
            BdDblASubtractMultiNode::initialize,
        },
        {
            BdDblANegateNode::typeName,
            BdDblANegateNode::typeId,
            BdDblANegateNode::creator,
            BdDblANegateNode::initialize,
        },
        {
            BdDblAAbsNode::typeName,
            BdDblAAbsNode::typeId,
            BdDblAAbsNode::creator,
            BdDblAAbsNode::initialize,
        },
        {
            BdDblAMultiplyNode::typeName,
            BdDblAMultiplyNode::typeId,
            BdDblAMultiplyNode::creator,
            BdDblAMultiplyNode::initialize,
        },
        {
            BdDblAMultiplyMultiNode::typeName,
            BdDblAMultiplyMultiNode::typeId,
            BdDblAMultiplyMultiNode::creator,
            BdDblAMultiplyMultiNode::initialize,
        },
        {
            BdDblADivideNode::typeName,
            BdDblADivideNode::typeId,
            BdDblADivideNode::creator,
            BdDblADivideNode::initialize,
        },
        {
            BdDblADivideMultiNode::typeName,
            BdDblADivideMultiNode::typeId,
            BdDblADivideMultiNode::creator,
            BdDblADivideMultiNode::initialize,
        },
        {
            BdDblAClampNode::typeName,
            BdDblAClampNode::typeId,
            BdDblAClampNode::creator,
            BdDblAClampNode::initialize,
        },
        {
            BdDblAMapRangeNode::typeName,
            BdDblAMapRangeNode::typeId,
            BdDblAMapRangeNode::creator,
            BdDblAMapRangeNode::initialize,
        },
        {
            BdDblALerpNode::typeName,
            BdDblALerpNode::typeId,
            BdDblALerpNode::creator,
            BdDblALerpNode::initialize,
        },
        {
            BdDblAMinNode::typeName,
            BdDblAMinNode::typeId,
            BdDblAMinNode::creator,
            BdDblAMinNode::initialize,
        },
        {
            BdDblAMinMultiNode::typeName,
            BdDblAMinMultiNode::typeId,
            BdDblAMinMultiNode::creator,
            BdDblAMinMultiNode::initialize,
        },
        {
            BdDblAMaxNode::typeName,
            BdDblAMaxNode::typeId,
            BdDblAMaxNode::creator,
            BdDblAMaxNode::initialize,
        },
        {
            BdDblAMaxMultiNode::typeName,
            BdDblAMaxMultiNode::typeId,
            BdDblAMaxMultiNode::creator,
            BdDblAMaxMultiNode::initialize,
        },
        {
            BdDblAAverageNode::typeName,
            BdDblAAverageNode::typeId,
            BdDblAAverageNode::creator,
            BdDblAAverageNode::initialize,
        },
        {
            BdDblAAverageMultiNode::typeName,
            BdDblAAverageMultiNode::typeId,
            BdDblAAverageMultiNode::creator,
            BdDblAAverageMultiNode::initialize,
        },
        {
            BdDblAWeightedSumMultiNode::typeName,
            BdDblAWeightedSumMultiNode::typeId,
            BdDblAWeightedSumMultiNode::creator,
            BdDblAWeightedSumMultiNode::initialize,
        },
        {
            BdDblAWeightedAverageMultiNode::typeName,
            BdDblAWeightedAverageMultiNode::typeId,
            BdDblAWeightedAverageMultiNode::creator,
            BdDblAWeightedAverageMultiNode::initialize,
        },
        {
            BdDblAWrapNode::typeName,
            BdDblAWrapNode::typeId,
            BdDblAWrapNode::creator,
            BdDblAWrapNode::initialize,
        },
        {
            BdDblAShortestDeltaNode::typeName,
            BdDblAShortestDeltaNode::typeId,
            BdDblAShortestDeltaNode::creator,
            BdDblAShortestDeltaNode::initialize,
        },
        {
            BdDblALerpShortestNode::typeName,
            BdDblALerpShortestNode::typeId,
            BdDblALerpShortestNode::creator,
            BdDblALerpShortestNode::initialize,
        },
        {
            BdDblRatioDblANode::typeName,
            BdDblRatioDblANode::typeId,
            BdDblRatioDblANode::creator,
            BdDblRatioDblANode::initialize,
        },
        {
            BdAnyConditionDblANode::typeName,
            BdAnyConditionDblANode::typeId,
            BdAnyConditionDblANode::creator,
            BdAnyConditionDblANode::initialize,
        },
        {
            BdAnyConditionDblAMultiNode::typeName,
            BdAnyConditionDblAMultiNode::typeId,
            BdAnyConditionDblAMultiNode::creator,
            BdAnyConditionDblAMultiNode::initialize,
        },
        {
            BdConditionDblAExtraComposeNode::typeName,
            BdConditionDblAExtraComposeNode::typeId,
            BdConditionDblAExtraComposeNode::creator,
            BdConditionDblAExtraComposeNode::initialize,
        },
        {
            BdConditionDblACaseComposeNode::typeName,
            BdConditionDblACaseComposeNode::typeId,
            BdConditionDblACaseComposeNode::creator,
            BdConditionDblACaseComposeNode::initialize,
        },
        {
            BdQuatMultiplyMultiNode::typeName,
            BdQuatMultiplyMultiNode::typeId,
            BdQuatMultiplyMultiNode::creator,
            BdQuatMultiplyMultiNode::initialize,
        },
        {
            BdQuatChangeBasisNode::typeName,
            BdQuatChangeBasisNode::typeId,
            BdQuatChangeBasisNode::creator,
            BdQuatChangeBasisNode::initialize,
        },
        {
            BdQuatLimitBendTwistNode::typeName,
            BdQuatLimitBendTwistNode::typeId,
            BdQuatLimitBendTwistNode::creator,
            BdQuatLimitBendTwistNode::initialize,
        },
        {
            BdQuatDecomposeBendTwistNode::typeName,
            BdQuatDecomposeBendTwistNode::typeId,
            BdQuatDecomposeBendTwistNode::creator,
            BdQuatDecomposeBendTwistNode::initialize,
        },
        {
            BdQuatComposeBendTwistNode::typeName,
            BdQuatComposeBendTwistNode::typeId,
            BdQuatComposeBendTwistNode::creator,
            BdQuatComposeBendTwistNode::initialize,
        },
        {
            BdQuatDecomposeTwistNode::typeName,
            BdQuatDecomposeTwistNode::typeId,
            BdQuatDecomposeTwistNode::creator,
            BdQuatDecomposeTwistNode::initialize,
        },
        {
            BdEulerDecomposeTwistNode::typeName,
            BdEulerDecomposeTwistNode::typeId,
            BdEulerDecomposeTwistNode::creator,
            BdEulerDecomposeTwistNode::initialize,
        },
        {
            BdEulerDecomposeBendTwistNode::typeName,
            BdEulerDecomposeBendTwistNode::typeId,
            BdEulerDecomposeBendTwistNode::creator,
            BdEulerDecomposeBendTwistNode::initialize,
        },
        {
            BdEulerComposeBendTwistNode::typeName,
            BdEulerComposeBendTwistNode::typeId,
            BdEulerComposeBendTwistNode::creator,
            BdEulerComposeBendTwistNode::initialize,
        },
        {
            BdEulerLimitBendTwistNode::typeName,
            BdEulerLimitBendTwistNode::typeId,
            BdEulerLimitBendTwistNode::creator,
            BdEulerLimitBendTwistNode::initialize,
        },
        {
            BdEulerValueNode::typeName,
            BdEulerValueNode::typeId,
            BdEulerValueNode::creator,
            BdEulerValueNode::initialize,
        },
        {
            BdQuatValueNode::typeName,
            BdQuatValueNode::typeId,
            BdQuatValueNode::creator,
            BdQuatValueNode::initialize,
        },
        {
            BdRbfBendTwistFalloffWeightNode::typeName,
            BdRbfBendTwistFalloffWeightNode::typeId,
            BdRbfBendTwistFalloffWeightNode::creator,
            BdRbfBendTwistFalloffWeightNode::initialize,
        },
        {
            BdRbfMultiBendTwistFalloffWeightNode::typeName,
            BdRbfMultiBendTwistFalloffWeightNode::typeId,
            BdRbfMultiBendTwistFalloffWeightNode::creator,
            BdRbfMultiBendTwistFalloffWeightNode::initialize,
        },
        {
            BdRbfMultiOrientationWeightNode::typeName,
            BdRbfMultiOrientationWeightNode::typeId,
            BdRbfMultiOrientationWeightNode::creator,
            BdRbfMultiOrientationWeightNode::initialize,
        },
        {
            BdRbfMultiPositionWeightNode::typeName,
            BdRbfMultiPositionWeightNode::typeId,
            BdRbfMultiPositionWeightNode::creator,
            BdRbfMultiPositionWeightNode::initialize,
        },
        {
            BdRbfMultiOrientationFalloffWeightNode::typeName,
            BdRbfMultiOrientationFalloffWeightNode::typeId,
            BdRbfMultiOrientationFalloffWeightNode::creator,
            BdRbfMultiOrientationFalloffWeightNode::initialize,
        },
        {
            BdRbfMultiPositionFalloffWeightNode::typeName,
            BdRbfMultiPositionFalloffWeightNode::typeId,
            BdRbfMultiPositionFalloffWeightNode::creator,
            BdRbfMultiPositionFalloffWeightNode::initialize,
        },
        {
            BdRbfPoseBlendNode::typeName,
            BdRbfPoseBlendNode::typeId,
            BdRbfPoseBlendNode::creator,
            BdRbfPoseBlendNode::initialize,
        },
        {
            BdRbfOrientationFalloffWeightNode::typeName,
            BdRbfOrientationFalloffWeightNode::typeId,
            BdRbfOrientationFalloffWeightNode::creator,
            BdRbfOrientationFalloffWeightNode::initialize,
        },
        {
            BdRbfOrientationWeightNode::typeName,
            BdRbfOrientationWeightNode::typeId,
            BdRbfOrientationWeightNode::creator,
            BdRbfOrientationWeightNode::initialize,
        },
        {
            BdRbfPositionFalloffWeightNode::typeName,
            BdRbfPositionFalloffWeightNode::typeId,
            BdRbfPositionFalloffWeightNode::creator,
            BdRbfPositionFalloffWeightNode::initialize,
        },
        {
            BdRbfPositionWeightNode::typeName,
            BdRbfPositionWeightNode::typeId,
            BdRbfPositionWeightNode::creator,
            BdRbfPositionWeightNode::initialize,
        },
    }};
    return registrations;
}

}  // namespace

MStatus initializePlugin(MObject pluginObject) {
    MStatus status;
    MFnPlugin plugin(
        pluginObject,
        "bakedanuki",
        "0.2.0",
        kMayaApiVersion,
        &status
    );
    if (!status) {
        status.perror("Failed to initialize bdUtilNodes");
        return status;
    }

    const auto& registrations = nodeRegistrations();
    std::size_t registeredCount = 0;
    for (const NodeRegistration& registration : registrations) {
        status = plugin.registerNode(
            registration.typeName,
            registration.typeId,
            registration.creator,
            registration.initialize,
            registration.type,
            registration.classification
        );
        if (status) {
            ++registeredCount;
            continue;
        }

        MString message("Failed to register ");
        message += registration.typeName;
        status.perror(message);

        for (std::size_t index = registeredCount; index > 0; --index) {
            const NodeRegistration& registered = registrations[index - 1];
            const MStatus cleanupStatus = plugin.deregisterNode(
                registered.typeId
            );
            if (!cleanupStatus) {
                MString cleanupMessage("Failed to roll back ");
                cleanupMessage += registered.typeName;
                cleanupMessage += " registration";
                cleanupStatus.perror(cleanupMessage);
            }
        }
        return status;
    }

    const auto& overrides = drawOverrides();
    const auto rollback = [&](std::size_t overrideCount) {
        for (std::size_t count = overrideCount; count > 0; --count) {
            const auto cleanupStatus = overrides[count - 1].deregisterCreator();
            if (!cleanupStatus) cleanupStatus.perror("Failed to roll back draw override");
        }
        for (std::size_t count = registrations.size(); count > 0; --count) {
            const auto nodeStatus = plugin.deregisterNode(registrations[count - 1].typeId);
            if (!nodeStatus) nodeStatus.perror("Failed to roll back node registration");
        }
    };
    for (std::size_t index = 0; index < overrides.size(); ++index) {
        status = overrides[index].registerCreator();
        if (status) continue;
        status.perror(MString("Failed to register draw override: ") + overrides[index].classification);
        rollback(index);
        return status;
    }
    status = plugin.registerCommand(bdUtilNodes::baseBoundsCommandName, bdUtilNodes::createBaseBoundsCommand);
    if (!status) {
        status.perror("Failed to register bdCtrlShpBaseBounds");
        rollback(overrides.size());
        return status;
    }

    BdShpLCubeNode::startDisplayStateMonitoring();
    BdShpLDeformableCubeNode::startDisplayStateMonitoring();
    return MS::kSuccess;
}

MStatus uninitializePlugin(MObject pluginObject) {
    MStatus status;
    MFnPlugin plugin(
        pluginObject,
        "bakedanuki",
        "0.2.0",
        kMayaApiVersion,
        &status
    );
    if (!status) {
        status.perror("Failed to initialize bdUtilNodes for unload");
        return status;
    }

    if (!bdUtilNodes::filledCube::drawStatesReadyForUnload()) {
        MStatus failure(MS::kFailure);
        failure.perror("Filled Cube rasterizer state is still active");
        return failure;
    }
    status = BdControllerShapeNode::canCleanupDrawResources();
    if (!status) {
        status.perror("Controller drawing resources are still in use");
        return status;
    }

    status = BdControllerShapeNode::cleanupWirePlaybackNotification();
    if (!status) {
        status.perror("Failed to remove controller playback notification");
        return status;
    }

    const auto& overrides = drawOverrides();
    const auto restoreDrawOverrides = [&overrides](std::size_t first) {
        for (std::size_t index = first; index < overrides.size(); ++index) {
            const auto restoreStatus = overrides[index].registerCreator();
            if (!restoreStatus) restoreStatus.perror("Failed to restore draw override");
        }
    };

    for (std::size_t count = overrides.size(); count > 0; --count) {
        status = overrides[count - 1].deregisterCreator();
        if (status) continue;
        status.perror(MString("Failed to deregister draw override: ") + overrides[count - 1].classification);
        restoreDrawOverrides(count);
        BdControllerShapeNode::resumeWirePlaybackNotification();
        return status;
    }

    const auto& registrations = nodeRegistrations();
    status = BdControllerShapeNode::cleanupDrawResources();
    if (!status) {
        restoreDrawOverrides(0);
        BdControllerShapeNode::resumeWirePlaybackNotification();
        status.perror("Failed to release controller drawing resources");
        return status;
    }
    status = plugin.deregisterCommand(bdUtilNodes::baseBoundsCommandName);
    if (!status) {
        restoreDrawOverrides(0);
        BdControllerShapeNode::resumeWirePlaybackNotification();
        status.perror("Failed to deregister bdCtrlShpBaseBounds");
        return status;
    }
    for (std::size_t index = registrations.size(); index > 0; --index) {
        const NodeRegistration& registration = registrations[index - 1];
        status = plugin.deregisterNode(registration.typeId);
        if (!status) {
            MString message("Failed to deregister ");
            message += registration.typeName;
            status.perror(message);
            // 途中まで解除した型と描画登録を戻し、失敗後も使用できる状態にする。
            for (std::size_t restoreIndex = index; restoreIndex < registrations.size(); ++restoreIndex) {
                const auto& removed = registrations[restoreIndex];
                const auto restoreStatus = plugin.registerNode(
                    removed.typeName, removed.typeId, removed.creator,
                    removed.initialize, removed.type, removed.classification
                );
                if (!restoreStatus) restoreStatus.perror("Failed to restore node registration");
            }
            const auto commandStatus = plugin.registerCommand(
                bdUtilNodes::baseBoundsCommandName, bdUtilNodes::createBaseBoundsCommand
            );
            if (!commandStatus) commandStatus.perror("Failed to restore bdCtrlShpBaseBounds");
            restoreDrawOverrides(0);
            BdControllerShapeNode::resumeWirePlaybackNotification();
            return status;
        }
    }

    BdShpLCubeNode::cleanupDrawResources();
    BdShpLDeformableCubeNode::cleanupDrawResources();
    square::cleanupDrawResources();
    arc::cleanupDrawResources();
    circle::cleanupDrawResources();
    sphere::cleanupDrawResources();
    diamond::cleanupDrawResources();
    triangle::cleanupDrawResources();
    octahedron::cleanupDrawResources();
    cylinder::cleanupDrawResources();
    capsule::cleanupDrawResources();
    crossArcRadial::cleanupDrawResources();
    crossArcAxial::cleanupDrawResources();
    arrowPlanar::cleanupDrawResources();
    squareArrowPlanar::cleanupDrawResources();
    diamondArrowPlanar::cleanupDrawResources();
    circleArrowPlanar::cleanupDrawResources();
    squareArrowAxial::cleanupDrawResources();
    diamondArrowAxial::cleanupDrawResources();
    circleArrowAxial::cleanupDrawResources();
    arrowSpatial::cleanupDrawResources();
    squareArrowSpatial::cleanupDrawResources();
    diamondArrowSpatial::cleanupDrawResources();
    circleArrowSpatial::cleanupDrawResources();
    gear::cleanupDrawResources();
    line::cleanupDrawResources();
    colorCube::cleanupDrawResources();
    filled::cleanupSubSceneResources();
    bdUtilNodes::filledCube::cleanupShaders();
    return MS::kSuccess;
}
