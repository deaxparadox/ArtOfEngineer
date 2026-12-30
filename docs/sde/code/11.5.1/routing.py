def route_document(page_count: int) -> str:
    if page_count < 1:
        raise ValueError("a document must contain a page")
    return "bulk" if page_count > 25 else "interactive"


if __name__ == "__main__":
    assert route_document(25) == "interactive"
    assert route_document(26) == "bulk"
    print("25 pages use interactive routing. 26 pages use bulk routing.")
