# 1.11.2 Documents for Exact Answers: The Reference, the Standard Library Docs, the Edition Guide, and the Error Index

A week into using Rust, the ingest team's chat fills up with a different kind of question. These are no longer "how does this work in general" questions. They are precise, and each has a right answer that someone could be wrong about. Can `let` chains be used in this crate? Which Rust version added `Vec::extract_if`, because the build server's compiler is older than the laptops'? What does error E0597 actually mean?

Guessing, or asking whoever happens to be online, produces answers that are confident and sometimes wrong. The Rust documentation set has four documents built for this kind of question. This page takes each in turn and answers one of the team's questions with it. It belongs to [section 1.11](QA-1.11-a-map-of-the-official-documentation.md), the map of the documentation, and is the group for looking things up.

## 1.11.2.1 The Reference: what the language promises

When the question is about the meaning of a piece of syntax, the document to open is **The Rust Reference**. Its introduction calls it the primary reference for the language. It also draws its boundaries carefully, and the boundaries are the first thing to learn. It does not introduce the language, since background familiarity is assumed. It is not a reference for the standard library, which is documented separately; the Reference points out that many things one might expect to be language features are library features in Rust, so what you are looking for may be there. And it does not usually document `rustc` or Cargo, which have books of their own.

One more caveat belongs here, from the Rust website's Learn page: the Reference is not a formal specification, but it is more detailed and comprehensive than the book. The Reference itself says what to do when it and the compiler disagree: file an issue, so the project can decide which is correct. That matters to how you treat it. It is the best written account of the language, and the compiler is what actually runs.

Now the first question. Can the team use `let` chains in a crate? We answered it by experiment in sections 1.7 and 1.8. The Reference answers it with a sentence, in its page on `if` expressions, under a heading of edition differences: before the 2024 edition, let chains are not supported, meaning the grammar that allows them is not allowed in an `if` expression. The experiments and the Reference agree, and the Reference gave the answer in one lookup without needing a compiler.

Two features of the Reference are worth building habits around. Edition differences are marked in place, as in that example, so a reader can see which rules depend on the edition without consulting a separate guide. And old versions are reachable: the Reference's introduction says prior versions can be found by adding the Rust version before the `reference` directory in the address, giving as its example the Reference for Rust 1.49.0 at `https://doc.rust-lang.org/1.49.0/reference/`. If your project is pinned to an older compiler, read the Reference for that compiler.

## 1.11.2.2 The standard library documentation: what each item does, and since when

The standard library, `std`, is where `Vec`, `Option`, `String`, the threading and I/O types and the common macros live. Its documentation is generated from the library's own source, which means the text is attached to the exact item it describes. Its front page names the version of the toolchain it describes. The copy on this machine's current toolchain begins with `std 1.100.1 (20ddd0171 2026-11-25)`, the same version string `rustc --version` prints.

The page says that if you already know the name of what you are looking for, the fastest way is the search button, and otherwise offers a tour of the library by category: containers and collections, platform abstractions and I/O, and what runs before and after `main`.

The detail that settles our second question is small and easy to miss: every item carries a version badge. On the page for `Option`, the entry for `is_some_and` shows `1.70.0`, followed by a note that its `const` use is unstable. That number is the Rust release in which the method became available on stable. The entry for `Vec::extract_if` shows `1.87.0`.

The team's build server is older than the laptops, so that badge is not decoration. I wrote a program that uses `extract_if` to split a list of lines into the `host:` lines and the rest:

```rust
fn main() {
    let mut lines = vec!["host: a", "note: x", "host: b", "note: y"];
    let hosts: Vec<&str> = lines.extract_if(.., |l| l.starts_with("host:")).collect();
    println!("hosts = {hosts:?}, rest = {lines:?}");
}
```

With the stable 1.100.1 toolchain it compiled and printed `hosts = ["host: a", "host: b"], rest = ["note: x", "note: y"]`. With Rust 1.84.0, which is before 1.87.0, it failed:

```text
error[E0658]: use of unstable library feature `extract_if`: recently added
  = note: see issue #43244 <https://github.com/rust-lang/rust/issues/43244> for more information
```

The compiler also printed type errors, because the method existed on that version with a different signature, taking only a closure and no range. The message at the top is the important one: the API was not yet stable in that release. Notice the same mechanism from section 1.6 at work. A library feature that is not yet stable is gated, and the error code E0658 is the same one we saw for the language feature `try`, with a tracking issue to follow.

So the lookup habit is: before using a newer API in code that must build on an older compiler, read the badge. If it is later than your oldest supported compiler, do not use it, or raise the minimum supported Rust version (section 3.10).

## 1.11.2.3 The Edition Guide: what changed, and how to migrate

Section 1.8 already used this document: the Edition Guide explains what editions are, and for each edition it lists the changes and links a page per change, such as the `if let` temporary scope and the `gen` keyword. It also gives the migration procedure we followed, with `cargo update`, `cargo fix --edition` and the manifest edit. It is the right document for "what exactly changed in edition X" and "how do I move to it." Its pages for each edition give the release version, 1.31.0 for 2018, 1.56.0 for 2021 and 1.85.0 for 2024, and the RFC that introduced it. That is why section 1.8 could tabulate them with confidence.

## 1.11.2.4 The error index and `rustc --explain`

When the compiler rejects a program it prints a code such as `E0597`. Every such code has a long-form explanation in the **Error codes index**, which the Learn page describes as in-depth explanations of the errors you may see from the Rust compiler. You do not need a browser to read it. The compiler carries the same explanations, and `rustc --explain` prints one:

```text
$ rustc --explain E0597
This error occurs because a value was dropped while it was still borrowed.

Erroneous code example:
...
```

I ran it for the error from section 1.1, and the first line of the explanation is the sentence above, which is precisely what section 1.1 walked through step by step: the value `batch` was dropped while a reference to it was still in use. The explanation gives a minimal failing example, then a corrected one. A habit worth having is to read the compiler's message first, because it points at your lines, and then `--explain` when the message names a rule you have not met before.

## 1.11.2.5 Which one to open

The four documents answer different shapes of question, and choosing between them is mostly a matter of what the question contains. A question that contains a syntax form, "what does `if let ... && ...` mean," goes to the Reference. A question that contains an item name, "does `Vec` have a method that does X, and since when," goes to the standard library docs. A question that contains a year, "what changed in 2024," goes to the Edition Guide. And a question that contains an `E` and four digits goes to the error index, through `rustc --explain`.

## 1.11.2.6 Try it yourself

1. Open the Reference page for `if` expressions and find what it says about parentheses when a `let` chain is combined with `||`. What does this tell you about why the page exists next to the compiler?
2. Look up `Option::is_none_or` in the standard library docs. Which version added it, and could the team use it on a compiler that is two releases older than 1.100?
3. The compiler prints `E0499` for the program in section 1.1 with two threads writing one variable. Use `rustc --explain` to read what the error means, and say in one sentence what rule it names.

**Solutions.**

1. The page's grammar example shows that parentheses are required when a condition mixing `||` is chained after `let` conditions. The Reference exists to state rules like that precisely, so that readers do not infer them from examples. If the page and the compiler disagreed, the Reference asks you to file an issue.
2. The badge on `Option::is_none_or` reads 1.82.0. A compiler two releases older than 1.100.1 is 1.98, which is later than 1.82.0, so the team could use it. The test is always the same: the badge's version must be at or below your oldest supported compiler.
3. `rustc --explain E0499` describes trying to borrow a value as mutable more than once at a time. The rule it names is the exclusive-borrow rule from section 1.1: a value can have one writer or many readers, but not two writers.

## Closing thought

Lookup documents earn their place by being precise and by saying what they do not cover. When a question has a right answer, find the document whose scope contains it, read the version it describes, and check that against the compiler you actually have.

## Sources

- [The Rust Reference, Introduction](https://doc.rust-lang.org/reference/introduction.html): its role as the primary reference, what it is not, how to file disagreements with the compiler, and how to reach prior versions.
- [The Rust Reference, `if` expressions](https://doc.rust-lang.org/reference/expressions/if-expr.html): the 2024 edition differences, that let chains are not supported before 2024.
- [The Rust Standard Library](https://doc.rust-lang.org/std/index.html), [`Option`](https://doc.rust-lang.org/std/option/enum.Option.html) and [`Vec`](https://doc.rust-lang.org/std/vec/struct.Vec.html): the documented toolchain version, search, and the per-item version badges for `is_some_and` (1.70.0) and `extract_if` (1.87.0).
- [The Rust Edition Guide](https://doc.rust-lang.org/edition-guide/editions/index.html): editions, their release versions and migration.
- [Rust Compiler Error Index](https://doc.rust-lang.org/error_codes/error-index.html) and [Learn Rust](https://www.rust-lang.org/learn): the error codes index, its description, and the statement that the Reference is not a formal specification.

The ingest team's questions are a hypothetical scenario written for this page. The `extract_if` program and the `rustc --explain E0597` output were run on 2026-12-11 with the stable 1.100.1 toolchain and a separately installed 1.84.0; the version badges were read from the documentation pages as fetched that day. The `is_none_or` badge in exercise 2 was read from the same `Option` page. Documentation text and version badges change with each release.

Verified on: 2026-12-11
