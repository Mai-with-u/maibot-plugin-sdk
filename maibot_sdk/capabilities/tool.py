"""LLM 工具定义查询与 MaiSaka 内置工具管理。"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, Literal, TypedDict

if TYPE_CHECKING:
    from maibot_sdk.context import PluginContext


class BuiltinToolBlockScope(TypedDict, total=False):
    """内置工具禁用范围，已填写的条件必须同时匹配。"""

    platform: str
    chat_type: Literal["group", "private"]
    session_id: str


class ToolCapability:
    """工具内省与禁用规则管理。"""

    def __init__(self, ctx: PluginContext):
        self._ctx = ctx

    async def get_definitions(self) -> Any:
        """获取所有可用的 LLM 工具定义

        Returns:
            工具定义列表，每个工具包含 name/description/parameters
        """
        return await self._ctx.call_capability("tool.get_definitions")

    async def set_builtin_tool_block_rule(
        self,
        rule_id: str,
        *,
        scope: BuiltinToolBlockScope | Literal["global"],
        tool_names: Sequence[str],
    ) -> None:
        """新增或替换本插件的一条内置工具禁用规则。"""
        await self._ctx.call_capability(
            "tool.manage_builtin_blocks", action="set", rule_id=rule_id, scope=scope, tool_names=list(tool_names)
        )

    async def remove_builtin_tool_block_rule(self, rule_id: str) -> None:
        """撤销本插件的一条内置工具禁用规则。"""
        await self._ctx.call_capability("tool.manage_builtin_blocks", action="remove", rule_id=rule_id)
