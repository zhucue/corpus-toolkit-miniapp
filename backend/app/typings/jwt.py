from typing import Any


class ExpiredSignatureError(Exception):
    pass


class InvalidTokenError(Exception):
    pass


def encode(payload: dict[str, Any], key: str, algorithm: str) -> str: ...


def decode(token: str, key: str, algorithms: list[str]) -> dict[str, Any]: ...
