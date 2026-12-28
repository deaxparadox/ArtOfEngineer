<a id="topic-6-3-18"></a>
# 6.3.18 RAG finds the right passages but answers incorrectly

Acme asks Guide how long contractors may keep access. The published handbook says seven days. Guide cites the right page and answers thirty days, the period for employees. **Retrieval-augmented generation**, or RAG, brings external passages into the model's input before it generates an answer. Which record proves the model actually received the contractor rule?

## 6.3.18.1 Compare retrieved candidates, sent context, and claimed evidence

A **chunk** is a piece of a source document, such as a passage or table section. Seeing the right chunk among the retriever's candidates clears only the candidate stage. Read the final authorized context sent to the model, after reranking, filtering, and length limits. Verify that the role label and numbers survive those stages. Then check whether the cited passage supports the actual claim.

The saved request contains both rows, clearly labeled with roles. The output links to the right page but assigns the employees' value to contractors. Hold the model, prompt, and question fixed and try a comparison with only the authorized contractor row. If that answers correctly, test whether the extra candidate or the table presentation is confusing the selection. A failure with the isolated, well-formed row sends you toward instructions, task suitability, or enforcing a structured rule lookup. A row missing from the final prompt would send you toward context assembly instead.

## 6.3.18.2 Restore an answer supported by the actual row

For questions with this risk, link to the approved policy or serve a verified deterministic lookup while the affected behavior is corrected. Preserve the role label with its value from source through prompt construction and require the output's citation to support the selected role and duration. Evaluate with neighboring roles and counterexamples, including a question for which the authoritative document is silent. Check response claims as well as link validity. The paper *Lost in the Middle* documents context-position effects in its tested setups. It motivates a controlled test of ordering here, while the observed Guide error still needs its own evidence.

## 6.3.18.3 Try it when the answer changes after moving the row

The same passage gives a correct answer at the top of the prompt, and an incorrect answer when placed deep inside a longer input. What should you test before shipping a new prompt?

**Worked answer.** Reproduce with only the order changed, repeat across related policy questions, and test for displaced information that other questions still need. Then compare a tighter context with both roles preserved and measure supported answer accuracy, including cases where mixed evidence is necessary.

## Sources

- OpenAI. Distinguishing context retrieval quality from the model's use of correct inputs. [Optimizing LLM Accuracy](https://developers.openai.com/api/docs/guides/optimizing-llm-accuracy)
- Liu et al., TACL (2024). Position sensitivity in the long-context tasks evaluated by the paper. [Lost in the Middle](https://aclanthology.org/2024.tacl-1.9/)

Verified on: 2026-12-28
