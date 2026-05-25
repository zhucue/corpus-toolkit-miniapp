# 技术选型文档

## 1. 总体架构

```
┌───────────────────┐         HTTPS         ┌─────────────────────────┐
│  微信小程序客户端   │ ◄──────────────────► │    腾讯云服务器           │
│  uni-app Vue3+TS  │                       │                         │
│                   │                       │  ┌───────────────────┐  │
│  编译目标:        │                       │  │  Nginx (反代+SSL)  │  │
│  mp-weixin        │                       │  └─────────┬─────────┘  │
└───────────────────┘                       │            │            │
                                            │  ┌─────────▼─────────┐  │
                                            │  │  FastAPI (Python)  │  │
                                            │  │  业务逻辑 + NLP    │  │
                                            │  └─────────┬─────────┘  │
                                            │            │            │
                                            │  ┌─────────▼─────────┐  │
                                            │  │  PostgreSQL / Redis│  │
                                            │  └───────────────────┘  │
                                            └─────────────────────────┘
```

## 2. 前端技术栈

| 层级 | 选型 | 版本 | 理由 |
|------|------|------|------|
| 框架 | uni-app | 3.x (Vue3) | 基于Vue3，可编译为微信小程序；社区活跃，文档完善 |
| 语言 | TypeScript | 5.4+ | strict模式，类型安全 |
| 状态管理 | Pinia | 2.x | 官方推荐，TS原生支持，轻量 |
| 构建工具 | Vite | 5.x | uni-app 3.x 默认构建工具，快速 |
| HTTP客户端 | uni.request 封装 | — | 小程序环境限制，不能用axios |
| UI组件库 | uv-ui | 2.x | 适配uni-app Vue3，组件齐全 |
| 图表 | ucharts / ECharts | — | 词频柱状图、雷达图等可视化 |
| CSS方案 | UnoCSS | — | 原子化CSS，减少包体积 |

### 前端关键决策

**为什么用 uni-app 而不是原生小程序？**
- Vue3 + TS 开发体验远优于 WXML + WXS
- 后续可零成本扩展到 H5、App
- 组件生态更丰富
- AI 对 Vue 代码的理解和生成能力强于小程序原生语法

**为什么不用 Taro？**
- Taro 对 React 生态更友好，用户指定了 Vue
- uni-app 在国内微信小程序生态中文档和案例更多

## 3. 后端技术栈

| 层级 | 选型 | 版本 | 理由 |
|------|------|------|------|
| 语言 | Python | 3.11+ | NLP生态最强，jieba/nltk/spacy原生支持 |
| Web框架 | FastAPI | 0.110+ | 异步、自带类型校验(Pydantic)、自动生成OpenAPI文档 |
| 数据校验 | Pydantic | 2.x | 与FastAPI深度集成，请求/响应模型强类型 |
| ASGI服务器 | Uvicorn | 0.29+ | 高性能异步服务器，生产环境配合Gunicorn |
| 数据库 | PostgreSQL | 16+ | 成熟稳定，JSON字段支持好，全文检索能力强 |
| ORM | SQLAlchemy | 2.x | 异步支持(asyncpg)，类型提示完善 |
| 缓存 | Redis | 7.x | 配额计数、会话管理、热点资源缓存 |
| 中文分词 | jieba | 0.42+ | 最成熟的Python中文分词库 |
| 英文NLP | NLTK | 3.8+ | 分词、词形还原、停用词，学术标准 |
| 文件上传解析 | python-multipart + PyMuPDF + openpyxl + charset-normalizer | — | 接收 multipart 上传，解析 PDF/TXT/Excel 为纯文本 |
| 任务队列 | — | — | 首期不需要，文本量小同步处理即可 |
| 日志 | loguru | 0.7+ | 比标准logging更简洁，结构化日志 |
| 测试 | pytest | 8.x | Python标准测试框架 |
| 代码质量 | ruff | 0.4+ | 替代flake8+isort+black，极快 |
| 类型检查 | pyright | — | 严格模式，与VSCode集成好 |

### 后端关键决策

**为什么用 FastAPI 而不是 Flask/Django？**
- FastAPI 原生支持 async/await，适合IO密集型（数据库查询、资源加载）
- Pydantic 模型 = 请求校验 + 响应序列化 + OpenAPI文档，一次定义三处使用
- 自动生成的 /docs 页面方便前后端联调
- 性能优于 Flask，轻量于 Django
- 符合开发规范"类型安全"要求

**为什么用 PostgreSQL 而不是 MongoDB？**
- 资源元数据、用户、配额等数据关系明确，适合关系型
- PostgreSQL 的 JSONB 字段兼顾灵活性（存分析配置、结果meta）
- 全文检索能力（pg_trgm + ts_vector）可直接支持句库搜索，不需要额外引入ES
- 事务支持更强（配额扣减需要原子操作）

**为什么不用 MongoDB？**
- 之前架构用MongoDB是因为微信云开发只提供MongoDB
- 独立部署后没有这个限制
- 本项目数据模型偏结构化，关系型更合适

**为什么 jieba 而不是其他分词方案？**
- Python原生，无需编译C++扩展（之前nodejieba的问题不存在了）
- 支持自定义词典（学术术语扩展）
- 社区最大，训练数据最多
- 后续可平滑升级到 pkuseg 或 LAC 获得更高精度

## 4. 部署与运维

| 层级 | 选型 | 理由 |
|------|------|------|
| 服务器 | 腾讯云CVM | 已有资源 |
| 反向代理 | Nginx | SSL终止、静态资源、请求转发 |
| 进程管理 | systemd + Gunicorn | 生产级进程管理，自动重启 |
| 容器化 | Docker + docker-compose | 环境隔离，一键部署，方便回滚 |
| SSL证书 | Let's Encrypt (certbot) | 免费，自动续期 |
| 域名 | 需备案域名 | 微信小程序要求后端域名已ICP备案 |
| 监控 | 腾讯云监控 + 应用内日志 | 首期够用，不引入额外监控栈 |
| 备份 | pg_dump 定时任务 | 每日备份数据库到对象存储 |

### 部署架构

```
腾讯云CVM
├── Docker
│   ├── nginx (端口443/80)
│   │   ├── SSL终止
│   │   ├── /api/* → fastapi:8000
│   │   └── 静态资源（资源文件等）
│   ├── fastapi (端口8000)
│   │   ├── Gunicorn + Uvicorn workers
│   │   └── 挂载: 资源数据卷
│   ├── postgres (端口5432)
│   │   └── 数据卷持久化
│   └── redis (端口6379)
│       └── 配额计数 + 会话缓存
└── certbot (SSL证书自动续期)
```

### 微信小程序后端要求

| 要求 | 解决方案 |
|------|----------|
| HTTPS | Nginx + Let's Encrypt |
| 域名备案 | 使用已备案域名或新备案 |
| 域名白名单 | 小程序后台配置 request 合法域名 |
| 不支持IP直连 | 必须通过域名访问 |

## 5. 数据库设计概要

| 表 | 用途 | 关键字段 |
|----|------|----------|
| users | 用户信息 | openid, tier, tier_expiry, created_at |
| quotas | 配额记录 | user_id, date, analysis_used, query_used |
| resources | 资源元数据 | id, category, language, version, authority, citation, status |
| analysis_profiles | 分析模板 | id, name, language, resources_config, is_default |
| sentences | 学术句库 | id, text, section, functions, source_type, source_label |
| analysis_logs | 分析日志 | user_id, action, config_snapshot, input_summary, created_at |
| orders | 支付订单 | user_id, tier, amount, status, wx_transaction_id |

### 索引策略

- sentences: GIN索引(functions) + pg_trgm索引(text) 支持模糊搜索
- quotas: (user_id, date) 唯一索引，配额查询O(1)
- resources: (category, language, status) 复合索引
- analysis_logs: (user_id, created_at) 用于历史查询

## 6. 前后端通信

| 项目 | 方案 |
|------|------|
| 协议 | HTTPS (TLS 1.2+) |
| 数据格式 | JSON |
| 认证 | 微信登录code → 后端换取openid → 签发JWT |
| Token传递 | Authorization: Bearer {jwt} |
| API版本 | URL前缀 /api/v1/ |
| 错误处理 | HTTP 200 + 业务状态码（网关正常但业务异常时） |
| 超时 | 小程序端30秒，后端处理限制15秒 |

### 认证流程

```
小程序                          后端                         微信服务器
  │                              │                              │
  │── wx.login() ──────────────► │                              │
  │   获取临时code               │                              │
  │                              │── code2Session ─────────────►│
  │                              │   (appid+secret+code)        │
  │                              │◄── openid + session_key ─────│
  │                              │                              │
  │                              │── 生成JWT(openid为payload) ──│
  │◄── 返回JWT ─────────────────│                              │
  │                              │                              │
  │── 后续请求携带JWT ──────────►│                              │
  │   Authorization: Bearer xxx  │── 验证JWT签名 ──────────────►│
  │                              │   提取openid                 │
```

## 7. NLP处理方案

| 任务 | 库 | 说明 |
|------|-----|------|
| 中文分词 | jieba | 精确模式，支持自定义词典 |
| 英文分词 | NLTK punkt_tokenize | 学术标准 |
| 英文词形还原 | NLTK WordNetLemmatizer | 基于WordNet |
| 停用词 | 自管理（数据库存储） | 多套词表按资源ID加载 |
| 词频统计 | collections.Counter | 标准库，性能足够 |
| TTR/STTR/MTLD | 自实现 | 算法简单，无需外部库 |
| 对数似然比 | 自实现(math.log) | Dunning 1993公式，几行代码 |
| 文本清洗 | re + 自定义规则引擎 | 规则可配置，按资源ID加载 |
| 文件转文本 | PyMuPDF + openpyxl + charset-normalizer | 上传文件只抽取纯文本，不做业务持久化保存 |

### 性能预估

| 操作 | 5000字文本 | 20000字文本 |
|------|-----------|-------------|
| jieba分词 | ~50ms | ~200ms |
| 词频统计 | ~5ms | ~20ms |
| TTR计算 | ~2ms | ~10ms |
| LL计算(批量) | ~100ms | ~400ms |
| 总响应(含网络) | <500ms | <1s |

Python处理NLP任务性能完全够用，不需要异步或队列。

## 8. 资源管理方案

资源数据（词表、规则集等）的存储策略：

| 资源类型 | 存储位置 | 加载方式 |
|----------|----------|----------|
| 停用词表 | 数据库 resources_data 表 | 启动时加载到内存，Redis缓存 |
| 分词词典 | 文件系统 /data/dicts/ | jieba.load_userdict() 启动时加载 |
| 清洗规则 | 数据库 cleaning_rules 表 | 按需查询，Redis缓存 |
| 频率参考 | 文件系统 /data/freq/ | 启动时加载为dict，内存常驻 |
| 评级标准 | 数据库 rating_standards 表 | 启动时加载 |
| 句库数据 | 数据库 sentences 表 | 按需查询（有索引） |

### 资源加载策略

```
应用启动
    │
    ├── 加载所有分词词典到jieba
    ├── 加载所有停用词表到内存dict
    ├── 加载频率参考表到内存dict
    ├── 加载评级标准到内存
    └── 清洗规则和句库按需从DB查询（Redis缓存）
```

内存占用预估：停用词(~1MB) + 频率表(~50MB) + 词典(~30MB) ≈ 80MB，对服务器无压力。

## 9. 项目结构（目标）

```
corpus-toolkit-miniapp/
├── docs/                          # 项目文档
├── frontend/                      # 小程序前端
│   ├── src/
│   │   ├── pages/                 # 页面
│   │   ├── components/            # 组件
│   │   ├── composables/           # 组合式函数
│   │   ├── stores/                # Pinia stores
│   │   ├── services/              # API调用层
│   │   ├── types/                 # 前端类型
│   │   └── utils/                 # 工具函数
│   ├── package.json
│   ├── tsconfig.json
│   └── vite.config.ts
├── backend/                       # Python后端
│   ├── app/
│   │   ├── main.py                # FastAPI入口
│   │   ├── api/                   # 路由层
│   │   │   ├── v1/
│   │   │   │   ├── analyses.py    # 分析接口
│   │   │   │   ├── resources.py   # 资源接口
│   │   │   │   ├── sentences.py   # 句库接口
│   │   │   │   ├── auth.py        # 鉴权接口
│   │   │   │   └── payment.py     # 支付接口
│   │   │   └── deps.py            # 依赖注入(鉴权、配额)
│   │   ├── core/                  # 核心配置
│   │   │   ├── config.py          # 环境变量配置
│   │   │   ├── security.py        # JWT签发/验证
│   │   │   └── exceptions.py      # 业务异常定义
│   │   ├── models/                # SQLAlchemy模型
│   │   ├── schemas/               # Pydantic模型(请求/响应)
│   │   ├── services/              # 业务逻辑层
│   │   │   ├── analysis/          # 分析服务
│   │   │   │   ├── wordfreq.py
│   │   │   │   ├── ttr.py
│   │   │   │   ├── log_likelihood.py
│   │   │   │   └── cleaner.py
│   │   │   ├── resource_loader.py # 资源加载
│   │   │   └── quota.py           # 配额管理
│   │   └── nlp/                   # NLP工具层
│   │       ├── tokenizer.py       # 分词器(provider模式)
│   │       ├── stopwords.py       # 停用词加载
│   │       └── lemmatizer.py      # 词形还原
│   ├── data/                      # 资源数据文件
│   │   ├── dicts/                 # 分词词典
│   │   ├── freq/                  # 频率表
│   │   └── stopwords/             # 停用词表文件
│   ├── migrations/                # Alembic数据库迁移
│   ├── tests/
│   ├── pyproject.toml
│   ├── Dockerfile
│   └── .env.example
├── deploy/                        # 部署配置
│   ├── docker-compose.yml
│   ├── nginx.conf
│   └── .env.production
├── shared/                        # 前后端共享定义(文档性质)
│   └── api-contract.ts            # 接口类型定义(前端引用)
└── CLAUDE.md
```

## 10. 开发环境要求

| 工具 | 版本 | 用途 |
|------|------|------|
| Node.js | 18+ | 前端构建 |
| pnpm | 8+ | 前端包管理 |
| Python | 3.11+ | 后端运行 |
| uv | 最新 | Python包管理(替代pip/poetry，极快) |
| Docker | 24+ | 本地开发环境 + 部署 |
| 微信开发者工具 | 最新 | 小程序预览和调试 |
| VSCode | 最新 | IDE |

### VSCode 推荐扩展

- Vue - Official (前端)
- Python + Pylance (后端)
- Docker
- REST Client (接口调试)

## 11. 被排除的方案及理由

| 方案 | 排除理由 |
|------|----------|
| 微信云开发 | Node.js NLP生态弱，nodejieba有平台兼容问题 |
| Django | 过重，本项目不需要admin/ORM迁移等全家桶 |
| Flask | 无原生async，无自动类型校验，需要大量插件拼装 |
| MongoDB | 数据模型偏结构化，配额需要事务，关系型更合适 |
| MySQL | PostgreSQL的JSONB和全文检索能力更适合本项目 |
| Elasticsearch | 首期句库规模小(5000条)，pg_trgm足够，不值得引入 |
| Celery | 文本处理耗时<1s，不需要异步任务队列 |
| GraphQL | 接口语义简单明确，REST足够，GraphQL增加复杂度 |
| gRPC | 小程序不支持，且本项目不需要高性能RPC |
