<a id="topic-8-10-9"></a>
# 8.10.9 Stable document/chunk IDs, provenance, and citations

On Monday, Guide answers “Ask the site access manager” and cites chunk 417. On Tuesday an index rebuild inserts a new manual before that one, and row 417 points to the Site A map. The answer was grounded when Guide wrote it. The citation now gives the reviewer no way to verify it.

## 8.10.9.1 Give each kind of change the right identity

An index row number tells Guide where a vector sits in one particular build. A stable **document ID** names the logical source across versions, for example `(acme, weekend-entry-policy)`. Use the source system’s durable object identity where possible. A tenable fallback is a catalog-issued ID bound to an upstream key, with a record of any moves. Display paths and URLs can change when a document is renamed or moved.

A **revision** names an immutable state of the source, such as the approved W10 notice. A **chunk ID** identifies a particular extracted fragment of that revision. Guide might derive a chunk key from the tenant, durable document ID, source revision, extraction/chunking version, and source locator. Reprocessing the same input with the same pipeline and boundary reproduces that key. If a later parser splits the paragraph at a new boundary, its chunk needs its own identity. Both chunks can still point to the same part of W10 as evidence.

```text
(acme, weekend-entry-policy) -> stable source identity
  W9  -> retired revision, shift supervisor
  W10 -> approved revision, site access manager
    parser-v2 / approver / 84-115 -> evidence span
       dense row 417 in build A, row 92 in build B
```

The span uses illustrative offsets. Offsets must specify what they count, such as Unicode characters or UTF-8 bytes, and the exact representation they address. For a PDF you might retain page number and location on the page alongside extracted-text offsets. Local section titles can help readers navigate. Repeated section titles still need an unambiguous locator.

## 8.10.9.2 Preserve enough provenance to verify an answer

**Provenance** is the record of where data came from and what transformed it. When Guide finds W10, the hit carries its key and ranking metadata. The citation resolver takes that key, checks authorization, and associates W10’s exact revision and source location with the displayed excerpt. It can render a stable URL for the approved revision or an authorized viewer link that resolves the revision. A citation to “latest” alone can silently change what an old answer appears to quote.

An excerpt can include a heading injected for retrieval, normalization of line breaks, or text from a neighboring paragraph. Keep the original source range distinct from the search representation. The answer can cite the exact span even if the vector was computed from extra surrounding words. If the model proposes its own citation labels, resolve only labels from the actual evidence set and check that each cited span supports the claim. An ID can establish provenance and still be paired with an unsupported statement.

Keep revision-specific provenance separate from index-build metadata such as the embedding model, index generation, and rank. That makes it possible to diagnose why a new model found a span while keeping the citation stable. A content digest, a compact fingerprint of the bytes, can help detect reused embedding inputs. Identical wording can occur in multiple documents with different authority and permissions, so the digest is a poor document or citation key.

## 8.10.9.3 Try a same-text replacement

The W10 approver paragraph moves from page 2 to page 3 in W11 and its wording is identical. Which information can remain the same?

**Worked answer.** The logical document ID stays. The revision, location, and revision-scoped chunk identity change. An embedding can be reused if its complete input, model, and preprocessing are unchanged and the reuse policy permits it. The citation still resolves to W10 page 2 for the earlier answer, subject to present-day access and retention. With those identities in hand, a worker can process a new revision without recreating all of Guide’s evidence on every delivery.

## Sources

- W3C distinguishes a source entity from a derived entity, revision, and quotation. [PROV Data Model, Derivation](https://www.w3.org/TR/prov-dm/#term-Revision)
- RFC 5147 illustrates character and line ranges tied to a precise `text/plain` representation. [URI Fragment Identifiers for the text/plain Media Type](https://www.rfc-editor.org/rfc/rfc5147.html)
- Microsoft explains how chunk boundaries and added context change the representation sent to an embedding model. [Chunk documents for vector search](https://learn.microsoft.com/en-us/azure/search/vector-search-how-to-chunk-documents)

Verified on: 2026-12-29
