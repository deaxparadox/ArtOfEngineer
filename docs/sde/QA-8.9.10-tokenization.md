<a id="topic-8-9-10"></a>
# 8.9.10 Tokenization

Guide estimates how much room it needs for “Site A,” a policy ID such as `W10`, and the Hindi word “अपडेट.” Counting characters or whitespace-separated words gives plausible budgets. When the application sends that evidence, a leading space can change a token ID and one visible character can straddle multiple tokens. The model reads the tokenizer's sequence, so its boundaries determine what Guide can fit and where it can trim.

## 8.9.10.1 Build a vocabulary of reusable pieces

[8.1.1](QA-8.1.1-tokens.md#topic-8-1-1) introduced tokens as discrete units the model can receive. A **tokenizer** maps input to integer IDs according to a particular vocabulary and segmentation algorithm. A byte-oriented tokenizer can begin with the bytes of text, commonly encoded using UTF-8. A **subword** is a reusable text piece, smaller than a whole word in some contexts and larger in others. A frequently used word can become one token, while a rare identifier can be a sequence of several pieces.

**Byte pair encoding** (BPE) builds larger pieces through ordered pair merges. A simplified training example starts with the pieces `b a d g e`. If the learned merge order combines `b a`, then `ba d`, then `g e`, then `bad ge`, the sequence becomes `badge`. In training, a common approach selects frequent adjacent pairs from a corpus. At encoding time the vocabulary and merge priorities are fixed. Each exact tokenizer can have additional splitting rules, match priorities, normalization behavior, and special IDs. The toy merge list here illustrates the mechanism. It does not reverse-engineer the actual vocabulary.

A **special token** represents a structural marker chosen by the model or serving protocol. Literal user text must be processed by the correct application and tokenizer interface, with structural tokens supplied where the model expects them. Different model families can segment the same text differently. If you change the tokenizer or message format, reevaluate token counts, length limits, and the model's compatible vocabulary.

## 8.9.10.2 Inspect bytes before trusting a visual boundary

The lab names `cl100k_base` explicitly and uses `encode_ordinary` for plain text. `decode_single_token_bytes` returns the raw bytes for one ID. A UTF-8 character can span several bytes. In “अपडेट,” the first character's bytes straddle the first two tokens, so the first token alone is an incomplete UTF-8 sequence. Joining token bytes before decoding restores the original string.

```python
token_ids = encoding.encode_ordinary(text)
chunks = [encoding.decode_single_token_bytes(token_id) for token_id in token_ids]
assert b"".join(chunks) == text.encode("utf-8")
```

Likewise text concatenation can alter segmentation. The separately encoded pieces `bad` and `ge` contribute IDs `14176, 713`. Encoding the joined word `badge` produces ID `32624`. Both sequences decode to the same word, but they contain different numbers of tokens. Measure the resulting assembled input when a token boundary matters. Counting pieces separately is reliable only when the request format guarantees the relevant boundaries or you measure the actual packed format.

Run `python code/8.9.10/inspect_token_boundaries.py` with Python 3.13 and `tiktoken==0.12.0`. The first run may download the public encoding vocabulary. The script tokenizes locally and sends no request to a model. [inspect_token_boundaries.py](code/8.9.10/inspect_token_boundaries.py)

```python file=inspect_token_boundaries.py
"""Inspect byte boundaries and joined text with a pinned tokenizer."""

import tiktoken


def main():
    encoding = tiktoken.get_encoding("cl100k_base")
    pieces = ("Site A", " Site A", "W10", "badge", "अपडेट")
    for text in pieces:
        token_ids = encoding.encode_ordinary(text)
        chunks = [encoding.decode_single_token_bytes(token_id) for token_id in token_ids]
        assert b"".join(chunks) == text.encode("utf-8")
        assert encoding.decode(token_ids) == text
        print(repr(text), token_ids, chunks)

    separate = encoding.encode_ordinary("bad") + encoding.encode_ordinary("ge")
    joined = encoding.encode_ordinary("badge")
    assert separate == [14176, 713] and joined == [32624]
    assert encoding.decode(separate) == encoding.decode(joined) == "badge"
    print("Separately encoded:", separate, "encoded together:", joined)


if __name__ == "__main__":
    main()
```

“Site A” began with ID 18060, while “ Site A” began with 13207. Both ended with the same space-prefixed `A` token. `W10` encoded as `[54, 605]`. These observations are for the named encoding, so use the serving tokenizer before applying the context accounting in [8.1.2](QA-8.1.2-context-window.md#topic-8-1-2).

## 8.9.10.3 Try it after trimming a tool result

A UI decodes each token separately and concatenates the resulting strings. It shows replacement characters in the Hindi text even though the model received valid content. What should the UI change?

**Worked answer.** Buffer bytes until they form complete UTF-8 characters or use an incremental decoder intended for that stream. Decode the full token sequence when a complete string is available. A token boundary is an input representation boundary. The next question is how the model uses the positions of those inputs to distinguish source IDs and their qualifiers.

## Sources

- Sennrich et al., 2016. Adapts pair merges to construct reusable subword units. [Neural Machine Translation of Rare Words with Subword Units](https://arxiv.org/abs/1508.07909)
- Documents the tested Python package and its BPE tokenizer. [tiktoken 0.12.0](https://pypi.org/project/tiktoken/0.12.0/)
- Implements ordinary-text encoding and raw token byte decoding. [tiktoken 0.12.0, core.py](https://github.com/openai/tiktoken/blob/0.12.0/tiktoken/core.py)

Verified on: 2026-12-29
