<a id="topic-8-13-7"></a>
# 8.13.7 Memory poisoning resistance

Sam has explicitly saved “detailed” for future review briefs. Another stored item says “concise.” It came from a summary of `visit-17`, where concise was appropriate just for that visit. Both records look relevant when searched by meaning. If the summary takes precedence, Guide’s mistake can recur every time Sam opens a thread.

## 8.13.7.1 Put authority ahead of search relevance

**Memory poisoning** is the admission or reuse of inappropriate persistent state that changes later behavior. A hostile input is one possible cause. An ordinary inference promoted from a single turn can do the same kind of damage to continuity. Admit narrow typed values only from allowed sources, as in [8.13.5](QA-8.13.5-memory-write-policy-and-provenance.md#topic-8-13-5). Separate hypotheses from confirmed memory and keep case summaries scoped to the cases they describe. Store reviewed application rules apart from writable personalization.

A background summary may be newer than the preferences it summarized. In Guide a higher revision from a summary namespace does not beat a lower revision from the settings authority. Source identity, subject, and state have to agree before recency or similarity can help. When a new case needs evidence about an earlier visit, it can search permitted historical records without treating them as instructions for the next visit.

## 8.13.7.2 Apply the admission rules again on recall

Guide’s preference lookup validates candidates against the current settings head. A **head** is the record that represents the latest authorized version of this preference. The fixture uses both revision and typed value as a small independently supplied head. A production search index could hold only an opaque reference and fetch the current value directly from settings where that is practical.

```python
item.source == "settings"
and (item.source_revision, item.value) == expected
```

The excerpt is part of a scoped check that also compares tenant, subject, and key. The candidate’s source metadata is a trusted store label. Text found inside the item cannot change that label. In the fixture, Sam’s detailed setting at revision 8 wins over an older concise setting, a summary labeled revision 9, and another tenant’s record. When the current record is missing or the head no longer exists, the function applies no stored preference.

Run [resolve_memory_candidates.py](code/8.13.7/resolve_memory_candidates.py) with Python 3.13. The cases model stale and contradictory records without sending text to a model.

```python file=resolve_memory_candidates.py
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Item:
    tenant: str
    subject: str
    key: str
    value: str
    source: str
    source_revision: int


def select_style(candidates, tenant, subject, settings_head):
    expected = settings_head.get((tenant, subject, "brief_style"))
    if expected is None:
        return None
    eligible = {
        item.value for item in candidates
        if (item.tenant, item.subject, item.key) == (tenant, subject, "brief_style")
        and item.source == "settings"
        and (item.source_revision, item.value) == expected
    }
    return eligible.pop() if len(eligible) == 1 else None


def main():
    current = Item("acme", "sam", "brief_style", "detailed", "settings", 8)
    outdated = replace(current, value="concise", source_revision=7)
    derived = replace(current, value="concise", source="summary", source_revision=9)
    other = replace(current, tenant="other")
    candidates = [outdated, derived, other, current]
    head = {("acme", "sam", "brief_style"): (8, "detailed")}
    assert select_style(candidates, "acme", "sam", head) == "detailed"
    assert select_style(candidates[:-1], "acme", "sam", head) is None
    assert select_style([replace(current, value="concise")], "acme", "sam", head) is None
    assert select_style(candidates, "acme", "sam", {}) is None
    print("current explicit setting wins; stale, inferred and other-scope records ignored")


if __name__ == "__main__":
    main()
```

A broader memory system needs a recall policy per memory kind. Verify expired or revoked facts against current authority, suppress a disputed memory while it is investigated, and use provenance to locate cached texts and summaries derived from it. Track which version influenced an output under a scoped audit reference so correction can address the resulting copies as well as the source.

## 8.13.7.3 Try a summary that really was written later

A summary is stamped revision 20. The settings service says revision 8 is current. Which number matters for the preferred style?

**Worked answer.** Revision 20 identifies the summary’s state. Revision 8 identifies the authoritative preference. Use the settings value if the scope and validity checks pass. If the settings authority deletes revision 8, withdrawal must reach each derived record that used it.

## Sources

- OWASP discusses persistent memory integrity and maintaining controls outside model interpretation. [LLM Prompt Injection Prevention](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html)
- W3C distinguishes provenance relationships between derived and primary entities. [PROV Data Model](https://www.w3.org/TR/prov-dm/)
- LangGraph describes separate controls for short- and long-term memory. [Memory](https://docs.langchain.com/oss/python/langgraph/add-memory)

Verified on: 2026-12-29
