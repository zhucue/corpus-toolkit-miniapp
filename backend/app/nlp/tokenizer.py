import re

import jieba

from app.core.exceptions import BusinessError, ErrorCode

_EN_TOKEN_RE = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?|\d+(?:\.\d+)?")


def tokenize(text: str, language: str, tokenizer_id: str) -> list[str]:
    if language == "en":
        if tokenizer_id not in {"tok-nltk-punkt", "tok-whitespace"}:
            raise BusinessError(
                ErrorCode.RESOURCE_NOT_FOUND, f"unsupported tokenizer: {tokenizer_id}"
            )
        if tokenizer_id == "tok-whitespace":
            return [part.strip().lower() for part in text.split() if part.strip()]
        return [match.group(0).lower() for match in _EN_TOKEN_RE.finditer(text)]

    if language == "zh":
        if tokenizer_id != "tok-jieba-default":
            raise BusinessError(
                ErrorCode.RESOURCE_NOT_FOUND, f"unsupported tokenizer: {tokenizer_id}"
            )
        return [
            str(token).strip()
            for token in jieba.cut(text, cut_all=False)
            if str(token).strip()
        ]

    raise BusinessError(ErrorCode.UNSUPPORTED_LANGUAGE, f"unsupported language: {language}")
