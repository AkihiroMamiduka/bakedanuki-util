#pragma once

namespace bdUtilNodes::fixedCube {

constexpr const char* attributeShortName(
    [[maybe_unused]] const char* longName, [[maybe_unused]] const char* researchName
) {
#if defined(BD_CUBE_RESEARCH_LEGACY_NAMES) || defined(BD_CUBE_FRAME_TRACE) || \
    defined(BD_FILLED_CUBE_RESEARCH) || defined(BD_FILLED_CUBE_L_REFERENCE)
    return researchName;
#else
    return longName;
#endif
}

}
