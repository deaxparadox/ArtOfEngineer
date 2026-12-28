<a id="topic-6-3-31"></a>
# 6.3.31 Your debugging stories from project evidence

An interviewer asks for a production failure you diagnosed. Four examples from your project notes fit, but they answer different follow-up questions. Vocalyst is an incident-diagnosis and handoff story. VoiceOps AI demonstrates a measured improvement to one tool. StructureIQ supplies separate stories about processing a large document and about invented hardware variants. Keep the evidence for each story attached to the claim it supports.

## 6.3.31.1 Vocalyst and the three-day rescue

Use the June 22–24, 2026 work on the existing Vocalyst system to show how you followed a live symptom across layers. The notes say five phone-call transcripts were examined, along with code and commit history. The apparent model confusion was partly the system's own synthesized voice returning as caller audio. **Barge-in** is the caller's ability to interrupt playback. Inspect what the speech recognizer labeled as caller speech and what the orchestrator accepted as a turn before attributing repeated replies to model reasoning. Booking also had its own entry conditions. Testing transcripts against the booking detector revealed phrase and context mismatches that could keep legitimate meeting requests from reaching the handler.

The roadmap says “9 root causes.” The project notes actually list nine investigation entries. The sample-rate hypothesis was ruled out, and the endpointing discrepancy depended on the deployed value. Use the distinction in your answer.

| Investigation entry | What the note records |
| --- | --- |
| Phone call barge-in re-enabled | Configuration regression found in commit history |
| Two-character partial speech threshold | Short noise or speech fragments could trigger interruption |
| Return of playback audio | Echo could be transcribed as the caller's next turn |
| Missing confidence gate | Weak final transcripts could initiate a model turn |
| Endpointing discrepancy | Example and code defaults differed, so actual deployed value matters |
| Late participant selection | Changing it after speech-recognition session creation had no effect in this implementation |
| Sample-rate hypothesis | Ruled out after checking the audio stream library's behavior |
| Retrieval instruction framing | The report flagged overconfident use of uncertain evidence |
| Small output budget | The report flagged truncated spoken replies as a possible consequence |

The pilot branch documents echo filtering, confidence and interruption changes, and booking flow fixes. The separate LiveKit worker design belongs to a later part of the account. A strong follow-up is a controlled comparison of genuine caller interruption, silence or noise, and echoed playback, with booking checks covering an actual offered slot and a missing date or time. The project notes document the investigation and implementation. Cite any raw call trace or test artifacts you have personally retained when claiming broader production validation.

## 6.3.31.2 VoiceOps AI and the round trips behind one slow tool

The notes record the Executive Agent's `list_emails` tool falling from roughly 11 seconds to 2.1 seconds during live before-and-after verification. An **N+1** pattern begins with one operation to fetch a list, then adds a separate operation for each of N items. Trace the inbox card request to repeated per-email lookups and show how a batched read fetched the required details together. The observed timing is for one tool under the recorded live verification. A repeated benchmark, measured variance, and the exact tested inbox size are not documented in the cited notes. To defend the mechanism, describe the expected change in round trips as the list grows and how you would check output parity and payload size.

## 6.3.31.3 StructureIQ and the two different ways a report fails

The pipeline findings report that `pdfplumber` crashed or timed out around 50 pages in a large-file test, while `pypdfium2` extracted text from a 167-page test document in about two seconds. The findings record high memory use with the earlier library and page-on-demand loading with the latter. State which stage the number describes: text extraction. The notes do not give paired timings across the complete classification, rendering, model extraction, and aggregation pipeline. Use [6.3.8](QA-6.3.8-worker-memory-growth.md#topic-6-3-8) to explain how you would reproduce memory behaviour for the same file, stage, and concurrency limit.

The client review separately documents a report that invented hardware variants. A schema can require a model identifier, quantity, and source reference. A positive catalog **allowlist**, the set of valid identifiers for acceptance, checks whether the proposed variant exists. Source validation is still required to establish that a valid item appears on the plan and that its quantity follows from the evidence. The decision log proposes data-layer checks and provenance for this problem. Present the observed defect and the proposed guard separately unless you can show the implemented validation and a regression result for the affected case.

## 6.3.31.4 Try four follow-up questions aloud

Prepare a short answer for each prompt. How did the rescue findings rule out a theory? What exactly was timed before and after the N+1 change? What did the 167-page result establish? What would a schema-valid but unsupported hardware variant teach you?

**Worked answer.** The speech sample-rate suspicion was checked against the stream implementation and dropped. The observed latency belonged to the live `list_emails` call. The larger document demonstrated text extraction within the tested setup. A schema-valid claim can still fail the catalog or the source check. Bring one record supporting each answer. If the interviewer asks for a result outside the available evidence, explain the next check that would establish it.

## Sources

- Aifficient AI project contribution notes (June 2026). Five transcripts, the nine-entry report, the booking detector, pilot scope, and later design work. [Vocalyst rescue investigation and contribution](../../../project-analysis/aifficient-ai/nitish-contribution.md)
- VoiceOps AI project interview notes. Live list-emails timing, repeated detail fetches, and limits of the observation. [VoiceOps AI technical Q&A](../../../project-analysis/interview-prep-qa/voiceops-ai.md)
- StructureIQ pipeline findings (May 2026). Library trials and the scope of the 167-page result. [Pipeline Research Findings](../../../structureiq/docs/pipeline-findings.md)
- StructureIQ client review notes (June 2026). Observed fabricated variants. [Client Review of Extraction Results](../../../structureiq/docs/analysis-2026-06-20/07-melvin-meeting-2026-06-23.md)
- StructureIQ decision log (June 2026). Proposed provenance, schema, and catalog validation boundaries. [Extraction Decision Log](../../../structureiq/docs/analysis-2026-06-20/03-decision-log.md)

Verified on: 2026-12-28
