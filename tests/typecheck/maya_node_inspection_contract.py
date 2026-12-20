"""属性調査APIの公開値型を固定する。"""

from typing import assert_type

from maya.api import OpenMaya as om

from bd_util.maya.node.inspection import (
    NodeSelection,
    ScalarAttributeDisplayFilter,
    ScalarAttributeInfo,
    ScalarAttributeKind,
    ScalarAttributeTypeInfo,
    filter_scalar_attribute_paths,
    inspect_node_selection,
    inspect_scalar_attributes,
    inspect_scalar_attributes_by_type,
    inspect_scalar_attribute_types,
    matches_scalar_attribute_display_filter,
    node_display_name,
    selected_node_names,
)

assert_type(selected_node_names(), tuple[str, ...])
assert_type(selected_node_names(limit=50), tuple[str, ...])
assert_type(inspect_node_selection(), NodeSelection)
selection = assert_type(inspect_node_selection(limit=50), NodeSelection)
assert_type(selection.names, tuple[str, ...])
assert_type(selection.handles, tuple[om.MObjectHandle, ...])
assert_type(selection.dag_paths, tuple[om.MDagPath | None, ...])
assert_type(node_display_name("|parent|node"), str)
attributes = inspect_scalar_attributes("transform1")
assert_type(
    inspect_scalar_attributes_by_type("transform"),
    tuple[ScalarAttributeInfo, ...],
)
types = inspect_scalar_attribute_types("transform1", paths=("tx",))
assert_type(types, tuple[ScalarAttributeTypeInfo, ...])
for info in types:
    assert_type(info.path, str)
    assert_type(info.kind, ScalarAttributeKind)
assert_type(attributes, tuple[ScalarAttributeInfo, ...])
assert_type(
    inspect_scalar_attributes("transform1", paths=("tx",)),
    tuple[ScalarAttributeInfo, ...],
)
display_filter: ScalarAttributeDisplayFilter = "visible"
assert_type(
    filter_scalar_attribute_paths(attributes, display_filter), tuple[str, ...]
)
for attribute in attributes:
    assert_type(attribute.name, str)
    assert_type(attribute.path, str)
    assert_type(attribute.nice_name, str)
    assert_type(attribute.kind, ScalarAttributeKind)
    assert_type(attribute.keyable, bool)
    assert_type(attribute.channel_box, bool)
    assert_type(
        matches_scalar_attribute_display_filter(attribute, display_filter),
        bool,
    )
