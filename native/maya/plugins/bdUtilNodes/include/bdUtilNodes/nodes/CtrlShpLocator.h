#pragma once

#include <maya/MBoundingBox.h>
#include <maya/MPxLocatorNode.h>
#include <maya/MString.h>

namespace bdUtilNodes {

// 本体だけが持つ照会口。静的な調整を含め、変形入力と親の行列は評価しない。
class CtrlShpLocator : public MPxLocatorNode {
public:
    virtual MBoundingBox baseBounds() const = 0;
};

extern const MString baseBoundsCommandName;
void* createBaseBoundsCommand();

}
