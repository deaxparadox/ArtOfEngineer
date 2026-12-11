# 1.6 Release Channels: Stable, Beta, Nightly

The ingest team has agreed to adopt Rust for the header parser, and now an ordinary question lands on someone's desk: which Rust? Three people have three answers. The engineer setting up CI says to use whatever `rustup` installs by default. The engineer who reads release notes for fun says to track the newest compiler so the team never falls behind. And the engineer who wrote the parser's `unsafe` block, the one place that takes back the compiler's guarantees from [section 1.1](QA-1.1-the-three-goals-safety-speed-concurrency.md), wants a tool that checks that block for undefined behavior, and has heard it only works on something called nightly.

All three are right about something, and none of them is describing the whole picture. [Section 1.5](QA-1.5-stability-without-stagnation.md) explained that Rust keeps its compatibility promise by sorting what reaches users into channels. This section asks what each channel is for, what you can and cannot do on each, how to select one, and which jobs in the team's pipeline should use which. Everything below was run, not just read: I installed all three channels into a scratch directory, separate from the machine's normal toolchain, and used them.

## 1.6.1 Three channels, three jobs

Rust is released through three **release channels**: parallel streams of the same compiler, built from the same repository at different points in its life. They are named stable, beta and nightly.

**Nightly** is built automatically every night from the main development branch, which is where new work lands. It contains whatever has been merged lately, including features that are unfinished. **Beta** is the snapshot that will become the next stable release; it exists for a few weeks so that problems can be found before they reach everyone. **Stable** is a release that has been through beta and is the one the compatibility promise applies to. It ships every six weeks, with occasional point releases between them. Section 1.7 follows a single feature through this pipeline in detail. For now, treat the channels as three places you can stand.

The version numbers show the staggering directly. On the day I wrote this section I installed each channel and asked its compiler for its version:

| Channel | `rustc --version` on 2026-12-11 |
|---|---|
| stable | `rustc 1.100.1 (20ddd0171 2026-11-25)` |
| beta | `rustc 1.101.0-beta.5 (a9eafdc71 2026-12-04)` |
| nightly | `rustc 1.102.0-nightly (e25a27c33 2026-12-10)` |

Read down the column. Stable is 1.100, beta is the next release, 1.101, and nightly is already working toward 1.102. The `.1` on stable marks a point release, a small patch published between the six-week releases to fix a regression (section 1.5 described the 1.100.1 fix). The `.5` on beta suggests this is the fifth beta build of 1.101, consistent with the Book's description of beta as something that is repaired and rebuilt while it is tested. The release notes date 1.100.0 on 2026-11-12, and adding six weeks gives 2026-12-24 as the date 1.101.0 would reach stable, if the six-week rhythm holds. That date is my arithmetic, and not an announced schedule.

## 1.6.2 Stable: where the team lives

Stable is the default. A fresh `rustup` installation gives you the stable channel, and the Rust Book says most Rust developers use stable most of the time. It is the only channel that carries the promise from section 1.5: code that compiles on stable keeps compiling on later stable releases, with minimal hassle.

There is one operational detail the team should absorb, because it changes the answer to "can we stay on the old compiler?" The Rust Book states that the project supports the most recent stable version. When a new stable arrives, the previous one reaches end of life, so each version is supported for six weeks. The practical consequence is that a team pinned to a compiler from last year is running a compiler that nobody is fixing. That is another reason the routine upgrades from section 1.5 matter: the promise makes them cheap, and the support policy makes skipping them expensive.

For the ingest service, then: production builds use stable, pinned to a specific version in the repository so every machine builds with the same compiler, a technique section 3.9 covers.

## 1.6.3 Beta: an early warning that costs one CI job

Beta is the one channel most developers never install on their own machine. The Rust Book is explicit about how it expects beta to be used: most users do not use beta actively, but test against it in their continuous integration (CI) systems, the automated builds that run on every change, to help Rust discover possible regressions.

The reasoning is a simple trade. Beta is a release that has not yet been shipped to the world, and if something that worked in 1.100 stops working in 1.101, the cheapest moment for everyone to learn that is while the release is still beta. The team reports it, a fix is applied to the main branch, and the fix is backported to beta, which produces another beta build (the `beta.5` in the table above is that process visible from the outside). A team that runs its test suite against beta once a day, or once per change, is one of the earliest observers of any change that would otherwise hit stable. The cost is one extra CI job, and it is allowed to be informational: a red beta job does not need to block a merge, but it deserves a look before the next stable arrives.

Beta is not a place to use new features. It enforces the same rule as stable. I compiled a program that enables an unfinished feature on each channel; the next section shows the result.

## 1.6.4 Nightly: the workshop

Nightly is where Rust is made. Everything that stable refuses to do, nightly allows, as long as you ask explicitly. There are two ways to ask.

The first is a **feature flag**, an attribute at the top of a source file that opts in to one unfinished language or library feature. The second is the compiler's `-Z` options, a family of experimental command-line switches. Both are rejected on every other channel.

Here is a small program using `try` blocks, a not-yet-stable feature that lets you use the `?` operator inside a block and collect the result, as if the block were a little function:

```rust
#![feature(try_blocks)]

fn main() {
    let total: Result<u32, std::num::ParseIntError> = try {
        let a: u32 = "40".parse()?;
        let b: u32 = "2".parse()?;
        a + b
    };
    println!("{total:?}");
}
```

The `?` operator on each `parse()` call returns early with the error if the text is not a number, and otherwise gives the value. I compiled the same file with each channel:

| Channel | Result |
|---|---|
| stable | error E0554: `#![feature]` may not be used on the stable release channel |
| beta | error E0554: `#![feature]` may not be used on the beta release channel |
| nightly | compiles; the program prints `Ok(42)` |

Notice the two different failures that can occur on a channel that lacks the feature. If you write the attribute on stable or beta, you get E0554, shown above. If you leave the attribute out and use the syntax anyway, even nightly refuses, with error E0658: `try` expression is experimental. I tried both, and each message points to a tracking issue on the Rust repository, the project's public record of where the feature stands. So two locks are involved. Nightly alone does not unlock the feature. You must be on nightly and say which feature you mean, which is what makes accidental dependence on unfinished work hard.

The same split applies to `-Z` options. On stable, `rustc -Zunpretty=hir hello.rs` fails with "the option `Z` is only accepted on the nightly compiler," and on nightly the same command prints the compiler's internal view of the program.

Nightly comes with costs that the other channels do not have, and the team should understand them before putting it near anything important. A nightly feature has no stability promise at all. The Rust Book notes that in-progress features are still changing, which is why it documents only stable ones. A feature that compiled yesterday can change shape tomorrow or be removed. And the builds themselves are less reliable: the rustup documentation warns that nightly toolchains may fail to build, so for a given date there may be no toolchain available, and some nightly builds are published with missing non-default components, such as `clippy`, the Rust linter. The rustup book suggests a minimal installation profile, which always works, or pinning a specific dated nightly that is known to contain what you need.

## 1.6.5 The reason the team needs nightly: checking the `unsafe` block

Return to the third engineer. The parser's `unsafe` block takes responsibility back from the compiler, so the team wants an independent check. Miri is a tool that runs a Rust program in an interpreter that watches for undefined behavior, the family of bugs from section 1.1 where the language makes no promise about what happens. Miri's own documentation says to install it on nightly with `rustup +nightly component add miri`. I checked the component lists: Miri was offered on nightly and not on stable or beta.

Here is the 3 a.m. bug from section 1.1 reproduced in `unsafe` Rust. It keeps a raw pointer, which is an address with none of the compiler's tracking, to a string's bytes, lets the string be freed, and reads through the pointer afterward:

```rust
fn main() {
    let first_header: *const u8;
    {
        let batch = String::from("host: a.example");
        first_header = batch.as_ptr();
    }
    let byte = unsafe { *first_header };
    println!("{byte}");
}
```

The `unsafe` keyword is what lets the program dereference the raw pointer at all. The compiler accepts it, and a normal run on stable printed `9`. The string started with the letter `h`, whose byte value is 104, so the program read something else from memory that had been given back. That is the "same code, different outcomes" behavior from section 1.1 made visible, from one run on one machine. Under Miri on nightly, the program is stopped, with the precise cause:

```text
error: Undefined Behavior: memory access failed: alloc315 has been freed, so this pointer is dangling
 --> src/main.rs:7:25
  |
7 |     let byte = unsafe { *first_header };
  |                         ^^^^^^^^^^^^^ Undefined Behavior occurred here
  |
help: alloc315 was allocated here:
 --> src/main.rs:4:21
help: alloc315 was deallocated here:
 --> src/main.rs:6:5
```

This is better than the segfault in two ways. It fires every time, not only when memory happens to have been unmapped. And it tells the three-event story, allocated at line 4, deallocated at line 6, used at line 7, so the developer sees the bug the same way the borrow checker would have.

This also settles the team's argument. Nobody ships nightly. The production binary is built with pinned stable, and a separate CI job runs Miri on nightly against the test suite, as a quality tool and not a deployment target. The channel that carries no promise is confined to the job where a failure costs nothing.

## 1.6.6 Choosing a channel with rustup

`rustup`, the toolchain manager, does the selecting. It installs channels side by side and picks one per command, per directory or per project. The Rust Book shows installing nightly with `rustup toolchain install nightly`, and `rustup toolchain list` shows what is installed. In the scratch installation it listed `stable` (the default), `beta` and `nightly`.

Three ways to choose, from narrowest to widest:

**One command.** Put the channel name after a plus sign: `cargo +nightly --version` printed `cargo 1.102.0-nightly`, and `cargo +beta --version` printed `cargo 1.101.0-beta.5`. Only that command is affected.

**One project.** Put a `rust-toolchain.toml` file in the project's root directory:

```text
[toolchain]
channel = "beta"
```

Inside that directory, `rustc --version` printed `rustc 1.101.0-beta.5`, and one directory up it printed the default stable, 1.100.1. `rustup show active-toolchain` reported that the toolchain was "overridden by" the file. The rustup documentation says this file is suitable to check in to source control, so the whole team and CI get the same compiler, and that if the toolchain is pinned to a specific release, `Cargo.lock` should probably be tracked as well.

**A specific date.** Because nightly changes daily, a project that depends on it should pin one. The file below selects a particular dated nightly and asks rustup to include Miri:

```text
[toolchain]
channel = "nightly-2026-12-11"
profile = "minimal"
components = ["miri", "rust-src"]
```

When I ran `rustc --version` in a directory containing it, `rustup` installed that toolchain on demand and then printed `rustc 1.102.0-nightly (e25a27c33 2026-12-10)`. The date in the channel name is the date of the nightly release; the compiler reports the date of its source commit, a day earlier. That is the practice the rustup book recommends for a nightly you depend on: install a specific date and pin it, so a broken nightly cannot surprise you.

## 1.6.7 The team's plan

Putting the pieces together, the ingest team's toolchain policy is short:

| Job | Channel | Why |
|---|---|---|
| Production builds, developer machines | Stable, pinned in `rust-toolchain.toml` | The only channel with the compatibility promise, and the only supported one |
| Daily or per-change CI job | Beta, allowed to fail | Early warning of regressions before the next stable |
| Miri and other nightly-only tools | A pinned dated nightly, in its own CI job | Needs nightly, and a pin keeps it reproducible |

The three engineers from the opening each get their answer, and none of the answers requires anyone to run an unfinished compiler in production.

## 1.6.8 Try it yourself

1. The `try_blocks` program fails on beta with E0554. Without running it, predict what happens on stable if you delete only the first line, the `#![feature(try_blocks)]` attribute, and say which error code appears.
2. Why does Rust use two different errors, E0554 and E0658, instead of one? What does each lock protect?
3. Write a `rust-toolchain.toml` that pins the team's production builds to a stable release. What is the advantage over writing `channel = "stable"`?

**Solutions.**

1. You get E0658: `try` expression is experimental. The feature gate in the source file is missing, so the compiler objects to the syntax itself. I ran this on stable and on nightly, and both gave E0658. Nightly does not enable the feature on its own either.
2. E0554 guards the channel: a source file may not use the feature attribute at all unless the compiler is nightly. E0658 guards the feature: using unfinished syntax or an API without enabling it is an error even on nightly. Together they mean that using unstable work requires both choosing the nightly toolchain and naming the feature.
3. For example `channel = "1.100.1"`. A named release such as `1.100.1` selects exactly that compiler on every machine and in CI. `channel = "stable"` means whatever stable is at the moment each machine last updated, so two developers could build with different compilers. The rustup documentation lists specific releases such as `1.45.2` as valid toolchains. The trade-off is that you must raise the version deliberately, which is what the routine upgrades of section 1.5 are for.

## Closing thought

The three channels are one compiler observed at three moments in its life: still being made, being tested, and being relied on. Use the first for tools, the second for early warning, and the third for anything you ship.

## Sources

- [The Rust Programming Language, Appendix G: How Rust is Made and "Nightly Rust"](https://doc.rust-lang.org/book/appendix-07-nightly-rust.html): the three channels, the train model, testing against beta in CI, support for only the latest stable, feature flags available only on nightly, and `rustup` usage.
- [The rustup book, Channels](https://rust-lang.github.io/rustup/concepts/channels.html): channel definitions, installing and switching nightly, nightly availability and missing components, and dated nightly toolchains.
- [The rustup book, Overrides](https://rust-lang.github.io/rustup/overrides.html): directory overrides, the `rust-toolchain.toml` file, specific release names, and checking the file into source control.
- [Miri repository](https://github.com/rust-lang/miri): what Miri detects and the instruction to install it on nightly with `rustup +nightly component add miri`.
- [Stability as a Deliverable](https://blog.rust-lang.org/2014/10/30/Stability/) (Rust Blog, October 30, 2014): unstable features available only on nightly and only by explicit opt-in.

All programs and commands were run with `rustup` 1.29.2 into a scratch toolchain directory, separate from the machine's usual installation: stable `rustc` 1.100.1, beta 1.101.0-beta.5 and nightly 1.102.0-nightly, on 2026-12-11. The earlier sections of this chapter used the machine's own `rustc` 1.99.1. The `9` printed by the use-after-free program comes from one run on one machine and is undefined behavior, so it is an example and not a reproducible value. The ingest team and its three engineers are a hypothetical scenario written for this section. Nightly builds and the feature tracking issues change daily, so the E0658 note and the nightly version will differ when you try this.

Verified on: 2026-12-11
