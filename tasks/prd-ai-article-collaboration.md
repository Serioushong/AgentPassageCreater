# PRD：AI 智能体文章协作内容生成系统

## 简介

面向内容创作者的一站式多智能体协作写作产品：用户输入选题后，经标题、大纲、正文、配图分析与生成流水线产出可发布的 Markdown 图文；全程 SSE 流式展示进度；在标题、大纲两阶段引入 Human-in-the-loop；配图通过策略模式扩展多种来源；配套会员与支付、智能体可观测与统计、文章 CRUD 与前端三页。

## 目标

- G1：五智能体流水线可编排、可观测、可恢复（任务维度）。
- G2：创作页 `/create` 支持选题输入、三阶段人机协作、SSE 流与打字机式展示。
- G3：配图抽象 `ImageSearchService` 与 `ImageServiceStrategy`，落地文档中的各策略（按迭代逐步实现）。
- G4：文章列表 `/article/list`、详情 `/article/:taskId`（原文 `taskld` 笔误，以 `taskId` 为准）、搜索筛选、导出。
- G5：VIP 配额与配图策略权限、国际支付（Checkout Session + Webhook 验签与幂等）。
- G6：智能体执行日志、耗时与成功率统计、管理端可视化。

## 已采纳默认决策（实施前可改）

以下在开放问题未单独开会确认前，作为 PRD 与实现的默认基线；若需调整，请更新本文档与 `scripts/ralph/prd.json` 对应说明字段。

| 主题 | 默认决策 |
|------|----------|
| 前端技术栈与仓库布局 | **Vue 3 + TypeScript + Vite**；与后端 **同仓库 monorepo**，代码目录 **`frontend/`** |
| 国际支付 | **Stripe Checkout** + **Stripe Webhook**（签名校验、幂等表） |
| 数据库 | **PostgreSQL**，迁移工具 **Alembic**，异步访问 **SQLAlchemy 2.x async** |
| 「AOP 注解」 | Python 侧采用 **装饰器 + `contextvars`** 记录智能体执行日志（语义等价） |
| 客户端断开 SSE | 默认 **后台任务继续执行**；客户端可凭 `task_id` **重新连接 SSE** 或 **轮询任务状态**（不在首版强制取消生成） |

## 功能需求（FR）

- FR-1：后端 FastAPI，Python 3.11+，包管理 uv。
- FR-2：LLM 经 DashScope OpenAI 兼容接口，模型名可配置。
- FR-3：创作主链路 SSE；事件 schema 带版本字段（如 `v1`）。
- FR-4：Human-in-the-loop：阶段 1 标题、阶段 2 大纲可阻塞流水线直至用户确认；可选超时策略在实现阶段以配置项记录。
- FR-5：配图策略可插拔；VIP 决定可用策略集合与配额。
- FR-6：对象存储统一腾讯云 COS；URL 策略可配置。
- FR-7：支付 Webhook 必须验签 + 幂等。
- FR-8：前端路由与参数使用 `/article/:taskId`。

## 非目标（首版可不交付）

- 移动端原生 App。
- 多租户 SaaS 级隔离（除非另开需求）。
- 同时集成多家国际支付网关（首版仅 Stripe）。

## 设计考虑（摘录）

- SSE 事件类型建议：`stage`、`agent`、`delta`、`tool_call`、`error`、`done`、心跳。
- 大纲编辑：拖拽排序、章节增删、AI 辅助修改时携带当前全量大纲或结构化 diff。
- 安全：SVG/HTML 导出需消毒；外部图片 URL 需记录来源与校验策略。

## 技术考虑（摘录）

- Redis：会话与可选任务进度缓存。
- 异步：`asyncio.create_task` + `asyncio.Queue`；配图并发 `asyncio.Semaphore`。
- Mermaid：CI 或运行环境固定 `mmdc`/镜像版本。
- 可观测：`request_id` / `task_id` 贯穿日志与 `agent_run_logs`。

## 成功指标（可量化）

- 端到端从选题到可导出文章，P95 延迟在目标环境可测（上线前压测校准具体数值）。
- Webhook 零重复开通（幂等集成测试覆盖）。
- 配图失败率可按策略分桶统计。

## 开放问题（若与默认决策冲突请显式修订本文档）

- 是否需多语言生成（中/英切换）默认未纳入首版验收。
- 是否需独立部署前端 CDN 与后端 API 域名分离（默认同域或反向代理可配置）。

---

## 用户故事

以下故事与 `scripts/ralph/prd.json` 中条目一一对应（便于 Ralph 执行）；验收项须可验证。

### US-001：uv 与后端依赖骨架

**Description：** 作为开发者，我需要使用 uv 与 Python 3.11+ 初始化后端工程，以便安装 FastAPI 与运行依赖。

**Acceptance Criteria：**

- [ ] `pyproject.toml` 指定 Python `>=3.11`，包含 `fastapi`、`uvicorn[standard]`、`pydantic-settings`
- [ ] `uv lock` 可成功生成锁文件（若使用 lock）
- [ ] Typecheck passes

### US-002：FastAPI 入口与健康检查

**Description：** 作为运维，我需要 `/health` 用于探活。

**Acceptance Criteria：**

- [ ] 应用入口可 `uvicorn` 启动
- [ ] `GET /health` 返回 200 与 JSON 体包含 `status: ok`
- [ ] Typecheck passes

### US-003：统一响应体与错误码枚举

**Description：** 作为前端开发者，我需要稳定错误结构以便渲染。

**Acceptance Criteria：**

- [ ] 定义统一成功/失败响应模型（含 `code`、`message`、`data` 或等价字段）
- [ ] 定义业务错误码枚举文件并至少在文档字符串中说明含义
- [ ] Typecheck passes

### US-004：全局异常处理

**Description：** 作为开发者，我需要未捕获异常被映射为统一错误响应。

**Acceptance Criteria：**

- [ ] 校验错误（422）映射为统一结构
- [ ] 未处理异常映射为 500 且不泄露敏感栈信息到客户端（日志可记录）
- [ ] Typecheck passes

### US-005：DashScope OpenAI 兼容客户端封装

**Description：** 作为开发者，我需要可配置的 LLM 客户端调用 DashScope。

**Acceptance Criteria：**

- [ ] 从环境变量读取 `base_url`、`api_key`、`default_model`
- [ ] 提供异步 chat/completions 封装函数或类方法并带超时
- [ ] Typecheck passes

### US-006：SSE 事件模型与队列桥

**Description：** 作为开发者，我需要 SSE 事件类型与 `asyncio.Queue` 生产者/消费者契约。

**Acceptance Criteria：**

- [ ] 定义事件 Pydantic/dataclass 模型，含 `schema_version` 字段
- [ ] 提供将队列项序列化为 SSE `data:` 行的工具函数
- [ ] Typecheck passes

### US-007：PostgreSQL 异步引擎与会话依赖

**Description：** 作为开发者，我需要异步数据库会话注入到路由。

**Acceptance Criteria：**

- [ ] 从环境变量读取 `DATABASE_URL`（async driver）
- [ ] FastAPI 依赖项 `get_db_session` 可用
- [ ] Typecheck passes

### US-008：Alembic 与用户表迁移

**Description：** 作为开发者，我需要持久化用户与会员字段。

**Acceptance Criteria：**

- [ ] 初始化 Alembic 配置与迁移目录
- [ ] 迁移创建 `users` 表：`email` 唯一、`password_hash`、`vip_tier`、`quota_json`（或等价列）
- [ ] `alembic upgrade head` 在空库可执行成功
- [ ] Typecheck passes

### US-009：腾讯云 COS 上传封装

**Description：** 作为开发者，我需要将生成的配图上传到 COS。

**Acceptance Criteria：**

- [ ] 从环境变量读取 `COS_SECRET_ID`、`COS_SECRET_KEY`、`COS_REGION`、`COS_BUCKET`
- [ ] 提供 `upload_bytes(key: str, data: bytes, content_type: str) -> str` 或等价接口返回可访问 URL
- [ ] 对可重试错误至少重试一次并记录日志
- [ ] Typecheck passes

### US-010：Redis 客户端依赖

**Description：** 作为开发者，我需要 Redis 用于会话存储。

**Acceptance Criteria：**

- [ ] 从环境变量读取 `REDIS_URL`
- [ ] 应用启动时建立连接池并在关闭时释放
- [ ] Typecheck passes

### US-011：用户注册 API

**Description：** 作为新用户，我需要注册账号。

**Acceptance Criteria：**

- [ ] `POST /api/auth/register` 校验邮箱格式与密码强度（最小规则文档化）
- [ ] 密码经安全哈希存储，重复邮箱返回明确业务错误码
- [ ] Typecheck passes

### US-012：用户登录与 Redis Session

**Description：** 作为用户，我需要登录后获得会话 Cookie。

**Acceptance Criteria：**

- [ ] `POST /api/auth/login` 校验凭据并创建随机 `session_id` 写入 Redis（含 `user_id`、过期时间）
- [ ] 设置 `HttpOnly` Cookie（名称可配置）并在后续请求可解析当前用户
- [ ] Typecheck passes

### US-013：创作任务与文章表迁移

**Description：** 作为开发者，我需要任务状态与文章内容持久化。

**Acceptance Criteria：**

- [ ] 迁移创建 `article_tasks`：`id`、`user_id`、`status`、`created_at`、`updated_at`
- [ ] 迁移创建 `articles`：`task_id` 外键、`title`、`outline_json`、`body_markdown`（或分表策略文档化）
- [ ] `alembic upgrade head` 成功
- [ ] Typecheck passes

### US-014：任务状态机服务

**Description：** 作为系统，我需要按阶段推进任务状态。

**Acceptance Criteria：**

- [ ] 服务层提供合法状态迁移函数（非法迁移抛业务异常）
- [ ] 状态枚举与数据库字段一致
- [ ] Typecheck passes
- [ ] Tests pass

### US-015：五智能体基类与编排器骨架

**Description：** 作为开发者，我需要独立 Agent 模块与 Orchestrator。

**Acceptance Criteria：**

- [ ] `agents/` 下五个独立文件（或包）定义 `Agent1`…`Agent5` 类
- [ ] `Orchestrator` 可注入 SSE 队列并顺序调用占位实现
- [ ] Typecheck passes

### US-016：创建任务与 SSE 订阅端点

**Description：** 作为用户，我需要创建任务并订阅事件流。

**Acceptance Criteria：**

- [ ] `POST /api/tasks` 接受 `topic` 创建任务并返回 `task_id`
- [ ] `GET /api/tasks/{task_id}/events` 返回 `text/event-stream`，从队列推送事件直至 `done` 或错误
- [ ] Typecheck passes

### US-017：智能体 1 标题生成（流式）

**Description：** 作为用户，我需要至少 3 个不同风格标题方案。

**Acceptance Criteria：**

- [ ] 调用 DashScope 流式输出并写入 SSE `delta` 事件
- [ ] 结束事件包含结构化 `titles` 数组长度 ≥ 3
- [ ] Typecheck passes

### US-018：Human-in-the-loop 标题确认 API

**Description：** 作为用户，我需要选择或提交自定义标题后继续流水线。

**Acceptance Criteria：**

- [ ] `POST /api/tasks/{task_id}/title` 接受 `selected_title` 或 `custom_title` 之一
- [ ] 校验任务处于 `titles` 等待态并推进到 `outline`
- [ ] Typecheck passes

### US-019：智能体 2 大纲生成（流式）

**Description：** 作为用户，我需要 3–5 个主章节大纲。

**Acceptance Criteria：**

- [ ] 流式输出大纲文本或 JSON 片段并最终落库 `outline_json`
- [ ] 解析后顶层章节数在 3–5（可配置上下限）
- [ ] Typecheck passes

### US-020：大纲编辑与 AI 辅助修改 API

**Description：** 作为用户，我需要提交编辑后的大纲并可选请求 AI 重写。

**Acceptance Criteria：**

- [ ] `PUT /api/tasks/{task_id}/outline` 接受完整 `outline_json`
- [ ] `POST /api/tasks/{task_id}/outline/ai-edit` 触发基于当前大纲的 AI 修改并流式返回差异或全量（实现二选一并文档化）
- [ ] Typecheck passes

### US-021：大纲确认 API

**Description：** 作为用户，我需要确认大纲后进入正文阶段。

**Acceptance Criteria：**

- [ ] `POST /api/tasks/{task_id}/outline/confirm` 将状态推进到 `body`
- [ ] Typecheck passes

### US-022：智能体 3 正文生成（Markdown 流式）

**Description：** 作为用户，我需要 Markdown 正文流式展示。

**Acceptance Criteria：**

- [ ] 流式写入 `body_markdown` 并在完成时落库
- [ ] 输出为合法 Markdown 片段拼接（标题层级合理）
- [ ] Typecheck passes

### US-023：智能体 4 配图分析（结构化计划）

**Description：** 作为系统，我需要配图位置与检索关键词计划。

**Acceptance Criteria：**

- [ ] 输出 Pydantic 模型校验通过的 `ImagePlan`（含 `slots`：位置、query、建议 `strategy`）
- [ ] 计划持久化或与任务关联可查询
- [ ] Typecheck passes

### US-024：ImageSearchService 协议与策略选择器

**Description：** 作为开发者，我需要策略模式扩展配图来源。

**Acceptance Criteria：**

- [ ] 定义 `Protocol`/`ABC`：`ImageSearchService`
- [ ] `ImageServiceStrategy` 根据计划 slot 与 VIP 权限选择实现
- [ ] Typecheck passes

### US-025：Pexels 策略实现

**Description：** 作为用户，我需要真实场景类配图。

**Acceptance Criteria：**

- [ ] 从环境变量读取 `PEXELS_API_KEY`
- [ ] 返回可下载图片 URL 并走 COS 上传后写回占位符映射
- [ ] Typecheck passes

### US-026：Mermaid CLI 渲染策略

**Description：** 作为用户，我需要流程图类配图。

**Acceptance Criteria：**

- [ ] 调用 `mmdc` 或文档规定的 CLI，将 `.mmd` 渲染为 PNG/SVG 并上传 COS
- [ ] README 记录所需 CLI 版本与安装方式
- [ ] Typecheck passes

### US-027：Iconify 检索策略

**Description：** 作为用户，我需要图标类配图。

**Acceptance Criteria：**

- [ ] 调用 Iconify HTTP API 获取图标 SVG/URL（实现一种即可）
- [ ] SVG 经消毒后使用
- [ ] Typecheck passes

### US-028：表情包 Bing 图片搜索策略

**Description：** 作为用户，我需要轻松幽默类配图。

**Acceptance Criteria：**

- [ ] 从环境变量读取 Bing 搜索相关密钥或 endpoint（若未配置则优雅降级为占位错误码）
- [ ] 限制请求速率并记录失败原因
- [ ] Typecheck passes

### US-029：AI 生成 SVG 策略与消毒

**Description：** 作为用户，我需要概念示意图。

**Acceptance Criteria：**

- [ ] 通过 LLM 生成 SVG 字符串后经消毒移除 `script`/`on*` 事件
- [ ] 上传或以内联安全策略存储（实现路径文档化）
- [ ] Typecheck passes

### US-030：Gemini / Nano Banana 生图策略接口

**Description：** 作为 VIP 用户，我需要创意插画风配图。

**Acceptance Criteria：**

- [ ] 定义策略类与配置开关；未配置 API 时返回明确业务错误
- [ ] VIP 校验失败时拒绝调用
- [ ] Typecheck passes

### US-031：智能体 5 并行配图与占位符替换

**Description：** 作为系统，我需要并发控制与正文占位符替换。

**Acceptance Criteria：**

- [ ] 使用 `asyncio.Semaphore` 限制并发，数值来自配置
- [ ] 占位符采用统一双花括号格式 `{{IMAGE:...}}`（或文档规定格式）并可被单元测试覆盖替换
- [ ] Typecheck passes
- [ ] Tests pass

### US-032：文章列表与搜索 API

**Description：** 作为用户，我需要分页与筛选历史文章。

**Acceptance Criteria：**

- [ ] `GET /api/articles` 支持 `q`、`page`、`page_size`
- [ ] 仅返回当前用户数据
- [ ] Typecheck passes

### US-033：文章详情与导出 API

**Description：** 作为用户，我需要按 `taskId` 查看与导出。

**Acceptance Criteria：**

- [ ] `GET /api/articles/by-task/{task_id}` 返回完整图文数据
- [ ] `GET /api/articles/by-task/{task_id}/export?format=md|html` 至少支持 `md`
- [ ] Typecheck passes

### US-034：前端工程初始化（Vue3+Vite+TS）

**Description：** 作为开发者，我需要在 `frontend/` 下可构建前端。

**Acceptance Criteria：**

- [ ] `frontend/` 存在可 `npm install` / `pnpm install` 的工程
- [ ] `.env.example` 含 `VITE_API_BASE_URL`
- [ ] Typecheck passes（前端 `vue-tsc` 或项目约定）
- [ ] Verify in browser using dev-browser skill

### US-035：登录与注册页面

**Description：** 作为用户，我需要在浏览器完成注册登录。

**Acceptance Criteria：**

- [ ] 页面调用后端 `register`/`login` API
- [ ] 错误信息可读
- [ ] Typecheck passes
- [ ] Verify in browser using dev-browser skill

### US-036：路由守卫与全局状态

**Description：** 作为产品，我需要未登录用户不可访问创作与文章页。

**Acceptance Criteria：**

- [ ] 使用 Pinia 或等价方案存储会话用户
- [ ] `/create`、`/article/*` 需登录
- [ ] Typecheck passes
- [ ] Verify in browser using dev-browser skill

### US-037：创作页 `/create` 与 SSE

**Description：** 作为用户，我需要在创作页看到流式进度与打字机效果。

**Acceptance Criteria：**

- [ ] 输入选题创建任务并连接 SSE
- [ ] 对 `delta` 事件做打字机或增量渲染
- [ ] Typecheck passes
- [ ] Verify in browser using dev-browser skill

### US-038：文章列表页 `/article/list`

**Description：** 作为用户，我需要搜索与分页。

**Acceptance Criteria：**

- [ ] 列表与筛选调用 `GET /api/articles`
- [ ] 空态与加载态可辨
- [ ] Typecheck passes
- [ ] Verify in browser using dev-browser skill

### US-039：文章详情页 `/article/:taskId`

**Description：** 作为用户，我需要预览与导出。

**Acceptance Criteria：**

- [ ] 渲染 Markdown 与图片/COS URL
- [ ] 提供导出按钮触发下载
- [ ] Typecheck passes
- [ ] Verify in browser using dev-browser skill

### US-040：Stripe Checkout 创建会话 API

**Description：** 作为用户，我需要发起会员购买。

**Acceptance Criteria：**

- [ ] `POST /api/billing/checkout` 创建 Stripe Checkout Session 并返回 `url` 或客户端所需字段
- [ ] `STRIPE_SECRET_KEY` 等从环境变量读取
- [ ] Typecheck passes

### US-041：支付记录与 Webhook 幂等表

**Description：** 作为系统，我需要防止重复处理支付事件。

**Acceptance Criteria：**

- [ ] 迁移创建 `payments` 与 `stripe_events`（或单列 `stripe_event_id` 唯一约束）表结构文档化
- [ ] Webhook 处理函数在事务内插入事件 id，冲突则直接 200 返回幂等成功
- [ ] Typecheck passes
- [ ] Tests pass

### US-042：Stripe Webhook 验签与开通 VIP

**Description：** 作为付费用户，我需要在支付成功后获得 VIP。

**Acceptance Criteria：**

- [ ] `POST /api/billing/webhook` 使用 Stripe 官方签名验证
- [ ] 校验通过后更新用户 `vip_tier` 与配额字段
- [ ] Typecheck passes

### US-043：前端会员页

**Description：** 作为用户，我需要看到权益并跳转支付。

**Acceptance Criteria：**

- [ ] 页面展示权益与按钮跳转 Checkout
- [ ] 返回站点后状态可刷新显示（轮询或简单重新拉取用户）
- [ ] Typecheck passes
- [ ] Verify in browser using dev-browser skill

### US-044：智能体执行日志表与装饰器

**Description：** 作为运营，我需要每次智能体调用的耗时与结果。

**Acceptance Criteria：**

- [ ] 迁移创建 `agent_run_logs` 表字段齐全（`task_id`、`agent`、`started_at`、`ended_at`、`status`、`error`）
- [ ] 提供 `@agent_logged` 装饰器自动写入
- [ ] Typecheck passes

### US-045：管理统计 API 与 ECharts 页面

**Description：** 作为管理员，我需要图表查看创作量与成功率。

**Acceptance Criteria：**

- [ ] `GET /api/admin/stats` 返回聚合 JSON（总量、成功失败计数、耗时分位数可简化实现）
- [ ] 前端管理页使用 ECharts 渲染上述数据（需简单鉴权：管理员角色或环境开关，文档化）
- [ ] Typecheck passes
- [ ] Verify in browser using dev-browser skill

---

## 与 Ralph 的衔接

- 执行任务清单以 [`scripts/ralph/prd.json`](../scripts/ralph/prd.json) 为准（由本 PRD 转换生成；根目录 `prd.json` 可与该文件保持同步）。
- 建议分支名：`ralph/ai-article-collaboration`（与 `prd.json.branchName` 一致）。
