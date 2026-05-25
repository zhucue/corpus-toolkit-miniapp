import math
import re
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass

from app.nlp.stopwords import filter_stopwords
from app.nlp.tokenizer import tokenize
from app.schemas.analysis import (
    CleanData,
    CleanStats,
    InterpretationNote,
    LexicalDiversityData,
    LexicalInterpretation,
    LexicalMetrics,
    LogLikelihoodData,
    LogLikelihoodItem,
    NgramData,
    NgramItem,
    WordFrequencyData,
    WordFrequencyItem,
    WordFrequencySummary,
)
from app.schemas.common import AnalysisConfig, MetaMethod, MetaWarning
from app.services.resource_catalog import build_meta, resolve_resource_ids


def _tokens_for_config(text: str, config: AnalysisConfig) -> list[str]:
    resources = resolve_resource_ids(config)
    tokenizer_id = resources["tokenizer"]
    stopwords_id = resources.get("stopwords", "sw-none")
    tokens = tokenize(text, config.language, tokenizer_id)
    tokens = filter_stopwords(tokens, stopwords_id)
    return [token for token in tokens if token.strip()]


def compute_word_frequency(text: str, config: AnalysisConfig, top_n: int) -> WordFrequencyData:
    tokens = _tokens_for_config(text, config)
    counter = Counter(tokens)
    total_tokens = len(tokens)
    warnings: list[MetaWarning] = []
    if total_tokens == 0:
        warnings.append(MetaWarning(code="NO_VALID_TOKENS", message="未识别到有效词汇"))
    items = [
        WordFrequencyItem(
            token=token,
            count=count,
            frequency=round(count / total_tokens, 6) if total_tokens else 0.0,
        )
        for token, count in counter.most_common(top_n)
    ]
    meta = build_meta(
        config,
        MetaMethod(
            summary="统计分词后文本中的词形频次，并计算相对频率。",
            tokenization="使用模板配置的分词资源。",
            normalization="英文统一小写；中文保留分词结果。",
            filtering="按模板配置的停用词资源过滤。",
            calculation="frequency = count / totalTokens。",
        ),
        warnings,
        ["tokenizer", "stopwords", "lemmatizer"],
    )
    return WordFrequencyData(
        summary=WordFrequencySummary(total_tokens=total_tokens, total_types=len(counter)),
        items=items,
        meta=meta,
    )


def compute_ngrams(
    text: str,
    config: AnalysisConfig,
    n: int,
    top_n: int,
    sort_by: str,
) -> NgramData:
    tokens = _tokens_for_config(text, config)
    warnings: list[MetaWarning] = []
    if len(tokens) < n:
        warnings.append(
            MetaWarning(
                code="TEXT_TOO_SHORT_FOR_NGRAM",
                message="文本过短，无法生成N-gram",
            )
        )
        ngrams: list[str] = []
    else:
        ngrams = [" ".join(tokens[index : index + n]) for index in range(len(tokens) - n + 1)]
    counter = Counter(ngrams)
    pairs = list(counter.items())
    if sort_by == "alphabetical":
        pairs.sort(key=lambda item: item[0])
    else:
        pairs.sort(key=lambda item: (-item[1], item[0]))
    if pairs and all(count == 1 for _, count in pairs):
        warnings.append(MetaWarning(code="NO_REPEATED_NGRAM", message="未发现重复搭配"))
    total_ngrams = len(ngrams)
    items = [
        NgramItem(
            ngram=ngram,
            count=count,
            frequency=round(count / total_ngrams, 6) if total_ngrams else 0.0,
        )
        for ngram, count in pairs[:top_n]
    ]
    meta = build_meta(
        config,
        MetaMethod(
            summary=f"统计连续 {n} 个 token 构成的高频搭配。",
            tokenization="复用当前模板的分词资源。",
            filtering="复用当前模板的停用词资源。",
            calculation="frequency = count / totalNgrams。",
        ),
        warnings,
        ["tokenizer", "stopwords", "lemmatizer"],
    )
    return NgramData(n=n, total_ngrams=total_ngrams, items=items, meta=meta)


def _ttr(tokens: list[str]) -> float | None:
    if not tokens:
        return None
    return len(set(tokens)) / len(tokens)


def _sttr(tokens: list[str], window: int = 1000) -> float | None:
    if len(tokens) < window:
        return None
    values = [
        len(set(tokens[index : index + window])) / window
        for index in range(0, len(tokens) - window + 1, window)
    ]
    return sum(values) / len(values) if values else None


def _mtld_forward(tokens: list[str], threshold: float = 0.72) -> float:
    factors = 0.0
    start = 0
    for index in range(1, len(tokens) + 1):
        segment = tokens[start:index]
        value = len(set(segment)) / len(segment)
        if value <= threshold:
            factors += 1.0
            start = index
    if start < len(tokens):
        rest = tokens[start:]
        value = len(set(rest)) / len(rest)
        factors += (1.0 - value) / (1.0 - threshold)
    return len(tokens) / factors if factors else float(len(tokens))


def _mtld(tokens: list[str]) -> float | None:
    if len(tokens) < 50:
        return None
    return (_mtld_forward(tokens) + _mtld_forward(list(reversed(tokens)))) / 2


def _mattr(tokens: list[str], window: int = 50) -> float | None:
    if len(tokens) < window:
        return None
    values = [
        len(set(tokens[index : index + window])) / window
        for index in range(len(tokens) - window + 1)
    ]
    return sum(values) / len(values)


def _lexical_metrics(tokens: list[str], selected: Sequence[str]) -> LexicalMetrics:
    ttr_value = _ttr(tokens) if "ttr" in selected else None
    sttr_value = _sttr(tokens) if "sttr" in selected else None
    mtld_value = _mtld(tokens) if "mtld" in selected else None
    mattr_value = _mattr(tokens) if "mattr" in selected else None
    return LexicalMetrics(
        ttr=round(ttr_value, 4) if ttr_value is not None else None,
        sttr=round(sttr_value, 4) if sttr_value is not None else None,
        mtld=round(mtld_value, 2) if mtld_value is not None else None,
        mattr=round(mattr_value, 4) if mattr_value is not None else None,
    )


def _rating(metric: str, value: float | None) -> str | None:
    if value is None:
        return None
    if metric == "ttr":
        if value < 0.4:
            return "低"
        if value <= 0.6:
            return "中"
        return "高"
    if metric == "mtld":
        if value < 50:
            return "低"
        if value <= 100:
            return "中"
        return "高"
    return None


def compute_lexical_diversity(
    text: str,
    config: AnalysisConfig,
    metrics: Sequence[str],
    compare_text: str | None,
) -> LexicalDiversityData:
    tokens = _tokens_for_config(text, config)
    values = _lexical_metrics(tokens, metrics)
    compare_values = None
    if compare_text:
        compare_values = _lexical_metrics(_tokens_for_config(compare_text, config), metrics)
    warnings: list[MetaWarning] = []
    if "sttr" in metrics and values.sttr is None:
        warnings.append(MetaWarning(code="STTR_UNAVAILABLE", message="文本少于1000词，STTR不可用"))
    if compare_text:
        compare_tokens = _tokens_for_config(compare_text, config)
        smaller = min(len(tokens), len(compare_tokens))
        larger = max(len(tokens), len(compare_tokens))
        if smaller > 0 and larger / smaller > 5:
            warnings.append(
                MetaWarning(
                    code="COMPARE_LENGTH_IMBALANCE",
                    message="两段文本长度差异较大，TTR对比可能不公平，建议参考MATTR",
                )
            )
    notes: list[InterpretationNote] = []
    for metric in metrics:
        metric_value = getattr(values, metric)
        if metric_value is None:
            notes.append(
                InterpretationNote(
                    metric=metric,
                    message=f"{metric.upper()} 当前不可用，通常是文本长度不足。",
                )
            )
        else:
            rating = _rating(metric, metric_value)
            label = f"，参考评级为{rating}" if rating else ""
            notes.append(
                InterpretationNote(
                    metric=metric,
                    rating=rating,
                    message=(
                        f"{metric.upper()} = {metric_value}{label}，"
                        "请结合文本长度和研究场景解释。"
                    ),
                )
            )
    meta = build_meta(
        config,
        MetaMethod(
            summary="计算文本词汇多样性指标，并给出可解释提示。",
            tokenization="使用模板配置的分词资源。",
            filtering="按模板配置的停用词资源过滤。",
            calculation="TTR、STTR、MTLD、MATTR 按文档定义计算。",
        ),
        warnings,
        ["tokenizer", "stopwords", "lemmatizer", "rating_standard"],
    )
    return LexicalDiversityData(
        summary=WordFrequencySummary(total_tokens=len(tokens), total_types=len(set(tokens))),
        metrics=values,
        compare_metrics=compare_values,
        interpretation=LexicalInterpretation(notes=notes),
        meta=meta,
    )


def _ll_piece(observed: float, expected: float) -> float:
    if observed == 0 or expected == 0:
        return 0.0
    return observed * math.log(observed / expected)


def compute_ll_single(freq1: int, size1: int, freq2: int, size2: int) -> LogLikelihoodItem:
    total = size1 + size2
    total_freq = freq1 + freq2
    if total_freq == 0:
        ll = 0.0
    else:
        expected1 = size1 * total_freq / total
        expected2 = size2 * total_freq / total
        ll = 2 * (_ll_piece(freq1, expected1) + _ll_piece(freq2, expected2))
    if ll >= 15.13:
        sig = "p<0.0001"
    elif ll >= 10.83:
        sig = "p<0.001"
    elif ll >= 6.63:
        sig = "p<0.01"
    elif ll >= 3.84:
        sig = "p<0.05"
    else:
        sig = "ns"
    direction = "+" if (freq1 / size1) >= (freq2 / size2) else "-"
    baseline = freq2 / size2
    effect_size = 0.0 if baseline == 0 else ((freq1 / size1) - baseline) / baseline * 100
    return LogLikelihoodItem(
        word="target",
        freq_corpus1=freq1,
        freq_corpus2=freq2,
        ll=round(ll, 4),
        significance=sig,
        direction=direction,
        effect_size=round(effect_size, 4),
    )


def compute_ll_from_texts(
    text1: str,
    text2: str,
    config: AnalysisConfig,
    top_n: int,
) -> LogLikelihoodData:
    tokens1 = _tokens_for_config(text1, config)
    tokens2 = _tokens_for_config(text2, config)
    counter1 = Counter(tokens1)
    counter2 = Counter(tokens2)
    size1 = max(len(tokens1), 1)
    size2 = max(len(tokens2), 1)
    items: list[LogLikelihoodItem] = []
    for word in set(counter1) | set(counter2):
        item = compute_ll_single(counter1.get(word, 0), size1, counter2.get(word, 0), size2)
        items.append(
            LogLikelihoodItem(
                word=word,
                freq_corpus1=item.freq_corpus1,
                freq_corpus2=item.freq_corpus2,
                ll=item.ll,
                significance=item.significance,
                direction=item.direction,
                effect_size=item.effect_size,
            )
        )
    items.sort(key=lambda item: (-item.ll, item.word))
    warnings: list[MetaWarning] = []
    if items and all(item.ll == 0 for item in items):
        warnings.append(
            MetaWarning(
                code="NO_SIGNIFICANT_DIFFERENCE",
                message="两个语料无显著差异",
            )
        )
    meta = build_meta(
        config,
        MetaMethod(
            summary="使用 Dunning (1993) 对数似然比比较两个语料的关键词差异。",
            tokenization="使用模板配置的分词资源。",
            filtering="按模板配置的停用词资源过滤。",
            calculation="LL = 2 * sum(O * ln(O/E))，阈值采用常见卡方近似。",
        ),
        warnings,
        ["tokenizer", "stopwords", "lemmatizer"],
    )
    return LogLikelihoodData(items=items[:top_n], meta=meta)


@dataclass(frozen=True)
class CleanRule:
    id: str
    name: str
    pattern: str
    replacement: str = ""
    flags: int = 0


CLEAN_RULES: dict[str, CleanRule] = {
    "normalize-newlines": CleanRule("normalize-newlines", "统一换行", r"\r\n?", "\n"),
    "rm-page-number": CleanRule("rm-page-number", "去页码", r"^\s*\d+\s*$", "", re.MULTILINE),
    "rm-ref-numbers": CleanRule("rm-ref-numbers", "去引用标记", r"\[\d+\]", ""),
    "rm-control-chars": CleanRule(
        "rm-control-chars", "去控制字符", r"[\x00-\x08\x0b\x0c\x0e-\x1f]", ""
    ),
    "merge-linebreak": CleanRule(
        "merge-linebreak", "合并断行", r"(?<=[A-Za-z,，])\n(?=[A-Za-z])", " "
    ),
    "rm-extra-blank": CleanRule("rm-extra-blank", "去多余空行", r"\n{3,}", "\n\n"),
    "rm-html-tags": CleanRule("rm-html-tags", "去HTML标签", r"<[^>\n]+>", ""),
    "rm-html-entities": CleanRule(
        "rm-html-entities", "去HTML实体", r"&(?:nbsp|amp|lt|gt|quot);", " "
    ),
    "rm-url": CleanRule("rm-url", "去URL", r"https?://\S+|www\.\S+", ""),
    "rm-email": CleanRule("rm-email", "去邮箱", r"\b[\w.+-]+@[\w.-]+\.\w+\b", ""),
    "rm-ad-lines": CleanRule(
        "rm-ad-lines",
        "去广告导航行",
        r"^\s*(广告|相关阅读|点击阅读|返回顶部|上一篇|下一篇|subscribe|advertisement).*$",
        "",
        re.IGNORECASE | re.MULTILINE,
    ),
    "rm-ocr-noise": CleanRule("rm-ocr-noise", "去OCR噪点", r"[□■◆◇●○�]{1,}", ""),
    "fix-ocr-ligature-fi": CleanRule("fix-ocr-ligature-fi", "修正OCR连字fi", "ﬁ", "fi"),
    "fix-ocr-ligature-fl": CleanRule("fix-ocr-ligature-fl", "修正OCR连字fl", "ﬂ", "fl"),
    "merge-hyphen-break": CleanRule("merge-hyphen-break", "合并断字换行", r"(?<=\w)-\n(?=\w)", ""),
    "rm-mentions": CleanRule("rm-mentions", "去@提及", r"@\S+", ""),
    "rm-hashtags": CleanRule("rm-hashtags", "去话题标签", r"#([^#\s]+)#?", r"\1"),
    "rm-repost-marker": CleanRule("rm-repost-marker", "去转发标记", r"//@\S+[:：]?", " "),
    "rm-emoji": CleanRule(
        "rm-emoji",
        "去常见表情符号",
        r"[\U0001f300-\U0001faff\U00002700-\U000027bf]+",
        "",
    ),
}

CLEAN_RULE_SETS: dict[str, list[str]] = {
    "clean-academic-pdf": [
        "normalize-newlines",
        "rm-control-chars",
        "rm-page-number",
        "rm-ref-numbers",
        "merge-hyphen-break",
        "merge-linebreak",
        "rm-extra-blank",
    ],
    "clean-web-text": [
        "normalize-newlines",
        "rm-control-chars",
        "rm-html-tags",
        "rm-html-entities",
        "rm-url",
        "rm-email",
        "rm-ad-lines",
        "rm-extra-blank",
    ],
    "clean-ocr-post": [
        "normalize-newlines",
        "rm-control-chars",
        "rm-ocr-noise",
        "fix-ocr-ligature-fi",
        "fix-ocr-ligature-fl",
        "merge-hyphen-break",
        "merge-linebreak",
        "rm-extra-blank",
    ],
    "clean-social-media": [
        "normalize-newlines",
        "rm-control-chars",
        "rm-url",
        "rm-mentions",
        "rm-hashtags",
        "rm-repost-marker",
        "rm-emoji",
        "rm-extra-blank",
    ],
    "clean-minimal": [
        "normalize-newlines",
        "rm-control-chars",
        "rm-extra-blank",
    ],
}


def _cleaning_rule_set_id(config: AnalysisConfig) -> str:
    resources = resolve_resource_ids(config)
    return resources.get("cleaningRules", "clean-minimal")


def _clean_rules_for_config(config: AnalysisConfig, rules: list[str] | None) -> list[CleanRule]:
    if rules is not None:
        rule_ids = rules
    else:
        rule_set_id = _cleaning_rule_set_id(config)
        rule_ids = CLEAN_RULE_SETS.get(rule_set_id)
        if rule_ids is None:
            rule_ids = CLEAN_RULE_SETS["clean-minimal"]
    return [CLEAN_RULES[rule_id] for rule_id in rule_ids if rule_id in CLEAN_RULES]


def clean_text(text: str, config: AnalysisConfig, rules: list[str] | None) -> CleanData:
    original_len = len(text)
    original_lines = text.count("\n")
    applied: list[str] = []
    active_rules = _clean_rules_for_config(config, rules)
    for rule in active_rules:
        new_text = re.sub(rule.pattern, rule.replacement, text, flags=rule.flags)
        if new_text != text:
            applied.append(rule.id)
            text = new_text
    warnings: list[MetaWarning] = []
    if not applied:
        warnings.append(MetaWarning(code="NO_RULE_HIT", message="文本无需清洗"))
    if not text.strip():
        warnings.append(
            MetaWarning(
                code="EMPTY_AFTER_CLEAN",
                message="清洗后无剩余内容，请检查规则设置",
            )
        )
    meta = build_meta(
        config,
        MetaMethod(
            summary="按清洗规则集处理原始文本，并统计命中规则。",
            normalization="根据模板或显式选择的清洗规则集执行文本标准化。",
            filtering="rules 字段传入时覆盖规则集默认启用规则。",
            calculation="removedChars 和 removedLines 由清洗前后差值计算。",
        ),
        warnings,
        ["cleaning_rules"],
    )
    return CleanData(
        cleaned_text=text,
        stats=CleanStats(
            removed_chars=original_len - len(text),
            removed_lines=original_lines - text.count("\n"),
            rules_applied=applied,
        ),
        meta=meta,
    )
