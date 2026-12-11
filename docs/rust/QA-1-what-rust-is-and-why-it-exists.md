# Chapter 1: What Rust Is, and Why It Exists

This chapter follows one small engineering team and one service. The team runs an ingest service in Python: customers upload batches of text, and the service reads a header line from each batch to decide where it goes. When the Python loop became the bottleneck, someone rewrote it in C, and at 3 a.m. the C code crashed with no explanation. Everything in the chapter grows out of that night.

The chapter has a job that later chapters do not. Before the first line of Rust syntax, it explains why the language is built the way it is, who it is for, how it changes without breaking the people who depend on it, and where to find answers once you start. A reader who finishes it should be able to say what Rust is trading for what, decide where it belongs in a system, and plan a compiler upgrade without dread.

## The pages, in reading order

Each page is a complete lesson and can be read on its own, but the scenario carries from one to the next, and later pages lean on earlier ones. They are numbered as in the [roadmap](README.md).

| Page | What it settles |
|---|---|
| [1.1 The three goals: safety, speed, concurrency](QA-1.1-the-three-goals-safety-speed-concurrency.md) | Why a dangling pointer crashed the service, and how one idea, ownership checked at compile time, answers memory errors and data races at once |
| [1.2 No garbage collector, and what that buys and costs](QA-1.2-no-garbage-collector-what-it-buys-and-costs.md) | Why a collector's pause grows with the live heap, what Rust does instead, and what it costs you |
| [1.3 Zero-cost abstractions: high-level code, low-level control](QA-1.3-zero-cost-abstractions.md) | Whether readable code is slower, tested by timing and by comparing machine code |
| [1.4 Who Rust is for, and who this roadmap is for](QA-1.4-who-rust-is-for-and-who-this-roadmap-is-for.md) | Which parts of a system have the pressures Rust was built for, and which do not |
| [1.5 Stability without stagnation: the promise made at Rust 1.0](QA-1.5-stability-without-stagnation.md) | What code that compiles today is promised, and the fine print |
| [1.6 Release channels: stable, beta, nightly](QA-1.6-release-channels-stable-beta-nightly.md) | What each channel is for, and which jobs in a pipeline use which |
| [1.7 The release train: how a feature travels from nightly to stable](QA-1.7-the-release-train.md) | One real feature's journey, and what can and cannot be predicted about arrival |
| [1.8 Editions: opt-in changes that would otherwise break old code](QA-1.8-editions.md) | How the language makes breaking changes without breaking you, shown by migrating a crate |
| [1.9 How crates from different editions interoperate](QA-1.9-how-crates-from-different-editions-interoperate.md) | Why a mixed-edition dependency graph works, and where it does not |
| [1.10 The Rust Project: teams, RFCs, annual project goals, code of conduct](QA-1.10-the-rust-project.md) | Who decides, how, and how a user can take part |
| [1.11 A map of the official documentation](QA-1.11-a-map-of-the-official-documentation.md) | Which document answers which kind of question |

Section 1.11 is large enough that it is split under the roadmap's rule against compressing a long section. Its four sub-pages follow the shape of the question each group of documents answers:

- [1.11.1 Documents for learning](QA-1.11.1-learning-resources.md): the book, Rust by Example, Rustlings.
- [1.11.2 Documents for exact answers](QA-1.11.2-lookup-resources.md): the Reference, the standard library docs, the Edition Guide, the error index.
- [1.11.3 Documents for the tools](QA-1.11.3-tool-manuals.md): the Cargo, rustc and rustdoc books.
- [1.11.4 Documents for going deeper](QA-1.11.4-deep-dive-guides.md): the Rustonomicon, the Async Book, the Embedded Book, the Performance Book, the API Guidelines and the Unstable Book.

## How the pages connect

The chapter has three movements.

The first, sections 1.1 to 1.3, is about the design: three goals that turn out to share one mechanism, the cost model that follows from having no garbage collector, and the evidence that the abstractions are free at run time. Those pages contain most of the technical content, and several of their experiments, such as the dangling-reference error in 1.1 and the loop-versus-iterator comparison in 1.3, are referred to again later.

The second, sections 1.4 to 1.9, is about living with the language over time. Section 1.4 asks where to use it. Sections 1.5 to 1.7 follow a single idea, stability without stagnation, from the promise itself, through the channels that enforce it, to the release train that delivers features. Sections 1.8 and 1.9 describe editions, the mechanism that lets the language fix its mistakes without invalidating old code, and show that crates of different editions work together.

The third, sections 1.10 and 1.11, is about the community and the documentation: who the people behind the language are, and where to look when you need an answer.

## Prerequisites and conventions

The chapter assumes you have written code in some other language, and it uses Python as the reference point for comparisons, because the roadmap is written for Python backend and GenAI engineers. It needs no earlier Rust knowledge. Where an explanation needs a concept that a later chapter develops fully, such as ownership (Chapter 12) or traits (Chapter 24), the page gives a working description and names the chapter that follows.

Every page ends with a Sources section and a verification date. The Rust programs in the chapter were compiled and run, and each page says on which toolchain. Most of them used Rust 1.99.1 or 1.100.1, edition 2024, and where a page relies on a measurement, it says what the measurement does and does not establish. Several pages invent a small team and a service to carry the explanation, and each of those pages says that the scenario is hypothetical. The documented examples, such as the Discord case study in 1.2, the `let` chains history in 1.7 and the Android figures in 1.4, are drawn from the Project's or the organization's own published material and are cited as such.

A last note on the numbering. The numbers in the roadmap are permanent identifiers, so the page for section 1.7 stays 1.7 even if material moves around it, and links between pages use them.

## Where to go next

Chapter 2 builds the machine model that ownership depends on: stack and heap, addresses and pointers, bytes and text, processes and threads. Chapter 1 gave the reasons to care about that model, and Chapter 2 supplies it before the first Rust program is written.

## Sources

- [The Rust Programming Language, Foreword and Introduction](https://doc.rust-lang.org/book/ch00-00-introduction.html): the chapter's anchor material on what Rust is for and how the book is organized.
- [The Rust Edition Guide, What are editions?](https://doc.rust-lang.org/edition-guide/editions/index.html): the second anchor named in the roadmap, developed in sections 1.8 and 1.9.
- The individual pages above, each of which carries its own sources.

This index summarizes the pages linked above and was written after they were. It makes no new factual claims beyond what they establish.

Verified on: 2026-12-11
