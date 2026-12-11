# 1.7 The Release Train: How a Feature Travels From Nightly to Stable

A teammate pastes a snippet into the ingest team's chat. It is from a 2023 blog post about cleaning up deeply nested parsing code, and it starts like this:

```rust
#![feature(let_chains)]

fn first_host(line: &str) -> Option<&str> {
    line.strip_prefix("host: ")
}

fn main() {
    let line = "host: a.example";
    if let Some(h) = first_host(line) && h.len() > 5 {
        println!("routable: {h}");
    }
}
```

"That needs nightly," the teammate writes, "so we can't use it." Someone else deletes the first line, tries it on the team's stable compiler, and it works. The thread goes quiet for a moment, and then someone asks the useful question: if that feature needed nightly in 2023 and works on stable now, what happened in between, and could we have predicted it? Because another engineer has been waiting on a different feature, `try` blocks, for the parser's error handling, and wants to know when it lands.

[Section 1.6](QA-1.6-release-channels-stable-beta-nightly.md) described the three channels as places to stand. This section follows a single feature as it moves between them, using the project's own records of one real feature, and ends by working out what can and cannot be predicted about the one the team is waiting for. Dates and quotations below come from the Rust repository and the process documents cited at the end. The compiler experiments were run on the stable, beta and nightly toolchains from section 1.6.

## 1.7.1 The puzzle: a stale flag, on three channels

First, reproduce what the teammate saw. I saved the snippet as is, then a copy without its first line, and compiled both with each channel in the edition 2024 setting, the newest of Rust's editions (section 1.8 explains them):

| Channel | With `#![feature(let_chains)]` | Without it |
|---|---|---|
| stable (1.100.1) | error E0554 | compiles, prints `routable: a.example` |
| beta (1.101.0-beta.5) | error E0554 | compiles, prints `routable: a.example` |
| nightly (1.102.0-nightly) | compiles with a warning | compiles, prints `routable: a.example` |

The errors and the warning carry nearly the same sentence, which is the clue the rest of the section follows up: the feature `let_chains` "has been stable since" 1.88.0 "and no longer requires an attribute to enable." On stable the attribute is an error, because section 1.6 showed that stable refuses `#![feature]` entirely. On nightly it is only a warning, because nightly still allows feature attributes, but it tells you the attribute is no longer needed.

One more result matters before we go on. When I compiled the plain snippet on stable with `--edition 2021` instead, it failed with "let chains are only allowed in Rust 2024 or later." So the feature did not simply become stable. It became stable for a particular edition, and we will see why shortly.

The sentence contains a version number, 1.88.0, which means the compiler knows when this feature graduated. Somewhere in the machinery, the journey from nightly to stable is recorded. The rest of this section follows that record.

## 1.7.2 The train, with real dates

The release train from [section 1.6](QA-1.6-release-channels-stable-beta-nightly.md) is a fixed schedule. Every six weeks, whatever is on the main development branch, `master`, becomes the beta branch of the next release, and six weeks later that beta becomes stable. Here is the picture, with A, B and C standing for consecutive releases:

```text
 week        0      6      12     18
 master  ----|------|------|------|-->  (nightly, every night)
             |      |      |      |
 beta        +--A---+--B---+--C---+
                    |      |      |
 stable             +--A---+--B---+--C
```

Read it down each column. At week 0, a snapshot of `master` is cut and becomes beta A, and `master` carries on, building a new nightly every night. At week 6, A is promoted to stable, B is cut from `master` and becomes the new beta, and A stays stable until week 12, when B replaces it. Every release therefore spends six weeks as beta before shipping.

The real release dates for the versions we are about to need show how regular this is. The release notes give 1.86.0 on 2025-04-03, 1.87.0 on 2025-05-15, 1.88.0 on 2025-06-26 and 1.89.0 on 2025-08-07. Each gap is exactly 42 days, and every date is a Thursday.

The Rust Forge, the project's handbook, documents the mechanics of a release. A few details are useful for reasoning about timing. Release day is Thursday. The beta branch forks off just before the version number on `master` is bumped, a step the document schedules for the Friday before release week, and the branches are promoted on the Monday. The new beta is built automatically at 00:00 UTC every day, and the start of the new cycle's compatibility-testing runs, the Crater runs from section 1.5, is also kicked off as soon as the new beta is out. So the exact moment a given commit crosses from "nightly only" to "will ship in the next release" is the beta fork, a few days before the release it coincides with.

## 1.7.3 One feature's journey: `let` chains, from RFC to 1.88.0

Now follow `let_chains`. Everything below comes from the Rust repository's own records.

**A proposal.** On 2018-07-13 the feature's RFC, number 2497, was started. An RFC, short for "request for comments," is the written proposal the Rust project uses to decide whether a language change should happen. Its tracking issue, below, names it "if- and while-let-chains, take 2." It proposed extending `if let` and `while let` so several `let` conditions could be chained with `&&`, which is exactly what our snippet does.

**A tracking issue and a gate.** On 2018-08-24 the project opened issue 53667 as the feature's tracking issue, the single public page that records where an unstable feature stands: what is implemented, what is open, and what is blocking stabilization. The code behind it was gated by the feature flag `let_chains`, which is why the 2023 blog post had to start with the attribute. For almost the next seven years the feature lived on nightly, usable by anyone willing to opt in, while the design problems were found and worked through.

**A stabilization proposal.** On 2024-11-10 a pull request titled "Stabilize let chains in the 2024 edition" was opened, numbered 132833. The compiler development guide describes what a stabilization needs. The author writes a stabilization report, which summarizes the design decisions and any ways the final feature departs from the RFC. A change to the Reference, the language's formal description, must be written and reviewed by the documentation team. The relevant teams, here language, types, compiler and others, are notified. When the discussion settles, a team member proposes `@rfcbot fcp merge`, which opens a **final comment period**: a fixed window during which anyone on the teams can raise a last objection. Only after that can the change be merged. This pull request stayed open for 163 days.

**A narrowing.** The pull request's title already contains the answer to the edition puzzle. The 1.88 announcement explains: let chains are only available in the 2024 edition, because the feature depends on a change to the scope of temporary values in `if let` that makes drop order more consistent. Earlier attempts to make it work for all editions ran into difficult edge cases, and the 2024 edition made it feasible. The compiler development guide says outright that the final stabilized feature often differs from the original RFC, and that this is acceptable as long as the differences are highlighted and explained. This is stability without stagnation in action: the team shipped a narrower promise, one it could keep, in place of a broader one it could not.

**The merge.** On 2025-04-22 the stabilization pull request was merged, and the tracking issue was closed at the same moment. That was the moment the feature became part of `master`. From the next nightly onward, the compiler stopped requiring the attribute.

**The ride.** The 1.88.0 release notes list "Stabilize `#![feature(let_chains)]` in the 2024 edition" under Language, with the number of that pull request. The release itself happened on 2025-06-26, 65 days after the merge, which is nine weeks and two days. That fits the train: the merge landed on `master` during the weeks before the beta fork for 1.88, so it was in the snapshot that became beta, and the beta turned into 1.88.0 six weeks later.

How does the compiler later know to say "stable since 1.88.0"? The compiler development guide explains this part. A feature gate is declared in a central list in the compiler's source. Stabilizing moves that entry from the unstable list to an accepted list, and the version field is not filled in by hand: the author writes the placeholder `CURRENT_RUSTC_VERSION`. When the beta branch is created, the release process runs a script, `replace-version-placeholder`, which replaces the placeholder with the actual version number. That is why a feature merged on a Tuesday does not know its release until the beta fork decides it, and why the error message on every later compiler can quote it.

## 1.7.4 What the train makes predictable

The journey separates two kinds of time, and only one of them can be planned.

The time from merge to stable is predictable, within a window. A change merged to `master` is either before a beta fork or after it. If it lands just before the fork, it rides the next beta and ships in about six weeks. If it lands just after, it waits for a full cycle on `master` and then a full cycle as beta, about twelve weeks. Anything between those extremes is a position in a six-week window. Let chains, merged 65 days before release, sit inside that window.

You can run the same arithmetic forward from today. The release notes give 1.100.0 on 2026-11-12. Adding six weeks at a time gives the dates below, assuming the rhythm continues, which is arithmetic and not an announced schedule:

| Release | Expected stable date (derived) |
|---|---|
| 1.101.0 (currently beta) | 2026-12-24 |
| 1.102.0 (currently nightly) | 2027-02-04 |
| 1.103.0 | 2027-03-18 |

So a stabilization merged to `master` in mid-December 2026 is already before the 1.102 fork and would be expected in 1.102.0, on or about 2027-02-04. One merged at the end of December would miss it and be expected in 1.103.0, around 2027-03-18. For anything landing within a few days of a fork, check the release notes and the version fields and not the calendar.

What the train does not predict is when a feature will be stabilized at all. The six-week rhythm schedules releases and has no authority over the features inside them. The Rust Book makes the relevant point: if a feature misses a train, there is no need to worry, because another one leaves soon, and that removes the pressure to rush an unpolished feature in near a deadline. The consequence is that `let_chains` waited nearly seven years in total, and the train did nothing to shorten that.

## 1.7.5 So when will `try` blocks arrive?

Back to the engineer waiting for `try` blocks. The compiler's message from section 1.6 pointed to a tracking issue, number 154391, titled "Tracking Issue for homogeneous `try_blocks`," and I looked it up through the GitHub interface. It was created on 2026-03-25, it was open on the day I checked, and its labels include `B-RFC-approved` and `T-lang`, meaning the design has an accepted RFC and belongs to the language team. I read only its title, state, creation date and labels, and none of them gives a stabilization date.

The honest answer for the team is therefore a method and not a date. The feature is on the nightly stage of the journey: implemented behind a gate, with an approved RFC. Before it ships, it needs a stabilization report, a Reference update, a final comment period and a merge. Once a merge happens, the arithmetic of section 1.7.4 turns it into a release number within about a six-week window, and the release notes confirm it. Until then, the team should treat `try` blocks as unavailable, and if the parser's error handling matters now, write it with `?` and helper functions, which work on stable today. When the feature graduates, the compiler will announce it exactly the way it announced `let_chains`.

## 1.7.6 When the train needs a repair

Nothing in the schedule means every release is flawless. The same machinery has a lever for problems. A regression found during beta is fixed on `master` and backported to the beta branch, which produces a new beta build, as the Rust Book describes. A regression found after release is handled with a point release, such as 1.100.1 in section 1.5, which fixed a case where existing code was no longer seen as implementing `Iterator`. The Forge process lists backports to beta and stable as part of normal release work, and the Crater compatibility runs for the next cycle start as soon as the new beta is out, so that results can be triaged while the beta is still being tested.

## 1.7.7 Try it yourself

1. A stabilization pull request is merged to `master` on 2026-12-16. Using the derived dates in section 1.7.4, which release do you expect it in, and on roughly what date? What if it were merged on 2026-12-29?
2. Compile a program that carries `#![feature(let_chains)]` on stable, beta and nightly. Why does the nightly run warn while the other two fail, when both say the feature is stable?
3. Your project builds only on a pinned nightly and carries several `#![feature]` attributes. How would you find the ones that have graduated, and what would it take to move the project to stable?

**Solutions.**

1. 2026-12-16 falls before the likely fork for 1.102, which happens in the days before 1.101.0's expected 2026-12-24 release, so you would expect 1.102.0 on about 2027-02-04, six weeks as beta after the fork. Merged on 2026-12-29, it falls after that fork, so it waits for 1.103.0, around 2027-03-18. Both answers are derived from six-week arithmetic, and a merge within a few days of the fork should be checked against the release notes.
2. They apply two separate rules. Stable and beta reject every `#![feature]` attribute, as section 1.6 showed, so the attribute is an error there whether or not the feature has graduated. Nightly allows feature attributes, so a graduated feature only triggers the `stable_features` lint, shown as a warning, telling you the attribute is no longer needed.
3. Compile on the pinned nightly. Each graduated feature produces a `stable_features` warning that names the version in which it became stable, and you can delete those attributes. Any attribute that does not produce the warning is still unstable, and while one remains the project cannot build on stable at all. Once none remain, the oldest stable compiler that can build it is the highest "stable since" version among the features you removed (and, for let chains, the 2024 edition), which is what you would record as the minimum supported version (section 3.10).

## Closing thought

The six-week train runs on a timetable, but nothing on the timetable decides which features are on board. A feature earns its seat through years of design and a review that ends in a merge, and from that merge on, the train turns its arrival into arithmetic.

## Sources

- [Rust Forge, The Rust Release Process](https://forge.rust-lang.org/release/process.html): Thursday release day, the version bump and branch promotion steps, the daily beta build, backports, and starting the next cycle's Crater runs.
- [Rust Compiler Development Guide, Stabilizing language features](https://rustc-dev-guide.rust-lang.org/stabilization-guide.html): the stabilization report, Reference update, team nomination, final comment period, the `accepted` list and the `CURRENT_RUSTC_VERSION` placeholder.
- [Rust Compiler Development Guide, Feature gates](https://rustc-dev-guide.rust-lang.org/feature-gates.html): how feature gates are declared and removed, and that library features use a different mechanism.
- [The Rust Programming Language, Appendix G: How Rust is Made and "Nightly Rust"](https://doc.rust-lang.org/book/appendix-07-nightly-rust.html): the train model, beta testing and backports, and that a missed train reduces the pressure to rush a feature.
- [RFC 2497: if- and while-let-chains, take 2](https://rust-lang.github.io/rfcs/2497-if-let-chains.html): the proposal, started 2018-07-13, with tracking issues 53667 and 53668.
- [rust-lang/rust issue 53667](https://github.com/rust-lang/rust/issues/53667) and [pull request 132833](https://github.com/rust-lang/rust/pull/132833): the tracking issue (opened 2018-08-24, closed 2025-04-22) and the stabilization PR (opened 2024-11-10, merged 2025-04-22), read through the GitHub interface.
- [Rust 1.88.0 announcement](https://blog.rust-lang.org/2025/06/26/Rust-1.88.0/) and [RELEASES.md](https://github.com/rust-lang/rust/blob/master/RELEASES.md): the let chains description, the 2024-edition restriction, and the release dates of 1.86 to 1.89 and 1.100.
- [rust-lang/rust issue 154391](https://github.com/rust-lang/rust/issues/154391): the open tracking issue for homogeneous `try_blocks`, created 2026-03-25.

The scenario is a hypothetical written for this section; the let chains history is taken from the project's public records. The compiler outputs come from the stable 1.100.1, beta 1.101.0-beta.5 and nightly 1.102.0-nightly installed for section 1.6, run on 2026-12-11. The fork timing is described from the Rust Forge process and is approximate to within a few days, and the future release dates in 1.7.4 are arithmetic from the six-week rhythm, not announcements. The state of the `try_blocks` tracking issue is as it was on the verification date.

Verified on: 2026-12-11
