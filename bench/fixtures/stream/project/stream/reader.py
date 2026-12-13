from collections.abc import Iterable, Iterator


def lines(chunks: Iterable[bytes]) -> Iterator[str]:
    """Yield decoded records from a stream of byte chunks."""
    pending = ''
    for chunk in chunks:
        segments = (pending + chunk.decode('utf-8')).split('\n')
        pending = segments.pop()
        for segment in segments:
            yield segment.rstrip('\r')
    if pending:
        yield pending.rstrip('\r')
