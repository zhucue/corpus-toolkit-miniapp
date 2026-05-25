from collections.abc import Iterator


class Page:
    def get_text(self, option: str = "text") -> str: ...


class Document:
    page_count: int

    def __iter__(self) -> Iterator[Page]: ...
    def close(self) -> None: ...


def open(*, stream: bytes, filetype: str) -> Document: ...
