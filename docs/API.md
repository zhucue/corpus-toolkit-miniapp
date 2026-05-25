# API 契约草案

## 1. 文档定位

本文档是目标接口契约草案，用于约束未来实现，不代表当前已具备全部接口。

当前阶段要求：
- 先统一请求与响应模型
- 先定义分析任务和资源选择方式
- 再决定具体实现细节

文档状态标注规则：
- `已实现` — 已上线可用
- `目标接口` — 本期计划实现
- `候选接口` — 未来可能加入

当前阶段所有内容默认按「目标接口」理解。

## 2. 总体原则

- 接口语义统一
- 分析结果可解释（带方法说明和资源来源）
- 资源使用可追溯（不把资源细节藏在服务内部）
- 配置可复现（同样的输入+配置 = 同样的结果）

## 2.1 调用方式说明

本项目后端为 FastAPI 独立服务，部署于腾讯云 CVM，通过 Nginx 反代对外暴露 HTTPS 接口。

前端调用方式：

```
uni.request({
  url: 'https://{domain}/api/v1{path}',
  method: 'POST',
  header: { Authorization: `Bearer ${token}` },
  data: { ...请求参数 }
})
```

所有接口统一前缀 `/api/v1`，路径即为本文档中描述的逻辑路径。

## 2.2 HTTP 状态码使用规则

| HTTP 状态码 | 含义 | 使用场景 |
|-------------|------|----------|
| 200 | 成功 | 请求正常处理（含业务层失败，通过 code 字段区分） |
| 400 | 请求格式错误 | JSON 解析失败、必填字段缺失、类型不匹配 |
| 401 | 未认证 | 未携带 JWT 或 JWT 签名无效 |
| 403 | 无权限 | JWT 有效但无权访问该资源 |
| 404 | 路由不存在 | 请求了未定义的 API 路径 |
| 413 | 请求体过大 | 请求体超过 Nginx 限制（默认 1MB） |
| 429 | 请求过于频繁 | 触发速率限制（Nginx 层） |
| 500 | 服务端内部错误 | 未捕获异常 |
| 502/504 | 网关错误 | FastAPI 进程不可用或超时 |

规则：
- HTTP 4xx/5xx 时，响应体仍尽量返回统一 JSON 格式 `{ code, message, data: null, timestamp }`
- 前端 uni.request 应先判断 statusCode，非 200 时统一走错误处理分支
- 业务层错误（配额不足、文本过长等）使用 HTTP 200 + 业务 code 非零值

## 2.3 通用分页约定

列表类接口统一支持以下分页参数：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| page | number | 否 | 1 | 页码，从 1 开始 |
| pageSize | number | 否 | 20 | 每页条数，最大 100 |

分页响应统一包含：

| 字段 | 类型 | 说明 |
|------|------|------|
| items | T[] | 当前页数据 |
| total | number | 总条数 |
| page | number | 当前页码 |
| pageSize | number | 每页条数 |

## 2.4 文本长度限制汇总

| 接口 | 最大字符数 | 最小字符数 |
|------|-----------|-----------|
| 词频分析 | 5000 | 10 |
| N-gram 分析 | 5000 | 10 |
| 词汇丰富度 | 10000 | 50 |
| 对数似然比（文本模式） | 5000（每段） | 10 |
| 语料清洗 | 50000 | 1 |

后端 Pydantic 模型必须对应设置 `max_length` 和 `min_length` 校验。

## 2.5 文件上传限制汇总

文件上传只用于把用户文件抽取为纯文本，不直接执行分析，不扣分析配额。

隐私与存储边界：
- 后端不把原始文件写入业务数据库、对象存储或资源目录
- 后端不把完整抽取文本写入数据库或日志
- 请求完成后关闭上传文件句柄并释放临时对象
- 由于 FastAPI/Starlette `UploadFile` 可能使用系统临时缓冲，本文档中的“不落盘保留”指“不做业务持久化保存”，不承诺底层运行时完全不触发临时缓冲

| 文件类型 | 扩展名 | 单文件最大体积 | 首期处理方式 |
|------|------|------|------|
| TXT | `.txt` | 2MB | 识别 UTF-8/UTF-8-SIG/GB18030/GBK，失败后使用编码检测兜底 |
| PDF | `.pdf` | 10MB | 使用 PyMuPDF 抽取文本型 PDF；扫描版不做 OCR |
| Excel | `.xlsx` / `.xlsm` | 5MB | 使用 openpyxl 读取工作表非空单元格 |
| 旧版 Excel | `.xls` | 候选 | 如需兼容旧格式，可增加 xlrd 支持 |

抽取后的文本仍需遵守各分析接口自身的文本长度限制。前端应让用户选择“替换当前文本”或“追加到当前文本”，再调用对应分析接口。

## 3. 通用请求结构

所有请求共享以下基础字段：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| apiVersion | string | 是 | 接口版本，如 "v1" |
| requestId | string | 否 | 客户端生成的请求标识，用于追踪 |
| client.platform | enum | 否 | "miniapp" / "web" / "admin" |
| client.appVersion | string | 否 | 客户端版本号 |

## 4. 分析配置模型（AnalysisConfig）

分析请求不应只传 language，还应支持「分析模板」或「显式资源选择」。

**设计思路**：
- 普通用户通过 profile（预设模板）一键选择分析方案
- 高级用户通过 resources 覆盖模板中的部分资源
- 两者都传入时，显式 resources 覆盖 profile 中的对应项

**AnalysisConfig 包含字段**：

| 字段 | 类型 | 说明 |
|------|------|------|
| language | "zh" / "en" | 目标语言 |
| profile | { id, version? } | 引用预设分析模板 |
| resources.tokenizer | { id, version? } | 分词器资源 |
| resources.stopwords | { id, version? } | 停用词表资源 |
| resources.lemmatizer | { id, version? } | 词形还原资源 |
| resources.referenceFrequency | { id, version? } | 参考频率语料 |
| resources.sentenceBank | { id, version? } | 句库资源 |
| resources.cleaningRules | { id, version? } | 清洗规则集 |
| options | Record | 其他分析选项（按接口定义） |

**说明**：不再用 `removeStopwords: boolean` 这种单一开关描述资源选择，而是由 config 中的资源引用决定使用哪套资源。

## 5. 通用响应结构

所有接口统一响应格式：

| 字段 | 类型 | 说明 |
|------|------|------|
| code | number | 业务状态码（0=成功） |
| message | string | 状态描述 |
| data | T / null | 业务数据 |
| timestamp | number | 服务端时间戳 |

## 6. 统一分析结果元数据（AnalysisResultMeta）

所有分析接口返回的 data 中都应包含 meta 字段，使结果可解释、可复现、可导出。

**meta 包含**：

| 字段 | 说明 |
|------|------|
| profile | 使用的模板信息（id, version, name） |
| resources[] | 实际使用的资源列表（category, id, name, version, authority） |
| method.summary | 分析方法概述 |
| method.tokenization | 分词方式说明 |
| method.normalization | 标准化处理说明 |
| method.filtering | 过滤规则说明 |
| method.calculation | 计算方式说明 |
| warnings[] | 分析过程中的警告（code + message） |

## 7. 资源层接口

资源层是本项目的基础设施，优先定义。

### 7.1 获取可用分析模板

**路径**：GET /analysis-profiles

**查询参数**：language, domain, status

**返回**：模板摘要列表，每项包含 id, name, language, domain, description, isDefault, version

### 7.2 获取资源目录

**路径**：GET /resources

**查询参数**：category, language, domain, status

**返回**：资源目录列表，每项包含 id, name, category, language, domain, authority, sourceCitation, version, license, status(active/deprecated/draft)

### 7.3 获取资源详情

**路径**：GET /resources/:id

**返回**：基本元数据、来源说明、适用范围、版本信息、替换建议

### 7.4 文件文本抽取

**路径**：POST /files/extract-text

**状态**：目标接口

**鉴权**：需要 JWT；不扣分析配额。

**请求类型**：`multipart/form-data`

**请求字段**：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| file | file | 是 | 待抽取文本的文件 |
| fileName | string | 否 | 小程序端上传时用于补充原始文件名 |

**响应 data**：

| 字段 | 类型 | 说明 |
|------|------|------|
| fileName | string | 原始文件名或前端传入的文件名 |
| fileType | "txt" / "pdf" / "excel" | 归一化文件类型 |
| size | number | 文件体积，单位 byte |
| text | string | 抽取出的纯文本 |
| charCount | number | 抽取文本字符数 |
| warnings[] | { code, message }[] | 抽取过程中的警告 |

**边界条件**：
- 不支持的扩展名：返回 `INVALID_INPUT`
- 文件体积超过限制：返回 `INVALID_INPUT`
- PDF 无可抽取文本：返回空文本并附带 `PDF_NO_TEXT` 警告
- Excel 中空 sheet 会被跳过；公式单元格按缓存值读取
- 抽取文本超过后端保护阈值时截断并附带 `TEXT_TRUNCATED` 警告

### 7.5 文本导出为 TXT

**路径**：POST /files/export-text

**状态**：目标接口

**鉴权**：需要 JWT；不扣分析配额。

**请求类型**：`application/x-www-form-urlencoded` 或 `multipart/form-data`

**请求字段**：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| text | string | 是 | 待导出的文本，1-20000字符 |
| fileName | string | 否 | 下载文件名，后端会规范化为 `.txt` |
| token | string | H5表单下载时可用 | JWT；用于无法设置 Authorization 头的隐藏表单下载场景 |

**响应**：

- 成功时返回 `text/plain; charset=utf-8` 附件响应，带 `Content-Disposition: attachment`
- 文本内容使用 UTF-8，并添加 BOM 以提高 Windows 记事本兼容性
- 鉴权或校验失败时返回统一 JSON 错误结构

**存储边界**：
- 后端不把导出文本写入业务数据库、对象存储或资源目录
- 接口只在请求生命周期内把文本编码为响应体
- 导出不写分析日志，不扣分析配额

## 8. 分析接口

### 8.1 词频分析

**路径**：POST /analyses/word-frequency

**请求字段**：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| text | string | 是 | 待分析文本 |
| config | AnalysisConfig | 是 | 分析配置 |
| topN | 20/50/100/200 | 否 | 返回前N个高频词，默认50 |
| includeNgrams | boolean | 否 | 是否同时返回N-gram |
| ngramSize | 2/3 | 否 | N-gram大小 |

**响应 data**：
- summary：totalTokens, totalTypes
- items[]：token, count, frequency
- meta：AnalysisResultMeta

### 8.2 N-gram 分析

**路径**：POST /analyses/ngram

**请求字段**：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| text | string | 是 | 待分析文本 |
| config | AnalysisConfig | 是 | 分析配置 |
| n | 2/3/4 | 是 | N-gram大小 |
| topN | number | 否 | 返回前N个 |

### 8.3 词汇丰富度分析

**路径**：POST /analyses/lexical-diversity

**请求字段**：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| text | string | 是 | 待分析文本 |
| config | AnalysisConfig | 是 | 分析配置 |
| metrics | string[] | 否 | 指定指标：ttr/sttr/mtld/mattr，默认全部 |
| compareText | string | 否 | 对比文本（可选） |

**响应 data**：
- summary：totalTokens, totalTypes
- metrics：各指标数值（ttr, sttr, mtld, mattr）
- interpretation.notes[]：解读说明
- meta：AnalysisResultMeta

### 8.4 学术句库检索

**路径**：POST /sentence-bank/query

**请求字段**：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| config | AnalysisConfig | 是 | 分析配置（决定使用哪个句库资源） |
| keyword | string | 否 | 关键词搜索 |
| section | ThesisSection | 否 | 按论文章节筛选 |
| function | PragmaticFunction | 否 | 按语用功能筛选 |
| page | number | 是 | 页码，从1开始 |
| pageSize | number | 是 | 每页条数 |

**ThesisSection 枚举**：introduction, literature_review, methodology, results, discussion, conclusion

**PragmaticFunction 枚举**：hedging, boosting, reporting, comparing, defining, exemplifying, transitioning, concluding

**响应 data**：
- items[]：id, text, section, functions[], sourceType, sourceLabel, usageNote
- total, page, pageSize
- meta：AnalysisResultMeta

**句库元数据要求**：句库不能只返回文本，还需逐步补充来源类别、来源标识、标签体系版本、适用说明、是否可公开展示。

### 8.5 对数似然比分析

**路径**：POST /analyses/log-likelihood

**请求字段**：

模式A（直接输入频次）：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| mode | "direct" | 是 | 输入模式 |
| input.freqCorpus1 | number | 是 | 词在语料1中的频次 |
| input.sizeCorpus1 | number | 是 | 语料1总词数 |
| input.freqCorpus2 | number | 是 | 词在语料2中的频次 |
| input.sizeCorpus2 | number | 是 | 语料2总词数 |

模式B（文本输入，批量计算）：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| mode | "text" | 是 | 输入模式 |
| input.textCorpus1 | string | 是 | 语料1文本，<=5000字符 |
| input.textCorpus2 | string | 是 | 语料2文本，<=5000字符 |
| input.config | AnalysisConfig | 是 | 分析配置（决定分词方式） |
| topN | number | 否 | 返回前N个关键词，默认50 |

**响应 data**：
- items[]：word, freqCorpus1, freqCorpus2, ll, significance, direction
- significance 枚举："p<0.05" / "p<0.01" / "p<0.001" / "p<0.0001" / "ns"
- direction："+" (语料1过度使用) / "-" (语料1使用不足)
- meta：AnalysisResultMeta

**学术依据**：Dunning, 1993. Accurate methods for the statistics of surprise and coincidence.

### 8.6 语料清洗

#### POST /analyses/clean-preview

**鉴权**：需要 JWT；不扣配额，不收费。

预览清洗效果，所有用户均可无限制使用。

**请求字段**：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| text | string | 是 | 待清洗文本，<=50000字符 |
| config | AnalysisConfig | 是 | 分析配置（决定使用哪个清洗规则集） |
| rules | string[] | 否 | 显式指定启用的规则ID列表 |

#### POST /analyses/clean

**鉴权**：需要 JWT；**需要付费**。

确认清洗并生成最终结果。订阅用户直接通过；非订阅用户必须传 orderId（已支付的 credit 订单）。

**请求字段**：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| text | string | 是 | 待清洗文本，<=50000字符 |
| config | AnalysisConfig | 是 | 分析配置（决定使用哪个清洗规则集） |
| rules | string[] | 否 | 显式指定启用的规则ID列表 |
| orderId | number | 条件必填 | 非订阅用户必传，已支付的 credit 订单ID |

**付费逻辑**：
- 订阅用户（monthly/yearly 有效期内）：直接执行，无需 orderId
- 非订阅用户无 orderId：返回 code=1008（CREDIT_REQUIRED）
- 非订阅用户有 orderId：验证订单为 paid 状态后执行，执行后标记为 consumed
- 同一 orderId 不可重复使用

当前内置清洗规则集：
- `clean-academic-pdf`：学术 PDF 清洗，处理页码、引用标记、断字换行和多余空行
- `clean-web-text`：网页文本清洗，处理 HTML、URL、邮箱、广告导航行
- `clean-ocr-post`：OCR 后处理，处理噪点字符、连字和断字换行
- `clean-social-media`：社交媒体清洗，处理链接、@提及、话题标签、转发标记和表情
- `clean-minimal`：最小清洗，仅统一换行、控制字符和多余空行

**响应 data**：
- cleanedText：清洗后文本
- stats.removedChars：移除字符数
- stats.removedLines：移除行数
- stats.rulesApplied[]：实际命中的规则ID列表
- meta：AnalysisResultMeta

## 9. 配置与复现接口（候选）

支持"同一分析可复现"的扩展接口：

| 接口 | 路径 | 说明 |
|------|------|------|
| 保存分析配置 | POST /user-configs/analysis-profiles | 用户自定义模板 |
| 获取用户配置 | GET /user-configs/analysis-profiles | 用户常用配置列表 |
| 获取分析记录 | GET /analysis-history | 历史分析记录 |

分析记录应保存：输入摘要（非全文）、使用的模板、资源版本、生成时间、导出版本。

## 9.1 认证接口

### POST /auth/login

**请求字段**：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| code | string | 是 | wx.login() 获取的临时登录凭证 |

**响应 data**：
- token：JWT 字符串
- expiresIn：过期时间（秒），默认 7200（2小时）
- isNewUser：是否为新注册用户

**JWT 刷新策略**：
- JWT 有效期 2 小时
- 前端在收到 TOKEN_EXPIRED (2002) 错误时，自动调用 wx.login() 重新获取 code 并调用本接口换取新 token
- 不使用 refresh token 机制（微信登录本身即为刷新凭证）

## 9.2 支付接口

### POST /payment/create-order

**请求字段**：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| tier | "monthly" / "yearly" / "credit" | 是 | 套餐类型 |

**tier 说明**：
- `monthly`：月度订阅 19.9元，无限次使用所有功能
- `yearly`：年度订阅 99元，无限次使用所有功能
- `credit`：单次清洗 20元，付费后立即使用一次确认清洗

**响应 data**：
- orderId：系统订单号
- wxPayParams：微信支付参数对象（timeStamp, nonceStr, package, signType, paySign），前端直接传给 wx.requestPayment()

### POST /payment/notify

前端支付成功后调用，通知后端标记订单状态。

**请求字段**：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| orderId | number | 是 | 订单ID |
| transactionId | string | 是 | 微信支付交易号 |
| status | "paid" / "failed" | 是 | 支付结果 |

**行为**：
- 更新订单状态
- 订阅类型（monthly/yearly）：更新用户 tier 和 tier_expiry
- 单次类型（credit）：仅标记为 paid，等待前端调用 clean 接口时消费

### GET /payment/order-status

**查询参数**：orderId

**响应 data**：
- status："pending" / "paid" / "failed" / "consumed"
- tier：生效的套餐（paid 时返回）
- paidAt：支付时间（paid 时返回）

## 10. 错误语义

统一错误码覆盖以下场景：

| 场景 | 错误码 | 常量名 |
|------|--------|--------|
| 成功 | 0 | SUCCESS |
| 配额不足 | 1001 | QUOTA_EXCEEDED |
| 文本过长 | 1002 | TEXT_TOO_LONG |
| 输入无效 | 1003 | INVALID_INPUT |
| 语言不支持 | 1004 | UNSUPPORTED_LANGUAGE |
| 资源不存在 | 1005 | RESOURCE_NOT_FOUND |
| 资源版本不可用 | 1006 | RESOURCE_VERSION_UNAVAILABLE |
| 模板不存在 | 1007 | PROFILE_NOT_FOUND |
| 需要付费（清洗） | 1008 | CREDIT_REQUIRED |
| 鉴权失败 | 2001 | AUTH_FAILED |
| Token过期 | 2002 | TOKEN_EXPIRED |
| 支付失败 | 3001 | PAYMENT_FAILED |
| 内部错误 | 5000 | INTERNAL_ERROR |

## 11. 首期 API 范围

首期正式定义以下接口：

**资源层**：
- GET /analysis-profiles（获取分析模板列表）
- GET /resources（获取资源目录）
- POST /files/extract-text（文件文本抽取）
- POST /files/export-text（文本导出为 TXT 附件）

**分析层**：
- POST /analyses/word-frequency（词频分析，含内嵌N-gram）
- POST /analyses/ngram（独立N-gram分析）
- POST /analyses/lexical-diversity（词汇丰富度）
- POST /analyses/log-likelihood（对数似然比）
- POST /analyses/clean（语料清洗）
- POST /sentence-bank/query（学术句库检索）

**用户层**：
- POST /auth/login（鉴权登录）
- POST /payment/create-order（创建支付订单）
- POST /payment/notify（微信支付回调，非前端调用）
- GET /payment/order-status（订单状态查询）

覆盖全部MVP功能模块。
# 维护记录

- 2026-05-22：`POST /files/extract-text` 的 Excel 支持范围扩展为 `.xlsx` / `.xlsm` / `.xls`。`.xlsx` / `.xlsm` 使用 openpyxl 解析，`.xls` 使用 xlrd 解析；接口仍只返回抽取文本，不保存原始文件或完整文本。
- 2026-05-23：新增 `POST /files/export-text`，用于 H5 和小程序导出 TXT。接口只返回附件响应，不保存导出文件或完整文本，不写分析日志，不扣分析配额。
