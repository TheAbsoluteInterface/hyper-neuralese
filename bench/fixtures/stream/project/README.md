# Line reader

`stream.lines(chunks)` is a lazy iterator of strings. Its input is a single-pass
iterable of arbitrary bytes chunks (possibly empty). Records are separated by
LF. Strip one CR only when immediately followed by LF. Preserve all other
characters including whitespace, bare CR and Unicode line separators. Decode
UTF-8 strictly, even at EOF. Emit empty terminated records, but not a phantom
record after a final LF. Emit a nonempty unterminated record at EOF.

Yield complete records before reading the next chunk or decoding a later
record, even if a later record is invalid UTF-8. Use linear time and space
bounded by the current chunk and longest record, not total input size.
Only the Python standard library is available.

Test: `python -m unittest discover -s tests`
