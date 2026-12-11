# 1.11.4 Documents for Going Deeper: The Rustonomicon, the Async Book, the Embedded Book, the Performance Book, the API Guidelines, and the Unstable Book

The parser is in production, and the questions the team asks have stopped being about how Rust works and started being about how to do something hard. The reviewer of the `unsafe` block wants to know what rules the block must uphold. The async service has stalled under load. The nightly throughput numbers are good and someone wants them better. The parser might be published as a shared crate, so its public names should look like the rest of the ecosystem's. A different team is curious whether the same language could run on a small device. And the engineer waiting for `try` blocks wants to know what the nightly implementation is meant to do.

Each of these has a document written for it, and each document is narrower and more specialized than the ones on the previous pages. This page belongs to [section 1.11](QA-1.11-a-map-of-the-official-documentation.md), the map of the documentation, and covers the specialized group. The common lesson of the six is how to read them: look at what each one says about itself, in particular its scope and its own caveats, before relying on it.

## 1.11.4.1 The Rustonomicon: the rules behind `unsafe`

The `unsafe` block in the parser takes responsibility back from the compiler, as sections 1.1 and 1.6 described. The document for the person who must then uphold the rules is **The Rustonomicon**, nicknamed the nomicon. Its front page describes itself as digging into "all the awful details" needed to write unsafe Rust, and it is open about the price of admission: unlike the book, it assumes considerable prior knowledge, including comfort with basic systems programming and with Rust itself.

Its relationship to the Reference is the most useful fact about it. The nomicon says it is primarily a high-level companion to the Reference. The Reference exists to detail the syntax and semantics of every part of the language, and the nomicon exists to describe how to use those pieces together and the issues that arise in doing so. Its example is exactly the sort of thing a reviewer needs: the Reference will tell you the semantics of references, destructors and unwinding, but it will not tell you how combining them can lead to exception-safety issues, or how to deal with them.

The page also carries two warnings that a careful reader acts on. It says the book is incomplete, and points to its issue tracker for what is missing or outdated. And it says that the nomicon and the Reference have not been well synchronized and may duplicate content, and that if the two disagree, the Reference should be assumed correct, though the Reference is not yet considered normative and is merely better maintained. So for a reviewer the working rule is to use the nomicon for the reasoning and confirm any precise rule against the Reference.

In section 1.1 we leaned on the nomicon's chapter on races for the definition of a data race and its statement that preventing general race conditions is impossible when you do not control the scheduler. That is the kind of use it is for.

## 1.11.4.2 The Async Book: asynchronous Rust, with a status warning

The async service is stalling, and the document written for asynchronous programming is **Asynchronous Programming in Rust**, the Async Book. Its introduction says it is a guide to async Rust designed to help you take your first steps and to discover advanced topics. It assumes no experience with asynchronous programming in any language, but assumes you are already familiar with Rust. It has two parts: a beginners' guide, to be read in order, from total beginner to intermediate level, and a collection of stand-alone chapters on more advanced topics.

The first thing the page says, before any of that, is a status note: the guide is currently undergoing a rewrite after a long time without much work, it is a work in progress, much is missing, and what exists is a bit rough. A team debugging a stall should take that seriously. The book is a reasonable map of the concepts. It is not a complete or finished account, and where it is silent, the standard library documentation for the relevant traits and the documentation of the runtime in use are the next places to look. This roadmap develops asynchronous Rust in its own Part 7, building from the problem of waiting, and treats the Async Book as one of its anchors.

## 1.11.4.3 The Embedded Book: a different target

Another team asks whether Rust runs on a microcontroller. The document is **The Embedded Rust Book**, and its introduction is an introductory book about using Rust on "bare metal" embedded systems such as microcontrollers. It states three goals: get developers up to speed on embedded Rust development, including how to set up an environment; share current best practices for using Rust language features to write more correct embedded software; and serve as a cookbook in some cases, for example how to mix C and Rust in a single project.

One scoping fact explains how to read it. To keep things simple, the book uses the ARM Cortex-M architecture in all its examples, though it does not assume you know that architecture and explains the details where required. So if your target is a different processor, the principles carry over and the specific code will not.

For a backend team this book is mostly a way of seeing how far the same language reaches, which is the point section 1.4 made about who Rust is for. It is also one of the documents shipped with a local `rustup` installation, as the folder listing in section 1.11.1 showed.

## 1.11.4.4 The Performance Book: techniques, deliberately terse

For throughput, the document is **The Rust Performance Book**. Its introduction says it contains techniques that can improve performance-related characteristics of Rust programs: runtime speed, memory usage and binary size, with a section on compile times. It says some techniques only need changed build configuration while many need changed code, and that it focuses on techniques that are practical and proven, many accompanied by links to real pull requests. It is also candid about its limits: it is mostly about Rust, it is no substitute for a general-purpose guide to profiling and optimization, it reflects its author's bias toward compiler development, and it is deliberately terse, favoring breadth over depth, so that it is quick to read.

Its first piece of build advice connects directly to our own measurements. The chapter on build configuration says that the single most important choice is simple but easy to overlook: make sure you are using a release build, not a dev build, when you want high performance, usually by passing `--release` to Cargo. In section 1.3 we measured the same loop, compiled without and with optimization, at about 85 to 89 milliseconds and about 29 to 34 milliseconds, and section 1.11.3 showed the flag that makes the difference, `-C opt-level=3`. The book's first tip is the one our own experiment demonstrated, and it is the one to check before looking at anything else.

Because the book is terse, treat each tip as a pointer. Measure before and after, as we did in sections 1.2 and 1.3, and follow the tip's links to the example that applied it.

## 1.11.4.5 The API Guidelines: naming and shape for libraries

If the parser is published as a crate, its public names will be read by many people. The **Rust API Guidelines** are a set of recommendations on designing and presenting APIs, written largely by the Rust library team from their experience building the standard library and other crates. The page is plain about their authority: these are only guidelines, some more firm than others, and some vague or still in development. They are not a mandate. Crates that conform well tend to integrate better with the ecosystem. The book has two parts: a concise checklist, suited to quick scanning during crate review, and topical chapters that explain each guideline.

The checklist items have identifiers, such as C-CASE for casing, which conforms to the casing convention in RFC 430, and C-CONV for conversions. C-CONV is the most instructive for a newcomer, because it encodes cost and ownership in a method's prefix:

| Prefix | Cost | Ownership |
|---|---|---|
| `as_` | Free | borrowed to borrowed |
| `to_` | Expensive | borrowed to borrowed, or borrowed to owned (non-`Copy`), or owned to owned (`Copy`) |
| `into_` | Variable | owned to owned (non-`Copy`) |

You can check that the standard library follows its own rule, using the guidelines' own examples. The program below asks, for each of three methods on a `String`, whether the result lives in the same memory as the original:

```rust
fn main() {
    let s = String::from("Host: A");
    let original = s.as_ptr();

    let view = s.as_bytes();
    println!("as_bytes   : same memory as s?      {}", view.as_ptr() == original);

    let lower = s.to_lowercase();
    println!("to_lowercase: same memory as s?     {}", lower.as_ptr() == original);

    let bytes = s.into_bytes();
    println!("into_bytes : reuses s's buffer?     {}", bytes.as_ptr() == original);
}
```

It printed `true`, `false` and `true`. `as_bytes` is a free view into the same memory. `to_lowercase` produced a new string, which is the "expensive" in `to_`. `into_bytes` consumed the `String` and handed back its buffer unchanged, which is why it is free despite being an `into_`. The guidelines' naming convention says all this before you open the documentation for any of the three. When the team reviews the parser's public names, `to_host` on a method that merely returns a borrowed slice would be misleading, because the `to_` prefix promises work that is not happening, and `as_host` would be the name.

## 1.11.4.6 The Unstable Book: nightly features, with no guarantees

The last document completes a thread from sections 1.6 and 1.7. The **Unstable Book** has one chapter per feature flag, and says so: when using an unstable feature, you must use a flag like `#![feature(...)]`, and each chapter describes the feature behind one flag. It carries a warning in its first paragraph: because the documentation relates to unstable features, there are no guarantees that what it contains is accurate or up to date, and it is developed on a best-effort basis. Each page links to the feature's tracking issue, which the book suggests checking for the latest developments.

For the `try` blocks question, the page for `try_blocks` states that the tracking issue for this feature is number 154391, the same issue the compiler's error message pointed to in section 1.6, and describes the feature in a sentence: a `try` block creates a new scope in which one can use the `?` operator. It includes an example that sums three parsed integers and shows that the whole block produces an error if any one of them fails to parse. So the Unstable Book answers "what is this feature supposed to do," and the tracking issue answers "where does it stand."

## 1.11.4.7 Try it yourself

1. A teammate proposes naming a method `to_host(&self) -> &str` on the header type, where the method returns a slice of the header's own storage. Is the name right under C-CONV? What would you name it?
2. The Performance Book's first tip is the release build. Without looking at any other tip, how would you verify, using only the tools from this section, that a slow-looking build is a debug build?
3. You are asked to review the `unsafe` block in the parser. Which two documents do you open, and in what order?

**Solutions.**

1. Not right. `to_` promises an expensive conversion, but returning a view into existing storage is free, borrowed to borrowed, so by C-CONV it should be `as_host`. A method that copied the host into a new `String` would be properly named `to_host`, and one that consumed the header to return its host string would be `into_host`.
2. Run `cargo build -v` and look at the `rustc` invocation, as in section 1.11.3. A debug build carries no `-C opt-level` flag and requests `-C debuginfo=2`, and the release build carries `-C opt-level=3`. Cargo's own output also prints the profile used, `dev` or `release`, at the end of the build.
3. First the Rustonomicon, for the reasoning about what the `unsafe` block must uphold and how those rules interact. Then the Reference, to confirm any exact rule, because the nomicon itself says that where the two disagree the Reference should be assumed correct. Running the code under Miri, as section 1.6 showed, is the practical check that complements both.

## Closing thought

The deeper a document goes, the more it matters to read what it says about itself first. The nomicon says it is incomplete and defers to the Reference, the Async Book says it is mid-rewrite, the Unstable Book says it may be out of date, and the Performance Book says it is terse. Knowing those caveats is what turns each of them from a source of confident mistakes into a source of leads.

## Sources

- [The Rustonomicon](https://doc.rust-lang.org/nomicon/index.html) and its [Races chapter](https://doc.rust-lang.org/nomicon/races.html): scope, its relationship to the Reference, its incompleteness warning, and the definition of data races.
- [Asynchronous Programming in Rust](https://rust-lang.github.io/async-book/): its two-part structure and the status note about the ongoing rewrite.
- [The Embedded Rust Book](https://docs.rust-embedded.org/book/): its goals, audience and use of the ARM Cortex-M architecture in examples.
- [The Rust Performance Book, Introduction](https://nnethercote.github.io/perf-book/introduction.html) and [Build Configuration](https://nnethercote.github.io/perf-book/build-configuration.html): scope, terseness, and the release-build tip.
- [Rust API Guidelines](https://rust-lang.github.io/api-guidelines/), its [Checklist](https://rust-lang.github.io/api-guidelines/checklist.html) and [Naming](https://rust-lang.github.io/api-guidelines/naming.html): the status of the guidelines, C-CASE, and the C-CONV table with its examples.
- [The Rust Unstable Book](https://doc.rust-lang.org/unstable-book/) and its [`try_blocks` page](https://doc.rust-lang.org/unstable-book/language-features/try-blocks.html): feature flags per chapter, the no-guarantees warning, and tracking issue 154391.

The team's questions are a hypothetical scenario written for this page. The pointer-comparison program was compiled and run with the stable 1.100.1 toolchain on 2026-12-11. The measurements cited from section 1.3 are from that section's experiment on the author's machine. I read the front page and the cited chapters of each document, but not the documents in full; their statements of scope and status are quoted as they stood on the verification date and will change as the documents are revised, notably the Async Book, which says it is being rewritten.

Verified on: 2026-12-11
