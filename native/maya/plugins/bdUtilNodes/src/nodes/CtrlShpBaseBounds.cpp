#include "bdUtilNodes/nodes/CtrlShpLocator.h"

#include <string_view>
#include <maya/MArgList.h>
#include <maya/MDoubleArray.h>
#include <maya/MFnDependencyNode.h>
#include <maya/MPxCommand.h>
#include <maya/MSelectionList.h>

namespace bdUtilNodes {

const MString baseBoundsCommandName("bdCtrlShpBaseBounds");

namespace {

class BaseBoundsCommand final : public MPxCommand {
public:
    MStatus doIt(const MArgList& args) override {
        // 暗黙の選択、パターンや属性指定からのノード解決を許可しない。
        if (args.length() != 1) return MS::kInvalidParameter;
        const auto name = args.asString(0);
        if (!name.length() || std::string_view(name.asChar()).find_first_of("*?.[]") != std::string_view::npos) {
            return MS::kInvalidParameter;
        }
        MSelectionList matches;
        MObject object;
        if (!matches.add(name) || matches.length() != 1 || !matches.getDependNode(0, object)) {
            return MS::kInvalidParameter;
        }

        MStatus status;
        const MFnDependencyNode fn(object, &status);
        if (!status) return status;
        const auto* node = dynamic_cast<const CtrlShpLocator*>(fn.userNode());
        if (!node) return MS::kInvalidParameter;
        const auto bounds = node->baseBounds();

        // Maya の表示単位によらずローカル座標の cm 値を返す。
        const auto minimum = bounds.min();
        const auto maximum = bounds.max();
        const double values[] = {minimum.x, minimum.y, minimum.z, maximum.x, maximum.y, maximum.z};
        setResult(MDoubleArray(values, 6));
        return MS::kSuccess;
    }
};

}

void* createBaseBoundsCommand() { return new BaseBoundsCommand; }

}
