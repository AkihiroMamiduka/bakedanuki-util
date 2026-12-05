#include "bdUtilNodes/nodes/BdShpFCubeNode.h"

#include <maya/MDrawRegistry.h>
#include <maya/MFnPlugin.h>
#include <maya/MGlobal.h>

namespace {
using namespace bdUtilNodes::filledCube;
using MHWRender::MDrawRegistry;

MStatus setOverride(bool deformable, bool enable) {
    const auto& name = classification(deformable);
    const auto& registrant = Node::registrant;
    switch (backend()) {
    case Backend::draw:
        return enable ? MDrawRegistry::registerDrawOverrideCreator(name, registrant, createDrawOverride) :
            MDrawRegistry::deregisterDrawOverrideCreator(name, registrant);
    case Backend::subScene:
        return enable ? MDrawRegistry::registerSubSceneOverrideCreator(name, registrant, createSubSceneOverride) :
            MDrawRegistry::deregisterSubSceneOverrideCreator(name, registrant);
    default:
        return enable ? MDrawRegistry::registerGeometryOverrideCreator(name, registrant, createGeometryOverride) :
            MDrawRegistry::deregisterGeometryOverrideCreator(name, registrant);
    }
}

MStatus registerType(MFnPlugin& plugin, bool deformable) {
    const auto& name = deformable ? Node::deformableName : Node::fixedName;
    const auto& id = deformable ? Node::deformableId : Node::fixedId;
    auto status = plugin.registerNode(name, id, deformable ? Node::createDeformable : Node::creator,
        deformable ? Node::initializeDeformable : Node::initializeFixed,
        MPxNode::kLocatorNode, &classification(deformable));
    if (!status) return status;
    status = setOverride(deformable, true);
    if (!status) plugin.deregisterNode(id);
    return status;
}

MStatus deregisterType(MFnPlugin& plugin, bool deformable) {
    auto status = setOverride(deformable, false);
    const auto& name = deformable ? Node::deformableName : Node::fixedName;
    if (!status) {
        MGlobal::displayError(MString("Failed to deregister draw override for ") + name + ": " + status.errorString());
        return status;
    }
    status = plugin.deregisterNode(deformable ? Node::deformableId : Node::fixedId);
    if (!status) {
        MGlobal::displayError(MString("Failed to deregister ") + name + ": " + status.errorString());
        const auto restore = setOverride(deformable, true);
        if (!restore) restore.perror("Failed to restore Filled Cube draw override");
    }
    return status;
}
}

MStatus initializePlugin(MObject object) {
    MFnPlugin plugin(object, "bakedanuki", "0.1.0-research", "Any");
    auto status = registerType(plugin, false);
    if (!status) return status;
    status = registerType(plugin, true);
    if (!status) deregisterType(plugin, false);
    return status;
}

MStatus uninitializePlugin(MObject object) {
    if (!bdUtilNodes::filledCube::drawStatesReadyForUnload()) {
        MGlobal::displayError("Filled Cube rasterizer state was not restored before unload");
        return MS::kFailure;
    }
    MFnPlugin plugin(object);
    auto status = deregisterType(plugin, true);
    if (!status) return status;
    status = deregisterType(plugin, false);
    if (!status) {
        registerType(plugin, true);
        return status;
    }
    bdUtilNodes::filledCube::cleanupSubSceneResources();
    bdUtilNodes::filledCube::cleanupShaders();
    return MS::kSuccess;
}
