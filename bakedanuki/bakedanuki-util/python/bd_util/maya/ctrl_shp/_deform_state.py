# coding: utf-8
"""実際の変形接続と、非表示の方式の記録・手動切断した候補を区別する。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from maya.api import OpenMaya as om

from ._connections import plug_path
from ._deform_convert import convert_connections
from .deformation import (
    COMPONENTS,
    INPUTS,
    SCALE_INPUTS,
    DeformConnection,
    DeformationSettings,
)

Mode = Literal["compound", "components"]
ModeState = Literal["compound", "components", "mixed"]
_GROUP = {
    name: group
    for group, children in COMPONENTS.items()
    for name in (group, *children)
}


@dataclass
class Memory:
    """未使用はキーなし、使用済みで未接続は空のタプルとして区別する。"""

    selected: dict[str, Mode] = field(default_factory=dict[str, Mode])
    saved: dict[tuple[str, Mode], tuple[DeformConnection, ...]] = field(
        default_factory=dict[tuple[str, Mode], tuple[DeformConnection, ...]]
    )
    candidates: dict[str, DeformConnection] = field(
        default_factory=dict[str, DeformConnection]
    )

    def copy(self) -> Memory:
        """処理途中で失敗しても元の記録を変更しない作業用コピーを返す。"""
        return Memory(
            self.selected.copy(), self.saved.copy(), self.candidates.copy()
        )

    def for_scale(self) -> Memory:
        """軸カラーの本体からフォーカスへ渡せる方式・配線・候補だけを返す。"""
        return Memory(
            {k: v for k, v in self.selected.items() if k == "deformScale"},
            {k: v for k, v in self.saved.items() if k[0] == "deformScale"},
            {k: v for k, v in self.candidates.items() if k in SCALE_INPUTS},
        )


class Draft:
    """1つの親の1つの役割に対して、シーンを変えずに次の状態を組み立てる。"""

    def __init__(
        self, before: DeformationSettings, memory: Memory, *, scale_only: bool
    ) -> None:
        """シーンから読み取った直接接続を優先し、一時保持情報を分離する。"""
        self.before = before
        self.scale_only = scale_only
        self.memory = memory.copy()
        self.kind = before.deform_type
        self.links = {c.destination: c for c in before.connections}
        self.reset_names: set[str] = set()
        self.warnings: list[str] = []
        self.fresh: set[str] = set()

    def settings(self) -> DeformationSettings:
        """入力の宣言順を維持して接続済みの設定だけを返す。"""
        return DeformationSettings(
            self.kind, tuple(self.links[k] for k in INPUTS if k in self.links)
        )

    def supports(self, name: str) -> bool:
        """現在の形状が持つ入力に限り、直接接続や一時記録の変更を認める。"""
        return not self.scale_only or name in SCALE_INPUTS

    def _restore_link(self, link: DeformConnection) -> None:
        """失われた入力は初期化し、警告用の指定を未接続のまま残す。"""
        link = link.remap_source()
        name = link.destination
        if link.source_plug(skip_conversion=False) is None:
            self.reset_names.update(COMPONENTS.get(name, (name,)))
            self.memory.candidates[name] = link
            self.warnings.append(
                f"{link.source_name}.{link.source_path} → {name} の接続元が"
                "見つからないため、初期値を使用します。"
            )
            return
        self.links[name] = link
        self.memory.candidates.pop(name, None)

    def switch(self, group: str, mode: Mode, *, convert: bool = True) -> None:
        """混在は選んだ側を残し、初めての切り替えでだけ自動変換する。"""
        if not self.supports(group):
            return
        # 複数成分をまとめて指定しても、退避した方式を復元するのは初回だけ
        current = self.settings().connection_mode(group)
        active = current or self.memory.selected.get(group, "compound")
        self.memory.selected[group] = mode
        if active == mode:
            return

        # 反対側だけを退避する。未使用の空欄と手動切断済みの空欄を分ける
        previous: Mode = "compound" if mode == "components" else "components"
        names = (group,) if previous == "compound" else COMPONENTS[group]
        old = tuple(self.links.pop(n) for n in names if n in self.links)
        previous_key = (group, previous)
        if (
            old
            or previous_key in self.memory.saved
            or any(n in self.memory.candidates for n in names)
        ):
            self.memory.saved[previous_key] = old
        if current == "mixed":
            return

        # 一部だけ未接続でも、保存済みの方式に対しては不足成分を補わない
        key = (group, mode)
        if key in self.memory.saved:
            target = self.memory.saved[key]
        elif old and convert:
            target = convert_connections(group, mode, old)
            self.memory.saved[key] = target
        else:
            return
        for link in target:
            self._restore_link(link)

    def _select_input(self, name: str) -> None:
        """接続先に合う方式を選び、明示されていない成分を自動生成しない。"""
        group = _GROUP.get(name)
        if group is None:
            return
        if self.before.connection_mode(group) == "mixed":
            raise ValueError(
                f"{group} が混在しています。先に方式を選択してください。"
            )
        mode: Mode = "compound" if group == name else "components"
        self.switch(group, mode, convert=False)

    def connect(self, name: str, source: om.MPlug) -> None:
        """新規の接続は指定した入力だけに適用し、単位変換を Maya に任せる。"""
        if not self.supports(name):
            return
        self._select_input(name)
        self.fresh.add(name)
        self.memory.candidates.pop(name, None)
        node = om.MFnDependencyNode(source.node())
        self.links[name] = DeformConnection(
            name,
            om.MObjectHandle(source.node()),
            plug_path(source),
            node.absoluteName().removeprefix(":"),
        )

    def clear_input(self, name: str) -> None:
        """指定欄の消去では反対の方式の配線と他の成分の記録を残す。"""
        if not self.supports(name):
            return
        group = _GROUP.get(name)
        if group is not None:
            mode: Mode = "compound" if name == group else "components"
            current = self.settings().connection_mode(group)
            if current is not None and current != mode:
                raise ValueError(f"{group} の接続方式を先に選択してください。")
            if current is not None:
                self.memory.selected[group] = mode
            saved = self.memory.saved.get((group, mode), ())
            self.memory.saved[group, mode] = tuple(
                link for link in saved if link.destination != name
            )
        self.links.pop(name, None)
        self.memory.candidates.pop(name, None)
        self.reset_names.update(COMPONENTS.get(name, (name,)))

    def disconnect(self, name: str) -> None:
        """直接の接続だけを手動切断し、同じ方式に戻っても自動接続しない。"""
        link = self.links.get(name)
        if link is None:
            return
        self._select_input(name)
        self.memory.candidates[name] = self.links.pop(name)

    def reconnect(self, name: str) -> None:
        """手動切断時の変換経路を含む直接の接続元を再利用する。"""
        if not self.supports(name):
            return
        link = self.memory.candidates.get(name)
        if link is None or name in self.links:
            return
        self._select_input(name)
        self._restore_link(link)

    def reset(self, name: str | None) -> None:
        """指定入力を切断し、未接続の手入力値もノードの初期値に戻す。"""
        # 軸カラーに置換する前に退避した他の方式と候補は残す
        if self.scale_only and name is None:
            name = "deformScale"
        if name is not None and not self.supports(name):
            return
        if name is None:
            self.memory = Memory()
            self.links.clear()
            self.reset_names.update(n for n in INPUTS if n not in COMPONENTS)
            return
        if name in COMPONENTS:
            self.memory.selected.pop(name, None)
            self.memory.saved.pop((name, "compound"), None)
            self.memory.saved.pop((name, "components"), None)
            for child in COMPONENTS[name]:
                self.links.pop(child, None)
                self.memory.candidates.pop(child, None)
            self.links.pop(name, None)
            self.memory.candidates.pop(name, None)
            self.reset_names.update(COMPONENTS[name])
            return
        self.clear_input(name)

    def restore(
        self, settings: DeformationSettings, *, memory: Memory | None = None
    ) -> None:
        """対応する変形設定を適用し、未接続入力は手入力値も含めて初期化する。"""
        if self.scale_only:
            settings = settings.for_scale()
        if any(settings.connection_mode(g) == "mixed" for g in COMPONENTS):
            raise ValueError("一括と成分別が混在する設定は適用できません。")
        self.reset(None)
        # コピー時も実際の接続を優先し、既につながっている入力の旧候補は消す
        if memory is not None:
            self.memory = memory.copy()
        self.kind = settings.deform_type
        for link in settings.connections:
            group = _GROUP.get(link.destination)
            if group is not None:
                self.memory.selected[group] = (
                    "compound" if link.destination == group else "components"
                )
            self._restore_link(link)
