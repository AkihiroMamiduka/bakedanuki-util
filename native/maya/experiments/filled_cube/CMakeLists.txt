cmake_minimum_required(VERSION 3.27.3)
project(bd_filled_cube_research LANGUAGES CXX)
set(MAYA_VERSION "2025" CACHE STRING "Target Maya version")
set(MAYA_LOCATION "C:/Program Files/Autodesk/Maya${MAYA_VERSION}" CACHE PATH "Maya installation")
set(FILLED_CUBE_OUTPUT_DIRECTORY
    "${CMAKE_CURRENT_SOURCE_DIR}/../../../../build/fixed_cube/maya${MAYA_VERSION}/Release"
    CACHE PATH "Release research plug-in directory")
option(BD_FILLED_CUBE_ITEM_STUDY "Build the independent SubScene item-replacement study plug-in" OFF)
set(FILLED_CUBE_BINARY_NAME "" CACHE STRING "Override the research binary name for an isolated comparison")
option(BD_FILLED_CUBE_PARALLEL_GEOMETRY "Compare parallel and serial Geometry updates" OFF)
option(BD_FILLED_CUBE_ON_DEMAND_WIRE "Schedule retained Geometry item buffers when requested by VP2" OFF)
option(BD_FILLED_CUBE_GEOMETRY_WORLD_MATRIX "Keep Geometry faces separate and read their draw-context world matrix" OFF)
set(node_root "${CMAKE_CURRENT_SOURCE_DIR}/../../plugins/bdUtilNodes")
add_library(bdFilledCubeResearch SHARED Plugin.cpp
    "${node_root}/src/nodes/BdShpFCubeNode.cpp"
    "${node_root}/src/nodes/BdShpFCubeDisplay.cpp"
    "${node_root}/src/nodes/BdShpFCubeGeometryOverride.cpp"
    "${node_root}/src/nodes/BdShpFCubeSubSceneOverride.cpp"
    "${node_root}/src/nodes/FilledCubeSubSceneBuffers.cpp"
    "${node_root}/src/nodes/BdShpFCubeDrawOverride.cpp")
add_library(bdFilledCubeLineReferenceStudy SHARED EXCLUDE_FROM_ALL
    ../fixed_cube/CubePlugin.cpp
    # 完成版 L の Part / Wide の頂点収集は bdControllerShape の makeCubeLines を共有する。
    "${node_root}/src/nodes/BdControllerShapeNode.cpp"
    "${node_root}/src/attributes/Double3Attribute.cpp"
    "${node_root}/src/attributes/DoubleLinear3Attribute.cpp"
    "${node_root}/src/attributes/NumericAttribute.cpp"
    "${node_root}/src/attributes/RotateAttribute.cpp"
    "${node_root}/src/attributes/UnitAttribute.cpp"
    "${node_root}/src/nodes/BdShpLCubeNode.cpp"
    "${node_root}/src/nodes/BdShpLCubeGeometryOverride.cpp"
    "${node_root}/src/nodes/BdShpFCubeNode.cpp"
    "${node_root}/src/nodes/BdShpFCubeDisplay.cpp")
foreach(target bdFilledCubeResearch bdFilledCubeLineReferenceStudy)
    target_include_directories(${target} PRIVATE "${MAYA_LOCATION}/include" "${node_root}/include")
    target_compile_features(${target} PRIVATE cxx_std_17)
    target_compile_options(${target} PRIVATE /EHsc /utf-8 /permissive- /W4 /Zc:__cplusplus)
    target_compile_definitions(${target} PRIVATE NT_PLUGIN REQUIRE_IOSTREAM)
    target_link_libraries(${target} PRIVATE "${MAYA_LOCATION}/lib/Foundation.lib"
        "${MAYA_LOCATION}/lib/OpenMaya.lib" "${MAYA_LOCATION}/lib/OpenMayaUI.lib"
        "${MAYA_LOCATION}/lib/OpenMayaRender.lib" "${MAYA_LOCATION}/lib/OpenMayaAnim.lib")
    set_target_properties(${target} PROPERTIES PREFIX "" SUFFIX ".mll" CXX_EXTENSIONS OFF
        RUNTIME_OUTPUT_DIRECTORY_RELEASE "${FILLED_CUBE_OUTPUT_DIRECTORY}")
endforeach()
target_compile_definitions(bdFilledCubeResearch PRIVATE BD_FILLED_CUBE_RESEARCH)
target_include_directories(bdFilledCubeLineReferenceStudy PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}")
target_compile_definitions(bdFilledCubeLineReferenceStudy PRIVATE BD_FILLED_CUBE_L_REFERENCE)
if(BD_FILLED_CUBE_ITEM_STUDY)
    target_compile_definitions(bdFilledCubeResearch PRIVATE BD_FILLED_CUBE_ITEM_STUDY)
    set_target_properties(bdFilledCubeResearch PROPERTIES OUTPUT_NAME bdFilledCubeItemStudy)
endif()
if(BD_FILLED_CUBE_PARALLEL_GEOMETRY)
    target_compile_definitions(bdFilledCubeResearch PRIVATE BD_FILLED_CUBE_PARALLEL_GEOMETRY)
    set_target_properties(bdFilledCubeResearch PROPERTIES OUTPUT_NAME bdFilledCubeParallelGeometryStudy)
endif()
if(BD_FILLED_CUBE_ON_DEMAND_WIRE)
    target_compile_definitions(bdFilledCubeResearch PRIVATE BD_FILLED_CUBE_ON_DEMAND_WIRE)
    set_target_properties(bdFilledCubeResearch PROPERTIES OUTPUT_NAME bdFilledCubeOnDemandWireStudy)
endif()
if(BD_FILLED_CUBE_GEOMETRY_WORLD_MATRIX)
    target_compile_definitions(bdFilledCubeResearch PRIVATE BD_FILLED_CUBE_GEOMETRY_WORLD_MATRIX)
    set_target_properties(bdFilledCubeResearch PROPERTIES OUTPUT_NAME bdFilledCubeWorldMatrixStudy)
endif()
if(FILLED_CUBE_BINARY_NAME)
    set_target_properties(bdFilledCubeResearch PROPERTIES OUTPUT_NAME "${FILLED_CUBE_BINARY_NAME}")
endif()
