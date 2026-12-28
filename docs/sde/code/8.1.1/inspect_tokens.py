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
