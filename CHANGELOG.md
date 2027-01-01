# Changelog

本文件记录 maibot-plugin-sdk 的版本变更。

格式基于 [Keep a Changelog](https://keepachangelog.com/zh-CN/)，
版本号遵循 [Semantic Versioning](https://semver.org/lang/zh-CN/)。

## [Unreleased]

## [2.25.0] - 2027-01-01

### 主要功能

- 插件配置支持提示展示方式、复制文本和复制按钮标签，列表项字段也会传递提示与数值约束。

### 细节

- 发送消息时，`return_details=True` 会保留 Host 返回的 `post_delivery_errors`，便于区分发送失败和送达后的处理错误。
- `llm.embed()`、`llm.transcribe_audio()` 和 `chat.open_session()` 省略参数时，保留 Host 对模型别名及聊天类型的推断。
- `emoji.get_by_description()` 只返回一个匹配结果，显式传入已弃用的 `limit` 会触发 `DeprecationWarning`。

## [2.24.0] - 2026-12-09

### 主要功能

- Tool：新增 `ctx.tool.set_builtin_tool_block_rule()` 和 `remove_builtin_tool_block_rule()`，支持按平台、群聊或私聊、具体会话动态禁用 MaiSaka 内置工具，也可显式设置全局规则。

### 细节

- 权限：插件清单需声明 `tool.manage_builtin_blocks`，并搭配支持该能力的 MaiBot Host。
- 规则按插件隔离。同一规则 ID 可原子替换，插件卸载或 Runner 断开时会清除对应规则。

## [2.23.0] - 2026-11-14

### 主要功能

- Tool：显式支持 `chat_scope` 和 `allowed_session`，与 `platforms` 共同限定工具可用的聊天范围。

### 细节

- 组件声明：Tool 和回复扩展统一将 `platforms`、`chat_scope`、`allowed_session` 序列化为顶层字段，与模型参数和自定义元数据分开。
- 会话限制：校验 `allowed_session` 为非空字符串组成的列表，去除首尾空白和重复项；无效聊天类型或会话声明直接报错。
- 兼容性：使用此版本前需先更新到支持顶层作用域字段的 MaiBot；旧 Host 从 `metadata` 读取平台限制，不能正确处理新声明。插件清单应要求 `maibot-plugin-sdk>=2.23.0`。

## [2.22.1] - 2026-11-08

### 细节

- 文档：补充聊天表情缓存、定时自动注册和视觉描述生成三个 Host Hook 的触发条件、参数与中止行为。

## [2.22.0] - 2026-11-08

### 主要功能

- Hook：新增 `HookResult` 返回类型，以及 `maisaka.reply.after_split` 钩子名称常量和参数类型。
- 回复扩展：支持 `generation_prompt`，可在正文生成前声明条件式要求。支持并行补充器的 Host 会在汇合后调用 `prepare` 校验参数。

### 细节

- 插件兼容：保留 `ActivationType`、`@Action` 和旧版 `BaseAction`，旧插件仍可通过 Tool 调用链运行。
- Tool：注册时统一使用 `description`，参数说明留在 Schema 中，继续接受旧的描述参数，并在未提供 `description` 时合并简要和详细说明。
- 文档：补充 Hook 主动中止、Planner 失败分类和 Host 能力检查说明。

## [2.21.0] - 2026-10-30

### 新增

- 桌宠：新增 `DesktopPetButton`、`DesktopPetButtonState`、按钮状态与点击回调，Host 统一渲染扩展菜单并处理忙碌和卸载清理。
- 桌宠：新增 `ctx.desktop_pet.refresh_buttons()`，请求异步刷新按钮状态。

## [2.20.0] - 2026-10-29

### 新增

- 人设：新增 `ctx.personality.list()`、`get_current()`、`switch(name)`，查询及持久化切换 Host 全局备选人设。

## [2.19.0] - 2026-10-28

### 新增

- 配置页：新增 `ConfigWidget`、`ConfigWidgetState` 与运行时状态/操作接口，支持二维码、动态状态和按钮，数据独立于 TOML 配置。

## [2.18.0] - 2026-10-28

### 新增

- 桌宠：新增皮肤查询、动画列表、标准事件播放、自定义动画播放、停止与播放状态查询；操作按插件归属隔离。

## [2.17.0] - 2026-10-27

### 新增

- 新增 `ctx.desktop_pet.status/show/hide/say/set_thinking`，按清单能力控制主程序内置桌宠；气泡仅作桌面提示，不写入聊天历史和记忆，窗口操作确认后返回状态。

- 新增 `ctx.web.search()` / `ctx.web.fetch()`，复用 Host 已分配的联网服务，返回结构化搜索结果和完整网页正文。
- 新增 `ctx.files.list/read_text/download/upload/send`，由 Host 签发工具调用期间的聊天作用域，插件无需传入聊天 ID。
- 上传和下载通过限时 HTTP 通道流式传输，下载校验大小和 SHA-256；RPC 仅交换元数据、引用与凭证，发送不确定时返回 `unknown`。
- 新增 `ctx.internal_chat.identity()` / `send()`，插件界面可代主人接入 Bot 内部统一聊天，与网页聊天室共用 `internal / owner` 私聊流；麦麦的回复经 `send_service.after_send` 按身份识别。

### 修复

- 文件能力正确传递 RPC 超时设置；上传、下载及取消时的清理失败保留原始异常，并兼容 Python 3.10。

## [2.16.0] - 2026-10-21

### 新增

- 新增 `ctx.maisaka.reply.generate()`，支持生成符合麦麦人格的长文，结果交给插件自行发送。
- `ctx.maisaka.context.append()` 支持 `replyable` 和 `user_info`，保留真实作者与消息编号，便于回复指定帖子或评论。
- 补充能力声明、使用示例与 Host 版本要求。

## [2.15.0] - 2026-10-21

### 新增

- 新增 `ctx.market.search/get_detail/get_readme` 只读能力，分别声明同名授权后，通过 Host 查询插件市场、发布版本与 README。
- 与 WebUI 共用信息源和缓存；区分 manifest ID 与市场登记 ID，提供源能力、缓存状态及统计时间，不支持的统计排序和网络失败直接抛错。

## [2.14.0] - 2026-10-15

### 新增

- `@ReplyExtension` 增加与 `@Tool` 一致的 `platforms` 参数和声明校验，平台范围随组件元数据传递，不进入模型调用参数。
- 配套 Host 按当前聊天平台过滤 `reply.plugin_options` 中的回复扩展，并在准备、发送前重新检查平台范围；与聊天类型、会话范围和启用状态共同生效。

## [2.13.0] - 2026-10-13

### 新增

- `@Tool` 增加正式 `platforms` 参数，支持单个平台、多个平台及不限平台；去除首尾空白、转小写并去重，无效声明及时报错。
- `ToolComponentInfo` 和组件序列化携带平台作用域，供支持该功能的 Host 过滤工具展示、搜索及执行；作用域不进入模型调用参数 Schema。

### 文档

- 同步平台作用域示例、聊天与会话限制的组合规则，以及旧 Host 的兼容行为。

## [2.12.0] - 2026-10-11

### 新增

- 新增 `ctx.maisaka.context.resolve_image(stream_id, source_id, index=0)`，读取指定流现有上下文中的聊天图片及工具媒体，返回 Base64 和图片哈希，需要声明同名能力。

### 文档

- 更新 WebUI schema v2 页面、HTML 桥接、图片上传与迁移说明，明确页面能力和插件能力的区别；需配套更新主程序和 dashboard。
- 补充图片自动注释的接收钩子用法与上下文图片读取示例。

## [2.11.0] - 2026-10-09

### 新增

- 新增 `ctx.webui.claim_upload(upload_id)`，将 WebUI 上传凭证对应的文件领取到当前插件的 `data_dir/uploads`，返回文件路径、SHA-256 和上传 ID。
- 上传凭证由宿主校验插件归属、有效期及一次性领取状态；文件内容不经过 JSON/RPC，插件需声明 `webui.claim_upload` 能力，宿主需支持 `file_upload_v1`。
- 补充 WebUI 上传组件、静态 API 绑定、图片限制和后台任务轮询的使用文档。

## [2.9.0] - 2026-10-01

### 新增

- 新增 `ctx.chat.get_avatar()` 独立用户/群头像查询接口与 `AvatarInfo` 返回类型，支持平台、目标类型、多账号/连接路由和强制刷新，图片不随消息传输。
- 明确区分头像可用（`available`）、平台不支持（`unsupported`）和目标无头像（`missing`），返回头像 URL 和缓存过期时间。
- 补充适配器 `adapter.avatar.get` 统一协议、Host 缓存规则和插件能力声明文档；新方法需要 Host 提供 `chat.get_avatar` 能力。

## [2.8.2] - 2026-09-18

### 修复

- 修复 2.8.1 中 `ctx.llm.generate()` 与 `generate_with_tools()` 无条件发送 `task_name="utils"` 导致旧插件传入的模型任务名（如 `model="replyer"`）被 Host 当作具体模型名解析、直接报「未找到模型」的兼容性问题；现在仅在插件显式指定 `task_name` 时才发送该字段

## [2.8.1] - 2026-09-13

### 新增

- `ctx.llm.generate()` 与 `generate_with_tools()` 新增仅关键字参数 `task_name` 和 `model_name`，明确区分模型任务与具体模型；省略 `task_name` 时由 Host 判定 `model` 含义（该版本中 `task_name` 默认发送 `utils`，已在 2.8.2 修复）

## [2.8.0] - 2026-08-10

### 新增

- 所有 `ctx.send.*` 方法新增可选的 `return_details=True`，用于取得发送状态和平台确认的最终消息 ID；默认调用仍返回布尔值

## [2.7.1] - 2026-07-22

### 修复

- 修复组件装饰器的自定义 metadata 被重复嵌套的问题，`core_tool`、`visibility` 等字段现在直接写入组件 metadata 顶层

## [2.7.0] - 2026-07-03

- 支持插件添加首页卡片

## [2.6.0] - 2026-06-26

### 新增

- 新增 `StatisticsCapability` 与 `ctx.statistics.local` 能力代理，支持读取 Host 本机轻量统计与计费数据
- 新增 `PluginPaths` 与 `ctx.paths`，用于读取 Host 授予的插件持久化数据目录和非持久运行时目录
- `PluginPaths` 从 `maibot_sdk` 顶层导出，插件可通过 `ctx.paths.data_dir` 和 `ctx.paths.runtime_dir` 读取标准目录
- 支持 list[Literal] 多选配置 schema


## [2.5.4] - 2026-06-08

### 新增

- `LLMCapability` 新增 `ctx.llm.transcribe_audio()`，支持插件调用 Host 当前 `voice` 任务执行 ASR 语音识别



## [2.5.3] - 2026-06-07

### 新增

- 插件配置 WebUI Schema 支持透传字段级 `json_schema_extra["i18n"]`
- 插件配置节新增 `__ui_i18n__`，用于向自动生成的模块和字段模型注入国际化配置

### 变更

- `RenderCapability` 的渲染业务超时参数由 `timeout_ms` 调整为 `render_timeout_ms`
- `PluginContext.call_host_method()` 新增 `timeout_ms` 入参，并与能力业务参数分开透传
- `PluginContext.call_capability()` 新增 `timeout_ms` 入参，用于设置本次 RPC 超时



## [2.5.2] - 2026-05-23

### 修复

- 修复 `LLMCapability.generate()` 与 `generate_with_tools()` 默认 `temperature`、`max_tokens` 覆盖 Host 模型配置的问题；省略时不再转发这些参数


## [2.5.0] - 2026-05-19

### 新增

- `ChatCapability` 新增 `ctx.chat.open_session()`，支持插件按 `platform`、`chat_type`、`user_id` / `group_id` 打开或创建聊天流
- 新增 `MaisakaCapability` 与 `ctx.maisaka` 能力代理，支持 `ctx.maisaka.proactive.trigger()` 与 `ctx.maisaka.context.append()`
- `MaisakaCapability` 新增便捷别名 `trigger_proactive()` 与 `append_context()`
- `LLMCapability` 新增 `ctx.llm.embed()`，支持单条文本或批量文本嵌入
- `MessageCapability` 新增 `ctx.message.get_by_id()`，支持按 `message_id` 获取历史消息，并可通过 `chat_id` / `stream_id` 限定聊天流

### 变更

- SDK 侧补齐 `send.forward` 和 `send.hybrid` 能力实现与测试，对齐 Host 已暴露的发送能力

### 文档

- 更新 `README.md`、`docs/guide.md` 与 `docs/migration-guide.md`，补充 `ctx.chat.open_session()`、`ctx.maisaka`、`ctx.llm.embed()`、`ctx.message.get_by_id()`、`send.forward` 与 `send.hybrid` 说明

### 测试

- 补充 `ctx.chat.open_session()` 参数转发和返回值保留的回归测试
- 补充 `ctx.maisaka.proactive.trigger()` 与 `ctx.maisaka.context.append()` 参数转发回归测试
- 补充 `ctx.llm.embed()`、`ctx.message.get_by_id()`、`send.forward` 和 `send.hybrid` 的对齐回归测试

## [2.4.0] - 2026-04-27

### 新增

- 新增 `LLMProvider` 装饰器，用于插件声明可注册到 Host LLM 客户端注册表的 Provider `client_type`
- 新增 `LLMProviderBase` 推荐基类，提供 `dispatch(operation, request)` 分发入口，便于插件按 `response`、`embedding`、`audio_transcription` 组织 Provider 实现
- 新增 `LLMProviderInfo` 类型，支持 SDK 收集并向 Runner 上报被装饰器标记的 Provider 声明

### 变更

- SDK 开发依赖新增 `pyright`，并补充 Pyright 配置，使 SDK 包源码可直接运行 `uv run pyright`
- 同步发布版本号到 `2.4.0`，对齐 `pyproject.toml`、`maibot_sdk.__version__`、`uv.lock` 与测试断言



## [2.3.0] - 2026-04-03

### 新增

- 新增 `RenderCapability` 与 `ctx.render.html2png()`，支持将 HTML 内容交由 Host 渲染为 PNG，并自动解包返回结果
- 新增 `PluginConfigBase`、`Field` 与 `MaiBotPlugin.config_model`，支持以 Pydantic 模型声明插件配置、生成默认配置、校验运行时配置并导出 WebUI Schema
- `MaiBotPlugin` 新增 `config` 强类型属性、`get_default_config()` 与 `get_webui_config_schema()` 等配置辅助方法，便于 Runner、Host 和插件统一复用配置元数据

### 文档

- 更新 `README.md`，补充 `ctx.render`、配置模型、`self.config` 强类型访问与当前能力清单
- 更新 `docs/guide.md`，补充配置模型声明、`Render` 能力代理说明，并同步生命周期与配置热更新文档
- 更新 `docs/migration-guide.md`，明确新插件应优先依赖 `maibot_sdk`，并补充从 `ConfigField` / `config_schema` 迁移到 `PluginConfigBase` / `Field` / `config_model` 的推荐路径

### 测试

- 补充 `ctx.render.html2png()` 返回值解包回归测试
- 补充配置模型默认值生成、Schema 生成与强类型配置访问回归测试
- 验证 SDK 目录下 `uv run ruff check .`、`uv run ruff format --check .`、`uv run mypy .` 可通过


## [2.2.0] - 2026-03-31

### 新增

- `Tool` 组件补充 `brief_description` 与 `detailed_description` 两级描述字段，便于 Host 在工具筛选、展示和提示词拼装阶段区分“简要用途”和“详细参数说明”
- `Tool` 组件在传入对象级参数 Schema 时，会自动生成更完整的详细参数描述，减少重复手写文档的负担
- `HookHandler` 进一步完善命名 Hook 点注册模型，插件可更直接地声明订阅位置与执行顺序

### 变更

- SDK 文档口径统一调整为“优先使用 `Tool` 声明可供主程序调度的能力”；`Action` 仅保留为兼容旧插件的装饰器入口，内部会自动转换为 Tool 声明
- `LLM` 能力代理增强参数与 JSON Schema 兼容性，支持更多类型映射与结构化工具定义场景
- 同步发布版本号到 `2.2.0`，对齐 `pyproject.toml`、`maibot_sdk.__version__` 与测试断言

### 文档

- 更新 `README.md`，改写快速开始示例，明确 `Action` 的兼容定位与 `Tool` 的推荐用法
- 更新 `docs/guide.md`，补充 `Tool` 的双层描述字段说明，并把 `Action` 章节调整为兼容迁移说明
- 更新 `docs/migration-guide.md`，补充“旧 Action 迁移到新版 Tool 抽象”的建议路径与兼容说明

### 测试

- 验证 SDK 目录下 `uv run ruff check .`、`uv run ruff format --check .`、`uv run mypy .` 可通过


## [2.1.0] - 2026-03-24

### 新增

- 新增 `API` 组件声明与 `ctx.api` 能力代理，支持按名称/版本查询、调用可见 API
- 新增动态 API 注册、注销与整表同步能力，插件可通过 `register_dynamic_api()`、`unregister_dynamic_api()`、`sync_dynamic_apis()` 维护运行时 API 集合
- 新增全局配置热更新订阅机制，`MaiBotPlugin.config_reload_subscriptions` 现可声明 `bot` / `model` 级配置广播订阅
- 新增 `MessageGateway` 组件装饰器与消息网关能力代理，支持适配器式入站消息接入与运行时状态上报

### 变更

- SDK 不再继续暴露旧的适配器能力代理，统一收敛到消息网关模型，适配器插件请改用 `MessageGateway` 和 `ctx.gateway`
- `MaiBotPlugin.on_config_update()` 的职责扩展为同时处理插件自身配置更新与全局 `bot` / `model` 配置广播
- 组件声明与上下文能力围绕动态 API / 消息网关场景补齐，便于 Host 在运行时增删 API 和管理适配器链路状态

### 修复

- 兼容层 `LegacyPluginAdapter` 现已支持全局配置热更新与订阅范围管理，减少旧版插件在新运行时中的行为偏差
- 简化组件收集逻辑，移除未使用的 `ComponentType` 依赖，降低内部维护复杂度

### 测试

- 补充 API 能力代理、动态 API、配置热更新、消息网关以及兼容层配置同步的回归测试

## [2.0.1] - 2026-03-22

### 新增

添加适配器能力代理的运行时状态上报功能及相关测试

## [2.0.0] - 2026-03-21

### 新增

- 新增 `@Adapter` 类装饰器配套文档，明确适配器插件的声明方式、出站 `send_to_platform()` 约定与入站 `ctx.adapter.receive_external_message()` 注入方式
- 补充 `PluginContext.adapter` 能力的使用说明，文档化当前 Host 对适配器入站 `MessageDict` 的最小字段要求


### 变更

- **组件协议统一**：SDK 产出的组件类型协议值统一为大写（如 `ACTION`、`EVENT_HANDLER`、`HOOK_HANDLER`），并在组件管理入口中兼容大小写不同但语义一致的输入
- **Hook 命名收敛**：`WorkflowStep` 正式移除并更名为 `HookHandler`；`ComponentType.WORKFLOW_STEP` 与 `WorkflowStep` 装饰器不再保留兼容映射，这是一次明确的不向后兼容更改
- README、开发指南与迁移指南统一为“13 种能力代理 + logger 接口”的当前实现口径
- README 与开发指南补充“5 种组件方法装饰器 + 1 种适配器类装饰器”的区分，避免把 `@Adapter` 与普通组件装饰器混淆
- 迁移指南中的配置、数据库、人物信息、知识库与 Manifest 示例对齐当前 SDK 签名和协议值


### 修复

- 兼容层旧版插件适配器改为产出新的大写组件协议值，避免与 runtime 的组件注册协议不一致
- 兼容层组件查询 API 统一按归一化后的组件类型比较，兼容 Host 返回的大写组件类型
- 修复 SDK 在 `ruff check`、`ruff format --check` 与 `mypy` 下的当前问题，统一到内建泛型与现有 import 排序规则
- 修复 `collect_adapter_info()` 的返回值类型收窄问题，避免在严格类型检查下把 `Any` 直接向外透出
- 修复 compat `emoji_api.get_by_description()` 的返回值归一化逻辑，统一返回字典结构而非 tuple
- 修复 compat `LegacyPluginAdapter` 对主程序配置模块的静态导入依赖，避免 SDK 单独运行 `mypy` 时出现 `import-not-found`

### 文档

- README、开发指南、迁移指南同步更新 `HookHandler` 命名与组件协议变更说明
- README、开发指南、迁移指南全面补充适配器插件说明，并注明 `WorkflowStep` 仅保留为显式报错入口，不再提供兼容映射
- 开发文档中的检查命令更新为 `uv sync --extra dev` / `uv run ...` 形式，与仓库当前使用方式保持一致

### 测试

- 补充组件类型归一化、`HookHandler` 组件收集和 `WorkflowStep` breaking change 的回归测试
- 补充适配器声明收集、`PluginContext.adapter` 能力调用与适配器兼容层相关回归测试
- 验证 SDK 目录下 `uv run pytest`、`uv run ruff check .`、`uv run ruff format --check .`、`uv run mypy .` 均通过

## [1.2.4] - 2026-03-13

### 新增

- `chat.*` 查询接口支持显式传入 `platform` 参数，便于跨平台场景下精确查询聊天流
- `llm.generate()` 与 `llm.generate_with_tools()` 兼容 `model` / `model_name` 两套字段命名，降低与不同 Host 版本联调时的摩擦

### 修复

- `send.custom()` 发送新旧两套字段别名，提升与不同版本 Host 的兼容性
- `db.count()` 统一解包 Host 返回结果，确保始终返回 `int`
- SDK 统一解包 Host 返回的单字段能力结果；`config.get()`、`chat.*`、`message.*`、`person.*`、`frequency.get_*()`、`tool.get_definitions()` 直接返回原始值、列表或字典，而不是 RPC 包装字典
- 兼容层 `database_api`、`llm_api`、`plugin_manage_api`、`send_api` 增强返回值处理和错误日志，减少旧插件迁移时的行为偏差
- 增强旧版插件适配器在配置同步、插件加载和热重载场景下的兼容性
- 兼容层 `config_api` 现在会同步主程序全局配置缓存；同步 `component_manage_api` / `plugin_manage_api` 查询接口改为返回最近一次运行时快照

### 文档

- README 中将“13 种能力代理”修正为“12 种能力代理 + logger 接口”
- README、开发指南、迁移指南补充能力返回值归一化说明
- README、迁移指南与 compat emoji API 说明统一为字典化表情返回结构，并补充同步管理 API 的快照语义
- 补充聊天流平台参数、LLM 模型字段兼容性以及热重载安全切换说明

### 测试

- 补充 `db.count()`、能力结果解包、平台参数透传与兼容层 API 的回归测试

## [1.2.3] - 2026-03-13

### 修复

- 同步 SDK 包版本元数据到 1.2.3，修复因发布版本号未更新导致的 PyPI 上传冲突

## [1.2.2] - 2026-03-13

### 新增

- **兼容层上下文管理**：为旧版插件兼容层补充上下文进入与清理逻辑，确保插件调用期间能够稳定获取当前 `PluginContext`

### 修复

- 修复 `llm` 能力获取可用模型列表的逻辑，兼容从字典结果中提取模型列表
- 修复兼容层上下文持有者的类型注解，提升类型兼容性

### 文档

- 更新 `README.md` 和 `docs/migration-guide.md` 中对 `ctx.logger` 的描述，统一日志接口说明
- 更新 `docs/guide.md` 和 `docs/migration-guide.md`，补充 `EventHandler` 返回值约定与参数列表细节

### 测试

- 增加 `ctx.logger` 实例类型检查，确保返回标准 `logging.Logger`

## [1.2.1] - 2026-03-12

### 变更

- **日志系统重写**：移除 `ctx.logging` 异步 API（`LoggingCapability`），改用标准 `logging` 模块作为唯一日志接口
  - 新增 `ctx.logger` 属性，返回 `logging.Logger`（名称为 `plugin.<plugin_id>`）
  - Runner 进程全局安装 `RunnerIPCLogHandler`，自动将所有 stdlib logging 日志（含第三方库）通过 IPC 批量传输到主进程
  - 主进程通过 `RunnerLogBridge` 重放为真实 `LogRecord`，接入已有的 structlog Handler 链
  - 插件无需 `await`，同步 `logger.info()` 即可使用，第三方库日志也能自动捕获
- 兼容层 `get_logger()` 不再发出 `DeprecationWarning`，直接返回 `logging.Logger`

### 文档

- 更新 `docs/guide.md` 日志章节，文档化新的 `ctx.logger` 用法和迁移说明

## [1.2.0] - 2026-03-10

### 新增

- **旧版插件兼容层** (`maibot_sdk.compat`): 通过 import hook 拦截 `from src.plugin_system import ...`，自动重定向到兼容实现并发出 `DeprecationWarning`，旧版插件无需改动即可在新 IPC 运行时中加载
  - 完整复刻 `BaseAction`、`BaseCommand`、`BaseEventHandler`、`BaseTool` 四个基类
  - 复刻全部 15 个 API 模块 (send_api, config_api, llm_api 等)
  - 复刻 `constants`、`component_types`、`config_types`、`workflow_types` 等类型定义
  - `@register_plugin` 装饰器兼容无参和带参两种用法
  - `LegacyPluginAdapter` 将旧版 BasePlugin 包装为新版组件描述格式
- **迁移指南** (`docs/migration-guide.md`)

### 修复

- 修复 `message.py`、`send.py` 类型注解错误
- 修复 E402 lint 错误
- 解决 Python 3.13 import hook 模块身份问题

### 文档

- 简化 README，添加完整指南链接

## [1.1.0] - 2026-03-08

### 新增

- 补全能力代理至 13 个 (新增 chat, person, knowledge, tool, logging)
- 修复 llm namespace 问题
- 补充 SDK 使用指南

## [1.0.0] - 2026-03-07

### 新增

- `MaiBotPlugin` 插件基类，支持生命周期回调
- 组件装饰器: `@Action`, `@Command`, `@Tool`, `@EventHandler`, `@WorkflowStep`
- `PluginContext` 运行时上下文，提供 8 种能力代理
- 能力代理: `send`, `db`, `llm`, `config`, `emoji`, `message`, `frequency`, `component`
- `MaiMessages` 统一消息格式
- 完整类型定义: 枚举、组件信息模型、工具参数模型
- `py.typed` 标记，支持类型检查
