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
