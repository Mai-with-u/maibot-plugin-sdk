"""MaiBot Plugin SDK

插件开发的唯一依赖入口。插件不得导入 src.*，只能通过本 SDK 获取能力。

核心导出：
- MaiBotPlugin: 插件基类
- Tool, API, Command, EventHandler, HookHandler, MessageGateway, HomeCard, ReplyExtension: 组件声明装饰器
- Action: 兼容旧插件的装饰器，内部会转换为 Tool 声明
- PluginContext / PluginPaths: 插件运行时上下文与标准路径
"""

from .capabilities.send import SendResult
from .components import (
    API,
    Action,
    Command,
    EventHandler,
    HomeCard,
    HookHandler,
    LLMProvider,
    MessageGateway,
    ReplyExtension,
    Tool,
    WorkflowStep,
)
from .config import Field, PluginConfigBase
from .config_widgets import ConfigWidget, ConfigWidgetState
from .context import PluginContext, PluginPaths
from .desktop_pet_buttons import DesktopPetButton, DesktopPetButtonState
from .llm_provider import LLMProviderBase
from .plugin import MaiBotPlugin
from .types import (
    CONFIG_RELOAD_SCOPE_SELF,
    MAISAKA_REPLY_AFTER_SPLIT,
    ON_BOT_CONFIG_RELOAD,
    ON_MODEL_CONFIG_RELOAD,
    HookResult,
    ReplyAfterSplitPayload,
    ReplyPostProcessSegment,
)

# Runner 可以直接加载未安装的源码。此值由发版脚本从 pyproject.toml 同步。
__version__ = "2.25.0"

__all__ = [
    "MaiBotPlugin",
    "ConfigWidget",
    "ConfigWidgetState",
    "DesktopPetButton",
    "DesktopPetButtonState",
    "API",
    "Action",
    "Command",
    "Tool",
    "ReplyExtension",
    "EventHandler",
    "HookHandler",
    "HookResult",
    "MAISAKA_REPLY_AFTER_SPLIT",
    "ReplyAfterSplitPayload",
    "ReplyPostProcessSegment",
    "HomeCard",
    "LLMProvider",
    "LLMProviderBase",
    "MessageGateway",
    "WorkflowStep",
    "PluginConfigBase",
    "Field",
    "PluginContext",
    "PluginPaths",
    "SendResult",
    "CONFIG_RELOAD_SCOPE_SELF",
    "ON_BOT_CONFIG_RELOAD",
    "ON_MODEL_CONFIG_RELOAD",
]
