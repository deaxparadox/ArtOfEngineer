def classify_response(payload):
    """Convert an intentionally small subset of Responses API envelopes."""
    if not isinstance(payload, dict):
        return "invalid"
    if payload.get("status") != "completed":
        return "unavailable"
    texts = []
    output = payload.get("output")
    if not isinstance(output, list):
        return "invalid"
    for message in output:
        if not isinstance(message, dict):
            return "invalid"
        if message.get("type") != "message":
            continue
        content = message.get("content")
        if not isinstance(content, list):
            return "invalid"
        for part in content:
            if not isinstance(part, dict):
                return "invalid"
            if part.get("type") == "refusal":
                return "refused"
            if part.get("type") == "output_text" and isinstance(part.get("text"), str):
                texts.append(part["text"])
    return "text" if any(text.strip() for text in texts) else "invalid"


cases = [
    ({"status": "completed", "output": [
        {"type": "reasoning"},
        {"type": "message", "content": [{"type": "output_text", "text": "{}"}]},
    ]}, "text"),
    ({"status": "completed", "output": [
        {"type": "message", "content": [{"type": "refusal", "refusal": "Cannot answer"}]},
    ]}, "refused"),
    ({"status": "incomplete", "output": [
        {"type": "message", "content": [{"type": "output_text", "text": "{\"amount\":"}]},
    ]}, "unavailable"),
    ({"status": "completed", "output": []}, "invalid"),
    ({"status": "completed", "output": [{"type": "message", "content": None}]}, "invalid"),
]
for response, expected in cases:
    assert classify_response(response) == expected
print("Fixture classified text, refusal, incomplete generation, and missing output separately.")
