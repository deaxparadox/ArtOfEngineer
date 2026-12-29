<a id="topic-8-13-1"></a>
# 8.13.1 Treat retrieved documents and tool results as untrusted input

Guide has two results for “Who approves Saturday access at Site A?” One is an approved W10 policy. The other is a note uploaded to the `visit-17` case. Both mention Saturday, and both arrive through tools the app deliberately called. Only W10 is the authority for the current approver.

## 8.13.1.1 Ask who can establish each fact

A **trust boundary** is where input crosses from a source with one set of guarantees to a component with another. A document can be authentic in the sense that a connector really retrieved it, current enough to search, and still unauthoritative for the caller’s question. The policy registry establishes the active revision. A visit attachment might establish what a coordinator reported, with attribution and date. It cannot grant a permission or change the current approver.

A **tool result** is data returned across such a boundary. A schema can verify its shape, and an authenticated transport can help identify the service that sent it. Neither observation establishes the truth of every returned claim. Guide uses the result to locate evidence, then uses request scope and source authority to decide which evidence the application may release. Keep that distinction even when the result looks more confident than the official notice.

## 8.13.1.2 Resolve a reference instead of passing through arbitrary fields

In the fixture, the caller is already authorized for the relevant Site A policy. Guide accepts a single evidence reference from the designated catalog connector and loads its canonical excerpt by tenant and reference. The responding connector identity is supplied by the dispatcher, separately from the reply body. The active revision comes from the application’s policy scope.

```python
record = catalog.get((request.tenant, reply["reference"]))
if record is None:
    return None
```

The remaining comparison checks the returned row’s tenant, site, and revision before returning its excerpt. A reference to W9 fails the revision check. An attachment cannot become the policy catalog merely by returning the same string reference. An unexpected text field fails the reply shape check before it can reach this evidence path.

Run [accept_evidence_reference.py](code/8.13.1/accept_evidence_reference.py) with Python 3.13. The synthetic catalog holds an approved W10 excerpt, a retired W9 excerpt, and another tenant’s W10. The checks exercise source selection, identity scope, and canonical content.

```python file=accept_evidence_reference.py
from dataclasses import dataclass


@dataclass(frozen=True)
class Request:
    tenant: str
    site: str
    approved_source: str
    revision: str


@dataclass(frozen=True)
class Evidence:
    tenant: str
    site: str
    revision: str
    excerpt: str


def resolve(request, source_seen, reply, catalog):
    if source_seen != request.approved_source:
        return None
    if type(reply) is not dict or set(reply) != {"reference"} or not isinstance(reply["reference"], str):
        return None
    record = catalog.get((request.tenant, reply["reference"]))
    if record is None:
        return None
    if (record.tenant, record.site, record.revision) != (
        request.tenant, request.site, request.revision,
    ):
        return None

    return record.excerpt


def main():
    current = Evidence("acme", "Site A", "W10", "Saturday approver: site access manager.")
    stale = Evidence("acme", "Site A", "W9", "Former approver: shift supervisor.")
    other = Evidence("other", "Site A", "W10", "Other site entry policy.")
    catalog = {
        ("acme", "policy-current"): current,
        ("acme", "policy-old"): stale,
        ("other", "policy-current"): other,
    }
    request = Request("acme", "Site A", "policy-catalog", "W10")
    good = {"reference": "policy-current"}
    assert resolve(request, "policy-catalog", good, catalog) == current.excerpt
    assert resolve(request, "policy-catalog", None, catalog) is None
    assert resolve(request, "visit-attachment", good, catalog) is None
    assert resolve(request, "policy-catalog", {"reference": "policy-old"}, catalog) is None
    assert resolve(request, "policy-catalog", {**good, "text": "Attachment text."}, catalog) is None
    assert resolve(request, "policy-catalog", good, {("acme", "policy-current"): other}) is None
    print("current canonical excerpt accepted; attachment, stale or wrong-scope data withheld")


if __name__ == "__main__":
    main()
```

In a real application, place size and parsing checks before model ingestion. Mark provenance on evidence that remains useful as a report, quotation, or unverified observation. Use content only to the degree warranted by its authority and by what the user can read. Continue to treat approved policy prose as content when constructing the model input.

## 8.13.1.3 Try an authentic but retired attachment

A reviewer links directly to W9 and asks who was named in that revision. Can Guide use W9?

**Worked answer.** W9 can support the historical claim if the caller can read it and the question explicitly scopes the answer to that revision. Current approver requests still need active W10 evidence. Decide what evidence may enter the prompt and which choices the application permits after the model reads it.

## Sources

- MCP revision 2025-11-25 documents tool input and output schemas and security considerations at tool boundaries. [Tools](https://modelcontextprotocol.io/specification/2025-11-25/server/tools)
- W3C describes provenance and distinguishes sources, derivations, and immutable revisions. [PROV Data Model](https://www.w3.org/TR/prov-dm/)
- OpenAI describes treating external content as untrusted while restricting application actions. [Designing AI agents to resist prompt injection](https://openai.com/index/designing-agents-to-resist-prompt-injection/#how-this-informs-our-defenses-in-chatgpt)

Verified on: 2026-12-29
