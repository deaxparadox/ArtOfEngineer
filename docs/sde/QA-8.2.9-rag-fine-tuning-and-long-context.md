<a id="topic-8-2-9"></a>
# 8.2.9 RAG vs fine-tuning vs long context

Acme publishes `W10`. For Site A, the site access manager now approves Saturday access. Yesterday the shift supervisor did, under `W9`. Guide must answer both “Who approves now?” and “Who was responsible yesterday?” The new rule changes one sentence, yet it tests three things at once. Guide needs to find the applicable revision, respect what the caller may see, and explain the answer using that revision.

## 8.2.9.1 Start with a case whose documents are already known

Suppose an Acme reviewer opens a case in Guide. The application already knows the tenant, site, and relevant period and can load an authorized case packet containing the badge rule `C42`, both weekend revisions, and the official effective dates. The reviewer asks, “What changed in the approval process, and does the badge duration change?” Guide can give the packet directly to the model. The answer should cite `W9` for the shift supervisor, `W10` for the site access manager, and `C42` for the seven-day contractor badge rule. This packet lets the model compare two versions in one request.

**Long context** here means supplying a substantial body of material directly in the model input. The [context window in 8.1.2](QA-8.1.2-context-window.md#topic-8-1-2) is the amount of material the model can process in one request, measured in tokens. Budget for the instructions, evidence, and expected output. Including a packet keeps the full comparison available, but the model can still confuse which revision applies or overlook a sentence in the middle. In experiments on document question answering and key-value retrieval, Liu and colleagues observed that answer quality could vary with where the relevant information appeared in the input. For Guide, that gives a concrete test. Move `W10` from the top to the middle of the packet and see whether the same present-day question still receives the right answer and citation.

## 8.2.9.2 Find the packet when nobody has assembled it

Most Guide sessions open with a question and no case attached. A user asks, “I’m coming in Saturday. Who signs off, and how long is my badge good for?” If Guide can establish the site, date, and badge class, it can search the corpus for the passages that apply. **Retrieval-augmented generation (RAG)** selects external evidence for the request and presents it to the model. The index from [8.2.8](QA-8.2.8-large-document-indexes.md#topic-8-2-8) reduces the material that must be searched or sent. For a date after the change, the applicable evidence is `W10` and `C42`. For a question explicitly about yesterday, it is `W9` and `C42`. An effective date is part of eligibility. Treating it as a ranking preference could let a more similar passage from the wrong revision win.

Retrieval can miss a relevant paragraph or lag behind publication. Direct packet loading can also lag if it reads stale state. Both paths need an approved version catalogue and authorization before passing evidence to the model. A caller who is permitted to read `C42` alone can receive the badge duration. Guide has to leave the approver unconfirmed for that caller. The revision ID and location should accompany every selected passage so Guide can check its citations against the evidence it actually used. A bigger context window can help RAG too. When a question needs several related sections, it gives the application room to include all of them after retrieval.

## 8.2.9.3 Change behavior after checking the evidence path

Now give the model the correct packet and inspect its reply. It names the right approver but writes an ambiguous paragraph that fails to label which rule applies today. The missing behavior is clear. Guide should give the current answer first, label any comparison with the effective date, and leave an unsupported field blank or explicitly unconfirmed. Try expressing that requirement through instructions, examples, or the [structured output in 8.1.6](QA-8.1.6-structured-output.md#topic-8-1-6). A schema can require an effective-date field. The application still needs to verify the date against the source.

**Fine-tuning** trains an existing model further, changing parameters that shape its responses. If the same writing or evidence-handling problem persists across representative cases, training on carefully reviewed examples gives Guide another way to teach the behavior. A model can absorb facts during training as well. Once `W10` takes effect, the deployment still needs a way to supply that revision immediately, resolve historical questions, and keep restricted facts from callers without access. Training on old approval answers supplies none of those controls. Ovadia and colleagues compared unsupervised fine-tuning with retrieval on knowledge-intensive tasks and found retrieval more effective in their setting. For Guide, the practical distinction is testable. Update the authoritative source and check that both retrieval and packet loading follow the change even when the deployed model is unchanged.

## 8.2.9.4 Compare one change at a time

Run both retrieval and direct context on the same set of requests for which a complete authorized packet fits. Use the same model, instructions, answer budget, and expected citations. Count cases where the retriever omits `W10` separately from cases where the model sees `W10` and still answers with `W9`. Keep broad questions whose source set exceeds the input budget as a separate cohort. They reveal whether the direct-context path is even eligible, and forcing a truncated packet into the common comparison would obscure that distinction.

To evaluate tuning, give the base and tuned models identical evidence and instructions. Hold out whole policy revision families from the tuning examples so near-duplicate training questions cannot explain success on the test set. Include new releases, explicit historical dates, and callers with partial access. Measure correct dated citations, supported partial answers, and unwanted disclosure. Compare [cost per successful task and tail latency](QA-6.11.2-cost-per-successful-task.md#topic-6-11-2), the time users face on the slowest requests. Count ingestion and training as operational costs alongside the per-request model and search work. A cheaper request can cost more per success if it needs a second attempt or sends users to support.

## 8.2.9.5 Try it after the change goes live

Guide answers “shift supervisor” to a present-day question. A complete packet works, and the recorded search response contains `W9` but lacks `W10`. Where would you start? How would you tell whether the fix works for yesterday’s question too?

**Worked answer.** Inspect the published revision, effective-date filter, and candidates to find where `W10` was lost. Replay two requests against the same deployment and caller scope, one explicitly before and one after the boundary. Check the retrieved revision and final citation on both. If each path delivers the right evidence and the model still mixes up the dates, test clearer labels or a stronger response format with those evidence packets held constant. Once the application knows exactly which record a request needs, there is one more question to ask about the search path itself.

## Sources

- Lewis et al., 2020. Introduces a generation architecture that combines model parameters with external evidence selected at request time. [Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks](https://arxiv.org/abs/2005.11401)
- Liu et al., 2024. Changes the position of relevant information to measure how models use long input. [Lost in the Middle: How Language Models Use Long Contexts](https://arxiv.org/abs/2307.03172)
- Ovadia et al., revised 2024. Compares unsupervised fine-tuning with retrieval in the paper’s knowledge-injection experiments. [Fine-Tuning or Retrieval? Comparing Knowledge Injection in LLMs](https://arxiv.org/abs/2312.05934)
- Li et al., 2024. Compares retrieval with long context on shared benchmarks and studies a hybrid route. [Retrieval Augmented Generation or Long-Context LLMs? A Comprehensive Study and Hybrid Approach](https://arxiv.org/abs/2407.16833)

Verified on: 2026-12-28
