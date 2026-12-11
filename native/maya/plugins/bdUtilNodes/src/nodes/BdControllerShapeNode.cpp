#include "bdUtilNodes/nodes/BdControllerShapeNode.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <deque>
#include <limits>
#include <mutex>
#include <optional>
#include <string>
#include <tuple>
#include <unordered_map>
#include <unordered_set>
#include <utility>
#include <vector>

#include <maya/M3dView.h>
#include <maya/MAngle.h>
#include <maya/MAnimControl.h>
#include <maya/MConditionMessage.h>
#include <maya/MTime.h>
#include <maya/MColor.h>
#include <maya/MDagPath.h>
#include <maya/MDistance.h>
#include <maya/MEulerRotation.h>
#include <maya/MFnAttribute.h>
#include <maya/MFnDagNode.h>
#include <maya/MFnData.h>
#include <maya/MFnEnumAttribute.h>
#include <maya/MFnDependencyNode.h>
#include <maya/MFnMatrixData.h>
#include <maya/MFnNumericAttribute.h>
#include <maya/MFnNumericData.h>
#include <maya/MFnTypedAttribute.h>
#include <maya/MFnUnitAttribute.h>
#include <maya/MFrameContext.h>
#include <maya/MDrawContext.h>
#include <maya/MSharedPtr.h>
#include <maya/MStateManager.h>
#include <maya/MStringArray.h>
#include <maya/MHWGeometry.h>
#include <maya/MHWGeometryUtilities.h>
#include <maya/MMessage.h>
#include <maya/MMatrix.h>
#include <maya/MPxSubSceneOverride.h>
#include <maya/MPlug.h>
#include <maya/MPoint.h>
#include <maya/MPointArray.h>
#include <maya/MQuaternion.h>
#include <maya/MSelectionMask.h>
#include <maya/MShaderManager.h>
#include <maya/MUIDrawManager.h>
#include <maya/MUintArray.h>
#include <maya/MUserData.h>
#include <maya/MVector.h>

#include "bdUtilNodes/attributes/Double3Attribute.h"
#include "bdUtilNodes/attributes/DoubleLinear3Attribute.h"
#include "bdUtilNodes/attributes/NumericAttribute.h"
#include "bdUtilNodes/attributes/RotateAttribute.h"
#include "bdUtilNodes/attributes/UnitAttribute.h"
#include "bdUtilNodes/draw/CubeDisplayColor.h"
#include "bdUtilNodes/draw/FixedCubeGeometry.h"
#include "bdUtilNodes/draw/FilledCubeDraw.h"
#include "bdUtilNodes/nodes/FixedCubePart.h"
#include "bdUtilNodes/nodes/FixedCubeShape.h"
#if !defined(BD_CUBE_RESEARCH_LEGACY_NAMES) && !defined(BD_FILLED_CUBE_RESEARCH)
#include "bdUtilNodes/nodes/ArcGeometry.h"
#include "bdUtilNodes/nodes/ArrowPlanarGeometry.h"
#include "bdUtilNodes/nodes/ArrowSpatialAdjustment.h"
#include "bdUtilNodes/nodes/LineAdjustment.h"
#include "bdUtilNodes/nodes/CapsuleAdjustment.h"
#include "bdUtilNodes/nodes/CircleAdjustment.h"
#include "bdUtilNodes/nodes/CircleArrowAxialAdjustment.h"
#include "bdUtilNodes/nodes/CircleArrowPlanarGeometry.h"
#include "bdUtilNodes/nodes/CircleArrowSpatialAdjustment.h"
#include "bdUtilNodes/nodes/CylinderAdjustment.h"
#include "bdUtilNodes/nodes/DiamondAdjustment.h"
#include "bdUtilNodes/nodes/DiamondArrowAxialAdjustment.h"
#include "bdUtilNodes/nodes/DiamondArrowPlanarGeometry.h"
#include "bdUtilNodes/nodes/DiamondArrowSpatialAdjustment.h"
#include "bdUtilNodes/nodes/GearAdjustment.h"
#include "bdUtilNodes/nodes/OctahedronAdjustment.h"
#include "bdUtilNodes/nodes/SquareAdjustment.h"
#include "bdUtilNodes/nodes/SquareArrowAxialAdjustment.h"
#include "bdUtilNodes/nodes/SquareArrowPlanarGeometry.h"
#include "bdUtilNodes/nodes/SquareArrowSpatialAdjustment.h"
#include "bdUtilNodes/nodes/SphereAdjustment.h"
#include "bdUtilNodes/nodes/TriangleAdjustment.h"
#endif

#include "BdControllerShapeDrawData.inc"

const MString BdControllerShapeNode::typeName("bdCtrlShp_Gallery");
const MTypeId BdControllerShapeNode::typeId(0x0014271F);
const MString BdControllerShapeNode::drawClassification(
    "drawdb/subscene/bdCtrlShp_Gallery"
);
const MString BdControllerShapeNode::drawRegistrantId(
    "bdCtrlShp_GalleryDrawOverride"
);

MObject BdControllerShapeNode::shape;
MObject BdControllerShapeNode::shapeAxisSwap;
MObject BdControllerShapeNode::shapeWide;
MObject BdControllerShapeNode::shapeTemplateLine;
MObject BdControllerShapeNode::shapeTemplateLineRate;
MObject BdControllerShapeNode::shapeTemplateLineInvert;
MObject BdControllerShapeNode::shapeTemplateFill;
MObject BdControllerShapeNode::shapePartTemplate;
MObject BdControllerShapeNode::shapeFinTemplate;
MObject BdControllerShapeNode::shapeWideWidth;
MObject BdControllerShapeNode::shapeArcAngle;
MObject BdControllerShapeNode::shapePart;
MObject BdControllerShapeNode::shapePartShape;
MObject BdControllerShapeNode::shapePartType;
MObject BdControllerShapeNode::shapeFin;
MObject BdControllerShapeNode::shapeFinType;
MObject BdControllerShapeNode::shapeFinHeight;
MObject BdControllerShapeNode::shapeFinWidthScale;
MObject BdControllerShapeNode::shapeGuideLine;
MObject BdControllerShapeNode::shapeGuideLineTemplate;
MObject BdControllerShapeNode::shape1stAxis;
MObject BdControllerShapeNode::shape2ndAxis;
MObject BdControllerShapeNode::shapeTransformMatrix;
MObject BdControllerShapeNode::shapeRootSize;
MObject BdControllerShapeNode::shapeTranslate;
MObject BdControllerShapeNode::shapeTranslateX;
MObject BdControllerShapeNode::shapeTranslateY;
MObject BdControllerShapeNode::shapeTranslateZ;
MObject BdControllerShapeNode::shapeRotate;
MObject BdControllerShapeNode::shapeRotateX;
MObject BdControllerShapeNode::shapeRotateY;
MObject BdControllerShapeNode::shapeRotateZ;
MObject BdControllerShapeNode::shapeScale;
MObject BdControllerShapeNode::shapeScaleX;
MObject BdControllerShapeNode::shapeScaleY;
MObject BdControllerShapeNode::shapeScaleZ;
MObject BdControllerShapeNode::shapeAxisTranslate;
MObject BdControllerShapeNode::shapeAxisTranslateX;
MObject BdControllerShapeNode::shapeAxisTranslateY;
MObject BdControllerShapeNode::shapeAxisTranslateZ;
MObject BdControllerShapeNode::shapeAxisRotate;
MObject BdControllerShapeNode::shapeAxisRotateX;
MObject BdControllerShapeNode::shapeAxisRotateY;
MObject BdControllerShapeNode::shapeAxisRotateZ;
MObject BdControllerShapeNode::shapeAxisScale;
MObject BdControllerShapeNode::shapeAxisScaleX;
MObject BdControllerShapeNode::shapeAxisScaleY;
MObject BdControllerShapeNode::shapeAxisScaleZ;
MObject BdControllerShapeNode::shapeSize;
MObject BdControllerShapeNode::shapeFaceOffset1N;
MObject BdControllerShapeNode::shapeFaceOffset1P;
MObject BdControllerShapeNode::shapeFaceOffset2N;
MObject BdControllerShapeNode::shapeFaceOffset2P;
MObject BdControllerShapeNode::shapeFaceOffset3N;
MObject BdControllerShapeNode::shapeFaceOffset3P;
MObject BdControllerShapeNode::shapeFaceScale1P;
MObject BdControllerShapeNode::shapeFaceScale1N;
MObject BdControllerShapeNode::shapeFaceScale2P;
MObject BdControllerShapeNode::shapeFaceScale2N;
MObject BdControllerShapeNode::shapeFaceScale3P;
MObject BdControllerShapeNode::shapeFaceScale3N;
MObject BdControllerShapeNode::shapeFaceScale1P2;
MObject BdControllerShapeNode::shapeFaceScale1P3;
MObject BdControllerShapeNode::shapeFaceScale1N2;
MObject BdControllerShapeNode::shapeFaceScale1N3;
MObject BdControllerShapeNode::shapeFaceScale2P1;
MObject BdControllerShapeNode::shapeFaceScale2P3;
MObject BdControllerShapeNode::shapeFaceScale2N1;
MObject BdControllerShapeNode::shapeFaceScale2N3;
MObject BdControllerShapeNode::shapeFaceScale3P1;
MObject BdControllerShapeNode::shapeFaceScale3P2;
MObject BdControllerShapeNode::shapeFaceScale3N1;
MObject BdControllerShapeNode::shapeFaceScale3N2;
MObject BdControllerShapeNode::shapePartOffset;
MObject BdControllerShapeNode::shapePartLengthScale;
MObject BdControllerShapeNode::shapePartWidthScale;
MObject BdControllerShapeNode::shapePartHeightScale;
MObject BdControllerShapeNode::shapePartSize;
MObject BdControllerShapeNode::shapePartPrimarySize;
MObject BdControllerShapeNode::shapePartOtherSize;
MObject BdControllerShapeNode::shapeOffsetLine;
MObject BdControllerShapeNode::shapeOffsetLineTemplate;
MObject BdControllerShapeNode::shapeLineWidth;
MObject BdControllerShapeNode::shapeLineTransparency;
MObject BdControllerShapeNode::shapeFill;
MObject BdControllerShapeNode::shapeFillTransparency;
MObject BdControllerShapeNode::shapeDrawOnTop;
MObject BdControllerShapeNode::boundsMode;
MObject BdControllerShapeNode::showBoundsPreview;
MObject BdControllerShapeNode::customBoundsBaseSpaceXPlus;
MObject BdControllerShapeNode::customBoundsBaseSpaceXMinus;
MObject BdControllerShapeNode::customBoundsBaseSpaceYPlus;
MObject BdControllerShapeNode::customBoundsBaseSpaceYMinus;
MObject BdControllerShapeNode::customBoundsBaseSpaceZPlus;
MObject BdControllerShapeNode::customBoundsBaseSpaceZMinus;

namespace {

MObject channelBoxSeparator1;
MObject channelBoxSeparator2;
MObject channelBoxSeparator3;
MObject channelBoxSeparator4;
MObject channelBoxSeparator5;
MObject channelBoxSeparator6;
MObject channelBoxSeparator7;
MObject channelBoxSeparator8;
MObject channelBoxSeparator9;
MObject channelBoxSeparator10;
MObject channelBoxSeparator11;
MObject channelBoxSeparator12;
MObject channelBoxSeparator13;
MObject channelBoxSeparator14;

constexpr double kPi = 3.14159265358979323846;
constexpr unsigned int kCircleSegments = 64;
constexpr short kPublicShapeCount = 32;
constexpr short kCapsuleOutline = 122;
constexpr short kDiamondArrowOutline = 123;
constexpr short kCubeArrowOutline = 124;
constexpr short kSphereArrowOutline = 125;
constexpr short kSquareArrowPlanarOutline = 126;
constexpr short kCircleArrowPlanarOutline = 127;
constexpr short kDiamondArrowAxialOutline = 128;
constexpr short kArrowSpatialOutline = 129;

using Stroke = MPointArray;
using Strokes = std::vector<Stroke>;

constexpr short cubePresetIndex();

struct ShapeSettings {
    short shape = cubePresetIndex();
    bool axisSwap = false;
    bool wide = false;
    bool templateLine = false;
    double templateLineRate = 0.7;
    bool templateLineInvert = false;
    bool templateFill = false;
    bool partTemplate = false;
    bool finTemplate = false;
    bool fill = false;
    bool crossLineBodyFacesOnly = false;
    bool crossLinePartFacesOnly = false;
    bool crossLineFinFacesOnly = false;
    bool individualSphere = false;
    bool individualCylinder = false;
    bool individualCapsule = false;
    bool part = false;
    short partShape = 0;
    short partType = 0;
    double wideWidth = 0.05;
    double circleAngle = kPi;
    bool crossAxialJoinTop = false;
    bool crossAxialJoinBottom = false;
    bool baseSpaceCrossPlane = false;
    bool baseSpaceBodyPart = false;
    bool fin = false;
    short finType = 0;
    double finWidthScale = 1.0;
    bool guideLine = false;
    bool guideLineTemplate = false;
    short firstAxis = 0;
    short secondAxis = 2;
    short attachmentFirstAxis = 0;
    short attachmentSecondAxis = 2;
    double rootSize = 1.0;
    MVector translate = MVector(0.0, 0.0, 0.0);
    MVector rotateAngles = MVector(0.0, 0.0, 0.0);
    MVector scale = MVector(1.0, 1.0, 1.0);
    MVector axisTranslate = MVector(0.0, 0.0, 0.0);
    MVector axisRotateAngles = MVector(0.0, 0.0, 0.0);
    MVector axisScale = MVector(1.0, 1.0, 1.0);
    double size = 1.0;
    MVector baseSpaceMinus = MVector(-0.5, -0.5, -0.5);
    MVector baseSpacePlus = MVector(0.5, 0.5, 0.5);
    std::array<double, 12> baseSpaceFaceScale = {
        1.0, 1.0, 1.0, 1.0, 1.0, 1.0,
        1.0, 1.0, 1.0, 1.0, 1.0, 1.0,
    };
    double partOffset = 0.0;
    double partOffsetAngle = kPi / 2.0;
    double partFinHeight = 0.5;
    double partLengthScale = 1.0;
    double partWidthScale = 1.0;
    double partHeightScale = 1.0;
    double partSize = 1.0;
    double partPrimarySizeScale = 1.0;
    double partOtherSizeScale = 0.5;
    bool showOffsetLine = false;
    bool offsetLineTemplate = false;
};

void normalizeColorSettings(ShapeSettings& settings);
void normalizeShapeSettings(ShapeSettings& settings);

struct ShapeAttributes {
    MObject shape;
    MObject axisSwap;
    MObject wide;
    MObject templateLine;
    MObject templateLineRate;
    MObject templateFill;
    MObject firstAxis;
    MObject secondAxis;
    MObject rootSize;
    MObject translate;
    MObject rotate;
    MObject scale;
    MObject axisTranslate;
    MObject axisRotate;
    MObject axisScale;
    MObject size;
    MObject partOffset;
    MObject circleAngle;
    MObject partFinHeight;
    MObject partLengthScale;
    MObject partWidthScale;
    MObject partSize;
    MObject partPrimarySizeScale;
    MObject partOtherSizeScale;
    MObject showOffsetLine;
    MObject offsetLineTemplate;
    MObject fill;
    MObject fin;
    MObject finType;
    MObject wideWidth;
    MObject part;
    MObject partShape;
    MObject partType;
    MObject finWidthScale;
    MObject guideLine;
    MObject guideLineTemplate;
    MObject templateLineInvert;
    MObject partTemplate;
    MObject finTemplate;
    MObject partHeightScale;
    MObject baseSpace1stAxisMinus;
    MObject baseSpace1stAxisPlus;
    MObject baseSpace2ndAxisMinus;
    MObject baseSpace2ndAxisPlus;
    MObject baseSpace3rdAxisMinus;
    MObject baseSpace3rdAxisPlus;
    std::array<MObject, 12> baseSpaceFaceScale;
    std::array<MObject, 6> baseSpaceFaceScaleParents;
};

ShapeAttributes shapeAttributes() {
    return {
        BdControllerShapeNode::shape,
        BdControllerShapeNode::shapeAxisSwap,
        BdControllerShapeNode::shapeWide,
        BdControllerShapeNode::shapeTemplateLine,
        BdControllerShapeNode::shapeTemplateLineRate,
        BdControllerShapeNode::shapeTemplateFill,
        BdControllerShapeNode::shape1stAxis,
        BdControllerShapeNode::shape2ndAxis,
        BdControllerShapeNode::shapeRootSize,
        BdControllerShapeNode::shapeTranslate,
        BdControllerShapeNode::shapeRotate,
        BdControllerShapeNode::shapeScale,
        BdControllerShapeNode::shapeAxisTranslate,
        BdControllerShapeNode::shapeAxisRotate,
        BdControllerShapeNode::shapeAxisScale,
        BdControllerShapeNode::shapeSize,
        BdControllerShapeNode::shapePartOffset,
        BdControllerShapeNode::shapeArcAngle,
        BdControllerShapeNode::shapeFinHeight,
        BdControllerShapeNode::shapePartLengthScale,
        BdControllerShapeNode::shapePartWidthScale,
        BdControllerShapeNode::shapePartSize,
        BdControllerShapeNode::shapePartPrimarySize,
        BdControllerShapeNode::shapePartOtherSize,
        BdControllerShapeNode::shapeOffsetLine,
        BdControllerShapeNode::shapeOffsetLineTemplate,
        BdControllerShapeNode::shapeFill,
        BdControllerShapeNode::shapeFin,
        BdControllerShapeNode::shapeFinType,
        BdControllerShapeNode::shapeWideWidth,
        BdControllerShapeNode::shapePart,
        BdControllerShapeNode::shapePartShape,
        BdControllerShapeNode::shapePartType,
        BdControllerShapeNode::shapeFinWidthScale,
        BdControllerShapeNode::shapeGuideLine,
        BdControllerShapeNode::shapeGuideLineTemplate,
        BdControllerShapeNode::shapeTemplateLineInvert,
        BdControllerShapeNode::shapePartTemplate,
        BdControllerShapeNode::shapeFinTemplate,
        BdControllerShapeNode::shapePartHeightScale,
        BdControllerShapeNode::shapeFaceOffset1N,
        BdControllerShapeNode::shapeFaceOffset1P,
        BdControllerShapeNode::shapeFaceOffset2N,
        BdControllerShapeNode::shapeFaceOffset2P,
        BdControllerShapeNode::shapeFaceOffset3N,
        BdControllerShapeNode::shapeFaceOffset3P,
        {
            BdControllerShapeNode::shapeFaceScale1P2,
            BdControllerShapeNode::shapeFaceScale1P3,
            BdControllerShapeNode::shapeFaceScale1N2,
            BdControllerShapeNode::shapeFaceScale1N3,
            BdControllerShapeNode::shapeFaceScale2P1,
            BdControllerShapeNode::shapeFaceScale2P3,
            BdControllerShapeNode::shapeFaceScale2N1,
            BdControllerShapeNode::shapeFaceScale2N3,
            BdControllerShapeNode::shapeFaceScale3P1,
            BdControllerShapeNode::shapeFaceScale3P2,
            BdControllerShapeNode::shapeFaceScale3N1,
            BdControllerShapeNode::shapeFaceScale3N2,
        },
        {
            BdControllerShapeNode::shapeFaceScale1P,
            BdControllerShapeNode::shapeFaceScale1N,
            BdControllerShapeNode::shapeFaceScale2P,
            BdControllerShapeNode::shapeFaceScale2N,
            BdControllerShapeNode::shapeFaceScale3P,
            BdControllerShapeNode::shapeFaceScale3N,
        },
    };
}

std::array<MObject, 6> customBoundsAttributes() {
    return {
        BdControllerShapeNode::customBoundsBaseSpaceXPlus,
        BdControllerShapeNode::customBoundsBaseSpaceXMinus,
        BdControllerShapeNode::customBoundsBaseSpaceYPlus,
        BdControllerShapeNode::customBoundsBaseSpaceYMinus,
        BdControllerShapeNode::customBoundsBaseSpaceZPlus,
        BdControllerShapeNode::customBoundsBaseSpaceZMinus,
    };
}

bool readCustomBounds(const MObject& node, MBoundingBox& bounds) {
    const auto attributes = customBoundsAttributes();
    MPoint minimum;
    MPoint maximum;
    for (unsigned int axis = 0; axis < 3; ++axis) {
        MStatus status;
        const double plus = MPlug(node, attributes[axis * 2]).asMDistance(&status).asCentimeters();
        if (!status) return false;
        const double minus = -MPlug(node, attributes[axis * 2 + 1]).asMDistance(&status).asCentimeters();
        if (!status) return false;
        minimum[axis] = std::min(minus, plus);
        maximum[axis] = std::max(minus, plus);
    }
    bounds = MBoundingBox(minimum, maximum);
    return true;
}

bool sameVector(const MVector& left, const MVector& right) {
    return left.x == right.x && left.y == right.y && left.z == right.z;
}

bool sameMatrix(const MMatrix& left, const MMatrix& right) {
    for (unsigned int row = 0; row < 4; ++row) {
        for (unsigned int column = 0; column < 4; ++column) {
            if (left[row][column] != right[row][column]) {
                return false;
            }
        }
    }
    return true;
}

bool sameSettings(const ShapeSettings& left, const ShapeSettings& right) {
    return left.shape == right.shape &&
        left.axisSwap == right.axisSwap && left.wide == right.wide &&
        left.templateLine == right.templateLine && left.templateLineRate == right.templateLineRate &&
        left.templateLineInvert == right.templateLineInvert &&
        left.partTemplate == right.partTemplate && left.finTemplate == right.finTemplate &&
        left.templateFill == right.templateFill &&
        left.fill == right.fill &&
        left.crossLineBodyFacesOnly == right.crossLineBodyFacesOnly &&
        left.crossLinePartFacesOnly == right.crossLinePartFacesOnly &&
        left.crossLineFinFacesOnly == right.crossLineFinFacesOnly &&
        left.individualSphere == right.individualSphere &&
        left.individualCylinder == right.individualCylinder &&
        left.individualCapsule == right.individualCapsule &&
        left.part == right.part && left.partShape == right.partShape &&
        left.partType == right.partType && left.wideWidth == right.wideWidth &&
        left.circleAngle == right.circleAngle &&
        left.fin == right.fin && left.finType == right.finType &&
        left.finWidthScale == right.finWidthScale &&
        left.guideLine == right.guideLine && left.guideLineTemplate == right.guideLineTemplate &&
        left.firstAxis == right.firstAxis &&
        left.secondAxis == right.secondAxis &&
        left.attachmentFirstAxis == right.attachmentFirstAxis &&
        left.attachmentSecondAxis == right.attachmentSecondAxis &&
        left.rootSize == right.rootSize &&
        sameVector(left.translate, right.translate) &&
        sameVector(left.rotateAngles, right.rotateAngles) &&
        sameVector(left.scale, right.scale) &&
        sameVector(left.axisTranslate, right.axisTranslate) &&
        sameVector(left.axisRotateAngles, right.axisRotateAngles) &&
        sameVector(left.axisScale, right.axisScale) &&
        left.size == right.size &&
        sameVector(left.baseSpaceMinus, right.baseSpaceMinus) &&
        sameVector(left.baseSpacePlus, right.baseSpacePlus) &&
        left.baseSpaceFaceScale == right.baseSpaceFaceScale &&
        left.partOffset == right.partOffset &&
        left.partOffsetAngle == right.partOffsetAngle &&
        left.partFinHeight == right.partFinHeight &&
        left.partLengthScale == right.partLengthScale &&
        left.partWidthScale == right.partWidthScale &&
        left.partHeightScale == right.partHeightScale &&
        left.partSize == right.partSize &&
        left.partPrimarySizeScale == right.partPrimarySizeScale &&
        left.partOtherSizeScale == right.partOtherSizeScale &&
        left.showOffsetLine == right.showOffsetLine &&
        left.offsetLineTemplate == right.offsetLineTemplate;
}

MVector axisVector(short axis) {
    switch (axis) {
        case 0: return MVector(1.0, 0.0, 0.0);
        case 1: return MVector(-1.0, 0.0, 0.0);
        case 2: return MVector(0.0, 1.0, 0.0);
        case 3: return MVector(0.0, -1.0, 0.0);
        case 4: return MVector(0.0, 0.0, 1.0);
        case 5: return MVector(0.0, 0.0, -1.0);
        default: return MVector(1.0, 0.0, 0.0);
    }
}

struct ShapeTransform {
    const ShapeSettings& settings;
    MQuaternion rotate;
    MQuaternion axisRotate;
    MVector axisX;
    MVector axisY;
    MVector axisZ;

    explicit ShapeTransform(const ShapeSettings& source)
        : settings(source),
          rotate(MEulerRotation(
              source.rotateAngles.x,
              source.rotateAngles.y,
              source.rotateAngles.z,
              MEulerRotation::kXYZ
          ).asQuaternion()),
          axisRotate(MEulerRotation(
              source.axisRotateAngles.x,
              source.axisRotateAngles.y,
              source.axisRotateAngles.z,
              MEulerRotation::kXYZ
          ).asQuaternion()),
          axisX(axisVector(source.firstAxis)),
          axisY(axisVector(source.secondAxis)) {
        if ((axisX ^ axisY).length() == 0.0) {
            axisY = std::abs(axisX.y) == 1.0
                ? MVector(0.0, 0.0, 1.0)
                : MVector(0.0, 1.0, 0.0);
        }
        axisZ = axisX ^ axisY;
    }
};

bool readSettings(
    const MObject& node,
    const ShapeAttributes& attributes,
    ShapeSettings& settings
) {
    MStatus status;
    settings.axisSwap = false;
    settings.wide = false;
    settings.templateLine = false;
    settings.templateLineRate = 0.7;
    settings.templateLineInvert = false;
    settings.templateFill = false;
    settings.partTemplate = false;
    settings.finTemplate = false;
    settings.partHeightScale = 1.0;
    settings.fill = false;
    settings.fin = false;
    settings.finType = 0;
    settings.finWidthScale = 1.0;
    settings.guideLine = false;
    settings.guideLineTemplate = false;
    settings.partFinHeight = 0.5;
    settings.part = false;
    settings.partShape = 0;
    settings.partType = 0;
    settings.wideWidth = 0.05;
    settings.circleAngle = kPi;
    settings.partOffsetAngle = kPi / 2.0;
    settings.baseSpaceMinus = MVector(-0.5, -0.5, -0.5);
    settings.baseSpacePlus = MVector(0.5, 0.5, 0.5);
    if (!attributes.baseSpace1stAxisMinus.isNull()) {
        // 公開Minusの方向距離を座標へ変換し、内部の原型は符号付き座標のまま扱う。
        settings.baseSpaceMinus.x = -MPlug(node, attributes.baseSpace1stAxisMinus).asMDistance(&status).asCentimeters();
        if (!status) return false;
        settings.baseSpacePlus.x = MPlug(node, attributes.baseSpace1stAxisPlus).asMDistance(&status).asCentimeters();
        if (!status) return false;
        settings.baseSpaceMinus.y = -MPlug(node, attributes.baseSpace2ndAxisMinus).asMDistance(&status).asCentimeters();
        if (!status) return false;
        settings.baseSpacePlus.y = MPlug(node, attributes.baseSpace2ndAxisPlus).asMDistance(&status).asCentimeters();
        if (!status) return false;
        settings.baseSpaceMinus.z = -MPlug(node, attributes.baseSpace3rdAxisMinus).asMDistance(&status).asCentimeters();
        if (!status) return false;
        settings.baseSpacePlus.z = MPlug(node, attributes.baseSpace3rdAxisPlus).asMDistance(&status).asCentimeters();
        if (!status) return false;
    }
    settings.baseSpaceFaceScale.fill(1.0);
    for (std::size_t index = 0; index < settings.baseSpaceFaceScale.size(); ++index) {
        const auto& attribute = attributes.baseSpaceFaceScale[index];
        if (attribute.isNull()) continue;
        settings.baseSpaceFaceScale[index] = MPlug(node, attribute).asDouble(&status);
        if (!status) return false;
    }
    if (!attributes.axisSwap.isNull()) {
        settings.axisSwap = MPlug(node, attributes.axisSwap).asBool(&status);
        if (!status) return false;
        settings.wide = MPlug(node, attributes.wide).asBool(&status);
        if (!status) return false;
        settings.templateLine = MPlug(node, attributes.templateLine).asBool(&status);
        if (!status) return false;
        settings.templateLineRate = std::clamp(MPlug(node, attributes.templateLineRate).asDouble(&status), 0.0, 1.0);
        if (!status) return false;
        settings.templateFill = MPlug(node, attributes.templateFill).asBool(&status);
        if (!status) return false;
        settings.templateLineInvert = MPlug(node, attributes.templateLineInvert).asBool(&status);
        if (!status) return false;
        settings.partTemplate = MPlug(node, attributes.partTemplate).asBool(&status);
        if (!status) return false;
        settings.finTemplate = MPlug(node, attributes.finTemplate).asBool(&status);
        if (!status) return false;
        settings.partHeightScale = MPlug(node, attributes.partHeightScale).asDouble(&status);
        if (!status) return false;
    }
    if (!attributes.fin.isNull()) {
        settings.fin = MPlug(node, attributes.fin).asBool(&status);
        if (!status) return false;
        settings.finType = MPlug(node, attributes.finType).asShort(&status);
        if (!status) return false;
        settings.finType = std::clamp<short>(settings.finType, 0, 1);
        settings.partFinHeight = MPlug(node, attributes.partFinHeight).asMDistance(&status).asCentimeters();
        if (!status) return false;
        settings.finWidthScale = MPlug(node, attributes.finWidthScale).asDouble(&status);
        if (!status) return false;
    }
    if (!attributes.part.isNull()) {
        settings.part = MPlug(node, attributes.part).asBool(&status);
        if (!status) return false;
        settings.partShape = std::clamp<short>(MPlug(node, attributes.partShape).asShort(&status), 0, 10);
        if (!status) return false;
        settings.partType = std::clamp<short>(MPlug(node, attributes.partType).asShort(&status), 0, 2);
        if (!status) return false;
    }
    if (!attributes.guideLine.isNull()) {
        settings.guideLine = MPlug(node, attributes.guideLine).asBool(&status);
        if (!status) return false;
        settings.guideLineTemplate = MPlug(node, attributes.guideLineTemplate).asBool(&status);
        if (!status) return false;
    }
    if (!attributes.wideWidth.isNull()) {
        settings.wideWidth = std::max(0.0,
            MPlug(node, attributes.wideWidth).asMDistance(&status).asCentimeters());
        if (!status) return false;
        settings.circleAngle = std::clamp(
            MPlug(node, attributes.circleAngle).asMAngle(&status).asRadians(), 0.0, 2.0 * kPi);
        if (!status) return false;
        settings.partOffsetAngle = (settings.circleAngle - kPi) / 2.0;
    }
    if (!attributes.fill.isNull()) {
        settings.fill = MPlug(node, attributes.fill).asBool(&status);
        if (!status) return false;
    }
    if (attributes.shape.isNull()) {
        settings.shape = cubePresetIndex();
    } else {
        settings.shape = std::clamp<short>(MPlug(node, attributes.shape).asShort(&status), 0, kPublicShapeCount - 1);
        if (!status) {
            return false;
        }
    }
    settings.firstAxis = MPlug(node, attributes.firstAxis).asShort(&status);
    if (!status) {
        return false;
    }
    settings.secondAxis = MPlug(node, attributes.secondAxis).asShort(&status);
    if (!status) {
        return false;
    }
    settings.rootSize = MPlug(node, attributes.rootSize).asDouble(&status);
    if (!status) {
        return false;
    }

    const MPlug translate(node, attributes.translate);
    settings.translate.x = translate.child(0).asMDistance(&status).asCentimeters();
    if (!status) {
        return false;
    }
    settings.translate.y = translate.child(1).asMDistance(&status).asCentimeters();
    if (!status) {
        return false;
    }
    settings.translate.z = translate.child(2).asMDistance(&status).asCentimeters();
    if (!status) {
        return false;
    }

    const MPlug rotate(node, attributes.rotate);
    settings.rotateAngles.x = rotate.child(0).asMAngle(&status).asRadians();
    if (!status) {
        return false;
    }
    settings.rotateAngles.y = rotate.child(1).asMAngle(&status).asRadians();
    if (!status) {
        return false;
    }
    settings.rotateAngles.z = rotate.child(2).asMAngle(&status).asRadians();
    if (!status) {
        return false;
    }

    const MPlug scale(node, attributes.scale);
    settings.scale.x = scale.child(0).asDouble(&status);
    if (!status) {
        return false;
    }
    settings.scale.y = scale.child(1).asDouble(&status);
    if (!status) {
        return false;
    }
    settings.scale.z = scale.child(2).asDouble(&status);
    if (!status) {
        return false;
    }

    const MPlug axisTranslate(node, attributes.axisTranslate);
    settings.axisTranslate.x =
        axisTranslate.child(0).asMDistance(&status).asCentimeters();
    if (!status) {
        return false;
    }
    settings.axisTranslate.y =
        axisTranslate.child(1).asMDistance(&status).asCentimeters();
    if (!status) {
        return false;
    }
    settings.axisTranslate.z =
        axisTranslate.child(2).asMDistance(&status).asCentimeters();
    if (!status) {
        return false;
    }

    const MPlug axisRotate(node, attributes.axisRotate);
    settings.axisRotateAngles.x =
        axisRotate.child(0).asMAngle(&status).asRadians();
    if (!status) {
        return false;
    }
    settings.axisRotateAngles.y =
        axisRotate.child(1).asMAngle(&status).asRadians();
    if (!status) {
        return false;
    }
    settings.axisRotateAngles.z =
        axisRotate.child(2).asMAngle(&status).asRadians();
    if (!status) {
        return false;
    }

    const MPlug axisScale(node, attributes.axisScale);
    settings.axisScale.x = axisScale.child(0).asDouble(&status);
    if (!status) {
        return false;
    }
    settings.axisScale.y = axisScale.child(1).asDouble(&status);
    if (!status) {
        return false;
    }
    settings.axisScale.z = axisScale.child(2).asDouble(&status);
    if (!status) {
        return false;
    }

    settings.size = MPlug(node, attributes.size).asDouble(&status);
    if (!status) {
        return false;
    }
    if (!attributes.partOffset.isNull()) {
        settings.partOffset = MPlug(node, attributes.partOffset).asMDistance(&status).asCentimeters();
        if (!status) return false;
        settings.partLengthScale = MPlug(node, attributes.partLengthScale).asDouble(&status);
        if (!status) return false;
        settings.partWidthScale = MPlug(node, attributes.partWidthScale).asDouble(&status);
        if (!status) return false;
        settings.partSize = MPlug(node, attributes.partSize).asDouble(&status);
        if (!status) return false;
        settings.partPrimarySizeScale = MPlug(node, attributes.partPrimarySizeScale).asDouble(&status);
        if (!status) return false;
        settings.partOtherSizeScale = MPlug(node, attributes.partOtherSizeScale).asDouble(&status);
        if (!status) return false;
    }
    if (attributes.showOffsetLine.isNull()) {
        settings.showOffsetLine = false;
        settings.offsetLineTemplate = false;
    } else {
        settings.showOffsetLine =
            MPlug(node, attributes.showOffsetLine).asBool(&status);
        if (!status) {
            return false;
        }
        settings.offsetLineTemplate =
            MPlug(node, attributes.offsetLineTemplate).asBool(&status);
    }
    if (!status) return false;
    normalizeShapeSettings(settings);
    return true;
}

bool readAnimationMatrix(const MObject& node, MMatrix& matrix) {
    MStatus status;
    const MObject data = MPlug(
        node, BdControllerShapeNode::shapeTransformMatrix
    ).asMObject(&status);
    if (!status) {
        return false;
    }
    MFnMatrixData matrixData(data, &status);
    if (!status) {
        return false;
    }
    matrix = matrixData.matrix(&status);
    return status == MS::kSuccess;
}

MPoint transformPoint(
    const MPoint& point,
    const ShapeTransform& transform
) {
    const ShapeSettings& settings = transform.settings;
    const MVector axisScaled(
        point.x * settings.size * settings.axisScale.x,
        point.y * settings.size * settings.axisScale.y,
        point.z * settings.size * settings.axisScale.z
    );
    const MVector axisLocal = axisScaled.rotateBy(transform.axisRotate) + settings.axisTranslate;
    const MVector oriented =
        transform.axisX * axisLocal.x +
        transform.axisY * axisLocal.y +
        transform.axisZ * axisLocal.z;
    const MVector scaled(
        oriented.x * settings.scale.x,
        oriented.y * settings.scale.y,
        oriented.z * settings.scale.z
    );
    const MVector rotated = scaled.rotateBy(transform.rotate);
    return MPoint(
        settings.rootSize * (settings.translate.x + rotated.x),
        settings.rootSize * (settings.translate.y + rotated.y),
        settings.rootSize * (settings.translate.z + rotated.z)
    );
}

bool hasOffsetLine(const MPoint& endpoint) {
    return endpoint.x != 0.0 || endpoint.y != 0.0 || endpoint.z != 0.0;
}

struct RawPoint {
    double x;
    double y;
    double z;
};

void appendPresetComponent(
    int primitive,
    const MVector& translate,
    const MVector& rotate,
    const MVector& scale,
    StrokeStyle style,
    const ShapeTransform& transform,
    Strokes& strokes,
    std::vector<StrokeStyle>& styles
);

#include "BdControllerShapePresets.inc"

void normalizeColorSettings(ShapeSettings& settings) {
    const short outline = outlinePresetIndex(settings.shape);
    if (!isColorOutline(outline)) return;

    for (auto& scale : settings.baseSpaceFaceScale) scale = std::abs(scale);
    settings.attachmentFirstAxis = settings.firstAxis;
    settings.attachmentSecondAxis = settings.secondAxis;
    settings.firstAxis = 0;
    settings.secondAxis = 2;
    settings.rotateAngles = MVector::zero;
    settings.axisRotateAngles = MVector::zero;
    settings.rootSize = std::abs(settings.rootSize);
    settings.size = std::abs(settings.size);
    settings.scale = MVector(
        std::abs(settings.scale.x), std::abs(settings.scale.y), std::abs(settings.scale.z)
    );
    settings.axisScale = MVector(
        std::abs(settings.axisScale.x), std::abs(settings.axisScale.y), std::abs(settings.axisScale.z)
    );
    if (settings.baseSpaceMinus.x > settings.baseSpacePlus.x) std::swap(settings.baseSpaceMinus.x, settings.baseSpacePlus.x);
    if (settings.baseSpaceMinus.y > settings.baseSpacePlus.y) std::swap(settings.baseSpaceMinus.y, settings.baseSpacePlus.y);
    if (settings.baseSpaceMinus.z > settings.baseSpacePlus.z) std::swap(settings.baseSpaceMinus.z, settings.baseSpacePlus.z);
}

MVector colorAttachmentVector(const MVector& vector, const ShapeSettings& settings) {
    if (!isColorOutline(outlinePresetIndex(settings.shape))) return vector;
    ShapeSettings orientation;
    orientation.firstAxis = settings.attachmentFirstAxis;
    orientation.secondAxis = settings.attachmentSecondAxis;
    const ShapeTransform frame(orientation);
    const MVector oriented = settings.axisSwap ? MVector(vector.y, vector.x, -vector.z) : vector;
    // 本体の固定フレーム内で付属形状だけを選択軸へ向ける。
    return frame.axisX * oriented.x + frame.axisY * oriented.y + frame.axisZ * oriented.z;
}

MPoint colorAttachmentPoint(const MPoint& point, const ShapeSettings& settings) {
    return MPoint::origin + colorAttachmentVector(point - MPoint::origin, settings);
}

void normalizeShapeSettings(ShapeSettings& settings) {
    normalizeColorSettings(settings);
    const short base = baseOutlineIndex(outlinePresetIndex(settings.shape));
    const short target = settings.wide ? wideOutlineIndex(base) : base;
    for (short index = 0; index < static_cast<short>(kPresetInfo.size()); ++index) {
        if (kPresetInfo[index].outlineIndex == target) {
            settings.shape = index;
            break;
        }
    }
    if (!settings.wide) settings.wideWidth = 0.0;
    const short outline = outlinePresetIndex(settings.shape);
    if (!isArcOutline(outline)) {
        settings.circleAngle = 2.0 * kPi;
        settings.partOffsetAngle = kPi / 2.0;
        if (settings.partType == 1 && settings.partPrimarySizeScale == 0.0 && settings.partOtherSizeScale == 0.0) {
            settings.part = false;
        }
    } else if (isWideArcOutline(outline) && settings.wideWidth <= 1e-12) {
        // 幅0は薄線版と同じ経路へ揃え、Partの接合と範囲にも幅を残さない。
        const short narrow = outline == 111 ? 27 : outline == 112 ? 120 : outline == 114 ? 113 : 121;
        for (short index = 0; index < static_cast<short>(kPresetInfo.size()); ++index) {
            if (kPresetInfo[index].outlineIndex == narrow) {
                settings.shape = index;
                break;
            }
        }
        settings.wideWidth = 0.0;
    }
}

#include "BdControllerShapeBaseSpace.inc"
#include "BdControllerShapeCapsuleBaseSpace.inc"
#include "BdControllerShapeBulkArrowBaseSpace.inc"
#include "BdControllerShapeArrowBaseSpace.inc"
#include "BdControllerShapeCage.inc"

void appendPresetComponent(
    int primitive,
    const MVector& translate,
    const MVector& rotate,
    const MVector& scale,
    StrokeStyle style,
    const ShapeTransform& transform,
    Strokes& strokes,
    std::vector<StrokeStyle>& styles
) {
    std::vector<RawPoint> generated;
    if (primitive == kCirclePrimitive || primitive == kSemicirclePrimitive) {
        const unsigned int segments = primitive == kCirclePrimitive
            ? kCircleSegments : kCircleSegments / 2;
        for (unsigned int index = 0; index <= segments; ++index) {
            const double angle = kPi * index / (kCircleSegments / 2);
            if (primitive == kCirclePrimitive) {
                generated.push_back({0.5 * std::sin(angle), -0.5 * std::cos(angle), 0.0});
            } else {
                generated.push_back({0.5 * std::cos(angle), 0.5 * std::sin(angle), 0.0});
            }
        }
    } else if (primitive == kGearPrimitive) {
        for (int tooth = 0; tooth < 8; ++tooth) {
            const double angle = -tooth * kPi / 4.0;
            for (const auto& point : {
                     RawPoint{-0.09, 0.35, 0.0},
                     RawPoint{-0.0675, 0.5, 0.0},
                     RawPoint{0.0675, 0.5, 0.0},
                     RawPoint{0.09, 0.35, 0.0},
                 }) {
                generated.push_back({
                    point.x * std::cos(angle) - point.y * std::sin(angle),
                    point.x * std::sin(angle) + point.y * std::cos(angle),
                    0.0,
                });
            }
        }
        generated.push_back(generated.front());
    }
    const auto& points = generated.empty() ? presetPrimitive(primitive) : generated;
    const MMatrix rotation = MEulerRotation(
        MAngle(rotate.x, MAngle::kDegrees).asRadians(),
        MAngle(rotate.y, MAngle::kDegrees).asRadians(),
        MAngle(rotate.z, MAngle::kDegrees).asRadians()
    ).asMatrix();
    Stroke stroke;
    for (const RawPoint& raw : points) {
        MPoint point(raw.x * scale.x, raw.y * scale.y, raw.z * scale.z);
        point = point * rotation + translate;
        stroke.append(transformPoint(MPoint(point.z, point.y, -point.x), transform));
    }
    if (stroke.length() >= 2) {
        strokes.push_back(std::move(stroke));
        styles.push_back(style);
    }
}

Strokes makeStrokes(
    const ShapeTransform& transform,
    std::vector<StrokeStyle>& styles
) {
    Strokes strokes;
    appendPresetGeometry(transform.settings.shape, transform, strokes, styles);
    if (transform.settings.fill && outlinePresetIndex(transform.settings.shape) == 36 &&
        !transform.settings.individualCylinder) {
        strokes.resize(2);
        styles.resize(2);
    }
    return strokes;
}

void appendFillTriangle(
    MPointArray& triangles,
    const ShapeTransform& transform,
    const MPoint& first,
    const MPoint& second,
    const MPoint& third
) {
    triangles.append(transformPoint(first, transform));
    triangles.append(transformPoint(second, transform));
    triangles.append(transformPoint(third, transform));
}

void appendFillQuad(
    MPointArray& triangles,
    const ShapeTransform& transform,
    const MPoint& first,
    const MPoint& second,
    const MPoint& third,
    const MPoint& fourth
) {
    appendFillTriangle(triangles, transform, first, second, third);
    appendFillTriangle(triangles, transform, first, third, fourth);
}

MPoint legacyPoint(const RawPoint& point) {
    return MPoint(point.z, point.y, -point.x);
}

void appendLegacyTriangle(
    MPointArray& triangles, const ShapeTransform& transform,
    const RawPoint& first, const RawPoint& second, const RawPoint& third
) {
    appendFillTriangle(
        triangles, transform, legacyPoint(first), legacyPoint(second),
        legacyPoint(third)
    );
}

void appendLegacyQuad(
    MPointArray& triangles, const ShapeTransform& transform,
    const RawPoint& first, const RawPoint& second,
    const RawPoint& third, const RawPoint& fourth
) {
    appendFillQuad(
        triangles, transform, legacyPoint(first), legacyPoint(second),
        legacyPoint(third), legacyPoint(fourth)
    );
}

void appendPlanarPolygon(
    MPointArray& triangles, const ShapeTransform& transform,
    std::vector<RawPoint> points, bool xzPlane = false
) {
    if (points.size() > 2 &&
        std::abs(points.front().x - points.back().x) < 1.0e-9 &&
        std::abs(points.front().y - points.back().y) < 1.0e-9 &&
        std::abs(points.front().z - points.back().z) < 1.0e-9) {
        points.pop_back();
    }
    if (points.size() < 3) return;
    const auto ordinate = [xzPlane](const RawPoint& point) {
        return xzPlane ? point.z : point.y;
    };
    const auto cross = [&](std::size_t a, std::size_t b, std::size_t c) {
        return (points[b].x - points[a].x) *
                   (ordinate(points[c]) - ordinate(points[a])) -
               (ordinate(points[b]) - ordinate(points[a])) *
                   (points[c].x - points[a].x);
    };
    double signedArea = 0.0;
    for (std::size_t index = 0; index < points.size(); ++index) {
        const RawPoint& first = points[index];
        const RawPoint& second = points[(index + 1) % points.size()];
        signedArea += first.x * ordinate(second) -
                      second.x * ordinate(first);
    }
    const double winding = signedArea >= 0.0 ? 1.0 : -1.0;
    std::vector<std::size_t> remaining;
    for (std::size_t index = 0; index < points.size(); ++index) {
        remaining.push_back(index);
    }
    while (remaining.size() > 3) {
        bool foundEar = false;
        for (std::size_t index = 0; index < remaining.size(); ++index) {
            const std::size_t prev =
                remaining[(index + remaining.size() - 1) % remaining.size()];
            const std::size_t current = remaining[index];
            const std::size_t next = remaining[(index + 1) % remaining.size()];
            const double area = winding * cross(prev, current, next);
            if (area <= 1.0e-10) continue;
            bool containsPoint = false;
            for (std::size_t candidate : remaining) {
                if (candidate == prev || candidate == current ||
                    candidate == next) continue;
                const double first = winding * cross(prev, current, candidate);
                const double second = winding * cross(current, next, candidate);
                const double third = winding * cross(next, prev, candidate);
                if (first >= -1.0e-10 && second >= -1.0e-10 &&
                    third >= -1.0e-10) {
                    containsPoint = true;
                    break;
                }
            }
            if (containsPoint) continue;
            appendLegacyTriangle(
                triangles, transform, points[prev], points[current],
                points[next]
            );
            remaining.erase(remaining.begin() + index);
            foundEar = true;
            break;
        }
        if (!foundEar) break;
    }
    if (remaining.size() == 3) {
        appendLegacyTriangle(
            triangles, transform, points[remaining[0]],
            points[remaining[1]], points[remaining[2]]
        );
    }
}

RawPoint rotatedPlanarPoint(const RawPoint& point, double angle) {
    return {
        point.x * std::cos(angle) - point.y * std::sin(angle),
        point.x * std::sin(angle) + point.y * std::cos(angle),
        point.z,
    };
}

void appendGearRing(
    MPointArray& triangles, const ShapeTransform& transform
) {
    std::vector<RawPoint> outer;
    std::vector<RawPoint> inner;
    std::vector<double> angles;
    for (int tooth = 0; tooth < 8; ++tooth) {
        const double rotation = -tooth * kPi / 4.0;
        for (const RawPoint& point : {
                 RawPoint{-0.09, 0.35, 0.0},
                 RawPoint{-0.0675, 0.5, 0.0},
                 RawPoint{0.0675, 0.5, 0.0},
                 RawPoint{0.09, 0.35, 0.0},
             }) {
            outer.push_back(rotatedPlanarPoint(point, rotation));
        }
    }
    for (unsigned int index = 0; index < kCircleSegments; ++index) {
        const double angle = 2.0 * kPi * index / kCircleSegments;
        inner.push_back({
            0.1375 * std::sin(angle),
            -0.1375 * std::cos(angle), 0.0
        });
    }
    for (const auto& polygon : {outer, inner}) {
        for (const RawPoint& point : polygon) {
            double angle = std::atan2(point.y, point.x);
            if (angle < 0.0) angle += 2.0 * kPi;
            angles.push_back(angle);
        }
    }
    std::sort(angles.begin(), angles.end());
    angles.erase(
        std::unique(angles.begin(), angles.end(),
            [](double a, double b) { return std::abs(a - b) < 1.0e-9; }),
        angles.end()
    );
    const auto onBoundary = [](const std::vector<RawPoint>& polygon,
                               double angle) {
        const double dx = std::cos(angle);
        const double dy = std::sin(angle);
        for (std::size_t index = 0; index < polygon.size(); ++index) {
            const RawPoint& a = polygon[index];
            const RawPoint& b = polygon[(index + 1) % polygon.size()];
            const double ex = b.x - a.x;
            const double ey = b.y - a.y;
            const double denominator = dx * ey - dy * ex;
            if (std::abs(denominator) < 1.0e-12) continue;
            const double distance = (a.x * ey - a.y * ex) / denominator;
            const double edgePosition = (a.x * dy - a.y * dx) / denominator;
            if (distance > 0.0 && edgePosition >= -1.0e-8 &&
                edgePosition <= 1.0 + 1.0e-8) {
                return RawPoint{distance * dx, distance * dy, 0.0};
            }
        }
        return RawPoint{0.0, 0.0, 0.0};
    };
    for (std::size_t index = 0; index < angles.size(); ++index) {
        const double first = angles[index];
        const double second = angles[(index + 1) % angles.size()];
        appendLegacyQuad(
            triangles, transform,
            onBoundary(outer, first), onBoundary(outer, second),
            onBoundary(inner, second), onBoundary(inner, first)
        );
    }
}

MPoint spherePoint(unsigned int latitude, unsigned int longitude) {
    const double polar = kPi * latitude / 16.0;
    const double azimuth = 2.0 * kPi * longitude / 32.0;
    return MPoint(
        0.5 * std::sin(polar) * std::cos(azimuth),
        0.5 * std::cos(polar),
        0.5 * std::sin(polar) * std::sin(azimuth)
    );
}

MPoint circlePointAtX(double x, unsigned int segment) {
    const double angle = 2.0 * kPi * segment / kCircleSegments;
    return MPoint(x, 0.5 * std::cos(angle), 0.5 * std::sin(angle));
}

void appendCubeFaceRect(
    MPointArray& triangles, const ShapeTransform& transform,
    unsigned int axis, double position,
    double minU, double minV, double maxU, double maxV
) {
    const MPoint first = cubeFacePoint(axis, position, minU, minV);
    const MPoint second = cubeFacePoint(axis, position, maxU, minV);
    const MPoint third = cubeFacePoint(axis, position, maxU, maxV);
    const MPoint fourth = cubeFacePoint(axis, position, minU, maxV);
    if (position > 0.0) {
        appendFillQuad(triangles, transform, first, second, third, fourth);
    } else {
        appendFillQuad(triangles, transform, fourth, third, second, first);
    }
}

void orientSolidFill(BdControllerShapeNode::Geometry::FillPart& part, const MPoint& inside) {
    part.singleSided = true;
    for (unsigned int i = 0; i + 2 < part.triangles.length(); i += 3) {
        const auto a = part.triangles[i];
        const auto b = part.triangles[i + 1];
        const auto c = part.triangles[i + 2];
        if (((b - a) ^ (c - a)) * (a - inside) < 0.0) {
            part.triangles[i + 1] = c;
            part.triangles[i + 2] = b;
        }
    }
}

void reverseSolidFillWinding(BdControllerShapeNode::Geometry& geometry) {
    for (auto& part : geometry.fillParts) {
        if (!part.singleSided) continue;
        for (unsigned int i = 0; i + 2 < part.triangles.length(); i += 3) {
            const auto point = part.triangles[i + 1];
            part.triangles[i + 1] = part.triangles[i + 2];
            part.triangles[i + 2] = point;
        }
    }
}

bool reversesSolidFillWinding(const ShapeTransform& transform) {
    const auto origin = transformPoint(MPoint::origin, transform);
    const auto x = transformPoint(MPoint(1, 0, 0), transform) - origin;
    const auto y = transformPoint(MPoint(0, 1, 0), transform) - origin;
    const auto z = transformPoint(MPoint(0, 0, 1), transform) - origin;
    return ((x ^ y) * z) < 0.0;
}

std::vector<BdControllerShapeNode::Geometry::FillPart> makeColorCubeFillParts(
    const ShapeTransform& transform, bool corner
) {
    std::vector<BdControllerShapeNode::Geometry::FillPart> parts;
    if (transform.settings.fill) {
        MPointArray triangles;
        for (unsigned int axis = 0; axis < 3; ++axis) {
            appendCubeFaceRect(triangles, transform, axis, -0.5,
                -0.5, -0.5, 0.5, 0.5);
            if (corner) {
                const double minU = colorCornerMinimum((axis + 1) % 3, transform.settings);
                const double minV = colorCornerMinimum((axis + 2) % 3, transform.settings);
                // Share every boundary vertex with the marker, without T-junctions.
                const std::array<MPoint, 6> boundary = {
                    cubeFacePoint(axis, 0.5, -0.5, -0.5),
                    cubeFacePoint(axis, 0.5, 0.5, -0.5),
                    cubeFacePoint(axis, 0.5, 0.5, minV),
                    cubeFacePoint(axis, 0.5, minU, minV),
                    cubeFacePoint(axis, 0.5, minU, 0.5),
                    cubeFacePoint(axis, 0.5, -0.5, 0.5),
                };
                for (const auto& face : {
                         std::array<unsigned int, 3>{0, 1, 3},
                         std::array<unsigned int, 3>{1, 2, 3},
                         std::array<unsigned int, 3>{0, 3, 5},
                         std::array<unsigned int, 3>{3, 4, 5},
                     }) {
                    appendFillTriangle(triangles, transform,
                        boundary[face[0]], boundary[face[1]], boundary[face[2]]);
                }
            } else {
                MPointArray axisTriangles;
                appendCubeFaceRect(axisTriangles, transform, axis, 0.5,
                    -0.5, -0.5, 0.5, 0.5);
                parts.push_back({std::move(axisTriangles), kAxisStyles[axis]});
            }
        }
        parts.push_back({std::move(triangles), StrokeStyle::Normal});
    }
    if (corner) {
        for (unsigned int axis = 0; axis < 3; ++axis) {
            MPointArray triangles;
            appendCubeFaceRect(triangles, transform, axis, 0.5,
                colorCornerMinimum((axis + 1) % 3, transform.settings),
                colorCornerMinimum((axis + 2) % 3, transform.settings), 0.5, 0.5);
            parts.push_back({std::move(triangles), kAxisStyles[axis], true});
        }
    }
    for (auto& part : parts) orientSolidFill(part, transformPoint(MPoint::origin, transform));
    return parts;
}

std::vector<BdControllerShapeNode::Geometry::FillPart> makeFillParts(
    const ShapeTransform& transform
) {
    const short outline = outlinePresetIndex(transform.settings.shape);
    if (outline == 50 || outline == 51) {
        return makeColorCubeFillParts(transform, outline == 51);
    }
    if (!transform.settings.fill) return {};
    if (hasCrossLineEndSolids(outline)) {
        if (transform.settings.partLengthScale == 0.0 || transform.settings.partWidthScale == 0.0 ||
            transform.settings.partHeightScale == 0.0 || transform.settings.partSize == 0.0) {
            return {};
        }
        ShapeSettings componentSettings;
        componentSettings.shape = crossLineEndSolidPreset(outline);
        componentSettings.fill = true;
        const auto componentParts = makeFillParts(ShapeTransform(componentSettings));
        MPointArray triangles;
        for (unsigned int axis = 0; axis < 3; ++axis) {
            for (double sign : {-1.0, 1.0}) {
                for (const auto& part : componentParts) {
                    for (unsigned int index = 0; index < part.triangles.length(); index += 3) {
                        const bool reversed = transform.settings.partLengthScale * transform.settings.partWidthScale *
                            transform.settings.partHeightScale * transform.settings.partSize < 0.0;
                        const unsigned int second = reversed ? 2 : 1;
                        const unsigned int third = reversed ? 1 : 2;
                        appendFillTriangle(triangles, transform,
                            crossLineEndSolidPoint(part.triangles[index], outline, axis, sign, transform.settings),
                            crossLineEndSolidPoint(part.triangles[index + second], outline, axis, sign, transform.settings),
                            crossLineEndSolidPoint(part.triangles[index + third], outline, axis, sign, transform.settings));
                    }
                }
            }
        }
        return {{std::move(triangles), StrokeStyle::Normal}};
    }
    MPointArray triangles;
    MPointArray templateTriangles;
    switch (outline) {
        case 62:  // Line1stWideArrowAtEnds
        case 63:  // Line2ndWideArrowAtEnds
        case 64:  // Line3rdWideArrowAtEnds
        case 65:  // CrossLine1st2ndWideArrowAtEnds
        case 66:  // CrossLine1st3rdWideArrowAtEnds
        case 67:  // CrossLine2nd3rdWideArrowAtEnds
        case 68:  // SemicircleWideArrowAtEnds
            for (const auto& face : wideEndArrowGeometry(outline, transform.settings).triangles) {
                appendFillTriangle(triangles, transform, face[0], face[1], face[2]);
            }
            break;
        case 54:  // Line1stArrowAtEnds
        case 55:  // Line2ndArrowAtEnds
        case 56:  // Line3rdArrowAtEnds
        case 57:  // CrossLine1st2ndArrowAtEnds
        case 58:  // CrossLine1st3rdArrowAtEnds
        case 59:  // CrossLine2nd3rdArrowAtEnds
        case 61:  // SemicircleArrowAtEnds
            if (transform.settings.partSize != 0.0 && transform.settings.partLengthScale != 0.0 &&
                transform.settings.partWidthScale != 0.0) {
                for (const auto& head : endArrowHeads(outline, transform.settings)) {
                    appendFillTriangle(triangles, transform, head[0], head[1], head[2]);
                }
            }
            break;
        case 0:  // Gear
            appendGearRing(triangles, transform);
            break;
        case 6:  // Triangle
        case 7:  // TriangleArrow3D
            appendFillTriangle(
                triangles, transform,
                MPoint(0.0, 0.5, 0.0),
                MPoint(0.0, -0.37, 0.5),
                MPoint(0.0, -0.37, -0.5)
            );
            if (outline == 7) {
                appendLegacyTriangle(triangles, transform,
                    {0.0, 0.5, 0.0}, {0.0, -0.37, 0.5},
                    {0.0, -0.37, 0.0});
            }
            break;
        case 8:  // Square
        case 9:   // SquareArrow2D
        case 10:  // SquareArrow3D
        case 11:  // SquareArrowCrossLine2D
        case 12:  // SquareArrowCrossLine3D
        case 13:  // SquareArrowCrossLineTemplate2D
        case 14:  // SquareArrowCrossLineTemplate3D
        case 15:  // SquareArrow4Way2D
        case 16:  // SquareArrow4Way3D
        case 17:  // SquareTemplateArrow4Way2D
        case 18:  // SquareTemplateArrow4Way3D
            if (outline == 17 || outline == 18) {
                appendPlanarPolygon(templateTriangles, transform,
                    presetPrimitive(7));
                for (int direction = 0; direction < 4; ++direction) {
                    const double angle = direction * kPi / 2.0;
                    const double halfWidth =
                        direction == 0 ? 0.072 : 0.036;
                    const double tip = direction == 0 ? 0.625 : 0.5625;
                    appendLegacyTriangle(triangles, transform,
                        rotatedPlanarPoint({-halfWidth, 0.5, 0.0}, angle),
                        rotatedPlanarPoint({0.0, tip, 0.0}, angle),
                        rotatedPlanarPoint({halfWidth, 0.5, 0.0}, angle));
                }
            } else if (outline == 15 || outline == 16) {
                appendPlanarPolygon(triangles, transform, presetPrimitive(13));
            } else if (outline == 8) {
                appendPlanarPolygon(triangles, transform, presetPrimitive(7));
            } else {
                appendPlanarPolygon(triangles, transform, presetPrimitive(8));
            }
            if (outline == 10 || outline == 12 || outline == 14) {
                appendLegacyTriangle(triangles, transform,
                    {0.0, 0.625, 0.0}, {0.0, 0.5, 0.0625},
                    {0.0, 0.5, 0.0});
            }
            if (outline == 16 || outline == 18) {
                for (int direction = 0; direction < 4; ++direction) {
                    const double angle = direction * kPi / 2.0;
                    const double tip = direction == 0 ? 0.625 : 0.5625;
                    const double height =
                        direction == 0 ? 0.0625 : 0.03125;
                    appendLegacyTriangle(triangles, transform,
                        rotatedPlanarPoint({0.0, tip, 0.0}, angle),
                        rotatedPlanarPoint({0.0, 0.5, height}, angle),
                        rotatedPlanarPoint({0.0, 0.5, 0.0}, angle));
                }
            }
            break;
        case 27:  // Circle
        case 28:  // CircleArrow2D
        case 29:  // CircleArrow3D
            if (outline == 28 || outline == 29) {
                std::vector<RawPoint> boundary;
                for (unsigned int index = 0; index < kCircleSegments;
                     ++index) {
                    if (index == 31) {
                        boundary.push_back({0.075, 0.495096189432, 0.0});
                        boundary.push_back({0.0, 0.625, 0.0});
                        boundary.push_back({-0.075, 0.495096189432, 0.0});
                    }
                    if (index >= 31 && index <= 33) continue;
                    const double angle = 2.0 * kPi * index / kCircleSegments;
                    boundary.push_back({
                        0.5 * std::sin(angle),
                        -0.5 * std::cos(angle), 0.0
                    });
                }
                appendPlanarPolygon(triangles, transform, std::move(boundary));
            } else {
                for (unsigned int index = 0; index < kCircleSegments;
                     ++index) {
                    appendFillTriangle(
                        triangles, transform, MPoint::origin,
                        circlePointAtX(0.0, index),
                        circlePointAtX(0.0, index + 1)
                    );
                }
            }
            if (outline == 29) {
                appendLegacyTriangle(triangles, transform,
                    {0.0, 0.625, 0.0},
                    {0.0, 0.5, 0.0625}, {0.0, 0.5, 0.0});
            }
            break;
        case 19:  // Cube
        case 20:  // CubeArrow2D
        case 21:  // CubeArrow3D
        case 22:  // CubeFin
        case 23:  // CubeFinArrow
            appendFillQuad(triangles, transform,
                MPoint(0.5, -0.5, -0.5), MPoint(0.5, 0.5, -0.5),
                MPoint(0.5, 0.5, 0.5), MPoint(0.5, -0.5, 0.5));
            appendFillQuad(triangles, transform,
                MPoint(-0.5, -0.5, 0.5), MPoint(-0.5, 0.5, 0.5),
                MPoint(-0.5, 0.5, -0.5), MPoint(-0.5, -0.5, -0.5));
            appendFillQuad(triangles, transform,
                MPoint(-0.5, 0.5, -0.5), MPoint(-0.5, 0.5, 0.5),
                MPoint(0.5, 0.5, 0.5), MPoint(0.5, 0.5, -0.5));
            appendFillQuad(triangles, transform,
                MPoint(-0.5, -0.5, 0.5), MPoint(-0.5, -0.5, -0.5),
                MPoint(0.5, -0.5, -0.5), MPoint(0.5, -0.5, 0.5));
            appendFillQuad(triangles, transform,
                MPoint(-0.5, -0.5, 0.5), MPoint(0.5, -0.5, 0.5),
                MPoint(0.5, 0.5, 0.5), MPoint(-0.5, 0.5, 0.5));
            appendFillQuad(triangles, transform,
                MPoint(0.5, -0.5, -0.5), MPoint(-0.5, -0.5, -0.5),
                MPoint(-0.5, 0.5, -0.5), MPoint(0.5, 0.5, -0.5));
            if (outline == 20 || outline == 21) {
                appendLegacyTriangle(triangles, transform,
                    {-0.072, 0.0, 0.5}, {0.0, 0.0, 0.625},
                    {0.072, 0.0, 0.5});
            }
            if (outline == 21) {
                appendLegacyTriangle(triangles, transform,
                    {0.0, 0.0, 0.625}, {0.0, 0.0625, 0.5},
                    {0.0, 0.0, 0.5});
            }
            if (outline == 22) {
                appendLegacyQuad(triangles, transform,
                    {0.0, 0.5, -0.5}, {0.0, 1.0, -0.5},
                    {0.0, 1.0, 0.5}, {0.0, 0.5, 0.5});
            }
            if (outline == 23) {
                appendLegacyTriangle(triangles, transform,
                    {0.0, 0.5, -0.5}, {0.0, 1.0, -0.5},
                    {0.0, 0.5, 0.5});
            }
            break;
        case 24: {  // Octahedron
        case 25:  // OctahedronArrow
        case 26:  // OctahedronArrowFin
            const std::array<MPoint, 4> equator = {
                MPoint(0.0, 0.5, 0.0), MPoint(0.0, 0.0, 0.5),
                MPoint(0.0, -0.5, 0.0), MPoint(0.0, 0.0, -0.5)
            };
            for (std::size_t index = 0; index < equator.size(); ++index) {
                const MPoint& first = equator[index];
                const MPoint& second = equator[(index + 1) % equator.size()];
                appendFillTriangle(triangles, transform,
                    MPoint(0.5, 0.0, 0.0),
                    first, second);
                appendFillTriangle(triangles, transform,
                    MPoint(-0.5, 0.0, 0.0), second, first);
            }
            if (outline == 26) {
                appendLegacyTriangle(triangles, transform,
                    {0.0, 0.0, -0.5}, {0.0, 0.5, 0.0},
                    {0.0, 0.5, -0.5});
                appendLegacyTriangle(triangles, transform,
                    {0.0, 0.5, 0.0}, {0.0, 0.0, 0.5},
                    {0.0, 0.5, 0.5});
            }
            break;
        }
        case 30:  // Semicircle
        case 31:  // SemicircleArrow2D
        case 32:  // SemicircleArrow3D
            {
                std::vector<RawPoint> boundary;
                for (unsigned int index = 0;
                     index <= kCircleSegments / 2; ++index) {
                    if ((outline == 31 || outline == 32) && index == 15) {
                        boundary.push_back({0.075, 0.495096189432, 0.0});
                        boundary.push_back({0.0, 0.625, 0.0});
                        boundary.push_back({-0.075, 0.495096189432, 0.0});
                    }
                    if ((outline == 31 || outline == 32) &&
                        index >= 15 && index <= 17) continue;
                    const double angle = 2.0 * kPi * index /
                                         kCircleSegments;
                    boundary.push_back({
                        0.5 * std::cos(angle),
                        0.5 * std::sin(angle), 0.0
                    });
                }
                appendPlanarPolygon(triangles, transform, std::move(boundary));
            }
            if (outline == 32) {
                appendLegacyTriangle(triangles, transform,
                    {0.0, 0.625, 0.0},
                    {0.0, 0.5, 0.0625}, {0.0, 0.5, 0.0});
            }
            break;
        case 33:  // Sphere
        case 34:  // SphereArrow2D
        case 35:  // SphereArrow3D
        case 46:  // ColorSphere
        case 47:  // ColorSphereCrossLine
        case 48:  // ColorSphereArrow2D
        case 49:  // ColorSphereArrow3D
            for (unsigned int latitude = 0; latitude < 16; ++latitude) {
                for (unsigned int longitude = 0; longitude < 32; ++longitude) {
                    const MPoint upperLeft = spherePoint(latitude, longitude);
                    const MPoint upperRight = spherePoint(latitude, longitude + 1);
                    const MPoint lowerLeft = spherePoint(latitude + 1, longitude);
                    const MPoint lowerRight = spherePoint(latitude + 1, longitude + 1);
                    if (latitude == 0) {
                        appendFillTriangle(triangles, transform,
                            upperLeft, lowerRight, lowerLeft);
                    } else if (latitude == 15) {
                        appendFillTriangle(triangles, transform,
                            upperLeft, upperRight, lowerLeft);
                    } else {
                        appendFillTriangle(triangles, transform,
                            upperLeft, upperRight, lowerLeft);
                        appendFillTriangle(triangles, transform,
                            upperRight, lowerRight, lowerLeft);
                    }
                }
            }
            if (outline == 34 || outline == 35 ||
                outline == 48 || outline == 49) {
                appendLegacyTriangle(triangles, transform,
                    {-0.075, 0.0, 0.495096189432},
                    {0.0, 0.0, 0.625},
                    {0.075, 0.0, 0.495096189432});
            }
            if (outline == 35 || outline == 49) {
                appendLegacyTriangle(triangles, transform,
                    {0.0, 0.0, 0.625},
                    {0.0, 0.0625, 0.5}, {0.0, 0.0, 0.5});
            }
            break;
        case 36:  // Cylinder
        case 37:  // CylinderFin
        case 38:  // CylinderFinArrow
            for (unsigned int index = 0; index < kCircleSegments; ++index) {
                const MPoint lower = circlePointAtX(-0.5, index);
                const MPoint lowerNext = circlePointAtX(-0.5, index + 1);
                const MPoint upper = circlePointAtX(0.5, index);
                const MPoint upperNext = circlePointAtX(0.5, index + 1);
                appendFillQuad(triangles, transform,
                    lower, lowerNext, upperNext, upper);
                appendFillTriangle(triangles, transform,
                    MPoint(0.5, 0.0, 0.0), upper, upperNext);
                appendFillTriangle(triangles, transform,
                    MPoint(-0.5, 0.0, 0.0), lowerNext, lower);
            }
            if (outline == 37) {
                appendLegacyQuad(triangles, transform,
                    {0.0, 0.5, 0.5}, {0.0, 1.0, 0.5},
                    {0.0, 1.0, -0.5}, {0.0, 0.5, -0.5});
            }
            if (outline == 38) {
                appendLegacyTriangle(triangles, transform,
                    {0.0, 0.5, -0.5}, {0.0, 1.0, -0.5},
                    {0.0, 0.5, 0.5});
            }
            break;
        case 39:  // Arrow
        case 40:  // ArrowFin
            appendPlanarPolygon(triangles, transform, presetPrimitive(33), true);
            if (outline == 40) {
                appendLegacyQuad(triangles, transform,
                    {0.0, 0.0, 0.5}, {0.0, 0.5, -0.25},
                    {0.0, 0.25, -0.5}, {0.0, 0.0, -0.25});
            }
            break;
        case 41: {  // Pyramid
        case 42:  // PyramidFin
            const std::array<MPoint, 4> base = {
                MPoint(-0.5, 0.5, -0.5), MPoint(-0.5, 0.5, 0.5),
                MPoint(-0.5, -0.5, 0.5), MPoint(-0.5, -0.5, -0.5)
            };
            for (std::size_t index = 0; index < base.size(); ++index) {
                appendFillTriangle(triangles, transform,
                    MPoint(0.5, 0.0, 0.0), base[index],
                    base[(index + 1) % base.size()]);
            }
            appendFillQuad(triangles, transform,
                base[0], base[3], base[2], base[1]);
            if (outline == 42) {
                appendLegacyTriangle(triangles, transform,
                    {0.0, 0.0, 0.5}, {0.0, 0.5, 0.5},
                    {0.0, 0.5, -0.5});
            }
            break;
        }
        case 43:  // Cone
        case 44:  // ConeFin
            for (unsigned int index = 0; index < kCircleSegments; ++index) {
                const MPoint first = circlePointAtX(-0.5, index);
                const MPoint second = circlePointAtX(-0.5, index + 1);
                appendFillTriangle(triangles, transform,
                    MPoint(0.5, 0.0, 0.0), first, second);
                appendFillTriangle(triangles, transform,
                    MPoint(-0.5, 0.0, 0.0), second, first);
            }
            if (outline == 44) {
                appendLegacyTriangle(triangles, transform,
                    {0.0, 0.0, 0.5}, {0.0, 0.5, 0.5},
                    {0.0, 0.5, -0.5});
            }
            break;
        default:
            break;
    }
    std::vector<BdControllerShapeNode::Geometry::FillPart> parts;
    if (triangles.length() != 0) {
        parts.push_back({std::move(triangles), StrokeStyle::Normal});
    }
    if (templateTriangles.length() != 0) {
        parts.push_back({std::move(templateTriangles), StrokeStyle::Template});
    }
    if (outline == 19 || outline == 24 || outline == 25 || outline == 33 ||
        outline == 36 || outline == 41 || outline == 43 || outline == 46 || outline == 47) {
        for (auto& part : parts) orientSolidFill(part, transformPoint(MPoint::origin, transform));
    }
    return parts;
}

#include "BdControllerShapeParts.inc"
#include "BdControllerShapeCapsule.inc"
#include "BdControllerShapeBulkArrow.inc"

MBoundingBox boundsForGeometry(
    const Strokes& strokes,
    const std::vector<BdControllerShapeNode::Geometry::FillPart>& fillParts
) {
    MBoundingBox box;
    bool hasPoint = false;
    for (const Stroke& stroke : strokes) {
        for (unsigned int index = 0; index < stroke.length(); ++index) {
            box.expand(stroke[index]);
            hasPoint = true;
        }
    }
    for (const auto& part : fillParts) {
        for (unsigned int index = 0; index < part.triangles.length(); ++index) {
            box.expand(part.triangles[index]);
            hasPoint = true;
        }
    }
    if (!hasPoint) {
        return MBoundingBox(MPoint::origin, MPoint::origin);
    }
    return box;
}

#include "BdControllerShapeOptions.inc"
#include "BdControllerShapeArrowOptions.inc"
#include "BdControllerShapeTemplate.inc"
#include "BdControllerShapeFin.inc"
#include "BdControllerShapeGuide.inc"

PartGeometry bodyTemplateReference(const ShapeSettings& settings) {
    ShapeSettings source = settings;
    source.shape = partPreset(baseOutlineIndex(outlinePresetIndex(settings.shape)));
    source.axisSwap = source.wide = source.templateLine = source.templateFill = false;
    source.fill = false;
    source.part = source.fin = source.guideLine = false;
    const ShapeTransform transform(source);
    PartGeometry reference;
    if (!makeAdjustedPartGeometry(source, reference)) {
        reference.strokes = makeStrokes(transform, reference.strokeStyles);
        reference.fillParts = makeFillParts(transform);
    }
    return reference;
}

std::vector<OptionClipVolume> templatePartProtection(const ShapeSettings& settings) {
    const short outline = outlinePresetIndex(settings.shape);
    if (!settings.part || !optionPartSupported(outline)) return {};
    const short base = crossCircleBaseOutline(outline);
    if (base < 0) return optionPartClipVolumes(settings, true);
    ShapeSettings first = settings;
    first.shape = partPreset(base);
    ShapeSettings second = first;
    second.part = settings.part && settings.partType == 1;
    second.baseSpaceCrossPlane = !first.baseSpaceCrossPlane;
    const double crossHalfWidth = crossAxialHalfWidth(settings);
    if (outline == 115 && crossHalfWidth > 1e-12 && crossHalfWidth < 0.5 - 1e-12) {
        const double sweep = std::clamp(settings.circleAngle, 0.0, 2.0 * kPi);
        const double alpha = std::asin(crossHalfWidth * 2.0);
        first.crossAxialJoinTop = second.crossAxialJoinTop = sweep >= 2.0 * alpha - 1e-12 &&
            !crossAxialSolidTouchesJoin(first, true) && !crossAxialSolidTouchesJoin(second, true);
        first.crossAxialJoinBottom = second.crossAxialJoinBottom = sweep >= 2.0 * kPi - 1e-12 &&
            !crossAxialSolidTouchesJoin(first, false) && !crossAxialSolidTouchesJoin(second, false);
    }
    auto volumes = optionPartClipVolumes(first, true);
    auto other = crossCircleClipVolumes(optionPartClipVolumes(second, true));
    volumes.insert(volumes.end(), other.begin(), other.end());
    return volumes;
}

ShapeSettings untransformedShapeSettings(const ShapeSettings& settings) {
    ShapeSettings source = settings;
    source.firstAxis = 0;
    source.secondAxis = 2;
    source.rootSize = source.size = 1.0;
    source.translate = source.rotateAngles = source.axisTranslate = source.axisRotateAngles = MVector::zero;
    source.scale = source.axisScale = MVector(1, 1, 1);
    return source;
}

#include "BdControllerShapeBaseSpaceSingular.inc"

std::shared_ptr<const BdControllerShapeNode::Geometry> makeBaseGeometry(const ShapeSettings& settings);

bool preserveUnusedBaseSpaceAxes(const ShapeSettings& settings, ShapeSettings& effective) {
    ShapeSettings reference = untransformedShapeSettings(settings);
    reference.part = reference.fin = reference.showOffsetLine = false;
    reference.wide = false;
    normalizeShapeSettings(reference);
    reference.baseSpaceMinus = MVector(-0.5, -0.5, -0.5);
    reference.baseSpacePlus = MVector(0.5, 0.5, 0.5);
    const auto body = makeBaseGeometry(reference);
    const auto span = settings.baseSpacePlus - settings.baseSpaceMinus;
    const auto center = (settings.baseSpaceMinus + settings.baseSpacePlus) * 0.5;
    bool changed = false;
    for (unsigned int axis = 0; axis < 3; ++axis) {
        if (span[axis] != 0.0) continue;
        bool unused = true;
        for (const auto& stroke : body->strokes) for (const auto& point : stroke) {
            if (point[axis] != 0.0) unused = false;
        }
        for (const auto& part : body->fillParts) for (const auto& point : part.triangles) {
            if (point[axis] != 0.0) unused = false;
        }
        if (unused && center[axis] - 0.5 != center[axis] + 0.5) {
            effective.baseSpaceMinus[axis] = center[axis] - 0.5;
            effective.baseSpacePlus[axis] = center[axis] + 0.5;
            changed = true;
        }
    }
    return changed;
}

std::shared_ptr<const BdControllerShapeNode::Geometry> makeSingularBaseGeometry(const ShapeSettings& settings) {
    ShapeSettings source = untransformedShapeSettings(settings);
    ShapeSettings body = source;
    body.part = body.fin = false;
    body.baseSpaceBodyPart = settings.part;
    auto result = std::make_shared<BdControllerShapeNode::Geometry>(*makeBaseGeometry(body));
    appendSingularBaseSpaceAttachments(source, *result);
    const ShapeTransform transform(settings);
    for (auto& stroke : result->strokes) for (auto& point : stroke) point = transformPoint(point, transform);
    for (auto& part : result->fillParts) for (auto& point : part.triangles) point = transformPoint(point, transform);
    if (reversesSolidFillWinding(transform)) reverseSolidFillWinding(*result);
    result->bounds = boundsForGeometry(result->strokes, result->fillParts);
    result->offsetLine.clear();
    result->offsetLineEndpoint = transformPoint(baseSpacePoint(MPoint::origin, settings), transform);
    if (settings.showOffsetLine && hasOffsetLine(result->offsetLineEndpoint)) {
        result->offsetLine.append(MPoint::origin);
        result->offsetLine.append(result->offsetLineEndpoint);
        result->bounds.expand(MPoint::origin);
        result->bounds.expand(result->offsetLineEndpoint);
    }
    if (settings.fill) {
        ShapeSettings wireframe = settings;
        wireframe.fill = false;
        result->wireframeGeometry = makeBaseGeometry(wireframe);
    }
    return result;
}

#include "BdControllerShapeArrowGeometry.inc"
#include "BdControllerShapeCageBody.inc"
#include "BdControllerShapeCageArc.inc"
#include "BdControllerShapeCageWide.inc"
#include "BdControllerShapeCageTemplate.inc"
#include "BdControllerShapeCageAttachments.inc"
#include "BdControllerShapeCageGeometry.inc"

std::shared_ptr<const BdControllerShapeNode::Geometry> makeBaseGeometry(
    const ShapeSettings& settings
) {
    if (isCapsuleBody(settings) || isCenteredArrowBody(settings) ||
        outlinePresetIndex(settings.shape) == kDiamondArrowAxialOutline ||
        hasCageMapping(settings) || useCagePartGeometry(settings)) return makeCageGeometry(settings);
    if (isArrowBody(settings)) return makeArrowBaseGeometry(settings);
    if (settings.wide && hasSingularBaseSpace(settings)) {
        ShapeSettings effective = settings;
        if (preserveUnusedBaseSpaceAxes(settings, effective)) return makeBaseGeometry(effective);
    }
    if (hasSingularBaseSpace(settings) &&
        ((settings.part && optionPartSupported(outlinePresetIndex(settings.shape))) ||
            (settings.fin && !isArcOutline(outlinePresetIndex(settings.shape)) && partFinHeight(settings) != 0.0))) {
        ShapeSettings effective = settings;
        // 本体に厚みがない軸は、付属物だけが使う寸法を潰す必要がない。
        if (preserveUnusedBaseSpaceAxes(settings, effective)) return makeBaseGeometry(effective);
        return makeSingularBaseGeometry(settings);
    }
    const ShapeTransform transform(settings);
    auto result = std::make_shared<BdControllerShapeNode::Geometry>();
    const bool withFin = settings.fin && !isArcOutline(outlinePresetIndex(settings.shape)) &&
        partFinHeight(settings) != 0.0;
    const bool referenceGeometry = (settings.guideLine && isGuideShape(outlinePresetIndex(settings.shape))) ||
        withFin || optionPartSupported(outlinePresetIndex(settings.shape)) ||
        hasLegacyPlanarOrientation(outlinePresetIndex(settings.shape)) || settings.axisSwap ||
        settings.wide || settings.templateLine || settings.templateFill || hasBaseSpaceMapping(settings);
    ShapeSettings source = settings;
    if (referenceGeometry) {
        source = untransformedShapeSettings(settings);
    }
    const ShapeTransform sourceTransform = referenceGeometry ? ShapeTransform(source) : transform;
    GuideBodyGeometry guideBody;
    const bool optionGeometry = makeOptionShapeGeometry(source, *result, source.guideLine ? &guideBody : nullptr);
    if (optionGeometry || makeAdjustedPartGeometry(source, *result)) {
        for (auto& stroke : result->strokes) {
            for (unsigned int i = 0; i < stroke.length(); ++i) stroke[i] = transformPoint(stroke[i], sourceTransform);
        }
        for (auto& part : result->fillParts) {
            for (unsigned int i = 0; i < part.triangles.length(); ++i) part.triangles[i] = transformPoint(part.triangles[i], sourceTransform);
        }
        if (reversesSolidFillWinding(sourceTransform)) reverseSolidFillWinding(*result);
    } else {
        result->strokes = makeStrokes(sourceTransform, result->strokeStyles);
        result->fillParts = makeFillParts(sourceTransform);
    }
    if (!optionGeometry) {
        applyGenericWideBody(source, *result);
        omitCrossLineFilledOutline(source.fill && source.crossLineBodyFacesOnly, *result);
    }
    if (source.templateLine || source.templateFill || source.partTemplate) {
        ShapeSettings templateSettings = source;
        templateSettings.part = source.part || source.baseSpaceBodyPart;
        applyBodyTemplate(templateSettings, *result, bodyTemplateReference(source), templatePartProtection(source));
    }
    if (withFin) {
        const auto bodyFills = result->fillParts;
        appendShapeFin(source, *result);
        const bool trimmedEnds = source.part && optionPartSupported(outlinePresetIndex(source.shape));
        // 端形状は線と面を既に同じ境界で切っているため、面の差分を繰り返さない。
        if (source.fill && !trimmedEnds) removeFinFillOverlaps(*result, bodyFills);
    }
    appendShapeGuide(source, *result, guideBody);
    if (referenceGeometry) {
        // 本体・部品・Fin・ガイドの姿勢を揃え、軸指定の変形とOffsetはその外側へ適用する。
        for (auto& stroke : result->strokes) {
            for (unsigned int i = 0; i < stroke.length(); ++i) {
                stroke[i] = transformPoint(baseSpacePoint(presetOrientedPoint(stroke[i], settings.shape,
                    settings.axisSwap && !isColorOutline(outlinePresetIndex(settings.shape))), settings), transform);
            }
        }
        for (auto& part : result->fillParts) {
            for (unsigned int i = 0; i < part.triangles.length(); ++i) {
                part.triangles[i] = transformPoint(baseSpacePoint(presetOrientedPoint(part.triangles[i], settings.shape,
                    settings.axisSwap && !isColorOutline(outlinePresetIndex(settings.shape))), settings), transform);
            }
        }
        const auto span = settings.baseSpacePlus - settings.baseSpaceMinus;
        if (reversesSolidFillWinding(transform) != (span.x * span.y * span.z < 0.0)) reverseSolidFillWinding(*result);
    }
    result->bounds = boundsForGeometry(result->strokes, result->fillParts);
    result->offsetLineTemplate = settings.offsetLineTemplate;
    result->offsetLineEndpoint = transformPoint(baseSpacePoint(MPoint::origin, settings), transform);
    if (settings.showOffsetLine && hasOffsetLine(result->offsetLineEndpoint)) {
        result->offsetLine.append(MPoint::origin);
        result->offsetLine.append(result->offsetLineEndpoint);
        result->bounds.expand(MPoint::origin);
        result->bounds.expand(result->offsetLineEndpoint);
    }
    const short outline = outlinePresetIndex(settings.shape);
    const bool arrowLines = settings.part && settings.partShape <= 1 &&
        (outline == 1 || outline == 4 || outline == 5 || outline == 45 ||
         outline == 52 || outline == 53 || outline == 108 || outline == 109 ||
         (isArcOutline(outline) && !isWideArcOutline(outline)));
    if (settings.fill && (arrowLines || (outline == 36 && !settings.individualCylinder) ||
        (settings.part && outline == 116))) {
        ShapeSettings wireframe = settings;
        wireframe.fill = false;
        result->wireframeGeometry = makeBaseGeometry(wireframe);
    }
    return result;
}

#include "BdControllerShapeDrawGeometry.inc"

MBoundingBox centeredShapeBounds(const BdControllerShapeNode::Geometry& geometry) {
    // 共通の移動は寸法を変えないため、既に生成した本体から中央範囲を求める。
    const MBoundingBox bounds = boundsForGeometry(geometry.strokes, geometry.fillParts);
    const MPoint minimum = bounds.min();
    const MPoint maximum = bounds.max();
    const MPoint halfSize(
        (maximum.x - minimum.x) * 0.5,
        (maximum.y - minimum.y) * 0.5,
        (maximum.z - minimum.z) * 0.5
    );
    return MBoundingBox(
        MPoint(-halfSize.x, -halfSize.y, -halfSize.z),
        halfSize
    );
}

std::array<MPoint, 8> boundsCorners(const MBoundingBox& bounds) {
    const MPoint minimum = bounds.min();
    const MPoint maximum = bounds.max();
    return {
        MPoint(minimum.x, minimum.y, minimum.z),
        MPoint(maximum.x, minimum.y, minimum.z),
        MPoint(maximum.x, maximum.y, minimum.z),
        MPoint(minimum.x, maximum.y, minimum.z),
        MPoint(minimum.x, minimum.y, maximum.z),
        MPoint(maximum.x, minimum.y, maximum.z),
        MPoint(maximum.x, maximum.y, maximum.z),
        MPoint(minimum.x, maximum.y, maximum.z),
    };
}

MBoundingBox transformBounds(
    const MBoundingBox& bounds, const MMatrix& matrix
) {
    MBoundingBox result;
    for (const MPoint& corner : boundsCorners(bounds)) {
        result.expand(corner * matrix);
    }
    return result;
}

Strokes boundsStrokes(const MBoundingBox& bounds) {
    const auto corners = boundsCorners(bounds);
    constexpr std::array<std::array<int, 2>, 12> edges = {{
        {{0, 1}}, {{1, 2}}, {{2, 3}}, {{3, 0}},
        {{4, 5}}, {{5, 6}}, {{6, 7}}, {{7, 4}},
        {{0, 4}}, {{1, 5}}, {{2, 6}}, {{3, 7}},
    }};
    Strokes strokes;
    for (const auto& edge : edges) {
        const MPoint& start = corners[edge[0]];
        const MPoint& end = corners[edge[1]];
        if (start == end) {
            continue;
        }
        bool duplicate = false;
        for (const Stroke& existing : strokes) {
            if ((existing[0] == start && existing[1] == end) ||
                (existing[0] == end && existing[1] == start)) {
                duplicate = true;
                break;
            }
        }
        if (duplicate) {
            continue;
        }
        Stroke stroke;
        stroke.append(start);
        stroke.append(end);
        strokes.push_back(std::move(stroke));
    }
    return strokes;
}

bool isShapeAttribute(const MObject& attribute) {
    const auto attributes = shapeAttributes();
    for (const auto& parent : attributes.baseSpaceFaceScaleParents) if (parent == attribute) return true;
    for (const auto& child : attributes.baseSpaceFaceScale) if (child == attribute) return true;
    for (const MObject& shapeAttribute : {
             BdControllerShapeNode::shape,
             BdControllerShapeNode::shapeAxisSwap,
             BdControllerShapeNode::shapeWide,
             BdControllerShapeNode::shapeTemplateLine,
             BdControllerShapeNode::shapeTemplateLineRate,
             BdControllerShapeNode::shapeTemplateLineInvert,
             BdControllerShapeNode::shapeTemplateFill,
             BdControllerShapeNode::shapePartTemplate,
             BdControllerShapeNode::shapeFinTemplate,
             BdControllerShapeNode::shapeWideWidth,
             BdControllerShapeNode::shapeArcAngle,
             BdControllerShapeNode::shapePart,
             BdControllerShapeNode::shapePartShape,
             BdControllerShapeNode::shapePartType,
             BdControllerShapeNode::shapeFill,
             BdControllerShapeNode::shapeFin,
             BdControllerShapeNode::shapeFinType,
             BdControllerShapeNode::shapeFinWidthScale,
             BdControllerShapeNode::shapeGuideLine,
             BdControllerShapeNode::shapeGuideLineTemplate,
             BdControllerShapeNode::shape1stAxis,
             BdControllerShapeNode::shape2ndAxis,
             BdControllerShapeNode::shapeRootSize,
             BdControllerShapeNode::shapeTranslate,
             BdControllerShapeNode::shapeTranslateX,
             BdControllerShapeNode::shapeTranslateY,
             BdControllerShapeNode::shapeTranslateZ,
             BdControllerShapeNode::shapeRotate,
             BdControllerShapeNode::shapeRotateX,
             BdControllerShapeNode::shapeRotateY,
             BdControllerShapeNode::shapeRotateZ,
             BdControllerShapeNode::shapeScale,
             BdControllerShapeNode::shapeScaleX,
             BdControllerShapeNode::shapeScaleY,
             BdControllerShapeNode::shapeScaleZ,
             BdControllerShapeNode::shapeAxisTranslate,
             BdControllerShapeNode::shapeAxisTranslateX,
             BdControllerShapeNode::shapeAxisTranslateY,
             BdControllerShapeNode::shapeAxisTranslateZ,
             BdControllerShapeNode::shapeAxisRotate,
             BdControllerShapeNode::shapeAxisRotateX,
             BdControllerShapeNode::shapeAxisRotateY,
             BdControllerShapeNode::shapeAxisRotateZ,
             BdControllerShapeNode::shapeAxisScale,
             BdControllerShapeNode::shapeAxisScaleX,
             BdControllerShapeNode::shapeAxisScaleY,
             BdControllerShapeNode::shapeAxisScaleZ,
             BdControllerShapeNode::shapeSize,
             BdControllerShapeNode::shapeFaceOffset1N,
             BdControllerShapeNode::shapeFaceOffset1P,
             BdControllerShapeNode::shapeFaceOffset2N,
             BdControllerShapeNode::shapeFaceOffset2P,
             BdControllerShapeNode::shapeFaceOffset3N,
             BdControllerShapeNode::shapeFaceOffset3P,
             BdControllerShapeNode::shapePartOffset,
             BdControllerShapeNode::shapeFinHeight,
             BdControllerShapeNode::shapePartLengthScale,
             BdControllerShapeNode::shapePartWidthScale,
             BdControllerShapeNode::shapePartHeightScale,
             BdControllerShapeNode::shapePartSize,
             BdControllerShapeNode::shapePartPrimarySize,
             BdControllerShapeNode::shapePartOtherSize,
             BdControllerShapeNode::shapeOffsetLine,
             BdControllerShapeNode::shapeOffsetLineTemplate,
         }) {
        if (attribute == shapeAttribute) {
            return true;
        }
    }
    return false;
}

bool isBoundsAttribute(const MObject& attribute) {
    if (attribute == BdControllerShapeNode::boundsMode ||
        attribute == BdControllerShapeNode::showBoundsPreview) return true;
    const auto attributes = customBoundsAttributes();
    return std::find(attributes.begin(), attributes.end(), attribute) != attributes.end();
}

bool isDisplayAttribute(const MObject& attribute) {
    return attribute == BdControllerShapeNode::shapeLineWidth ||
        attribute == BdControllerShapeNode::shapeLineTransparency ||
        attribute == BdControllerShapeNode::shapeFillTransparency ||
        attribute == BdControllerShapeNode::shapeDrawOnTop;
}

bool hasIncomingConnection(const MPlug& plug) {
    if (plug.isDestination()) {
        return true;
    }
    for (unsigned int child = 0; child < plug.numChildren(); ++child) {
        if (hasIncomingConnection(plug.child(child))) {
            return true;
        }
    }
    return false;
}

bool hasConnectedBoundsInput(const MObject& node, short mode) {
    if (hasIncomingConnection(MPlug(node, BdControllerShapeNode::boundsMode)) ||
        hasIncomingConnection(MPlug(node, BdControllerShapeNode::showBoundsPreview))) return true;
    if (mode == 2) for (const auto& attribute : customBoundsAttributes()) {
        if (hasIncomingConnection(MPlug(node, attribute))) return true;
    }
    return false;
}

const BdControllerShapeNode* controllerShapeNode(
    const MObject& object
) {
    MStatus status;
    MFnDependencyNode dependencyNode(object, &status);
    if (!status) {
        return nullptr;
    }
    MPxNode* userNode = dependencyNode.userNode(&status);
    if (!status || !userNode) {
        return nullptr;
    }
    return static_cast<const BdControllerShapeNode*>(userNode);
}

std::shared_ptr<const BdControllerShapeNode::Geometry> nodeGeometry(
    const MObject& object
) {
    const auto* node = controllerShapeNode(object);
    return node ? node->geometry() : nullptr;
}

MBoundingBox nodeBounds(const MObject& node) {
    const auto geometry = nodeGeometry(node);
    return geometry
        ? geometry->focusBounds
        : MBoundingBox(MPoint::origin, MPoint::origin);
}

using DrawDisplayType = MDAGDrawOverrideInfo::DrawOverrideDisplayType;

DrawDisplayType drawDisplayType(
    const MDagPath& path, const MDAGDrawOverrideInfo& overrides
) {
    if (path.isTemplated()) return MDAGDrawOverrideInfo::kDisplayTypeTemplate;
    return overrides.fOverrideEnabled
        ? overrides.fDisplayType : MDAGDrawOverrideInfo::kDisplayTypeNormal;
}

MColor dormantWireframeColor(
    const MDagPath& path, const MColor& fallback, bool selected,
    DrawDisplayType displayType, const MDAGDrawOverrideInfo& overrides,
    const MColor& templateColor
) {
    MStatus status;
    if (displayType == MDAGDrawOverrideInfo::kDisplayTypeTemplate) {
        return templateColor;
    }
    if (displayType == MDAGDrawOverrideInfo::kDisplayTypeReference) {
        const MColor color = M3dView::referenceLayerColor(&status);
        return status ? color : fallback;
    }
    if (!selected) return fallback;
    return bdUtilNodes::cubeDisplay::dormantNormalColor(path, overrides, fallback);
}

MColor axisStyledColor(
    StrokeStyle style, const MColor& color, bool selected,
    DrawDisplayType displayType = MDAGDrawOverrideInfo::kDisplayTypeNormal
) {
    if (selected || style == StrokeStyle::Normal ||
        style == StrokeStyle::Template) {
        return color;
    }
    unsigned int mask = 0;
    switch (style) {
        case StrokeStyle::AxisX: mask = 1; break;
        case StrokeStyle::AxisY: mask = 2; break;
        case StrokeStyle::AxisZ: mask = 4; break;
        case StrokeStyle::AxisXY: mask = 3; break;
        case StrokeStyle::AxisXZ: mask = 5; break;
        case StrokeStyle::AxisYZ: mask = 6; break;
        case StrokeStyle::AxisXYZ: mask = 7; break;
        default: return color;
    }
    const bool mixed = (mask & (mask - 1)) != 0;
    const bool normal = displayType == MDAGDrawOverrideInfo::kDisplayTypeNormal;
    const float value = normal ? (mixed ? 0.75f : 1.0f)
        : displayType == MDAGDrawOverrideInfo::kDisplayTypeTemplate ? 0.5f : 0.25f;
    const float minimum = normal ? 0.0f : value * 0.75f;
    MColor result(minimum, minimum, minimum);
    for (unsigned int axis = 0; axis < 3; ++axis) if ((mask & (1u << axis)) != 0) result[axis] = value;
    result.a = color.a;
    return result;
}

struct TriangleFacingContext {
    MMatrix objectToView;
    MVector localCamera;
    bool perspective = false;
    bool usePlanes = false;
    double orientation = 1.0;
    double cameraLength = 0.0;
};

TriangleFacingContext triangleFacingContext(
    const BdControllerShapeDrawGeometry& geometry, const MMatrix& objectToView, bool perspective
) {
    TriangleFacingContext result;
    result.objectToView = objectToView;
    result.perspective = perspective;
    result.orientation = objectToView.det3x3() < 0.0 ? -1.0 : 1.0;
    const auto combined = geometry.animationMatrix * objectToView;
    const auto isAffine = [](const MMatrix& matrix) {
        return matrix[0][3] == 0.0 && matrix[1][3] == 0.0 &&
            matrix[2][3] == 0.0 && matrix[3][3] == 1.0;
    };
    if (!isAffine(geometry.animationMatrix) || !isAffine(objectToView) ||
        !isAffine(combined) || combined.isSingular()) return result;
    const auto inverse = combined.inverse();
    result.localCamera = perspective
        ? MPoint::origin * inverse - MPoint::origin
        : MVector(0, 0, 1) * inverse;
    result.cameraLength = result.localCamera.length();
    result.usePlanes = std::isfinite(result.localCamera.x) &&
        std::isfinite(result.localCamera.y) && std::isfinite(result.localCamera.z);
    return result;
}

// 不変の面情報で判定し、視点依存のindexだけを更新する。
void frontFacingTriangleIndices(
    const BdControllerShapeDrawGeometry& geometry, std::size_t partIndex,
    const TriangleFacingContext& context, MUintArray& result
) {
    const auto& points = geometry.fillParts[partIndex];
    const auto& indices = geometry.fillIndices(partIndex);
    const auto& planes = geometry.topology->fillParts[partIndex].planes;
    result.setLength(indices.length());
    unsigned int count = 0;
    for (unsigned int i = 0; i + 2 < indices.length(); i += 3) {
        bool useReference = !context.usePlanes;
        double facing = 0.0;
        if (!useReference) {
            const auto& plane = planes[i / 3];
            facing = plane.normal * context.localCamera + (context.perspective ? plane.offset : 0.0);
            const double scale = plane.normalLength * context.cameraLength +
                (context.perspective ? std::abs(plane.offset) : 0.0);
            // 輪郭に接する面は、元の演算順で丸め誤差による反転を避ける。
            useReference = !std::isfinite(facing) || std::abs(facing) <= scale * 1e-12;
        }
        if (useReference) {
            const auto a = points[indices[i]] * context.objectToView;
            const auto b = points[indices[i + 1]] * context.objectToView;
            const auto c = points[indices[i + 2]] * context.objectToView;
            const auto towardCamera = context.perspective ? MPoint::origin - a : MVector(0, 0, 1);
            facing = (((b - a) ^ (c - a)) * towardCamera) * context.orientation;
        }
        if (facing <= 0.0) continue;
        result[count++] = indices[i];
        result[count++] = indices[i + 1];
        result[count++] = indices[i + 2];
    }
    result.setLength(count);
}

struct ShapeDrawData final : public MUserData {
    std::shared_ptr<const BdControllerShapeNode::Geometry> geometry;
    std::vector<MUintArray> frontIndices;
    MMatrix objectToView;
    bool perspective = false;
    MColor color;
    MColor dormantColor;
    MColor fillColor;
    MColor dormantFillColor;
    MColor templateStrokeColor;
    MColor boundsPreviewColor;
    DrawDisplayType displayType = MDAGDrawOverrideInfo::kDisplayTypeNormal;
    MDAGDrawOverrideInfo rawDrawOverrides;
    MHWRender::DisplayStatus rawDisplayStatus = MHWRender::kDormant;
    float lineWidth = 1.0f;
    float opacity = 1.0f;
    float fillOpacity = 1.0f;
    std::uint64_t displayRevision = 0;
    unsigned int connectedDisplayInputs = 0;
    bool drawOnTop = false;
    bool selected = false;
    bool activeTemplate = false;
    bool boundingBoxLOD = false;
};

void prepareDisplaySettings(
    const MObject& object, std::uint64_t revision, ShapeDrawData& data
) {
    const bool changed = revision == 0 || data.displayRevision != revision;
    if (!changed && data.connectedDisplayInputs == 0) return;
    const std::array<MObject, 4> attributes = {
        BdControllerShapeNode::shapeLineWidth,
        BdControllerShapeNode::shapeLineTransparency,
        BdControllerShapeNode::shapeFillTransparency,
        BdControllerShapeNode::shapeDrawOnTop,
    };
    MStatus status;
    bool valid = true;
    if (changed) {
        data.connectedDisplayInputs = 0;
        for (unsigned int i = 0; i < attributes.size(); ++i) {
            if (MPlug(object, attributes[i]).isDestination(&status)) {
                data.connectedDisplayInputs |= 1u << i;
            }
            valid = valid && status;
        }
    }
    // 接続入力は再生中も読み、未接続値と接続状態は変更通知まで保持する。
    if (changed || (data.connectedDisplayInputs & 1u)) {
        const float value = MPlug(object, attributes[0]).asFloat(&status);
        data.lineWidth = status && std::isfinite(value) ? std::max(1.0f, value) : 1.0f;
        valid = valid && status;
    }
    if (changed || (data.connectedDisplayInputs & 2u)) {
        const float value = MPlug(object, attributes[1]).asFloat(&status);
        data.opacity = status && std::isfinite(value)
            ? 1.0f - std::clamp(value, 0.0f, 1.0f) : 1.0f;
        valid = valid && status;
    }
    if (changed || (data.connectedDisplayInputs & 4u)) {
        const float value = MPlug(object, attributes[2]).asFloat(&status);
        data.fillOpacity = status && std::isfinite(value)
            ? 1.0f - std::clamp(value, 0.0f, 1.0f) : 1.0f;
        valid = valid && status;
    }
    if (changed || (data.connectedDisplayInputs & 8u)) {
        data.drawOnTop = MPlug(object, attributes[3]).asBool(&status);
        if (!status) data.drawOnTop = false;
        valid = valid && status;
    }
    data.displayRevision = valid ? revision : 0;
}

struct ShapeDrawAppearance {
    MColor color;
    MColor fillColor;
    DrawDisplayType axisDisplayType;
    bool selected;
    bool shaded;
};

ShapeDrawAppearance drawAppearance(
    const ShapeDrawData& data, unsigned int displayStyle
) {
    const bool highlighting =
        (displayStyle & MHWRender::MFrameContext::kSelectionHighlighting) != 0;
    const bool active = highlighting && (data.selected || data.activeTemplate);
    const bool shaded = (displayStyle & (
        MHWRender::MFrameContext::kGouraudShaded |
        MHWRender::MFrameContext::kFlatShaded
    )) != 0;
    return {
        highlighting ? data.color : data.dormantColor,
        highlighting ? data.fillColor : data.dormantFillColor,
        active ? MDAGDrawOverrideInfo::kDisplayTypeNormal : data.displayType,
        highlighting && data.selected,
        shaded && (active || data.displayType == MDAGDrawOverrideInfo::kDisplayTypeNormal),
    };
}

auto drawSignature(const ShapeDrawData& data, const MHWRender::MFrameContext& context) {
    return std::make_tuple(
        data.geometry, data.objectToView, data.perspective,
        data.color, data.dormantColor, data.fillColor, data.dormantFillColor,
        data.templateStrokeColor, data.boundsPreviewColor, data.displayType,
        data.lineWidth, data.drawOnTop, data.selected, data.activeTemplate,
        data.boundingBoxLOD,
        context.getDisplayStyle(), context.objectTypeExclusions()
    );
}

#include "BdControllerShapeWire.inc"
#include "BdControllerShapeFill.inc"

class ControllerShapeSubSceneOverride final : public MHWRender::MPxSubSceneOverride {
public:
    explicit ControllerShapeSubSceneOverride(const MObject& node)
        : MPxSubSceneOverride(node), node_(node), wire_(node), fill_(node) {}

    MHWRender::DrawAPI supportedDrawAPIs() const override {
        return MHWRender::kAllDevices;
    }

    bool hasUIDrawables() const override {
        return true;
    }

    bool requiresUpdate(
        const MHWRender::MSubSceneContainer& container,
        const MHWRender::MFrameContext& context
    ) const override {
        if (fill_.active()) return fill_.requiresUpdate(
            container, context, data_.get(), ready_, uiDirty_, visible_
        );
        return wire_.requiresUpdate(
            container, context, data_.get(), ready_, uiDirty_, visible_
        );
    }

    void update(
        MHWRender::MSubSceneContainer& container,
        const MHWRender::MFrameContext& context
    ) override {
        MStatus status;
        MFnDagNode dagNode(node_, &status);
        if (!status || !dagNode.getPath(path_) || !path_.isVisible()) {
            const bool wasGPU = wire_.active();
            const bool wasFill = fill_.active();
            wire_.suspend(container);
            fill_.suspend(container);
            if (boundsItemCreated_) {
                if (auto* item = container.find(boundsItemName()); item && item->isEnabled()) {
                    item->enable(false);
                }
            }
            uiDirty_ = uiDirty_ || visible_;
            uiDirty_ = uiDirty_ || wasGPU;
            uiDirty_ = uiDirty_ || wasFill;
            visible_ = false;
            return;
        }
        uiDirty_ = uiDirty_ || !visible_;
        visible_ = true;
        const auto previousGeometry = data_ && data_->geometry
            ? data_->geometry->drawGeometry.get() : nullptr;
        auto* nextData = static_cast<ShapeDrawData*>(
            prepareForDraw(path_, context, data_.get())
        );
        if (nextData != data_.get()) data_.reset(nextData);
        const bool wasFill = fill_.active();
        const bool isFill = fill_.update(*this, container, context, path_, *data_);
        if (!isFill) {
            const bool geometryChanged = !data_->geometry ||
                data_->geometry->drawGeometry.get() != previousGeometry;
            prepareFillFacing(path_, context, *data_, geometryChanged || wasFill);
        }
        const auto nextSignature = drawSignature(*data_, context);
        uiDirty_ = uiDirty_ || !ready_ || signature_ != nextSignature;
        signature_ = nextSignature;
        ready_ = true;
        const bool wasGPU = wire_.active();
        bool isGPU = false;
        if (isFill) wire_.suspend(container);
        else isGPU = wire_.update(*this, container, context, path_, *data_);
        uiDirty_ = uiDirty_ || wasGPU != isGPU;
        uiDirty_ = uiDirty_ || wasFill != isFill;
        updateBoundsItem(container, context);
        wire_.completeUpdate(container, context, *data_);
        fill_.completeUpdate(context, path_, *data_);
    }

    bool areUIDrawablesDirty() const override {
        return uiDirty_;
    }

    void addUIDrawables(
        MHWRender::MUIDrawManager& drawManager,
        const MHWRender::MFrameContext& context
    ) override {
        if (visible_ && !wire_.active() && !fill_.active()) drawUIDrawables(drawManager, context, data_.get());
        uiDirty_ = false;
    }

    bool getInstancedSelectionPath(
        const MHWRender::MRenderItem& item,
        const MHWRender::MIntersection&,
        MDagPath& path
    ) const override {
        if (fill_.ownsItem(item.name())) {
            if (!fill_.active() || !path_.isValid() || !data_ ||
                data_->displayType != MDAGDrawOverrideInfo::kDisplayTypeNormal) {
                path = MDagPath();
                return true;
            }
            path = path_;
            return path.pop() == MS::kSuccess;
        }
        if (wire_.ownsItem(item.name())) {
            if (!wire_.active() || !path_.isValid() || !data_ ||
                data_->displayType != MDAGDrawOverrideInfo::kDisplayTypeNormal) {
                path = MDagPath();
                return true;
            }
            path = path_;
            if (path.pop() != MS::kSuccess) path = MDagPath();
            return true;
        }
        if (item.name() != boundsItemName() || !path_.isValid() || !data_ ||
            data_->displayType != MDAGDrawOverrideInfo::kDisplayTypeNormal) return false;
        path = path_;
        return path.pop() == MS::kSuccess;
    }

private:
    static const MString& boundsItemName() {
        static const MString name("bdCtrlShp_GalleryBoundingBox");
        return name;
    }

    void updateBoundsItem(
        MHWRender::MSubSceneContainer& container,
        const MHWRender::MFrameContext& context
    ) {
        auto* item = boundsItemCreated_ ? container.find(boundsItemName()) : nullptr;
        if (item && !item->isEnabled()) item->enable(true);
        const auto mode = data_->boundingBoxLOD
            ? MHWRender::MGeometry::kAll : MHWRender::MGeometry::kBoundingBox;
        if (item && item->drawMode() != mode) item->setDrawMode(mode);
        const bool requested = data_->boundingBoxLOD ||
            (context.getDisplayStyle() & MHWRender::MFrameContext::kBoundingBox) != 0;
        if (!requested || !data_->geometry ||
            (context.objectTypeExclusions() & MHWRender::MFrameContext::kExcludePluginShapes)) return;

        if (!item) {
            auto* renderer = MHWRender::MRenderer::theRenderer();
            const auto* shaders = renderer ? renderer->getShaderManager() : nullptr;
            auto* shader = shaders
                ? shaders->getStockShader(MHWRender::MShaderManager::k3dSolidShader)
                : nullptr;
            if (!shader) return;
            item = MHWRender::MRenderItem::Create(
                boundsItemName(), MHWRender::MRenderItem::NonMaterialSceneItem,
                MHWRender::MGeometry::kLines
            );
            if (!item || !item->setShader(shader)) {
                shaders->releaseShader(shader);
                if (item) MHWRender::MRenderItem::Destroy(item);
                return;
            }
            shaders->releaseShader(shader);
            item->setDrawMode(mode);
            item->setSelectionMask(MSelectionMask::kSelectLocators);
            item->setObjectTypeExclusionFlag(MHWRender::MFrameContext::kExcludePluginShapes);
            if (!container.add(item)) {
                MHWRender::MRenderItem::Destroy(item);
                return;
            }
            boundsItemCreated_ = true;
            boundsReady_ = false;
            boundsMatrixReady_ = false;
            boundsColorReady_ = false;
        }

        const auto& bounds = data_->geometry->drawBounds;
        if (!boundsReady_ || bounds.min() != bounds_.min() || bounds.max() != bounds_.max()) {
            if (!boundsVertices_) {
                const MHWRender::MVertexBufferDescriptor descriptor(
                    "", MHWRender::MGeometry::kPosition, MHWRender::MGeometry::kFloat, 3
                );
                boundsVertices_ = std::make_unique<MHWRender::MVertexBuffer>(descriptor);
            }
            if (!boundsIndices_) {
                auto indices = std::make_unique<MHWRender::MIndexBuffer>(
                    MHWRender::MGeometry::kUnsignedInt32
                );
                auto* values = static_cast<unsigned int*>(indices->acquire(24, true));
                if (!values) { item->enable(false); return; }
                constexpr std::array<unsigned int, 24> edges = {
                    0, 1, 1, 2, 2, 3, 3, 0, 4, 5, 5, 6,
                    6, 7, 7, 4, 0, 4, 1, 5, 2, 6, 3, 7
                };
                std::copy(edges.begin(), edges.end(), values);
                indices->commit(values);
                boundsIndices_ = std::move(indices);
            }
            auto* values = static_cast<float*>(boundsVertices_->acquire(8, true));
            if (!values) { item->enable(false); return; }
            const auto corners = boundsCorners(bounds);
            for (std::size_t i = 0; i < corners.size(); ++i) {
                values[i * 3] = static_cast<float>(corners[i].x);
                values[i * 3 + 1] = static_cast<float>(corners[i].y);
                values[i * 3 + 2] = static_cast<float>(corners[i].z);
            }
            boundsVertices_->commit(values);
            MHWRender::MVertexBufferArray buffers;
            buffers.addBuffer("positions", boundsVertices_.get());
            if (!setGeometryForRenderItem(*item, buffers, *boundsIndices_, &bounds)) {
                item->enable(false);
                return;
            }
            bounds_ = bounds;
            boundsReady_ = true;
        }
        const auto matrix = path_.inclusiveMatrix();
        if (!boundsMatrixReady_ || boundsMatrix_ != matrix) {
            if (!item->setMatrix(&matrix)) { item->enable(false); return; }
            boundsMatrix_ = matrix;
            boundsMatrixReady_ = true;
        }
        auto color = drawAppearance(*data_, context.getDisplayStyle()).color;
        color.a = 1.0f;
        if (!boundsColorReady_ || boundsColor_ != color) {
            auto* renderer = MHWRender::MRenderer::theRenderer();
            const auto* shaders = renderer ? renderer->getShaderManager() : nullptr;
            if (!shaders) { item->enable(false); return; }
            auto* shader = item->getShader();
            const bool updated = shader && shader->setParameter("solidColor", &color.r);
            if (shader) shaders->releaseShader(shader);
            if (!updated) {
                item->enable(false);
                return;
            }
            boundsColor_ = color;
            boundsColorReady_ = true;
        }
    }

    void prepareFillFacing(
        const MDagPath& objectPath,
        const MHWRender::MFrameContext& frameContext,
        ShapeDrawData& data,
        bool geometryChanged
    ) {
        const auto& geometry = data.geometry;
        MStatus status;
        const bool singleSided = geometry && geometry->drawGeometry->topology->singleSided;
        MMatrix view;
        if (singleSided) view = frameContext.getMatrix(MHWRender::MFrameContext::kViewMtx, &status);
        if (singleSided && status) {
            const auto objectToView = objectPath.inclusiveMatrix() * view;
            const auto projection = frameContext.getMatrix(MHWRender::MFrameContext::kProjectionMtx, &status);
            const bool perspective = status && std::abs(projection[3][3]) < 1e-12;
            const auto& drawGeometry = *geometry->drawGeometry;
            if (geometryChanged || data.frontIndices.size() != drawGeometry.fillParts.size() ||
                data.objectToView != objectToView || data.perspective != perspective) {
                const auto facing = triangleFacingContext(drawGeometry, objectToView, perspective);
                data.frontIndices.resize(drawGeometry.fillParts.size());
                for (std::size_t i = 0; i < drawGeometry.fillParts.size(); ++i) {
                    if (drawGeometry.topology->fillParts[i].singleSided) {
                        frontFacingTriangleIndices(drawGeometry, i, facing, data.frontIndices[i]);
                    } else data.frontIndices[i].clear();
                }
                data.objectToView = objectToView;
                data.perspective = perspective;
            }
        } else data.frontIndices.clear();
    }

    MUserData* prepareForDraw(
        const MDagPath& objectPath,
        const MHWRender::MFrameContext& frameContext,
        MUserData* oldData
    ) {
        ShapeDrawData* data = oldData
            ? static_cast<ShapeDrawData*>(oldData)
            : new ShapeDrawData();
        const auto* node = controllerShapeNode(objectPath.node());
        data->geometry = node ? node->geometry() : nullptr;
        const auto& geometry = data->geometry;
        prepareDisplaySettings(objectPath.node(), node ? node->displayRevision() : 0, *data);
        data->color = MHWRender::MGeometryUtilities::wireframeColor(objectPath);
        const auto overrides = objectPath.getDrawOverrideInfo();
        data->rawDrawOverrides = overrides;
        data->displayType = drawDisplayType(objectPath, overrides);
        data->boundingBoxLOD = overrides.fOverrideEnabled &&
            overrides.fLOD == MDAGDrawOverrideInfo::kLODBoundingBox;
        const auto displayStatus = MHWRender::MGeometryUtilities::displayStatus(objectPath);
        data->rawDisplayStatus = displayStatus;
        data->selected = displayStatus == MHWRender::kActive ||
            displayStatus == MHWRender::kLead ||
            displayStatus == MHWRender::kActiveComponent ||
            displayStatus == MHWRender::kHilite;
        data->activeTemplate = displayStatus == MHWRender::kActiveTemplate;
        const bool highlighting = (frameContext.getDisplayStyle() &
            MHWRender::MFrameContext::kSelectionHighlighting) != 0;
        const bool templateGeometry = geometry && (
            geometry->drawGeometry->topology->templateStyled ||
            (geometry->wireframeGeometry &&
                geometry->wireframeGeometry->drawGeometry->topology->templateStyled) ||
            (geometry->offsetLineTemplate && geometry->offsetLine.length() != 0) ||
            !geometry->boundsPreview.empty()
        );
        MColor templateColor = data->color;
        if (templateGeometry || (!highlighting &&
            data->displayType == MDAGDrawOverrideInfo::kDisplayTypeTemplate)) {
            MStatus colorStatus;
            const auto color = M3dView::templateColor(&colorStatus);
            if (colorStatus) templateColor = color;
        }
        data->dormantColor = highlighting ? data->color : dormantWireframeColor(
            objectPath, data->color, data->selected, data->displayType, overrides, templateColor
        );
        data->templateStrokeColor = templateColor;
        data->boundsPreviewColor = templateColor;
        data->fillColor = data->color;
        data->dormantFillColor = data->dormantColor;
        data->fillColor.a *= data->fillOpacity;
        data->dormantFillColor.a *= data->fillOpacity;
        data->color.a *= data->opacity;
        data->dormantColor.a *= data->opacity;
        data->templateStrokeColor.a *= data->opacity;
        return data;
    }

    void drawUIDrawables(
        MHWRender::MUIDrawManager& drawManager,
        const MHWRender::MFrameContext& frameContext,
        const ShapeDrawData* data
    ) const {
        if (frameContext.objectTypeExclusions() &
            MHWRender::MFrameContext::kExcludePluginShapes) {
            return;
        }
        if (!data || !data->geometry) {
            return;
        }
        if (data->boundingBoxLOD ||
            (frameContext.getDisplayStyle() & MHWRender::MFrameContext::kBoundingBox)) return;
        const auto appearance = drawAppearance(*data, frameContext.getDisplayStyle());
        const MColor& color = appearance.color;
        const auto& drawGeometry = *data->geometry->drawGeometry;
        for (std::size_t index = 0; index < drawGeometry.fillParts.size(); ++index) {
            const auto& part = drawGeometry.topology->fillParts[index];
            const auto& points = drawGeometry.fillParts[index];
            if (!appearance.shaded && !part.marker) continue;
            const auto* indices = part.singleSided && index < data->frontIndices.size()
                ? &data->frontIndices[index] : &drawGeometry.fillIndices(index);
            if (points.length() == 0 || indices->length() == 0) continue;
            drawManager.beginDrawable(
                part.style == StrokeStyle::Template
                    ? MHWRender::MUIDrawManager::kNonSelectable
                    : MHWRender::MUIDrawManager::kSelectable
            );
            drawManager.setDepthPriority(MHWRender::MRenderItem::sDormantFilledDepthPriority);
            MColor fillColor = part.marker ? color : appearance.fillColor;
            if (part.style == StrokeStyle::Template) {
                fillColor = data->templateStrokeColor;
                fillColor.a = part.marker ? data->templateStrokeColor.a : appearance.fillColor.a;
            } else {
                fillColor = axisStyledColor(part.style, fillColor,
                    appearance.selected, appearance.axisDisplayType);
            }
            drawManager.setColor(fillColor);
            drawManager.setPaintStyle(MHWRender::MUIDrawManager::kFlat);
            if (data->drawOnTop) drawManager.beginDrawInXray();
            drawManager.mesh(
                MHWRender::MUIDrawManager::kTriangles, points, nullptr, nullptr, indices
            );
            if (data->drawOnTop) drawManager.endDrawInXray();
            drawManager.endDrawable();
        }
        const bool wireframe = (!appearance.shaded || appearance.fillColor.a <= 0.0f) &&
            data->geometry->wireframeGeometry;
        const auto& strokeGeometry = wireframe
            ? *data->geometry->wireframeGeometry->drawGeometry : drawGeometry;
        for (std::size_t index = 0; index < strokeGeometry.strokes.size(); ++index) {
            const auto& strokeInfo = strokeGeometry.topology->strokes[index];
            const StrokeStyle style = strokeInfo.style;
            MColor strokeColor = axisStyledColor(style, color,
                appearance.selected, appearance.axisDisplayType);
            if (style == StrokeStyle::Template) {
                strokeColor = data->templateStrokeColor;
            }
            // 透明線も深度へ書かれるため、塗り面を隠さないよう描画自体を省く。
            if (strokeColor.a <= 0.0f) continue;
            drawManager.beginDrawable(
                style == StrokeStyle::Template
                    ? MHWRender::MUIDrawManager::kNonSelectable
                    : MHWRender::MUIDrawManager::kSelectable
            );
            // 同じ面上の塗りより線を手前へ寄せ、通常線とTemplate線をともに残す。
            drawManager.setDepthPriority(MHWRender::MRenderItem::sDormantWireDepthPriority);
            drawManager.setColor(strokeColor);
            if (data->lineWidth > 1.0f) {
                drawManager.setLineWidth(data->lineWidth);
            }
            if (data->drawOnTop || strokeInfo.lineList) {
                if (data->drawOnTop) drawManager.beginDrawInXray();
                drawManager.mesh(
                    MHWRender::MUIDrawManager::kLines,
                    strokeGeometry.strokes[index], nullptr, nullptr,
                    &strokeInfo.lineIndices
                );
                if (data->drawOnTop) drawManager.endDrawInXray();
            } else {
                drawManager.lineStrip(strokeGeometry.strokes[index], false);
            }
            drawManager.endDrawable();
        }
        const auto& offsetColor = data->geometry->offsetLineTemplate ? data->templateStrokeColor : color;
        if (data->geometry->offsetLine.length() == 2 && offsetColor.a > 0.0f) {
            drawManager.beginDrawable(
                data->geometry->offsetLineTemplate
                    ? MHWRender::MUIDrawManager::kNonSelectable
                    : MHWRender::MUIDrawManager::kSelectable
            );
            drawManager.setDepthPriority(MHWRender::MRenderItem::sDormantWireDepthPriority);
            drawManager.setColor(offsetColor);
            if (data->lineWidth > 1.0f) {
                drawManager.setLineWidth(data->lineWidth);
            }
            if (data->drawOnTop) {
                drawManager.beginDrawInXray();
                drawManager.mesh(
                    MHWRender::MUIDrawManager::kLines,
                    data->geometry->offsetLine
                );
                drawManager.endDrawInXray();
            } else {
                drawManager.lineStrip(data->geometry->offsetLine, false);
            }
            drawManager.endDrawable();
        }
        if (!data->geometry->boundsPreview.empty()) {
            drawManager.beginDrawable(MHWRender::MUIDrawManager::kNonSelectable);
            drawManager.setColor(data->boundsPreviewColor);
            for (const Stroke& stroke : data->geometry->boundsPreview) {
                drawManager.lineStrip(stroke, false);
            }
            drawManager.endDrawable();
        }
    }

    MObject node_;
    ControllerShapeWire wire_;
    ControllerShapeFill fill_;
    MDagPath path_;
    std::unique_ptr<ShapeDrawData> data_;
    decltype(drawSignature(std::declval<const ShapeDrawData&>(),
        std::declval<const MHWRender::MFrameContext&>())) signature_;
    bool ready_ = false;
    bool uiDirty_ = true;
    bool visible_ = true;
    std::unique_ptr<MHWRender::MVertexBuffer> boundsVertices_;
    std::unique_ptr<MHWRender::MIndexBuffer> boundsIndices_;
    MBoundingBox bounds_;
    MMatrix boundsMatrix_;
    MColor boundsColor_;
    bool boundsReady_ = false;
    bool boundsMatrixReady_ = false;
    bool boundsColorReady_ = false;
    bool boundsItemCreated_ = false;
};

OptionHeads makeFixedCubePartHeads(ShapeSettings settings, const bdUtilNodes::fixedCube::PartSettings& part,
    const PartGeometry& surface, const MPoint (&bodyPositions)[8], bool clipAgainstBody = true) {
    namespace cube = bdUtilNodes::fixedCube;
    settings.part = true;
    settings.partShape = std::clamp<short>(part.shape, 0, 10);
    settings.partType = part.type == 1 ? 1 : 0;
    settings.partOffset = part.offset;
    settings.partSize = part.size;
    settings.partPrimarySizeScale = part.primarySizeScale;
    settings.partOtherSizeScale = part.otherSizeScale;
    settings.partLengthScale = part.lengthScale;
    settings.partWidthScale = part.widthScale;
    settings.partHeightScale = part.heightScale;
    std::vector<OptionSite> sites;
    std::vector<OptionSegment> arrowRises;
    auto heads = makeCageAttachmentHeads(settings, surface, sites, {bodyPositions, cube::indices, cube::indexCount},
        settings.partShape == 1 ? &arrowRises : nullptr);
    if (heads.geometry.strokes.empty()) return {};
    const auto isFinite = [](const auto& point) {
        return std::isfinite(point.x) && std::isfinite(point.y) && std::isfinite(point.z);
    };
    for (const auto& stroke : heads.geometry.strokes) {
        if (!std::all_of(stroke.begin(), stroke.end(), isFinite)) return {};
    }
    for (const auto& volume : heads.volumes) for (const auto& plane : volume) {
        if (!isFinite(plane.normal) || !std::isfinite(plane.distance)) return {};
    }
    if (!clipAgainstBody) return heads;

    if (hasCageMapping(settings)) {
        const auto center = cageBodyPoint(MPoint::origin, settings);
        const auto volumes = cageAttachmentBodyVolumes(surface, true, center);
        // 四面体の先頭の面が Cube の外面。内部の分割面では根元線を保持しない。
        trimOptionGeometry(heads.geometry, volumes, settings.fill, settings.partShape >= 6,
            arrowRises, CoincidentLines::KeepOnFirstPlane);
    } else {
        auto volume = optionSolidVolume(surface);
        if (!volume.empty()) trimOptionGeometry(heads.geometry, {std::move(volume)}, settings.fill,
            settings.partShape >= 6, arrowRises);
    }
    return heads;
}

PartGeometry makeFixedCubeWide(ShapeSettings settings, const PartGeometry& surface, double width,
    const PartGeometry* canonicalSurface = nullptr) {
    PartGeometry result;
    ShapeSettings affine;
    if (!hasCageMapping(settings) || cageAffineSettings(settings, affine)) {
        // 実寸で並べた面を渡すので、基準空間の伸縮を重ねない。
        ShapeSettings physical;
        physical.fill = settings.fill;
        physical.wideWidth = width;
        makeGenericWideSolidFaces(physical, result, &surface);
    } else {
        settings.wide = true;
        settings.wideWidth = width;
        const auto generated = canonicalSurface ? PartGeometry{} : cageCanonicalBodyGeometry(settings);
        const auto& canonical = canonicalSurface ? *canonicalSurface : generated;
        std::vector<CageWidePath> paths;
        paths.reserve(canonical.strokes.size());
        for (std::size_t index = 0; index < canonical.strokes.size(); ++index) {
            paths.emplace_back(canonical.strokes[index], canonical.strokeStyles[index]);
        }
        // 外側の稜線には元の Cube の頂点とインデックスを使う。
        makeCageSurfaceWide(settings, canonical, paths, result, false, false);
    }
    return result;
}

ShapeSettings fixedCubeSettings(const double (&endpoints)[3][2], const std::array<double, 12>& faceScale,
    bool swapAxes) {
    ShapeSettings settings;
    settings.axisSwap = swapAxes;
    settings.baseSpaceFaceScale = faceScale;
    for (unsigned int axis = 0; axis < 3; ++axis) {
        settings.baseSpaceMinus[axis] = endpoints[axis][0];
        settings.baseSpacePlus[axis] = endpoints[axis][1];
    }
    return settings;
}

PartGeometry makeFixedCubeSurface(const MPoint (&bodyPositions)[8], bool swapAxes) {
    // ねじれた面の三角分割を Gallery の Cube と揃える。
    constexpr unsigned int faces[][4] = {
        {1, 2, 6, 5}, {4, 7, 3, 0}, {3, 7, 6, 2},
        {4, 0, 1, 5}, {4, 5, 6, 7}, {1, 0, 3, 2},
    };
    // 軸交換は原型の (x, y, z) を (y, x, -z) に対応させる。
    // 外周の稜線は同じでも、ねじれた面の対角線は交換後の角順で決まる。
    constexpr unsigned int swappedCorners[] = {4, 7, 6, 5, 0, 3, 2, 1};
    const auto corner = [&](unsigned int index) -> const MPoint& {
        return bodyPositions[swapAxes ? swappedCorners[index] : index];
    };
    PartBuilder surface(true);
    for (const auto& face : faces) {
        surface.quad(corner(face[0]), corner(face[1]), corner(face[2]), corner(face[3]));
    }
    return std::move(surface.geometry);
}

std::array<MPoint, 6> fixedCubeFaceCenters(const MPoint (&bodyPositions)[8]) {
    using namespace bdUtilNodes::fixedCube;
    std::array<MPoint, 6> centers;
    for (std::size_t i = 0; i < centers.size(); ++i) {
        MVector center;
        for (const auto corner : faceCorners[i]) center += bodyPositions[corner] - MPoint::origin;
        centers[i] = MPoint::origin + center * 0.25;
    }
    return centers;
}

#if !defined(BD_CUBE_RESEARCH_LEGACY_NAMES) && !defined(BD_CUBE_RESEARCH_FIXED_BASE) && !defined(BD_CUBE_RESEARCH_FIN)
class FilledCubeGeometryBuilder {
public:
    FilledCubeGeometryBuilder(bdUtilNodes::filledCube::ShapeGeometry& geometry,
        const bdUtilNodes::fixedCube::AdjustmentTransform& transform)
        : geometry_(geometry), transform_(transform) {
        const auto& settings = transform.settings;
        // 軸基底と回転は右手系。反転の有無は各スケールの符号だけで決まる。
        for (const auto scale : {settings.size, settings.rootSize,
            settings.axisScale.x, settings.axisScale.y, settings.axisScale.z,
            settings.scale.x, settings.scale.y, settings.scale.z}) {
            reverse_ ^= scale < 0.0;
        }
    }

    bool appendFaces(const PartGeometry& geometry) {
        return appendFaces(geometry, geometry_.triangles);
    }

    bool appendFaces(const PartGeometry& geometry, std::vector<unsigned int>& triangles) {
        const auto count = triangles.size();
        for (const auto& part : geometry.fillParts) appendFacePart(part, triangles);
        return triangles.size() != count;
    }

    void appendFacePart(const PartGeometry::FillPart& part, std::vector<unsigned int>& triangles) {
        for (unsigned int i = 0; i < part.triangles.length(); i += 3) {
            const auto a = transform_.point(part.triangles[i]);
            const auto b = transform_.point(part.triangles[i + 1]);
            const auto c = transform_.point(part.triangles[i + 2]);
            if (!validPoint(a) || !validPoint(b) || !validPoint(c)) continue;
            const auto normal = (b - a) ^ (c - a);
            if (normal == MVector::zero) continue;
            const auto first = vertex(a), second = vertex(b), third = vertex(c);
            if (part.singleSided && reverse_) triangles.insert(triangles.end(), {first, third, second});
            else triangles.insert(triangles.end(), {first, second, third});
            if (!part.singleSided) triangles.insert(triangles.end(), {first, third, second});
        }
    }

    void appendLine(const OptionSegment& line) {
        appendLine(line, geometry_.lines);
    }

    void appendLine(const OptionSegment& line, std::vector<unsigned int>& indices) {
        appendTransformedLine({transform_.point(line[0]), transform_.point(line[1])}, indices);
    }

    void appendTransformedLine(const OptionSegment& line) {
        appendTransformedLine(line, geometry_.lines);
    }

    void appendTransformedLine(const OptionSegment& line, std::vector<unsigned int>& indices) {
        if (line[0] == line[1] || !validPoint(line[0]) || !validPoint(line[1])) return;
        indices.push_back(vertex(line[0]));
        indices.push_back(vertex(line[1]));
    }

    template<typename PointRange>
    bool finish(const PointRange& bodyPositions) {
        // 描画する面も線も潰れた形状には有限な境界を残す。
        // 空の頂点配列は共有バッファで描く既定形状にだけ使う。
        if (geometry_.vertices.empty()) for (const auto& point : bodyPositions) {
            const auto transformed = transform_.point(point);
            if (validPoint(transformed)) vertex(transformed);
        }
        return !geometry_.vertices.empty();
    }

private:
    static bool validPoint(const MPoint& point) {
        constexpr auto limit = std::numeric_limits<float>::max();
        return std::abs(point.x) <= limit && std::abs(point.y) <= limit && std::abs(point.z) <= limit;
    }

    unsigned int vertex(const MPoint& point) {
        const auto entry = lookup_.emplace(drawPointBits(point), static_cast<unsigned int>(geometry_.vertices.size()));
        if (entry.second) {
            geometry_.vertices.push_back(point);
            geometry_.box.expand(point);
        }
        return entry.first->second;
    }

    bdUtilNodes::filledCube::ShapeGeometry& geometry_;
    const bdUtilNodes::fixedCube::AdjustmentTransform& transform_;
    std::unordered_map<DrawPointBits, unsigned int, DrawPointBitsHash> lookup_;
    bool reverse_ = false;
};
#endif

}  // namespace

#if !defined(BD_CUBE_RESEARCH_LEGACY_NAMES) && !defined(BD_FILLED_CUBE_RESEARCH)
namespace {

using SquareCorners = bdUtilNodes::squareShape::detail::Corners;

double squareTriangleNormal(const SquareCorners& corners, unsigned int a, unsigned int b, unsigned int c) {
    return ((corners[b] - corners[a]) ^ (corners[c] - corners[a])).y;
}

OptionHeads makeSquarePartHeads(const bdUtilNodes::fixedCube::PartSettings& part, const SquareCorners& corners,
    double orientation, bool filled) {
    for (const auto value : {part.offset, part.size, part.primarySizeScale, part.otherSizeScale,
        part.lengthScale, part.widthScale, part.heightScale}) {
        if (!std::isfinite(value)) return {};
    }
    const auto isFinite = [](const auto& point) {
        return std::isfinite(point.x) && std::isfinite(point.y) && std::isfinite(point.z);
    };
    if (!std::all_of(corners.begin(), corners.end(), isFinite)) return {};

    ShapeSettings settings;
    settings.shape = partPreset(8);
    settings.fill = filled;
    settings.part = true;
    settings.partShape = std::clamp<short>(part.shape, 0, 10);
    settings.partType = part.type == 1 ? 1 : 0;
    settings.partOffset = part.offset;
    settings.partSize = part.size;
    settings.partPrimarySizeScale = part.primarySizeScale;
    settings.partOtherSizeScale = part.otherSizeScale;
    settings.partLengthScale = part.lengthScale;
    settings.partWidthScale = part.widthScale;
    settings.partHeightScale = part.heightScale;

    const auto planeUp = MVector(0, 1, 0);
    const auto normal = orientation < 0 ? -planeUp : planeUp;
    constexpr unsigned int sideIndices[] = {1, 3, 2, 0};
    const MVector fallback[] = {MVector(1, 0, 0), MVector(-1, 0, 0), MVector(0, 0, 1), MVector(0, 0, -1)};
    std::vector<OptionSite> sites;
    const bool all = settings.partType == 1;
    for (unsigned int index = 0; index < (all ? 4U : 1U); ++index) {
        const double scale = all ? (index == 0 ? part.primarySizeScale : part.otherSizeScale) : 1.0;
        if (scale == 0) continue;
        const auto edge = sideIndices[index];
        const auto& a = corners[edge];
        const auto delta = corners[(edge + 1) % corners.size()] - a;
        const auto outward = std::abs(orientation) > 1e-20 && delta.length() > 1e-10
            ? (delta ^ normal).normal() : fallback[index];
        sites.push_back({a + delta * 0.5, outward, planeUp ^ outward, true, scale});
    }
    if (sites.empty()) return {};
    auto heads = makeOptionHeads(settings, false, &sites);
    for (const auto& stroke : heads.geometry.strokes) {
        if (!std::all_of(stroke.begin(), stroke.end(), isFinite)) return {};
    }
    for (const auto& volume : heads.volumes) for (const auto& plane : volume) {
        if (!isFinite(plane.normal) || !std::isfinite(plane.distance)) return {};
    }
    return heads;
}

PartGeometry makeSquareSurface(const SquareCorners& corners) {
    PartBuilder builder(true);
    // 凹形状では輪郭の内側を通る対角線を選ぶ。交差した輪郭は線として残す。
    for (unsigned int i = 0; i < 2; ++i) {
        const auto& a = corners[i];
        const auto& b = corners[i + 1];
        const auto& c = corners[i + 2];
        const auto& d = corners[(i + 3) % corners.size()];
        const auto firstNormal = (b - a) ^ (c - a);
        const auto secondNormal = (c - a) ^ (d - a);
        const double orientation = firstNormal * secondNormal;
        if (std::isfinite(orientation) && orientation >= 0.0) {
            builder.quad(a, b, c, d);
            break;
        }
    }
    return std::move(builder.geometry);
}

std::vector<OptionClipVolume> squareSurfaceVolumes(const PartGeometry& geometry) {
    std::vector<OptionClipVolume> volumes;
    for (const auto& part : geometry.fillParts) for (unsigned int i = 0; i < part.triangles.length(); i += 3) {
        auto volume = optionPlanarVolume({part.triangles[i], part.triangles[i + 1], part.triangles[i + 2]});
        if (!volume.empty()) volumes.push_back(std::move(volume));
    }
    return volumes;
}

}  // namespace

void bdUtilNodes::squareShape::detail::appendPartLines(const fixedCube::PartSettings& part, const Corners& corners,
    LineGroups& groups) {
    const double firstTriangle = squareTriangleNormal(corners, 0, 1, 2);
    const double secondTriangle = squareTriangleNormal(corners, 0, 2, 3);
    auto heads = makeSquarePartHeads(part, corners, firstTriangle + secondTriangle, false);
    if (heads.geometry.strokes.empty() && heads.volumes.empty()) return;

    // 本体へ入り込む Part の輪郭と、Part に覆われる本体・内枠の線を切り分ける。
    std::vector<OptionClipVolume> bodyVolumes;
    const auto addBodyVolume = [&](const std::vector<MPoint>& polygon) {
        auto volume = optionPlanarVolume(polygon);
        if (!volume.empty()) bodyVolumes.push_back(std::move(volume));
    };
    const double thirdTriangle = squareTriangleNormal(corners, 1, 2, 3);
    const double fourthTriangle = squareTriangleNormal(corners, 1, 3, 0);
    if (firstTriangle * secondTriangle >= 0 && thirdTriangle * fourthTriangle >= 0) {
        addBodyVolume({corners[0], corners[1], corners[2], corners[3]});
    } else if (firstTriangle * secondTriangle > 0) {
        addBodyVolume({corners[0], corners[1], corners[2]});
        addBodyVolume({corners[0], corners[2], corners[3]});
    } else if (thirdTriangle * fourthTriangle > 0) {
        addBodyVolume({corners[1], corners[2], corners[3]});
        addBodyVolume({corners[1], corners[3], corners[0]});
    }
    trimOptionGeometry(heads.geometry, bodyVolumes, false);
    const auto clip = [&](std::vector<LineSegment>& lines, bool keepCoincident) {
        if (heads.volumes.empty()) return;
        std::vector<LineSegment> visible;
        for (const auto& line : lines) {
            visitOutsideOptionSegments(line, heads.volumes, keepCoincident,
                [&](const auto& segment) { visible.push_back(segment); });
        }
        lines = std::move(visible);
    };
    clip(groups.body, false);
    clip(groups.templateBody, false);
    clip(groups.guides, false);
    clip(groups.fin, true);
    for (const auto& stroke : heads.geometry.strokes) {
        for (unsigned int i = 1; i < stroke.length(); ++i) {
            groups.part.push_back({stroke[i - 1], stroke[i]});
        }
    }
}

void bdUtilNodes::squareShape::detail::buildFilledGeometry(StaticGeometry& geometry, const Corners& corners,
    const std::vector<LineSegment>& guides, const fixedCube::AdjustmentTransform& transform,
    const FillSettings& settings) {
    auto heads = settings.part ? makeSquarePartHeads(*settings.part, corners,
        squareTriangleNormal(corners, 0, 1, 2) + squareTriangleNormal(corners, 0, 2, 3), true) : OptionHeads{};

    auto body = settings.outlineOnly ? PartGeometry{} : makeSquareSurface(corners);
    if (!settings.opening.empty()) {
        PartBuilder opening(true);
        opening.polygon(settings.opening);
        trimOptionGeometry(body, squareSurfaceVolumes(opening.geometry), true);
    }
    const bool hadBodyFaces = !body.fillParts.empty();
    if (settings.part) {
        // 平面の Part は本体との重複を除き、立体の Part は本体を切り欠く。
        if (settings.part->shape < 6) trimOptionGeometry(heads.geometry, squareSurfaceVolumes(body), true);
        else trimOptionGeometry(body, heads.volumes, true);
    }

    filledCube::ShapeGeometry filled;
    std::vector<unsigned int> templateLines;
    FilledCubeGeometryBuilder builder(filled, transform);
    const auto& templated = settings.templateSettings;
    const auto lineIndices = [&](bool useTemplate) -> std::vector<unsigned int>& {
        return useTemplate ? templateLines : filled.lines;
    };
    const auto triangleIndices = [&](bool useTemplate) -> std::vector<unsigned int>& {
        return useTemplate ? geometry.templateTriangles : filled.triangles;
    };
    const auto appendClipped = [&](const OptionSegment& line, bool useTemplate, bool keepCoincident = false) {
        visitOutsideOptionSegments(line, heads.volumes, keepCoincident, [&](const auto& visible) {
            builder.appendLine(visible, lineIndices(useTemplate));
        });
    };
    if (!builder.appendFaces(body, triangleIndices(templated.body)) && (!hadBodyFaces || !body.fillParts.empty())) {
        for (std::size_t i = 0; i < corners.size(); ++i)
            appendClipped({corners[i], corners[(i + 1) % corners.size()]}, templated.body);
    }
    builder.appendFaces(heads.geometry, triangleIndices(templated.part));

    if (settings.fin) {
        const auto& finCorners = *settings.fin;
        auto fin = makeSquareSurface(finCorners);
        const bool hadFinFaces = !fin.fillParts.empty();
        trimOptionGeometry(fin, heads.volumes, true, true);
        if (!builder.appendFaces(fin, triangleIndices(templated.fin)) && (!hadFinFaces || !fin.fillParts.empty())) {
            for (std::size_t i = 1; i < finCorners.size(); ++i)
                appendClipped({finCorners[i - 1], finCorners[i]}, templated.fin, true);
        }
    }
    for (const auto& guide : guides) appendClipped(guide, templated.guideLine);
    if (settings.offsetEndpoint)
        builder.appendTransformedLine({MPoint::origin, *settings.offsetEndpoint}, lineIndices(templated.offsetLine));
    if (!builder.finish(corners)) {
        filled.vertices.push_back(MPoint::origin);
        filled.box.expand(MPoint::origin);
    }

    geometry.positions = std::move(filled.vertices);
    const auto containsEdge = [](const std::vector<unsigned int>& indices, unsigned int first, unsigned int second) {
        for (std::size_t i = 0; i < indices.size(); i += 2) {
            const auto a = indices[i], b = indices[i + 1];
            if ((a == first && b == second) || (a == second && b == first)) return true;
        }
        return false;
    };
    const auto appendUnique = [&](const std::vector<unsigned int>& lines, std::vector<unsigned int>& indices) {
        for (std::size_t i = 0; i < lines.size(); i += 2) {
            const auto first = lines[i], second = lines[i + 1];
            if (first == second || containsEdge(geometry.indices, first, second) ||
                (&indices != &geometry.indices && containsEdge(indices, first, second))) continue;
            indices.insert(indices.end(), {first, second});
        }
    };
    appendUnique(filled.lines, geometry.indices);
    appendUnique(templateLines, geometry.templateIndices);
    geometry.triangles = std::move(filled.triangles);
    geometry.bounds = filled.box;
}

namespace {

void applyPlanarShapeAdjustment(ShapeSettings& settings, const bdUtilNodes::fixedCube::AdjustmentSettings& adjustment) {
    settings.baseSpaceFaceScale = adjustment.faceScale;
    settings.rootSize = adjustment.rootSize;
    settings.size = adjustment.size;
    settings.translate = adjustment.translate;
    settings.rotateAngles = adjustment.rotate;
    settings.scale = adjustment.scale;
    settings.axisTranslate = adjustment.axisTranslate;
    settings.axisRotateAngles = adjustment.axisRotate;
    settings.axisScale = adjustment.axisScale;
}

void applyPartAndFinSettings(ShapeSettings& settings,
    const std::optional<bdUtilNodes::fixedCube::PartSettings>& part,
    const std::optional<bdUtilNodes::fixedCube::FinSettings>& fin) {
    if (part) {
        settings.part = std::isfinite(part->offset) && std::isfinite(part->size) &&
            std::isfinite(part->primarySizeScale) && std::isfinite(part->otherSizeScale) &&
            std::isfinite(part->lengthScale) && std::isfinite(part->widthScale) && std::isfinite(part->heightScale);
        settings.partShape = std::clamp<short>(part->shape, 0, 10);
        settings.partType = part->type == 1 ? 1 : 0;
        settings.partOffset = part->offset;
        settings.partSize = part->size;
        settings.partPrimarySizeScale = part->primarySizeScale;
        settings.partOtherSizeScale = part->otherSizeScale;
        settings.partLengthScale = part->lengthScale;
        settings.partWidthScale = part->widthScale;
        settings.partHeightScale = part->heightScale;
    }
    if (fin) {
        settings.fin = std::isfinite(fin->height) && std::isfinite(fin->widthScale);
        settings.finType = fin->tapered ? 1 : 0;
        settings.partFinHeight = fin->height;
        settings.finWidthScale = fin->widthScale;
    }
}

template<class Geometry>
void writePlanarShapeGeometry(Geometry& result, const PartGeometry& shape, bool filled, bool offsetTemplate) {
    const bdUtilNodes::fixedCube::AdjustmentSettings identity;
    const bdUtilNodes::fixedCube::AdjustmentTransform transform(identity, MVector::xAxis, MVector::yAxis, MVector::zAxis);
    bdUtilNodes::filledCube::ShapeGeometry buffers;
    std::vector<unsigned int> templateLines;
    FilledCubeGeometryBuilder builder(buffers, transform);
    if (filled) for (const auto& facePart : shape.fillParts) {
        auto& triangles = facePart.style == StrokeStyle::Template ? result.templateTriangles : buffers.triangles;
        builder.appendFacePart(facePart, triangles);
    }
    for (std::size_t index = 0; index < shape.strokes.size(); ++index) {
        const auto& stroke = shape.strokes[index];
        auto& lines = shape.strokeStyles[index] == StrokeStyle::Template ? templateLines : buffers.lines;
        for (unsigned int i = 1; i < stroke.length(); ++i) {
            builder.appendTransformedLine({stroke[i - 1], stroke[i]}, lines);
        }
    }
    if (shape.offsetLine.length() == 2) {
        auto& lines = offsetTemplate ? templateLines : buffers.lines;
        builder.appendTransformedLine({shape.offsetLine[0], shape.offsetLine[1]}, lines);
    }
    if (!builder.finish(std::array{shape.bounds.min(), shape.bounds.max()})) {
        buffers.vertices.push_back(MPoint::origin);
        buffers.box.expand(MPoint::origin);
    }

    result.positions = std::move(buffers.vertices);
    result.triangles = std::move(buffers.triangles);
    result.bounds = buffers.box;
    std::unordered_set<std::uint64_t> segments;
    segments.reserve((buffers.lines.size() + templateLines.size()) / 2);
    const auto appendUnique = [&](const std::vector<unsigned int>& lines, std::vector<unsigned int>& indices) {
        indices.reserve(lines.size());
        for (std::size_t i = 0; i < lines.size(); i += 2) {
            const auto a = lines[i], b = lines[i + 1];
            if (a == b) continue;
            const auto [first, second] = std::minmax(a, b);
            const auto key = (static_cast<std::uint64_t>(first) << 32) | second;
            if (segments.insert(key).second) indices.insert(indices.end(), {a, b});
        }
    };
    appendUnique(buffers.lines, result.indices);
    appendUnique(templateLines, result.templateIndices);
}

std::shared_ptr<const bdUtilNodes::squareShape::StaticGeometry> buildSolidGeometry(
    bdUtilNodes::fixedCube::SolidShapeKind kind, ShapeSettings settings, bool filled, bool offsetTemplate) {
    settings.shape = partPreset(static_cast<short>(kind));
    settings.fill = filled;
    settings.individualSphere = kind == bdUtilNodes::fixedCube::SolidShapeKind::sphere;
    settings.individualCylinder = kind == bdUtilNodes::fixedCube::SolidShapeKind::cylinder;
    settings.individualCapsule = kind == bdUtilNodes::fixedCube::SolidShapeKind::capsule;
    normalizeShapeSettings(settings);
    const bool roundBodyWithAxis = settings.individualCylinder || settings.individualCapsule;
    const bool preserveWideBounds = settings.wide &&
        (settings.individualCapsule || kind == bdUtilNodes::fixedCube::SolidShapeKind::circleArrowSpatial);
    if (filled || (roundBodyWithAxis && settings.wide)) {
        const ShapeTransform transform(settings);
        const auto origin = transformPoint(MPoint::origin, transform);
        auto span = settings.baseSpacePlus - settings.baseSpaceMinus;
        const unsigned int mainAxis = settings.axisSwap ? 1 : 0;
        if (settings.individualCapsule) {
            // 接合円が重なっても半球の主軸方向の厚みは残る。
            span[mainAxis] = std::abs(span[mainAxis]) + bodyAxisRadius(settings, false) + bodyAxisRadius(settings, true);
        } else if (kind == bdUtilNodes::fixedCube::SolidShapeKind::arrowSpatial ||
            kind == bdUtilNodes::fixedCube::SolidShapeKind::squareArrowSpatial ||
            kind == bdUtilNodes::fixedCube::SolidShapeKind::diamondArrowSpatial ||
            kind == bdUtilNodes::fixedCube::SolidShapeKind::circleArrowSpatial) {
            // 端座標が一致しても、横幅から求めた主軸方向の長さが本体に残る。
            span[mainAxis] = arrowRearDepth(settings) + bulkArrowFront(settings);
        }
        const auto x = transformPoint(MPoint(1, 0, 0), transform) - origin;
        const auto y = transformPoint(MPoint(0, 1, 0), transform) - origin;
        const auto z = transformPoint(MPoint(0, 0, 1), transform) - origin;
        const bool firstSecondArea = (x ^ y).length() > 1e-12;
        const bool bodyHasArea = (span.x != 0 && span.y != 0 && firstSecondArea) ||
            (span.x != 0 && span.z != 0 && (x ^ z).length() > 1e-12) ||
            (span.y != 0 && span.z != 0 && (y ^ z).length() > 1e-12);
        // 本体が線へ潰れたら、帯の開口境界に代えて元の輪郭を投影する。
        if (roundBodyWithAxis && settings.wide && !bodyHasArea) {
            settings.wide = false;
            settings.wideWidth = 0.0;
        }
        settings.crossLineBodyFacesOnly = bodyHasArea;
        settings.crossLineFinFacesOnly = span[mainAxis] != 0 && firstSecondArea;
        settings.crossLinePartFacesOnly = span.x != 0 && span.y != 0 && span.z != 0 && std::abs((x ^ y) * z) > 1e-12;
    }
    auto result = std::make_shared<bdUtilNodes::squareShape::StaticGeometry>();
    const auto geometry = makeBaseGeometry(settings);
    writePlanarShapeGeometry(*result, *geometry, filled, offsetTemplate);
    if (preserveWideBounds) {
        constexpr auto limit = std::numeric_limits<float>::max();
        for (const auto& point : {geometry->bounds.min(), geometry->bounds.max()}) {
            if (std::abs(point.x) <= limit && std::abs(point.y) <= limit && std::abs(point.z) <= limit) {
                result->bounds.expand(point);
            }
        }
    }
    return result;
}

}

#if !defined(BD_CUBE_RESEARCH_FIXED_BASE) && !defined(BD_CUBE_RESEARCH_FIN)
bool bdUtilNodes::fixedCube::ShapeAttributes::readSolidGeometry(SolidShapeKind kind, const MObject& node,
    std::shared_ptr<const squareShape::StaticGeometry>& output, bool filled) const {
    ShapeSettings settings;
    bool drawFin;
    double endpoints[3][2];
    fixedCube::AdjustmentSettings adjustment;
    if (!readBaseSettings(node, settings.firstAxis, settings.secondAxis, endpoints, settings.guideLine, drawFin) ||
        !adjustments.read(node, adjustment)) return false;
    for (unsigned int axis = 0; axis < 3; ++axis) {
        const auto first = endpoints[axis][0], last = endpoints[axis][1];
        if (!std::isfinite(first) || !std::isfinite(last) || !std::isfinite(last - first)) {
            auto empty = std::make_shared<squareShape::StaticGeometry>();
            empty->positions.push_back(MPoint::origin);
            empty->bounds.expand(MPoint::origin);
            output = std::move(empty);
            return true;
        }
        settings.baseSpaceMinus[axis] = first;
        settings.baseSpacePlus[axis] = last;
    }
    applyPlanarShapeAdjustment(settings, adjustment);

    MStatus status;
    settings.axisSwap = MPlug(node, axisSwap).asBool(&status);
    if (!status) return false;
    settings.wide = MPlug(node, wide).asBool(&status);
    if (!status) return false;
    if (settings.wide) {
        const auto width = MPlug(node, wideWidth).asMDistance(&status).asCentimeters();
        if (!status) return false;
        settings.wideWidth = std::isfinite(width) ? std::max(0.0, width) : 0.0;
    }
    settings.showOffsetLine = MPlug(node, offsetLine).asBool(&status);
    if (!status) return false;

    std::optional<fixedCube::PartSettings> part;
    std::optional<fixedCube::FinSettings> finSettings;
    if (!readPartSettings(node, part)) return false;
    if (drawFin && !finAttributes.read(node, finSettings.emplace())) return false;
    if (finSettings && finSettings->height == 0.0) finSettings.reset();
    applyPartAndFinSettings(settings, part, finSettings);

    controllerTemplate::Settings templating;
    if (!templateAttributes.read(node, filled, templating)) return false;
    settings.templateLine = templating.body;
    settings.templateLineRate = filled ? 1.0 : templating.rate;
    settings.templateLineInvert = !filled && templating.invert;
    settings.templateFill = filled && templating.body;
    settings.partTemplate = templating.part;
    settings.finTemplate = templating.fin;
    settings.guideLineTemplate = templating.guideLine;

    if (settings.firstAxis == 0 && settings.secondAxis == 2 && !settings.axisSwap &&
        !settings.wide && !settings.guideLine && !settings.showOffsetLine && !settings.part && !settings.fin &&
        !templating.body && !adjustment.hasFaceScale() && !adjustment.hasTransform() && !hasBaseSpaceMapping(settings)) {
        output.reset();
    } else output = buildSolidGeometry(kind, settings, filled, templating.offsetLine);
    return true;
}
#endif

const bdUtilNodes::squareShape::StaticGeometry& bdUtilNodes::sphereShape::stockGeometry(bool filled) {
    if (filled) {
        static const auto sphere = buildSolidGeometry(fixedCube::SolidShapeKind::sphere, {}, true, false);
        return *sphere;
    }
    static const auto rings = buildSolidGeometry(fixedCube::SolidShapeKind::sphere, {}, false, false);
    return *rings;
}

const bdUtilNodes::squareShape::StaticGeometry& bdUtilNodes::octahedronShape::stockGeometry(bool filled) {
    if (filled) {
        static const auto surface = buildSolidGeometry(fixedCube::SolidShapeKind::octahedron, {}, true, false);
        return *surface;
    }
    static const auto edges = buildSolidGeometry(fixedCube::SolidShapeKind::octahedron, {}, false, false);
    return *edges;
}

const bdUtilNodes::squareShape::StaticGeometry& bdUtilNodes::cylinderShape::stockGeometry(bool filled) {
    if (filled) {
        static const auto surface = buildSolidGeometry(fixedCube::SolidShapeKind::cylinder, {}, true, false);
        return *surface;
    }
    static const auto outline = buildSolidGeometry(fixedCube::SolidShapeKind::cylinder, {}, false, false);
    return *outline;
}

const bdUtilNodes::squareShape::StaticGeometry& bdUtilNodes::capsuleShape::stockGeometry(bool filled) {
    if (filled) {
        static const auto surface = buildSolidGeometry(fixedCube::SolidShapeKind::capsule, {}, true, false);
        return *surface;
    }
    static const auto outline = buildSolidGeometry(fixedCube::SolidShapeKind::capsule, {}, false, false);
    return *outline;
}

const bdUtilNodes::squareShape::StaticGeometry& bdUtilNodes::squareArrowAxialShape::stockGeometry(bool filled) {
    if (filled) {
        static const auto surface = buildSolidGeometry(fixedCube::SolidShapeKind::squareArrowAxial, {}, true, false);
        return *surface;
    }
    static const auto outline = buildSolidGeometry(fixedCube::SolidShapeKind::squareArrowAxial, {}, false, false);
    return *outline;
}

const bdUtilNodes::squareShape::StaticGeometry& bdUtilNodes::diamondArrowAxialShape::stockGeometry(bool filled) {
    if (filled) {
        static const auto surface = buildSolidGeometry(fixedCube::SolidShapeKind::diamondArrowAxial, {}, true, false);
        return *surface;
    }
    static const auto outline = buildSolidGeometry(fixedCube::SolidShapeKind::diamondArrowAxial, {}, false, false);
    return *outline;
}

const bdUtilNodes::squareShape::StaticGeometry& bdUtilNodes::circleArrowAxialShape::stockGeometry(bool filled) {
    if (filled) {
        static const auto surface = buildSolidGeometry(fixedCube::SolidShapeKind::circleArrowAxial, {}, true, false);
        return *surface;
    }
    static const auto outline = buildSolidGeometry(fixedCube::SolidShapeKind::circleArrowAxial, {}, false, false);
    return *outline;
}

const bdUtilNodes::squareShape::StaticGeometry& bdUtilNodes::arrowSpatialShape::stockGeometry(bool filled) {
    if (filled) {
        static const auto surface = buildSolidGeometry(fixedCube::SolidShapeKind::arrowSpatial, {}, true, false);
        return *surface;
    }
    static const auto outline = buildSolidGeometry(fixedCube::SolidShapeKind::arrowSpatial, {}, false, false);
    return *outline;
}

const bdUtilNodes::squareShape::StaticGeometry& bdUtilNodes::squareArrowSpatialShape::stockGeometry(bool filled) {
    if (filled) {
        static const auto surface = buildSolidGeometry(fixedCube::SolidShapeKind::squareArrowSpatial, {}, true, false);
        return *surface;
    }
    static const auto outline = buildSolidGeometry(fixedCube::SolidShapeKind::squareArrowSpatial, {}, false, false);
    return *outline;
}

const bdUtilNodes::squareShape::StaticGeometry& bdUtilNodes::diamondArrowSpatialShape::stockGeometry(bool filled) {
    if (filled) {
        static const auto surface = buildSolidGeometry(fixedCube::SolidShapeKind::diamondArrowSpatial, {}, true, false);
        return *surface;
    }
    static const auto outline = buildSolidGeometry(fixedCube::SolidShapeKind::diamondArrowSpatial, {}, false, false);
    return *outline;
}

const bdUtilNodes::squareShape::StaticGeometry& bdUtilNodes::circleArrowSpatialShape::stockGeometry(bool filled) {
    if (filled) {
        static const auto surface = buildSolidGeometry(fixedCube::SolidShapeKind::circleArrowSpatial, {}, true, false);
        return *surface;
    }
    static const auto outline = buildSolidGeometry(fixedCube::SolidShapeKind::circleArrowSpatial, {}, false, false);
    return *outline;
}

std::shared_ptr<const bdUtilNodes::squareShape::StaticGeometry> bdUtilNodes::squareShape::detail::buildPresetGeometry(
    PlanarKind kind, const PlanarSettings& source, bool filled, const TemplateSettings& templating) {
    auto result = std::make_shared<squareShape::StaticGeometry>();
    const auto& offset = source.offsets;
    if (!std::all_of(offset.begin(), offset.end(), [](double value) { return std::isfinite(value); }) ||
        !std::isfinite(offset[0] + offset[1]) || !std::isfinite(offset[3] + offset[4])) {
        result->positions.push_back(MPoint::origin);
        result->bounds.expand(MPoint::origin);
        return result;
    }

    ShapeSettings settings;
    settings.shape = partPreset(static_cast<short>(kind));
    settings.fill = filled;
    settings.firstAxis = source.firstAxis;
    settings.secondAxis = source.secondAxis;
    settings.wide = source.wide;
    settings.wideWidth = source.wideWidth;
    settings.guideLine = source.guideLine;
    settings.showOffsetLine = source.offsetLine;
    settings.templateLine = templating.body;
    settings.templateLineRate = filled ? 1.0 : templating.rate;
    settings.templateLineInvert = !filled && templating.invert;
    settings.templateFill = filled && templating.body;
    settings.partTemplate = templating.part;
    settings.finTemplate = templating.fin;
    settings.guideLineTemplate = templating.guideLine;
    // 第2軸は平面の位置を変え、Fin と Part の高さの基準は保つ。
    settings.baseSpaceMinus = MVector(-offset[1], offset[2] - 0.5, -offset[4]);
    settings.baseSpacePlus = MVector(offset[0], offset[2] + 0.5, offset[3]);
    applyPlanarShapeAdjustment(settings, source.adjustment);
    applyPartAndFinSettings(settings, source.part, source.fin);
    normalizeShapeSettings(settings);

    if (filled) {
        const ShapeTransform transform(settings);
        const auto origin = transformPoint(MPoint::origin, transform);
        const auto x = transformPoint(MPoint(1, 0, 0), transform) - origin;
        const auto y = transformPoint(MPoint(0, 1, 0), transform) - origin;
        const auto z = transformPoint(MPoint(0, 0, 1), transform) - origin;
        const bool spansThird = offset[3] != -offset[4];
        // 平面の矢印は主軸の両端が重なっても横幅から最小の長さを確保する。
        const bool spansFirst = offset[0] != -offset[1] || (spansThird && isPlanarArrowBody(settings));
        settings.crossLineBodyFacesOnly = spansFirst && spansThird && (x ^ z).length() > 1e-12;
        settings.crossLineFinFacesOnly = spansFirst && (x ^ y).length() > 1e-12;
        settings.crossLinePartFacesOnly = spansFirst && spansThird && std::abs((x ^ y) * z) > 1e-12;
    }

    writePlanarShapeGeometry(*result, *makeBaseGeometry(settings), filled, templating.offsetLine);
    return result;
}

const bdUtilNodes::squareShape::StaticGeometry& bdUtilNodes::gearShape::stockGeometry(bool filled) {
    using namespace squareShape::detail;
    if (filled) {
        static const auto surface = buildPresetGeometry(PlanarKind::gear, {}, true, {});
        return *surface;
    }
    static const auto outline = buildPresetGeometry(PlanarKind::gear, {}, false, {});
    return *outline;
}

const bdUtilNodes::squareShape::StaticGeometry& bdUtilNodes::circleShape::stockGeometry(bool filled) {
    using namespace squareShape::detail;
    if (filled) {
        static const auto disk = buildPresetGeometry(PlanarKind::circle, {}, true, {});
        return *disk;
    }
    static const auto outline = buildPresetGeometry(PlanarKind::circle, {}, false, {});
    return *outline;
}

const bdUtilNodes::squareShape::StaticGeometry& bdUtilNodes::diamondShape::stockGeometry(bool filled) {
    using namespace squareShape::detail;
    if (filled) {
        static const auto surface = buildPresetGeometry(PlanarKind::diamond, {}, true, {});
        return *surface;
    }
    static const auto outline = buildPresetGeometry(PlanarKind::diamond, {}, false, {});
    return *outline;
}

const bdUtilNodes::squareShape::StaticGeometry& bdUtilNodes::triangleShape::stockGeometry(bool filled) {
    using namespace squareShape::detail;
    if (filled) {
        static const auto surface = buildPresetGeometry(PlanarKind::triangle, {}, true, {});
        return *surface;
    }
    static const auto outline = buildPresetGeometry(PlanarKind::triangle, {}, false, {});
    return *outline;
}

const bdUtilNodes::squareShape::StaticGeometry& bdUtilNodes::arrowPlanarShape::stockGeometry(bool filled) {
    using namespace squareShape::detail;
    if (filled) {
        static const auto surface = buildPresetGeometry(PlanarKind::arrowPlanar, {}, true, {});
        return *surface;
    }
    static const auto outline = buildPresetGeometry(PlanarKind::arrowPlanar, {}, false, {});
    return *outline;
}

const bdUtilNodes::squareShape::StaticGeometry& bdUtilNodes::squareArrowPlanarShape::stockGeometry(bool filled) {
    using namespace squareShape::detail;
    if (filled) {
        static const auto surface = buildPresetGeometry(PlanarKind::squareArrowPlanar, {}, true, {});
        return *surface;
    }
    static const auto outline = buildPresetGeometry(PlanarKind::squareArrowPlanar, {}, false, {});
    return *outline;
}

const bdUtilNodes::squareShape::StaticGeometry& bdUtilNodes::diamondArrowPlanarShape::stockGeometry(bool filled) {
    using namespace squareShape::detail;
    if (filled) {
        static const auto surface = buildPresetGeometry(PlanarKind::diamondArrowPlanar, {}, true, {});
        return *surface;
    }
    static const auto outline = buildPresetGeometry(PlanarKind::diamondArrowPlanar, {}, false, {});
    return *outline;
}

const bdUtilNodes::squareShape::StaticGeometry& bdUtilNodes::circleArrowPlanarShape::stockGeometry(bool filled) {
    using namespace squareShape::detail;
    if (filled) {
        static const auto surface = buildPresetGeometry(PlanarKind::circleArrowPlanar, {}, true, {});
        return *surface;
    }
    static const auto outline = buildPresetGeometry(PlanarKind::circleArrowPlanar, {}, false, {});
    return *outline;
}

std::shared_ptr<const bdUtilNodes::squareShape::StaticGeometry> bdUtilNodes::arcShape::buildGeometry(
    const GeometrySettings& source, ArcKind kind, bool filled) {
    ShapeSettings settings;
    settings.shape = partPreset(static_cast<short>(kind));
    settings.fill = filled;
    settings.circleAngle = std::clamp(source.angle, 0.0, 2.0 * kPi);
    settings.partOffsetAngle = (settings.circleAngle - kPi) * 0.5;
    settings.firstAxis = source.firstAxis;
    settings.secondAxis = source.secondAxis;
    settings.wide = source.wide;
    settings.wideWidth = source.wideWidth;
    settings.showOffsetLine = source.offsetLine;
    const auto& templating = source.templating;
    // Fill で帯の幅がなくても本体は線として残るため、その線も本体全体の設定に従う。
    settings.templateLine = templating.body;
    settings.templateLineRate = filled ? 1.0 : templating.rate;
    settings.templateLineInvert = !filled && templating.invert;
    settings.templateFill = filled && templating.body;
    settings.partTemplate = templating.part;

    // offset2 は円の平面位置を動かし、軸方向の帯幅と Part の高さを保つ。
    const auto& offset = source.offsets;
    settings.baseSpaceMinus = MVector(-offset[1], offset[2] - 0.5, -offset[4]);
    settings.baseSpacePlus = MVector(offset[0], offset[2] + 0.5, offset[3]);
    applyPlanarShapeAdjustment(settings, source.adjustment);

    const auto& part = source.part;
    if (part && settings.circleAngle > 0.0 && part->size != 0.0) {
        settings.part = true;
        settings.partShape = std::clamp<short>(part->shape, 0, 10);
        settings.partType = std::clamp<short>(part->type, 0, 2);
        settings.partOffset = part->offset;
        settings.partSize = part->size;
        settings.partOtherSizeScale = 1.0;
        settings.partLengthScale = part->lengthScale;
        settings.partWidthScale = part->widthScale;
        settings.partHeightScale = part->heightScale;
    }
    normalizeShapeSettings(settings);
    const auto arc = makeBaseGeometry(settings);

    auto result = std::make_shared<squareShape::StaticGeometry>();
    writePlanarShapeGeometry(*result, *arc, filled, templating.offsetLine);
    return result;
}

const std::shared_ptr<const bdUtilNodes::squareShape::StaticGeometry>& bdUtilNodes::arcShape::stockGeometry() {
    static const auto geometry = buildGeometry({}, ArcKind::radial, false);
    return geometry;
}

const std::shared_ptr<const bdUtilNodes::squareShape::StaticGeometry>& bdUtilNodes::crossArcRadialShape::stockGeometry() {
    static const auto geometry = arcShape::buildGeometry({}, arcShape::ArcKind::crossRadial, false);
    return geometry;
}

const std::shared_ptr<const bdUtilNodes::squareShape::StaticGeometry>& bdUtilNodes::crossArcAxialShape::stockGeometry() {
    return crossArcRadialShape::stockGeometry();
}

void bdUtilNodes::lineShape::detail::buildCrossGeometry(StaticGeometry& geometry, const LineSettings& line,
    const CrossLineSettings& cross, const fixedCube::AdjustmentSettings& adjustment,
    short firstAxis, short secondAxis, LineKind kind, bool filled) {
    for (const auto value : {line.negative, line.positive, cross.secondNegative, cross.secondPositive,
            cross.thirdNegative, cross.thirdPositive}) {
        if (!std::isfinite(value)) {
            geometry.positions.push_back(MPoint::origin);
            geometry.bounds.expand(MPoint::origin);
            return;
        }
    }
    const bool spatial = kind == LineKind::crossLine3Axis;
    ShapeSettings settings;
    settings.shape = partPreset(spatial ? 5 : 53);
    settings.firstAxis = firstAxis;
    settings.secondAxis = secondAxis;
    settings.baseSpaceMinus = MVector(line.negative, cross.secondNegative, cross.thirdNegative);
    settings.baseSpacePlus = MVector(line.positive, cross.secondPositive, cross.thirdPositive);
    applyPlanarShapeAdjustment(settings, adjustment);
    settings.fill = filled;
    if (filled && adjustment.size != 0.0 && adjustment.rootSize != 0.0) {
        // 面が残るかは、軸回転の前後でどの軸をゼロにするかで決まる。
        const auto axes = resolveSignedShapeAxes(firstAxis, secondAxis);
        const auto first = axes.first.vector(), second = axes.second.vector();
        const auto retainedComponents = [](const MVector& scale) {
            return MVector(scale.x != 0.0, scale.y != 0.0, scale.z != 0.0);
        };
        fixedCube::AdjustmentSettings projection;
        projection.axisRotate = adjustment.axisRotate;
        projection.axisScale = retainedComponents(adjustment.axisScale);
        projection.scale = retainedComponents(adjustment.scale);
        const fixedCube::AdjustmentTransform transform(projection, first, second, first ^ second);
        const auto x = transform.point(MPoint(1, 0, 0)) - MPoint::origin;
        const auto y = transform.point(MPoint(0, 1, 0)) - MPoint::origin;
        const auto z = transform.point(MPoint(0, 0, 1)) - MPoint::origin;
        const bool firstSpan = line.negative != line.positive;
        const bool secondSpan = !spatial || cross.secondNegative != cross.secondPositive;
        const bool thirdSpan = cross.thirdNegative != cross.thirdPositive;
        const bool firstSecondArea = firstSpan && secondSpan && (x ^ y).length() > 1e-12;
        settings.crossLineBodyFacesOnly = (firstSpan && thirdSpan && (x ^ z).length() > 1e-12) ||
            (spatial && (firstSecondArea || (secondSpan && thirdSpan && (y ^ z).length() > 1e-12)));
        settings.crossLineFinFacesOnly = firstSecondArea;
        // 端ごとに面の向きが異なる Part は、縮退時にすべての代替線を残す。
        settings.crossLinePartFacesOnly = firstSpan && secondSpan && thirdSpan &&
            projection.scale == MVector(1, 1, 1) && projection.axisScale == MVector(1, 1, 1);
    }
    settings.wide = line.wideWidth > (spatial ? 2e-12 : 1e-12);
    settings.wideWidth = line.wideWidth;
    settings.guideLine = settings.wide && line.guideLine;
    settings.showOffsetLine = line.offsetLine;
    const auto& templates = line.templateSettings;
    settings.templateLine = templates.body;
    settings.templateLineRate = filled ? 1.0 : templates.rate;
    settings.templateLineInvert = !filled && templates.invert;
    settings.templateFill = filled && templates.body;
    settings.partTemplate = templates.part;
    settings.finTemplate = templates.fin;
    settings.guideLineTemplate = templates.guideLine;
    applyPartAndFinSettings(settings, line.part, line.fin);
    normalizeShapeSettings(settings);
    writePlanarShapeGeometry(geometry, *makeBaseGeometry(settings), filled, templates.offsetLine);
}

void bdUtilNodes::lineShape::detail::buildGeometry(StaticGeometry& geometry, const LineSettings& line,
    const fixedCube::AdjustmentTransform& transform, bool filled) {
    const MPoint negative(line.negative, 0, 0), positive(line.positive, 0, 0);
    const auto center = negative.x * 0.5 + positive.x * 0.5;
    const bool wide = std::isfinite(line.wideWidth) && line.wideWidth > 1e-12;
    const MVector across(0, 0, wide ? line.wideWidth * 0.5 : 0.0);
    const auto finite = [](const auto& point) {
        return std::isfinite(point.x) && std::isfinite(point.y) && std::isfinite(point.z);
    };
    ShapeSettings settings;
    settings.shape = partPreset(wide ? 104 : 1);
    settings.fill = filled;
    OptionHeads heads;
    std::vector<OptionSite> sites;
    if (const auto& part = line.part; part && finite(negative) && finite(positive)) {
        settings.part = true;
        settings.partShape = std::clamp<short>(part->shape, 0, 10);
        settings.partOffset = part->offset;
        settings.partSize = part->size;
        settings.partLengthScale = part->lengthScale;
        settings.partWidthScale = part->widthScale;
        settings.partHeightScale = part->heightScale;
        const bool both = part->type == 1;
        const auto addSite = [&](const MPoint& endpoint, double sign, double scale) {
            if (std::isfinite(scale) && scale != 0.0) {
                sites.push_back({endpoint, MVector(sign, 0, 0), MVector(0, 0, -sign), false, scale});
            }
        };
        addSite(positive, 1.0, both ? part->primarySizeScale : 1.0);
        if (both) addSite(negative, -1.0, part->otherSizeScale);
        if (!sites.empty() && std::isfinite(settings.partOffset) && std::isfinite(partLength(settings)) &&
            std::isfinite(partWidth(settings)) && std::isfinite(partHeight(settings))) {
            heads = makeOptionHeads(settings, false, &sites);
            const bool validStrokes = std::all_of(heads.geometry.strokes.begin(), heads.geometry.strokes.end(),
                [&](const auto& stroke) { return std::all_of(stroke.begin(), stroke.end(), finite); });
            const bool validVolumes = std::all_of(heads.volumes.begin(), heads.volumes.end(), [&](const auto& volume) {
                return std::all_of(volume.begin(), volume.end(), [&](const auto& plane) {
                    return finite(plane.normal) && std::isfinite(plane.distance);
                });
            });
            if (!validStrokes || !validVolumes) heads = {};
        }
        if (heads.stops.empty()) sites.clear();
    }

    auto first = negative, last = positive;
    // 端の部品で線を短縮する。元から交差している端点は指定順のまま扱う。
    if (negative.x <= positive.x) {
        for (std::size_t i = 0; i < sites.size(); ++i) {
            const auto& site = sites[i];
            if (site.along.x > 0) last.x = heads.stops[i];
            else first.x = -heads.stops[i];
        }
        if (first.x > last.x) first.x = last.x = std::clamp(center, last.x, first.x);
    }
    const std::array<MPoint, 4> corners{first - across, last - across, last + across, first + across};
    PartBuilder body(filled);
    if (wide) {
        body.stroke({corners[0], corners[1], corners[2], corners[3], corners[0]});
        body.quad(corners[0], corners[1], corners[2], corners[3]);
        auto volume = optionPlanarVolume({corners[0], corners[1], corners[2], corners[3]});
        if (!volume.empty()) trimOptionStrokes(heads.geometry, {std::move(volume)});
    } else body.stroke({first, last});
    trimOptionGeometry(body.geometry, heads.volumes, filled);

    filledCube::ShapeGeometry result;
    std::vector<unsigned int> templateLines;
    FilledCubeGeometryBuilder builder(result, transform);
    const auto& templated = line.templateSettings;
    const auto lineIndices = [&](bool useTemplate) -> std::vector<unsigned int>& {
        return useTemplate ? templateLines : result.lines;
    };
    const auto triangleIndices = [&](bool useTemplate) -> std::vector<unsigned int>& {
        return useTemplate ? geometry.templateTriangles : result.triangles;
    };
    const auto append = [&](const PartGeometry& source, bool useTemplate) {
        if (builder.appendFaces(source, triangleIndices(useTemplate))) return;
        for (const auto& stroke : source.strokes) {
            for (unsigned int i = 1; i < stroke.length(); ++i)
                builder.appendLine({stroke[i - 1], stroke[i]}, lineIndices(useTemplate));
        }
    };
    const auto appendClipped = [&](const OptionSegment& segment, bool useTemplate) {
        visitOutsideOptionSegments(segment, heads.volumes, false, [&](const auto& visible) {
            builder.appendLine(visible, lineIndices(useTemplate));
        });
    };
    if (!templated.body || filled || templated.rate == 0 || templated.rate == 1) {
        append(body.geometry, templated.body);
    } else {
        // 接合で切り欠く前の両端を基準に、中央または Part の反対側から区間を取る。
        const bool atEnd = line.part && line.part->type != 1 && !sites.empty();
        const auto extent = positive.x - negative.x;
        const auto parameter = [&](double x) {
            return extent != 0 && std::isfinite(extent) ? (x - negative.x) / extent : 0.5;
        };
        const auto low = (1 - templated.rate) * 0.5;
        const auto high = (1 + templated.rate) * 0.5;
        for (const auto& stroke : body.geometry.strokes) {
            for (unsigned int i = 1; i < stroke.length(); ++i) {
                const auto& a = stroke[i - 1];
                const auto& b = stroke[i];
                const auto delta = b - a;
                const auto begin = parameter(a.x);
                const auto span = parameter(b.x) - begin;
                std::array<double, 4> cuts{0.0, 1.0};
                std::size_t count = 2;
                if (span != 0) {
                    const auto addCut = [&](double boundary) {
                        const auto cut = (boundary - begin) / span;
                        if (cut > 0 && cut < 1) cuts[count++] = cut;
                    };
                    if (atEnd) addCut(templated.rate);
                    else {
                        addCut(low);
                        addCut(high);
                    }
                }
                std::sort(cuts.begin(), cuts.begin() + count);
                auto start = a;
                for (std::size_t j = 1; j < count; ++j) {
                    const auto end = j + 1 == count ? b : a + delta * cuts[j];
                    const auto middle = begin + span * (cuts[j - 1] + cuts[j]) * 0.5;
                    const bool isTemplate = atEnd ? middle < templated.rate : middle > low && middle < high;
                    builder.appendLine({start, end}, lineIndices(isTemplate != templated.invert));
                    start = end;
                }
            }
        }
    }
    append(heads.geometry, templated.part);

    if (line.fin && std::isfinite(line.fin->height) && std::isfinite(line.fin->widthScale)) {
        const auto& fin = *line.fin;
        const auto scale = [&](double x) { return center + (x - center) * fin.widthScale; };
        const MPoint a(scale(negative.x), fin.height, 0), b(scale(positive.x), fin.tapered ? 0.0 : fin.height, 0);
        const auto [low, high] = std::minmax(negative.x, positive.x);
        const MPoint start(fin.tapered ? std::clamp(a.x, low, high) : a.x, 0, 0);
        const MPoint end(fin.tapered ? std::clamp(b.x, low, high) : b.x, 0, 0);
        PartBuilder finGeometry(filled);
        finGeometry.stroke({start, a, b, end});
        finGeometry.quad(start, a, b, end);
        trimOptionGeometry(finGeometry.geometry, heads.volumes, filled, true);
        append(finGeometry.geometry, templated.fin);
    }
    if (wide && line.guideLine) {
        appendClipped({first, last}, templated.guideLine);
        const auto [low, high] = std::minmax(first.x, last.x);
        const MPoint crossCenter(std::clamp(center, low, high), 0, 0);
        appendClipped({crossCenter - across, crossCenter + across}, templated.guideLine);
    }
    if (settings.partShape <= 1 && ((!wide && !filled) || (wide && line.guideLine))) {
        for (const auto& site : sites) {
            const auto& endpoint = site.along.x > 0 ? last : first;
            builder.appendLine({endpoint, optionPartTip(site, settings)}, lineIndices(templated.part));
        }
    }
    if (line.offsetLine) builder.appendTransformedLine({MPoint::origin, transform.point(MPoint(center, 0, 0))},
        lineIndices(templated.offsetLine));
    if (!builder.finish(corners)) {
        result.vertices.push_back(MPoint::origin);
        result.box.expand(MPoint::origin);
    }

    geometry.positions = std::move(result.vertices);
    geometry.triangles = std::move(result.triangles);
    geometry.bounds = result.box;
    const auto containsEdge = [](const std::vector<unsigned int>& edges, unsigned int a, unsigned int b) {
        for (std::size_t i = 0; i < edges.size(); i += 2) {
            const auto c = edges[i], d = edges[i + 1];
            if ((a == c && b == d) || (a == d && b == c)) return true;
        }
        return false;
    };
    const auto appendUnique = [&](const std::vector<unsigned int>& source, std::vector<unsigned int>& target) {
        target.clear();
        for (std::size_t i = 0; i < source.size(); i += 2) {
            const auto a = source[i], b = source[i + 1];
            if (a == b || containsEdge(target, a, b) ||
                (&target != &geometry.indices && containsEdge(geometry.indices, a, b))) continue;
            target.insert(target.end(), {a, b});
        }
    };
    appendUnique(result.lines, geometry.indices);
    appendUnique(templateLines, geometry.templateIndices);
}
#endif

bdUtilNodes::fixedCube::IndexedLines bdUtilNodes::fixedCube::makeCubeLines(const PartSettings* part,
    double wideWidth, const double (&endpoints)[3][2], const std::array<double, 12>& faceScale,
    const MPoint (&bodyPositions)[8], const MPoint* finPositions, bool guideLine, bool swapAxes,
    const controllerTemplate::Settings* templateOptions) {
    const auto settings = fixedCubeSettings(endpoints, faceScale, swapAxes);
    const auto surface = makeFixedCubeSurface(bodyPositions, swapAxes);
    const auto wide = wideWidth > 1e-12 ? makeFixedCubeWide(settings, surface, wideWidth) : PartGeometry{};
    const auto heads = part ? makeFixedCubePartHeads(settings, *part, surface, bodyPositions) : OptionHeads{};
    if (!templateOptions && wide.strokes.empty() && heads.geometry.strokes.empty() && heads.volumes.empty()) return {};

    IndexedLines result;
    result.hasPart = !heads.geometry.strokes.empty() || !heads.volumes.empty();
    result.templateOffset = templateOptions && templateOptions->offsetLine;
    result.vertices.assign(bodyPositions, bodyPositions + bodyVertexCount);
    if (guideLine) {
        const auto centers = fixedCubeFaceCenters(bodyPositions);
        result.vertices.insert(result.vertices.end(), centers.begin(), centers.end());
    }
    const auto finStart = static_cast<unsigned int>(result.vertices.size());
    if (finPositions) result.vertices.insert(result.vertices.end(), finPositions, finPositions + finVertexCount);

    std::unordered_map<DrawPointBits, unsigned int, DrawPointBitsHash> lookup;
    lookup.reserve(result.vertices.size() + (wide.strokes.size() + heads.geometry.strokes.size()) * 2);
    for (unsigned int i = 0; i < result.vertices.size(); ++i) lookup.emplace(drawPointBits(result.vertices[i]), i);
    const auto vertexIndex = [&](const MPoint& point) {
        const auto entry = lookup.emplace(drawPointBits(point), static_cast<unsigned int>(result.vertices.size()));
        if (entry.second) result.vertices.push_back(point);
        return entry.first->second;
    };
    const auto appendSegment = [&](const OptionSegment& segment, bool templated) {
        if ((segment[1] - segment[0]).length() <= 1e-10) return;
        auto& target = templated ? result.templateIndices : result.indices;
        target.push_back(vertexIndex(segment[0]));
        target.push_back(vertexIndex(segment[1]));
    };
    const auto splitBody = [&](const OptionSegment& source, const OptionSegment& visible) {
        const auto direction = source[1] - source[0];
        const auto delta = visible[1] - visible[0];
        const double lengthSquared = direction * direction;
        if (!(lengthSquared > 1e-20)) return;
        const double rate = templateOptions->rate;
        const auto first = ((visible[0] - source[0]) * direction) / lengthSquared;
        const auto span = (delta * direction) / lengthSquared;
        std::array<double, 4> cuts{0, 1};
        std::size_t count = 2;
        if (std::abs(span) > 1e-10 && rate > 0 && rate < 1) {
            for (const auto boundary : {rate * 0.5, 1 - rate * 0.5}) {
                const auto cut = (boundary - first) / span;
                if (cut > 1e-10 && cut < 1 - 1e-10) cuts[count++] = cut;
            }
            std::sort(cuts.begin(), cuts.begin() + count);
        }
        for (std::size_t i = 1; i < count; ++i) {
            const auto middle = first + span * (cuts[i - 1] + cuts[i]) * 0.5;
            const bool atEnd = rate == 1 || middle < rate * 0.5 || middle > 1 - rate * 0.5;
            appendSegment({i == 1 ? visible[0] : visible[0] + delta * cuts[i - 1],
                i == count - 1 ? visible[1] : visible[0] + delta * cuts[i]}, atEnd != templateOptions->invert);
        }
    };
    bool changed = result.templateOffset;
    const auto appendEdge = [&](unsigned int a, unsigned int b, bool keepCoincident, bool templated, bool split) {
        if (heads.volumes.empty()) {
            if (split) {
                const OptionSegment source{result.vertices[a], result.vertices[b]};
                splitBody(source, source);
                changed = true;
            } else {
                auto& target = templated ? result.templateIndices : result.indices;
                target.insert(target.end(), {a, b});
                changed |= templated;
            }
            return;
        }
        // 頂点が追加されても参照が失効しないよう、切断判定の両端を保持する。
        const OptionSegment source{result.vertices[a], result.vertices[b]};
        auto& target = templated ? result.templateIndices : result.indices;
        const auto start = target.size();
        visitOutsideOptionSegments(source, heads.volumes, keepCoincident, [&](const auto& segment) {
            if (split) {
                splitBody(source, segment);
                return;
            }
            if ((segment[1] - segment[0]).length() <= 1e-10) return;
            target.push_back(segment[0] == source[0] ? a : vertexIndex(segment[0]));
            target.push_back(segment[1] == source[1] ? b : vertexIndex(segment[1]));
        });
        changed |= split || templated || target.size() != start + 2 || target[start] != a || target[start + 1] != b;
    };
    const bool split = templateOptions && templateOptions->body;
    for (unsigned int i = 0; i < indexCount; i += 2) appendEdge(indices[i], indices[i + 1], false, false, split);
    if (finPositions) {
        for (unsigned int i = 0; i < finIndexCount; i += 2) {
            appendEdge(finStart + finIndices[i], finStart + finIndices[i + 1], true,
                templateOptions && templateOptions->fin, false);
        }
    }
    if (guideLine) {
        for (unsigned int i = bodyVertexCount; i < finStart; i += 2)
            appendEdge(i, i + 1, false, templateOptions && templateOptions->guideLine, false);
    }
    for (const auto& stroke : wide.strokes) {
        for (unsigned int i = 1; i < stroke.length(); ++i) {
            const OptionSegment source{stroke[i - 1], stroke[i]};
            visitOutsideOptionSegments(source, heads.volumes, false, [&](const auto& visible) {
                const auto count = result.indices.size();
                if (split) splitBody(source, visible);
                else appendSegment(visible, false);
                changed |= split || result.indices.size() != count;
            });
        }
    }
    for (const auto& stroke : heads.geometry.strokes) {
        for (unsigned int i = 1; i < stroke.length(); ++i) {
            const auto count = result.indices.size() + result.templateIndices.size();
            appendSegment({stroke[i - 1], stroke[i]}, templateOptions && templateOptions->part);
            changed |= count != result.indices.size() + result.templateIndices.size();
        }
    }
    if (!changed) return {};
    return result;
}

#if !defined(BD_CUBE_RESEARCH_LEGACY_NAMES) && !defined(BD_CUBE_RESEARCH_FIXED_BASE) && !defined(BD_CUBE_RESEARCH_FIN)
bool bdUtilNodes::fixedCube::ShapeAttributes::readFilledGeometry(const MObject& object,
    filledCube::ShapeGeometry& geometry) const {
    geometry = {};
    short first, second;
    double endpoints[3][2];
    bool drawGuideLine, drawFin;
    AdjustmentSettings adjustment;
    if (!readBaseSettings(object, first, second, endpoints, drawGuideLine, drawFin) ||
        !adjustments.read(object, adjustment)) return false;

    MStatus status;
    const bool swapAxes = MPlug(object, axisSwap).asBool(&status);
    if (!status) return false;
    const bool drawWide = MPlug(object, wide).asBool(&status);
    if (!status) return false;
    double width = 0.0;
    if (drawWide) {
        width = MPlug(object, wideWidth).asMDistance(&status).asCentimeters();
        if (!status) return false;
    }
    const bool drawOffsetLine = MPlug(object, offsetLine).asBool(&status);
    if (!status) return false;

    std::optional<PartSettings> part;
    if (!readPartSettings(object, part)) return false;
    FinSettings finSettings;
    if (drawFin && !finAttributes.read(object, finSettings)) return false;
    drawFin = drawFin && finSettings.height != 0.0;

    const auto axes = resolveSignedShapeAxes(first, second);
    const auto firstVector = axes.first.vector(), secondVector = axes.second.vector();
    const FaceWarp warp(adjustment, endpoints);
    const AdjustmentTransform transform(adjustment, firstVector, secondVector, firstVector ^ secondVector);
    const auto center = transform.point(MPoint::origin + warp.center);
    const bool hasOffset = drawOffsetLine && hasOffsetLine(center);
    controllerTemplate::Settings templateOptions;
    if (hasTemplateAttributes && !templateAttributes.read(object, true, templateOptions)) return false;
    if (first == 0 && second == 2 && !swapAxes && !drawWide && !drawGuideLine && !hasOffset && !part && !drawFin &&
        !templateOptions.body && !warp.enabled && !transform.enabled && warp.center == MVector::zero &&
        warp.span == MVector(1, 1, 1)) {
        return true;
    }

    MPoint bodyPositions[bodyVertexCount];
    for (unsigned int i = 0; i < bodyVertexCount; ++i) bodyPositions[i] = bodyPoint(i, endpoints, warp);
    auto settings = fixedCubeSettings(endpoints, adjustment.faceScale, swapAxes);
    settings.fill = true;
    auto body = makeFixedCubeSurface(bodyPositions, swapAxes);
    for (auto& face : body.fillParts) orientSolidFill(face, MPoint::origin + warp.center);
    // Wide の開口から見える Part の裏側も残す。取り付け座標は Cube の面から求める。
    const auto heads = part ? makeFixedCubePartHeads(settings, *part, body, bodyPositions, !drawWide) : OptionHeads{};

    FilledCubeGeometryBuilder builder(geometry, transform);
    const auto appendFaces = [&](const PartGeometry& source, bool templated) {
        return builder.appendFaces(source, templated ? geometry.templateTriangles : geometry.triangles);
    };
    const auto appendClipped = [&](const OptionSegment& segment, bool templated, bool keepCoincident = false) {
        visitOutsideOptionSegments(segment, heads.volumes, keepCoincident, [&](const auto& visible) {
            builder.appendLine(visible, templated ? geometry.templateLines : geometry.lines);
        });
    };
    if (drawWide && width <= 1e-12) {
        for (unsigned int i = 0; i < indexCount; i += 2) {
            appendClipped({bodyPositions[indices[i]], bodyPositions[indices[i + 1]]}, templateOptions.body);
        }
    } else {
        if (drawWide) body = makeFixedCubeWide(settings, body, width);
        if (part && part->shape >= 6) trimOptionGeometry(body, heads.volumes, true);
        appendFaces(body, templateOptions.body);
    }
    appendFaces(heads.geometry, templateOptions.part);

    if (drawFin) {
        MPoint points[finVertexCount];
        writeWarpedFinPositions(points, finSettings, warp, endpoints, swapAxes);
        PartBuilder finSurface(true);
        finSurface.quad(points[0], points[1], points[2], points[3]);
        const bool hadFaces = !finSurface.geometry.fillParts.empty();
        trimOptionGeometry(finSurface.geometry, heads.volumes, true, true);
        const bool hasFaces = !finSurface.geometry.fillParts.empty();
        if (!appendFaces(finSurface.geometry, templateOptions.fin) && (!hadFaces || hasFaces)) {
            for (unsigned int i = 0; i < finIndexCount; i += 2) {
                const auto& a = points[finIndices[i]];
                const auto& b = points[finIndices[i + 1]];
                if (i == 4 && a == points[1] && b == points[0]) continue;
                appendClipped({a, b}, templateOptions.fin, true);
            }
        }
    }
    if (drawGuideLine) {
        const auto faceCenters = fixedCubeFaceCenters(bodyPositions);
        for (std::size_t i = 0; i < faceCenters.size(); i += 2) {
            appendClipped({faceCenters[i], faceCenters[i + 1]}, templateOptions.guideLine);
        }
    }
    if (hasOffset) builder.appendTransformedLine({MPoint::origin, center},
        templateOptions.offsetLine ? geometry.templateLines : geometry.lines);
    return builder.finish(bodyPositions);
}
#endif

#if !defined(BD_CUBE_RESEARCH_LEGACY_NAMES) && !defined(BD_FILLED_CUBE_RESEARCH)
#include "ColorCubeStaticGeometry.inc"
#endif

struct BdControllerShapeNode::GeometryCache {
    std::mutex mutex;
    ShapeSettings settings;
    std::shared_ptr<const Geometry> base;
    std::shared_ptr<const Geometry> shapeValue;
    std::shared_ptr<const Geometry> value;
    MBoundingBox centeredBaseBounds;
    MBoundingBox customBaseBounds;
    MBoundingBox customValueBounds;
    bool customBaseReady = false;
    bool customValueReady = false;
    bool boundsSettingsReady = false;
    MMatrix animationMatrix = MMatrix::identity;
    std::uint64_t baseRevision = 0;
    std::uint64_t animationRevision = 0;
    std::uint64_t boundsRevision = 0;
    short boundsMode = 0;
    bool showBoundsPreview = false;
    bool hasConnectedAnimationInput = false;
    bool hasConnectedBoundsInput = false;
};

BdControllerShapeNode::BdControllerShapeNode()
    : geometryCache_(std::make_unique<GeometryCache>()) {}

BdControllerShapeNode::~BdControllerShapeNode() {
    if (attributeChangedCallback_ != 0) {
        MMessage::removeCallback(attributeChangedCallback_);
    }
}

MStatus BdControllerShapeNode::legalConnection(
    const MPlug& plug,
    const MPlug& otherPlug,
    bool asSrc,
    bool& isLegal
) const {
    if (!asSrc && isShapeAttribute(plug.attribute())) {
        isLegal = false;
        return MS::kSuccess;
    }
    return MPxLocatorNode::legalConnection(plug, otherPlug, asSrc, isLegal);
}

bool BdControllerShapeNode::setInternalValue(const MPlug& plug, const MDataHandle& data) {
    if (isDisplayAttribute(plug.attribute())) {
        displayRevision_.fetch_add(1, std::memory_order_release);
        // 設定通知だけを使い、値の保存はMayaの通常datablockへ委譲する。
        return false;
    }
    return MPxLocatorNode::setInternalValue(plug, data);
}

MStatus BdControllerShapeNode::connectionMade(
    const MPlug& plug, const MPlug& otherPlug, bool asSrc
) {
    if (!asSrc && isDisplayAttribute(plug.attribute())) {
        displayRevision_.fetch_add(1, std::memory_order_release);
    }
    return MPxLocatorNode::connectionMade(plug, otherPlug, asSrc);
}

MStatus BdControllerShapeNode::connectionBroken(
    const MPlug& plug, const MPlug& otherPlug, bool asSrc
) {
    if (!asSrc && isDisplayAttribute(plug.attribute())) {
        displayRevision_.fetch_add(1, std::memory_order_release);
    }
    return MPxLocatorNode::connectionBroken(plug, otherPlug, asSrc);
}

void BdControllerShapeNode::onAttributeChanged(
    MNodeMessage::AttributeMessage change,
    MPlug& plug,
    MPlug&,
    void* clientData
) {
    if (!(change & (MNodeMessage::kAttributeSet |
                     MNodeMessage::kConnectionMade |
                     MNodeMessage::kConnectionBroken))) {
        return;
    }
    auto* node = static_cast<BdControllerShapeNode*>(clientData);
    if (plug.attribute() == shapeTransformMatrix) {
        node->animationRevision_.fetch_add(1, std::memory_order_release);
    } else if ((change & MNodeMessage::kAttributeSet) &&
               isShapeAttribute(plug.attribute())) {
        node->geometryRevision_.fetch_add(1, std::memory_order_release);
    } else if (isBoundsAttribute(plug.attribute())) {
        node->boundsRevision_.fetch_add(1, std::memory_order_release);
    } else if (isDisplayAttribute(plug.attribute())) {
        node->displayRevision_.fetch_add(1, std::memory_order_release);
    }
}

std::uint64_t BdControllerShapeNode::displayRevision() const {
    return attributeChangedCallback_ != 0
        ? displayRevision_.load(std::memory_order_acquire) : 0;
}

std::pair<std::uint64_t, std::uint64_t>
BdControllerShapeNode::wireSettingsRevision() const {
    if (attributeChangedCallback_ == 0) return {0, 0};
    return {
        geometryRevision_.load(std::memory_order_acquire),
        boundsRevision_.load(std::memory_order_acquire),
    };
}

BdControllerShapeNode::WireUpdateState
BdControllerShapeNode::wireUpdateState() const {
    GeometryCache& cache = *geometryCache_;
    const std::lock_guard<std::mutex> lock(cache.mutex);
    WireUpdateState snapshot;
    snapshot.revisions = {
        geometryRevision_.load(std::memory_order_acquire),
        animationRevision_.load(std::memory_order_acquire),
        boundsRevision_.load(std::memory_order_acquire),
        displayRevision_.load(std::memory_order_acquire),
    };
    snapshot.value = cache.value.get();
    snapshot.connectedAnimation = cache.hasConnectedAnimationInput;
    snapshot.connectedBounds = cache.hasConnectedBoundsInput;
    snapshot.ready = attributeChangedCallback_ != 0 && cache.base && cache.shapeValue &&
        cache.value && cache.boundsSettingsReady &&
        cache.baseRevision == snapshot.revisions[0] &&
        cache.animationRevision == snapshot.revisions[1] &&
        cache.boundsRevision == snapshot.revisions[2];
    return snapshot;
}

MStatus BdControllerShapeNode::cleanupWirePlaybackNotification() {
    const std::lock_guard<std::mutex> lock(controllerWireMutex());
    return wirePlaybackNotification().stop();
}

MStatus BdControllerShapeNode::resumeWirePlaybackNotification() {
    const std::lock_guard<std::mutex> lock(controllerWireMutex());
    return controllerWireOwners() != 0 ? wirePlaybackNotification().start() : MS::kSuccess;
}

MStatus BdControllerShapeNode::canCleanupDrawResources() {
    return controllerFillResourcesCanCleanup();
}

MStatus BdControllerShapeNode::cleanupDrawResources() {
    return cleanupControllerFillResources();
}

std::shared_ptr<const BdControllerShapeNode::Geometry>
BdControllerShapeNode::geometry() const {
    GeometryCache& cache = *geometryCache_;
    const std::lock_guard<std::mutex> lock(cache.mutex);
    const std::uint64_t baseRevision = geometryRevision_.load(
        std::memory_order_acquire
    );
    const std::uint64_t animationRevision = animationRevision_.load(
        std::memory_order_acquire
    );
    const std::uint64_t boundsRevision = boundsRevision_.load(
        std::memory_order_acquire
    );
    if (cache.value && cache.baseRevision == baseRevision &&
        cache.animationRevision == animationRevision &&
        cache.boundsRevision == boundsRevision &&
        !cache.hasConnectedAnimationInput &&
        !cache.hasConnectedBoundsInput &&
        attributeChangedCallback_ != 0) {
        return cache.value;
    }

    bool baseChanged = false;
    if (!cache.base || cache.baseRevision != baseRevision ||
        attributeChangedCallback_ == 0) {
        ShapeSettings settings;
        if (!readSettings(thisMObject(), shapeAttributes(), settings)) {
            return cache.value;
        }
        if (!cache.base || !sameSettings(settings, cache.settings)) {
            const auto generated = makeBaseGeometry(settings);
            cache.centeredBaseBounds = centeredShapeBounds(*generated);
            cache.base = bakeDrawGeometry(*generated);
            cache.settings = settings;
            baseChanged = true;
        }
        cache.baseRevision = baseRevision;
    }

    bool customBaseChanged = false;
    bool boundsStateChanged = false;
    if (!cache.boundsSettingsReady || cache.boundsRevision != boundsRevision ||
        cache.hasConnectedBoundsInput || attributeChangedCallback_ == 0) {
        MStatus status;
        short mode = MPlug(thisMObject(), boundsMode).asShort(&status);
        if (!status) {
            return cache.value;
        }
        if (mode < 0 || mode > 2) {
            mode = 0;
        }
        const bool showPreview = MPlug(
            thisMObject(), showBoundsPreview
        ).asBool(&status);
        if (!status) {
            return cache.value;
        }
        if (mode == 2) {
            MBoundingBox customBounds;
            if (!readCustomBounds(thisMObject(), customBounds)) return cache.value;
            if (!cache.customBaseReady || customBounds.min() != cache.customBaseBounds.min() ||
                customBounds.max() != cache.customBaseBounds.max()) {
                cache.customBaseBounds = customBounds;
                cache.customBaseReady = true;
                customBaseChanged = true;
            }
        }
        boundsStateChanged = cache.boundsMode != mode ||
            cache.showBoundsPreview != showPreview;
        cache.boundsMode = mode;
        cache.showBoundsPreview = showPreview;
        cache.boundsRevision = boundsRevision;
        cache.boundsSettingsReady = true;
        cache.hasConnectedBoundsInput = hasConnectedBoundsInput(thisMObject(), mode);
    }

    bool animationChanged = false;
    if (!cache.shapeValue || cache.animationRevision != animationRevision ||
        cache.hasConnectedAnimationInput || attributeChangedCallback_ == 0) {
        MMatrix animationMatrix;
        if (!readAnimationMatrix(thisMObject(), animationMatrix)) {
            return cache.value;
        }
        const bool connected = hasIncomingConnection(MPlug(
            thisMObject(), shapeTransformMatrix
        ));
        if (!sameMatrix(animationMatrix, cache.animationMatrix)) {
            cache.animationMatrix = animationMatrix;
            animationChanged = true;
        }
        cache.animationRevision = animationRevision;
        cache.hasConnectedAnimationInput = connected;
    }

    bool shapeValueChanged = false;
    if (!cache.shapeValue || baseChanged || animationChanged) {
        cache.shapeValue = sameMatrix(
            cache.animationMatrix, MMatrix::identity
        ) ? cache.base : transformGeometry(
            *cache.base,
            cache.animationMatrix,
            cache.settings.showOffsetLine
        );
        shapeValueChanged = true;
    }

    bool customValueChanged = false;
    if (cache.boundsMode == 2) {
        if (!cache.customValueReady || customBaseChanged || animationChanged) {
            cache.customValueBounds = transformBounds(cache.customBaseBounds, cache.animationMatrix);
            cache.customValueReady = true;
            customValueChanged = true;
        }
    } else if (customBaseChanged || animationChanged) {
        cache.customValueReady = false;
    }

    if (!cache.value || shapeValueChanged || customValueChanged ||
        boundsStateChanged) {
        auto result = std::make_shared<Geometry>(*cache.shapeValue);
        result->focusBounds = cache.boundsMode == 1
            ? transformBounds(cache.centeredBaseBounds, cache.animationMatrix)
            : cache.boundsMode == 2
                ? cache.customValueBounds
                : result->bounds;
        result->drawBounds = result->bounds;
        if (cache.showBoundsPreview) {
            const MBoundingBox& previewBounds = result->focusBounds;
            result->boundsPreview = boundsStrokes(previewBounds);
            for (const MPoint& corner : boundsCorners(previewBounds)) {
                result->drawBounds.expand(corner);
            }
        }
        cache.value = std::move(result);
    }
    return cache.value;
}

void* BdControllerShapeNode::creator() {
    return new BdControllerShapeNode();
}

MHWRender::MPxSubSceneOverride* BdControllerShapeNode::createSubSceneOverride(
    const MObject& node
) {
    return new ControllerShapeSubSceneOverride(node);
}

void BdControllerShapeNode::postConstructor() {
    MPxLocatorNode::postConstructor();
    MObject node = thisMObject();
    MStatus callbackStatus;
    attributeChangedCallback_ = MNodeMessage::addAttributeChangedCallback(
        node,
        onAttributeChanged,
        this,
        &callbackStatus
    );
    if (!callbackStatus) {
        callbackStatus.perror("Failed to watch bdCtrlShp_Gallery attributes");
    }
    for (const MObject& attribute : {
             localPositionX,
             localPositionY,
             localPositionZ,
             localScaleX,
             localScaleY,
             localScaleZ,
         }) {
        const MStatus status = MPlug(node, attribute).setChannelBox(false);
        if (!status) {
            status.perror("Failed to hide bdCtrlShp_Gallery locator attribute");
        }
    }
    for (const MObject& attribute : {
             channelBoxSeparator1,
             channelBoxSeparator2,
             channelBoxSeparator3,
             channelBoxSeparator4,
             channelBoxSeparator5,
             channelBoxSeparator6,
             channelBoxSeparator7,
             channelBoxSeparator8,
             channelBoxSeparator9,
             channelBoxSeparator10,
             channelBoxSeparator11,
             channelBoxSeparator12,
             channelBoxSeparator13,
             channelBoxSeparator14,
         }) {
        const MStatus status = MPlug(node, attribute).setLocked(true);
        if (!status) {
            status.perror("Failed to lock bdCtrlShp_Gallery separator");
        }
    }
}

MStatus BdControllerShapeNode::initialize() {
    MStatus status;
    MFnNumericAttribute numericAttributeFn;
    MFnUnitAttribute unitAttributeFn;
    MFnTypedAttribute typedAttributeFn;
    MFnEnumAttribute enumAttributeFn;

    for (const auto& attribute : {
             std::pair<MObject*, const char*>{&shapeAxisSwap, "axisSwap"},
             {&shapeWide, "wide"},
             {&shapeTemplateLine, "templateLine"},
             {&shapeTemplateFill, "templateFill"},
             {&shapeTemplateLineInvert, "templateLineInvert"},
             {&shapePartTemplate, "partTemplate"},
             {&shapeFinTemplate, "finTemplate"},
         }) {
        status = bd_util_nodes::createBooleanAttribute(
            numericAttributeFn, *attribute.first, attribute.second, attribute.second, false);
        if (!status) return status;
        status = bd_util_nodes::configureInputNumericAttribute(numericAttributeFn);
        if (!status) return status;
    }
    status = bd_util_nodes::createDoubleAttribute(
        numericAttributeFn, shapeTemplateLineRate, "templateLineRate", "templateLineRate", 0.7);
    if (!status) return status;
    status = numericAttributeFn.setMin(0.0);
    if (!status) return status;
    status = numericAttributeFn.setMax(1.0);
    if (!status) return status;
    status = bd_util_nodes::configureInputNumericAttribute(numericAttributeFn);
    if (!status) return status;

    shape = enumAttributeFn.create("shape", "shape", cubePresetIndex(), &status);
    if (!status) {
        return status;
    }
    for (std::size_t index = 0; index < kPresetNames.size(); ++index) {
        status = enumAttributeFn.addField(
            kPresetNames[index], static_cast<short>(index)
        );
        if (!status) {
            return status;
        }
    }

    status = bd_util_nodes::createDoubleLinearAttribute(
        unitAttributeFn, shapeWideWidth, "wideWidth", "wideWidth", 0.05
    );
    if (!status) return status;
    status = unitAttributeFn.setMin(0.0);
    if (!status) return status;
    status = bd_util_nodes::configureInputUnitAttribute(unitAttributeFn);
    if (!status) return status;

    status = bd_util_nodes::createBooleanAttribute(
        numericAttributeFn, shapePart, "part", "part", false
    );
    if (!status) return status;
    status = bd_util_nodes::configureInputNumericAttribute(numericAttributeFn);
    if (!status) return status;
    shapePartShape = enumAttributeFn.create("partShape", "partShape", 0, &status);
    if (!status) return status;
    const std::array<const char*, 11> partShapes = {{
        "Arrow2D", "Arrow3D", "Triangle", "Square", "Diamond", "Circle",
        "Cube", "Octahedron", "Sphere", "Pyramid", "Cone",
    }};
    for (std::size_t index = 0; index < partShapes.size(); ++index) {
        status = enumAttributeFn.addField(partShapes[index], static_cast<short>(index));
        if (!status) return status;
    }
    shapePartType = enumAttributeFn.create("partType", "partType", 0, &status);
    if (!status) return status;
    for (const auto& field : {
             std::pair<const char*, short>{"AtEnd", 0},
             std::pair<const char*, short>{"AtEnds", 1},
             std::pair<const char*, short>{"AtApex", 2},
         }) {
        status = enumAttributeFn.addField(field.first, field.second);
        if (!status) return status;
    }

    status = bd_util_nodes::createBooleanAttribute(
        numericAttributeFn, shapeFin, "fin", "fin", false
    );
    if (!status) return status;
    status = bd_util_nodes::configureInputNumericAttribute(numericAttributeFn);
    if (!status) return status;
    shapeFinType = enumAttributeFn.create("finType", "finType", 0, &status);
    if (!status) return status;
    status = enumAttributeFn.addField("Standard", 0);
    if (!status) return status;
    status = enumAttributeFn.addField("Tapered", 1);
    if (!status) return status;
    status = bd_util_nodes::createDoubleAttribute(
        numericAttributeFn, shapeFinWidthScale, "finScaleW", "finScaleW", 1.0
    );
    if (!status) return status;
    status = bd_util_nodes::configureInputNumericAttribute(numericAttributeFn);
    if (!status) return status;

    status = bd_util_nodes::createBooleanAttribute(
        numericAttributeFn, shapeGuideLine, "guideLine", "guideLine", false
    );
    if (!status) return status;
    status = bd_util_nodes::configureInputNumericAttribute(numericAttributeFn);
    if (!status) return status;
    status = bd_util_nodes::createBooleanAttribute(
        numericAttributeFn, shapeGuideLineTemplate, "guideLineTemplate", "guideLineTemplate", false
    );
    if (!status) return status;
    status = bd_util_nodes::configureInputNumericAttribute(numericAttributeFn);
    if (!status) return status;

    for (const auto& axisAttribute : {
             std::pair<MObject*, const char*>{
                 &shape1stAxis, "axis1"},
             std::pair<MObject*, const char*>{
                 &shape2ndAxis, "axis2"},
         }) {
        const short defaultAxis = axisAttribute.first == &shape1stAxis ? 0 : 2;
        *axisAttribute.first = enumAttributeFn.create(
            axisAttribute.second,
            axisAttribute.second,
            defaultAxis,
            &status
        );
        if (!status) {
            return status;
        }
        for (const auto& field : {
                 std::pair<const char*, short>{"+X", 0},
                 std::pair<const char*, short>{"-X", 1},
                 std::pair<const char*, short>{"+Y", 2},
                 std::pair<const char*, short>{"-Y", 3},
                 std::pair<const char*, short>{"+Z", 4},
                 std::pair<const char*, short>{"-Z", 5},
             }) {
            status = enumAttributeFn.addField(field.first, field.second);
            if (!status) {
                return status;
            }
        }
    }

    MFnMatrixData matrixDataFn;
    const MObject identityMatrix = matrixDataFn.create(MMatrix::identity, &status);
    if (!status) {
        return status;
    }
    shapeTransformMatrix = typedAttributeFn.create(
        "transformMatrix",
        "transformMatrix",
        MFnData::kMatrix,
        identityMatrix,
        &status
    );
    if (!status) {
        return status;
    }
    status = typedAttributeFn.setKeyable(false);
    if (!status) {
        return status;
    }

    status = bd_util_nodes::createDoubleAttribute(
        numericAttributeFn, shapeRootSize, "rootSize", "rootSize", 1.0
    );
    if (!status) {
        return status;
    }
    status = bd_util_nodes::configureInputNumericAttribute(numericAttributeFn);
    if (!status) {
        return status;
    }

    status = bd_util_nodes::createDoubleLinear3Attribute(
        numericAttributeFn,
        unitAttributeFn,
        shapeTranslate,
        shapeTranslateX,
        shapeTranslateY,
        shapeTranslateZ,
        "geoOffset",
        "geoOffset",
        "geoOffsetX",
        "geoOffsetX",
        "geoOffsetY",
        "geoOffsetY",
        "geoOffsetZ",
        "geoOffsetZ",
        0.0
    );
    if (!status) {
        return status;
    }
    status = bd_util_nodes::configureInputNumericAttribute(numericAttributeFn);
    if (!status) {
        return status;
    }

    status = bd_util_nodes::createRotateAttribute(
        numericAttributeFn,
        unitAttributeFn,
        shapeRotate,
        shapeRotateX,
        shapeRotateY,
        shapeRotateZ,
        "geoRotate",
        "geoRotate",
        "geoRotateX",
        "geoRotateX",
        "geoRotateY",
        "geoRotateY",
        "geoRotateZ",
        "geoRotateZ"
    );
    if (!status) {
        return status;
    }
    status = bd_util_nodes::configureInputNumericAttribute(numericAttributeFn);
    if (!status) {
        return status;
    }

    status = bd_util_nodes::createDouble3Attribute(
        numericAttributeFn,
        shapeScale,
        shapeScaleX,
        shapeScaleY,
        shapeScaleZ,
        "geoScale",
        "geoScale",
        "geoScaleX",
        "geoScaleX",
        "geoScaleY",
        "geoScaleY",
        "geoScaleZ",
        "geoScaleZ",
        1.0
    );
    if (!status) {
        return status;
    }
    status = bd_util_nodes::configureInputNumericAttribute(numericAttributeFn);
    if (!status) {
        return status;
    }


    status = bd_util_nodes::createDoubleLinear3Attribute(
        numericAttributeFn,
        unitAttributeFn,
        shapeAxisTranslate,
        shapeAxisTranslateX,
        shapeAxisTranslateY,
        shapeAxisTranslateZ,
        "axisOffset",
        "axisOffset",
        "axisOffset1",
        "axisOffset1",
        "axisOffset2",
        "axisOffset2",
        "axisOffset3",
        "axisOffset3",
        0.0
    );
    if (!status) {
        return status;
    }
    status = bd_util_nodes::configureInputNumericAttribute(numericAttributeFn);
    if (!status) {
        return status;
    }

    status = bd_util_nodes::createRotateAttribute(
        numericAttributeFn,
        unitAttributeFn,
        shapeAxisRotate,
        shapeAxisRotateX,
        shapeAxisRotateY,
        shapeAxisRotateZ,
        "axisRotate",
        "axisRotate",
        "axisRotate1",
        "axisRotate1",
        "axisRotate2",
        "axisRotate2",
        "axisRotate3",
        "axisRotate3"
    );
    if (!status) {
        return status;
    }
    status = bd_util_nodes::configureInputNumericAttribute(numericAttributeFn);
    if (!status) {
        return status;
    }

    status = bd_util_nodes::createDouble3Attribute(
        numericAttributeFn,
        shapeAxisScale,
        shapeAxisScaleX,
        shapeAxisScaleY,
        shapeAxisScaleZ,
        "axisScale",
        "axisScale",
        "axisScale1",
        "axisScale1",
        "axisScale2",
        "axisScale2",
        "axisScale3",
        "axisScale3",
        1.0
    );
    if (!status) {
        return status;
    }
    status = bd_util_nodes::configureInputNumericAttribute(numericAttributeFn);
    if (!status) {
        return status;
    }

    status = bd_util_nodes::createDoubleAttribute(
        numericAttributeFn, shapeSize, "size", "size", 1.0
    );
    if (!status) {
        return status;
    }
    status = bd_util_nodes::configureInputNumericAttribute(numericAttributeFn);
    if (!status) {
        return status;
    }

    struct BaseSpaceAttribute {
        MObject* object;
        const char* longName;
        double defaultValue;
    };
    for (const auto& attribute : {
             BaseSpaceAttribute{&shapeFaceOffset1N, "offset1N", 0.5},
             BaseSpaceAttribute{&shapeFaceOffset1P, "offset1P", 0.5},
             BaseSpaceAttribute{&shapeFaceOffset2N, "offset2N", 0.5},
             BaseSpaceAttribute{&shapeFaceOffset2P, "offset2P", 0.5},
             BaseSpaceAttribute{&shapeFaceOffset3N, "offset3N", 0.5},
             BaseSpaceAttribute{&shapeFaceOffset3P, "offset3P", 0.5},
         }) {
        status = bd_util_nodes::createDoubleLinearAttribute(
            unitAttributeFn, *attribute.object, attribute.longName,
            attribute.longName, attribute.defaultValue
        );
        if (!status) return status;
        status = bd_util_nodes::configureInputUnitAttribute(unitAttributeFn);
        if (!status) return status;
    }

    for (const auto& attribute : {
             BaseSpaceAttribute{&shapeFaceScale1P2, "scale1P2", 1.0},
             BaseSpaceAttribute{&shapeFaceScale1P3, "scale1P3", 1.0},
             BaseSpaceAttribute{&shapeFaceScale1N2, "scale1N2", 1.0},
             BaseSpaceAttribute{&shapeFaceScale1N3, "scale1N3", 1.0},
             BaseSpaceAttribute{&shapeFaceScale2P1, "scale2P1", 1.0},
             BaseSpaceAttribute{&shapeFaceScale2P3, "scale2P3", 1.0},
             BaseSpaceAttribute{&shapeFaceScale2N1, "scale2N1", 1.0},
             BaseSpaceAttribute{&shapeFaceScale2N3, "scale2N3", 1.0},
             BaseSpaceAttribute{&shapeFaceScale3P1, "scale3P1", 1.0},
             BaseSpaceAttribute{&shapeFaceScale3P2, "scale3P2", 1.0},
             BaseSpaceAttribute{&shapeFaceScale3N1, "scale3N1", 1.0},
             BaseSpaceAttribute{&shapeFaceScale3N2, "scale3N2", 1.0},
         }) {
        status = bd_util_nodes::createDoubleAttribute(
            numericAttributeFn, *attribute.object, attribute.longName,
            attribute.longName, attribute.defaultValue
        );
        if (!status) return status;
        status = bd_util_nodes::configureInputNumericAttribute(numericAttributeFn);
        if (!status) return status;
    }

    struct BaseSpaceFaceScaleAttribute {
        MObject* parent;
        const char* longName;
        MObject* first;
        MObject* second;
    };
    for (const auto& attribute : {
             BaseSpaceFaceScaleAttribute{&shapeFaceScale1P, "scale1P", &shapeFaceScale1P2, &shapeFaceScale1P3},
             BaseSpaceFaceScaleAttribute{&shapeFaceScale1N, "scale1N", &shapeFaceScale1N2, &shapeFaceScale1N3},
             BaseSpaceFaceScaleAttribute{&shapeFaceScale2P, "scale2P", &shapeFaceScale2P1, &shapeFaceScale2P3},
             BaseSpaceFaceScaleAttribute{&shapeFaceScale2N, "scale2N", &shapeFaceScale2N1, &shapeFaceScale2N3},
             BaseSpaceFaceScaleAttribute{&shapeFaceScale3P, "scale3P", &shapeFaceScale3P1, &shapeFaceScale3P2},
             BaseSpaceFaceScaleAttribute{&shapeFaceScale3N, "scale3N", &shapeFaceScale3N1, &shapeFaceScale3N2},
         }) {
        *attribute.parent = numericAttributeFn.create(attribute.longName, attribute.longName,
            *attribute.first, *attribute.second, MObject::kNullObj, &status);
        if (!status) return status;
        status = bd_util_nodes::configureInputNumericAttribute(numericAttributeFn);
        if (!status) return status;
    }

    status = bd_util_nodes::createDoubleLinearAttribute(
        unitAttributeFn, shapePartOffset, "partOffset", "partOffset", 0.0
    );
    if (!status) return status;
    status = bd_util_nodes::configureInputUnitAttribute(unitAttributeFn);
    if (!status) return status;

    shapeArcAngle = unitAttributeFn.create(
        "arcAngle", "arcAngle", MAngle(180.0, MAngle::kDegrees), &status
    );
    if (!status) return status;
    status = bd_util_nodes::configureInputUnitAttribute(unitAttributeFn);
    if (!status) return status;
    status = unitAttributeFn.setMin(MAngle(0.0, MAngle::kDegrees));
    if (!status) return status;
    status = unitAttributeFn.setMax(MAngle(360.0, MAngle::kDegrees));
    if (!status) return status;

    status = bd_util_nodes::createDoubleLinearAttribute(
        unitAttributeFn, shapeFinHeight, "finOffsetH", "finOffsetH", 0.5
    );
    if (!status) return status;
    status = bd_util_nodes::configureInputUnitAttribute(unitAttributeFn);
    if (!status) return status;

    status = bd_util_nodes::createDoubleAttribute(
        numericAttributeFn, shapePartLengthScale, "partScaleL", "partScaleL", 1.0
    );
    if (!status) return status;
    status = bd_util_nodes::configureInputNumericAttribute(numericAttributeFn);
    if (!status) return status;

    status = bd_util_nodes::createDoubleAttribute(
        numericAttributeFn, shapePartWidthScale, "partScaleW", "partScaleW", 1.0
    );
    if (!status) return status;
    status = bd_util_nodes::configureInputNumericAttribute(numericAttributeFn);
    if (!status) return status;

    status = bd_util_nodes::createDoubleAttribute(
        numericAttributeFn, shapePartHeightScale, "partScaleH", "partScaleH", 1.0
    );
    if (!status) return status;
    status = bd_util_nodes::configureInputNumericAttribute(numericAttributeFn);
    if (!status) return status;

    status = bd_util_nodes::createDoubleAttribute(
        numericAttributeFn, shapePartSize, "partSize", "partSize", 1.0
    );
    if (!status) return status;
    status = bd_util_nodes::configureInputNumericAttribute(numericAttributeFn);
    if (!status) return status;

    status = bd_util_nodes::createDoubleAttribute(
        numericAttributeFn, shapePartPrimarySize, "partMainSize", "partMainSize", 1.0
    );
    if (!status) return status;
    status = bd_util_nodes::configureInputNumericAttribute(numericAttributeFn);
    if (!status) return status;

    status = bd_util_nodes::createDoubleAttribute(
        numericAttributeFn, shapePartOtherSize, "partSubSize", "partSubSize", 0.5
    );
    if (!status) return status;
    status = bd_util_nodes::configureInputNumericAttribute(numericAttributeFn);
    if (!status) return status;

    status = bd_util_nodes::createBooleanAttribute(
        numericAttributeFn,
        shapeOffsetLine,
        "offsetLine",
        "offsetLine",
        false
    );
    if (!status) {
        return status;
    }
    status = bd_util_nodes::configureInputNumericAttribute(numericAttributeFn);
    if (!status) {
        return status;
    }

    status = bd_util_nodes::createBooleanAttribute(
        numericAttributeFn,
        shapeOffsetLineTemplate,
        "offsetLineTemplate",
        "offsetLineTemplate",
        false
    );
    if (!status) {
        return status;
    }
    status = bd_util_nodes::configureInputNumericAttribute(numericAttributeFn);
    if (!status) {
        return status;
    }

    shapeLineWidth = numericAttributeFn.create(
        "drawWidth", "drawWidth", MFnNumericData::kFloat, 1.0f, &status
    );
    if (!status) {
        return status;
    }
    status = numericAttributeFn.setMin(1.0);
    if (!status) {
        return status;
    }
    status = bd_util_nodes::configureInputNumericAttribute(numericAttributeFn);
    if (!status) {
        return status;
    }

    shapeLineTransparency = numericAttributeFn.create(
        "lineTransparency", "lineTransparency", MFnNumericData::kFloat, 0.0f, &status
    );
    if (!status) {
        return status;
    }
    status = numericAttributeFn.setMin(0.0);
    if (!status) {
        return status;
    }
    status = numericAttributeFn.setMax(1.0);
    if (!status) {
        return status;
    }
    status = bd_util_nodes::configureInputNumericAttribute(numericAttributeFn);
    if (!status) {
        return status;
    }

    status = bd_util_nodes::createBooleanAttribute(
        numericAttributeFn, shapeFill, "fill", "fill", false
    );
    if (!status) return status;
    status = bd_util_nodes::configureInputNumericAttribute(numericAttributeFn);
    if (!status) return status;

    shapeFillTransparency = numericAttributeFn.create(
        "fillTransparency", "fillTransparency", MFnNumericData::kFloat, 0.0f, &status
    );
    if (!status) {
        return status;
    }
    status = numericAttributeFn.setMin(0.0);
    if (!status) {
        return status;
    }
    status = numericAttributeFn.setMax(1.0);
    if (!status) {
        return status;
    }
    status = bd_util_nodes::configureInputNumericAttribute(numericAttributeFn);
    if (!status) {
        return status;
    }

    status = bd_util_nodes::createBooleanAttribute(
        numericAttributeFn,
        shapeDrawOnTop,
        "drawOnTop",
        "drawOnTop",
        false
    );
    if (!status) {
        return status;
    }
    status = bd_util_nodes::configureInputNumericAttribute(numericAttributeFn);
    if (!status) {
        return status;
    }

    boundsMode = enumAttributeFn.create("boundsMode", "boundsMode", 0, &status);
    if (!status) {
        return status;
    }
    for (const auto& field : {
             std::pair<const char*, short>{"Shape", 0},
             std::pair<const char*, short>{"ShapeCentered", 1},
             std::pair<const char*, short>{"Custom", 2},
         }) {
        status = enumAttributeFn.addField(field.first, field.second);
        if (!status) {
            return status;
        }
    }

    status = bd_util_nodes::createBooleanAttribute(
        numericAttributeFn,
        showBoundsPreview,
        "showBoundsPreview",
        "showBoundsPreview",
        false
    );
    if (!status) {
        return status;
    }
    status = bd_util_nodes::configureInputNumericAttribute(numericAttributeFn);
    if (!status) {
        return status;
    }

    for (const auto& attribute : {
             BaseSpaceAttribute{&customBoundsBaseSpaceXPlus, "customBoundsBaseSpaceXPlus", 0.5},
             BaseSpaceAttribute{&customBoundsBaseSpaceXMinus, "customBoundsBaseSpaceXMinus", 0.5},
             BaseSpaceAttribute{&customBoundsBaseSpaceYPlus, "customBoundsBaseSpaceYPlus", 0.5},
             BaseSpaceAttribute{&customBoundsBaseSpaceYMinus, "customBoundsBaseSpaceYMinus", 0.5},
             BaseSpaceAttribute{&customBoundsBaseSpaceZPlus, "customBoundsBaseSpaceZPlus", 0.5},
             BaseSpaceAttribute{&customBoundsBaseSpaceZMinus, "customBoundsBaseSpaceZMinus", 0.5},
         }) {
        status = bd_util_nodes::createDoubleLinearAttribute(
            unitAttributeFn, *attribute.object, attribute.longName,
            attribute.longName, attribute.defaultValue
        );
        if (!status) return status;
        status = bd_util_nodes::configureInputUnitAttribute(unitAttributeFn);
        if (!status) return status;
    }

    for (const auto& separator : {
             std::pair<MObject*, const char*>{&channelBoxSeparator1, "_"},
             std::pair<MObject*, const char*>{&channelBoxSeparator2, "__"},
             std::pair<MObject*, const char*>{&channelBoxSeparator3, "___"},
             std::pair<MObject*, const char*>{&channelBoxSeparator4, "____"},
             std::pair<MObject*, const char*>{&channelBoxSeparator5, "_____"},
             std::pair<MObject*, const char*>{&channelBoxSeparator6, "______"},
             std::pair<MObject*, const char*>{&channelBoxSeparator7, "_______"},
             std::pair<MObject*, const char*>{&channelBoxSeparator8, "________"},
             std::pair<MObject*, const char*>{&channelBoxSeparator9, "_________"},
             std::pair<MObject*, const char*>{&channelBoxSeparator10, "__________"},
             std::pair<MObject*, const char*>{&channelBoxSeparator11, "___________"},
             std::pair<MObject*, const char*>{&channelBoxSeparator12, "____________"},
             std::pair<MObject*, const char*>{&channelBoxSeparator13, "_____________"},
             std::pair<MObject*, const char*>{&channelBoxSeparator14, "______________"},
         }) {
        *separator.first = enumAttributeFn.create(
            separator.second, separator.second, 0, &status
        );
        if (!status) return status;
        status = enumAttributeFn.addField("-----------------------------------", 0);
        if (!status) return status;
        status = enumAttributeFn.setStorable(false);
        if (!status) return status;
        status = enumAttributeFn.setConnectable(false);
        if (!status) return status;
    }

    status = addAttribute(shapeTransformMatrix);
    if (!status) return status;
    for (const MObject& attribute : {
             channelBoxSeparator1,
             shape1stAxis,
             shape2ndAxis,
             shapeAxisSwap,
             shape,
             channelBoxSeparator2,
             shapeFaceOffset1P,
             shapeFaceOffset1N,
             shapeFaceOffset2P,
             shapeFaceOffset2N,
             shapeFaceOffset3P,
             shapeFaceOffset3N,
             channelBoxSeparator3,
             shapeFaceScale1P,
             shapeFaceScale1N,
             shapeFaceScale2P,
             shapeFaceScale2N,
             shapeFaceScale3P,
             shapeFaceScale3N,
             channelBoxSeparator4,
             shapeDrawOnTop,
             shapeLineWidth,
             shapeLineTransparency,
             shapeFill,
             shapeFillTransparency,
             channelBoxSeparator5,
             shapeWide,
             shapeWideWidth,
             channelBoxSeparator6,
             shapeArcAngle,
             channelBoxSeparator7,
             shapeTemplateLine,
             shapeTemplateLineRate,
             shapeTemplateLineInvert,
             shapeTemplateFill,
             shapePartTemplate,
             shapeFinTemplate,
             shapeGuideLineTemplate,
             shapeOffsetLineTemplate,
             channelBoxSeparator8,
             shapePart,
             shapePartShape,
             shapePartType,
             shapePartOffset,
             shapePartSize,
             shapePartPrimarySize,
             shapePartOtherSize,
             shapePartLengthScale,
             shapePartWidthScale,
             shapePartHeightScale,
             channelBoxSeparator9,
             shapeFin,
             shapeFinType,
             shapeFinHeight,
             shapeFinWidthScale,
             channelBoxSeparator10,
             shapeGuideLine,
             channelBoxSeparator11,
             shapeOffsetLine,
             channelBoxSeparator12,
             shapeRootSize,
             shapeTranslate,
             shapeRotate,
             shapeScale,
             shapeAxisTranslate,
             shapeAxisRotate,
             shapeAxisScale,
             shapeSize,
             channelBoxSeparator13,
             boundsMode,
             showBoundsPreview,
             channelBoxSeparator14,
             customBoundsBaseSpaceXPlus,
             customBoundsBaseSpaceXMinus,
             customBoundsBaseSpaceYPlus,
             customBoundsBaseSpaceYMinus,
             customBoundsBaseSpaceZPlus,
             customBoundsBaseSpaceZMinus,
         }) {
        MFnAttribute attributeFn(attribute, &status);
        if (!status) return status;
        status = attributeFn.setKeyable(false);
        if (!status) return status;
        if (isShapeAttribute(attribute)) {
            status = attributeFn.setConnectable(false);
            if (!status) return status;
        }
        if (isDisplayAttribute(attribute)) {
            status = attributeFn.setInternal(true);
            if (!status) return status;
        }
        status = attributeFn.setChannelBox(true);
        if (!status) return status;
        status = addAttribute(attribute);
        if (!status) return status;
    }
    for (const MObject& attribute : {
             shapeFaceScale1P2,
             shapeFaceScale1P3,
             shapeFaceScale1N2,
             shapeFaceScale1N3,
             shapeFaceScale2P1,
             shapeFaceScale2P3,
             shapeFaceScale2N1,
             shapeFaceScale2N3,
             shapeFaceScale3P1,
             shapeFaceScale3P2,
             shapeFaceScale3N1,
             shapeFaceScale3N2,
             shapeTranslateX,
             shapeTranslateY,
             shapeTranslateZ,
             shapeRotateX,
             shapeRotateY,
             shapeRotateZ,
             shapeScaleX,
             shapeScaleY,
             shapeScaleZ,
             shapeAxisTranslateX,
             shapeAxisTranslateY,
             shapeAxisTranslateZ,
             shapeAxisRotateX,
             shapeAxisRotateY,
             shapeAxisRotateZ,
             shapeAxisScaleX,
             shapeAxisScaleY,
             shapeAxisScaleZ,
         }) {
        MFnAttribute attributeFn(attribute, &status);
        if (!status) return status;
        status = attributeFn.setKeyable(false);
        if (!status) return status;
        status = attributeFn.setConnectable(false);
        if (!status) return status;
        status = attributeFn.setChannelBox(true);
        if (!status) return status;
    }
    return MS::kSuccess;
}

bool BdControllerShapeNode::isBounded() const {
    return true;
}

MBoundingBox BdControllerShapeNode::boundingBox() const {
    return nodeBounds(thisMObject());
}

bool BdControllerShapeNode::excludeAsLocator() const {
    return false;
}
