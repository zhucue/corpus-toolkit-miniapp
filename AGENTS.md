# AGENTS.md — 语言学工具箱小程序开发规范

## 项目信息

- 项目名：corpus-toolkit-miniapp（语言学工具箱）
- 前端：uni-app (Vue3 + TypeScript)，编译目标 mp-weixin
- 后端：Python 3.11+ (FastAPI + PostgreSQL + Redis)
- 部署：腾讯云CVM，Docker + Nginx
- 目标平台：微信小程序

## 开发原则

1. 前端 TypeScript strict 模式，禁止 any
2. 后端 Pydantic 模型强类型，pyright strict 检查
3. 前后端接口契约以 `docs/API.md` 为唯一权威来源
4. 错误码集中管理，前后端各自维护对应常量但语义必须一致
5. 最小可用：先做能跑的最小功能，再迭代
6. 开发之前必须阅读一次开发文档（本文件 + docs/ 下所有文档）
7. 资源与逻辑分离：分析算法不硬编码任何词表/标准

## 命名规范

### 前端
- 文件/目录：kebab-case（如 `word-freq.vue`）
- 类型/接口：PascalCase（如 `WordFreqResult`）
- 函数/变量：camelCase（如 `computeTtr`）
- 常量：UPPER_SNAKE_CASE（如 `FREE_QUOTA`）

### 后端
- 文件/目录：snake_case（如 `word_freq.py`）
- 类：PascalCase（如 `WordFreqResult`）
- 函数/变量：snake_case（如 `compute_ttr`）
- 常量：UPPER_SNAKE_CASE（如 `FREE_QUOTA`）
- API路由：kebab-case（如 `/api/v1/analyses/word-frequency`）

## 代码风格

### 前端
- ESLint + Prettier
- 单文件组件用 `<script setup lang="ts">`
- 优先组合式API (Composition API)
- 不写注释，除非解释隐含约束

### 后端
- ruff 格式化和lint
- pyright strict 类型检查
- 不写注释，除非解释隐含约束
- 依赖注入通过 FastAPI Depends

## 文档要求

- 新增功能模块必须更新 `docs/FEATURES.md`
- 新增/变更API必须更新 `docs/API.md`
- 架构变更必须更新 `docs/ARCHITECTURE.md`
- 新增资源必须在 `docs/RESOURCES.md` 注册

## 测试

### 前端
- 工具函数必须有单元测试（vitest）
- 提交前执行类型检查

### 后端
- 业务逻辑必须有单元测试（pytest）
- API接口必须有集成测试
- 提交前执行 `ruff check` + `pyright`

## Git 规范

- 分支：feature/xxx, fix/xxx, docs/xxx
- 提交信息：中文，动词开头（如「添加词频分析接口」）
- 小步提交，每个功能点一个commit
