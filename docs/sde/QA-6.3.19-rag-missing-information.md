<a id="topic-6-3-19"></a>
# 6.3.19 RAG is missing information

Guide says it cannot find weekend access instructions. The Acme editor can show the approved paragraph on page 22 of the manual. The final model input contains nearby weekday instructions. Before increasing the number of retrieved passages, find the first boundary at which page 22 stopped being eligible or stopped being available.

## 6.3.19.1 Trace one known source passage forward

Start with the expected tenant, effective revision, page, and permission for this requester. Check extraction output, chunk creation, index presence, candidate results, access filters, reranking, and the final request. Distinct failures leave distinct evidence. A paragraph absent from extracted text points to ingestion. A paragraph present in the current index but absent from candidates suggests search, filtering, or ranking. A candidate missing only from the final request sends you to prompt assembly.

Here page 22 is a scan. The ingestion job marked the file complete even though it extracted no text from that page. Searching more candidates from the same unchanged index will not find missing material. **Optical character recognition** (OCR) extracts machine-readable text from a page image. Verify that the ingest flow can use OCR on these pages and retain document and page provenance, meaning a record of where each passage came from.

## 6.3.19.2 Restore coverage without widening eligibility

Keep Guide's insufficient-evidence outcome for affected queries and surface the original document only where the requester is authorized. Replay the affected revision through the corrected ingest step and verify that its indexed passage comes from the right page and remains restricted to the right tenant and audience. Test both exact lookups and representative questions. Measure context recall on labeled questions. For this drill, count how many expected authorized facts reach the model and divide by the number the questions require. Also check for unrelated and unauthorized material, which added recall alone would conceal. The [document pipeline in 5.5.17](QA-5.5.17-document-intelligence-pipeline.md#topic-5-5-17) develops stage-level validation and page provenance.

## 6.3.19.3 Try it with a deliberate restriction

The weekend instructions were correctly indexed for supervisors. The employee who asked is not a supervisor. Should the retriever be tuned to find the paragraph anyway?

**Worked answer.** Test the paragraph's availability with an authorized supervisor account. For the employee, retain the correct restriction and return an appropriate insufficient-evidence result. Retrieval recall must be judged against facts the requester is allowed to receive.

## Sources

- Lewis et al., NeurIPS (2020). A retriever supplies external evidence to a generator. [Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks](https://arxiv.org/abs/2005.11401)
- OpenAI. Retrieval evaluation, evidence coverage, and Q&A over documents. [Evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices)

Verified on: 2026-12-28
