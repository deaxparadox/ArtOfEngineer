# 1.11.3 Documents for the Tools: The Cargo Book, the rustc Book, and the rustdoc Book

The ingest team's questions have moved from the language to the machinery around it. In section 1.3 an engineer saw the benchmark speed up by three or four times when the build was made with `-O`, and a teammate asked what that flag actually does. The workspace in section 1.9 contains a line, `resolver = "3"`, that nobody remembers writing and nobody can explain. And the parser's documentation, which includes an example that shows how to call it, was correct when it was written and has been quietly wrong for a month.

Three tools sit behind those three questions, and each has its own book: Cargo, which builds and packages, `rustc`, the compiler that Cargo drives, and `rustdoc`, which turns comments into documentation and checks them. This page, part of [section 1.11](QA-1.11-a-map-of-the-official-documentation.md), the map of the documentation, covers the group of documents about the tools, and answers each of the three questions with the book that owns it.

## 1.11.3.1 The Cargo Book: building, packaging and the manifest

The Cargo Book opens with a one-sentence summary: Cargo is the Rust package manager, which downloads a package's dependencies, compiles it, makes distributable packages and uploads them to crates.io, the community's package registry. The book is organized into sections that tell you what kind of question each one answers. There is a Getting Started section for installation and a first crate. The Guide is where you learn how to use Cargo day to day. The Reference covers the details of various areas, including the manifest format and, relevant to our `resolver` line, how dependency versions are chosen. A Commands section documents every command, a FAQ and a glossary follow, and the book links to the changelog of Cargo itself.

Two habits make the book usable. First, know that Cargo has more commands than most people use, and the tool will tell you which. `cargo --list` on the 1.100.1 toolchain printed 49 lines, a header and 48 entries, including aliases like `b` for `build` and `c` for `check`. Each command is documented in the Commands section, and `cargo help <command>` prints the same material in a terminal. Second, when a manifest field puzzles you, go to the manifest page of the Reference and not to a search engine. The Cargo Book's page on the manifest is where the `edition` field's behavior was confirmed in section 1.8: if the field is absent, the 2015 edition is assumed.

So what about `resolver = "3"`? The resolver is the part of Cargo that decides which version of each dependency to use. The Cargo Reference's page on the resolver has a section on resolver versions, and it answers the question directly. Version "1" is the default, "2" is the default for edition 2021 and changes how features are unified, and "3" is the default for edition 2024, requires Rust 1.84 or newer, and changes the default of `resolver.incompatible-rust-versions` from `allow` to `fallback`. In plain terms, with resolver 3 Cargo prefers dependency versions whose declared minimum Rust version is compatible with yours, and falls back to the newest otherwise; the connection to `rust-version` is the topic of section 3.10. The same page explains why our manifest names the resolver explicitly: the resolver is a global option for the whole workspace, only the value in the top-level manifest is used, and a virtual workspace, which has no package of its own and so no edition to take a default from, must set it in its `[workspace]` table. Chapter 86 covers workspaces fully.

## 1.11.3.2 The rustc Book: what the compiler does when Cargo calls it

Cargo does not compile anything itself. It invokes `rustc`, the compiler, once per crate, which is exactly what section 1.9 showed. The rustc Book says so in its first lines: most Rust programmers do not invoke `rustc` directly, but go through Cargo, and "it's all in service of `rustc` though." It also gives the way to see the connection. Running `cargo build --verbose` prints each `rustc` invocation, and the book says this is how you can learn what each option does.

Here is that advice applied to our flag question. I built the same small library twice, as the plain development build and as a release build, and extracted the `rustc` options from each invocation. Reduced to the options that matter:

```text
dev build:      --edition=2024 --crate-type lib -C embed-bitcode=no
                -C debuginfo=2 -C incremental=<dir> ...
release build:  --edition=2024 --crate-type lib -C opt-level=3
                -C embed-bitcode=no -C strip=debuginfo ...
```

(The lines are shortened and the output is reflowed; the real invocation also carries identifying hashes and paths.) Look at the difference. The release build passes `-C opt-level=3`, which turns on the optimizer at its highest standard level, and strips debug information from the output. The development build passes no optimization flag at all and asks for debug information (`debuginfo=2`) and incremental compilation, which speeds up rebuilds. When `rustc` is asked for help on its code generation options, the entry for `opt-level` reads "(0-3, s, or z; default: 0)." So a build with no flag is level 0, which means no optimization, and `rustc --help` explains the other one: the short flag `-O` is documented as "Equivalent to -C opt-level=3."

That answers the teammate's question, and it explains something from section 1.3. The three-to-four-times slowdown we measured in the unoptimized build was the optimizer being off, which is the default for builds that do not ask for it. The tool, `cargo build --release`, simply passes the flag.

One more property from the same page is worth knowing because it differs from what C programmers expect: the rustc Book says that the crate is a translation unit, not a particular module. You give `rustc` only the crate root, and `mod` statements pull in the rest. The same page lists, further on, the sections on command-line arguments, codegen options, lints, targets and platform support, so it is the place to go when you need a flag, a lint level or a target triple.

## 1.11.3.3 The rustdoc Book: documentation that is tested

`rustdoc` is the tool that ships with Rust to generate documentation. The rustdoc Book describes it plainly: it takes a crate root or a Markdown file as its argument and produces HTML, CSS and JavaScript, and `cargo doc` does the same for a whole project. The book's own example is two lines, a `///` comment above a function. The triple slash marks a **doc comment**, a comment that becomes part of the generated documentation for the item that follows it.

For the third question, the stale example, the important feature is that documentation examples are code, and rustdoc can run them. A doc comment may contain a fenced code block, and `cargo test --doc` compiles and runs each one as a test. Here is a documented function from the parser, with an example:

```rust
/// Returns the host from a header line such as `host: a.example`.
///
/// # Examples
///
/// ```
/// assert_eq!(headers::host("host: a.example"), Some("a.example"));
/// assert_eq!(headers::host("note: nothing"), None);
/// ```
pub fn host(line: &str) -> Option<&str> {
    line.strip_prefix("host: ")
}
```

Running `cargo test --doc` found the example and ran it:

```text
test src/lib.rs - host (line 5) ... ok
test result: ok. 1 passed; 0 failed; 0 ignored
```

Now simulate the month of drift. Someone changes the code to expect `Host: ` with a capital letter, and does not touch the comment. Running `cargo test --doc` again:

```text
test src/lib.rs - host (line 5) ... FAILED
assertion `left == right` failed
  left: None
 right: Some("a.example")
test result: FAILED. 0 passed; 1 failed; 0 ignored
```

The documentation example now fails the build the way any broken test does. That is the answer to the team's question: the docs were wrong for a month because nothing ran them, and a one-line CI command would have caught it the day the code changed. I also ran `cargo doc --no-deps` on the same crate, and it produced a `target/doc/headers` directory containing `index.html` and a page for the function. Chapter 30 covers documentation in depth, including more block attributes than shown here.

## 1.11.3.4 Which book for which question

All three books share a pattern. They document a tool, and the tool's own help text carries the short version. The pairing is worth remembering: Cargo questions, such as the manifest, dependencies, workspaces, profiles and commands, go to the Cargo Book. `rustc` questions, such as a flag, a lint level, an output format or a target, go to the rustc Book, and `cargo build --verbose` is the way to find out what Cargo passed. Documentation questions, such as comment syntax, doctests and how the generated site is laid out, go to the rustdoc Book.

## 1.11.3.5 Try it yourself

1. Run `cargo build -v` and `cargo build --release -v` on a small project of your own, and find the two flags that differ in how optimization and debug information are requested.
2. Add a doc example to a function that is wrong on purpose, and confirm which command catches it. Which command does not?
3. The workspace in section 1.9 has `resolver = "3"` in its `[workspace]` table. Where in the Cargo Book would you look to find out what that value selects, and why is it written there?

**Solutions.**

1. The development build has no `opt-level` flag, which means level 0, and has `-C debuginfo=2`. The release build has `-C opt-level=3` and `-C strip=debuginfo`. These are the results I got on a small library, and your project's output will carry other flags too.
2. `cargo test --doc` catches it, as the failing run above shows. `cargo build` does not, because doctests are compiled and run only when tests are, so a plain build can be green while the example is wrong. This is why CI should run the doctests.
3. In the Cargo Reference, on the dependency resolver page, under resolver versions. It says "3" is the default for edition 2024, needs Rust 1.84 or newer, and changes the default of `resolver.incompatible-rust-versions` to `fallback`. A virtual workspace has no edition of its own to take a default from, so the value is written in the `[workspace]` table.

## Closing thought

A build tool, a compiler and a documentation generator each hide a lot of behavior behind defaults. Their books exist to turn "I think it does this" into a page you can point at, and the verbose flag on Cargo is the bridge between the two layers.

## Sources

- [The Cargo Book](https://doc.rust-lang.org/cargo/index.html): the sections and what Cargo does, and [The Manifest](https://doc.rust-lang.org/cargo/reference/manifest.html) for the `edition` field.
- [The Cargo Book, Resolver](https://doc.rust-lang.org/cargo/reference/resolver.html): where dependency version selection is documented.
- [The Cargo Book, Configuration](https://doc.rust-lang.org/cargo/reference/config.html): the meaning of `resolver.incompatible-rust-versions` and its `allow` and `fallback` values.
- [The rustc Book, What is rustc?](https://doc.rust-lang.org/rustc/what-is-rustc.html): Cargo calling `rustc`, `cargo build --verbose`, and the crate as a translation unit.
- [The rustdoc Book, What is rustdoc?](https://doc.rust-lang.org/rustdoc/what-is-rustdoc.html): what `rustdoc` produces, doc comments and `cargo doc`.
- `rustc --help` and `rustc -C help` from the stable 1.100.1 toolchain: the `-O` and `opt-level` descriptions quoted above.

The ingest team and its three questions are a hypothetical scenario written for this page. The `cargo --list` count, the verbose build flags, the doctest runs and the generated documentation directory were all produced on 2026-12-11 with the stable 1.100.1 toolchain on the author's machine. The description of resolver versions is quoted from the Cargo Reference page as fetched that day. Cargo's behavior and options change between releases.

Verified on: 2026-12-11
