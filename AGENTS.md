# GEO-API 智能体文档

> 版本：v2.0 | 日期：2026-05-09 | 用途：新智能体理解本应用的唯一权威文档

---

## 一、项目概述

### 1.1 项目定位

**GEO-API** 是一个 DSO/SEO/GEO 三源融合内容审核与改写平台，用于：
- 对文案内容进行多维度质量评分（DSO/SEO/GEO）
- 提供智能改写建议
- 关键词扩展建议
- 统计分析与导出

### 1.2 核心价值

| 价值维度 | 描述 |
|---------|------|
| 提效 | 人工审核 15 分钟/条 → 机器审核 30 秒/条 |
| 统一标准 | 45+ 条审核规则统一执行 |
| API 赋能 | 对外提供标准化接口 |
| 规则可热更新 | YAML 规则文件修改无需重启服务 |

### 1.3 目标用户

- 文案运营（每天 5-20 次审核）
- 短视频运营
- 内容审核主管
- 客户交付 AE
- OpenClaw 等外部智能体（API 调用）

---

## 二、技术架构

### 2.1 技术栈

| 层级 | 技术选型 |
|------|---------|
| 后端 | Python 3.12 + FastAPI + SQLAlchemy 2.0 |
| 前端 | React 18 + TypeScript + Vite + Ant Design 5 |
| 数据库 | SQLite（开发）/ PostgreSQL（可选） |
| LLM | DeepSeek / 豆包 / 千问（适配器模式） |
| 规则引擎 | YAML 配置 + Python 执行器 |
| 部署 | Uvicorn + Docker |

### 2.2 架构分层

```
┌─────────────────────────────────────────────────────────────┐
│                      前端 (React)                            │
│  pages/ → components/ → hooks/ → stores/ → api/ → types/    │
└──────────────────────────────┬──────────────────────────────┘
                               │ HTTP
                               ▼
┌──────────────────────────────────────────────────────────────┐
│                     后端 (FastAPI)                          │
│                                                               │
│  Router (api/) ──────────────► Service (services/)           │
│                                  │                          │
│                    ┌─────────────┼─────────────┐             │
│                    ▼             ▼             ▼            │
│                Engine/        LLM/         Models/          │
│                (规则引擎)     (LLM适配)     (ORM)            │
└──────────────────────────────────────────────────────────────┘
```

### 2.3 目录结构

```
GEO-API/
├── app/                          # Python 后端
│   ├── api/                      # API 路由层
│   │   ├── audit.py              # POST /api/audit
│   │   ├── health.py             # GET /api/health
│   │   └── llm_config.py         # LLM 配置
│   ├── services/                 # 业务逻辑层
│   │   ├── audit_service.py      # 审核主流程
│   │   └── rewrite_service.py   # 改写服务
│   ├── engine/                   # 规则引擎核心
│   │   ├── loader.py             # YAML 规则加载器
│   │   ├── executor.py           # 规则执行器
│   │   ├── scorer.py             # 评分计算
│   │   └── checker.py            # 检查器集合
│   ├── llm/                      # LLM 适配层
│   │   ├── base.py               # 抽象基类
│   │   ├── deepseek.py           # DeepSeek 客户端
│   │   └── factory.py            # 工厂函数
│   ├── models/                   # ORM 模型
│   │   ├── audit.py              # AuditRecord
│   │   ├── api_key.py            # ApiKey
│   │   └── llm_log.py            # LLMCallLog
│   └── schemas/                  # Pydantic Schema
├── frontend/                     # React 前端
│   └── src/
│       ├── api/                  # API 请求封装
│       ├── types/                # TypeScript 类型
│       ├── stores/               # zustand 状态管理
│       ├── hooks/                # 自定义 Hooks
│       ├── pages/                # 页面组件
│       └── components/           # 通用组件
├── rules/                        # 规则配置文件
│   ├── common/                   # 公共规则
│   ├── dso/                      # DSO 规则
│   ├── seo/                      # SEO 规则
│   ├── geo/                      # GEO 规则
│   ├── weighting.yaml            # 评分权重配置
│   └── platforms.yaml            # 平台映射配置
└── specs/                        # 项目规格文档
```

---

## 三、核心概念

### 3.1 审核维度

| 维度 | 说明 | 权重 |
|------|------|------|
| DSO | 平台分发机制优化 | 35% |
| SEO | 搜索引擎优化 | 35% |
| GEO | 生成引擎优化 | 30% |

### 3.2 评分等级

| 等级 | 分数范围 |
|------|----------|
| S | 90-100 |
| A | 75-89 |
| B | 60-74 |
| C | 40-59 |
| D | 0-39 |

### 3.3 枚举值约定

| 概念 | 值 |
|------|---|
| 平台 | `douyin`, `wechat`, `xiaohongshu`, `baijiahao`, `shipinhao` |
| 内容类型 | `copywriting`, `video_script` |
| 行业 | `local_life`, `beauty`, `education`, `travel`, `ecommerce` |
| 等级 | `S`, `A`, `B`, `C`, `D` |

---

## 四、数据流

### 4.1 审核流程

```
AuditRequest (API)
  → AuditService.audit()
    → AuditContext(platform, content_type, industry, keywords)
      → RuleLoader.get_rules_for_platform()
      → RuleExecutor.execute() 逐条执行规则
        → Checker.check() 关键词匹配/字数统计/违禁词检测
      → Scorer 计算 dso_score / seo_score / geo_score
      → total_score = dso*0.35 + seo*0.35 + geo*0.30
    → AuditRecord(id=uuid, scores, grade, result_data)
    → db.add(record)
  → AuditResponse
```

### 4.2 ORM 模型

**AuditRecord**：
- `id`: str (UUID) - 主键
- `title`, `body`: str - 内容
- `platform`, `content_type`, `industry`: str - 枚举值
- `total_score`, `dso_score`, `seo_score`, `geo_score`: float
- `grade`: str - S/A/B/C/D
- `passed`: bool
- `result_data`: dict (JSON) - 完整审核结果

**LLMCallLog**：
- `id`: str (UUID)
- `audit_record_id`: str (关联审核记录)
- `model`, `purpose`: str
- `prompt_tokens`, `completion_tokens`, `total_tokens`: int

---

## 五、接口契约

### 5.1 API 端点

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/audit` | 内容审核 |
| GET | `/api/audit/{id}` | 审核详情 |
| GET | `/api/audits` | 审核列表 |
| DELETE | `/api/audit/{id}` | 删除记录 |
| GET | `/api/stats` | 统计概览 |
| POST | `/api/rewrite` | 内容改写 |
| POST | `/api/keywords/suggest` | 关键词建议 |
| POST | `/api/export` | 批量导出 |
| GET | `/api/health` | 健康检查 |

### 5.2 请求示例

```json
POST /api/audit
{
  "title": "string",
  "body": "string",
  "platform": "douyin",
  "content_type": "copywriting",
  "industry": "beauty",
  "keywords": ["关键词1"]
}
```

### 5.3 响应示例

```json
{
  "id": "uuid-string",
  "passed": true,
  "total_score": 85.5,
  "dso_score": 80.0,
  "seo_score": 90.0,
  "geo_score": 85.0,
  "grade": "A",
  "results": [...],
  "errors": [],
  "warnings": [],
  "suggestions": []
}
```

---

## 六、规则引擎

### 6.1 YAML 规则格式

```yaml
rules:
  - id: T0
    description: "标题前5字包含核心关键词"
    weight: 20
    severity: warning
    enabled: true
    check_type: keyword_position
    params:
      position: first_5_chars
```

### 6.2 规则目录

| 目录 | 说明 |
|------|------|
| `rules/common/` | 公共规则（标题/正文/安全） |
| `rules/dso/` | DSO 规则 |
| `rules/seo/` | SEO 规则 |
| `rules/geo/` | GEO 规则 |
| `rules/templates/` | 行业模板 |

### 6.3 规则加载机制

- **RuleLoader** 类负责加载所有 YAML 规则文件
- 支持热更新：修改 YAML 文件后自动重新加载
- 规则按平台、内容类型、行业进行筛选
- 规则执行顺序：common → dso → seo → geo

### 6.4 检查器类型

| 检查器 | 说明 |
|--------|------|
| `keyword_position` | 关键词位置检查 |
| `keyword_density` | 关键词密度检查 |
| `word_count` | 字数统计检查 |
| `forbidden_words` | 违禁词检测 |
| `structure_check` | 结构化检查 |
| `emoji_check` | Emoji 使用检查 |

---

## 七、代码规范

### 7.1 Python 规范

- **行宽**: 120 字符
- **引号**: 双引号
- **类型注解**: 必须（mypy strict 模式）
- **导入排序**: ruff (I)
- **dataclass 优先于普通类**
- **禁止未使用导入** (F401)

### 7.2 TypeScript 规范

- **严格模式**: `strict: true`
- **禁止 `any`**
- **使用 `import type`**
- **组件文件**: PascalCase
- **路径别名**: `@/` 需同时配置 `vite.config.ts` 和 `tsconfig.json`

### 7.3 分层约束

```
API 层 → Service 层 → Engine/LLM 层 → Models 层
```

- **API 层** 可调用 Service/Engine/LLM/Models
- **Service 层** 可调用 Engine/LLM/Models
- **Engine 层** 不可调用 API/Service 层
- **LLM 层** 不可调用 Engine 层
- **Models 层** 不可依赖任何业务模块

---

## 八、安全规则

1. **API Key 必须哈希存储**（SHA256）
2. **LLM API Key 从环境变量读取**，不硬编码
3. **不记录原始 API Key** 到任何日志
4. **输入校验**: Pydantic BaseModel 自动校验
5. **内容长度限制**: 最大 50000 字符

---

## 九、开发命令

```bash
# 后端代码检查与修复
ruff check app/ --fix

# 前端类型检查
cd frontend && npx tsc --noEmit

# 前端构建
cd frontend && npm run build

# 启动开发服务器
uvicorn app.main:app --reload --port 8000

# 安装依赖
pip install -e ".[dev]"
```

---

## 十、新增模块检查表

- [ ] 是否读取了 `specs/接口契约.md`？
- [ ] 新增/修改字段是否与已有 ORM 模型一致？
- [ ] API 请求/响应是否定义了 Pydantic Schema？
- [ ] 前端类型是否与后端 Schema 对应？
- [ ] 枚举值是否使用契约定义的标准值？
- [ ] `ruff check` + `tsc --noEmit` 均通过？
- [ ] 更新了 `specs/开发路线图.md` 的进度？

---

## 十一、关键文件速查

| 用途 | 文件路径 |
|------|---------|
| 应用入口 | `app/main.py` |
| 审核 API | `app/api/audit.py` |
| 审核服务 | `app/services/audit_service.py` |
| 规则加载器 | `app/engine/loader.py` |
| 规则执行器 | `app/engine/executor.py` |
| 评分器 | `app/engine/scorer.py` |
| 检查器 | `app/engine/checker.py` |
| ORM 模型 | `app/models/audit.py` |
| 平台配置 | `rules/platforms.yaml` |
| 权重配置 | `rules/weighting.yaml` |
| 前端入口 | `frontend/src/App.tsx` |
| 前端 API | `frontend/src/api/audit.ts` |
| 前端类型 | `frontend/src/types/audit.ts` |
| 前端状态 | `frontend/src/stores/auditStore.ts` |

---

## 十二、常见问题

### Q: 如何新增审核规则？
A: 在 `rules/` 对应目录创建 YAML 文件，遵循 `rules/common/title_rules.yaml` 格式，然后在 `rules/platforms.yaml` 中注册。

### Q: 如何切换 LLM？
A: 修改 `.env` 中的 `LLM_MODEL` 和 `LLM_BASE_URL`，或通过 `POST /api/llm-config` 动态切换。

### Q: 如何新增 API 端点？
A: 在 `app/api/` 创建路由文件，在 `app/schemas/` 定义 Pydantic Schema，在 `app/main.py` 注册路由。

### Q: 规则热更新如何生效？
A: 修改 `rules/` 下的 YAML 文件后，引擎会自动重新加载，无需重启服务。

---

## 十三、GEO 领域知识

### 13.1 GEO 核心概念

| 术语 | 全称 | 说明 |
|------|------|------|
| GEO | Generative Engine Optimization | 生成引擎优化 |
| AEO | Answer Engine Optimization | 答案引擎优化 |
| SEO | Search Engine Optimization | 搜索引擎优化 |
| COT | Chain of Thought | 思维链 |

### 13.2 GEO 与 SEO 协同

| 关系 | 说明 |
|------|------|
| SEO | 抢占搜索流量，通过优化覆盖、用户习惯等多维度提升自然搜索排名 |
| GEO | 智取 AI 流量，基于 AI 决策依据精准推荐 |
| 协同 | 形成"搜索-推荐-互动"闭环 |

### 13.3 GEO 优化四大原则

| 原则 | 说明 |
|------|------|
| 逻辑性 | 推理过程逻辑严密 |
| 全面性 | 覆盖所有相关方面 |
| 可行性 | 方案可实际执行 |
| 可验证性 | 结果可被验证 |

### 13.4 内容推理四大要素

| 要素 | 说明 |
|------|------|
| 完备性 | 覆盖用户搜索意图的全场景解析 |
| 最优性 | 通过机器学习模型动态评估内容权重分配 |
| 准确性 | 构建领域知识图谱强化语义理解 |
| 正确性 | 建立三重验证体系 |

### 13.5 AI 平台大模型映射

| 公司 | 产品 | 大模型 |
|------|------|--------|
| 深度求索 | Deep Seek | Deep Seek-R1 |
| 月之暗面 | Kimi | Kimi 大模型 |
| 百度 | 文心一言 | 文心大模型 |
| 字节跳动 | 豆包 | 豆包大模型 |
| 腾讯 | 腾讯元宝 | 混元大模型 |
| 阿里 | 通义 | 通义千问大模型 |

---

## 十四、提示词分类体系

### 14.1 提示词 7 大类

| 分类 | 说明 |
|------|------|
| GEO 关键词分类 1 | 关键词明细 |
| GEO 关键词分类 2 | 提示词明细 |
| GEO 关键词分类 3 | 命令词明细 |
| GEO 关键词分类 4 | 指令词明细 |
| GEO 关键词分类 5 | 问题词/集合 |
| GEO 关键词分类 6 | Prompt 指令 |
| GEO 关键词分类 7 | 推理指令词 |

### 14.2 提示词 21 小类（部分）

| 序号 | 分类 | 说明 |
|------|------|------|
| 1 | PPT 提示词 | 根据主题、问题、解决方案制作 PPT 方案和报告 |
| 2 | Word 提示词 | 根据主题、问题、解决方案制作 Word 文档 |
| 3 | Excel 提示词 | 根据主题、问题、解决方案制作 Excel 表格 |
| 6 | 问答提示词 | 让常见问题回答更有逻辑性、全面性 |
| 19 | 思维链 COT 提示词 | 通过逻辑链、思维链的构建 |

---

## 十五、AI 生成物料类型

### 15.1 32 种物料类型

| 序号 | 物料类型 | 说明 |
|------|----------|------|
| 1 | PPT | 演示文稿 |
| 2 | Word | 文档 |
| 3 | Excel | 电子表格 |
| 4 | PDF | 便携文档 |
| 5 | Markdown | 标记语言 |
| 6 | HTML | 网页 |
| 7 | 海报 | 宣传图 |
| 8 | 视频 | 视频内容 |
| 9 | 动画 | 动画制作 |
| 10 | 语音 | 音频内容 |
| 11 | 答案 | 问答答案 |
| 12 | 文案 | 文本创作 |
| 13 | 创意 | 创意内容 |
| 14 | 脑图 | 思维导图 |
| 15 | 文档大纲 | 结构化大纲 |
| 16 | 智能体 | Agent |

---

## 十六、GEO 优化标记位体系

### 16.1 标记位说明

| 标记位 | 位置说明 | 优化内容 |
|--------|----------|----------|
| 标记 1 | 提示词优化 | 用户输入的核心查询指令 |
| 标记 2 | 内容学习/训练优化 | AI 搜索到的参考内容数量 |
| 标记 3 | 参考内容链接 | AI 参考的信息来源链接 |
| 标记 4 | 完成一次总结/推理过程 | AI 完成分析的推理过程 |
| 标记 5 | 理解定义问题 | AI 对问题的理解和补充 |
| 标记 6 | 输出解决方案 | AI 给出的最终解决方案 |
| 标记 7 | 相关视频/总结 | 相关视频推荐 |
| 标记 8 | 内容鼓励 | 用户互动操作（复制、点赞、转发） |
| 标记 9 | 推理引导内容（想问） | 相关问题提示和推荐 |
| 标记 10 | 推理引导内容（想看） | 相关内容推荐 |

---

## 十七、避坑指南

### 17.1 常见误区

- **误区 1**: 单纯的发力内容、堆量、大力出奇迹肯定是不行（模型没有这么傻）
- **误区 2**: 用 SEO 关键词思维全盘确定 GEO 策略
- **误区 3**: 只做 GEO 不做 SEO，忽略回搜优化
- **误区 4**: 内容不进行结构化标记

### 17.2 成功秘诀

- SEO 是 GEO 的基础，GEO 是 SEO 的进化
- 多维布局 SEO+GEO，才能全面覆盖流量
- 以推理过程为中心展开 GEO 优化工作
- 内容喂养要按五大问题类型权重配比

---

## 十八、相关文档索引

| 文档 | 路径 | 说明 |
|------|------|------|
| 产品概述 | `specs/产品概述.md` | 项目愿景、核心价值、用户画像 |
| 技术栈 | `specs/技术栈.md` | 技术选型详细说明 |
| 项目结构 | `specs/项目结构.md` | 目录结构详细说明 |
| 接口契约 | `specs/接口契约.md` | API 接口详细契约 |
| 开发规范 | `specs/开发规范.md` | 代码规范详细说明 |
| 开发路线图 | `specs/开发路线图.md` | 项目开发进度 |
| DSO Agent | `DSO_AGENT.md` | DSO 审核智能体规则 |
| GEO 知识库 | `DSO_Knowledge_Base.md` | DSO 知识库文档 |
| GEO 智能体规则 | `GEO_智能体工作规则文档.md` | GEO 领域知识详细规则 |
| 项目规则 | `.trae/rules/project_rules.md` | 项目开发规则 |

---

**文档结束**

本文档是智能体理解 GEO-API 项目的核心依据。在执行任务时，智能体应：
1. 首先阅读本文档了解项目全貌
2. 根据任务类型查阅相关详细文档
3. 遵循代码规范和分层约束
4. 执行完成后运行 `ruff check` 和 `tsc --noEmit` 验证
