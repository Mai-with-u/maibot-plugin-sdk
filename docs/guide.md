# MaiBot 插件开发指南

本文档面向 MaiBot 插件开发者，覆盖从环境搭建到发布上线的完整流程。

聊天附件的登记、读取、流式上传下载和发送见[文件能力](files.md)；SDK 2.17.0 新增 `ctx.files`，需要配套启用主程序文件服务。

插件在 `webui.json` 的 `pages` 中声明 WebUI 页面，MaiBot 自动将页面加入侧栏。预置组件处理简单展示和标量表单，HTML 页面负责自由布局及复杂交互。完整声明、JavaScript 桥接、安全边界与迁移步骤见[WebUI 页面开发文档](https://docs.mai-mai.org/plugin/webui-pages)，Python 图片领取见[WebUI 图片上传](webui-uploads.md)。当前开发协议为 `schema_version: 2`，需要配套更新主程序和 dashboard；SDK 版本与页面协议分别管理。

---

## 目录

- [Manifest 插件类别](#manifest-插件类别)
- [环境准备](#环境准备)
- [快速开始](#快速开始)
- [插件结构](#插件结构)
- [插件基类](#插件基类)
  - [配置模型](#配置模型)
  - [运行时路径](#运行时路径)
- [组件装饰器](#组件装饰器)
  - [API](#api)
  - [Command](#command)
  - [Action](#action)
  - [Tool](#tool)
  - [ReplyExtension 回复扩展](reply_extensions.md)
  - [EventHandler](#eventhandler)
  - [HookHandler](#hookhandler)
  - [MessageGateway](#messagegateway)
  - [HomeCard](#homecard)
  - [LLMProvider](#llmprovider)
- [能力代理](#能力代理)
  - [API -- 插件 API](#api----插件-api)
  - [Gateway -- 消息网关](#gateway----消息网关)
  - [Send -- 消息发送](#send----消息发送)
  - [Database -- 数据库](#database----数据库)
  - [LLM -- 大语言模型](#llm----大语言模型)
  - [Config -- 配置](#config----配置)
  - [Emoji -- 表情包](#emoji----表情包)
  - [Message -- 消息查询](#message----消息查询)
  - [Frequency -- 频率控制](#frequency----频率控制)
  - [Component -- 组件管理](#component----组件管理)
  - [Chat -- 聊天流](#chat----聊天流)
  - [Person -- 用户信息](#person----用户信息)
  - [Render -- 渲染](#render----渲染)
  - [Knowledge -- 知识库](#knowledge----知识库)
  - [Tool -- 工具定义](#tool----工具定义)
  - [Maisaka -- 上下文与主动任务](#maisaka----上下文与主动任务)
  - [WebUI -- 页面与图片上传](#webui----页面与图片上传)
  - [InternalChat -- 内部统一聊天](#internalchat----内部统一聊天)
  - [Logger -- 日志](#logger----日志)
- [消息模型](#消息模型)
- [类型定义](#类型定义)
- [生命周期](#生命周期)
- [运行机制](#运行机制)
- [调试与测试](#调试与测试)
- [发布插件](#发布插件)
- [常见问题](#常见问题)

---

## Manifest 插件类别

`plugin_type` 表示插件的主要类别，供 WebUI 展示和筛选。字段可省略；缺省或填写 `extension` 时显示为“无类别”，不列入分类筛选。请选择最能代表插件主要功能的一项。

- `adapter` — 适配器：接入聊天平台或消息协议
- `tool` — 工具：命令、查询和模型可调用工具
- `provider` — 服务提供方：LLM、TTS、API 等能力提供方
- `management` — 管理：群管理、权限和后台管理
- `data` — 数据与知识：统计、记忆、知识库和数据处理
- `media` — 媒体：图片、语音、视频和表情处理
- `game` — 游戏娱乐：游戏、娱乐和互动
- `integration` — 外部集成：外部平台、搜索服务和 Webhook
- `other` — 其他：无法归入已有类别的插件
- `chat` — 聊天：对话、回复和聊天行为增强
- `creative` — 创作：绘画、写作和内容生成
- `automation` — 自动化：定时任务、自动执行和工作流
- `deskpet` — 桌宠：桌面宠物及相关交互

兼容旧值：`knowledge` 显示为数据与知识，`entertainment` 显示为游戏娱乐，`search` 显示为外部集成；其他未知值显示为其他。Host 目前接受字符串，不强制校验上述枚举。`adapter` 还用于适配器 Runner 分组。

完整字段和校验规则见 [Manifest 文档](https://docs.maibot.chat/plugin/manifest)。

## 环境准备

Python >= 3.10。

```bash
pip install maibot-plugin-sdk
```

本地联调 SDK 时，可在启动 MaiBot 前设置：

```powershell
$env:MAIBOT_PLUGIN_SDK_PATH = "C:\GitHub\MaiBot-dev\maibot-plugin-sdk"
uv run python bot.py
```

MaiBot Runner 会优先从该路径导入 `maibot_sdk`，并使用本地 `pyproject.toml` 中的版本号进行兼容性检查。构建本地 SDK 分发包可执行 `uv sync --extra dev`、`uv run pytest`、`uv build`。

安装后即可在代码中导入：

```python
from maibot_sdk import API, Command, EventHandler, Field, HomeCard, HookHandler, LLMProvider, MaiBotPlugin, MessageGateway, PluginConfigBase, Tool
```

SDK 的运行时依赖仅有 `pydantic` 和 `msgpack`，不会引入额外框架。

---

## 快速开始

创建一个最小插件，只需三步：

1. 在 MaiBot 的 `plugins/` 目录下新建文件夹，例如 `plugins/hello/`
2. 创建 `plugin.py`：

```python
from maibot_sdk import Command, CONFIG_RELOAD_SCOPE_SELF, MaiBotPlugin, Tool
from maibot_sdk.types import ToolParameterInfo, ToolParamType

class HelloPlugin(MaiBotPlugin):
    async def on_load(self) -> None:
        return None

    async def on_unload(self) -> None:
        return None

    async def on_config_update(self, scope: str, config_data: dict[str, object], version: str) -> None:
        if scope == CONFIG_RELOAD_SCOPE_SELF:
            self.ctx.logger.info("插件配置已更新: version=%s", version)
        del config_data

    @Tool(
        "say_hello",
        description="在当前聊天中发送问候",
        parameters=[
            ToolParameterInfo(
                name="stream_id",
                param_type=ToolParamType.STRING,
                description="当前聊天流 ID",
                required=True,
            ),
        ],
    )
    async def handle_greet(self, stream_id: str, **kwargs):
        del kwargs
        await self.ctx.send.text("你好！", stream_id)
        return {"success": True, "message": "已回复"}

    @Command("hello", pattern=r"^/hello")
    async def handle_hello(self, **kwargs):
        await self.ctx.send.text("Hello!", kwargs["stream_id"])
        return True, "Hello!", 2

def create_plugin():
    return HelloPlugin()
```

3. 启动 MaiBot，插件会被自动发现和加载。

**关键约束**：

- 入口文件必须是 `plugin.py`
- 必须定义模块级函数 `create_plugin()`，返回 `MaiBotPlugin` 子类实例
- SDK 插件必须实现 `on_load()`、`on_unload()`、`on_config_update(scope, config_data, version)` 三个生命周期方法
- 插件代码不得直接 import `src.*` 模块，所有能力通过 `self.ctx` 获取

---

## 插件结构

推荐的目录布局：

```
plugins/
  my_plugin/
    _manifest.json   # 插件清单；声明依赖、能力和 LLM Provider（按 Host 版本要求）
    plugin.py        # 入口文件（必需）
    .gitignore       # 包含 /config.toml
    README.md        # 插件说明（可选）
    utils.py         # 自定义工具模块（可选）
    ...
```

`plugin.py` 是唯一约定的入口文件名。启用 Manifest v2 的运行时会读取 `_manifest.json`，其中 LLM Provider 必须做静态声明；普通插件未使用 LLM Provider 时可按当前 Host 要求保留现有清单结构。

---

## 插件基类

所有插件必须继承 `MaiBotPlugin`：

```python
from maibot_sdk import MaiBotPlugin

class MyPlugin(MaiBotPlugin):
    async def on_load(self) -> None:
        return None

    async def on_unload(self) -> None:
        return None

    async def on_config_update(self, scope: str, config_data: dict[str, object], version: str) -> None:
        del scope
        del config_data
        del version

def create_plugin():
    return MyPlugin()
```

### 属性

| 属性 | 类型 | 说明 |
|------|------|------|
| `self.ctx` | `PluginContext` | 运行时上下文，由 Runner 注入。未初始化时访问会抛出 `RuntimeError` |

### 类属性

| 属性 | 类型 | 说明 |
|------|------|------|
| `config_reload_subscriptions` | `Iterable[str]` | 订阅全局配置热更新广播，仅支持 `bot` / `model` |
| `config_model` | `type[PluginConfigBase] \| None` | 配置模型类，定义配置结构、默认值和 WebUI Schema |

### 生命周期回调

| 方法 | 说明 |
|------|------|
| `async on_load()` | 插件完成上下文注入、配置注入、能力 bootstrap 和组件注册后调用，可用于初始化资源 |
| `async on_unload()` | 插件卸载前调用，可用于清理资源 |
| `async on_config_update(scope, config_data, version)` | 配置热更新时调用；`scope` 取值为 `self`、`bot`、`model` |

这三个方法对 SDK 插件都是必选实现。Runner 在加载阶段会检查子类是否覆盖；未实现时会直接拒绝加载。

### get_components()

`get_components()` 由 Runner 自动调用，收集所有被装饰器标记的组件声明，并自动合并通过 `register_dynamic_api()` 注册的动态 API 组件，无需手动覆盖。

### get_config_reload_subscriptions()

`get_config_reload_subscriptions()` 会返回归一化后的全局配置热更新订阅列表。普通插件通常只需要在类属性上声明：

```python
from maibot_sdk import MaiBotPlugin, ON_BOT_CONFIG_RELOAD, ON_MODEL_CONFIG_RELOAD

class ConfigAwarePlugin(MaiBotPlugin):
    config_reload_subscriptions = {ON_BOT_CONFIG_RELOAD, ON_MODEL_CONFIG_RELOAD}
```

插件自身目录下的 `config.toml` 更新不需要声明订阅，Runner 会固定通过 `on_config_update(scope="self", ...)` 通知。

### 配置模型

插件通过 `config_model` 定义配置结构、默认值和 WebUI Schema，并通过 `self.config` 读取配置：

```python
from typing import Any, Dict

from maibot_sdk import Field, MaiBotPlugin, PluginConfigBase

class PluginSection(PluginConfigBase):
    """插件基础配置。"""

    __ui_label__ = "插件设置"
    __ui_i18n__ = {
        "en_US": {
            "title": "Plugin Settings",
            "description": "Basic plugin settings.",
        }
    }

    config_version: str = Field(default="1.0.0", description="配置版本")
    enabled: bool = Field(default=True, description="是否启用插件")
    greeting: str = Field(
        default="你好！",
        description="默认问候语",
        json_schema_extra={
            "label": "问候语",
            "placeholder": "请输入默认问候语",
            "i18n": {
                "en_US": {
                    "label": "Greeting",
                    "placeholder": "Enter the default greeting",
                },
                "ja_JP": {
                    "label": "挨拶文",
                    "placeholder": "デフォルトの挨拶文を入力してください",
                },
            },
        },
    )

class GreetingPluginConfig(PluginConfigBase):
    """插件完整配置。"""

    plugin: PluginSection = Field(default_factory=PluginSection)

class GreetingPlugin(MaiBotPlugin):
    config_model = GreetingPluginConfig

    async def on_load(self) -> None:
        self.ctx.logger.info("当前问候语: %s", self.config.plugin.greeting)

    async def on_unload(self) -> None:
        return None

    async def on_config_update(self, scope: str, config_data: Dict[str, Any], version: str) -> None:
        return None

def create_plugin():
    return GreetingPlugin()
```

SDK 提供以下配置接口：

- `get_default_config()`：根据模型默认值构造默认配置字典。
- `get_webui_config_schema()`：根据模型与 `Field(..., json_schema_extra=...)` 元数据生成 WebUI Schema。
- `self.config`：返回已经校验并补齐默认值后的强类型配置对象。
- `get_plugin_config_data()`：返回当前插件持有的原始配置字典副本。

说明：

- 配置字段均需提供默认值，并声明 `plugin.config_version`。
- Runner 首次加载时在插件目录生成 `config.toml`；源码仓库的 `.gitignore` 应包含 `/config.toml`。
- 调整配置结构时更新模型中的 `plugin.config_version`。Runner 按版本重建配置，保留同名且类型兼容的字段值、补齐新增字段并移除废弃字段。
- 配置节标题、排序、图标可通过 `__ui_label__`、`__ui_order__`、`__ui_icon__` 设置；如需按 WebUI 语言切换配置节标题或说明，可设置 `__ui_i18n__`，键名使用 `title` / `description`。
- `Field(..., json_schema_extra=...)` 可携带 `label`、`hint`、`placeholder`、`x-widget`、`x-icon`、`depends_on`、`depends_value`、`step` 等 UI 元数据。
- `Literal[...]` 会自动生成 `choices`；若字段类型为 `list[Literal[...]]`，生成的 Schema 会继续使用 `type: "select"`，并额外输出 `multiple: true`。
- 字段级多语言文本可写入 `json_schema_extra["i18n"]`，结构为 `{locale: {"label": "...", "hint": "...", "placeholder": "..."}}`。WebUI 会优先按当前语言读取 `i18n`，再回退到 `label`、`hint`、`placeholder` 的默认文本。

### 从环境变量读取配置

有些用户习惯把 API Key、代理地址放在系统环境变量里。在配置字段上用 `env` 声明变量名，SDK 会在用户没有填写时读取它：

```python
from maibot_sdk import Field, PluginConfigBase

class ServiceConfig(PluginConfigBase):
    api_key: str = Field(
        default="",
        description="服务的 API Key",
        json_schema_extra={
            "label": "API Key",
            "x-widget": "password",
            "env": "DEMO_SERVICE_API_KEY",
        },
    )
```

插件统一从 `self.config` 取值，不需要再写 `os.getenv()`。

- 用户在插件配置里填写的值优先，留空才读取环境变量。环境变量修改后需要重启 MaiBot。
- 字段类型必须是 `str`，默认值必须是空字符串。列表元素的字段不支持 `env`。
- 环境变量的值只出现在 `self.config` 里。`get_plugin_config_data()` 和 `on_config_update()` 的 `config_data` 仍是用户填写的内容，需要保存配置时使用它们，不要保存 `self.config` 导出的内容，否则密钥会写进文件。
- `MAIBOT_` 开头的名称留给主程序，声明时会报错。第三方服务沿用它自己的惯用名称，插件自有的设置加上插件名前缀，避免与其他插件重名。
- 配置页 Schema 会带上变量名 `env` 和是否已设置 `env_available`，不包含值。
- 旧版 SDK 会忽略 `env`，插件仍能加载，但不会读取环境变量。插件依赖此功能时，应在清单里提高 SDK 的最低版本。

声明让用户和审核者知道插件会读取什么，并不隔离插件：同一个 Runner 里的其他插件也能读到这些环境变量。

### 聊天流选择字段

主程序 WebUI 支持 `x-widget: "chat-stream"`。字段类型为 `str` 时单选，`List[str]` 时多选。下拉菜单显示真实会话名称、平台和目标号码，支持搜索，并保留手动输入聊天流 ID 的入口；配置中保存真实 `session_id` 字符串。此控件沿用 SDK 的 UI 元数据协议，无需新增插件能力权限。

```python
from typing import List

from maibot_sdk import Field, PluginConfigBase

class SharingConfig(PluginConfigBase):
    stream_ids: List[str] = Field(
        default_factory=list,
        description="接收分享的聊天流",
        json_schema_extra={"label": "分享目标", "x-widget": "chat-stream"},
    )
```

单选时使用 `stream_id: str = Field(default="", json_schema_extra={"x-widget": "chat-stream"})`。手动输入支持真实聊天流 ID，以及 `platform:id:type`（如 `qq:123456:group`、`qq:123456:private`），也可用空格或逗号分隔三个字段。目标格式会解析为已存在的真实会话后保存 ID；匹配多个账号时需从下拉菜单选择具体会话。手动输入不会创建聊天流，业务调用仍需校验 ID 是否对应已存在的真实会话。需要配套支持此控件的主程序 WebUI；旧版 WebUI 应升级后使用。

### 运行时路径

插件需要保存运行时文件时，应使用 Runner 授予的标准路径，不要自行根据插件源码目录或主程序根目录拼接路径：

```python
data_path = self.ctx.paths.data_dir / "records.json"
runtime_path = self.ctx.paths.runtime_dir / "render.png"
```

| 属性 | 说明 |
|------|------|
| `self.ctx.paths.data_dir` | 插件持久化数据目录，默认由 Host 映射到 `data/plugins/<plugin_id>/` |
| `self.ctx.paths.runtime_dir` | 插件非持久运行时目录，默认由 Host 映射到 `temp/plugins/<plugin_id>/` |

`data_dir` 用于数据库、JSON、用户设置等需要长期保留的数据；`runtime_dir` 用于缓存、下载暂存、渲染中间产物等可清理文件。实际路径由运行时按插件 ID 分配，插件只使用被授予的目录。

---

## 组件装饰器

组件是插件对外暴露的功能单元。通过装饰器声明组件，Runner 在加载插件时自动收集并注册到 Host。

当前 SDK 对外推荐 8 种正式声明装饰器：`API`、`Command`、`Tool`、`EventHandler`、`HookHandler`、`MessageGateway`、`HomeCard`、`LLMProvider`。`WorkflowStep` 已在 2.0 中移除，仅保留一个会抛错的占位入口用于提示迁移。

### API

`@API` 用于声明插件向其他插件暴露的可调用接口。只有设置 `public=True` 的 API 才能被其他插件通过 `self.ctx.api.call()` 调用。

```python
from maibot_sdk import API, MaiBotPlugin

class MathPlugin(MaiBotPlugin):
    async def on_load(self) -> None:
        return None

    async def on_unload(self) -> None:
        return None

    async def on_config_update(self, scope: str, config_data: dict[str, object], version: str) -> None:
        del scope
        del config_data
        del version

    @API("sum_numbers", description="计算整数和", version="1", public=True)
    async def sum_numbers(self, a: int, b: int) -> dict[str, int]:
        return {"result": a + b}
```

**参数列表**：

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `name` | `str` | (必填) | API 名称 |
| `description` | `str` | `""` | API 描述 |
| `version` | `str` | `"1"` | API 版本 |
| `public` | `bool` | `False` | 是否允许其他插件调用 |
| `**metadata` | `dict[str, Any]` | `{}` | 附加元数据 |

说明：

- API 组件会注册到 Host 的 API 注册表中，可被 `ctx.api.get()` / `ctx.api.list()` / `ctx.api.call()` 查询和调用。
- `public=False` 时，API 仍会注册，但默认仅供插件自身或 Host 内部流程使用。
- 除静态 `@API` 外，插件也可以通过 `register_dynamic_api()` / `unregister_dynamic_api()` / `sync_dynamic_apis()` 维护动态 API 集合，适合 MCP 服务上下线这类场景。

### Command

Command 是命令处理器，通过正则表达式匹配用户输入。

```python
from maibot_sdk import Command

@Command("set_mode", description="设置模式", pattern=r"^/mode\s+(\w+)", aliases=["/m"])
async def handle_mode(self, **kwargs):
    # kwargs 中包含 match 对象和原始消息
    await self.ctx.send.text("模式已切换", kwargs["stream_id"])
    return True, "done", 2
```

**参数列表**：

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `name` | `str` | (必填) | 组件名称 |
| `description` | `str` | `""` | 描述 |
| `pattern` | `str` | `""` | 正则匹配模式 |
| `aliases` | `list[str]` | `[]` | 命令别名 |

**返回值**：`(success: bool, response: str, priority: int)`

- `priority` -- 回复优先级（数值越大越优先）

### Action

`Action` 现在是**兼容旧插件的声明入口**，不再是 SDK 推荐的新能力声明方式。主程序内部已经统一按 Tool 抽象处理这类能力，所以：

- 新插件请优先使用 `@Tool`
- 旧插件迁移时如果想少改动，可以暂时保留 `@Action`
- `@Action` 会在 SDK 内部自动转换成 Tool 声明，并将旧的激活条件和提示语保留在描述与元数据中，参数信息保留在 Schema 中

```python
from maibot_sdk import Action
from maibot_sdk.types import ActivationType, ChatMode

@Action(
    "greet",
    description="向用户打招呼",
    activation_type=ActivationType.KEYWORD,
    activation_keywords=["你好", "hello"],
    chat_mode=ChatMode.NORMAL,
    action_require=["send"],
)
async def handle_greet(self, **kwargs):
    stream_id = kwargs["stream_id"]
    await self.ctx.send.text("你好！", stream_id)
    return True, "已回复"
```

如果你是在写新插件，推荐直接改成：

```python
from maibot_sdk import Tool
from maibot_sdk.types import ToolParameterInfo, ToolParamType

@Tool(
    "greet",
    brief_description="向用户打招呼",
    detailed_description="当对话需要寒暄、欢迎或礼貌回应时使用。",
    parameters=[
        ToolParameterInfo(
            name="stream_id",
            param_type=ToolParamType.STRING,
            description="当前聊天流 ID",
            required=True,
        ),
    ],
)
async def handle_greet(self, stream_id: str, **kwargs):
    del kwargs
    await self.ctx.send.text("你好！", stream_id)
    return {"success": True, "message": "已回复"}
```

**参数列表**：

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `name` | `str` | (必填) | 组件名称，全局唯一 |
| `description` | `str` | `""` | 组件描述 |
| `activation_type` | `ActivationType` | `ALWAYS` | 激活方式 |
| `activation_keywords` | `list[str]` | `[]` | 关键词列表（`KEYWORD` 模式下生效） |
| `activation_probability` | `float` | `1.0` | 随机触发概率（`RANDOM` 模式下生效） |
| `chat_mode` | `ChatMode` | `NORMAL` | 生效的聊天模式 |
| `action_parameters` | `dict` | `{}` | Action 自定义参数 |
| `action_require` | `list[str]` | `[]` | 前置需求（如 `["send"]`） |
| `associated_types` | `list[str]` | `[]` | 关联的消息类型 |
| `parallel_action` | `bool` | `False` | 是否允许并行执行 |
| `action_prompt` | `str` | `""` | LLM 规划时使用的 prompt 提示 |

**ActivationType 枚举**：

| 值 | 含义 |
|----|------|
| `ALWAYS` | 始终参与调度 |
| `KEYWORD` | 消息包含关键词时触发 |
| `RANDOM` | 按概率随机触发 |
| `NEVER` | 禁用（不参与调度） |

**返回值**：`(success: bool, reason: str)`

- `success` -- 动作是否执行成功
- `reason` -- 结果描述

### Command

Command 是命令处理器，通过正则表达式匹配用户输入。

```python
from maibot_sdk import Command

@Command("set_mode", description="设置模式", pattern=r"^/mode\s+(\w+)", aliases=["/m"])
async def handle_mode(self, **kwargs):
    # kwargs 中包含 match 对象和原始消息
    await self.ctx.send.text("模式已切换", kwargs["stream_id"])
    return True, "done", 2
```

**参数列表**：

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `name` | `str` | (必填) | 组件名称 |
| `description` | `str` | `""` | 描述 |
| `pattern` | `str` | `""` | 正则匹配模式 |
| `aliases` | `list[str]` | `[]` | 命令别名 |

**返回值**：`(success: bool, response: str, priority: int)`

- `priority` -- 回复优先级（数值越大越优先）

### Tool

Tool 供 LLM Agent 在规划阶段调用。参数定义会被序列化为 JSON Schema 传递给 LLM。

每个 Tool 可声明 `platforms="telegram"` 或 `platforms=["qq", "telegram"]`，省略或传入 `None`、`[]` 表示不限平台。`chat_scope` 接受 `"all"`、`"group"`、`"private"`，默认 `"all"`。`allowed_session` 接受会话标识列表，省略或传入空列表表示不限会话。

三个条件共同过滤工具展示、搜索和执行。SDK 2.23.0 起将它们序列化为组件声明的顶层字段，模型参数由 `parameters` 单独定义。插件清单应要求 `maibot-plugin-sdk>=2.23.0`，并先将 MaiBot 更新到支持顶层作用域字段的版本；旧版 MaiBot 从 `metadata` 读取平台限制。

```python
@Tool("telegram_react", platforms="telegram", chat_scope="group")
async def telegram_react(self, **kwargs):
    ...

@Tool("shared_tool", platforms=["qq", "telegram"])
async def shared_tool(self, **kwargs):
    ...
```

```python
from maibot_sdk import Tool
from maibot_sdk.types import ToolParameterInfo, ToolParamType

@Tool(
    "web_search",
    description="查询互联网信息并返回结果摘要",
    parameters=[
        ToolParameterInfo(
            name="query",
            param_type=ToolParamType.STRING,
            description="搜索关键词",
            required=True,
        ),
        ToolParameterInfo(
            name="limit",
            param_type=ToolParamType.INTEGER,
            description="返回结果数",
            required=False,
            default=5,
        ),
    ],
)
async def handle_search(self, query: str, limit: int = 5, **kwargs):
    # 执行搜索逻辑
    results = await do_search(query, limit)
    return results
```

描述字段约定：
- `description`：关于工具的描述，包括使用方法，使用情景，注意事项

**ToolParamType 枚举**：

| 值 | 含义 |
|----|------|
| `STRING` | 字符串 |
| `INTEGER` | 整数 |
| `FLOAT` | 浮点数 |
| `BOOLEAN` | 布尔值 |
| `ARRAY` | 数组 |
| `OBJECT` | 对象 |

也支持 dict 方式声明参数（兼容旧式写法）：

```python
@Tool("search", parameters={"query": {"type": "string", "description": "关键词"}})
async def handle_search(self, query: str, **kwargs):
    ...
```

**返回值与结束 Planner**：

Tool 可以返回字符串、字典或其他可序列化值。推荐返回字典，并使用 `success` 表示执行是否成功、使用 `content` 或 `message` 提供给 LLM 阅读的结果。

当某次工具调用已经完成全部工作、不需要 Planner 根据工具结果继续规划时，可以在成功结果中返回 `stop_after_execution: True`：

```python
@Tool("complete_task", description="完成任务并记录最终结果")
async def handle_complete_task(self, **kwargs):
    await save_final_result()
    return {
        "success": True,
        "message": "任务已完成",
        "stop_after_execution": True,
    }
```

- `stop_after_execution` 必须是布尔值；其他类型会被 Host 视为插件返回协议错误。
- 只有工具执行成功且该字段为 `True` 时才会结束 Planner；失败结果中的结束请求会被忽略，以便 Planner 处理错误或重试。
- 如果模型在同一轮请求了多个普通工具，Host 会先完成当前工具批次，再结束 Planner 并等待新消息。
- `wait` 等已有暂停工具仍保留原本的优先暂停语义。
- 该字段不停止 MaiBot、插件或聊天流，只结束当前 Planner 处理批次。旧版 Host 不识别该字段时会继续规划，因此插件不应依赖旧版 Host 提供此行为。

### EventHandler

EventHandler 监听消息链中的事件。可以选择阻塞消息链（拦截模式）或异步触发。

```python
from maibot_sdk import EventHandler
from maibot_sdk.types import EventType

# 异步监听（不影响消息链）
@EventHandler("logger", event_type=EventType.ON_MESSAGE)
async def log_message(self, **kwargs):
    print(f"收到消息: {kwargs.get('plain_text', '')}")

# 拦截模式（阻塞消息链，可修改/过滤消息）
@EventHandler(
    "spam_filter",
    event_type=EventType.ON_MESSAGE_PRE_PROCESS,
    intercept_message=True,
    weight=100,
)
async def filter_spam(self, **kwargs):
    text = kwargs.get("plain_text", "")
    if "spam" in text:
        return {"blocked": True}
    return None
```

**EventHandler 返回值**：

返回 `None` 表示不干预。返回 `dict` 时，支持以下字段：

| 字段 | 类型 | 说明 |
|------|------|------|
| `blocked` | `bool` | `True` 则阻止消息继续传播（等价于 `continue_processing=False`） |
| `continue_processing` | `bool` | 是否允许消息继续传播，默认 `True` |
| `modified_message` | `Any` | 替换后续处理中使用的消息内容（可选） |
| `custom_result` | `Any` | 自定义返回数据（可选） |

> 推荐使用 `{"blocked": True}` 来拦截消息，语义更清晰。

**参数列表**：

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `name` | `str` | (必填) | 组件名称 |
| `description` | `str` | `""` | 描述 |
| `event_type` | `EventType` | `ON_MESSAGE` | 监听的事件类型 |
| `intercept_message` | `bool` | `False` | `True` = 阻塞消息链；`False` = 异步触发 |
| `weight` | `int` | `0` | 优先级（越高越先执行） |

**EventType 枚举**：

| 值 | 说明 |
|----|------|
| `ON_START` | 系统启动 |
| `ON_STOP` | 系统关闭 |
| `ON_MESSAGE_PRE_PROCESS` | 消息预处理（在 Tool/Command 之前） |
| `ON_MESSAGE` | 收到消息 |
| `ON_PLAN` | 规划阶段 |
| `POST_LLM` | LLM 响应后 |
| `AFTER_LLM` | LLM 后处理完成 |
| `POST_SEND_PRE_PROCESS` | 发送前预处理 |
| `POST_SEND` | 消息发送后 |
| `AFTER_SEND` | 发送后处理完成 |

### HookHandler

`HookHandler` 用于订阅主程序真实执行路径上的命名 Hook 点。主程序在任意位置调用
`await manager.invoke_hook("hook.name", **kwargs)` 时，所有订阅该 Hook 的插件处理器都会被 Host 调度执行。

当前 Host 会在插件注册阶段校验 Hook 声明：

1. Hook 名称必须已经注册到运行时中心表。
2. `mode` 必须符合该 Hook 的能力约束。
3. `error_policy=ABORT` 只有在该 Hook 允许 `abort` 时才能声明。

声明不合法时，插件会直接注册失败，不会再出现“插件加载成功但 Hook 没生效”的半成功状态。

```python
from maibot_sdk import HookHandler, HookResult
from maibot_sdk.types import ErrorPolicy, HookMode, HookOrder

@HookHandler(
    "chat.receive.before_process",
    name="keyword_guard",
    mode=HookMode.BLOCKING,
    order=HookOrder.EARLY,
    timeout_ms=5000,
    error_policy=ErrorPolicy.SKIP,
)
async def guard_inbound_message(self, message=None, **kwargs) -> HookResult:
    if not isinstance(message, dict):
        return {"action": "abort", "custom_result": {"reason": "入站消息结构不合法。"}}
    return {"action": "continue"}

@HookHandler(
    "send_service.after_send",
    name="analytics_observer",
    mode=HookMode.OBSERVE,
    order=HookOrder.LATE,
)
async def collect_send_metrics(self, message=None, sent=False, **kwargs):
    await self.ctx.db.save(
        "hook_log",
        {"message_id": message.get("message_id", ""), "sent": bool(sent)},
    )
```

**参数列表**：

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `hook` | `str` | (必填) | 订阅的命名 Hook 名称 |
| `name` | `str` | `方法名` | 组件名称；留空时默认使用被装饰方法名 |
| `description` | `str` | `""` | 描述 |
| `mode` | `HookMode` | `BLOCKING` | `BLOCKING` 为串行控制点，`OBSERVE` 为并发观察者 |
| `order` | `HookOrder` | `NORMAL` | 同一模式内的顺序槽位：`EARLY` / `NORMAL` / `LATE` |
| `timeout_ms` | `int` | `0` | 超时毫秒数，`0` 表示使用当前 Hook 的默认值 |
| `error_policy` | `ErrorPolicy` | `SKIP` | 异常处理策略 |

**当前内置 Hook 清单**：

| Hook 名称 | 说明 | 允许 `abort` | 允许改参 |
|----|------|----|----|
| `chat.receive.before_process` | 入站消息执行 `SessionMessage.process()` 前 | 是 | 是 |
| `chat.receive.after_process` | 入站消息轻量预处理完成后 | 是 | 是 |
| `chat.command.before_execute` | 命令匹配成功、正式执行前 | 是 | 是 |
| `chat.command.after_execute` | 命令执行结束后 | 否 | 是 |
| `emoji.receive.before_cache` | 新收到的聊天表情写入缓存前 | 是 | 否 |
| `emoji.maintenance.before_register` | 定时维护尝试自动注册候选表情前 | 是 | 否 |
| `emoji.maisaka.before_select` | Maisaka 选择表情前 | 是 | 是 |
| `emoji.maisaka.after_select` | Maisaka 选出表情后 | 是 | 是 |
| `emoji.register.after_build_description` | 表情包描述生成完成后 | 是 | 是 |
| `jargon.extract.before_persist` | 黑话条目写库前 | 是 | 是 |
| `jargon.inference.before_finalize` | 黑话推断结果写回前 | 是 | 是 |
| `expression.select.before_select` | 表达方式选择前 | 是 | 是 |
| `expression.select.after_selection` | 表达方式选择完成后 | 是 | 是 |
| `expression.learn.after_extract` | 表达方式学习解析候选后 | 是 | 是 |
| `expression.learn.before_upsert` | 表达方式写库前 | 是 | 是 |
| `send_service.after_build_message` | 出站 `SessionMessage` 构建完成后 | 是 | 是 |
| `send_service.before_send` | 调用 Platform IO 发送前 | 是 | 是 |
| `send_service.after_send` | 发送流程完成后 | 否 | 否 |
| `maisaka.planner.before_request` | Maisaka 规划器请求模型前 | 否 | 是 |
| `maisaka.planner.after_response` | Maisaka 收到模型响应后 | 否 | 是 |
| `maisaka.replyer.before_request` | Maisaka replyer 构建模型请求参数前 | 是 | 是 |
| `maisaka.replyer.before_model_request` | Maisaka replyer 构造完最终 Context Items 后、请求模型前 | 是 | 是 |
| `maisaka.replyer.after_response` | Maisaka replyer 收到模型响应后 | 是 | 是 |
| `maisaka.reply.before_post_process` | Maisaka 最终可见回复执行文本后处理前 | 是 | 是 |
| `maisaka.reply.after_split` | 最终文本回复断句后、限制段数与合并前 | 否 | 是 |

`maisaka.reply.before_post_process` 提供 `response`、`session_id`、`reply_message_id`、`reply_tool_args`、`skip_post_process`、`enable_splitter` 和 `enable_chinese_typo`。阻塞处理器可通过 `modified_kwargs` 按单次回复改写正文、完全跳过文本后处理，或分别关闭拆分与内置错别字插件；策略字段必须保持布尔类型。该 Hook 不影响富回复附件组装。

`maisaka.reply.after_split` 在启用回复文本后处理时执行。关闭断句时，正文作为单段传入。通过 `skip_post_process` 跳过后处理时不会触发。SDK 提供 `MAISAKA_REPLY_AFTER_SPLIT`、`ReplyAfterSplitPayload` 和 `ReplyPostProcessSegment`。

- `segments` 是非空的有序列表。每段包含 `text`、尾随分隔符 `separator`、`quote_previous` 和 `is_correction`。正文必须有内容，后两个字段必须为布尔值。
- `session_id` 是实际聊天流的会话 ID。`enable_chinese_typo` 由上一个 Hook 决定，供错字插件检查。
- 阻塞处理器应返回完整的 `modified_kwargs`。把新增纠正段的 `is_correction` 设为 `true` 可在合并时保留消息边界，`quote_previous` 控制是否引用前一条。主程序仍会应用最大回复段数限制。

```python
from maibot_sdk import HookHandler, HookResult, MAISAKA_REPLY_AFTER_SPLIT, ReplyPostProcessSegment

@HookHandler(MAISAKA_REPLY_AFTER_SPLIT)
async def transform_reply(self, segments: list[ReplyPostProcessSegment], **kwargs) -> HookResult:
    first = {**segments[0], "text": segments[0]["text"].strip()}
    return {"modified_kwargs": {**kwargs, "segments": [first, *segments[1:]]}}
```

**表情包接入点**

- `emoji.receive.before_cache` 提供 `emoji_hash`（SHA-256）、`binary_data_base64` 和 `session_id`。聊天表情未命中缓存且符合大小限制时触发，包含展开合并转发时处理的表情。阻塞处理器返回 `action="abort"` 可跳过该表情的写盘、建档和内置识别，消息仍继续处理。此时聊天文本使用通用的表情占位。
- `emoji.maintenance.before_register` 提供 `file_name` 和 `file_size`（字节）。开启自动注册且候选通过扫描筛选时触发。返回 `action="abort"` 会跳过当前候选并继续扫描，文件会留待后续轮次。插件主动调用 `ctx.emoji.register_emoji()` 和 WebUI 上传走各自的入口。
- `emoji.register.after_build_description` 提供 `emoji`、`description` 和 `image_format`。聊天识别与文件注册共用这一接入点。它可以修改视觉模型生成的描述，或中止描述处理，已经写入的聊天表情缓存仍会保留。

**Host 执行顺序**：

图片自动注释可复用 `chat.receive.before_process`，无须专门新增角色识别钩子。消息字典 `raw_message` 中图片/表情可包含 `binary_data_base64`；转发节点在 `data[].content` 中递归携带组件。插件可返回 `modified_kwargs={"message": updated_message}`，在对应媒体后添加 `{"type":"text","data":"提示正文"}`。应限制总推理耗时、将同步推理移至线程/独立进程，并在失败时继续原消息；不得把模型得分当作校准概率。是否收集素材由插件明确功能决定，自动注释不必写入训练库。

1. `BLOCKING` 先于 `OBSERVE`
2. `EARLY` 先于 `NORMAL` 先于 `LATE`
3. 内置插件先于第三方插件
4. 同槽位内按 `plugin_id` 和处理器名称稳定排序

**HookHandler 返回值**：

| 字段 | 含义 |
|------|------|
| `action="continue"` | 继续执行后续 blocking 处理器 |
| `action="abort"` | 在允许中止的 Hook 中取消所属操作，并停止后续处理器 |
| `modified_kwargs` | 仅 `BLOCKING` 处理器可返回，完整替换后续处理器看到的参数；修改时保留原参数 |
| `custom_result` | 附加结果；主动中止时用 `{"reason": "原因"}` 提供统一中止原因 |

#### 主动中止并提供原因

插件统一返回 `action="abort"` 和 `custom_result.reason`。`HookResult` 是这一字典协议的可选类型提示，
运行时仍返回普通字典；无须导入主程序代码或抛异常。

```python
from maibot_sdk import HookHandler, HookResult
from maibot_sdk.types import HookMode

@HookHandler("maisaka.replyer.before_request", mode=HookMode.BLOCKING)
async def guard_reply(self, request_type="", reply_message_id="", **kwargs) -> HookResult:
    if request_type == "maisaka.replyer" and not reply_message_id:
        return {
            "action": "abort",
            "custom_result": {"reason": "没有明确的回复目标，请选择具体消息后再回复。"},
        }
    return {"action": "continue"}
```

`reason` 为可选字符串。建议说明具体拦截条件，必要时补充可执行的调整建议。
正常拦截不需要将 `error_policy` 设为 `ABORT`；该参数只处理插件执行异常。
`OBSERVE` 处理器不能拦截。Host 在第一个有效中止后结束 Hook 调度，中止优先于正文改写和 `retry`。

每个检查点的中止范围由 Host 明确处理：

- `maisaka.replyer.before_request` / `before_model_request`：取消本次生成，不调用模型，也不因中止重试或惩罚模型。
- `maisaka.replyer.after_response` / `maisaka.reply.before_post_process`：取消本次回复，不继续重生成、后处理或发送。
- `send_service.after_build_message` / `before_send`：取消当前消息的发送；分段回复中已经送达的消息保留回执，后续段停止。
- `emoji.maisaka.before_select` / `after_select`：取消本次表情发送。
- `expression.select.before_select` / `after_selection`：仅跳过表达选择，回复仍可继续，原因保留在选择结果和生成指标中。
- 接收消息、命令、黑话和表情注册：只停止对应操作，来源和原因进入日志；表达学习还会记录到学习状态。

reply 与 send_emoji 向 Planner 返回统一的 `plugin_aborted` 结果，携带
`reason` 和 `hook_abort: {hook_name, handler_name, reason}`。reply 另外区分：

- `model_empty_response`：模型未生成正文。
- `plugin_empty_response`：模型有正文，但经 Hook 修改后为空。

需要取消回复时直接返回 `abort`，不要用清空 `response` 表达取消意图。
需要按要求重写正文时使用 `retry=True`、`retry_reason`；后者是 Replyer 重生成约束，不是中止原因。
旧表情 Hook 的 `abort_message` 由 Host 统一转换为中止原因，新插件使用 `custom_result.reason`，
同时提供非空新原因时优先使用新字段。插件自定义的私有抑制原因字段不会被自动消费。

该中止只作用于本次操作，Planner 会收到调整调用或停止的提示，不会自动建立跨调用的消息封禁。
可用 Hook 与 `allow_abort` 以正在运行的 Host 的 `/plugins/runtime/hooks` 为准；升级 SDK 本身不会开启旧 Host 的中止能力。

**ErrorPolicy 错误策略**：

| 值 | 含义 |
|----|------|
| `ABORT` | 异常时终止当前 Hook 调用 |
| `SKIP` | 记录日志，跳过此步骤继续 |
| `LOG` | 当前实现中与 `SKIP` 一致，保留为更明确的语义声明 |

运行时当前会把这份 Hook 清单公开给 WebUI 后端路由 `/plugins/runtime/hooks`，便于面板或调试工具直接读取动态中心表。

### MessageGateway

`@MessageGateway` 用于声明插件承担“消息网关”角色。主程序会根据它的 `route_type`、静态声明和运行时状态，把它纳入 Platform IO 的入站/出站路由。

```python
from typing import Any

from maibot_sdk import CONFIG_RELOAD_SCOPE_SELF, MaiBotPlugin, MessageGateway

class NapCatGatewayPlugin(MaiBotPlugin):
    async def on_load(self) -> None:
        await self.ctx.gateway.update_state(
            gateway_name="napcat_gateway",
            ready=True,
            platform="qq",
            account_id="10001",
            scope="primary",
            metadata={"protocol": "napcat"},
        )

    async def on_unload(self) -> None:
        await self.ctx.gateway.update_state(gateway_name="napcat_gateway", ready=False)

    async def on_config_update(self, scope: str, config_data: dict[str, object], version: str) -> None:
        if scope == CONFIG_RELOAD_SCOPE_SELF:
            self.ctx.logger.info("配置已更新: %s", version)
        del config_data

    @MessageGateway(
        route_type="duplex",
        name="napcat_gateway",
        platform="qq",
        protocol="napcat",
        account_id="10001",
        scope="primary",
    )
    async def send_to_platform(
        self,
        message: dict[str, Any],
        route: dict[str, Any] | None = None,
        metadata: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        del route
        del metadata
        del kwargs
        return {"success": True, "external_message_id": "platform-msg-1"}
```

**参数列表**：

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `route_type` | `str` | (必填) | 路由类型，支持 `send`、`receive`、`duplex` |
| `name` | `str` | `""` | 组件名；留空时默认使用方法名 |
| `description` | `str` | `""` | 组件描述 |
| `platform` | `str` | `""` | 可选的平台名称 |
| `protocol` | `str` | `""` | 可选的协议或接入方言名称 |
| `account_id` | `str` | `""` | 可选的账号 ID / `self_id` |
| `scope` | `str` | `""` | 可选的路由作用域 |
| `**metadata` | `dict[str, Any]` | `{}` | 额外元数据 |

说明：

- `route_type="send"` 的网关只参与出站路由。
- `route_type="receive"` 的网关只参与入站注入。
- `route_type="duplex"` 的网关同时承担入站和出站职责。
- 仅声明 `@MessageGateway` 还不够；插件还需要在链路可用时调用 `ctx.gateway.update_state(..., ready=True)`，主程序才会把它纳入实际路由。

### HomeCard

`@HomeCard` 用于给 WebUI 首页声明插件扩展卡片。卡片随插件加载注册，插件禁用、卸载或重载后会自动从首页候选卡片中移除。

```python
from maibot_sdk import HomeCard, MaiBotPlugin

class StatusCardPlugin(MaiBotPlugin):
    async def on_load(self) -> None:
        return None

    async def on_unload(self) -> None:
        return None

    async def on_config_update(self, scope: str, config_data: dict[str, object], version: str) -> None:
        del scope
        del config_data
        del version

    @HomeCard(
        "status",
        title="插件状态",
        description="显示插件当前摘要",
        content=[
            {"type": "markdown", "content": "**运行中**，最近一次同步成功。"},
            {"type": "stat", "label": "今日任务", "value": "12", "detail": "失败 0 次"},
            {"type": "actions", "actions": [{"label": "打开配置", "url": "/plugin-config?plugin=demo.status"}]},
        ],
        link_url="/plugin-config?plugin=demo.status",
        link_label="插件配置",
        width="medium",
        order=100,
    )
    async def home_card_marker(self) -> None:
        return None
```

**参数列表**：

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `name` | `str` | (必填) | 卡片组件名称，同一插件内唯一 |
| `title` | `str` | (必填) | 首页显示标题 |
| `content` | `str \| dict \| list[dict]` | `""` | 卡片内容。字符串按 Markdown 渲染；列表按内容块渲染 |
| `description` | `str` | `""` | 卡片描述 |
| `link_url` | `str` | `""` | 可选跳转链接，支持 WebUI 内部路径、`http(s)`、`mailto` |
| `link_label` | `str` | `""` | 跳转按钮文案 |
| `icon` | `str` | `""` | 可选图标名，供 WebUI 展示扩展 |
| `width` | `str` | `"medium"` | 卡片宽度：`small` = 2/10、`medium` = 3/10、`large` = 5/10、`wide` = 7/10、`full` = 10/10 |
| `order` | `int` | `1000` | 默认排序值，越小越靠前 |
| `**metadata` | `dict[str, Any]` | `{}` | 附加元数据 |

内容块当前建议使用：

- `{"type": "markdown", "content": "..."}`
- `{"type": "text", "content": "..."}`
- `{"type": "stat", "label": "...", "value": "...", "detail": "..."}`
- `{"type": "key_value", "entries": {"键": "值"}}`
- `{"type": "list", "items": ["..."]}`
- `{"type": "actions", "actions": [{"label": "...", "url": "/path"}]}`

安全说明：

- WebUI 不执行插件提供的 HTML、JavaScript 或内联事件；Markdown 中的 HTML 会按普通文本处理。
- 链接会被 Host 和 WebUI 双重校验，仅允许内部路径、`http(s)` 和 `mailto`。
- 首页卡片只能由插件或 WebUI 内置功能提供；用户本地 WebUI 只保存隐藏、恢复和拖拽排序等显示偏好。

### LLMProvider

`@LLMProvider` 用于声明插件提供新的 LLM Provider `client_type`。主程序会把该 `client_type` 注册到 LLM 客户端注册表中，因此现有 `LLMService` / 模型任务配置不需要改调用方式；只要模型配置里的 `api_providers[].client_type` 指向插件声明的值，就会通过插件 Provider 发起请求。

LLM Provider 必须同时满足两处声明：

1. `_manifest.json` 顶层 `llm_providers` 中静态声明 `client_type`。
2. 插件代码中使用 `@LLMProvider("同一个 client_type")` 修饰处理方法。

Runner 会校验 manifest 与装饰器收集结果完全一致。任意一边漏写、拼写不一致或同一插件内重复声明，插件都会拒绝加载。不同插件声明同一个 `client_type` 时，冲突双方都会被阻止加载。

Manifest 示例：

```json
{
  "llm_providers": [
    {
      "client_type": "example.provider",
      "name": "Example Provider",
      "description": "示例 LLM Provider",
      "version": "1.0.0"
    }
  ]
}
```

`llm_providers` 支持字段：

| 字段 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `client_type` | `str` | (必填) | Provider 客户端类型，必须与模型配置 `api_providers[].client_type` 一致 |
| `name` | `str` | `""` | Provider 展示名称 |
| `description` | `str` | `""` | Provider 描述 |
| `version` | `str` | `"1.0.0"` | Provider 实现版本 |

不要在 manifest 的 `llm_providers` 中写 `handler_name` 或 `metadata`；处理函数由 `@LLMProvider` 装饰器自动收集。

最小代码示例：

```python
from typing import Any

from maibot_sdk import LLMProvider, MaiBotPlugin

class ExampleLLMPlugin(MaiBotPlugin):
    async def on_load(self) -> None:
        return None

    async def on_unload(self) -> None:
        return None

    async def on_config_update(self, scope: str, config_data: dict[str, object], version: str) -> None:
        del scope
        del config_data
        del version

    @LLMProvider("example.provider", name="Example Provider", description="示例 LLM Provider")
    async def handle_llm_provider(self, operation: str, request: dict[str, Any]) -> dict[str, Any]:
        if operation == "response":
            return {"content": "你好，我来自插件 Provider"}
        if operation == "embedding":
            return {"embedding": [0.0, 0.1, 0.2]}
        if operation == "audio_transcription":
            return {"content": "音频转写结果"}
        raise ValueError(f"不支持的 LLM Provider 操作类型: {operation}")

def create_plugin() -> ExampleLLMPlugin:
    return ExampleLLMPlugin()
```

处理方法固定接收两个关键字参数：

| 参数 | 类型 | 说明 |
|------|------|------|
| `operation` | `str` | 请求类型：`response`、`embedding`、`audio_transcription` |
| `request` | `dict[str, Any]` | Host 序列化后的请求内容，包含 `model_info`、`extra_params` 和 `api_provider` |

不同 `operation` 的主要请求字段：

| operation | 主要字段 |
|-----------|----------|
| `response` | `message_list`、`tool_options`、`max_tokens`、`temperature`、`response_format`、`extra_params`、`model_info`、`api_provider` |
| `embedding` | `embedding_input`、`extra_params`、`model_info`、`api_provider` |
| `audio_transcription` | `audio_base64`、`max_tokens`、`extra_params`、`model_info`、`api_provider` |

返回值必须是可序列化字典。Host 会识别以下字段并恢复为统一响应：

| 字段 | 说明 |
|------|------|
| `content` / `response` | 文本响应或音频转写文本 |
| `reasoning_content` / `reasoning` | 推理内容 |
| `embedding` | 嵌入向量，`list[float]` |
| `tool_calls` | 工具调用快照 |
| `usage` | token 使用量字典 |
| `raw_data` | 原始响应数据 |

如果 Provider 逻辑较多，可以继承 `LLMProviderBase`，把分发逻辑交给 `dispatch()`：

```python
from typing import Any

from maibot_sdk import LLMProvider, LLMProviderBase, MaiBotPlugin

class ExampleProvider(LLMProviderBase):
    async def get_response(self, request: dict[str, Any]) -> dict[str, Any]:
        del request
        return {"content": "来自 Provider 类的响应"}

class ExampleLLMPlugin(MaiBotPlugin):
    def __init__(self) -> None:
        super().__init__()
        self.provider = ExampleProvider()

    @LLMProvider("example.provider")
    async def handle_llm_provider(self, operation: str, request: dict[str, Any]) -> dict[str, Any]:
        return await self.provider.dispatch(operation, request)
```

说明：

- `LLMProviderBase` 只是推荐基类，不参与注册；真正的注册入口始终是 `@LLMProvider`。
- 插件 Provider 暂不支持 Host 侧自定义流式处理器或响应解析器。
- Provider 插件卸载、禁用或热重载失败时，Host 会注销该插件拥有的 `client_type`，新请求会按主程序模型回退策略尝试下一个可用模型。

---

## 能力代理

所有能力通过 `self.ctx` 访问。底层统一转发为 RPC 请求，插件无需关心 IPC 细节。

当前 `PluginContext` 暴露能力代理：`api`、`webui`、`gateway`、`send`、`db`、`llm`、`config`、`emoji`、`message`、`frequency`、`component`、`chat`、`internal_chat`、`desktop_pet`、`person`、`personality`、`render`、`knowledge`、`tool`、`statistics`、`maisaka`、`market`、`web`，以及一个标准 `logging.Logger` 形式的 `logger` 属性。

控制主程序内置桌宠的接口、清单权限和示例见[桌宠能力](desktop-pet.md)。

### API -- 插件 API

```python
api = self.ctx.api
```

| 方法 | 说明 |
|------|------|
| `await api.call(api_name, version="", **kwargs)` | 调用其他插件公开的 API |
| `await api.get(api_name, version="")` | 获取单个可见 API 的元信息 |
| `await api.list(plugin_id="")` | 列出当前插件可见的 API |
| `await api.replace_dynamic_apis(apis, offline_reason="动态 API 已下线")` | 用新的动态 API 集合替换当前插件已暴露的动态 API |

示例：

```python
# 调用其他插件公开的 API
result = await self.ctx.api.call("plugin_a.sum_numbers", a=1, b=2)

# 查询可见 API
apis = await self.ctx.api.list()
info = await self.ctx.api.get("plugin_a.sum_numbers", version="1")

# 动态 API 同步
self.register_dynamic_api(
    "mcp_search",
    handler=self.handle_mcp_search,
    description="MCP 搜索接口",
    version="1",
    public=True,
)
await self.sync_dynamic_apis(offline_reason="MCP 服务已关闭")
```

说明：

- `api_name` 支持完整名 `plugin_id.api_name`，也支持唯一短名。
- `replace_dynamic_apis()` 适合 MCP 服务器、外部能力市场等“API 集合会动态变化”的场景。
- 动态 API 下线后，Host 会把它们标记为 offline，并对后续调用返回 `offline_reason`。

### Gateway -- 消息网关

```python
gateway = self.ctx.gateway
```

| 方法 | 说明 |
|------|------|
| `await gateway.route_message(gateway_name, message, route_metadata=None, external_message_id="", dedupe_key="")` | 通过指定消息网关把外部平台消息注入 Host |
| `await gateway.update_state(gateway_name, ready, platform="", account_id="", scope="", metadata=None)` | 向 Host 上报消息网关运行时状态 |
| `await gateway.receive_external_message(message, gateway_name=..., ...)` | `route_message()` 的兼容别名 |
| `await gateway.update_runtime_state(gateway_name=..., connected=..., ...)` | `update_state()` 的兼容别名 |

消息网关插件通常会在链路连接成功后上报 `ready=True`，并在收到平台消息时注入 Host：

```python
await self.ctx.gateway.update_state(
    gateway_name="napcat_gateway",
    ready=True,
    platform="qq",
    account_id="10001",
    scope="primary",
    metadata={"protocol": "napcat"},
)

accepted = await self.ctx.gateway.route_message(
    gateway_name="napcat_gateway",
    message={
        "message_id": "msg-1",
        "platform": "qq",
        "message_info": {
            "user_info": {
                "user_id": "u1",
                "user_nickname": "tester",
            },
            "group_info": {
                "group_id": "g1",
                "group_name": "group",
            },
            "additional_config": {},
        },
        "raw_message": [],
    },
    route_metadata={"self_id": "10001", "connection_id": "primary"},
    external_message_id="external-1",
    dedupe_key="dedupe-1",
)
```

说明：

- `message` 需要遵守 Host 当前的 `MessageDict` 结构，至少保证 `message_id`、`platform`、`message_info.user_info.user_id`、`message_info.user_info.user_nickname` 和 `raw_message` 存在。
- 只有已经声明 `@MessageGateway(route_type="receive" | "duplex")` 且运行时处于 `ready=True` 的网关，Host 才会接受入站注入。
- `route_metadata` 常见字段包括 `self_id`、`connection_id`，Host 会把其中的账号/作用域信息补充到 Platform IO 路由键中。

### Send -- 消息发送

```python
send = self.ctx.send
```

| 方法 | 参数 | 说明 |
|------|------|------|
| `await send.text(text, stream_id)` | `text: str`, `stream_id: str` | 发送文本消息 |
| `await send.image(image_data, stream_id)` | `image_data: str (base64)` | 发送图片 |
| `await send.emoji(emoji_data, stream_id)` | `emoji_data: str (base64)` | 发送表情 |
| `await send.command(command, stream_id)` | `command: str`, `stream_id: str` | 发送指令消息 |
| `await send.forward(messages, stream_id)` | `messages: list[dict]` | 发送转发消息 |
| `await send.hybrid(segments, stream_id)` | `segments: list[dict]` | 发送图文混合消息 |
| `await send.custom(custom_type, data, stream_id)` | `custom_type: str`, `data: Any` | 发送自定义类型消息 |

默认情况下，所有发送方法继续返回 `bool`。需要取得平台确认的最终消息 ID 时，显式传入
`return_details=True`，返回值为 `{"sent": bool, "message_id": str | None}`。平台未提供最终 ID
时 `message_id` 为 `None`，不会回退为 Host 发送前生成的临时 ID。

`send.custom()` 会同时携带 `custom_type/data` 和 `message_type/content` 两套字段名，用于兼容不同版本的 Host 实现。插件侧只需要继续传 `custom_type` 与 `data`。

示例：

```python
# 发送文本
await self.ctx.send.text("你好", stream_id)

# 请求详细结果
result = await self.ctx.send.text("你好", stream_id, return_details=True)
if result["sent"]:
    self.ctx.logger.info("平台消息 ID: %s", result["message_id"])

# 发送图片（base64）
import base64
with open("image.png", "rb") as f:
    data = base64.b64encode(f.read()).decode()
await self.ctx.send.image(data, stream_id)

# 图文混合
await self.ctx.send.hybrid([
    {"type": "text", "content": "看看这张图："},
    {"type": "image", "content": image_base64},
], stream_id)
```

### Database -- 数据库

```python
db = self.ctx.db
```

| 方法 | 说明 |
|------|------|
| `await db.query(model_name, query_type="get", data=None, filters=None, order_by=None, limit=None, single_result=False)` | 通用数据库操作 |
| `await db.save(model_name, data, key_field="id", key_value=None)` | 插入或按字段更新 |
| `await db.get(model_name, filters=None, limit=None, order_by=None, single_result=False)` | 按条件获取记录 |
| `await db.delete(model_name, filters)` | 删除数据 |
| `await db.count(model_name, filters)` | 计数 |

`db.count()` 的返回值始终是 `int`。即使 Host 侧 RPC 返回的是带 `count` 字段的对象，SDK 也会自动解包。

注意：这里的 `model_name` 必须是 Host 侧 `src.common.database.database_model` 中存在的模型类名，例如 `"ChatHistory"`、`"Messages"`。旧版 `table` 参数名和 `db.get(key_field, key_value)` 形式已经废弃。

能力返回值兼容说明：对于 `config.get()`、`chat.*`、`message.*`、`person.*`、`frequency.get_*()`、`tool.get_definitions()` 这类本来就应返回单个值或列表的接口，SDK 会自动把 Host 侧 `{"success": true, "value": ...}`、`{"success": true, "streams": ...}` 这类 RPC 包装结果还原成插件更直观的返回值。插件代码通常不需要再手动读取 `value`、`messages`、`streams` 等字段。

示例：

```python
# 查询
results = await self.ctx.db.query(
    model_name="ChatHistory",
    query_type="get",
    filters={"session_id": "session-123"},
    order_by=["-start_timestamp"],
    limit=10,
)

# 获取单条记录
record = await self.ctx.db.get(
    model_name="Messages",
    filters={"message_id": "m-1"},
    single_result=True,
)

# 更新
updated = await self.ctx.db.query(
    model_name="ChatHistory",
    query_type="update",
    data={"summary": "updated"},
    filters={"session_id": "session-123"},
)

# 删除
await self.ctx.db.delete(
    model_name="ChatHistory",
    filters={"session_id": "session-123"},
)

# 计数
count = await self.ctx.db.count("ChatHistory", {"session_id": "session-123"})
```

### LLM -- 大语言模型

```python
llm = self.ctx.llm
```

| 方法 | 说明 |
|------|------|
| `await llm.generate(prompt, model="", temperature=None, max_tokens=None, *, task_name=None, model_name="")` | 文本生成 |
| `await llm.generate_with_tools(prompt, tools, ...)` | 带工具调用的生成 |
| `await llm.embed(text=..., texts=...)` | 生成文本嵌入向量 |
| `await llm.transcribe_audio(audio=..., audio_base64=...)` | 调用 Host 当前 `voice` 任务进行 ASR 语音识别 |
| `await llm.get_available_models()` | 获取可用模型任务名列表，返回 `list[str]`；方法名为历史兼容名称 |

`temperature` 和 `max_tokens` 省略或传入 `None` 时，会使用 Host 模型配置；只有显式传入具体值时才会覆盖配置。

模型路由参数的含义如下：

- `task_name` 指定 `model_task_config` 下的任务；传入时 `model` 与 `model_name` 都只表示具体模型名。省略时由 Host 判定 `model` 的含义。
- `model` 在省略 `task_name` 时先按模型任务名解析，未命中任务名再当作 `[[models]]` 中配置的具体模型名；空字符串表示使用默认任务。
- `model_name` 一律表示 `[[models]]` 中配置的具体模型名，即使它与某个任务同名也会直选该模型。
- 不要同时给 `model` 和 `model_name` 传入不同值，否则 Host 会拒绝请求。

只指定 `model_name` 时，Host 使用默认任务（`utils`）的参数与模型选择策略，并直达指定模型。需要指定其他任务时显式传入 `task_name`。

```python
# 使用默认任务的模型选择策略
result = await self.ctx.llm.generate(prompt="整理这段文本")

# 把模型任务名传给 model（旧插件写法，Host 仍按任务名解析）
result = await self.ctx.llm.generate(prompt="整理这段文本", model="replyer")

# 绕过任务选择策略，直达具体模型
result = await self.ctx.llm.generate(
    prompt="整理这段文本",
    model_name="deepseek-v4-flash",
)

# 使用 planner 任务的默认参数，但直达指定模型
result = await self.ctx.llm.generate_with_tools(
    prompt="完成这项任务",
    tools=tools,
    task_name="planner",
    model="deepseek-v4-flash",
)
```

**generate 返回值**：

```python
{
    "success": True,
    "response": "生成的文本",
    "reasoning": "推理内容（如有）",
    "model": "实际使用的模型名",
    "model_name": "实际使用的模型名"
}
```

说明：SDK 会始终补齐 `model` 字段；若 Host 仍返回旧字段名 `model_name`，SDK 会自动兼容。

示例：

```python
# 简单文本生成
result = await self.ctx.llm.generate(
    prompt="请用一句话介绍 Python",
    temperature=0.5,
)
if result["success"]:
    text = result["response"]

# 用消息列表格式
result = await self.ctx.llm.generate(
    prompt=[
        {"role": "system", "content": "你是一个翻译助手"},
        {"role": "user", "content": "翻译：Hello World"},
    ],
)

# 带工具调用
result = await self.ctx.llm.generate_with_tools(
    prompt="今天天气怎么样",
    tools=[{
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "查询天气",
            "parameters": {
                "type": "object",
                "properties": {"city": {"type": "string"}},
            },
        },
    }],
)
tool_calls = result.get("tool_calls", [])

# 单条文本嵌入
embedding = await self.ctx.llm.embed(text="需要向量化的文本")

# 批量文本嵌入
embeddings = await self.ctx.llm.embed(texts=["第一段文本", "第二段文本"], max_concurrent=4)

# ASR 语音识别
with open("voice.mp3", "rb") as audio_file:
    asr_result = await self.ctx.llm.transcribe_audio(audio_file.read())
if asr_result["success"]:
    text = asr_result["text"]
```

### Config -- 配置

```python
config = self.ctx.config
```

| 方法 | 说明 |
|------|------|
| `await config.get(key, default)` | 获取配置值，`key` 支持点分割 |
| `await config.get_plugin(plugin_name)` | 获取指定插件的配置 |
| `await config.get_all()` | 获取插件全部配置 |

Runner 根据 `config_model` 校验并注入插件配置。

`config.get()`、`config.get_plugin()` 和 `config.get_all()` 都会直接返回配置值或配置字典，不需要手动从 RPC 结果中读取 `value` 字段。

在插件方法中读取配置：

```python
# 读取模型字段
greeting = self.config.plugin.greeting

# 读取全部配置
all_config = await self.ctx.config.get_all()
```

配置热更新时 `on_config_update` 会被调用：

- 修改插件目录下的 `config.toml` 时，Runner 会以 `scope="self"` 推送配置更新，并先把最新插件配置写回当前实例。
- 修改总配置中的 bot/model 段时，Host 会向已声明 `config_reload_subscriptions` 的插件广播一次配置更新通知。
- 修改 `plugin.py`、`_manifest.json` 或插件源码文件时，会触发所属 Supervisor 的安全热重载。

```python
from typing import Any, Dict

from maibot_sdk import CONFIG_RELOAD_SCOPE_SELF, ON_MODEL_CONFIG_RELOAD

class MyPlugin(GreetingPlugin):
    config_reload_subscriptions = {ON_MODEL_CONFIG_RELOAD}

    async def on_config_update(self, scope: str, config_data: Dict[str, Any], version: str) -> None:
        if scope == CONFIG_RELOAD_SCOPE_SELF:
            self.ctx.logger.info("当前问候语: %s", self.config.plugin.greeting)
        elif scope == ON_MODEL_CONFIG_RELOAD:
            self.ctx.logger.info("模型配置已更新: %s", version)
```

说明：

- `scope="self"` 表示插件自身的 `config.toml` 更新。
- `scope="bot"` / `scope="model"` 表示主程序全局配置广播。
- Runner 在调用 `on_config_update(scope="self", ...)` 前完成配置版本处理、模型校验和 `self.config` 刷新。
- 配置更新不会自动重启插件；只要 Host 发来的是配置更新事件，Runner 会直接调用 `on_config_update()`，适合保留内存态或长连接状态。

### Emoji -- 表情包

```python
emoji = self.ctx.emoji
```

| 方法 | 说明 |
|------|------|
| `await emoji.get_random(count)` | 随机获取表情包 |
| `await emoji.get_by_description(description, limit)` | 按描述搜索 |
| `await emoji.get_count()` | 获取总数 |
| `await emoji.get_info()` | 获取统计信息 |
| `await emoji.get_emotions()` | 获取情感标签列表 |
| `await emoji.get_all()` | 获取全部表情包 |
| `await emoji.register_emoji(emoji_base64)` | 注册新表情 |
| `await emoji.delete_emoji(emoji_hash, keep_desc=None)` | 删除表情；`keep_desc=True` 保留描述缓存，`False` 同时删除数据库记录，`None` 由 Host 自动判断 |

### Message -- 消息查询

```python
message = self.ctx.message
```

| 方法 | 说明 |
|------|------|
| `await message.get_recent(chat_id, limit)` | 获取最近消息 |
| `await message.get_by_id(message_id, chat_id="", stream_id="")` | 按消息 ID 查询单条消息 |
| `await message.build_readable(messages, **kwargs)` | 将消息列表格式化为可读字符串 |
| `await message.get_by_time(start_time, end_time)` | 按时间范围查询（全局） |
| `await message.get_by_time_in_chat(chat_id, start_time, end_time)` | 按时间范围查询指定聊天 |
| `await message.count_new(chat_id, since)` | 统计新消息数（`since` 为 UNIX 时间戳字符串） |

`build_readable` 支持两种调用方式：

```python
# 方式 1：传入已查询的消息列表
msgs = await self.ctx.message.get_recent(chat_id, limit=20)
readable = await self.ctx.message.build_readable(msgs)

# 方式 2：通过关键字参数传入 chat_id + 时间范围，由 Host 端查询
readable = await self.ctx.message.build_readable(
    messages=None,
    chat_id=chat_id,
    start_time=start_ts,
    end_time=end_ts,
)
```

可选关键字参数：`replace_bot_name`（默认 `True`）、`timestamp_mode`（默认 `"relative"`）、`truncate`（默认 `False`）。

`message.get_by_time()`、`message.get_by_time_in_chat()` 和 `message.get_recent()` 会直接返回消息列表；`message.count_new()` 直接返回数量；`message.build_readable()` 直接返回字符串。

### Frequency -- 频率控制

```python
frequency = self.ctx.frequency
```

| 方法 | 说明 |
|------|------|
| `await frequency.get_current_talk_value(chat_id)` | 获取当前 talk value |
| `await frequency.set_adjust(chat_id, value)` | 设置频率调整值 |
| `await frequency.get_adjust(chat_id)` | 获取频率调整值 |

两个 `get_*` 方法都会直接返回数值；`set_adjust()` 返回布尔值表示是否设置成功。

### Component -- 组件管理

```python
component = self.ctx.component
```

| 方法 | 说明 |
|------|------|
| `await component.get_all_plugins()` | 获取所有插件信息（含各插件注册的组件列表） |
| `await component.get_plugin_info(plugin_name)` | 获取指定插件信息 |
| `await component.list_loaded_plugins()` | 列出已加载插件 |
| `await component.list_registered_plugins()` | 列出已注册插件 |
| `await component.enable_component(name, type, scope, stream_id)` | 启用组件（`name` 支持 `plugin_id.comp_name` 全名或短名） |
| `await component.disable_component(name, type, scope, stream_id)` | 禁用组件（`name` 支持 `plugin_id.comp_name` 全名或短名） |
| `await component.load_plugin(plugin_name)` | 加载插件（会校验插件是否存在并路由到对应 Supervisor） |
| `await component.unload_plugin(plugin_name)` | 卸载插件 |
| `await component.reload_plugin(plugin_name)` | 重新加载插件 |

`scope` 支持 `"global"` 和 `"stream"`，`stream` 级别需传入 `stream_id`。

> **注意**：`enable_component` / `disable_component` 的 `name` 参数既可以传完整名称 `"my_plugin.my_command"`，也可以只传短名 `"my_command"`（Host 会自动按 `component_type` 匹配）。当使用短名且存在同名组件时，优先匹配指定 `type` 的组件。
>
> `load_plugin()` / `reload_plugin()` 返回 `True` 仅表示新 Runner 已完成初始化并成功切换；如果预热失败且 Host 回滚到旧 Runner，这两个接口会返回 `False`。

### Chat -- 聊天流

```python
chat = self.ctx.chat
```

| 方法 | 参数 | 说明 |
|------|------|------|
| `await chat.get_all_streams(platform)` | `platform: str = "qq"` | 获取所有聊天流 |
| `await chat.get_group_streams(platform)` | `platform: str = "qq"` | 获取所有群聊流 |
| `await chat.get_private_streams(platform)` | `platform: str = "qq"` | 获取所有私聊流 |
| `await chat.get_stream_by_group_id(group_id, platform)` | `group_id: str` | 按群 ID 查找聊天流 |
| `await chat.get_stream_by_user_id(user_id, platform)` | `user_id: str` | 按用户 ID 查找私聊流 |
| `await chat.open_session(platform, chat_type, **kwargs)` | `chat_type: "private" \| "group"` | 打开或创建聊天流 |

`chat.get_all_streams()`、`chat.get_group_streams()`、`chat.get_private_streams()` 会直接返回聊天流列表；两个 `get_stream_by_*()` 方法会直接返回单个聊天流字典或 `None`。`chat.open_session()` 会返回 Host 的完整结果，通常包含 `success`、`created`、`stream_id`、`session_id`、`chat_type` 和 `stream`。

示例：

```python
# 获取所有群聊流
streams = await self.ctx.chat.get_group_streams()

# 根据群号查找
stream = await self.ctx.chat.get_stream_by_group_id("123456")
if stream:
    await self.ctx.send.text("hello", stream["session_id"])

# 打开或创建群聊聊天流
opened = await self.ctx.chat.open_session(
    platform="qq",
    chat_type="group",
    group_id="123456",
)
await self.ctx.send.text("hello", opened["stream_id"])
```

### Person -- 用户信息

```python
person = self.ctx.person
```

| 方法 | 参数 | 说明 |
|------|------|------|
| `await person.get_id(platform, user_id)` | `platform: str`, `user_id: str` | 获取 person_id |
| `await person.get_value(person_id, field_name)` | `person_id: str`, `field_name: str` | 获取用户字段值 |
| `await person.get_id_by_name(person_name)` | `person_name: str` | 根据用户名获取 person_id |

`person.get_id()` / `person.get_id_by_name()` 直接返回 `person_id` 字符串；`person.get_value()` 直接返回对应字段值。

示例：

```python
# 获取 person_id
pid = await self.ctx.person.get_id("qq", "12345")

# 获取昵称
name = await self.ctx.person.get_value(pid, "nickname") or "未知"
```

### Render -- 渲染

```python
render = self.ctx.render
```

| 方法 | 说明 |
|------|------|
| `await render.html2png(html, **kwargs)` | 将 HTML 内容渲染为 PNG 图片 |

常用参数包括：

- `selector`：需要截图的目标选择器，默认是 `body`
- `viewport`：视口大小，例如 `{"width": 1200, "height": 800}`
- `device_scale_factor`：设备像素比
- `full_page`：是否截取整页
- `omit_background`：是否去掉默认背景
- `wait_until` / `wait_for_selector` / `wait_for_timeout_ms`：控制页面稳定时机
- `allow_network`：是否允许页面访问外部网络资源

示例：

```python
card = await self.ctx.render.html2png(
    "<body><div id='card'>Hello MaiBot</div></body>",
    selector="#card",
    viewport={"width": 960, "height": 540},
    device_scale_factor=2.0,
)

await self.ctx.send.image(card["image_base64"], stream_id)
```

`render.html2png()` 会直接返回 Host 解包后的结果字典，通常包含 `image_base64`、`mime_type`、`width` 和 `height` 等字段。

### Knowledge -- 知识库

```python
knowledge = self.ctx.knowledge
```

| 方法 | 参数 | 说明 |
|------|------|------|
| `await knowledge.search(query, limit)` | `query: str`, `limit: int = 5` | 搜索 LPMM 知识库 |

示例：

```python
content = await self.ctx.knowledge.search("Python 是什么", limit=3)
if content:
    print(content)
```

### Tool -- 工具定义

```python
tool = self.ctx.tool
```

| 方法 | 说明 |
|------|------|
| `await tool.get_definitions()` | 获取 LLM 可用的工具定义列表 |
| `await tool.set_builtin_tool_block_rule(rule_id, scope=..., tool_names=[...])` | 新增或替换本插件的 MaiSaka 内置工具禁用规则 |
| `await tool.remove_builtin_tool_block_rule(rule_id)` | 撤销本插件的指定规则 |

返回的列表中每个元素包含 `name` 和 `definition` 字段。

`tool.get_definitions()` 会直接返回工具定义列表，不需要再从 RPC 结果里手动读取 `tools` 字段。

设置或撤销规则需要在插件清单的 `capabilities` 中声明 `tool.manage_builtin_blocks`，并使用支持该能力的 Host。

```python
await self.ctx.tool.set_builtin_tool_block_rule(
    "qq-group-memory",
    scope={"platform": "qq", "chat_type": "group"},
    tool_names=["query_memory"],
)
await self.ctx.tool.remove_builtin_tool_block_rule("qq-group-memory")
```

范围支持 `platform`、`chat_type`（`group` 或 `private`）和真实的 `session_id`。同一规则的条件同时匹配才生效。例如 `{"chat_type": "group"}` 包含所有平台的群聊，`{"platform": "qq"}` 包含 QQ 群聊和私聊。全局规则使用显式的 `scope="global"`。每条规则至少包含一个原生工具名称。

规则在插件成功加载后生效，在插件卸载或 Runner 断开时清除。多个插件的禁用规则累加，同名规则只在同一插件内替换。工具已开始执行时，本次执行会继续，后续调用按最新规则判断。

### Statistics -- 本机统计

```python
statistics = self.ctx.statistics
```

| 方法 | 参数 | 说明 |
|------|------|------|
| `await statistics.local.models(days=7, limit=10)` | `days: int`, `limit: int` | 获取本机模型维度汇总统计 |
| `await statistics.local.model_trend(days=7, bucket="day", top_models=10, metric="token", module_name="")` | `metric: token/request/cost/latency` | 获取本机模型调用趋势 |
| `await statistics.local.token_trend(days=7, bucket="day", group_by="", top_items=10)` | `group_by: model/module/provider/type` | 获取本机 token 使用趋势 |
| `await statistics.local.token_distribution(days=7, group_by="model", top_items=10)` | `group_by: model/module/provider/type` | 获取本机 token 使用分布 |
| `await statistics.local.message_trend(days=7, bucket="day", top_chats=10)` | `bucket: hour/day` | 获取本机聊天流消息量趋势 |
| `await statistics.local.tool_trend(days=7, bucket="day", top_tools=10)` | `bucket: hour/day` | 获取本机工具调用趋势 |
| `await statistics.local.online_time_trend(days=7, bucket="day")` | `bucket: hour/day` | 获取本机在线时长趋势 |

示例：

```python
models = await self.ctx.statistics.local.models(days=7)
token_series = await self.ctx.statistics.local.token_trend(days=7, group_by="model")
message_series = await self.ctx.statistics.local.message_trend(days=7)

top_model = models[0]["model_name"] if models else "unknown"
```

说明：

- `statistics.local.*` 只读取当前 MaiBot 本机统计数据，不包含遥测或上传后的客户端统计数据。
- 趋势类方法会直接返回 `series` 结构，包含 `timestamps`、`values_by_key`、`labels_by_key`、`total` 和 `source_count`。
- `token_distribution()` 会直接返回 `distribution` 结构，包含可用于饼图的 `pies`。
- 插件需要在 `_manifest.json` 的 `capabilities` 中声明对应能力，例如 `statistics.local.token_trend`。

### Maisaka -- 上下文与主动任务

```python
maisaka = self.ctx.maisaka
```

| 方法 | 说明 |
|------|------|
| `await maisaka.proactive.trigger(stream_id, intent, **kwargs)` | 请求 Maisaka 基于指定聊天流主动处理一轮对话 |
| `await maisaka.context.append(stream_id, segments, **kwargs)` | 向指定聊天流的 Maisaka 上下文追加一条图文消息 |
| `await maisaka.context.resolve_image(stream_id, source_id, index=0)` | 读取现有上下文中的聊天或工具图片，返回 Base64 和图片哈希 |
| `await maisaka.trigger_proactive(stream_id, intent, **kwargs)` | `maisaka.proactive.trigger()` 的便捷别名 |
| `await maisaka.append_context(stream_id, segments, **kwargs)` | `maisaka.context.append()` 的便捷别名 |

`context.resolve_image` 需要 SDK 2.12.0+，在插件清单的 `capabilities` 中声明 `maisaka.context.resolve_image`，并使用提供该能力的 Host。`source_id` 可填上下文消息编号（支持短别名）或 `tool_result:<call_id>:<item_index>`；`index` 是该消息内从0开始的图片序号。接口仅读取指定流的现存上下文，不创建会话、不评分或发送图片。成功返回 `{"success": true, "image": {"binary_data_base64": "...", "binary_hash": "..."}}`，失败返回 `{"success": false, "error": "..."}`；图片数据受插件 RPC 单帧体积上限约束。

```python
result = await self.ctx.maisaka.context.resolve_image(
    stream_id=stream_id, source_id="tool_result:call_x:1", index=0,
)
if not result["success"]:
    raise ValueError(result["error"])
image_base64 = result["image"]["binary_data_base64"]
```

示例：

```python
# 主动任务不会直接发送固定文本，而是把意图交给 Maisaka 决定如何表达
result = await self.ctx.maisaka.proactive.trigger(
    stream_id=stream_id,
    intent="提醒用户今晚 20:00 有日程",
    reason="calendar_reminder",
    metadata={"source": "calendar_plugin"},
)

# 向当前聊天流追加一条插件上下文消息
await self.ctx.maisaka.context.append(
    stream_id=stream_id,
    segments=[{"type": "text", "content": "用户刚刚完成了一个插件任务"}],
    visible_text="用户刚刚完成了一个插件任务",
    source_kind="plugin:calendar",
)
```

`maisaka.proactive.trigger()` 需要传入 Host 中已经存在的聊天流 ID；如果插件需要主动打开私聊或群聊，请先通过 `ctx.chat.open_session()` 获取聊天流。

### WebUI -- 页面与图片上传

页面声明及渲染由 Host / dashboard 管理，SDK 使用原有静态 `@API` 提供数据和操作。`declarative` 页面仅使用基础组件与标量参数；`custom` 页面通过隔离 iframe 中的 `window.maibot` 调用 query、action、upload 和显式 navigate，可以使用有类型约束的数组/对象参数。

`webui.json` 的 `required_capabilities` 声明页面需要的 `custom_pages`、`image_upload`、`structured_arguments` 等功能；插件 manifest 的 `capabilities` 则声明 Python 能力授权。两者不能互相替代。

Python SDK 提供一个图片领取接口：

```python
upload = await self.ctx.webui.claim_upload(upload_id)
# upload = {"path": "...", "sha256": "...", "upload_id": "..."}
```

需要 manifest 能力 `webui.claim_upload` 和包含该接口的 SDK（2.11.0+）。凭证由 Host 上传接口签发，绑定本插件，一小时有效且只能领取一次；结果中的 path 位于本插件 `data_dir/uploads`。文件字节不经过 RPC，客户端无法指定目标路径。

HTML 页声明 `uploads` 别名并用 `maibot.upload()` 接收图片；对应 action 必须声明必填字符串 upload_id，允许宿主 confirmation。预置组件没有上传、循环或批量选择；批处理 UI 和队列由 HTML 页实现。具体声明、进度与取消示例见[WebUI 图片上传](webui-uploads.md)。

WebUI 网关原样返回 API 的业务 result，不用其中的 success、message 或 navigate_page 自动触发错误、提示或跳转。API 执行失败应抛异常，或由 HTML 解释业务结果；页面导航显式调用 maibot.navigate。取消/超时不意味着已提交的写操作回滚。

---

### Personality -- 全局备选人设

需要 SDK 2.20.0+ 与提供 `personality.*` 的 Host。通过 WebUI 保存备选人设后，插件可查询并手动切换：

```python
available = await self.ctx.personality.list()  # {"profiles": [...]}
current = await self.ctx.personality.get_current()  # {"name": "...", "personality": "...", ...}
result = await self.ctx.personality.switch("温柔的麦麦")  # {"changed": True, "current": {...}}
```

在 manifest 的 `capabilities` 中分别声明 `personality.list`、`personality.get_current`、`personality.switch`。人设对象包含 `name`、`personality`、`behavior_style`、`reply_style`、`group_chat_prompt`、`private_chat_prompts`、`multiple_reply_style`、`multiple_probability`；未命名的当前人设 `name` 为空。

`switch(name)` 按名称精确匹配，全局生效并持久化，完成热重载后返回。切换前保留已保存的当前编辑；未命名的设定以“切换前人设”留档。同名切换不会覆盖当前编辑，返回 `changed: False`。不存在的人设不会写入配置。缺少授权、参数非法、文件写入或热重载失败会抛出能力调用异常；热重载失败可能已经保存到磁盘，可重试。浏览器尚未保存的内容不在 SDK 可读取范围内，正在生成的回复不会被取消。

### InternalChat -- 内部统一聊天

内部统一聊天是主人与麦麦之间唯一固定的私聊聊天流：所有网页聊天室，以及桌宠、托盘小工具等插件界面都接入这一条聊天流，记录、上下文和记忆连续，且不受适配器名单约束。插件可以代主人说话，并接收麦麦的回复：

```python
me = await self.ctx.internal_chat.identity()
# me = {"platform": "internal", "user_id": "owner"}
sent = await self.ctx.internal_chat.send("今天吃什么？")
# sent = {"message_id": "..."}
```

需要 manifest 能力 `internal_chat.identity` / `internal_chat.send`、MaiBot 1.3.16+ Host 和 SDK 2.17.0+。`send` 以主人身份发言，插件不能指定其他用户或独立昵称，称呼统一使用网页聊天室设置的共享昵称；`text` 去除首尾空白后为 1～2000 字符。消息会同步显示在在线的网页聊天室中，并记录插件来源：即使主人身份配置了管理员或命令权限，插件代发的消息也不能执行受保护命令。

麦麦发给主人的消息（无论回复的是网页还是插件里的发言）照常发出，插件通过 `send_service.after_send` 观察并按 `identity()` 识别：

```python
@HookHandler("send_service.after_send", name="my_chat_reply", mode=HookMode.OBSERVE)
async def on_message_sent(self, message: dict, sent: bool = False, **kwargs):
    target = message["message_info"].get("additional_config", {}).get("platform_io_target_user_id")
    if sent and message["platform"] == self._me["platform"] and target == self._me["user_id"]:
        ...  # message["raw_message"] 为标准消息段列表
```

---

### Logger -- 日志

插件通过标准 `logging` 模块记录日志——Runner 进程会自动将所有日志通过 IPC 批量传输到主进程显示，**无需 `await`，无需特殊 API**。

#### 推荐写法

```python
# 方式一：通过 ctx.logger（名称自动为 plugin.<plugin_id>）
logger = self.ctx.logger
logger.info("插件已启动")
logger.error(f"请求失败: {err}", exc_info=True)

# 方式二：直接用 stdlib logging（同样会被自动传输）
import logging
logger = logging.getLogger(__name__)
logger.warning("配置缺失，使用默认值")
```

#### ctx.logger

| 属性 | 类型 | 说明 |
|------|------|------|
| `self.ctx.logger` | `logging.Logger` | 标准 Logger，名称为 `plugin.<plugin_id>` |

支持所有标准 `logging.Logger` 方法：`debug()`、`info()`、`warning()`、`error()`、`critical()`，以及 `exc_info=True` 参数。

#### 工作原理

Runner 进程启动后会在 `logging.root` 上安装一个 IPC Handler，拦截进程内**所有** `logging` 调用（包括第三方库的日志），批量发送到主进程。主进程收到后以 `plugin.<plugin_id>` 为 Logger 名称重放，接入控制台、日志文件、Dashboard 等已有的 Handler 链。

> **注意**：旧版的 `await self.ctx.logging.info(...)` 异步 API 已移除。请改用上述标准 `logging` 写法。

---

## 消息模型

`MaiMessages` 是跨组件传递的统一消息格式，用于 EventHandler、HookHandler 之间共享消息数据。

```python
from maibot_sdk.messages import MaiMessages, MessageSegment
```

### 字段

| 字段 | 类型 | 说明 |
|------|------|------|
| `message_segments` | `list[MessageSegment]` | 消息段列表 |
| `plain_text` | `str` | 纯文本内容 |
| `llm_prompt` | `str \| None` | LLM 输入 prompt |
| `llm_response_content` | `str \| None` | LLM 回复文本 |
| `llm_response_reasoning` | `str \| None` | LLM 推理内容 |
| `llm_response_model` | `str \| None` | 使用的模型 |
| `llm_response_tool_call` | `list[dict] \| None` | LLM 工具调用 |
| `stream_id` | `str \| None` | 聊天流 ID |
| `is_group_message` | `bool` | 是否群聊 |
| `is_private_message` | `bool` | 是否私聊 |
| `message_base_info` | `dict` | 消息元信息 |
| `raw_message` | `Any \| None` | 原始消息对象 |
| `action_usage` | `list[str] \| None` | 已执行的 Action 列表 |
| `additional_data` | `dict` | 附加数据（自由扩展） |
| `modify_flags` | `dict[str, bool]` | 修改权限标志 |

### 安全修改

消息内容受修改权限标志保护，应使用安全修改方法：

```python
msg = MaiMessages(plain_text="原始内容")

# 检查权限
if msg.can_modify(ModifyFlag.CAN_MODIFY_MESSAGE):
    msg.modify_plain_text("新内容")

# 直接调用安全修改（内部自动检查权限）
success = msg.modify_prompt("新 prompt")       # 修改 LLM prompt
success = msg.modify_response("新回复")         # 修改 LLM response
success = msg.modify_plain_text("新文本")       # 修改纯文本

# 设置权限标志（通常由 Host 设置，插件一般只读）
msg.set_modify_flag(ModifyFlag.CAN_MODIFY_MESSAGE, False)
```

### 序列化

```python
# 序列化为 dict（用于 RPC 传输）
data = msg.to_rpc_dict()

# 从 dict 恢复
msg = MaiMessages.from_rpc_dict(data)

# 深拷贝
msg_copy = msg.deepcopy()
```

---

## 类型定义

所有公共类型位于 `maibot_sdk.types`：

```python
from maibot_sdk.types import (
    # 枚举
    ChatMode,            # 聊天模式 (FOCUS/NORMAL/PRIORITY/ALL)
    ActivationType,      # Action 激活方式
    ActionComponentInfo, # Action 组件信息
    ComponentType,       # 组件类型 (API/COMMAND/TOOL/EVENT_HANDLER/HOOK_HANDLER/MESSAGE_GATEWAY)
    ErrorPolicy,         # 异常策略 (ABORT/SKIP/LOG)
    EventType,           # 事件类型
    HookMode,            # Hook 处理模式 (BLOCKING/OBSERVE)
    HookOrder,           # Hook 顺序槽位 (EARLY/NORMAL/LATE)
    MessageGatewayRouteType,  # 消息网关路由类型
    ModifyFlag,          # 消息修改标志
    ToolParamType,       # 工具参数类型

    # 模型
    ToolParameterInfo,   # 工具参数定义
    ComponentInfo,       # 组件基础信息
    APIComponentInfo,    # API 组件信息
    CommandComponentInfo,# Command 组件信息
    ToolComponentInfo,   # Tool 组件信息
    EventHandlerComponentInfo,  # EventHandler 组件信息
    HookHandlerComponentInfo,   # HookHandler 组件信息
    MessageGatewayComponentInfo, # 消息网关组件信息
    CapabilityResult,    # 能力调用结果
)
```

说明：

- `ComponentType.MESSAGE_GATEWAY` 已是 SDK 的正式公开组件类型，对应 `@MessageGateway`。
- `ComponentType.API` 对应 `@API`，可配合 `ctx.api` 能力做插件间互调。
- `WorkflowStep` 不是可继续使用的兼容别名；调用它会直接抛错，插件应迁移到 `HookHandler`。

---

## 生命周期

插件从加载到卸载的完整生命周期：

```
1. Runner 发现 plugins/my_plugin/plugin.py
2. Runner 调用 create_plugin() 获取插件实例
3. Runner 注入 PluginContext (self._ctx)
4. Runner 根据 config_model 加载并校验配置，首次生成 config.toml，注入 self.config
5. Runner 向 Host bootstrap capability 令牌
6. Runner 调用 get_components() / get_config_reload_subscriptions() 收集组件与订阅声明
7. Runner 将组件声明发送给 Host 注册
8. Runner 调用 on_load()
9. Runner 向 Host 发送 ready 信号
   ---- 插件进入运行状态 ----
10. Host 根据事件/消息调度组件执行
11. 配置变更时 Host 通知 Runner 调用 on_config_update(scope, config_data, version)
   ---- 插件卸载 ----
12. Runner 调用 on_unload()
13. 组件从 Host 注销
14. Runner 撤销 capability bootstrap 并清理模块缓存
```

### on_load 阶段可做什么

`PluginContext` 在 `on_load()` 之前已经完成注入，插件配置也已经应用，且 Host 已为当前插件签发 capability 令牌、完成组件注册。因此以下操作在 `on_load()` 中是安全的：

- 调用 `self.ctx.send.*`、`self.ctx.db.*`、`self.ctx.config.*` 等能力
- 读取 `self.config` 强类型配置
- 创建需要依赖配置内容的内存缓存
- 执行一次性初始化检查或探测
- 对消息网关插件调用 `self.ctx.gateway.update_state(..., ready=True)` 上报链路就绪

更具体地说，`on_load()` 不需要等待“组件注册完成”后再调用 capability。对插件作者来说，`on_load()` 可以视为“插件已经对 Host 完成注册，但还没收到真实业务流量”的初始化阶段。

建议避免在 `on_load()` 中执行特别耗时的网络操作；如果初始化时间过长，会延后整个 Runner 的 ready 信号与热重载切换。

---

## 运行机制

### 热重载与切换语义

新版运行时在插件热重载时，会先拉起新的 Runner，完成握手、插件初始化、组件注册和 ready/health 校验；只有全部验证成功后，才会切换到新 generation。

这意味着：

- reload 成功前，旧插件实例会继续对外提供服务。
- reload 失败时，会回滚到旧 generation，不会因为新 Runner 预热失败而立刻丢失服务。
- 只有在新 Runner 发出 ready 信号后，Host 才会把它视为“可接流量”的实例。
- 插件代码通常不需要处理 generation；只要避免在模块级保存不可重建的全局状态即可。

### 对插件开发的实际影响

- 可以在 `on_load()` 中安全调用 capability，因为 bootstrap 发生在 `on_load()` 之前。
- 不要假设 `reload_plugin()` 返回后一定切到新实例；应始终检查返回值，失败意味着 Host 已保留旧实例继续服务。
- 如果你在 `on_load()` 中维护外部资源，请确保同一份初始化逻辑可以被重复执行，因为热重载会创建全新的 Runner 进程。

MaiBot 采用双子进程架构：

```
MaiBot 主进程 (Host)
  |
  +-- 内置插件 Runner 子进程
  |     加载 src/plugins/built_in/ 下的插件
  |
  +-- 第三方插件 Runner 子进程
        加载 plugins/ 下的插件
```

- Host 与 Runner 之间通过 MsgPack-RPC over TCP/Unix Socket 通信
- 插件代码运行在 Runner 子进程中，与主进程隔离
- 能力调用（`self.ctx.xxx`）自动序列化为 RPC 请求发送到 Host，由 Host 执行后返回结果
- 插件崩溃不影响主进程稳定性

---

## 调试与测试

### 单元测试

SDK 基于 Pydantic，可以在不启动 MaiBot 的情况下测试组件声明和消息处理：

```python
import pytest
from maibot_sdk import MaiBotPlugin, Tool

class MyPlugin(MaiBotPlugin):
    async def on_load(self) -> None:
        return None

    async def on_unload(self) -> None:
        return None

    async def on_config_update(self, scope: str, config_data: dict[str, object], version: str) -> None:
        del scope
        del config_data
        del version

    @Tool("test", description="测试工具")
    async def handle(self, **kwargs):
        return {"success": True}

def test_components():
    plugin = MyPlugin()
    components = plugin.get_components()
    assert len(components) == 1
    assert components[0]["name"] == "test"

def test_messages():
    from maibot_sdk.messages import MaiMessages
    msg = MaiMessages(plain_text="test", stream_id="s1")
    data = msg.to_rpc_dict()
    restored = MaiMessages.from_rpc_dict(data)
    assert restored.plain_text == "test"
```

运行测试：

```bash
uv sync --extra dev
uv run pytest -v
```

### 开发依赖

```bash
uv sync --extra dev
# 包含 ruff、pyright、mypy、pytest、pytest-asyncio
```

### 类型检查

SDK 附带 `py.typed` 标记，支持静态类型检查：

```bash
uv run pyright
uv run mypy .
uv run mypy my_plugin/
```

---

## 发布插件

插件不需要打包为 Python 包。直接将插件目录放入 MaiBot 的 `plugins/` 目录即可。

如果需要通过 Git 分发：

```
my-maibot-plugin/
  plugin.py
  .gitignore         # 包含 /config.toml
  README.md
  requirements.txt   # 插件自身的额外依赖（如有）
```

用户将目录 clone 到 `plugins/` 下，Runner 首次加载时自动生成 `config.toml`。

---

## 常见问题

**Q: 插件可以 import MaiBot 主程序的模块吗？**

不可以。插件运行在独立子进程中，不能直接 import `src.*`。所有交互通过 `self.ctx` 能力代理完成。

**Q: 插件之间可以互相通信吗？**

可以。推荐方式是由提供方插件声明 `@API(..., public=True)`，调用方通过 `self.ctx.api.call()` 访问。除此之外，也可以通过 `self.ctx.db` 共享数据，或用 `self.ctx.component` 管理其他插件的加载状态。

**Q: 插件抛出异常会怎样？**

不会影响主进程。Runner 进程会捕获异常并上报给 Host，Host 会记录日志。`HookHandler` 的行为取决于 `error_policy` 设置。

**Q: 如何正确处理插件的额外依赖？**

在插件目录放置 `requirements.txt`，用户在安装 MaiBot 后手动运行 `pip install -r plugins/my_plugin/requirements.txt`。

**Q: `create_plugin()` 可以接受参数吗？**

不可以。Runner 调用 `create_plugin()` 时不传递任何参数。初始化逻辑请放在 `on_load()` 中，通过 `self.ctx.config` 读取配置。

**Q: 插件可以使用多线程/多进程吗？**

可以使用 `asyncio` 和 `threading`。不建议使用 `multiprocessing`，因为插件已经运行在子进程中。

## 插件市场只读查询

SDK 2.15.0 起可通过 `self.ctx.market` 查询插件市场。插件清单按实际使用的接口声明能力：

```json
"capabilities": ["market.search", "market.get_detail", "market.get_readme"]
```

```python
result = await self.ctx.market.search("语音", category="Audio", page=1, limit=20)
detail = await self.ctx.market.get_detail("author.voice")
readme = await self.ctx.market.get_readme("author.voice", max_chars=8000)
```

- `search(query="", *, category="", page=1, limit=20, sort_by="name", compatible_only=False, include_manifest=False, include_stats=False, force_refresh=False)` 返回 `plugins`、`total`、`matched`、`page`、`limit`、`pagination`、`available_categories` 及源元信息。每页 1～50 条，多关键词按全部匹配处理。
- `get_detail(plugin_id, *, force_refresh=False)` 返回 `plugin`、`releases` 及源元信息。`releases` 包含版本兼容性、原因及推荐稳定版本。支持 manifest ID、市场登记 ID、名称或已登记仓库地址；模糊匹配必须唯一。
- `get_readme(plugin_id, *, max_chars=8000, prefer_local=True, branch="main", force_refresh=False)` 返回 `plugin`、`content`、`chars`、`truncated`、`source`、`source_type`，远程结果另含 `cache`。`chars` 是完整文档长度，`max_chars` 范围 500～20000。优先读取已安装插件的本地 README，不依赖市场在线；远程只读取已登记仓库指定分支的 `README.md`。

搜索和详情中的 `plugin.id` 是 manifest ID，`plugin.marketplace_id` 是市场登记 ID。`source` 为 `official`、`cnb` 或 `github`，`source_url` 为数据地址，`features.stats` 表示是否支持统计，`cache` 提供命中、合并请求、有效期和剩余时间。官方源还提供 `stats_as_of` 和 `growth_ranking`；缺失统计保留 `null`，不伪装成零。

`sort_by` 支持 `name`、`downloads`、`likes`、`rating`、`downloads_growth_7d`、`likes_growth_7d`、`downloads_growth_30d`、`likes_growth_30d`。飙升榜保留服务端全市场位次，只返回已上榜插件，筛选和分页不重算排名。CNB/GitHub 信息源不支持 `include_stats=True` 或统计排序，会明确抛错。

Host 使用 WebUI 配置的信息源，无需 WebUI 启动或登录。目录缓存 30 分钟，官方市场快照及版本索引缓存 5 分钟，远程 README 缓存 30 分钟；同一资源的并发请求会合并，`force_refresh=True` 跳过有效缓存。网络、数据和授权失败直接抛错，不自动换源、换分支或使用过期数据。此能力不提供安装、卸载或市场设置写入。

## 独立头像资源

插件声明 `chat.get_avatar` 能力后，可独立查询用户或群头像：

```python
avatar = await self.ctx.chat.get_avatar(
    platform="qq", target_id="1026294844", target_type="user",
    account_id="", scope="", force_refresh=False,
)
if avatar["status"] == "available":
    avatar_url = avatar["url"]
```

返回 `AvatarInfo` 字典：`status` 为 `available`、`unsupported` 或 `missing`，
`url` 为可独立下载的源地址（没有头像时为 `None`），`expires_at` 为缓存过期的 Unix 时间戳。
Host 与 WebUI 共享缓存，远程头像最长缓存 24 小时，无头像/不支持缓存 5 分钟；
`force_refresh=True` 强制更新。查询、下载或协议错误会抛错，不能当作无头像处理。
图片不跟随消息传输；`account_id`、`scope` 用于同平台多账号/连接路由。

适配器提供头像时，在现有插件声明公开 API `adapter.avatar.get`（version `1`），接受
`platform`、`target_id`、`target_type`、`account_id`、`scope` 参数；返回
`{"status": "available", "url": "https://example.com/avatar.png", "expires_in": 86400}`，
或 `{"status": "unsupported"}` / `{"status": "missing"}`。
URL 必须为 Host 可以直接下载的 HTTP(S) 图片地址；不返回 base64。
未声明该 API 的适配器被视为不支持头像。

### 长文生成与可回复上下文（SDK 2.16.0+）

需要 MaiBot 1.3.13+ Host，并在插件清单的 `capabilities` 中声明实际使用的
`maisaka.reply.generate`、`maisaka.context.append`。旧 Host 不提供长文生成能力。

```python
result = await self.ctx.maisaka.reply.generate(
    stream_id,
    reference="原帖、评论和需要总结的材料",
    format_instruction="写成三段总结，保留麦麦的表达风格",
    timeout_ms=180000,
)
if result["success"]:
    text = result["text"]  # 由插件自行决定发送位置与时机

await self.ctx.maisaka.context.append(
    stream_id,
    [{"type": "text", "data": "评论内容"}],
    message_id="comment:123",
    replyable=True,
    user_info={"user_id": "123", "user_nickname": "评论作者", "platform": "xiaoheihe"},
)
```

长文生成仅返回结果，不自动发送或写入聊天历史；可选 `model_name` 指定 Host 已配置的模型。
材料必须非空且不超过 500000 字符，写作要求不超过 8000 字符。
可回复上下文必须提供真实消息编号和作者；仅加入历史，不逐条触发入站回复。
省略 `replyable` 时保持普通上下文行为。内置表情包工具可使用 `msg_id` 指定回复目标，
小黑盒平台必须指定可回复的主帖或评论编号。

### 联网搜索与网页读取

SDK 2.17.0 起，声明 `web.search` / `web.fetch` 能力后，可复用 Host 在「功能分配 → 联网搜索」选定的服务：

```python
result = await self.ctx.web.search("Python asyncio 文档", max_results=3)
if result["results"]:
    page = await self.ctx.web.fetch(result["results"][0]["url"])
    text = page["content"]
```

需要包含这两项能力实现的 Host。返回结构化搜索结果或完整网页正文，无需聊天 ID。
未启用、未授权、超时或上游失败会抛出异常；返回值不包含服务密钥。
参数、返回字段和限制见 [联网接口文档](web.md)。

## 配置页运行时控件（二维码、状态、操作按钮）

新版主程序支持在插件设置页直接展示登录二维码和动态状态，不必为简单登录流程编写 WebUI 扩展。
在 `MaiBotPlugin.config_widgets` 声明 `ConfigWidget`，实现两个异步方法即可：

- `get_config_widget_state()`：返回以控件 ID 为键的完整 `ConfigWidgetState` 字典。
- `on_config_widget_action(action_id)`：处理已声明的 `action` 按钮。

这些控件不属于 `config_model`。控件声明在 Schema 的 `runtime_widgets` 中，实时值通过独立接口传输；不会写入 TOML，也不会改变配置草稿或触发配置热重载。所有插件类型均可使用。

```python
from typing import Dict
import base64
import time

from maibot_sdk import ConfigWidget, ConfigWidgetState, MaiBotPlugin

class Adapter(MaiBotPlugin):
    config_widgets = [
        ConfigWidget(id="connection", kind="status", label="连接状态"),
        ConfigWidget(id="login_qr", kind="qrcode", label="扫码登录"),
        ConfigWidget(id="refresh", kind="action", label="刷新二维码"),
        ConfigWidget(id="logout", kind="action", label="退出登录", confirmation="确定退出当前账号？"),
    ]

    def __init__(self):
        super().__init__()
        self.connected = False
        self.qr_image = None
        self.qr_expires_at = None
        # self.client 由适配器自己的平台连接代码初始化。

    async def get_config_widget_state(self) -> Dict[str, ConfigWidgetState]:
        return {
            "connection": ConfigWidgetState(
                text="已连接" if self.connected else "等待登录",
                tone="success" if self.connected else "neutral",
            ),
            "login_qr": ConfigWidgetState(
                image=self.qr_image, expires_at=self.qr_expires_at,
                visible=not self.connected,
                text="请使用平台客户端扫码" if self.qr_image else "点击刷新二维码开始登录",
            ),
            "refresh": ConfigWidgetState(visible=not self.connected),
            "logout": ConfigWidgetState(disabled=not self.connected),
        }

    async def on_config_widget_action(self, action_id: str) -> None:
        # 下列平台客户端方法为接入示意，请替换为适配器的实际异步接口。
        if action_id == "refresh":
            png_bytes = await self.client.request_login_qr()
            self.qr_image = "data:image/png;base64," + base64.b64encode(png_bytes).decode("ascii")
            self.qr_expires_at = time.time() + 120  # 应使用平台返回的真实有效期
        elif action_id == "logout":
            await self.client.logout()
            self.connected = False
            self.qr_image = None
            self.qr_expires_at = None
        else:
            raise ValueError(f"未知操作: {action_id}")

    def on_platform_connected(self) -> None:
        # 在平台登录成功回调中更新内存状态，页面随后自动刷新。
        self.connected = True
        self.qr_image = None
        self.qr_expires_at = None
```

状态必须覆盖全部已声明控件，不显示的控件使用 `visible=False`。`tone` 支持 `neutral/success/warning/error`。
二维码 `image` 仅接收 PNG/JPEG 的 base64 data URL（最多 1,000,000 字符），不接受远程 URL、SVG 或 HTML。
如果平台返回二维码原文，请由适配器使用二维码生成库编码为 PNG。`expires_at` 使用 Unix 秒；到期后页面隐藏图片并提示刷新。

配置页打开时约每 2 秒读取一次完整快照，后台页面暂停定时刷新，离开页面后清除查询缓存。
读取状态应快速返回内存快照，不要每次读取都重新申请二维码；登录、网络 I/O 放在异步操作或适配器自己的后台任务中。
单次读取/操作限时 8 秒；长登录流程应启动后台任务后立即返回，通过状态展示进度。
同一插件的请求串行互斥，进行中的重复请求会报忙；操作不会自动重试。按钮的可见/禁用状态在服务端执行前重新校验。
操作执行后立即读取最新状态。操作异常会直接显示在页面，二维码与状态不会被写进日志或 HTTP 缓存。

开发联调可设置 `MAIBOT_PLUGIN_SDK_PATH` 指向本地 SDK 仓库并重启主程序，插件也需要重新加载以更新 Schema。
旧 SDK 插件不声明 `runtime_widgets` 时完全保持原有行为。该功能需要同时更新主程序和 SDK；旧主程序不会渲染这些控件。
