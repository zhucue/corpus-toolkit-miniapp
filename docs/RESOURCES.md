# 资源注册表

## 文档定位

本文档是所有内置分析资源的目录，记录每个资源的学术出处、版本、适用范围。
新增资源必须在此注册后才能被业务代码引用。

---

## 1. 分词器（tokenizer）

| ID | 名称 | 语言 | 版本 | 出处 | 说明 |
|----|------|------|------|------|------|
| `tok-jieba-default` | jieba默认模式 | zh | 1.0.0 | Sun, 2012. jieba中文分词 | 通用中文分词，精确模式 |
| `tok-jieba-academic` | jieba学术扩展 | zh | 1.0.0 | jieba + 自定义学术术语词典 | 补充语言学/教育学术语 |
| `tok-nltk-punkt` | NLTK Punkt | en | 1.0.0 | Kiss & Strunk, 2006 | 基于无监督学习的英文分句分词 |
| `tok-whitespace` | 空格分词 | en | 1.0.0 | — | 纯空格切分，不做任何处理 |

---

## 2. 停用词表（stopwords）

| ID | 名称 | 语言 | 条目数 | 版本 | 出处 | 引用格式 |
|----|------|------|--------|------|------|----------|
| `sw-hit-cn` | 哈工大停用词表 | zh | 767 | 1.0.0 | 哈尔滨工业大学信息检索研究室 | HIT停用词表 (HIT-SCIR) |
| `sw-baidu-cn` | 百度停用词表 | zh | 1893 | 1.0.0 | 百度NLP | 百度停用词表 |
| `sw-scu-cn` | 四川大学停用词表 | zh | 976 | 1.0.0 | 四川大学机器智能实验室 | SCU停用词表 |
| `sw-nltk-en` | NLTK英文停用词 | en | 179 | 1.0.0 | NLTK Project, Bird et al. 2009 | NLTK Stopwords Corpus |
| `sw-fox-en` | Fox停用词表 | en | 421 | 1.0.0 | Fox, 1989 | Fox, C. (1989). A stop list for general text. |
| `sw-none` | 不使用停用词 | * | 0 | 1.0.0 | — | 保留全部词汇 |

---

## 3. 词形还原（lemmatizer）

| ID | 名称 | 语言 | 版本 | 出处 | 说明 |
|----|------|------|------|------|------|
| `lem-wordnet` | WordNet Lemmatizer | en | 1.0.0 | Princeton WordNet, Miller 1995 | 基于WordNet词典的词形还原 |
| `lem-none` | 不做词形还原 | * | 1.0.0 | — | 保留原始词形 |

---

## 4. 参考频率语料（frequency_ref）

| ID | 名称 | 语言 | 规模 | 版本 | 出处 | 引用格式 |
|----|------|------|------|------|------|----------|
| `freq-bnc` | BNC频率表 | en | 1亿词 | 1.0.0 | British National Corpus | BNC Consortium, 2007 |
| `freq-coca` | COCA频率表 | en | 10亿词 | 1.0.0 | Corpus of Contemporary American English | Davies, 2008- |
| `freq-coca-academic` | COCA学术子库 | en | 1.2亿词 | 1.0.0 | COCA Academic sub-corpus | Davies, 2008- |
| `freq-bcc` | BCC频率表 | zh | 150亿字 | 1.0.0 | 北京语言大学BCC语料库 | 荀恩东等, 2016 |
| `freq-ccl` | CCL频率表 | zh | 7亿字 | 1.0.0 | 北京大学CCL语料库 | 北京大学中国语言学研究中心 |

---

## 5. 评级标准（rating_standard）

| ID | 名称 | 适用指标 | 版本 | 出处 | 参考区间 |
|----|------|----------|------|------|----------|
| `rate-ttr-laufer1995` | Laufer & Nation TTR参考 | TTR | 1.0.0 | Laufer & Nation, 1995 | 低<0.4, 中0.4-0.6, 高>0.6 |
| `rate-mtld-mccarthy2010` | McCarthy MTLD参考 | MTLD | 1.0.0 | McCarthy & Jarvis, 2010 | 低<50, 中50-100, 高>100 |
| `rate-ld-ure1971` | Ure词汇密度参考 | Lexical Density | 1.0.0 | Ure, 1971 | 口语<40%, 书面语>40% |

---

## 6. 句库（sentence_bank）

| ID | 名称 | 条目数 | 来源 | 说明 |
|----|------|--------|------|------|
| `sb-ma-thesis` | MA论文学术句库 | 待统计 | 20篇MA论文提取 | 硕士论文常用学术表达 |
| `sb-da-thesis` | DA论文学术句库 | 待统计 | 16篇DA论文提取 | 博士论文常用学术表达 |

---

## 7. 清洗规则集（cleaning_rules）

| ID | 名称 | 适用场景 | 包含规则 |
|----|------|----------|----------|
| `clean-academic-pdf` | 学术PDF清洗 | 从PDF提取的论文文本 | 去页眉页脚、去页码、合并断行、去参考文献编号 |
| `clean-web-text` | 网页文本清洗 | 从网页抓取的文本 | 去HTML残留、去广告标记、去导航文本、统一编码 |
| `clean-ocr-post` | OCR后处理 | OCR识别后的文本 | 修正常见OCR错误、合并断字、去扫描噪点字符 |
| `clean-social-media` | 社交媒体清洗 | 微博/小红书等 | 去表情符号、去@提及、去话题标签、去转发标记 |
| `clean-minimal` | 最小清洗 | 通用 | 仅统一空白字符和换行 |

当前实现状态：
- `clean-academic-pdf`：统一换行、去控制字符、去页码、去引用标记、合并断字换行、合并断行、去多余空行
- `clean-web-text`：统一换行、去控制字符、去HTML标签、去HTML实体、去URL、去邮箱、去广告导航行、去多余空行
- `clean-ocr-post`：统一换行、去控制字符、去OCR噪点、修正fi/fl连字、合并断字换行、合并断行、去多余空行
- `clean-social-media`：统一换行、去控制字符、去URL、去@提及、去话题标签、去转发标记、去常见表情符号、去多余空行
- `clean-minimal`：统一换行、去控制字符、去多余空行

---

## 资源版本管理规则

1. 每个资源有独立版本号（语义化版本 major.minor.patch）
2. 修改资源内容必须升版本号
3. 废弃资源标记为 deprecated，保留至少90天后移除
4. 用户分析记录中锁定资源版本，确保结果可复现

## 新增资源流程

1. 确认学术出处和许可证
2. 在本文档注册（填写所有必填字段）
3. 将资源数据文件放入 `backend/data/` 对应子目录（dicts/、freq/、stopwords/）
4. 编写数据库 seed 脚本（Python）将资源元数据导入 PostgreSQL
5. 在对应分析模板中配置是否默认启用
