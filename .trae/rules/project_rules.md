# GEO-API 项目规则

## 开发命令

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

## 架构约束

1. **目录依赖方向**: API → Service → Engine/LLM → Models → Config/DB（不可反向依赖）
2. **引擎层不可导入 API/Service 层**
3. **LLM 模块不可导入 Engine 模块**
4. **所有枚举值使用 `StrEnum`**（Python 3.11+ `enum.StrEnum`）
5. **ORM 主键统一使用 `str` 类型（UUID）**，不使用 `int` 自增
6. **API 响应必须使用 Pydantic Schema**，不得返回裸 dict

## 接口契约

### Rule YAML ↔ Loader
- YAML 顶层键必须为 `rules:`，内容是数组
- 每个规则必有 `id`, `description`, `weight` 字段
- 平台映射键名: `display_name`, `rule_sets`, `content_types`, `industries`
- 权重配置键名: `weights: {dso, seo, geo}`, `severity_multipliers`

### ORM ↔ Service
- **AuditRecord**: id=str(UUID), title, body, platform, content_type, industry, keywords, total_score, dso_score, seo_score, geo_score, grade, passed, result_data, version, parent_id, rewrite_id
- **LLMCallLog**: id=str(UUID), audit_record_id, model, prompt_tokens, completion_tokens, total_tokens, purpose(必填), prompt_snippet, response_snippet

### 枚举值统一

| 概念 | 后端值 | 前端值 |
|------|-------|--------|
| 平台 | `douyin`, `wechat`, `xiaohongshu`, `baijiahao`, `shipinhao` | 同后端 |
| 内容类型 | `copywriting`, `video_script` | `copywriting`, `video_script` |
| 行业 | `local_life`, `beauty`, `education`, `travel`, `ecommerce` | 同后端 |
| 等级 | `S`, `A`, `B`, `C`, `D` | `S`, `A`, `B`, `C`, `D` |

### API 端点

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

## 代码风格

### Python
- 行宽: 120 字符
- 引号: 双引号
- 类型注解: 必须（mypy strict 模式）
- 导入排序: ruff (I)
- 禁止未使用导入 (F401)
- dataclass 优先于普通类

### TypeScript/React
- 类型定义放在 `types/` 目录，全局共享
- API 调用通过 `api/` 目录的统一函数，组件内不直接调 axios
- 状态管理用 zustand，禁止 props drilling 超过 3 层
- 组件文件名用 PascalCase
- **Vite 路径别名**: 使用 `@/` 前缀时，需同时配置 `vite.config.ts` 的 `resolve.alias` 和 `tsconfig.json` 的 `paths`

## 安全规则

1. **API Key 必须哈希存储**（SHA256）
2. **LLM API Key 从环境变量读取**，不硬编码
3. **CORS 已配置**，开发阶段 `allow_origins=["*"]`
4. **不记录原始 API Key** 到任何日志

## 新增模块检查表

- [ ] 是否读取了 `specs/接口契约.md`？
- [ ] 新增/修改字段是否与已有 ORM 模型一致？
- [ ] API 请求/响应是否定义了 Pydantic Schema？
- [ ] 前端类型是否与后端 Schema 对应？
- [ ] 枚举值是否使用契约定义的标准值？
- [ ] `ruff check` + `tsc --noEmit` 均通过？
- [ ] 更新了 `specs/开发路线图.md` 的进度？
