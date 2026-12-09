<a id="topic-2-1-7"></a>

# 2.1.7 Read large files without loading them fully

An import job reads a multi-gigabyte event export, counts records marked ready, and returns one number. Its result is tiny, yet the process runs out of memory before counting begins. The first implementation calls `read()`, then splits the returned text into lines. It has made the entire input—and additional representations of that input—part of its working state.

The obvious repair is to process one line at a time. That is a useful beginning, but it leaves a harder question: what if one line is itself enormous? A reliable reader needs a budget for the largest unit it accepts, not merely a promise to use a loop.

**Scope:** [study unit 2.1.7](README.md#topic-2-1-7), sequential local-file reading, text versus binary sizes, line and chunk boundaries, strict decoding, bounded records, resource ownership, and downstream retention. Prerequisites are [2.1.5 Iterators and generators](QA-2.1.5-iterators-and-generators.md#topic-2-1-5) and [2.1.6 Eager versus lazy collection building](QA-2.1.6-comprehensions.md#topic-2-1-6). The implementation counts events from a specified line-delimited format; it is not a general streaming parser for every file format.

**Setup:** Python 3.13, standard library only; verification uses CPython 3.13.11. Guided Python blocks run independently and use temporary files or in-memory byte streams. The final reference includes tests and creates no permanent input files. Assume finite, blocking, ordinary local files that remain unchanged while read. Network streams, compressed inputs, concurrent writers, and persistent checkpoints require additional contracts and are discussed only as limitations. All import scenarios are hypothetical.

## 2.1.7.1 Retain the answer, not every input record

A **file object** is a Python object providing access to an open stream of data. It has a current position; reads advance that position. In text mode, reads return strings after decoding stored bytes. In binary mode, reads return bytes directly.

Calling `file.read()` without a size requests the remaining contents. `readlines()` and `list(file)` collect all remaining lines into a list. Even a generator expression cannot undo an earlier whole-file read: iterating over `file.read().splitlines()` starts only after the input has already been materialized.

For a simple line-based job, iterate over the open file and update a running count. This fixture has two nonblank lines, with no newline at the end of the final line.

```python
from pathlib import Path
from tempfile import TemporaryDirectory

with TemporaryDirectory() as directory:
    path = Path(directory) / "fragments.txt"
    path.write_bytes(b"cover\n\nbody")
    nonblank = 0
    with open(path, "r", encoding="utf-8", errors="strict") as source:
        for line in source:
            if line.strip():
                nonblank += 1
    assert nonblank == 2
    assert source.closed
```

The first iteration obtains `"cover\n"`; `strip()` produces nonempty text, so the count becomes one. The next line is `"\n"`, whose stripped result is empty. The last iteration obtains `"body"`, making the count two. A final line need not end in a newline to be returned.

The `with` statement establishes a managed lifetime: after its block exits, the opened file is closed, including when an exception escapes the block. The name `source` remains usable for checking `closed`, but reading a closed file is invalid. This small ownership rule is enough here; implementing custom context managers belongs to 2.1.14.

Line iteration does not retain all previous lines unless our own code does so. Nevertheless, it must produce the current complete line. Its application memory therefore depends on the longest line, the decoding and I/O buffers, and any processing state. Calling it constant memory without qualifying the record size hides the main remaining failure mode.

## 2.1.7.2 State the unit of every limit

A byte is a unit of stored data. A Python string contains Unicode code points, the numerical values used to represent text. These units are not interchangeable: UTF-8 uses different byte lengths for different code points.

```python
from io import BytesIO, TextIOWrapper

encoded = "A€B".encode("utf-8")
assert len(encoded) == 5
assert len("A€B") == 3
with TextIOWrapper(BytesIO(encoded), encoding="utf-8") as text:
    assert text.read(2) == "A€"
    assert text.read(2) == "B"
with BytesIO(encoded) as binary:
    assert binary.read(2) == b"A\xe2"
    assert binary.read(2) == b"\x82\xac"
    assert binary.read(2) == b"B"
    assert binary.read(2) == b""
```

`BytesIO` supplies a binary file-like object backed by memory; the tiny fixture makes behavior reproducible without a disk file. `TextIOWrapper` adds text decoding around that binary stream. Its `read(2)` requests at most two characters, not two input bytes. The binary version requests at most two bytes and can stop in the middle of the euro sign's three-byte representation.

For ordinary text processing, `open(path, encoding="utf-8")` provides decoding and recognizes text line endings according to its `newline` setting. The default setting translates recognized universal line endings to `\n`, the line-feed character, abbreviated LF. Binary line reading instead uses the byte `b"\n"` as its terminator; a preceding carriage-return byte, abbreviated CR and written `b"\r"`, remains part of the returned bytes.

Use an explicit encoding when the file contract specifies one. Leaving it implicit can make behavior depend on the runtime's default encoding configuration. `errors="strict"` rejects invalid text rather than dropping or replacing bytes. Ignoring decode errors may be an intentional lossy import policy, but it changes data and should not be a quiet way to make malformed identifiers appear valid.

The size passed to a read limits the returned application object. A buffered file can read ahead internally, and the operating system can cache file data separately. A returned chunk limit is not an exact ceiling on process memory or operating-system cache use.

## 2.1.7.3 Use fixed chunks when records are irrelevant

A checksum, byte counter, or binary transform does not necessarily need line boundaries. A loop can request a fixed maximum chunk size, process each nonempty chunk, and stop when a blocking binary stream returns `b""` at end of file.

```python
from io import BytesIO

source = BytesIO(b"abcdefghij")
sizes = []
total = 0
while True:
    chunk = source.read(4)
    if chunk == b"":
        break
    sizes.append(len(chunk))
    total += len(chunk)
assert sizes == [4, 4, 2]
assert total == 10
```

The first request advances by four bytes, the second by four, and the third by the remaining two. The final request returns empty bytes, so the loop stops without counting another chunk. Four is a deliberately tiny teaching size, not a recommended production tuning value.

A positive short read is not a portable end-of-file signal for every stream. Continue until the empty result under this blocking-stream contract. Nonblocking streams have different states and can return `None` or raise errors indicating that no data is available yet; this loop is not their readiness protocol.

Chunking changes delivery boundaries, not file semantics. If a JSON object spans two chunks, parsing each chunk independently cannot recover that object. A parser needs state that carries unfinished records across boundaries, and that retained state needs its own size limit.

**Try it:** a consumer appends every chunk to `all_chunks`, then joins them at the end. Has chunked reading bounded its retained input?

**Answer:** no. Each read is limited, but the consumer keeps the entire history and may allocate another large result when joining. The reader and consumer must agree on what is retained.

## 2.1.7.4 Preserve decoder state across byte boundaries

The euro-sign example shows why independently decoding arbitrary binary chunks is unsafe. The bytes `b"A\xe2"` end with only the start of a UTF-8 sequence. They are not valid complete UTF-8 text on their own.

For ordinary text files, let the text wrapper manage that boundary. If an application must process a raw byte stream itself, an **incremental decoder** retains incomplete encoding state between calls. The final call must declare that input has ended so a truncated final sequence cannot remain silently pending.

```python
import codecs

pieces = [b"A\xe2", b"\x82\xac", b"B"]
decoder = codecs.getincrementaldecoder("utf-8")(errors="strict")
outputs = [decoder.decode(piece, final=False) for piece in pieces]
outputs.append(decoder.decode(b"", final=True))
assert outputs == ["A", "€", "B", ""]

truncated = codecs.getincrementaldecoder("utf-8")(errors="strict")
assert truncated.decode(b"\xe2", final=False) == ""
try:
    truncated.decode(b"", final=True)
except UnicodeDecodeError:
    pass
else:
    raise AssertionError("truncated UTF-8 was accepted")
```

After the first piece, A can be emitted but the euro-sign prefix must wait. The next two bytes complete that code point, allowing the decoder to emit it. The final empty call flushes pending state and confirms completion. In the second experiment the final call exposes the unfinished sequence as an error.

This decoder assembles characters, not application records. A newline-based parser still needs line framing; a CSV parser still needs its quote rules. Avoid solving one boundary problem and assuming the others have disappeared.

## 2.1.7.5 Bound a physical line before decoding or parsing it

Our event-export contract is deliberately specific: UTF-8 text, one JSON object per LF-delimited physical line, optional CR before LF, blank lines ignored, and a final object allowed without a trailing LF. JSON means JavaScript Object Notation, a textual representation of objects, arrays, and simple values. Each accepted object must contain a string field named `state`; we count those equal to `"ready"`.

A JSON string can contain an escaped newline, written as backslash followed by n, without splitting the physical record. A pretty-printed object spanning actual line breaks does not satisfy this format. JSON arrays containing the whole dataset are a different format as well.

Let a physical line's maximum byte length be B, including any CR and LF bytes. Read at most B + 1 bytes with binary `readline`. The extra byte distinguishes a valid line of exactly B bytes from an oversized prefix. Check length before decoding or JSON parsing.

```python
from io import BytesIO

source = BytesIO(b"abc\nxyz")
limit = 4
first = source.readline(limit + 1)
assert first == b"abc\n"
assert len(first) <= limit
second = source.readline(limit + 1)
assert second == b"xyz"
assert len(second) <= limit
assert source.readline(limit + 1) == b""

oversized = BytesIO(b"abcde\n")
prefix = oversized.readline(limit + 1)
assert prefix == b"abcde"
assert len(prefix) > limit
```

The first line's newline is its fourth byte, so it fits. The second line has three bytes and ends at file exhaustion, so it also fits. In the oversized case, the first five bytes already prove failure; there is no need to allocate the rest of the line. We stop the import rather than try to interpret an incomplete record.

```text
binary file
    |
    v
readline(B + 1) -> empty -> finished
    |
    v
length > B? ---- yes ---> reject import
    | no
    v
strict UTF-8 decode -> JSON parse -> validate -> count
```

The budget includes terminators intentionally. A payload that fits without LF may exceed the same budget with LF. Other applications may budget payload bytes separately, but they need a different, carefully specified boundary test. Binary framing also makes this budget independent of how many UTF-8 bytes each character uses.

**Try it:** the limit is four bytes. Should `b"abcd\n"` be accepted because it contains only four payload characters?

**Answer:** no. This contract measures the entire physical line, which has five bytes. Keeping units and terminators explicit prevents an accidental off-by-one exception to the limit.

## 2.1.7.6 Develop the parser and preserve useful failure context

The bounded reader will yield `(line_number, raw_bytes)` pairs. The counter first decodes each accepted line using UTF-8. A decoding error is reported with its physical line number, without echoing raw content that might contain private data. Blank decoded lines contribute nothing.

For a nonblank line, `json.loads(text)` constructs Python values from that one JSON document. Invalid JSON raises `JSONDecodeError`. A valid JSON list is still invalid for our event schema; so is an object with a missing or nonstring state. Parsing syntax and validating application meaning are separate steps.

The following small piece establishes that distinction before the complete file reader is assembled:

```python
import json

text = '{"state":"ready","document":"A"}'
event = json.loads(text)
assert type(event) is dict
assert type(event.get("state")) is str
assert event["state"] == "ready"
assert json.loads('["ready"]') == ["ready"]
```

`get("state")` returns the field value or `None` if it is absent; the type check therefore rejects a missing state as well. Extra fields are permitted. States other than ready are accepted strings but do not increment the count. This is a minimal schema for the lesson, not a complete event-validation standard.

The line-number wrappers below cover decoding errors, JSON syntax errors, and the explicit schema checks. Other failures, such as a parser recursion limit, an integer-conversion limit, or an I/O error, propagate without being relabeled as ordinary syntax errors. The owned file still closes when those exceptions leave its `with` block. Exception chaining preserves the original cause; do not treat the short top-level message as a guarantee that an entire captured traceback contains no input data.

The standard JSON decoder has additional policies: it accepts duplicate object names by retaining the last value, and accepts nonstandard numeric constants such as NaN, meaning “not a number,” by default. The example does not change those policies. Imports requiring strict duplicate rejection, restricted nesting, or a different numeric model need explicit decoder/schema rules in addition to the line budget.

## 2.1.7.7 Complete runnable reader and focused tests

`bounded_lines` borrows a blocking binary stream and never closes it. Its outer function validates the limit immediately, then returns an inner generator; that structure follows the timing rule from 2.1.5. The generator numbers physical lines, requests B + 1 bytes, rejects oversized input, and otherwise yields one line.

`count_ready_events` owns the file it opens. It validates the limit before opening the path, then closes the file on success or failure through `with`. Its count is local: a later malformed line causes failure rather than a misleading successful partial count. There are no external writes to roll back.

Save this self-contained reference as `bounded_event_reader.py` and run `python3 bounded_event_reader.py`.

```python
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


def check_limit(limit):
    if type(limit) is not int:
        raise TypeError("line limit must be an integer")
    if limit <= 0:
        raise ValueError("line limit must be positive")


def bounded_lines(source, limit):
    check_limit(limit)

    def generate():
        line_number = 0
        while True:
            raw = source.readline(limit + 1)
            if raw == b"":
                return
            line_number += 1
            if len(raw) > limit:
                raise ValueError(f"line {line_number}: byte limit exceeded")
            yield line_number, raw

    return generate()


def count_ready_events(path, limit=1024 * 1024):
    check_limit(limit)
    ready = 0
    with open(path, "rb") as source:
        for number, raw in bounded_lines(source, limit):
            try:
                text = raw.decode("utf-8", errors="strict")
            except UnicodeDecodeError as error:
                raise ValueError(f"line {number}: invalid UTF-8") from error
            if not text.strip():
                continue
            try:
                event = json.loads(text)
            except json.JSONDecodeError as error:
                raise ValueError(f"line {number}: invalid JSON") from error
            if type(event) is not dict or type(event.get("state")) is not str:
                raise ValueError(f"line {number}: expected object with string state")
            if event["state"] == "ready":
                ready += 1
    return ready


class TrackingBytes(io.BytesIO):
    def __init__(self, payload):
        super().__init__(payload)
        self.requests = []

    def readline(self, size=-1):
        if size <= 0:
            raise AssertionError("unbounded read attempted")
        self.requests.append(size)
        return super().readline(size)


class ReaderTests(unittest.TestCase):
    def test_real_file_blank_crlf_unicode_and_final_line(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "events.jsonl"
            text = ('{"state":"ready","note":"€"}\r\n\n'
                    '{"state":"waiting"}\n{"state":"ready"}')
            path.write_bytes(text.encode("utf-8"))
            self.assertEqual(count_ready_events(path, 128), 2)

    def test_empty_and_exact_boundary(self):
        self.assertEqual(list(bounded_lines(io.BytesIO(b""), 4)), [])
        source = io.BytesIO(b"abc\nxyz")
        self.assertEqual(list(bounded_lines(source, 4)),
                         [(1, b"abc\n"), (2, b"xyz")])
        self.assertFalse(source.closed)

    def test_oversized_line_stops_after_bounded_prefix(self):
        source = TrackingBytes(b"x" * 100)
        with self.assertRaisesRegex(ValueError, "line 1: byte limit"):
            next(bounded_lines(source, 8))
        self.assertEqual(source.requests, [9])
        self.assertEqual(source.tell(), 9)
        self.assertFalse(source.closed)

    def test_newline_counts_toward_limit(self):
        with self.assertRaisesRegex(ValueError, "byte limit"):
            list(bounded_lines(io.BytesIO(b"abcd\n"), 4))

    def test_validation_precedes_open(self):
        with patch("builtins.open") as mocked:
            for value, error in [(True, TypeError), (1.5, TypeError),
                                 (0, ValueError), (-1, ValueError)]:
                with self.subTest(value=value):
                    with self.assertRaises(error):
                        count_ready_events("unused", value)
            mocked.assert_not_called()

    def test_errors_include_line_number_and_close_owned_stream(self):
        cases = [(b"\xff\n", "invalid UTF-8"),
                 (b"{broken}\n", "invalid JSON"),
                 (b"[]\n", "expected object"),
                 (b'{"state":7}\n', "expected object"),
                 (b"{}\n", "expected object")]
        for bad, message in cases:
            with self.subTest(message=message):
                source = io.BytesIO(b'{"state":"ready"}\n' + bad)
                with patch("builtins.open", return_value=source):
                    with self.assertRaisesRegex(ValueError, "line 2: " + message):
                        count_ready_events("unused", 128)
                self.assertTrue(source.closed)

    def test_success_closes_owned_stream(self):
        source = io.BytesIO(b'{"state":"ready"}\n')
        with patch("builtins.open", return_value=source):
            self.assertEqual(count_ready_events("unused", 128), 1)
        self.assertTrue(source.closed)


if __name__ == "__main__":
    unittest.main()
```

The expected summary reports seven tests and `OK`; timing varies. The oversized-line test verifies a nine-byte request and nine-byte position change on a controlled in-memory stream for an eight-byte limit. That is evidence about application read behavior, not a measurement of operating-system read-ahead. The real-file test exercises actual UTF-8 file contents and the temporary-directory lifecycle; the owned-stream closure tests use injected file-like objects.

Under the stated byte budget, only bounded-size line bytes, decoded text, and one parsed event need to be live at a time, plus I/O buffers and parser bookkeeping. Parsed objects have allocation overhead and can retain more memory than their encoded bytes. Nested JSON may also exhaust parser recursion or CPU budgets; the byte limit is one input bound, not an exact resident-memory or execution-time guarantee. The running integer count grows in bit length with the answer, though it does not retain records.

Successful reading inspects the file sequentially; work includes bytes read, decoding, parsing, and schema checks. The program does not rescan earlier lines. No throughput or memory benchmark is claimed, and the illustrative default of 1,048,576 bytes is a configurable policy choice rather than a universal safe record size.

## 2.1.7.8 Keep the rest of the pipeline bounded too

A bounded reader feeding an ever-growing output list still retains an unbounded history. A dictionary of every distinct identifier grows with distinct IDs even when each record is small. A downstream queue that accepts work faster than workers finish also needs a capacity policy. The complete example avoids those accumulators because the desired result is only one count.

| Input and task | Useful reading unit | Remaining boundary to specify |
| --- | --- | --- |
| Trusted text with modest lines | Text iteration | Longest line and downstream retention |
| Binary checksum or transform | Fixed byte chunk | Decoder or record state, if later introduced |
| LF-delimited event import | Byte-bounded physical line | Per-record parser and schema rules |
| One huge JSON array | Format-aware incremental parsing | Parser buffers and emitted-value size |

Calling `json.load(file)` does not promise a bounded streaming traversal just because it accepts a file object; it returns the deserialized JSON document. A whole-document representation is a different contract from receiving one event at a time. Likewise, CSV records can span physical lines inside quoted fields, so splitting records at every newline would be incorrect for general CSV input. Use the format's parser and identify which record or field sizes it may retain.

If a generator opens a file inside its body, partial consumption leaves that file's lifetime attached to the suspended generator. Keep the owner explicit and close it on early stopping, as taught in 2.1.5. Returning a generator expression over a file from inside `with open(...)` is another trap: the `with` can close the file before the caller consumes it. This lesson's counter finishes all reads inside the owned block and returns only the scalar result.

Input changes are outside our assumptions. Reading an ordinary path does not establish a stable logical snapshot while another process rewrites the file. Retrying an import with external effects can repeat already-processed records; record identity, checkpoints, and idempotent writes must be designed separately. A byte offset is useful only with a defined file identity and a valid record boundary; a text stream's position token should not be casually treated as a raw byte offset.

Compressed input introduces another layer: a small encoded file can expand into much more data. Limits at the stored-file layer do not by themselves bound decoded records or total work. Treat each expansion, parser, and retained collection as its own boundary rather than assigning the entire pipeline the reader's chunk size.

**Independent exercise:** the event counter must instead return every distinct document ID. Can the current line budget still guarantee that the whole operation uses memory independent of file size? Propose a different design when the IDs cannot all fit in memory.

**Solution:** no. A Python set of IDs grows with the number and size of distinct IDs. Depending on requirements, put uniqueness into a persistent database with a unique key, partition work into bounded pieces with a later merge, or use an external sorting strategy. Each alternative changes storage, I/O, and failure behavior. The line budget remains useful, but it bounds record intake rather than the complete result.

Large-file processing is a decision about what may remain live after each step. Bound the record, preserve decoding and framing state, and give every retained result an owner; a loop then becomes part of a defensible memory model.

## Sources

- Python Software Foundation, [Python 3.13 Tutorial: Methods of File Objects](https://docs.python.org/3.13/tutorial/inputoutput.html#methods-of-file-objects). Supports whole-file reads versus line iteration, retained line terminators, final lines without terminators, and managed file lifetimes in the surrounding file-I/O discussion.
- Python Software Foundation, [Python 3.13: `io` stream interfaces, `IOBase.readline`](https://docs.python.org/3.13/library/io.html#io.IOBase.readline), with binary/text read interfaces and text positioning. Supports sized reads, binary LF framing, character-sized text reads, buffering distinctions, short-read qualifications, and text position tokens.
- Python Software Foundation, [Python 3.13: `open`](https://docs.python.org/3.13/library/functions.html#open). Supports text/binary mode, explicit encoding, decoding error policy, buffering, and newline translation.
- Python Software Foundation, [Python 3.13: IncrementalDecoder objects](https://docs.python.org/3.13/library/codecs.html#incrementaldecoder-objects). Supports state across decoding calls and final flushing/error handling for incomplete input.
- Python Software Foundation, [Python 3.13: JSON encoder and decoder](https://docs.python.org/3.13/library/json.html). Supports `loads` and decoding failures, file-to-document loading, resource concerns with untrusted input, duplicate-name handling, nonstandard numeric constants, and implementation limits. The bounded LF-delimited event format is an application contract developed for this lesson.

- Python Software Foundation, [Python 3.13: `csv.reader`](https://docs.python.org/3.13/library/csv.html#csv.reader), with the reader line-number discussion. Supports the distinction between physical input lines and CSV records that can span multiple lines.

Verification performed on CPython 3.13.11: all six independent guided examples executed successfully, and the complete reader passed seven unit tests. Checks covered actual temporary-file input, blank and CRLF lines, multibyte UTF-8, final lines without terminators, fixed chunk boundaries, incremental-decoder finalization, exact byte limits, bounded oversized-line requests, immediate configuration validation, malformed input, line-number context, and owned versus borrowed stream lifetimes. All six source URLs returned HTTP 200; documentation fragment anchors were checked. Numbering, relative links, ASCII diagram widths, and whitespace passed checks. README links all 40 QA files; earlier lessons and study checkbox states were preserved. No unresolved factual verification gaps were identified. No multi-gigabyte workload, process-memory measurement, throughput benchmark, compressed input, concurrent mutation, nonblocking stream, or remote integration was tested.

Verified on: 2026-12-09
