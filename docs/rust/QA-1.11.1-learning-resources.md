# 1.11.1 Documents for Learning: The Book, Rust by Example, and Rustlings

Two engineers join the ingest team in the same week, and both need to learn Rust. The first one reads. Give them a long, well-organized text and a quiet afternoon and they come out understanding the structure of the subject. The second one types. Give them a long text and they skim it, give them a short runnable example and they change it until it breaks, and they learn from the breakage.

The team lead has a directory of official Rust documentation to choose from and no time to read all of it, so the question is the practical one: which documents are meant for learning, how do they differ, and how does each one connect to the order of this roadmap? This page covers the three that the Rust website's learning page puts first, and it tests one claim from the first of them that new learners often skip: which compiler version the text assumes.

This page belongs to [section 1.11](QA-1.11-a-map-of-the-official-documentation.md), the map of the official documentation, and covers the documents that teach. The other three groups, for exact answers, for tools and for deeper topics, have their own pages linked from there.

## 1.11.1.1 Three ways in, from the Rust website

The Rust website's Learn page lists the entry points in a deliberate order, and describes each in a sentence that is worth reading as the Project's own statement of intent.

**The Rust Programming Language**, nicknamed "the book," is described there as giving "an overview of the language from first principles," with a few projects built along the way, so that by the end you have "a solid grasp of the language." It is prose-first: it explains an idea in words, then shows code that illustrates it.

**Rust by Example**, abbreviated RBE, is offered for those who do not want to read "multiple hundreds of pages." The Learn page describes the contrast directly: the book talks about code with a lot of words, RBE shows off a bunch of code and keeps the talking to a minimum, and it also includes exercises. RBE's own front page calls itself a collection of runnable examples that illustrate various Rust concepts and standard libraries. It is code-first.

**Rustlings** is the third option, described as an alternative to Rust by Example that works with your own environment: it guides you through downloading and setting up the toolchain and teaches you the basics of reading and writing Rust syntax, on the command line. It is not one of the books in this roadmap's documentation map, but the Learn page lists it, and our README already mentions it among practice companions (section 6.7). Its distinguishing feature is that the exercises live on your machine, in your editor, run by your compiler.

The three are not competing for the same job. The book builds a mental model, RBE gives you something to run in the first minute, and Rustlings makes you write code against a failing test. The engineer who reads would start with the book and use the other two as practice. The engineer who types would start with RBE and Rustlings and use the book to find out why what they typed works.

## 1.11.1.2 Same idea, two treatments

To see how they differ, follow one concept through both. Section 1.1 leaned on ownership and scope: a value is released when its owner goes out of scope. The book treats this in its chapter on ownership, which the Rust Book's own text introduces with a comparison of how languages manage memory (garbage collection, manual management, and Rust's third approach, as we saw in section 1.2). Rust by Example approaches the same territory from the other side. Its chapter on scoping rules opens with a single orienting sentence: scopes play an important part in ownership, borrowing and lifetimes, since they tell the compiler when borrows are valid, when resources can be freed, and when variables are created or destroyed. Then it moves straight to small examples, one rule at a time.

Neither is better. The book is where you go when you need the reason the rule exists, and RBE is where you go when you already know the rule and want to see it in running code. This roadmap tries to carry both: its explanations aim at the reasons, and its code is meant to be run.

## 1.11.1.3 A claim worth checking: which compiler does the book assume?

The book's title page contains a sentence that most readers pass over. It says this version of the text assumes you are using Rust 1.98.0, released on 2026-08-20, or later, with `edition = "2024"` in the `Cargo.toml` of all projects to configure them to use the 2024 edition idioms.

That sentence is a prerequisite, and we now have the knowledge to see why it matters, from sections 1.5 to 1.9. The edition is a setting that the compiler must understand. I tested what happens with an older compiler by compiling a program that asks for edition 2024 with Rust 1.84.0, which I had installed for the experiment in section 1.9:

```text
error: the crate requires edition 2024, but the latest edition supported by
this Rust version is 2021
```

A learner who follows a book written for the 2024 edition on an older toolchain meets exactly this wall, and the message does not say "your compiler is old." So the habit is to check before starting: run `rustc --version`, compare it with the version the book names, and update with `rustup update stable` if needed (section 3.3). On this machine, the toolchain is 1.99.1, which is at least 1.98.0, so the book's examples are in range.

A related convenience: the book says its HTML is available offline with any installation made through `rustup`, with `rustup doc --book` opening it. I checked that the documentation set is on this machine. `rustup doc --book --path` printed a location inside the toolchain directory, and the folder contained `book`, `rust-by-example`, `reference`, `std`, `cargo`, `rustc`, `rustdoc`, `nomicon`, `edition-guide` and `embedded-book` among others. Offline copies match the installed toolchain, so they cannot drift ahead of what your compiler supports.

The title page also points to an alternative edition of the book from Brown University that adds quizzes, highlighting and visualizations. I did not evaluate it. It is mentioned on the official title page, and a learner who wants more interaction can try it.

## 1.11.1.4 How this roadmap relates to the book

Every chapter in the roadmap carries an Anchor line naming the part of the official documentation it follows, and for the early chapters that is the book. The roadmap does not replace it. It adds the pieces the book assumes, such as the machine model of Chapter 2, and it reorders some material around the questions a backend engineer has. When this roadmap and the book disagree on what the language does, the compiler is the arbiter, and section 1.11.2 explains where to look up precise answers.

## 1.11.1.5 Try it yourself

1. Check your own toolchain against the book's assumption: print `rustc --version`, and say whether the book's examples are in range.
2. Pick one concept you are already comfortable with, such as variable scope. Read how the book treats it and how RBE treats it. Which one would help a person who has never seen it, and which would help someone who needs a quick refresher?
3. Your team has one engineer who needs to be productive in two weeks and another who will own the parser for years. Which of the three would you give each as a starting point?

**Solutions.**

1. Run `rustc --version`. The book names 1.98.0 as the minimum, so any version number at or above it, such as the 1.99.1 on this machine or the 1.100.1 used in sections 1.6 to 1.9, is in range. A lower number means running `rustup update stable` before following the book's examples.
2. For a newcomer, the book, because it supplies the reason for the rule before the code. For a refresher, RBE, because it gets to a runnable example immediately. The sources themselves describe their roles this way: the Learn page contrasts a lot of words with a lot of code.
3. The engineer with two weeks should start with RBE and Rustlings, for fast hands-on feedback, and use the book to look up the reason behind each error. The long-term owner should read the book in order, since the foundation it builds is what they will draw on for years, and use the other two for practice. This is a reasonable default and not a rule; the right answer depends on the person.

## Closing thought

A learning document is a bet about how a particular reader's attention works. The book bets on understanding first, Rust by Example on contact with running code first, and Rustlings on being corrected by your own compiler. Choose by how you learn, and read the version line on the title page before you start.

## Sources

- [Learn Rust, rust-lang.org](https://www.rust-lang.org/learn): the Project's own descriptions of the book, Rust by Example and Rustlings, and the statement that the documentation is available offline with `rustup doc`.
- [The Rust Programming Language, title page](https://doc.rust-lang.org/book/title-page.html): the assumption of Rust 1.98.0 or later and edition 2024, the offline command `rustup doc --book`, and the pointer to the Brown University edition.
- [Rust by Example](https://doc.rust-lang.org/rust-by-example/index.html) and [its Scoping rules chapter](https://doc.rust-lang.org/rust-by-example/scope.html): the description of RBE as runnable examples and the chapter's opening statement on scope, ownership and lifetimes.
- [The Rust Programming Language, 4.1 What Is Ownership?](https://doc.rust-lang.org/book/ch04-01-what-is-ownership.html): the book's treatment of ownership, as used in sections 1.1 and 1.2.

The two new hires and the team lead are a hypothetical scenario written for this page. The `rustc` 1.84.0 error message and the check of the local documentation folder were run on 2026-12-11 on the author's machine, whose own toolchain is 1.99.1. The Brown University edition and Rustlings were not evaluated; they are described only as the official pages describe them, and the book's version assumption is quoted from its title page as it stood on the verification date.

Verified on: 2026-12-11
