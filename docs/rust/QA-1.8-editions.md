# 1.8 Editions: Opt-In Changes That Would Otherwise Break Old Code

The team now has a reason to touch its oldest piece of Rust. [Section 1.7](QA-1.7-the-release-train.md) ended with `let` chains working on stable, and the engineer who wants to use them in the header parser has just discovered the catch from that section's first experiment: they only work in the 2024 edition. The parser crate has a `Cargo.toml` that someone assembled by hand years ago, copying a snippet from a gist. It has no `edition` line at all.

Nobody on the team knows what that means for the code. Is the crate "old Rust"? Will switching a setting rewrite its behavior? Does moving it affect the three crates that depend on it, or the dependencies it uses? This section answers those questions by doing the migration, on a small crate shaped like the parser, and watching exactly what changes.

## 1.8.1 The problem: a promise that blocks its own improvements

[Section 1.5](QA-1.5-stability-without-stagnation.md) described Rust's promise that code compiling on stable keeps compiling. That promise has a cost. Some improvements to a language cannot be made without breaking some existing program, and the simplest example is a new keyword.

The Rust Edition Guide gives it. Early Rust had no `async` and `await`. If the language had simply started treating `async` as a keyword one day, any program that used the word as a variable name would have stopped compiling. In the guide's words, `let async = 1;` would no longer work. Under the promise, that is not allowed.

You can see the conflict and its resolution in four lines. This program uses `async` as an ordinary variable name:

```rust
fn main() {
    let async = 1;
    println!("{}", async);
}
```

Compiled with the same compiler, `rustc` 1.100.1, but told to use different rules, it behaves differently. With `--edition 2015` it compiles and prints `1`. With `--edition 2018` it fails: `error: expected identifier, found keyword 'async'`. The word has the same compiler but a different meaning depending on a setting. And there is a way to keep the old name working in either mode, a **raw identifier**, written with the prefix `r#`:

```rust
fn main() {
    let r#async = 1;
    println!("{}", r#async);
}
```

I compiled this one under 2015, 2018 and 2024, and it prints `1` each time. The `r#` tells the compiler that what follows is a name, even if it is spelled like a keyword.

An **edition** is the setting that makes this possible: a named set of language rules that a crate opts in to. When a backwards-incompatible change is wanted, it is pushed into the next edition. Because editions are opt-in, per the Edition Guide, existing crates keep their old rules until they choose to migrate. Each crate picks its edition in its own `Cargo.toml`, and the choice is private to that crate.

## 1.8.2 The four editions

There have been four, and the compiler you install today supports all of them. Here is the list, with the figures checked against the Edition Guide and the release notes:

| Edition | Arrived with | Notes |
|---|---|---|
| 2015 | Rust 1.0, 2015-05-15 | The default edition if nothing is specified. The edition system did not exist yet; it was conceived in late 2017 |
| 2018 | Rust 1.31.0, 2018-12-06 | RFC 2052, which also proposed the edition system; most notably, module system changes |
| 2021 | Rust 1.56.0, 2021-10-21 | RFC 3085 |
| 2024 | Rust 1.85.0, 2025-02-20 | RFC 3501 |

RFC 2052 proposed declaring an edition every two or three years, and the table shows roughly three. Two details are worth noticing. The year in the name is a label for the edition, not a version of the compiler, which is why the compiler 1.100.1 can compile 2015 code. And the 2015 row says "default": the Cargo documentation states that if the `edition` field is absent from `Cargo.toml`, Rust 2015 is assumed, for backwards compatibility, while `cargo new` writes the latest edition explicitly. I confirmed this: `cargo new` on the stable 1.100.1 toolchain generated a manifest with `edition = "2024"`. Our parser crate, with no line at all, is a 2015 crate.

## 1.8.3 What an edition can and cannot change

If editions could change anything, they would split the ecosystem into incompatible dialects. The Edition Guide describes the design rule that prevents this: "crates in one edition must seamlessly interoperate with those compiled with other editions." Each crate can decide when to migrate, independently. The guide says this implies limits on what an edition can change, so edition changes tend to be "skin deep," and all Rust code, regardless of edition, ultimately compiles down to the same internal representation in the compiler. Section 1.9 takes up interoperability.

Skin deep does not mean only spelling. Two examples from 2024, both run on the same compiler, show two kinds of change.

**Reserving a word.** The 2024 edition reserves `gen` as a keyword, to make room for a planned feature called `gen` blocks. A program that names a variable `gen` compiles and prints `3` under edition 2021. Under 2024 it fails with `error: expected identifier, found reserved keyword 'gen'`. The fix is again `r#gen`.

**Changing what a construct means.** In an `if let ... else` expression, a temporary value created while evaluating the condition used to live until the end of the whole expression. The Edition Guide describes this as a source of surprise, and 2024 changes it so the temporaries are dropped before the `else` branch runs. A program makes the difference visible. The `Noisy` type prints when it is dropped, meaning released, and its `get` method returns nothing:

```rust
struct Noisy(&'static str);

impl Drop for Noisy {
    fn drop(&mut self) {
        println!("drop {}", self.0);
    }
}

impl Noisy {
    fn get(&self) -> Option<u8> {
        None
    }
}

fn main() {
    if let Some(v) = Noisy("lock").get() {
        println!("some {v}");
    } else {
        println!("else branch");
    }
}
```

Under 2021 it printed `else branch` and then `drop lock`. Under 2024 it printed `drop lock` and then `else branch`. The code is the same and the compiler is the same, and the order of events differs.

This is more than a curiosity, and the guide's own example shows why. A lock guard is a temporary value that holds a lock until it is dropped. I wrote a small version of the guide's example, using a cache protected by a read-write lock: read it, and if it is empty, fill it in the `else` branch. Under 2021, the read guard created by the condition is still alive inside the `else` branch, so trying to take the write lock fails. My program uses `try_write`, which returns an error instead of waiting, and printed `write lock unavailable: a read guard is still alive`. With the blocking `write()`, the guide says this situation is a deadlock, which I did not run since it would hang. Under 2024 the guard is already gone, and the same program printed `filled the cache`.

That change is also exactly why `let` chains are 2024-only. The Rust 1.88 announcement says the feature depends on this scope change for more consistent drop order, and that earlier efforts to support all editions hit difficult edge cases. The design needed the new rule, and the edition is how a new rule is introduced without changing what existing crates do.

## 1.8.4 Migrating the parser crate

Here is the crate. It is a small stand-in for the team's parser, written in the old style so there is something to migrate. No `edition` line in `Cargo.toml`:

```text
[package]
name = "ingest"
version = "0.1.0"
```

Its `src/main.rs` uses three idioms from older Rust: an unnamed trait parameter, `try!` for error propagation, and a variable named `async`:

```rust
use std::fs::File;
use std::io::Read;

trait Measure {
    fn measure(&self, u8) -> usize;
}

struct Header;

impl Measure for Header {
    fn measure(&self, scale: u8) -> usize {
        scale as usize * 5
    }
}

fn file_len(path: &str) -> Result<usize, std::io::Error> {
    let mut text = String::new();
    try!(try!(File::open(path)).read_to_string(&mut text));
    Ok(text.len())
}

fn main() {
    let async = Header.measure(2);
    println!("{}", async);
    println!("{}", file_len("/etc/hostname").is_ok());
}
```

Run as is, it compiles as 2015, with warnings that the unnamed parameter and `try!` are deprecated, and prints `10` and `true`. Now suppose the engineer does the naive thing and just adds `edition = "2018"` to `Cargo.toml`. The build stops with four errors, one for the unnamed parameter, one for `try!`, one for the `async` identifier, and a fourth that follows from it. A manual migration would mean finding each one by trial and error.

The Edition Guide gives a better procedure, and the tooling does most of the work. The steps are: run `cargo update` to refresh dependencies, since some, particularly code-generating ones, may have compatibility problems with newer editions and newer releases may have fixed them. Then run `cargo fix --edition`, edit the `edition` field to the next edition, run the build and tests, and run `cargo fmt`. For our crate, with the edition line removed, the middle steps looked like this:

```text
$ cargo fix --edition --allow-no-vcs --allow-dirty
   Migrating Cargo.toml from 2015 edition to 2018
   Migrating src/main.rs from 2015 edition to 2018
       Fixed src/main.rs (5 fixes)
```

The `--allow-no-vcs --allow-dirty` flags exist only because my scratch directory is not a Git repository. In a real project you would commit first so you can review exactly what the tool changed. Here is what it changed, line by line:

```text
-    fn measure(&self, u8) -> usize;
+    fn measure(&self, _: u8) -> usize;
-    try!(try!(File::open(path)).read_to_string(&mut text));
+    r#try!(r#try!(File::open(path)).read_to_string(&mut text));
-    let async = Header.measure(2);
-    println!("{}", async);
+    let r#async = Header.measure(2);
+    println!("{}", r#async);
```

Read this as a record of the edition's rules. The unnamed parameter received the conventional placeholder name `_`. The `try!` macro became `r#try!`, since `try` is a reserved word from 2018 on, and the variable `async` became `r#async`. Notice what the tool did not do: it did not rewrite `try!` into the modern `?` operator, and it did not rename `async` to something readable. The guide says the migration aims to avoid changes that could affect the correctness or performance of the code. It preserves meaning first and leaves tidying to you.

After setting `edition = "2018"`, the crate built, with deprecation warnings for `r#try`, and printed `10` and `true`. Then I repeated the cycle twice more: `cargo fix --edition` for 2018 to 2021, edit the manifest, and `cargo fix --edition` for 2021 to 2024, edit again. Neither hop changed the source, and the crate built on 2024 with only the same two warnings. Each edition move is made one step at a time.

The final step is the human one. The crate is on 2024 now, and with the tool's compatibility work done, the engineer modernizes the code by hand: replaces `r#try!(...)` with `?`, gives the variable a sensible name, and adds the `let` chain that started all this. The finished `src/main.rs`:

```rust
use std::fs::File;
use std::io::Read;

trait Measure {
    fn measure(&self, scale: u8) -> usize;
}

struct Header;

impl Measure for Header {
    fn measure(&self, scale: u8) -> usize {
        scale as usize * 5
    }
}

fn file_len(path: &str) -> Result<usize, std::io::Error> {
    let mut text = String::new();
    File::open(path)?.read_to_string(&mut text)?;
    Ok(text.len())
}

fn first_host(line: &str) -> Option<&str> {
    line.strip_prefix("host: ")
}

fn main() {
    let width = Header.measure(2);
    println!("{width}");
    println!("{}", file_len("/etc/hostname").is_ok());
    let line = "host: a.example";
    if let Some(h) = first_host(line) && h.len() > 5 {
        println!("routable: {h}");
    }
}
```

On edition 2024 with the `Cargo.toml` line `edition = "2024"`, it prints `10`, `true` and `routable: a.example`. With the same source and `edition = "2021"`, the build fails with `error: let chains are only allowed in Rust 2024 or later`. That closes the loop with section 1.7.

## 1.8.5 What the tool does not cover

The migration went smoothly on a small crate, but the guide is open about the limits, and a real parser crate will meet some of them. The automatic migration is not perfect, and it may leave corner cases that need manual changes. It does not update doctests, the code examples embedded in documentation comments. Build-time code generation and macros may need manual updating. When `cargo fix` cannot fix something, it prints a warning, and you handle that case by hand using the relevant chapter of the guide. And the guide's advice about order is worth following: update dependencies first, commit the edition change on its own, separate from any feature work, and run the full test suite on the new edition before reformatting.

## 1.8.6 Choosing an edition

For a new crate there is little to decide: `cargo new` selects the newest stable edition automatically, as the Edition Guide says. For an existing crate, the question is whether you need something in a newer edition, such as `let` chains, or want the new edition's rules by default. The migration is the same either way, and the guide treats a migration that is difficult as a bug in the tooling, to be reported. The team's policy can be one sentence: upgrade the edition deliberately, in a commit by itself, using `cargo fix --edition`, and never as a side effect of other work.

## 1.8.7 Try it yourself

1. In edition 2021, a function is named `gen`. Predict what happens when the crate moves to 2024, and what `cargo fix --edition` should do about it.
2. In the read-write lock example, what happens under edition 2021 if the `else` branch calls `cache.write()` instead of `cache.try_write()`? Explain why, using what you know about when the guard is dropped.
3. A dependency of the parser crate is still on edition 2015, while the parser is moved to 2024. Do you have to migrate the dependency first?

**Solutions.**

1. Building as 2024 fails, because `gen` is now a reserved keyword: `error: expected identifier, found reserved keyword 'gen'`. The Edition Guide says the `keyword_idents_2024` lint is part of the migration group that `cargo fix --edition` applies, and it rewrites the identifier to `r#gen` so that the code compiles on both editions.
2. It blocks forever, a deadlock. Under 2021 the read guard created in the `if let` condition is still alive during the `else` branch, so `write()` waits for a lock that the same thread holds, and nothing can release it. The Edition Guide describes exactly this case. I did not run it, since it would hang, and used `try_write` to observe the same situation without waiting. Under 2024 the guard is dropped before the `else` branch, so `write()` succeeds.
3. No. Each crate chooses its edition independently, and the Edition Guide says this choice is private and does not affect other crates; the "seamless interoperation" rule is what guarantees it. Section 1.9 shows how it works.

## Closing thought

An edition is how a language makes a promise and a mistake at the same time: it never breaks you without your consent, and it never has to keep every old design decision forever. The compiler carries every edition, and each crate decides, one line at a time, which rules it wants to live under.

## Sources

- [The Rust Edition Guide, What are editions?](https://doc.rust-lang.org/edition-guide/editions/index.html): the purpose of editions, the `async` example, per-crate opt-in, interoperation, "skin deep" changes, and the automated migration.
- [The Rust Edition Guide, Transitioning an existing project to a new edition](https://doc.rust-lang.org/edition-guide/editions/transitioning-an-existing-project-to-a-new-edition.html): the `cargo update`, `cargo fix --edition` and manifest steps, the anonymous-parameter example, the default to 2015, and the limits of the tool.
- [The Rust Edition Guide, Rust 2015](https://doc.rust-lang.org/edition-guide/rust-2015/index.html), [Rust 2018](https://doc.rust-lang.org/edition-guide/rust-2018/index.html), [Rust 2021](https://doc.rust-lang.org/edition-guide/rust-2021/index.html) and [Rust 2024](https://doc.rust-lang.org/edition-guide/rust-2024/index.html): the release versions and RFC numbers in the table.
- [The Rust Edition Guide, if let temporary scope](https://doc.rust-lang.org/edition-guide/rust-2024/temporary-if-let-scope.html) and [gen keyword](https://doc.rust-lang.org/edition-guide/rust-2024/gen-keyword.html): the changed drop scope, the read-lock deadlock example, and the `gen` reservation with its `r#gen` migration.
- [The Cargo Book, the `edition` field](https://doc.rust-lang.org/cargo/reference/manifest.html): the 2015 default when the field is absent and the `cargo new` behavior.
- [RFC 2052: Epochs](https://rust-lang.github.io/rfcs/2052-epochs.html): the proposal to declare an edition every two or three years.
- [Rust 1.88.0 announcement](https://blog.rust-lang.org/2025/06/26/Rust-1.88.0/) and [RELEASES.md](https://github.com/rust-lang/rust/blob/master/RELEASES.md): the let chains restriction to 2024 and the release dates of 1.31, 1.56 and 1.85.

The parser crate and its history are a hypothetical scenario written for this section. All programs, errors and migration output were produced with the stable 1.100.1 toolchain from section 1.6, on 2026-12-11, in a scratch directory; the `/etc/hostname` check assumes a Linux system. The deadlock case in the Edition Guide was not run. The Rust 2024 chapter list was not independently enumerated, so the two 2024 changes here are examples and not a complete list.

Verified on: 2026-12-11
