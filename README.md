# MaiBot Plugin SDK

MaiBot 插件开发的唯一依赖。提供插件基类、配置模型、组件装饰器、能力代理和类型定义。

> **完整文档**：[插件开发指南](docs/guide.md) — 覆盖 17 种能力代理、日志接口、组件装饰器、配置模型、消息模型、生命周期、调试与发布。
>
> **Breaking change（2.0.0）**：`WorkflowStep` 已移除并重命名为 `HookHandler`。组件协议值统一为大写（如 `TOOL`、`EVENT_HANDLER`）。顶层仍保留 `WorkflowStep` 名称，但只会在运行时抛出明确错误，不再提供兼容映射。

## 安装

```bash
pip install maibot-plugin-sdk
```

## 快速开始

```python
from maibot_sdk import CONFIG_RELOAD_SCOPE_SELF, Command, MaiBotPlugin, Tool
from maibot_sdk.types import ToolParameterInfo, ToolParamType

class MyPlugin(MaiBotPlugin):
    async def on_load(self) -> None:
        return None

    async def on_unload(self) -> None:
        return None

    async def on_config_update(self, scope: str, config_data: dict[str, object], version: str) -> None:
        if scope == CONFIG_RELOAD_SCOPE_SELF:
            self.ctx.logger.info("插件配置已更新: version=%s", version)
        del config_data

    @Tool(
        "greet",
        description="在合适的时候向用户打招呼",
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
    return MyPlugin()
```

将上述代码保存为 `plugin.py`，放入 MaiBot 的 `plugins/` 目录即可自动加载。

现有插件仍可使用 `Action` 装饰器和 `maibot_sdk.types.ActivationType`。SDK 会将旧 Action 转换为 Tool 注册。

如果你在编写平台接入插件，请使用 `@MessageGateway` 声明消息网关组件，并通过 `self.ctx.gateway.route_message()` 将外部平台消息注入 Host。详细示例见 [插件开发指南](docs/guide.md) 中的 `MessageGateway` 章节。

如果你在编写新的 LLM Provider 插件，请在 `_manifest.json` 顶层 `llm_providers` 中静态声明 `client_type`，并在插件方法上使用 `@LLMProvider("同一个 client_type")`。Runner 会校验 manifest 与装饰器声明完全一致；不同插件声明同一个 `client_type` 时，冲突双方都会被阻止加载。完整请求/返回字段见 [插件开发指南](docs/guide.md) 中的 `LLMProvider` 章节。

## 能力一览

通过 `self.ctx` 访问所有能力，调用自动转发为 RPC 请求：

| 属性 | 说明 |
|------|------|
| `ctx.api` | 插件 API 查询、调用与动态同步 |
| `ctx.gateway` | 消息网关路由与运行时状态上报 |
| `ctx.send` | 发送文本、图片、表情、转发、混合消息 |
| `ctx.db` | 数据库增删改查计数 |
| `ctx.llm` | LLM 文本生成与工具调用 |
| `ctx.config` | 插件配置读取 |
| `ctx.emoji` | 表情包管理 |
| `ctx.message` | 历史消息查询 |
| `ctx.frequency` | 发言频率控制 |
| `ctx.component` | 插件与组件管理 |
| `ctx.chat` | 聊天流查询、打开或创建聊天流 |
| `ctx.person` | 用户信息查询 |
| `ctx.render` | 将 HTML 渲染为 PNG 图片 |
| `ctx.knowledge` | LPMM 知识库搜索 |
| `ctx.tool` | LLM 工具定义查询 |
| `ctx.statistics` | 本机统计与计费数据读取 |
| `ctx.maisaka` | Maisaka 上下文追加与主动任务 |
| `ctx.market` | 插件市场搜索、详情与 README 只读查询 |
| `ctx.paths` | 插件持久化数据目录与非持久运行时目录 |
| `ctx.logger` | 插件日志（标准 logging.Logger） |

## 消息网关插件

如果插件负责把外部平台接入 MaiBot，可使用 `@MessageGateway` 声明消息网关组件：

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
        await self.ctx.gateway.update_state(
            gateway_name="napcat_gateway",
            ready=False,
        )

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
        # 将 Host MessageDict 转成平台动作并发送
        return {"success": True, "external_message_id": "platform-msg-1"}

    async def handle_inbound(self, payload: dict[str, Any]) -> None:
        accepted = await self.ctx.gateway.route_message(
            gateway_name="napcat_gateway",
            {
                "message_id": payload["message_id"],
                "platform": "qq",
                "message_info": {
                    "user_info": {
                        "user_id": payload["user_id"],
                        "user_nickname": payload["nickname"],
                    },
                    "additional_config": {},
                },
                "raw_message": payload["message"],
            },
            route_metadata={"self_id": "10001", "connection_id": "primary"},
            external_message_id=payload["message_id"],
            dedupe_key=payload["message_id"],
        )
        if not accepted:
            self.ctx.logger.warning("Host 未接收入站消息: %s", payload["message_id"])

def create_plugin():
    return NapCatGatewayPlugin()
```

主程序会根据 `route_type` 和运行时状态选择可用网关：

- `route_type="send"` 或 `"duplex"` 的网关可被 Platform IO 选中处理出站消息
- `route_type="receive"` 或 `"duplex"` 的网关可通过 `ctx.gateway.route_message()` 注入入站消息
- 插件应在链路可用时调用 `ctx.gateway.update_state(..., ready=True)`，在断开或卸载时上报 `ready=False`

## 配置模型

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
                }
            },
        },
    )

class MyPluginConfig(PluginConfigBase):
    """插件完整配置。"""

    plugin: PluginSection = Field(default_factory=PluginSection)

class MyPlugin(MaiBotPlugin):
    config_model = MyPluginConfig

    async def on_load(self) -> None:
        self.ctx.logger.info("当前问候语: %s", self.config.plugin.greeting)

    async def on_unload(self) -> None:
        return None

    async def on_config_update(self, scope: str, config_data: Dict[str, Any], version: str) -> None:
        return None

def create_plugin():
    return MyPlugin()
```

配置字段均需提供默认值，并声明 `plugin.config_version`。Runner 首次加载时在插件目录生成 `config.toml`，源码仓库的 `.gitignore` 应包含 `/config.toml`。调整配置结构时更新模型中的 `plugin.config_version`，Runner 按版本更新配置文件。

## 兼容说明

- Runner 会在调用 `on_load()` 之前先注入 `PluginContext` 并完成 capability bootstrap，因此插件可以在 `on_load()` 中直接调用 `self.ctx.send.*`、`self.ctx.db.*` 等能力，无需自行等待“注册完成”信号。
- SDK 插件必须实现 `on_load()`、`on_unload()` 和 `on_config_update(scope, config_data, version)` 三个生命周期方法；未实现时 Runner 会拒绝加载。
- `HookHandler` 现在基于命名 Hook 点注册，不再依赖固定的 workflow stage；插件通过 `hook`、`mode`、`order` 描述自己的订阅位置。
- Hook 主动中止统一返回 `{"action": "abort", "custom_result": {"reason": "原因"}}`，可用 `HookResult` 标注返回类型；具体中止范围、Planner 反馈和旧插件迁移见[开发指南](docs/guide.md#主动中止并提供原因)。
- `PluginContext` 暴露能力代理与运行时辅助对象：`api`、`gateway`、`send`、`db`、`llm`、`config`、`emoji`、`message`、`frequency`、`component`、`chat`、`person`、`render`、`knowledge`、`tool`、`statistics`、`maisaka`、`market`、`paths`。
- 插件需要保存文件时优先使用 `ctx.paths.data_dir`；缓存、下载暂存或渲染中间产物使用 `ctx.paths.runtime_dir`，不要自行拼接主程序根目录或插件源码目录。
- `ctx.gateway.route_message()` / `ctx.gateway.update_state()` 分别对应主程序的入站路由和网关状态上报接口；只有处于 `ready=True` 的消息网关才会被主程序接收入站消息或纳入出站路由。
- `ctx.api` 支持查询、调用其他插件公开的 API，也支持用 `register_dynamic_api()` / `sync_dynamic_apis()` 动态更新当前插件的 API 集合。
- Runner 按 `config_model` 补齐默认值、校验配置并构造 `self.config`；Host / WebUI 通过 `get_default_config()` 与 `get_webui_config_schema()` 获取配置元数据。
- WebUI 配置字段默认使用 `json_schema_extra` 中的 `label`、`hint`、`placeholder` 展示；如需多语言，可在字段元数据中加入 `i18n`，在配置节模型上加入 `__ui_i18n__`。
- `ctx.send.custom(custom_type, data, stream_id)` 现在会同时发送新旧两套字段别名，便于与不同版本 Host 兼容。
- `ctx.db.count(model_name, filters)` 直接返回 `int`，SDK 会自动解包 Host 返回的 RPC 结果。
- 对于 `config.get()`、`chat.*`、`message.*`、`person.*`、`frequency.get_*()`、`tool.get_definitions()` 等接口，SDK 会自动把 Host 返回的单字段包装结果解包为插件更直观的值、列表或字典；兼容层异步 API 也保持相同语义。
- `ctx.render.html2png()` 可将 HTML 模板渲染为 PNG 图片，适合卡片、榜单或分享图等需要图片化输出的场景。
- 兼容层 `emoji_api.get_random()` / `emoji_api.get_by_description()` 会返回归一化后的字典结果，而不是旧版 tuple 结构；迁移旧插件时请按字段读取。
- `ctx.chat.*` 查询接口支持显式传入 `platform`，不再被固定到默认平台；`ctx.chat.open_session()` 可按平台目标打开或创建聊天流。
- `ctx.llm.generate*()` 会同时兼容 `model` 和 `model_name` 字段；插件侧优先读取 `model` 即可。
- 旧版同步 `component_manage_api` / `plugin_manage_api` 查询函数会返回最近一次运行时同步到本地的插件快照；如果需要实时状态，优先使用新的异步 `ctx.component.*` 能力。
- 插件热重载采用“验证通过后切换”的安全策略。正常插件开发无需感知 generation 细节，但在 reload 失败时，旧插件实例会继续提供服务。
- `ctx.component.load_plugin()` / `ctx.component.reload_plugin()` 在新运行时里只会在切换成功后返回成功；如果新 Runner 预热失败并回滚，SDK 会收到失败结果，而不是“已回滚但仍返回成功”的假阳性。
- `@LLMProvider` 可声明新的模型 Provider `client_type`；Provider 插件必须同时在 manifest 的 `llm_providers` 中静态声明，遗漏或冲突会导致整个插件不加载。

## 插件目录结构

```
my_plugin/
    plugin.py          # 插件入口，包含 create_plugin()
    .gitignore         # 包含 /config.toml
```

## 环境要求

- Python >= 3.10
- pydantic >= 2.0
- msgpack >= 1.0

## 开发

```bash
git clone https://github.com/Mai-with-u/maibot-plugin-sdk.git
cd maibot-plugin-sdk
uv sync --locked --extra dev

uv run --locked --extra dev ruff check maibot_sdk/ .github/scripts/           # lint
uv run --locked --extra dev ruff format --check maibot_sdk/ .github/scripts/  # 格式检查
uv run --locked --extra dev pyright                                          # 类型检查
uv run --locked --extra dev mypy maibot_sdk/                                 # 类型检查
uv run --locked --extra dev pytest -v                                        # 测试
```

完整检查命令见[贡献指南](CONTRIBUTING.md)。维护者请参阅[发版流程](docs/release.md)。

## 许可证

[LGPL-3.0](LICENSE)

## 回复扩展（2.10.0）

`ReplyExtension` 为 `reply` 声明插件参数、补充回复要求和转换整组待发送消息。参见[协议和语音示例](docs/reply_extensions.md)。
