from app.core.exceptions import BusinessError, ErrorCode

STOPWORDS: dict[str, set[str]] = {
    "sw-nltk-en": {
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "for",
        "from",
        "in",
        "is",
        "it",
        "of",
        "on",
        "or",
        "that",
        "the",
        "this",
        "to",
        "was",
        "were",
        "with",
    },
    "sw-hit-cn": {
        "的",
        "了",
        "和",
        "是",
        "在",
        "对",
        "与",
        "及",
        "也",
        "中",
        "为",
        "以",
        "有",
        "被",
        "而",
    },
    "sw-none": set(),
}


def filter_stopwords(tokens: list[str], stopwords_id: str) -> list[str]:
    words = STOPWORDS.get(stopwords_id)
    if words is None:
        raise BusinessError(ErrorCode.RESOURCE_NOT_FOUND, f"unsupported stopwords: {stopwords_id}")
    return [token for token in tokens if token not in words]
