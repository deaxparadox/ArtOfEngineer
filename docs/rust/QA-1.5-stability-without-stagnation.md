# 1.5 Stability Without Stagnation: The Promise Made at Rust 1.0

Every autumn the ingest team has a small ritual. A new Python minor version ships, someone bumps the version in CI, and the build goes red. Last year the culprit was a library that imported `distutils`, a packaging module that Python 3.12 removed from the standard library. The removal had been announced years earlier, through the deprecation process Python documents in PEP 387, which asks for warnings across at least two minor releases before anything goes away. Nobody on the team had read the warnings, because warnings that do not fail the build are invisible. The upgrade took two engineers most of a week.

Now the team is about to depend on a language whose compiler is released every six weeks. That is roughly eight or nine releases a year, and the same engineers are asking a reasonable question: does each of those cost a week? If it does, the ingest service will be pinned to an old compiler within a year, and every pinned compiler is a security patch and a library upgrade the team cannot take.

This section asks what Rust actually promised when it released version 1.0, how that promise is enforced, what the fine print says, and how a team should plan upgrades around it. The experiments are run against a current compiler, so the answers are observations and not only quotations.

## 1.5.1 Why the early years looked different

The promise is easier to understand against what it replaced. In October 2014, while preparing the 1.0 release, the Rust core team wrote that "since the early days of Rust, there have only been two things you could count on: safety, and change." The language was being redesigned in public, and code written one month often failed to compile the next. That was the right way to find a good design, and the wrong way to build a business on top of one.

When 1.0 shipped on May 15, 2015, the announcement said so directly: the release "marks the end of that churn." From that point, breaking changes were "largely out of scope," with minor caveats such as compiler bugs. The same announcement is careful to add that 1.0 does not mean the language is finished. The question the team had to answer was how to keep both promises at once: do not break working code, and keep improving the language. The answer they chose, and the title of the October 2014 post that proposed it, was to treat "stability as a deliverable."

## 1.5.2 The promise, in its own words

The core sentence comes from that 2014 post. "If your code compiles on Rust stable 1.0, it should compile with Rust stable 1.x with a minimum of hassle." The surrounding text sets the goal: "our responsibility is to ensure that you never dread upgrading Rust."

Read it closely, because it is narrower than it sounds. It says code that compiles on stable should keep compiling on later stable releases. It does not say the program's behavior is frozen in every detail, and it does not promise zero hassle. It says a minimum of hassle, and the rest of this section is about where the hassle can come from.

The post also says what stability does not mean: "We don't mean that Rust will stop evolving." The mechanism that allows both is the one section 1.7 develops, a release train with three channels, and it is worth seeing its effect now.

## 1.5.3 How the promise is enforced: stable means stable

A promise about future compatibility is only credible if the language limits what can enter the stable promise in the first place. Rust does that by gating. New language features and library APIs are flagged as unstable, and per the 2014 post, unstable features "will only be available on the nightly branch, and only if you explicitly 'opt in' to the instability." The stable and beta releases include only features and APIs judged stable, which the post describes as "a commitment to avoid breaking code that uses those features or APIs."

You can watch the gate close. This program tries to turn on an unfinished feature, the never type, with a `#![feature(...)]` attribute at the top of the file:

```rust
#![feature(never_type)]

fn main() {
    println!("hello");
}
```

Compiled with the stable `rustc` 1.99.1 that this book uses, it fails:

```text
error[E0554]: `#![feature]` may not be used on the stable release channel
 --> gated.rs:1:1
  |
1 | #![feature(never_type)]
  | ^^^^^^^^^^^^^^^^^^^^^^^
```

The refusal is deliberate, and the Rust team gave reasons for it. The 2014 post argues that merely advertising a feature as unstable does not work. Once a feature is widely used, it becomes very hard to change, and it points to browser vendor prefixes, which were meant for experiments and became de facto standards. If stable accepted unstable features, library authors would depend on them, and the team could not keep its promise without every library author supporting every channel. So the rule is enforced and not suggested: the stable channel contains only stable features.

This is the point of the roadmap entry's wording, stability without stagnation. Experiments continue on nightly with no promise attached. What reaches stable carries the promise, so the promise stays small enough to keep.

## 1.5.4 The fine print: what "a minimum of hassle" allows

The 2014 post lists the caveats up front: the team reserves the right to "fix compiler bugs, patch safety holes, and change type inference in ways that may occasionally require new type annotations." Each has a reason behind it. A compiler bug that accepted wrong code cannot be preserved forever. A hole in the safety guarantees of section 1.1 cannot stay open for compatibility's sake, and the whole point of the language is that it does not. A change to type inference, the compiler's process of working out types you did not write down, can leave an expression ambiguous where it used to be resolved.

The detailed rules live in RFC 1105, the proposal that defined which changes to stable APIs count as breaking. Its first observation is uncomfortable: "almost any change is technically a breaking change." Under the glob imports Rust had at the time, it notes, even adding a public item to a library can break its users. So the policy cannot be "never break anything," because no library could ever change. It instead sorts changes into major and minor. A major change requires a new major version of the library or language, and examples include renaming, moving or removing a public item. A minor change is allowed, provided it is shallow, meaning the breakage can always be fixed locally in the code that is affected, by an explicit annotation or disambiguation that could have been written in advance. In the RFC's words, minor changes "can never leave you in a state that requires breaking changes to your own code."

The RFC gives a concrete example, and we can run it. Two traits are involved. A trait is a named set of behaviors that types can implement, and a `use_both` function requires a type to implement both:

```rust
trait Trait1 {}
trait Trait2 {
    fn foo(&self);
}

fn use_both<T: Trait1 + Trait2>(t: &T) {
    t.foo()
}

struct Header;
impl Trait1 for Header {}
impl Trait2 for Header {
    fn foo(&self) {
        println!("Trait2::foo");
    }
}

fn main() {
    use_both(&Header);
}
```

This compiles and prints `Trait2::foo`. Now suppose the author of `Trait1` publishes a new minor version that adds a method named `foo` with a default body, meaning an implementation that types get for free. The only change is to the first line:

```rust
trait Trait1 {
    fn foo(&self) {}
}
```

Our code did not change, but it no longer compiles:

```text
error[E0034]: multiple applicable items in scope
 --> ambig_after.rs:9:7
  |
9 |     t.foo()
  |       ^^^ multiple `foo` found
  |
note: candidate #1 is defined in the trait `Trait1`
note: candidate #2 is defined in the trait `Trait2`
```

Inside `use_both`, the call `t.foo()` used to have one possible meaning, and now it has two. The compiler refuses to guess. This is exactly the shape of breakage RFC 1105 classifies as minor: the fix is local, and it can be written in advance. Spelling out which trait you mean, in the explicit call form the RFC calls UFCS (universal function call syntax), `Trait2::foo(t)`, removes the ambiguity. I compiled that form against both versions of `Trait1`, and it prints `Trait2::foo` in each. Notice also what did not break: the line `impl Trait1 for Header {}` still compiles, because the new method has a default body. Had the new method been required, with no default, every implementation would have failed with `error[E0046]: not all trait items implemented, missing: foo`, which is a different kind of change, and under the RFC's principles it is a major one.

Does this kind of thing happen in current releases? The release notes of the Rust repository have a Compatibility Notes section for each version, and the section for 1.100.0 lists changes of exactly this fine-print type. One says that closures now capture variables used in `if let` more precisely, which "may cause new errors". Another says that some implementations on `Box` were generalized to arbitrary allocators, "which may cause new type inference errors". The promise is not that nothing changes. It is that the changes are small, announced, and locally fixable.

The team also tests this. Crater, a tool in the Rust project, builds a large number of crates, runs their test suites and compares the results between two versions of the compiler, with the stated purpose of detecting regressions. And when a regression slips through, the response is another release. Version 1.100.1, published on 2026-11-27, exists to fix one: its release note describes fixing a regression in which some types were no longer inferred as having `Iterator` impls, caused by a change that "unintentionally caused existing code to not be seen as implementing `Iterator` when a valid implementation was present." That is the promise operating as intended. A breakage in stable code was treated as a bug in the compiler, not as an acceptable cost of progress.

## 1.5.5 Where deliberate breaks go: editions

The fine print above covers accidents and corrections. It leaves a different question: what if the language team decides some old syntax was a mistake and wants it gone? A compatibility promise with no exits would freeze every early mistake forever.

Rust's exit is the **edition**. An edition is a named snapshot of the language, currently 2015, 2018, 2021 and 2024, that each crate chooses in its own configuration file. Changes that would break old code are allowed only between editions, and only for crates that opt in. Section 1.8 explains the mechanism, and section 1.9 explains how crates of different editions work together. For this section, an experiment shows what the promise means in practice.

The program below is written in the style of early Rust. It uses `try!`, an old macro for propagating errors that was later replaced by the `?` operator, and it declares a trait method with an unnamed parameter, `fn measure(&self, u8)`, which older Rust allowed:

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
    println!("{}", Header.measure(2));
    println!("{}", file_len("/etc/hostname").is_ok());
}
```

I compiled it with the current compiler, `rustc` 1.99.1, once per edition. This is a style I wrote to exercise the old rules. I am not claiming it is code that was valid on the day 1.0 shipped. With `--edition 2015` it compiles, with three warnings: anonymous parameters "are deprecated and will be removed in the next edition", and the `try!` macro is deprecated, with a note to use the `?` operator. It runs and prints `10` and `true`. With `--edition 2018`, `2021` or `2024`, it stops with two errors, one for the unnamed parameter and one for the `try!` macro.

Two things follow. A brand-new compiler still builds code written to the oldest edition's rules, which is the promise honored. And the removal of those idioms happened at an edition boundary, announced first as warnings, and only for crates that chose the new edition. Updating the code is a small mechanical change. Naming the parameter and replacing `try!(...)` with `?` gives a version I also compiled under both `2015` and `2024`, and it prints the same output (the changed parts only; the imports and `main` stay as before):

```rust
trait Measure {
    fn measure(&self, scale: u8) -> usize;
}

fn file_len(path: &str) -> Result<usize, std::io::Error> {
    let mut text = String::new();
    File::open(path)?.read_to_string(&mut text)?;
    Ok(text.len())
}
```

## 1.5.6 What the promise does not cover

Plenty is outside the promise, and a team that confuses these will be surprised.

It covers the compiler and the standard library, not the libraries you depend on. The 2014 post says the release channels are about making upgrades of Rust itself painless, and that library authors should follow semantic versioning, the convention where a version number's three parts mark breaking changes, compatible additions and bug fixes. A third-party crate can break you in a new major version, as a Python library can.

It does not cover a library's choice to require a newer compiler. A crate can raise its minimum supported Rust version, and then an older pinned compiler cannot build it. Section 3.10 covers how that is declared and managed.

It does not cover unstable features, which RFC 1105 says explicitly, even if one is accidentally reachable on stable through a compiler bug. And it covers API compatibility. The RFC says that language features, lints, type inference and similar matters are outside its scope, which is why the type-inference changes above are handled by release notes and testing and not by the RFC's rules.

## 1.5.7 What this means for the team's upgrade plan

Return to the question from the opening. Does each six-week release cost a week? The documented policy and the evidence above suggest no, but it also suggests the work is not zero, so the plan should be shaped by the fine print.

The team should upgrade often, since small steps mean small fixes, and the promise is aimed at that rhythm. Each upgrade should be a routine change to the pinned toolchain version (section 3.9 covers pinning in `rust-toolchain.toml`), run through the normal build and tests. The compiler's warnings should be read, because deprecations arrive as warnings first, exactly as `try!` did in the experiment above. And the Compatibility Notes of each release are the short list of what could newly fail, which makes them worth a glance before an upgrade.

Compare this with the autumn ritual. Python's PEP 387 also warns before removal. The difference is not that Python is careless. The two policies have different defaults: Python's allows removal after a deprecation period, while Rust's stable promise treats removing a public item as a major change, and moves deliberate removals to editions that crates opt into one at a time.

## 1.5.8 Try it yourself

1. In the `Trait1`/`Trait2` example, adding `fn foo(&self) {}` to `Trait1` broke `t.foo()` but not `impl Trait1 for Header {}`. Predict what happens to each if the new method is declared as `fn foo(&self);` with no body, then compile it and check.
2. Take the early-style program from section 1.5.5 and make it compile under edition 2024 with the fewest changes. List the changes.
3. Your team wants to upgrade the compiler automatically every six weeks. Write three checks you would put in the process, and say which part of the promise each one guards.

**Solutions.**

1. The impl breaks, and so does the call. With no default body, `Header` must now provide `foo` for `Trait1` as well, and compiling gives `error[E0046]: not all trait items implemented, missing: foo`, alongside the ambiguity error at the call. Requiring every implementer to change is a major change, which is why the RFC permits adding a method only when it has a default.
2. Two changes. Give the unnamed parameter a name: `fn measure(&self, scale: u8) -> usize;` in the trait. Replace `try!(try!(File::open(path)).read_to_string(&mut text));` with `File::open(path)?.read_to_string(&mut text)?;`. I compiled the result under `--edition 2015` and `--edition 2024`, and both print `10` and `true`.
3. A sensible set: run the full build and tests on the new toolchain in CI before it is adopted, which guards the compile-compatibility promise and catches the type-inference and minor changes the fine print allows. Treat compiler warnings as visible in CI, since deprecations arrive as warnings before they become errors. And read the release's Compatibility Notes, because that is where the project lists changes that may newly fail. A fourth, if you pin versions, is to check that your dependencies' minimum supported Rust version does not exceed your toolchain, since that is outside the language's promise.

## Closing thought

Rust's stability does not come from refusing to change. It comes from sorting changes by who has to pay for them: experiments are free on nightly, small corrections are announced and locally fixable, and deliberate breaks wait for an edition that each crate opts into. The result is a language you can upgrade on a schedule and not at a crisis.

## Sources

- [Stability as a Deliverable](https://blog.rust-lang.org/2014/10/30/Stability/) (Rust Blog, October 30, 2014): the stability commitment, the compile-on-1.x sentence, the nightly-only gating of unstable features, the reasons for enforcing it, and the listed caveats.
- [Announcing Rust 1.0](https://blog.rust-lang.org/2015/05/15/Rust-1.0/) (Rust Blog, May 15, 2015): that 1.0 marks the end of churn and the start of the stability commitment, with minor caveats such as compiler bugs.
- [RFC 1105: API Evolution](https://rust-lang.github.io/rfcs/1105-api-evolution.html): the definition of major and minor breaking changes, the `Trait1`/`Trait2` example, and the statement that unstable features are outside the promise.
- [Rust RELEASES.md](https://github.com/rust-lang/rust/blob/master/RELEASES.md): the 1.100.0 Compatibility Notes and the 1.100.1 regression fix, as read on the verification date.
- [rust-lang/crater](https://github.com/rust-lang/crater): the description of Crater as a tool that detects compiler regressions by building many crates and comparing results between compiler versions.
- [PEP 387, Backwards Compatibility Policy](https://peps.python.org/pep-0387/) and [What's New in Python 3.12](https://docs.python.org/3/whatsnew/3.12.html): Python's deprecation policy and the removal of `distutils` in 3.12.

The ingest team and its autumn upgrade ritual are a hypothetical scenario written for this section. All Rust programs and error messages were compiled and run with `rustc` 1.99.1 on the author's machine, and diagnostic wording can change between releases. The count of releases per year follows from the six-week rhythm and is an estimate. The `try!` program is written in the style of early Rust to exercise edition rules and is not a claim about what compiled on any specific historical release. The RELEASES.md text is quoted from the file as it stood on the verification date, when it listed 1.100.1 as the newest version.

Verified on: 2026-12-11
