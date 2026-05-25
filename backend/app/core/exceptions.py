from enum import IntEnum


class ErrorCode(IntEnum):
    SUCCESS = 0
    QUOTA_EXCEEDED = 1001
    TEXT_TOO_LONG = 1002
    INVALID_INPUT = 1003
    UNSUPPORTED_LANGUAGE = 1004
    RESOURCE_NOT_FOUND = 1005
    RESOURCE_VERSION_UNAVAILABLE = 1006
    PROFILE_NOT_FOUND = 1007
    CREDIT_REQUIRED = 1008
    FILE_TOO_LARGE_FREE = 1009
    TEXT_TOO_LONG_FREE = 1010
    AUTH_FAILED = 2001
    TOKEN_EXPIRED = 2002
    PAYMENT_FAILED = 3001
    INTERNAL_ERROR = 5000


class BusinessError(Exception):
    def __init__(self, code: ErrorCode, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(message)
