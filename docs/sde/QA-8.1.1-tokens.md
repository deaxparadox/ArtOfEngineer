<a id="topic-8-1-1"></a>
# 8.1.1 Tokens

Guide answers a contractor in English. A colleague asks the same question in Hindi and sends a badge emoji. The questions take up about the same space on screen, but the input meter records different counts. The team is about to enforce a request-size limit. Counting words would be easy. First it needs to find out what the model is counting.

## 8.1.1.1 Follow the text until the model can use it

A **tokenizer** encodes text into an ordered sequence of integers. Each integer is a **token ID**, a reference into that tokenizer's **vocabulary**. The vocabulary associates pieces of text or bytes, along with reserved symbols, with IDs. In a text model, an input lookup table maps each ID to a learned array of numbers called a **token embedding**. The model computes over those representations. On output, a decoder maps generated IDs back to the bytes or text they represent.

```text
text -> tokenizer -> token IDs -> learned input vectors
generated token IDs -> tokenizer decoder -> output text
```

Guide uses `C42` as a document reference. In the `o200k_base` encoding it becomes ID 34 for `C` and ID 4689 for `42`. The digits happen to share a token. ID 4689 is an index into this vocabulary. It does not encode the numeric value 42 or imply anything about document ordering. In `cl100k_base` the same `42` piece has ID 2983. Store the encoding identity alongside any persisted IDs you intend to decode later. For an existing model, use the tokenizer it was trained and configured to accept.

A **byte** is a unit of binary storage. **UTF-8** represents each Unicode code point, such as a letter or symbol, using one or more bytes. `len(text)` counts code points in a Python string. An on-screen character can consist of more than one code point, and a tokenizer can combine bytes across code points or split one code point across tokens. `🪪` is one code point and four UTF-8 bytes. In our run, three `o200k_base` pieces together formed those four bytes. If a renderer decodes each piece into text separately, it can encounter an incomplete character. Join the bytes or use an incremental decoder when working directly with raw token pieces. A provider's text stream can already handle decoding and may group tokens into larger text deltas.

## 8.1.1.2 See why a word may use more than one ID

One way to build a vocabulary is **byte-pair encoding** (BPE). In a simplified training trace, start with separate symbols in `bad`, `badge`, and `badges`. The adjacent pair `b` followed by `a` appears three times. Assume it wins a tie and training records a merge into `ba`. Now `ba` followed by `d` also appears three times, so a later merge can create `bad`. Encoding can reuse the learned piece `bad` in a form that never appeared in the training text. Frequent sequences can become larger pieces while uncommon forms remain representable as several smaller ones.

The merges for a deployed tokenizer were learned earlier. Encoding a contractor's message applies its existing rules. Real tokenizers may first split text according to their own patterns, and byte-based vocabularies can fall back to smaller byte pieces. Other tokenizer families learn pieces differently. The [Text Representation chapter](../gen_ai/QA-Text-Representation.md) develops those algorithms. For Guide's engineering decisions, the key observation is that a different vocabulary, whitespace boundary, script, or punctuation can change which IDs occupy the request. An extra newline after `?` changes the final ID in our English example even though the token count stays at five.

## 8.1.1.3 Count the rendered text with a real tokenizer

This fragment from the example uses `encode` to return IDs and `decode_single_token_bytes` to inspect the original piece bytes. Start with `C42, W9`. The first two IDs reconstruct `C42`, the comma has its own ID, and the fourth piece includes the space before `W`. Decoding the joined bytes restores the exact string, including its boundary whitespace.

```python
ids = encoding.encode(text)
pieces = [encoding.decode_single_token_bytes(token_id) for token_id in ids]
assert b"".join(pieces).decode("utf-8") == text
```

Run this example in a Python 3.13 virtual environment with `tiktoken==0.12.0`. Installing the package needs normal package access. The first load of each encoding can download its public vocabulary data. Subsequent runs can use the tokenizer cache. The example sends no policy text to a model or token-counting service.

```sh
python -m pip install 'tiktoken==0.12.0'
python code/8.1.1/inspect_tokens.py
```

Runnable file [inspect_tokens.py](code/8.1.1/inspect_tokens.py).

```python file=inspect_tokens.py
"""Inspect Guide's synthetic inputs with tiktoken 0.12.0."""

import tiktoken


QUESTION = "Who approves Saturday access?"
HINDI = "शनिवार की अनुमति कौन देता है?"
BADGE = "🪪"


def inspect(encoding, text):
    ids = encoding.encode(text)
    pieces = [encoding.decode_single_token_bytes(token_id) for token_id in ids]
    assert b"".join(pieces).decode("utf-8") == text
    return ids, pieces


def main():
    current = tiktoken.get_encoding("o200k_base")
    comparison = tiktoken.get_encoding("cl100k_base")
    ids, pieces = inspect(current, "C42, W9")
    assert ids == [34, 4689, 11, 486, 24]
    print(f"Source references: {ids} {pieces}")

    for text in (QUESTION, QUESTION + "\n", HINDI, BADGE):
        current_ids, _ = inspect(current, text)
        comparison_ids, _ = inspect(comparison, text)
        print(f"{text!r}: code_points={len(text)}, bytes={len(text.encode('utf-8'))}, "
              f"o200k={len(current_ids)}, cl100k={len(comparison_ids)}")

    assert len(current.encode(HINDI)) == 8
    assert len(comparison.encode(HINDI)) == 29
    assert len(current.encode(QUESTION)) == len(current.encode(QUESTION + "\n")) == 5
    assert current.encode(QUESTION)[-1] != current.encode(QUESTION + "\n")[-1]
    _, badge_pieces = inspect(current, BADGE)
    assert badge_pieces == [b"\xf0\x9f", b"\xaa", b"\xaa"]
    print(f"Badge emoji byte pieces: {badge_pieces}")


if __name__ == "__main__":
    main()
```

Python 3.13.11 with `tiktoken` 0.12.0 produced these counts. The Hindi request asks roughly the same question about who authorizes Saturday access.

| Input | Code points | UTF-8 bytes | `o200k_base` tokens | `cl100k_base` tokens |
| --- | ---: | ---: | ---: | ---: |
| `Who approves Saturday access?` | 29 | 29 | 5 | 5 |
| The English question followed by a newline | 30 | 30 | 5 | 5 |
| `शनिवार की अनुमति कौन देता है?` | 29 | 75 | 8 | 29 |
| `🪪` | 1 | 4 | 3 | 3 |

These measurements apply to the given strings and encodings. Collect representative samples before choosing a sizing rule for a language, a log format, or a tool payload. For a deployed request, a plain-text tokenizer can estimate visible strings. The provider may also count message boundaries, instructions, tool definitions, and other serialized input. Use the provider's supported count operation for the same model and request shape where available, and compare estimates with reported usage on completed requests. Budget for the text the model will generate as well.

## 8.1.1.4 Try it when the count stays flat

Guide's prompt template adds a newline after the question. The local counter still says five tokens. Can you assume the input IDs are unchanged or conclude that a cached prefix still matches?

**Worked answer.** The original final ID maps to `?`, and the edited final ID maps to `?\n`. The count alone cannot establish sequence equality. Check the rendered prefix and the cache rules from [6.7.4](QA-6.7.4-prompt-caching.md#topic-6-7-4) to determine whether the change falls inside the reusable part. The same size can permit a request without preserving exactly what the model sees. Next, use those counts to decide which parts of a full Guide request can fit together.

## Sources

- [Neural Machine Translation of Rare Words with Subword Units](https://arxiv.org/abs/1508.07909). Sennrich, Haddow, and Birch, 2016. Describes learning and applying BPE subword merges.
- [tiktoken 0.12.0](https://pypi.org/project/tiktoken/0.12.0/) and [the versioned encoding interface](https://github.com/openai/tiktoken/blob/0.12.0/tiktoken/core.py). Document the package and its ID and byte decoding behavior.
- [Counting tokens](https://developers.openai.com/api/docs/guides/token-counting). Explains provider counting of rendered message structure, tools, and other request inputs.

Verified on: 2026-12-28
