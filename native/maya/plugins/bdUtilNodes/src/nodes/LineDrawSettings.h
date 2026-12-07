#pragma once

#include "ControllerDrawAttributes.h"

namespace bdUtilNodes::lineShape {

struct DrawAttributes : controllerDraw::DrawAttributes {
    MStatus initialize() { return controllerDraw::DrawAttributes::initialize("________"); }

    void configCache(unsigned int connected, MCacheSchema& schema) const {
        controllerDraw::DrawAttributes::configCache(connected, schema, "Could not cache Line draw input");
    }
};

}
