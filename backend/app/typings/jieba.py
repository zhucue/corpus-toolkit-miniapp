from collections.abc import Iterator


def cut(
    sentence: str,
    cut_all: bool = False,
    HMM: bool = True,
    use_paddle: bool = False,
) -> Iterator[str]: ...
