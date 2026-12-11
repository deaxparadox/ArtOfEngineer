# 1.4 Who Rust Is For, and Who This Roadmap Is For

The ingest service from the last three sections has now had a rough quarter. It crashed at 3 a.m. on a bug in a C extension ([section 1.1](QA-1.1-the-three-goals-safety-speed-concurrency.md)). Its routing cache produced latency spikes that tracked the size of the cache ([section 1.2](QA-1.2-no-garbage-collector-what-it-buys-and-costs.md)). Its stats job needed to be fast without turning into unreadable code ([section 1.3](QA-1.3-zero-cost-abstractions.md)). The team lead calls a meeting, and three instincts show up.

One engineer says to stay in Python and tune what is there. Another says to keep Python and move only the painful pieces into Rust. A third, who has been reading about Rust all week, says to rewrite the whole service. Each of them is partly right, and the argument that follows is usually conducted as a debate about languages, which is the wrong level. This section moves it to the right one: what pressures does each part of a system actually face, and which of those pressures is Rust built to answer? It then turns the same question on the reader, because the roadmap you are holding makes assumptions about who you are.

## 1.4.1 Start from the pressure, not the language

Sections 1.1 to 1.3 gave us a vocabulary for pressure. Some code handles untrusted input and cannot be allowed to corrupt memory. Some code sits on a path where a rare pause is unacceptable. Some code is bound by how fast the processor can work through data. Other code does none of these things: it mostly waits.

Here is the ingest service broken into its parts, with the dominant pressure on each. This table is a hypothetical engineering judgment written for this section, not a measurement:

| Component | Dominant pressure | Would Rust change the outcome? |
|---|---|---|
| Web handlers and business rules | Waiting on the database and network | Barely |
| Header parser on uploaded text | Untrusted input, speed | Yes: memory safety and speed |
| Routing cache, two million entries | Predictable latency, large live heap | Yes: no collector pauses |
| Stats job over millions of lines | Raw CPU throughput | Yes: readable code at machine speed |
| Admin scripts and one-off reports | Writing them quickly | No |

The first row deserves a calculation, because it is the one teams most often get wrong. Suppose a typical request takes 100 milliseconds. Of that, 80 ms is spent waiting for the database, 15 ms is spent validating the request, and 5 ms is spent serializing the response. Now rewrite the validation in a language that runs it 30 times faster. The 15 ms becomes 0.5 ms, and the request takes 80 + 0.5 + 5 = 85.5 ms instead of 100. That is a gain of about 1.17 times, and even if the validation and the serialization both dropped to zero, the request could never go below the 80 ms the database takes, a best case of 1.25 times. When a request is mostly waiting, making the computing part faster has a ceiling set by the part that waits. The numbers here are illustrative, chosen to make the arithmetic visible, and the shape holds for any request that spends most of its time waiting on something else.

So the answer to the meeting is not one of the three instincts. It is a list. The parser, the cache and the stats job each face a pressure Rust was designed for. The handlers do not, and rewriting them would spend months to buy a small improvement.

## 1.4.2 How Rust actually shows up next to Python

If the right unit of decision is the component, then the middle instinct, keep Python and move the painful pieces, is common enough that it has a documented shape. Three patterns recur, and a Python engineer will meet all three whether or not they ever write Rust.

**Rust inside a Python library.** Pydantic, the data-validation library, documents that its core validation logic lives in a separate package called `pydantic-core`, where validation for most types is implemented in Rust, and says that this is why it is among the fastest validation libraries for Python. Hugging Face's `tokenizers` library, which turns text into the integer tokens language models consume, lists Rust as its reference implementation, with Python as one of several language bindings on top. In both cases the Python user imports a module as usual and never sees the Rust. The bridge is a library called PyO3, which provides Rust bindings for Python, including tools for creating native Python extension modules. Section 69.11 returns to it when we write one ourselves.

For a GenAI or backend engineer, the practical consequence is that Rust is already part of the stack. When a stack trace passes through a native module, or a library's documentation talks about a Rust crate, the reader of this roadmap will be able to follow it.

**Rust replacing tooling.** `uv`, a Python package and project manager, describes itself as extremely fast and written in Rust. Here Rust is not a part inside Python code at all; it replaces the programs that surround Python development, and a Python engineer uses it without writing a line of Rust.

**Rust as the whole system's answer to memory bugs.** The largest documented case is not about Python. In a November 2025 post, Google's Android team reported on its move toward Rust for new code in the Android platform. It said memory safety vulnerabilities had fallen below 20% of the total for the first time, and that it was seeing about a thousand-fold lower memory safety vulnerability density in its Rust code than in its C and C++ code. It also reported that Rust changes had about a four times lower rollback rate than C++ for medium and large changes, and spent 25% less time in code review. Two cautions belong with these figures. They are Google's own measurements of its own platform, compared against its own C and C++ code, and Google describes the comparison and its limits in the post, so they show what happened in one large codebase, not what will happen in yours. And the same post describes a near-miss: a potential memory safety bug in `unsafe` Rust, found and fixed before release, in a codebase of roughly five million lines of Rust. That is consistent with section 1.1's point that the guarantee is strong in safe Rust, and weaker wherever someone has taken responsibility back.

## 1.4.3 The Book's own answer

The Rust Programming Language, the official introductory book, answers the question directly in its introduction. It names five groups. Teams of developers benefit because the compiler acts as a gatekeeper, refusing to compile code with subtle bugs, including concurrency bugs, so reviewers can spend their time on logic. Students and people interested in systems concepts use it to learn topics like operating system development. Companies use it in production for command-line tools, web services, DevOps tooling, embedded devices, audio and video processing, search engines, machine learning and other work, and the Book says hundreds of them do. Open source developers build the language, its tools and libraries. And people who value speed and stability find that its checks keep code safe to change as it grows. The Book's phrase for its ambition is to eliminate the trade-offs that programmers have accepted for decades, providing safety and productivity, speed and ergonomics.

Set that against our table, and our team falls squarely in the first and last groups. Several engineers work on the same code, they want refactoring to be safe, and a few of its components need speed. A single developer writing a throwaway script falls in none of them, and nothing in the Book suggests otherwise.

## 1.4.4 When Rust is the wrong first tool

Honesty about the cost belongs in a section that says who the language is for. Three situations argue against reaching for it first.

The first is exploratory work. A notebook where you try ideas against data, or a prototype whose requirements are unknown, changes shape every hour. Rust asks you to say who owns each value and how long it lives, which is a design commitment, and early in a project you are not ready to make it. Python lets you defer the question.

The second is waiting-dominated code, as the arithmetic in 1.4.1 showed. A GenAI service that spends most of each request waiting for a remote model to answer is in the same position as our database-bound handler. The time is spent elsewhere, so a faster local language moves the total only a little.

The third is the learning curve, which is real. The Rust Book says outright that because ownership is a new concept for many programmers, it takes some time to get used to. A team that adopts Rust under a deadline, with nobody who has written it before, pays that cost during the stretch when it can least afford it. The cheaper path is usually to start with one well-bounded component, such as our parser or cache, and let the team's skill grow around it.

## 1.4.5 Who this roadmap is for

The roadmap is written for an engineer in the position of our team: comfortable with Python for backend or GenAI work, with the habits that come with it, and aiming at higher-responsibility roles where decisions like the one in the meeting land on your desk. The Book makes a minimal assumption, that you have written code in some other language, and so does this roadmap. It does not assume any particular one, and it does not teach what a loop is.

What it does not assume is a model of the machine. Python hid it: you never had to know where a value lives or when it is released. Ownership makes no sense without that model, so Chapter 2 builds it before the first Rust program, covering the stack and the heap, bytes and text, processes and threads. Chapter 1, which this section belongs to, supplies the reasons to care before the mechanics begin.

The roadmap's order follows one rule: you meet a problem, then the feature that solves it, then the features built on that. The early parts cover the toolchain, the basic types and control flow, and then ownership, references and slices, which is the idea nearly everything else leans on (Chapters 12 to 14). Structs, enums, collections and strings follow, then error handling, generics, traits, lifetimes, closures and iterators. After testing and code quality come smart pointers and memory, then threads and shared state, and then asynchronous Rust with Tokio, a widely used runtime for network services. Later parts cover trait objects and design, advanced language features, the unsafe details in the Rustonomicon, and Cargo and the crate ecosystem. Each chapter carries an Anchor line naming the official source it follows, so you can cross-check the explanation against the language's own documentation.

You do not have to read all of it for every purpose. A rough guide by goal:

| If you want to... | Read, roughly |
|---|---|
| Follow Rust-backed Python libraries and their docs | Chapters 1 to 11 for orientation and syntax, then 12 to 14 for ownership |
| Write a Rust extension for Python | The above, then Chapters 22 to 25, 34 to 37, 59 and 69 (including 69.11) |
| Build a Rust network service | The above, then Chapters 40 to 44 and 47 to 56 |
| Understand how the guarantees are built | Chapters 59 and 71 to 81 |

The chapter numbers in this table come from the README as it stands today. The table is a starting point and not a rule, since the chapters build on each other and a gap in an early one shows up later.

## 1.4.6 Try it yourself

1. A request takes 100 ms: 70 ms waiting on a vector database, 20 ms in Python preparing the query and filtering results, and 10 ms serializing. You rewrite the Python-side work (the 20 ms) so it runs 10 times faster. What is the new request time and speedup? What is the best possible speedup if all the non-waiting work took no time at all?
2. Take a system you work on. List five of its components and, for each, name the dominant pressure from this section: untrusted input, predictable latency, CPU throughput, waiting, or speed of writing. Which, if any, are candidates for Rust?
3. A colleague proposes rewriting an entire RAG service, which embeds a question through a remote API, searches a vector database and builds a prompt, in Rust "for performance." What would you want to measure before agreeing?

**Solutions.**

1. The 20 ms becomes 2 ms, so the request takes 70 + 2 + 10 = 82 ms, a speedup of 100 / 82, about 1.22 times. If the 30 ms of non-waiting work (the 20 ms of preparation and the 10 ms of serialization) took no time at all, the request would still take 70 ms, so the best possible speedup is 100 / 70, about 1.43 times. The waiting time is the ceiling, whatever language is used for the rest.
2. There is no single right answer, and that is the exercise. The usual result is a short list: one or two components with a real pressure (a parser of untrusted input, a hot numerical loop, a large in-memory structure on the request path), and a long tail of components that wait or that change every week. The candidates are the short list.
3. Where the request's time goes. If the time is mostly the remote embedding call and the database search, as it commonly is, the arithmetic from 1.4.1 says the rewrite buys little. Measure first, with real traces, and look for a component with a real pressure, such as a parser or a large in-memory index, before deciding on the scope of any rewrite. This is a conclusion about method and not a measurement of any particular system.

## Closing thought

Asking "should we use Rust?" of a whole system is like asking whether a hospital should use scalpels. The question that gets answers is which parts of the system have the pressures Rust was made for, and the honest answer is usually a few components and not the building. This roadmap is for the engineer who will be the one asked.

## Sources

- [The Rust Programming Language, Introduction: Who Rust Is For](https://doc.rust-lang.org/book/ch00-00-introduction.html): the five groups Rust is for, the assumption that the reader has programmed before, and the stated ambition of removing long-accepted trade-offs.
- [The Rust Programming Language, 4.1 What Is Ownership?](https://doc.rust-lang.org/book/ch04-01-what-is-ownership.html): the statement that ownership is a new concept for many programmers and takes time to get used to.
- [Pydantic documentation, Why use Pydantic](https://docs.pydantic.dev/latest/why/): the statement that core validation logic lives in `pydantic-core` and is implemented in Rust for most types.
- [Hugging Face tokenizers repository](https://github.com/huggingface/tokenizers): the bindings table listing Rust as the reference implementation, with Python bindings.
- [uv repository](https://github.com/astral-sh/uv): the project's description of itself as a Python package and project manager written in Rust.
- [PyO3 user guide](https://pyo3.rs/): Rust bindings for Python, including creating native Python extension modules.
- [Google Security Blog, Rust in Android: move fast and fix things](https://security.googleblog.com/2025/11/rust-in-android-move-fast-fix-things.html) (November 13, 2025): memory safety vulnerabilities below 20% of the total, the reported density and rollback-rate comparisons, and the unsafe-Rust near-miss.

The ingest service, its component table and the request timings are hypothetical, written for this section; the arithmetic was checked by hand and no code was run for this section. The library, tooling and Android claims are the projects' own statements as read on the verification date; the Android figures are Google's measurements of its own code and may not transfer to other codebases. The chapter numbers in the reading table reflect the README at the time of writing.

Verified on: 2026-12-11
