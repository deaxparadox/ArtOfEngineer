# 1.9 How Crates From Different Editions Interoperate

The parser crate from [section 1.8](QA-1.8-editions.md) is now on edition 2024. Before merging the change, the team lead asks the question that every migration raises, and it is a better question than it first appears. Three other crates depend on the parser. One of them depends on an old codec library that has never left edition 2015, and its maintainer does not respond to email. If the parser moves to 2024, do those crates have to move too? Does the old library have to? Will the build break in a way that only shows up when everything is linked together?

Section 1.8 stated the rule in one sentence from the Edition Guide: crates in one edition must seamlessly interoperate with crates compiled in other editions. This section checks that sentence the hard way. It builds a small workspace that mixes three editions on purpose, runs it, then looks at what the compiler is doing underneath, because the mechanism explains both why mixing works and the few places where it does not.

## 1.9.1 A workspace with three editions

A **workspace** is a group of crates that Cargo builds together and that share one lockfile and output directory. Ours has three members that mirror the team's situation. `legacy_codec` is the old library, on edition 2015. `parser` is the migrated crate, on 2024. `service` is an application on 2021 that uses both. The manifest that ties them together lists the members; the `resolver` line selects how Cargo picks dependency versions and is a detail for Chapter 86:

```text
[workspace]
members = ["legacy_codec", "parser", "service"]
resolver = "3"
```

Each member has its own manifest naming its edition. For example `legacy_codec/Cargo.toml` says `edition = "2015"`, `parser/Cargo.toml` says `edition = "2024"` and depends on `legacy_codec`, and `service/Cargo.toml` says `edition = "2021"` and depends on both.

Now the code. The old library defines a type, a parsing function, and a macro, written in 2015 style:

```rust
// legacy_codec/src/lib.rs   (edition 2015)
#[derive(Debug)]
pub struct Header {
    pub host: String,
}

pub fn parse(line: &str) -> Option<Header> {
    if line.starts_with("host: ") {
        Some(Header { host: line[6..].to_string() })
    } else {
        None
    }
}

#[macro_export]
macro_rules! host_width {
    ($text:expr) => {{
        let dyn = $text.len();
        dyn
    }};
}
```

The macro is deliberately awkward. It uses `dyn` as the name of a local variable, which is legal in 2015 and a keyword from 2018 onward. A macro, defined with `macro_rules!`, is a pattern that the compiler expands into code at each place it is used. The `#[macro_export]` attribute makes it available to other crates.

The 2024 parser crate builds on the old library's type, and uses a `let` chain:

```rust
// parser/src/lib.rs   (edition 2024)
use legacy_codec::Header;

pub fn routable(line: &str) -> Option<Header> {
    if let Some(h) = legacy_codec::parse(line) && h.host.len() > 5 {
        Some(h)
    } else {
        None
    }
}
```

And the 2021 service ties them together. Its comments name where each value comes from:

```rust
// service/src/main.rs   (edition 2021)
fn main() {
    // A Header made by a 2015 crate, filtered by a 2024 crate, used here in 2021.
    let header: Option<legacy_codec::Header> = parser::routable("host: a.example");
    println!("{header:?}");

    // A macro defined in the 2015 crate, which uses `dyn` as a variable name.
    println!("width = {}", legacy_codec::host_width!("a.example"));
}
```

I ran it with `cargo run -p service` on the stable 1.100.1 toolchain. The output:

```text
Some(Header { host: "a.example" })
width = 9
```

Look at what crossed the boundaries. A `Header` value was created by a 2015 function, passed to a 2024 function that applied a `let` chain, returned to a 2021 crate, and printed. Nothing was converted, wrapped or marshaled; the same type was used in all three. And a macro that uses `dyn` as an identifier, which would not compile if it were written in the service's own source (2021 reserves the word), expanded and ran correctly there. All of that was the compiler working as the Edition Guide promised.

## 1.9.2 Why it works: each crate is compiled on its own

The mechanism is simple once you see it. Cargo does not compile the workspace as one program. It runs the compiler, `rustc`, once per crate, and tells each run which edition to use. With the `-v` flag Cargo prints each invocation, and the relevant parts of mine, reduced to the crate name and the edition flag, were:

```text
crate legacy_codec -> --edition=2015
crate parser -> --edition=2024
crate service -> --edition=2021
```

So the edition is a setting on one compiler run, applied to one crate's source text. It decides how that source is read: which words are keywords, which prelude is in scope, how some constructs behave. It is not a property that the compiled result carries around in a way that forces other crates to match. The Edition Guide says that this is why the changes are "skin deep": all Rust code, regardless of edition, compiles down to the same internal representation in the compiler. After the parsing stage, a `Header` from a 2015 crate and one from a 2024 crate are the same sort of object, and the type checker handles them identically.

This also settles the team lead's questions about order. The decision is private to each crate. Migrating the parser does not require its dependents to migrate, since their source is read under their own edition, and it does not require the old codec library to migrate. A library maintainer who disappears does not freeze your edition choice.

## 1.9.3 What each crate's edition does and does not decide

If an edition only affects how its own source is read, then two tests should confirm it: a behavior change should follow the crate that contains the code, not the crate that calls it, and a per-crate setting like the prelude should stay per-crate.

**Behavior follows where the code was written.** Section 1.8 showed that the `if let` temporary scope differs between 2021 and 2024. I put the same function body, a cache fill that tries to take a write lock in the `else` branch, in both the 2015 library and the 2024 parser. (Edition 2015 behaves like 2021 here, as the Edition Guide's comparison is "before 2024.") The service in 2021 called both:

```text
legacy_codec (2015): write lock unavailable
parser (2024):       filled the cache
```

The caller's edition did not matter. The `if let` in the 2015 library was compiled under 2015 rules, so its read guard lived into the `else` branch and the write lock was unavailable. The same code in the 2024 crate released the guard first. When you call a function, you get the semantics of the crate it was written in, and the edition you use to call it affects only how you write the call.

**The prelude is per crate.** The **prelude** is the set of names the compiler brings into scope in every module without an import. The Rust Reference says each crate has a standard library prelude, and the module used depends on the crate's edition: there is a `rust_2015`, `rust_2018`, `rust_2021` and `rust_2024` prelude. The conversion trait `TryInto`, which provides the `try_into` method, is in scope under the 2021 prelude and not under 2018, as this program shows. It calls the method without importing anything:

```rust
fn main() {
    let n: u8 = 300u32.try_into().unwrap_or(u8::MAX);
    println!("{n}");
}
```

Under `--edition 2021` it prints `255`. Under `--edition 2018` it fails with `error[E0599]: no method named 'try_into' found for type 'u32'`, and the compiler's help explains the trait is implemented but not in scope. The method exists on `u32` in both cases; what differs is whether this crate's prelude puts the trait in scope. In the workspace, the 2021 service used `try_into` without an import, and the 2015 library would have needed one.

## 1.9.4 Macros: the one place the boundary is crossed

Everything so far involved compiled code. Macros are different, because a macro is source text that is expanded inside another crate, and you would expect it to be read under the caller's edition. In our workspace, the macro uses `dyn` as a variable name, and a 2021 crate expanded it successfully. That contradicts the expectation.

The Edition Guide explains why. Macros use a system called **edition hygiene**: the tokens inside a macro are marked with the edition they came from. A token is a single unit of source text, such as a word or a symbol. When the macro is expanded in the service crate, the `dyn` token carries a mark saying it was written in a 2015 crate, so it is treated as an ordinary identifier, while the service's own `dyn` would be a keyword. The guide uses the same example: a macro that uses `dyn` as an identifier, defined in a 2015 crate, can be used from a crate of any other edition. The word "hygiene" here is borrowed from macro terminology generally, meaning that the macro's own pieces keep their meaning wherever it is used.

Edition hygiene does not make migration free for macro authors, and the guide is candid about it. Suppose the crate that defines the macro migrates to 2018. `cargo fix --edition` shows no warnings, but the macro now fails when anyone uses it, since its body is read under 2018 rules in which `dyn` is a keyword. The guide advises testing macros directly, in crates of several editions, because the tool may not find these problems automatically. It also says `cargo fix --edition` may not be able to fix a macro that generates syntax that does not work in the next edition, which applies to both `macro_rules!` macros and procedural macros.

## 1.9.5 Where mixing does break

The interoperation rule is real, and it is also a rule about the language, not about every circumstance. Three things can still go wrong, and all of them concern the surrounding system and not the editions themselves.

**An edition needs a compiler that knows it.** Edition 2024 arrived with Rust 1.85.0. I built the same workspace with Rust 1.84.0, installed alongside the others, and Cargo refused to read the parser's manifest:

```text
error: failed to load manifest for workspace member `.../parser`
...
  feature `edition2024` is required

  The package requires the Cargo feature called `edition2024`, but that
  feature is not stabilized in this version of Cargo (1.84.0 ...).
```

Because Cargo reads every manifest before building, the failure appeared for the whole workspace. This is the practical cost of moving a crate to a new edition: every consumer, including people who only depend on your crate, now needs a compiler at least as new as the edition. The edition itself is not at fault. It is a minimum compiler version, which section 3.10 on `rust-version` manages.

**Code generators and macros may not be ready.** The Edition Guide recommends running `cargo update` before migrating, because some dependencies, particularly procedural macros and those that generate code at build time, may have compatibility problems with newer editions, and a newer release may already fix them. This is the macro boundary from section 1.9.4 again, in the form of a dependency.

**Behavior differs across the boundary, by design.** Section 1.9.3 showed that identical source can behave differently depending on the crate it sits in. That is intended, and it matters when you move code between crates. Copying a function from a 2015 library into a 2024 crate keeps the text and changes the meaning of its `if let`.

## 1.9.6 Try it yourself

1. In the workspace, the service is on 2021 and uses `let` chains in no code of its own. Suppose a teammate adds an `if let ... && ...` chain to the service's `main`. What happens, and does it matter that the `parser` crate it depends on is on 2024?
2. The old codec library is the only crate that cannot be migrated, because its maintainer has gone. Does that block the team's move to 2024?
3. A library you maintain moves from 2021 to 2024 and publishes a new version. A user with a Rust 1.80 toolchain reports a build failure. Is that a bug in the migration?

**Solutions.**

1. The build fails with `error: let chains are only allowed in Rust 2024 or later`, which section 1.8 showed. The edition applies to the crate's own source, and the parser's edition does not extend to its callers. The service has to migrate to 2024 itself before it can use the syntax, even though it can call a 2024 crate freely.
2. No. Each crate chooses its edition independently, and the legacy library compiled under `--edition=2015` while the parser compiled under `--edition=2024` in the same build. The legacy library can stay as it is for as long as it compiles. If it ever needs a change, someone has to maintain a fork, but the edition is not what forces that.
3. It is not a bug in the migration, and the library's maintainer should treat it as a decision about the minimum supported version. Edition 2024 requires Rust 1.85.0 or newer, so a 1.80 toolchain cannot read the manifest at all, as the 1.84.0 experiment showed. The maintainer should state the requirement in the documentation and in `rust-version` (section 3.10), and decide whether the new edition is worth the narrower range of compilers.

## Closing thought

An edition is a lens that one crate's source is read through, and the lens is taken off before the crates meet. That is why a 2015 type can be handled by a 2024 function and returned to a 2021 caller without anyone noticing. The boundary is real in two places, which are macros, where the tokens remember their edition, and the compiler version you need to read the lens at all.

## Sources

- [The Rust Edition Guide, What are editions?](https://doc.rust-lang.org/edition-guide/editions/index.html): the rule that crates of different editions must interoperate, that each crate migrates independently, and that changes are "skin deep" with one internal representation.
- [The Rust Edition Guide, Advanced migration strategies](https://doc.rust-lang.org/edition-guide/editions/advanced-migrations.html): edition hygiene for macros, the `dyn` macro example, and the limits of automatic macro migration.
- [The Rust Edition Guide, Transitioning an existing project to a new edition](https://doc.rust-lang.org/edition-guide/editions/transitioning-an-existing-project-to-a-new-edition.html): updating dependencies before migrating, since code-generating dependencies may have problems with newer editions.
- [The Rust Reference, Preludes](https://doc.rust-lang.org/reference/names/preludes.html): the standard library prelude chosen per crate by edition.
- [The Rust Edition Guide, Rust 2024](https://doc.rust-lang.org/edition-guide/rust-2024/index.html): edition 2024 released in Rust 1.85.0.
- [The Cargo Book, The Manifest (the `edition` field)](https://doc.rust-lang.org/cargo/reference/manifest.html): the per-package `edition` key.

The workspace, the old codec library and its absent maintainer are a hypothetical scenario written for this section. All programs, the `cargo build -v` output and the error messages were produced with the stable 1.100.1 toolchain and a separately installed 1.84.0 toolchain, in a scratch directory, on 2026-12-11. The `-v` output was reduced to crate names and edition flags for readability. The statement that edition 2015 behaves like 2021 for the `if let` scope relies on the Edition Guide's description of the change as new in 2024 and on the experiment's result; it was not tested separately for 2021 in this workspace.

Verified on: 2026-12-11
