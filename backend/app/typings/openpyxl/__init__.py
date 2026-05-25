from collections.abc import Iterable


class Worksheet:
    title: str

    def iter_rows(self, values_only: bool = False) -> Iterable[tuple[object, ...]]: ...
    def append(self, iterable: Iterable[object]) -> None: ...


class Workbook:
    active: Worksheet
    worksheets: list[Worksheet]

    def save(self, filename: object) -> None: ...
    def close(self) -> None: ...


def load_workbook(
    filename: object,
    read_only: bool = False,
    data_only: bool = False,
) -> Workbook: ...
