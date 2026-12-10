# Rust: The Complete Learning Roadmap

# Table of Contents (Basic to Advanced)

---

Rust has a reputation for being hard, and the reputation is half earned. The syntax is not the hard part. The hard part is learning to think in terms of ownership, and nearly everything else in the language leans on that one idea. This roadmap is ordered so that each chapter earns the next one: you meet a problem, you meet the feature that solves it, and only then do you meet the feature built on top of that.

Nothing was cut for being "too advanced" or "too easy." Chapter contents follow the official books' own tables of contents (each chapter carries an **Anchor** line naming the source so you can cross-check), and everything that changed in the language up to the current stable release is folded into the chapter where it belongs.

## Snapshot (verified 2026-12-10)

| Item | Value |
|---|---|
| Latest stable release | Rust 1.100.1 (2026-11-27); 1.100.0 shipped 2026-11-12 |
| Current edition | Rust 2024 (stabilized in 1.85.0, 2025-02-20) |
| Editions that exist | 2015, 2018, 2021, 2024 |
| Release rhythm | A new minor version roughly every six weeks, with occasional `.1` patch releases |
| First stable release | Rust 1.0, 2015-05-15 |

## The Learning Path

```text
0 Orient -> 1 Basics -> 2 Data -> 3 Abstraction -> 4 Quality
                                                      |
   +--------------------------------------------------+
   v
5 Memory -> 6 Threads -> 7 Async -> 8 Dyn/Design -> 9 Advanced
                                                      |
   +--------------------------------------------------+
   v
10 Nomicon -> 11 Cargo/Ecosystem -> 12 Compiler/Editions
                                          |
   +--------------------------------------+
   v
13 Performance -> 14 Domains -> 15 Capstones -> 16 Q-Banks
```

---

## PART 0: Orientation and Tooling

*Level: Foundation. Goal: a working toolchain, a first program, and the habit of reading compiler messages.*

### Chapter 1: What Rust Is, and Why It Exists

*Anchor: The Rust Programming Language, Foreword and Introduction; Edition Guide, "What are editions?"*

- The three goals: safety, speed, concurrency
- No garbage collector, and what that buys and costs
- Zero-cost abstractions: high-level code, low-level control
- Who Rust is for, and who this roadmap is for
- Stability without stagnation: the promise made at Rust 1.0
- Release channels: stable, beta, nightly
- The release train: how a feature travels from nightly to stable
- Editions: opt-in changes that would otherwise break old code
- How crates from different editions interoperate
- The Rust Project: teams, RFCs, annual project goals, code of conduct
- A map of the official documentation (Book, Reference, standard library docs, Cargo Book, rustc Book, rustdoc Book, Edition Guide, Rustonomicon, Async Book, Embedded Book, Rust by Example, Performance Book, API Guidelines) and what question each one answers

### Chapter 2: Prerequisites: The Computer Under Your Code

*Anchor: language-agnostic groundwork this roadmap adds, because ownership makes no sense without it.*

- Memory: stack vs heap, addresses, pointers, alignment
- Value vs reference; copying vs sharing
- Text: bytes, ASCII, Unicode, UTF-8
- Processes, threads, blocking vs non-blocking I/O
- Compiling vs interpreting; ahead-of-time compilation; linking (static vs dynamic)
- Target platforms and target triples
- The terminal: paths, environment variables, exit codes, stdin / stdout / stderr
- Version control basics with Git (Cargo fetches dependencies from Git hosts too)
- How to learn Rust: read errors slowly, type the code, let the compiler teach

### Chapter 3: Installing the Toolchain

*Anchor: The Rust Programming Language, 1.1 Installation; rustc Book, Platform Support and Targets; Cargo Book, 1.1 Installation.*

- `rustup`: the recommended installer and toolchain manager
- Installing on Linux, macOS, Windows; the linker / C toolchain requirement
- `rustup update stable`; switching channels with `rustup default beta` / `nightly`
- Updating, uninstalling, troubleshooting
- Components: `rustc`, `cargo`, `rustfmt`, `clippy`, `rust-analyzer`, `rust-src`, Miri
- Local documentation: `rustup doc`, `rustup doc --book`
- Targets and cross-compilation; built-in vs custom targets
- Platform tiers and the target tier policy
- Pinning a project's toolchain with `rust-toolchain.toml`
- Minimum supported Rust version (`rust-version` in `Cargo.toml`)
- Editors: VS Code with rust-analyzer, other rust-analyzer-capable editors; the Rust Playground

### Chapter 4: Hello, World! and Hello, Cargo!

*Anchor: The Rust Programming Language, 1.2 and 1.3; Cargo Book, 1.2 First Steps with Cargo.*

- Project directory, `main.rs`, `fn main`
- `println!` is a macro, not a function
- Compiling and running with `rustc`; what ahead-of-time compilation means for the output
- Formatting conventions and `rustfmt`
- Creating a project with `cargo new`; the `--edition` flag; `edition = "2024"` in `Cargo.toml`
- Anatomy of `Cargo.toml`: `[package]`, `[dependencies]`
- `cargo build`, `cargo run`, `cargo check`
- Debug vs release builds (`--release`) and where artifacts land (`target/`)
- `Cargo.lock`: what it records and why
- Cargo as convention: working on an existing project (`git clone`, `cargo build`)

### Chapter 5: Programming a Guessing Game

*Anchor: The Rust Programming Language, Chapter 2.*

- Setting up a new project
- Processing a guess: `let`, `mut`, `String::new`, `read_line`, references (`&mut`)
- Handling potential failure with `Result` (first look at `expect`)
- Printing values with placeholders
- Adding a dependency: the `rand` crate, semantic-version ranges, `cargo update`
- Generating a secret number
- Comparing with `Ordering` and `match`
- Shadowing and converting types with `parse`
- Looping, `break`, and handling invalid input
- The whole program, then what each concept will become in later chapters

### Chapter 6: Reading Documentation and the Compiler

*Anchor: standard library docs ("How to read this documentation"); rustdoc Book, 3 How to read rustdoc output; rustc Book, Lints; Rustlings; Rust by Example.*

- Tour of the standard library docs: primitive types, modules, macros, the prelude
- Reading a type page: methods, trait implementations, source links, in-doc settings and search
- `docs.rs` for third-party crates; `cargo doc --open` for your own
- Compiler diagnostics: errors vs warnings, error codes, suggested fixes
- Lint levels (allow, warn, deny, forbid) and lint groups
- The Playground for quick experiments
- Practice companions: Rustlings (small fix-the-code exercises, recommended in parallel with the Book), Rust by Example (runnable examples), and the Brown University interactive edition of the Book (quizzes, highlighting, visualizations)

---

## PART 1: Fundamentals

*Level: Foundation. Goal: the core vocabulary of the language, ending with ownership, Rust's defining idea.*

### Chapter 7: Variables, Mutability, Constants, and Shadowing

*Anchor: The Rust Programming Language, 3.1; Rust by Example, Variable Bindings; Reference, Constant items and Static items.*

- Immutable by default; `mut`
- Constants (`const`): naming, type annotation, compile-time values
- Statics (`static`) and why `static mut` is dangerous
- Shadowing vs mutation; shadowing to change type
- Declaring first, assigning later; freezing a binding
- Scope of a binding
- Naming conventions: `snake_case`, `SCREAMING_SNAKE_CASE`, `UpperCamelCase`

### Chapter 8: Scalar Data Types

*Anchor: The Rust Programming Language, 3.2; Reference, Boolean / Numeric / Textual / Never types; Rust by Example, Primitives.*

- Static typing and type inference; when annotations are required
- Integers: signed and unsigned, 8 to 128 bits, `isize` / `usize`
- Integer literals: decimal, hex, octal, binary, byte, type suffixes, underscores
- Integer overflow: panic in debug builds, wrapping in release; `wrapping_*`, `checked_*`, `overflowing_*`, `saturating_*`
- Floating point: `f32`, `f64`, IEEE 754 behavior, NaN, comparison pitfalls; the experimental `f16` / `f128`; algebraic float methods
- Numeric operations: arithmetic, remainder, integer division
- Booleans and logical operators
- `char`: a Unicode scalar value, not a byte
- The unit type `()` and the never type `!` (stable since Rust 1.100)

### Chapter 9: Compound Types and Type Conversion

*Anchor: The Rust Programming Language, 3.2 (compound types); Rust by Example, Types and Conversion; Reference, Tuple types / Array types.*

- Tuples: grouping, destructuring, index access, the unit tuple
- Arrays `[T; N]`: fixed length, indexing, bounds-check panics
- Initializing arrays with repeated values
- Casting with `as`: truncation, sign changes, float-to-int saturation
- `From` / `Into` and `TryFrom` / `TryInto`
- Converting to and from strings: `to_string`, `parse`
- Type aliases (`type`)
- Type inference in practice and literal types

### Chapter 10: Functions, Comments, and Expressions

*Anchor: The Rust Programming Language, 3.3 and 3.4; Reference, Statements and expressions; Rust by Example, Expressions.*

- Defining functions; parameters and required type annotations
- Statements vs expressions; the block as an expression; the trailing expression without a semicolon
- Return values; early `return`
- Functions that never return (`-> !`)
- Nested functions; `const fn` (first look)
- Function pointers (first look)
- Comments: line, block, doc comments (`///`, `//!`) as a preview of Chapter 30

### Chapter 11: Control Flow

*Anchor: The Rust Programming Language, 3.5; Reference, Loop expressions, If expressions, Range expressions.*

- `if`, `else if`, `else`; `if` as an expression
- Conditions must be `bool`
- `loop`, returning a value from `break`
- Loop labels for nested loops
- `while` loops
- `for` loops over collections and ranges; `rev()`; inclusive ranges
- `continue`, `break`
- The newer `Range*` types in `core::range` (stable since 1.96) and how they differ from the legacy range types

### Chapter 12: Understanding Ownership

*Anchor: The Rust Programming Language, 4.1; Rust by Example, Scoping rules (RAII, Ownership and moves).*

- The stack and the heap, revisited through Rust's eyes
- The three ownership rules
- Variable scope and automatic cleanup
- The `String` type vs string literals
- Memory and allocation: when a value is dropped
- Move semantics: why assignment invalidates the old binding
- `clone`: explicit deep copies
- Stack-only data and the `Copy` trait
- Ownership and functions: passing and returning ownership
- Partial moves out of structs and tuples (first look)
- RAII: resources freed when their owner goes out of scope

### Chapter 13: References and Borrowing

*Anchor: The Rust Programming Language, 4.2; Rust by Example, Scoping rules (Borrowing, The ref pattern).*

- Why pass references instead of ownership
- Shared references `&T` and mutable references `&mut T`
- The core rule: many readers or one writer, never both
- Data races prevented at compile time
- Scope of a reference; how the borrow checker ends a borrow early
- Dangling references and why Rust rejects them
- Reborrowing
- Mutable aliasing errors and how to restructure code to fix them

### Chapter 14: The Slice Type

*Anchor: The Rust Programming Language, 4.3; Reference, Slice types; standard library docs for the `slice` and `str` primitives.*

- Why indices into a collection go stale, and what slices fix
- String slices `&str`; range syntax; UTF-8 character-boundary panics
- String literals are slices
- `&str` as a function parameter vs `&String`
- Other slices: `&[T]` and `&mut [T]`
- Slice methods worth knowing early: `windows`, `chunks`, `split_at`, `get`, `first`, `last`
- Newer slice APIs: `array_windows` (1.94), `as_chunks` (1.88), `get_disjoint_mut` (1.86), `trim_prefix` / `trim_suffix` (1.100)
- Dynamically sized types: why a slice is always behind a pointer

---

## PART 2: Structuring Data and Code

*Level: Foundation to Intermediate. Goal: model real problems with structs, enums, patterns, modules, and collections.*

### Chapter 15: Structs

*Anchor: The Rust Programming Language, Chapter 5 (5.1 Defining and Instantiating Structs, 5.2 An Example Program Using Structs, 5.3 Methods); Reference, Structs and Struct expressions.*

- Defining and instantiating structs; field access
- Field init shorthand; struct update syntax (and how it moves fields)
- Tuple structs and unit-like structs
- Ownership of struct data; why fields usually own their data
- An example program: refactoring from loose variables, to tuples, to a struct
- Printing structs: `#[derive(Debug)]`, `{:?}`, `{:#?}`, the `dbg!` macro
- Methods: `impl` blocks, `&self`, `&mut self`, `self`
- Associated functions (constructors such as `new`)
- Multiple `impl` blocks
- The newtype idiom (a tuple struct wrapping one value)

### Chapter 16: Enums and `Option`

*Anchor: The Rust Programming Language, 6.1; Rust by Example, Custom Types (Enums: use, C-like, linked-list); Reference, Enumerations and Enumerated types.*

- Defining an enum; variants and the `::` path
- Variants that carry data (tuple-like, struct-like, unit)
- Methods on enums
- The `Option<T>` enum: how Rust replaces null
- Why `Option<T>` and `T` are different types
- The common `Option` toolbox: `unwrap`, `expect`, `map`, `and_then`, `or`, `or_else`, `ok_or`, `get_or_insert`, `get_or_insert_with`, `take`
- C-like enums, explicit discriminants, `use` for variant names
- Test case: a linked list built from enums
- Enum memory layout (first look) and why `Option<Box<T>>` is cheap
- Unions: what they are and why enums are almost always the better choice

### Chapter 17: `match` and Concise Control Flow

*Anchor: The Rust Programming Language, 6.2 and 6.3; Reference, Match expressions and If expressions.*

- The `match` control-flow construct; arms and patterns
- Patterns that bind to values
- Matching `Option<T>`
- Matches are exhaustive
- Catch-all patterns and the `_` placeholder
- `if let` as shorthand for one pattern; `if let ... else`
- `let ... else` for early exits
- Let chains: `&&`-chained `let` conditions in `if` and `while` (stable since 1.88, Rust 2024 only)
- `if let` guards inside `match` arms (stable since 1.95)
- `matches!`, and the `assert_matches!` / `debug_assert_matches!` macros (stable since 1.96)

### Chapter 18: Patterns and Matching in Depth

*Anchor: The Rust Programming Language, Chapter 19 (19.1 All the Places Patterns Can Be Used, 19.2 Refutability, 19.3 Pattern Syntax); Reference, Patterns.*

- All the places patterns appear: `match` arms, `if let`, `while let`, `for`, `let`, function parameters
- Refutable vs irrefutable patterns, and which places demand which
- Matching literals, named variables, multiple patterns with `|`
- Matching ranges with `..=`
- Destructuring structs, enums, tuples, and nested combinations
- Ignoring values: `_`, `_name`, `..`
- Match guards (`if` conditions on arms)
- `@` bindings
- Reference patterns, `ref` / `ref mut`, binding modes and match ergonomics
- Slice patterns, rest patterns, path patterns, constant patterns, grouped patterns
- Precedence between or-patterns and other patterns
- Rust 2024's match-ergonomics reservations (certain pattern combinations are now rejected to leave room for future improvements)

### Chapter 19: Packages, Crates, and Modules

*Anchor: The Rust Programming Language, Chapter 7 (7.1 to 7.5); Reference, Modules, Use declarations, Names (Namespaces, Scopes, Preludes, Paths, Name resolution, Visibility and privacy); Edition Guide, "Path and module system changes."*

- Packages vs crates; binary crates vs library crates; the crate root
- A package with several binaries
- Defining modules to control scope and privacy; the module tree
- Public vs private: `pub`, `pub(crate)`, `pub(super)`, `pub(in path)`
- Paths: absolute (`crate::`), relative, `super::`, `self::`
- Privacy of structs and enums (public enum variants vs private struct fields)
- Bringing paths into scope with `use`; idiomatic `use` paths; `as` renaming
- Re-exporting with `pub use`; nested paths; the glob operator
- External packages in `use`
- Separating modules into different files and directories
- Namespaces, scopes, and preludes (including what the 2024 prelude added)
- Extern crates and why the 2018 edition made them rarely necessary

### Chapter 20: Common Collections

*Anchor: The Rust Programming Language, Chapter 8 (8.1 Vectors, 8.2 Strings, 8.3 Hash Maps); standard library `std::collections`.*

- `Vec<T>`: creating, updating, reading (`[]` vs `get`), iterating, mutating while iterating
- Storing several types in a vector through an enum
- Dropping a vector drops its elements
- `HashMap<K, V>`: creating, accessing, ownership of keys and values, overwriting, the `entry` API
- Hashing: default hasher, `BuildHasher`, custom hashers
- Other standard collections: `HashSet`, `BTreeMap`, `BTreeSet`, `VecDeque`, `BinaryHeap`, `LinkedList`
- Choosing a collection by access pattern
- Capacity, reallocation, `with_capacity`, `shrink_to_fit`
- Recent collection APIs: `extract_if` (1.88), `Vec::pop_if` (1.86), `push_mut` / `insert_mut` (1.95), `retain_back` (1.99)

### Chapter 21: Strings, Text, and Formatting in Depth

*Anchor: The Rust Programming Language, 8.2; Rust by Example, Hello World (Formatted print: Debug, Display, Formatting) and Conversion; standard library `string`, `str`, `char`, `fmt`, `ffi`, `path`.*

- Why `String` is a wrapper around `Vec<u8>` holding valid UTF-8
- Creating and updating strings; `+` and `format!`
- Why indexing a string by integer is not allowed; bytes vs scalar values vs grapheme clusters
- Iterating over `chars()` and `bytes()`
- Lossy and strict conversion from bytes; UTF-16 conversions (`from_utf16le`, `from_utf16be`)
- `trim_prefix`, `trim_suffix`, `strip_circumfix`, `substr_range`
- Raw strings, byte strings, C-string literals (`c"..."`)
- Other string-like types: `OsString` / `OsStr`, `CString` / `CStr`, `Path` / `PathBuf`
- Formatting: `Display` vs `Debug`, width / precision / alignment, named and positional arguments
- Implementing `Display` for your type (testcase: a list)
- `fmt::from_fn` and buffered integer formatting (`format_into`, `NumBuffer`)
- `FromStr`, `ToString`, and parsing

---

## PART 3: Errors, Abstraction, and Functional Style

*Level: Intermediate. Goal: write reusable code with generics, traits, and lifetimes; handle failure the Rust way.*

### Chapter 22: Error Handling

*Anchor: The Rust Programming Language, Chapter 9 (9.1 to 9.3); Rust by Example, Error handling; Reference, Panic.*

- Two kinds of failure: recoverable and unrecoverable
- Unrecoverable errors with `panic!`: unwinding vs aborting, backtraces, the `panic` profile setting
- Recoverable errors with `Result<T, E>`
- Matching on different errors
- `unwrap` and `expect`
- Propagating errors; the `?` operator (and `?` on `Option`)
- `main` returning `Result`; the `Termination` trait
- Custom error types; implementing `std::error::Error`
- Converting errors with `From`; `Box<dyn Error>`
- Combinators: `map_err`, `and_then`, `ok_or`, `unwrap_or_else`
- To `panic!` or not to `panic!`: examples, prototypes, tests, invariants
- Creating custom types for validation
- `catch_unwind` and `AssertUnwindSafe`
- Ecosystem helpers: `thiserror` (library errors) and `anyhow` (application errors)

### Chapter 23: Generic Types

*Anchor: The Rust Programming Language, 10.1; Reference, Generic parameters; Rust by Example, Generics.*

- Removing duplication with a function parameterized over types
- Generic functions, structs, enums, and methods
- Performance: monomorphization, the cost of generics at compile time vs run time
- Const generics: parameters that are values (`[T; N]`)
- Trait bounds and `where` clauses (first look)
- Phantom type parameters and the testcase for unit clarification
- The newtype idiom for type safety
- Associated items and associated types (preview of Chapter 24)

### Chapter 24: Traits: Defining Shared Behavior

*Anchor: The Rust Programming Language, 10.2; Reference, Traits and Implementations; Rust by Example, Traits.*

- Defining a trait; implementing it for a type
- The orphan rule (coherence): where you may implement a trait
- Default implementations
- Traits as parameters: `impl Trait` syntax, trait bound syntax, multiple bounds, `where` clauses
- Returning types that implement a trait
- Conditionally implementing methods with bounds; blanket implementations
- Supertraits; disambiguating overlapping traits
- `dyn Trait` returns vs `impl Trait` returns
- Derivable traits and `#[derive]`
- Operator overloading with `std::ops`
- `async fn` and `-> impl Trait` in traits (stable since 1.75)
- Trait upcasting from a trait object to its supertrait object (stable since 1.86)
- The `AsyncFn`, `AsyncFnMut`, `AsyncFnOnce` traits (1.85)
- Marker traits and auto traits: `Copy`, `Send`, `Sync`, `Sized`

### Chapter 25: Lifetimes: Validating References

*Anchor: The Rust Programming Language, 10.3; Reference, Lifetime elision, Trait and lifetime bounds, Subtyping and variance; Rust by Example, Scoping rules (Lifetimes).*

- Lifetimes prevent dangling references
- The borrow checker comparing scopes
- Generic lifetime annotations in function signatures
- Thinking in lifetimes: what annotations do and do not do
- Lifetime annotations in struct definitions
- Lifetime elision: the three rules
- Lifetime annotations in method definitions
- The `'static` lifetime
- Generics, trait bounds, and lifetimes together
- Anonymous lifetime `'_`; higher-ranked bounds `for<'a>`
- Subtyping and variance (first pass)
- Precise capturing with `use<..>` and the Rust 2024 return-position `impl Trait` lifetime-capture rules
- Common borrow-checker error patterns and how to restructure around them

### Chapter 26: Closures

*Anchor: The Rust Programming Language, 13.1; Reference, Closure expressions and Closure types; Rust by Example, Functions (Closures, Higher order functions); Edition Guide, "Disjoint capture in closures."*

- Closure syntax and type inference
- Capturing the environment: by shared reference, by mutable reference, by move
- The `move` keyword
- Moving captured values out of closures; the `Fn`, `FnMut`, `FnOnce` traits
- Closures as parameters; closures as return values
- Closures stored in struct fields
- Disjoint field capture (Rust 2021)
- Function pointers vs closures
- Async closures: `async || {}` (1.85)

### Chapter 27: Iterators

*Anchor: The Rust Programming Language, 13.2 to 13.4; standard library `iter`; Rust by Example, Traits (Iterators).*

- Iterators are lazy
- The `Iterator` trait and the `next` method
- `iter`, `iter_mut`, `into_iter`
- Consuming adaptors (`sum`, `collect`, `fold`)
- Iterator adaptors (`map`, `filter`, `zip`, `enumerate`, `chain`, `take`, `skip`, `flat_map`, `peekable`, `step_by`)
- Using closures that capture their environment in iterator chains
- Implementing your own iterator
- `IntoIterator` for arrays (Rust 2021) and for `Box<[T]>` (Rust 2024)
- `FromIterator` and `Extend`
- `Peekable::next_if_map`, `FusedIterator`
- Comparing performance: loops vs iterators (the compiler flattens both to similar code)
- Improving the I/O project from Chapter 33 with iterators

### Chapter 28: The Standard Library's Core Traits

*Anchor: The Rust Programming Language, Appendix C: Derivable Traits; API Guidelines, Interoperability (C-COMMON-TRAITS, C-CONV-TRAITS); standard library `cmp`, `convert`, `ops`, `hash`, `borrow`, `default`, `clone`.*

- `Debug` and `Display`
- `PartialEq`, `Eq`; `PartialOrd`, `Ord` and `Ordering`
- `Clone` and `Copy`
- `Hash` and the contract with `Eq`
- `Default`
- `From` / `Into`, `TryFrom` / `TryInto`, `AsRef` / `AsMut`
- `Borrow` / `BorrowMut` and `ToOwned`; `Cow`
- `Deref` / `DerefMut`; `Drop`
- `Fn*` traits
- `std::ops` operator traits (`Add`, `Index`, `Neg`, `RangeBounds`, ...)
- `Error`, `FromStr`, `ToString`
- Which traits should a public type implement eagerly (API Guidelines)

---

## PART 4: Testing, Documentation, and Code Quality

*Level: Intermediate. Goal: prove your code works, document it, and keep it clean, then use all of it in a first real project.*

### Chapter 29: Writing Automated Tests

*Anchor: The Rust Programming Language, Chapter 11 (11.1 How to Write Tests, 11.2 Controlling How Tests Are Run, 11.3 Test Organization); Reference, Attributes: Testing; Rust by Example, Testing; Cargo Book, Cargo Guide: Tests and Continuous Integration.*

- The anatomy of a test function: `#[test]`, `cargo test`
- Checking results with `assert!`, `assert_eq!`, `assert_ne!`; custom failure messages
- Checking for panics with `#[should_panic]`
- Using `Result<T, E>` in tests
- Controlling test execution: threads, output capture, running a subset, `#[ignore]`
- Unit tests and `#[cfg(test)]`; testing private functions
- Integration tests in `tests/`; submodules; integration tests for binary crates
- Documentation tests (preview of Chapter 30)
- Dev-dependencies
- Running tests in continuous integration
- `assert_matches!` for pattern assertions

### Chapter 30: Documenting with rustdoc

*Anchor: rustdoc Book (How to write documentation: What to include and exclude, The `#[doc]` attribute, Re-exports, Linking to items by name, Documentation tests; Rustdoc-specific lints; Scraped examples; Advanced features); The Rust Programming Language, 14.2 (Making Useful Documentation Comments).*

- Doc comments: `///` for items, `//!` for the enclosing module or crate
- Markdown inside doc comments; common sections (Examples, Panics, Errors, Safety)
- Documentation tests: code in docs is compiled and run
- Hidden lines, `no_run`, `should_panic`, `ignore`, and `compile_fail` examples
- The `#[doc]` attribute; `#[doc(hidden)]`; `#[doc(inline)]` for re-exports
- Intra-doc links (linking to items by name)
- What to include in crate-level docs
- `cargo doc` and `cargo doc --open`
- Rustdoc-specific lints
- Scraped examples
- Combined doctests (a Rust 2024 change that compiles doctests into one executable for speed)
- Documentation conventions from RFC 1574

### Chapter 31: Code Quality Tooling

*Anchor: The Rust Programming Language, Appendix D: Useful Development Tools; rustc Book, Lints; Cargo Book, Lints and `cargo fix`; Edition Guide, Rustfmt.*

- `rustfmt` and `cargo fmt`; configuration; style editions (formatting rules versioned separately from the language edition)
- Clippy and `cargo clippy`; lint groups
- Compiler lint flags (`-W`, `-A`, `-D`, `-F`, `--cap-lints`) and the `#![warn]` / `#![deny]` family of attributes
- The `[lints]` table in `Cargo.toml`, including Cargo's own lints (for example, unused dependencies, new in 1.100)
- Denying warnings in CI with `CARGO_BUILD_WARNINGS=deny` (1.97)
- `cargo fix` for automated fixes and edition migration
- rust-analyzer features
- Miri (`cargo miri`) for catching undefined behavior in tests
- Future-incompatibility reports
- Code coverage with `-C instrument-coverage`

### Chapter 32: API Design Guidelines

*Anchor: Rust API Guidelines Checklist.*

- Naming: casing conventions (RFC 430), conversion method prefixes `as_` / `to_` / `into_`, getters without `get_`, iterator naming, feature naming
- Interoperability: common traits, conversion traits, `Send` / `Sync`, good error types, `Serialize` support, readers / writers by value
- Macros: input syntax that evokes the output, composing with attributes, working anywhere items are allowed, visibility specifiers, flexible type fragments
- Documentation: crate-level docs, examples for every item, error / panic / safety sections, hyperlinks
- Predictability: smart pointers add no inherent methods, conversions on the most specific type, constructors as static methods
- Flexibility: caller controls where data lives, generics minimize assumptions, traits that can be trait objects
- Type safety: newtypes, custom types over `bool` / `Option` arguments, bitflags, builders
- Dependability: validate arguments, destructors that never fail
- Debuggability: `Debug` on every public type, never-empty `Debug` output
- Future proofing: sealed traits, private struct fields, newtypes that hide implementation details
- Necessities: stable public dependencies, permissive licenses

### Chapter 33: Project: A Command-Line Program

*Anchor: The Rust Programming Language, Chapter 12 (12.1 to 12.6) and 13.3.*

- Accepting command-line arguments
- Reading a file
- Refactoring for modularity and error handling: separation of concerns in binary projects
- Extracting a configuration struct and a `run` function; moving code into `lib.rs`
- Developing library functionality with test-driven development
- Working with environment variables
- Writing errors to standard error with `eprintln!`
- Returning to the project with iterators and closures (Chapter 27)

---

## PART 5: Memory, Smart Pointers, and Ownership Patterns

*Level: Intermediate to Advanced. Goal: understand where values live, who frees them, and how to share ownership safely.*

### Chapter 34: `Box<T>` and the Heap

*Anchor: The Rust Programming Language, 15.1; Reference, Dynamically sized types; standard library `boxed`.*

- Using `Box<T>` to store data on the heap
- Recursive types and the cons list; why a recursive type needs a pointer
- `Box<dyn Trait>` for trait objects
- Dynamically sized types and the `Sized` bound
- `Box::leak`, `into_raw`, `into_non_null`: what is safe, and the 1.99 guidance against reconstructing a leaked box
- Newer `Box` methods: `Box::take`, `Box::map` (1.100)

### Chapter 35: `Deref` and `Drop`

*Anchor: The Rust Programming Language, 15.2 and 15.3; Reference, Destructors; Rust by Example, Traits (Drop).*

- Following a pointer to its value; the `Deref` trait
- Treating smart pointers like references
- Implicit deref coercions and how they interact with mutability
- Running code on cleanup with `Drop`
- Dropping a value early with `std::mem::drop`
- Drop order: variables, struct fields, temporaries
- Temporary scope changes in Rust 2024: tail expressions and `if let`
- `DropGuard`: running a closure on every exit path, and `dismiss` for rollback-style APIs (1.100)
- `ManuallyDrop` and the 1.98 documentation guarantee around `Box`

### Chapter 36: `Rc<T>`, `Arc<T>`, and Reference Cycles

*Anchor: The Rust Programming Language, 15.4 and 15.6; Rustonomicon, Leaking.*

- Multiple ownership with `Rc<T>`
- `Rc::clone` vs deep clone; strong counts
- `Arc<T>`: atomic reference counting for threads
- Why `Rc<T>` is `!Send`
- Reference cycles and how they leak memory; leaking is safe
- `Weak<T>`: weak counts, `upgrade`, parent / child trees
- `Rc::map` / `Arc::map` (1.100)
- Ergonomic reference counting under active design (the "Share" trait prototype in the 2026 Higher-level Rust roadmap)

### Chapter 37: Interior Mutability

*Anchor: The Rust Programming Language, 15.5; Reference, Interior mutability; standard library `cell`.*

- Mutating through a shared reference: why it exists and where it is sound
- `RefCell<T>`: borrow rules enforced at run time; `borrow` / `borrow_mut`; the panic on violation
- Combining `Rc<RefCell<T>>`
- A mock-object testing example
- `Cell<T>` (`get`, `set`, `replace`, `update`)
- `OnceCell`, `LazyCell`
- `UnsafeCell`: the primitive underneath all interior mutability
- Thread-safe counterparts: `Mutex`, `RwLock`, atomics, `OnceLock`, `LazyLock` (Chapter 43)

### Chapter 38: Memory Layout and Allocation

*Anchor: Reference, Type layout, Memory model, Memory allocation and lifetime; Rustonomicon, Data Layout; standard library `alloc`, `mem`, `ptr`.*

- Size and alignment; padding
- Layout of primitives, pointers, references, arrays, slices, `str`, tuples, trait objects, closures
- Representations: `repr(Rust)`, `repr(C)`, `repr(transparent)`, `repr(packed)`, `repr(align)`
- Zero-sized types and `conjure_zst`
- Niche optimizations
- `mem::swap`, `mem::replace`, `mem::take`, `mem::size_of`, `mem::align_of`; `size_of_val_raw` and `Layout::for_value_raw` (1.99)
- The global allocator and `GlobalAlloc`; allocators using thread-local storage (1.93)
- The `Allocator` trait (stable in 1.100) with `Vec::new_in`, `Box::new_in`
- Memory allocation and lifetime of variables; stack frames; statics

### Chapter 39: Ownership Idioms

*Anchor: Rust by Example, Scoping rules and Generics (New Type Idiom); Embedded Rust Book, Static Guarantees (Typestate Programming); API Guidelines, Type safety.*

- Newtype for domain types and for implementing external traits
- Builder pattern for complex construction
- Typestate: encoding a state machine in the type system so illegal transitions do not compile
- `Option::take`, `mem::take`, `mem::replace` to move out of `&mut`
- `Cow<'a, B>`: borrow when you can, clone when you must
- Taking `&str` / `&[T]` / `impl AsRef` in parameters; returning owned values
- Avoiding needless `clone`
- RAII guards (lock guards, scope guards)
- Sealed traits and private fields to keep APIs evolvable

---

## PART 6: Concurrency

*Level: Intermediate to Advanced. Goal: write parallel and concurrent programs where the compiler rejects data races.*

### Chapter 40: Concurrency Foundations

*Anchor: The Rust Programming Language, Chapter 16 introduction; Rustonomicon, Concurrency introduction.*

- Concurrency vs parallelism
- CPU-bound vs I/O-bound work
- Race conditions vs data races vs deadlocks
- "Fearless concurrency": how ownership and borrowing become the concurrency rules
- The menu of models: OS threads, message passing, shared state, async tasks, data parallelism

### Chapter 41: Threads

*Anchor: The Rust Programming Language, 16.1; standard library `thread`.*

- Creating threads with `thread::spawn`
- Waiting with `JoinHandle::join`
- `move` closures with threads
- Scoped threads that borrow from the parent stack
- Thread builders, names, stack sizes
- Thread-local storage with `thread_local!`
- Panics inside threads
- `Send` bounds on spawned closures

### Chapter 42: Message Passing

*Anchor: The Rust Programming Language, 16.2; standard library `sync::mpsc` and `sync::mpmc`.*

- Channels: transmitter and receiver
- Sending values and transferring ownership
- Sending multiple values; iterating over a receiver
- Multiple producers by cloning the transmitter
- Bounded (`sync_channel`) vs unbounded channels; backpressure
- `try_recv` and `recv_timeout`
- Multi-producer multi-consumer channels (`mpmc`)

### Chapter 43: Shared-State Concurrency

*Anchor: The Rust Programming Language, 16.3; Rustonomicon, Poisoning; standard library `sync`.*

- `Mutex<T>`: the API and the guard
- `Arc<Mutex<T>>` to share across threads
- Mutex poisoning
- `RwLock<T>`
- `Condvar` for waiting on conditions
- `Barrier`, `Once`, `OnceLock`, `LazyLock` (including `get`, `get_mut`, `force_mut` from 1.94)
- Deadlock: causes and prevention (lock ordering, narrowing lock scope)
- Similarities between `RefCell` / `Rc` and `Mutex` / `Arc`

### Chapter 44: `Send` and `Sync`

*Anchor: The Rust Programming Language, 16.4; Rustonomicon, Send and Sync.*

- Transferring ownership between threads with `Send`
- Shared access from multiple threads with `Sync`
- Auto traits: how types become `Send` / `Sync` automatically
- Why `Rc<T>` and raw pointers are not
- Implementing `Send` / `Sync` manually (unsafe) and the proof obligation
- Compiler errors involving `Send` and how to read them

### Chapter 45: Atomics and Memory Ordering

*Anchor: Rustonomicon, Atomics; Reference, Memory model; standard library `sync::atomic`.*

- Atomic types: `AtomicBool`, `AtomicUsize`, `AtomicPtr`, and the generic `Atomic<T>`
- Operations: load, store, swap, compare-exchange, fetch-and-modify; `update` / `try_update` (1.95)
- Compiler reordering and hardware reordering
- Memory orderings: `Relaxed`, `Acquire`, `Release`, `AcqRel`, `SeqCst`
- Happens-before relationships
- Fences
- Lock-free structures and the ABA problem
- Spin loops and `hint::spin_loop`

### Chapter 46: Data Parallelism and Concurrent Libraries

*Anchor: Rust Performance Book, Parallelism; ecosystem crates `rayon` and `crossbeam`.*

- Parallel iterators with `rayon`: `par_iter`, `par_bridge`
- Work stealing at a high level
- Choosing a thread count; thread pools
- `crossbeam` channels, queues, scoped threads
- When parallelism hurts: contention, false sharing, small work items
- Choosing between threads, rayon, and async for a workload

---

## PART 7: Asynchronous Rust

*Level: Intermediate to Advanced. Goal: write, debug, and understand async code, from the `async` keyword down to the executor.*

### Chapter 47: Why Async? Concurrency Models Compared

*Anchor: The Rust Programming Language, Chapter 17 introduction; Async Book, Chapter 2 Introduction and Chapter 3 Concurrent programming.*

- Threads vs async tasks: memory cost, scheduling, blocking
- Cooperative scheduling at `.await` points
- Rust has no built-in runtime: the language provides `async` / `await` and the `Future` trait; a runtime crate provides the executor
- Futures are lazy: nothing happens until polled
- The state of the async ecosystem
- When async is the wrong tool

### Chapter 48: Futures and the Async Syntax

*Anchor: The Rust Programming Language, 17.1, 17.2, 17.3; Async Book, Chapter 4 Async and await, Chapter 5 More async/await topics, Chapter 6 IO and issues with blocking.*

- Futures and `Poll`
- `async fn`, `async` blocks, `.await`
- Defining our first async program; choosing a runtime
- Racing two futures; running futures concurrently
- Counting up on two tasks; message passing between async tasks
- Yielding control to the runtime
- Building async abstractions
- Working with any number of futures: `join!`, `join_all`, `select!`, `try_join!`
- Blocking in async code and how it starves other tasks
- Rust 2024 prelude additions: `Future` and `IntoFuture`

### Chapter 49: Streams

*Anchor: The Rust Programming Language, 17.4; Async Book, Chapter 14 Async iterators (streams); Tokio Tutorial, Streams.*

- Streams: futures in sequence; the async cousin of `Iterator`
- Consuming a stream with `while let Some(...)`
- Stream combinators; creating streams from iterators
- Merging streams
- Streams and concurrency: processing items concurrently
- The standard library's experimental `async_iter` module and where it stands

### Chapter 50: The Traits Behind Async

*Anchor: The Rust Programming Language, 17.5; Reference, Await expressions.*

- The `Future` trait in detail: `Output`, `poll`, `Context`
- `Poll::Ready` and `Poll::Pending`
- Pinning and `Pin<P>`; the `Unpin` trait (preview of Chapter 52)
- The `Stream` trait and `StreamExt`
- `IntoFuture`
- What the compiler turns an `async fn` into: a state machine implementing `Future`

### Chapter 51: Futures, Tasks, and Threads

*Anchor: The Rust Programming Language, 17.6; Async Book, Chapters 7 to 13 (Composing futures concurrently; Channels, locking, and synchronization; Tools for async programming; Destruction and clean-up; Futures; Runtimes; Timers and signal handling).*

- Tasks vs futures vs threads: how they nest
- Spawning tasks; join handles; detaching
- `join!`, `select!`, and spawning compared
- Channels, mutexes, and semaphores designed for async
- Destruction and clean-up in async code
- Timers, timeouts, intervals, signal handling
- Using threads and async together: `spawn_blocking`, bridging sync and async

### Chapter 52: Pinning in Depth

*Anchor: Async Book, Pinning (Chapter 23 in the reference part; older Chapter 31); Rustonomicon, PhantomData and Drop Check for self-referential types.*

- Why moving a self-referential value breaks it
- `Pin<P>`: guaranteeing a value will not move until dropped
- `Unpin`: types that opt out
- Pinning on the stack (`pin!`) and in a `Box`
- Pin projection and structural pinning
- Writing futures by hand without panicking over `Pin`
- Pin ergonomics: the experimental work to make pinning easier to use (an active 2025–2026 project goal)

### Chapter 53: Executors, Wakers, and Building a Runtime

*Anchor: Async Book, "Under the Hood: Executing Futures and Tasks" (The Future Trait, Task Wakeups with Waker, Applied: Build an Executor, Executors and System IO) and reference-part chapters on Implementing futures and streams, Alternate runtimes, Implementing your own runtime, Async IO.*

- The `Future` trait from first principles
- `Waker`: how a task is rescheduled; `Waker::wake`
- A minimal executor: a task queue and a poll loop
- Executors and system I/O: reactors, epoll-style readiness
- Event queues, callbacks, green threads: where async comes from
- Readiness-based vs completion-based I/O; `io_uring`
- Implementing futures and streams by hand
- Alternate runtimes and why you would pick one: Tokio, smol, others

### Chapter 54: Tokio in Practice

*Anchor: Tokio Tutorial (Overview, Setup, Hello Tokio, Spawning, Shared state, Channels, I/O, Framing, Async in depth, Select, Streams); Tokio Topics (Bridging with sync code, Graceful Shutdown, Getting started with Tracing, Next steps with Tracing, Unit Testing).*

- The Tokio runtime: multi-thread vs current-thread; worker-thread configuration
- `#[tokio::main]`, `#[tokio::test]`
- Spawning: tasks, `'static` bounds, `Send` bounds, `spawn_local` for `!Send` futures
- Shared state with `Arc<Mutex<_>>`; when to use Tokio's own mutex
- Channels: `mpsc`, `oneshot`, `broadcast`, `watch`
- Asynchronous I/O: `AsyncRead` / `AsyncWrite`, TCP, files, splitting streams, timeouts
- Framing: codecs, length-delimited protocols
- `select!`: biased selection, cancellation behavior
- Graceful shutdown
- Tracing and structured logging for async programs
- Unit-testing async code
- Long-term-support releases of Tokio and choosing a version

### Chapter 55: Advanced Async

*Anchor: Async Book, reference part (Cancellation and cancellation safety; Starvation; async in sync, sync in async; Design patterns; Async and FFI; Comparing async in Rust to other languages; The implementation of async/await in rustc; Structured concurrency) and old chapters (Workarounds to Know and Love).*

- Cancellation: dropping a future cancels it; cancellation safety of `select!` branches
- Starvation and fairness
- Async in sync code, sync in async code
- Async design patterns
- Structured concurrency: scoped task lifetimes, task groups
- Async and FFI
- Workarounds: `Send` approximation errors, recursion in `async fn`, boxing futures
- `async fn` in traits: limits, dynamic dispatch, helper crates (`trait_variant`, `dynosaur`)
- Async closures (1.85) and `AsyncFn*` bounds
- Generators and the reserved `gen` keyword; the direction of async iteration
- How rustc implements async / await (coroutine transformation)
- Comparison with async in other languages

### Chapter 56: Project: An Asynchronous HTTP Server

*Anchor: Async Book, old Chapter 35 Final Project: HTTP Server (Running Asynchronous Code, Handling Connections Concurrently, Testing the Server); Tokio Tutorial.*

- Running asynchronous code from `main`
- Handling connections concurrently
- Testing the server with mock streams
- Graceful shutdown and timeouts
- Extension: a chat server that broadcasts messages between clients

---

## PART 8: Trait Objects and Design in Rust

*Level: Intermediate to Advanced. Goal: choose between static and dynamic dispatch and express classic designs idiomatically.*

### Chapter 57: Object-Oriented Features of Rust

*Anchor: The Rust Programming Language, Chapter 18 (18.1 Characteristics of Object-Oriented Languages, 18.2 Using Trait Objects to Abstract over Shared Behavior, 18.3 Implementing an Object-Oriented Design Pattern); Reference, Trait object types and Impl trait type.*

- Objects, encapsulation, inheritance, polymorphism: what Rust has and what it deliberately leaves out
- Why Rust has no struct inheritance; code reuse through traits and default methods
- Trait objects: `dyn Trait`, `Box<dyn Trait>`, `&dyn Trait`
- Static dispatch (monomorphization) vs dynamic dispatch (vtables)
- Trait object layout
- Dyn compatibility (object safety): which traits can be made into trait objects
- Trait upcasting; downcasting with `Any`
- The state pattern implemented with trait objects
- The state pattern encoded in the type system (typestate), and the trade-offs
- `impl Trait` in argument and return position

### Chapter 58: Design Patterns and Idioms

*Anchor: Rust API Guidelines; Embedded Rust Book, Design Patterns (HALs); Rust by Example, Traits.*

- Creational: builder, factory functions, `Default`, `new` vs `with_*`
- Structural: newtype, adapter via traits, decorator via generics, facade via modules
- Behavioral: strategy via traits or closures, observer via channels or callbacks, command as enums, visitor, iterator, state machines
- Dependency injection through generics and trait objects
- Error-handling patterns
- Anti-patterns: `Rc<RefCell<_>>` everywhere, stringly typed APIs, premature `dyn`, fighting the borrow checker with `clone`
- Choosing between enums and trait objects for closed vs open sets of variants

---

## PART 9: Advanced Language Features

*Level: Advanced. Goal: master the corners of the language: unsafe, macros, the full type system, compile-time evaluation, and the boundary with other languages.*

### Chapter 59: Unsafe Rust

*Anchor: The Rust Programming Language, 20.1; Reference, Unsafety (The `unsafe` keyword, Behavior considered undefined, Behavior not considered unsafe); Edition Guide, Rust 2024 Language.*

- Unsafe superpowers: dereference raw pointers, call unsafe functions or methods, access or modify a mutable static variable, implement an unsafe trait, access fields of unions
- Raw pointers: `*const T`, `*mut T`; creating, dereferencing, pointer arithmetic
- Unsafe functions and methods; unsafe blocks; creating a safe abstraction over unsafe code
- Using `extern` functions to call external code; exposing Rust functions to other languages
- Accessing or modifying a mutable static variable
- Implementing an unsafe trait
- Accessing union fields
- Using Miri to check unsafe code
- Rust 2024 changes: `unsafe extern` blocks, unsafe attributes, `unsafe_op_in_unsafe_fn` warning, references to `static mut` denied, `std::env::set_var` / `remove_var` now unsafe
- Behavior considered undefined (the Reference's list) and behavior not considered unsafe

### Chapter 60: Advanced Traits

*Anchor: The Rust Programming Language, 20.2; Rust by Example, Generics (Associated items); Reference, Associated items.*

- Associated types vs generic type parameters
- Default generic type parameters and operator overloading
- Fully qualified syntax for disambiguation: calling methods with the same name
- Supertraits
- The newtype pattern to implement external traits on external types
- Generic associated types
- Trait aliases and blanket implementations (patterns and limits)
- Language features still maturing around traits: type-alias impl trait, return type notation, const traits (see Chapter 95)

### Chapter 61: Advanced Types

*Anchor: The Rust Programming Language, 20.3; Reference, Never type, Dynamically sized types, Type coercions.*

- Newtypes for type safety and abstraction
- Type synonyms vs newtypes
- The never type `!`: diverging functions, `match` arms, `Result<T, !>`, `Infallible` as an alias to `!`
- The never-type fallback change across editions (2015, 2018, 2021 changed in 1.100; 2024 earlier)
- Dynamically sized types and the `Sized` trait; `?Sized`
- Type coercions: deref coercion, unsized coercion, function-item to function-pointer
- The inferred type `_`

### Chapter 62: Advanced Functions and Closures

*Anchor: The Rust Programming Language, 20.4; Reference, Function pointer types, Function item types, Constant evaluation; release notes 1.88, 1.95, 1.99.*

- Function pointers `fn(T) -> U` vs `Fn` traits
- Passing functions where closures are expected; tuple-struct and enum-variant constructors as functions
- Returning closures: `impl Fn`, `Box<dyn Fn>`
- `const fn`
- C-variadic functions defined in Rust: `unsafe extern "C" fn f(args: ...)` with `VaList` (1.99)
- Naked functions with `#[unsafe(naked)]` and `naked_asm!` (1.88)
- Inline hints and `cold_path` (1.95)

### Chapter 63: Declarative Macros

*Anchor: The Rust Programming Language, 20.5; Reference, Macros By Example, Macro Follow-Set Ambiguity; Rust by Example, `macro_rules!`; Edition Guide, Rust 2024 (Macro fragment specifiers).*

- Difference between macros and functions
- Declarative macros with `macro_rules!`
- Syntax: designators (fragment specifiers), repetition, overloading
- Hygiene
- DRY with macros; macros that build DSLs
- Follow-set rules (why some fragment specifiers must be followed by certain tokens)
- Rust 2024: macro fragment specifier changes (`expr`, missing specifiers now an error)
- Debugging macros
- Standard macros worth studying: `vec!`, `println!`, `assert!`, `matches!`, `cfg_select!` (1.95), `thread_local!`

### Chapter 64: Procedural Macros

*Anchor: The Rust Programming Language, 20.5 (procedural macros); Reference, Procedural macros; standard library `proc_macro`.*

- Three kinds: custom `derive`, attribute-like, function-like
- Writing a custom derive macro
- Token streams, spans, and `proc_macro` APIs (Span `line`, `column`, `file` from 1.88)
- Parsing with `syn` and generating code with `quote`
- Compile-time cost of procedural macros
- Testing procedural macros; reporting good errors
- When a macro is the wrong tool

### Chapter 65: Attributes and Conditional Compilation

*Anchor: Reference, Attributes (Testing, Derive, Diagnostics, Code generation, Limits, Type system, Debugger), Conditional compilation; rustc Book, Checking Conditional Configurations; Rust by Example, Attributes.*

- Attribute syntax; inner vs outer; built-in vs tool attributes
- Testing attributes
- `derive`
- Diagnostics attributes: `deprecated`, `must_use`, lint attributes, `#[diagnostic::do_not_recommend]`
- Code generation attributes: `inline`, `cold`, `target_feature`, `track_caller`, `instruction_set` (and its ARM specifics)
- Limits: `recursion_limit`, `type_length_limit`
- Type system attributes: `non_exhaustive`
- Debugger attributes: `debugger_visualizer`
- `dead_code`, crate-level attributes
- Conditional compilation: `cfg`, `cfg_attr`, `cfg!`, boolean literals `cfg(true)` / `cfg(false)` (1.88), `cfg_select!` (1.95), `cfg` on individual `asm!` lines (1.93)
- Checking `cfg` names and values (`unexpected_cfgs`) and Cargo specifics
- Custom `cfg` flags

### Chapter 66: Items in Depth

*Anchor: Reference, Items (Modules, Extern crates, Use declarations, Functions, Type aliases, Structs, Enumerations, Unions, Constant items, Static items, Traits, Implementations, External blocks, Generic parameters, Associated items).*

- Every kind of item and where it may appear
- Functions: qualifiers (`const`, `async`, `unsafe`, `extern`), generic functions, attributes on parameters
- Unions and their rules
- Constant and static items; `static mut`
- Implementations: inherent vs trait, coherence and overlap
- External blocks and ABIs
- Generic parameters: lifetime, type, const; defaults; `where` clauses
- Associated items: consts, types, functions

### Chapter 67: The Type System in Depth

*Anchor: Reference, Type system (Types; Dynamically Sized Types; Type layout; Interior mutability; Subtyping and variance; Trait and lifetime bounds; Type coercions; Destructors; Lifetime elision), Special types and traits.*

- The full list: boolean, numeric, textual, never, tuple, array, slice, struct, enumerated, union, function item, closure, pointer, function pointer, trait object, `impl Trait`, type parameters, inferred type
- Parenthesized types and recursive types
- Subtyping and variance: covariant, contravariant, invariant
- Trait and lifetime bounds; higher-ranked bounds
- Coercion sites and coercion types
- Destructors and drop scopes
- Lifetime elision rules
- Special types and traits the compiler knows about

### Chapter 68: Constant Evaluation and Compile-Time Computation

*Anchor: Reference, Constant evaluation; Cargo Book, Build Scripts; release notes ("now stable in const contexts" lists).*

- Const contexts: `const` items, `static` initializers, array lengths, const generics
- `const fn`: what it can and cannot do today
- Const-stable APIs and how each release widens the set
- Const generics over integer types and the work on const traits (see Chapter 95)
- Compile-time work in build scripts
- Runtime lazy initialization: `LazyLock`, `OnceLock`

### Chapter 69: Inline Assembly, Linkage, ABI, and FFI

*Anchor: Reference, Inline assembly, Linkage, Application binary interface; Rustonomicon, FFI; Embedded Rust Book, Interoperability (A little C with your Rust, A little Rust with your C); release notes 1.71, 1.88, 1.93, 1.97, 1.99.*

- `asm!`, `global_asm!`, `naked_asm!`
- Crate types: `bin`, `lib`, `rlib`, `dylib`, `cdylib`, `staticlib`, `proc-macro`
- `#[link]` attributes, link kinds, `raw-dylib` on Windows
- ABI strings: `"Rust"`, `"C"`, `"C-unwind"`, others
- Calling C from Rust; calling Rust from C
- `#[unsafe(no_mangle)]`, `#[unsafe(export_name)]`, `#[unsafe(link_section)]`
- C strings: `CStr`, `CString`, `c"..."` literals
- C-variadic functions: calling them and defining them (1.99)
- Panics across FFI boundaries and `"C-unwind"`
- Symbol mangling: the v0 scheme became the default on stable in 1.97
- Interop with Python through PyO3
- Seeing linker output: the `linker_messages` lint (1.97)

### Chapter 70: The Rust Runtime and Process Lifecycle

*Anchor: Reference, The Rust runtime and Panic; Rustonomicon, Beneath std (`#[panic_handler]`).*

- What runs before and after `main`
- `std::process::exit`, `abort`, exit codes, `Termination`
- Panic strategies: unwind vs abort; panic hooks; `catch_unwind`
- Behavior before and after `main` and its limits
- What `no_std` removes

---

## PART 10: Unsafe Rust in Depth (The Rustonomicon)

*Level: Expert. Goal: know exactly what the compiler assumes, so that unsafe code you write upholds it.*

### Chapter 71: Meet Safe and Unsafe

*Anchor: Rustonomicon, Chapter 1 (How Safe and Unsafe Interact; What Unsafe Can Do; Working with Unsafe).*

- Safe Rust and Unsafe Rust as two languages sharing one syntax
- The contract: safe code cannot cause undefined behavior; unsafe code promises to keep that true
- How safe and unsafe interact: trust boundaries, unsafe traits as promises
- What unsafe can do (the five capabilities) and what it cannot
- Working with unsafe: module-level privacy as the boundary of soundness

### Chapter 72: Data Layout

*Anchor: Rustonomicon, Chapter 2 (repr(Rust); Exotically Sized Types; Other reprs).*

- `repr(Rust)`: what the compiler may reorder
- Exotically sized types: dynamically sized types, zero-sized types, empty types
- Other reprs: `C`, primitive integer reprs for enums, `transparent`, `packed`, `align`

### Chapter 73: Ownership (Nomicon)

*Anchor: Rustonomicon, Chapter 3 (References; Aliasing; Lifetimes; Limits of Lifetimes; Lifetime Elision; Unbounded Lifetimes; Higher-Rank Trait Bounds; Subtyping and Variance; Drop Check; PhantomData; Splitting Borrows).*

- The two rules of references
- Aliasing: what the compiler may assume about non-overlapping access
- Lifetimes as named regions of code; limits of the lifetime system
- Unbounded lifetimes from unsafe code
- Higher-rank trait bounds
- Subtyping and variance in depth
- The drop checker
- `PhantomData`: telling the compiler about ownership and variance you do not store
- Splitting borrows: borrowing disjoint fields and slices

### Chapter 74: Type Conversions

*Anchor: Rustonomicon, Chapter 4 (Coercions; The Dot Operator; Casts; Transmutes).*

- Coercions
- The dot operator: method lookup, auto-ref, auto-deref
- Casts: what `as` does for each combination of types
- Transmutes: reinterpreting bits, and why it is the last resort

### Chapter 75: Uninitialized Memory

*Anchor: Rustonomicon, Chapter 5 (Checked; Drop Flags; Unchecked); standard library `MaybeUninit`.*

- Checked initialization: compile-time tracking
- Drop flags: run-time tracking of what needs dropping
- Unchecked: `MaybeUninit<T>`, writing, `assume_init`
- Initializing arrays and slices incrementally; `write_copy_of_slice`, `write_clone_of_slice` (1.93)

### Chapter 76: Ownership-Based Resource Management

*Anchor: Rustonomicon, Chapter 6 (Constructors; Destructors; Leaking).*

- Constructors: creating values with no guaranteed constructor syntax
- Destructors: drop glue, drop order
- Leaking: `mem::forget`, `Box::leak`, why leaking is safe, and the consequences for APIs that assume destructors run

### Chapter 77: Unwinding

*Anchor: Rustonomicon, Chapter 7 (Exception Safety; Poisoning).*

- How panics unwind the stack
- Exception safety: keeping invariants intact when a panic interrupts you midway
- Minimal exception safety vs maximal exception safety
- Poisoning as an exception-safety tool

### Chapter 78: Concurrency (Nomicon)

*Anchor: Rustonomicon, Chapter 8 (Races; Send and Sync; Atomics).*

- Data races and race conditions
- `Send` and `Sync` as unsafe auto traits
- Atomics: orderings in depth; compiler and hardware reordering; relaxed, acquire, release, sequentially consistent

### Chapter 79: Implementing `Vec`

*Anchor: Rustonomicon, Chapter 9 (Layout; Allocating; Push and Pop; Deallocating; Deref; Insert and Remove; IntoIter; RawVec; Drain; Handling Zero-Sized Types; Final Code).*

- Layout: pointer, capacity, length
- Allocating and growing
- `push` and `pop`
- Deallocating
- `Deref` to a slice
- `insert` and `remove`
- `IntoIter`
- `RawVec`: factoring out allocation
- `Drain`
- Handling zero-sized types
- Final code, reviewed line by line

### Chapter 80: Implementing `Arc` and `Mutex`

*Anchor: Rustonomicon, Chapter 10 (Arc: Layout; Base Code; Cloning; Dropping; Final Code).*

- `Arc` layout
- Base code
- Cloning: atomic increment and the ordering it needs
- Dropping: atomic decrement and the fence before deallocation
- Final code
- Where `Mutex` fits

### Chapter 81: FFI and Beneath `std`

*Anchor: Rustonomicon, Chapters 11 and 12 (FFI; Beneath std: `#[panic_handler]`); Embedded Rust Book, no_std; standard library `core` and `alloc`.*

- Foreign function interface: safe wrappers around foreign calls
- `core`, `alloc`, and `std`: the three-layer standard library
- `#![no_std]`; panic handlers; allocators without an OS
- Writing the minimal environment that Rust's standard library normally supplies

---

## PART 11: Cargo, Crates, and the Ecosystem

*Level: Intermediate to Advanced. Goal: command the build tool, publish packages, and pick dependencies wisely.*

### Chapter 82: The Cargo Guide

*Anchor: Cargo Book, Chapter 2 (Why Cargo Exists; Creating a New Package; Working on an Existing Package; Dependencies; Package Layout; Cargo.toml vs Cargo.lock; Tests; Continuous Integration; Publishing on crates.io; Cargo Home; Optimizing Build Performance).*

- Why Cargo exists
- Creating a new package; working on an existing package
- Adding dependencies and what `Cargo.lock` pins
- Package layout conventions (`src/main.rs`, `src/lib.rs`, `src/bin/`, `examples/`, `tests/`, `benches/`)
- `Cargo.toml` vs `Cargo.lock`: when to commit the lock file
- Tests and continuous integration
- Cargo home: the registry cache, config, installed binaries
- Optimizing build performance

### Chapter 83: The Manifest, Targets, and Rust Version

*Anchor: Cargo Book, 3.1 The Manifest Format, Cargo Targets, Rust version.*

- `[package]` fields: name, version, edition, rust-version, license, description, repository, readme, publish
- Targets: library, binaries, examples, tests, benchmarks; auto-discovery and overrides
- `[lib]` crate types; `[[bin]]`
- `rust-version` and what it influences
- `[package.metadata]`
- Package selection in workspaces

### Chapter 84: Specifying Dependencies and the Resolver

*Anchor: Cargo Book, 3.3 Specifying Dependencies (Overriding Dependencies, Source Replacement, Dependency Resolution); Edition Guide, Rust 2024 Cargo.*

- Version requirements (caret, tilde, wildcard, comparison), SemVer rules
- Dependency sources: crates.io, alternative registries, Git, path
- Platform-specific dependencies; dev-dependencies; build-dependencies
- Renaming dependencies
- Overriding dependencies: `[patch]`, `[replace]` (legacy)
- Source replacement and vendoring
- Dependency resolution: how versions are chosen; resolver versions 1, 2, 3
- The Rust-version-aware resolver (default via `edition = "2024"`)
- `min-publish-age` dependency cooldowns (1.100)
- `cargo update`, `cargo tree`

### Chapter 85: Features

*Anchor: Cargo Book, 3.4 Features and Features Examples.*

- Defining features; the `default` feature
- Optional dependencies as features
- Enabling features from the command line and from dependents
- Feature unification and why features must be additive
- Dependency features; `default-features = false`
- Inherited default-features behavior change in Rust 2024
- Conditional compilation on features with `cfg(feature = "...")`
- Feature design patterns from the examples chapter

### Chapter 86: Workspaces, Profiles, and Customizing Builds

*Anchor: The Rust Programming Language, 14.1 Customizing Builds with Release Profiles, 14.3 Cargo Workspaces; Cargo Book, 3.2 Workspaces and 3.5 Profiles.*

- Workspaces: shared `Cargo.lock` and `target/`; virtual manifests
- Workspace-inherited package fields and dependencies
- Adding a second crate; depending on a sibling crate
- Running tests across a workspace
- Profiles: `dev`, `release`, `test`, `bench`; custom profiles
- Profile settings: `opt-level`, `debug`, `lto`, `codegen-units`, `panic`, `strip`, `overflow-checks`, `incremental`
- Overriding profiles per package

### Chapter 87: Configuration, Environment, and Build Cache

*Anchor: Cargo Book, 3.6 Configuration, 3.7 Environment Variables, 3.9 Build Cache, 3.14 Future incompat report, 3.15 Reporting build timings, 3.16 Lints.*

- `.cargo/config.toml` hierarchy; `include` for sharing config (1.94)
- TOML 1.1 support in manifests and config (1.94), and what it does to your MSRV
- Environment variables that Cargo reads and sets
- `[build]`, `[target]`, `[registries]`, `[alias]` sections
- `build.warnings`: allow, warn, deny (1.97)
- Build cache layout; the revised build-dir layout and cross-workspace caching work (1.100)
- Automatic garbage collection of the Cargo home cache (1.88)
- Build timings report
- `[lints]` and Cargo lints (`unused_dependencies` as of 1.100; hyphenated lint names deprecated)

### Chapter 88: Build Scripts

*Anchor: Cargo Book, 3.8 Build Scripts and Build Script Examples.*

- What a `build.rs` is for
- Communicating with Cargo: `cargo::rerun-if-changed`, `cargo::rustc-link-lib`, `cargo::rustc-cfg`, and friends
- Environment variables available to scripts
- The `links` manifest key
- Code generation, linking to C libraries, detecting platform features
- Build-script examples: generating code, building a native library, linking a system library
- Keeping build scripts fast and reproducible

### Chapter 89: Publishing, Registries, and Supply Chain

*Anchor: The Rust Programming Language, 14.2 Publishing a Crate to Crates.io; Cargo Book, 3.9 Publishing and 3.12 Registries (Registry Authentication, Credential Provider Protocol, Running a Registry: Registry Index, Registry Web API), 3.13 SemVer Compatibility; Rust blog (Rust 1.96 Cargo advisories, 1.100 dependency cooldowns).*

- Creating a crates.io account and an API token
- Adding metadata; choosing a license
- `cargo package`, `cargo publish`; `cargo yank`; `cargo owner`
- Documentation published automatically on docs.rs
- SemVer compatibility rules for Rust APIs: what counts as a breaking change
- Registry authentication and credential providers
- Running your own registry: the index format and the web API
- Case study: the two Cargo advisories fixed in 1.96 (tarball extraction with symlinks; URL normalization in authentication), which affected third-party registries and not crates.io
- Supply chain hygiene: dependency cooldowns, reviewing updates, the project's work on crates.io hardening (quarantine, detection of suspicious releases)

### Chapter 90: Cargo Commands Reference

*Anchor: Cargo Book, Chapter 4 Cargo Commands; The Rust Programming Language, 14.4 and 14.5; Cargo Book, 3.11 External Tools, 3.17 Unstable Features, 4.7 Deprecated and Removed.*

- General: `cargo`, `cargo help`, `cargo version`
- Build: `bench`, `build`, `check`, `clean`, `clippy`, `doc`, `fetch`, `fix`, `fmt`, `miri`, `run`, `rustc`, `rustdoc`, `test`
- Manifest: `add`, `generate-lockfile`, `info`, `locate-project`, `metadata`, `pkgid`, `remove`, `tree`, `update`, `vendor`
- Package: `init`, `install`, `new`, `search`, `uninstall`
- Publishing: `login`, `logout`, `owner`, `package`, `publish`, `yank`
- Reports: `report`, `report future-incompatibilities`
- Installing binaries with `cargo install` (pin versions with `name@version`)
- Extending Cargo with custom subcommands
- External tools and Cargo's JSON message format
- Unstable features and `-Z` flags (nightly only)
- Cargo script: single-file packages with embedded manifest; stable status [Unverified] (a 2026 project goal)
- FAQ, glossary, and Git authentication appendices

### Chapter 91: The Crate Ecosystem Tour

*Anchor: crates.io and lib.rs listings; API Guidelines (Necessities); crates named in this roadmap's other chapters.*

- Serialization: `serde`, `serde_json`, `toml`
- Command-line: `clap`
- Errors and logging: `thiserror`, `anyhow`, `tracing`, `tracing-subscriber`, `log`
- Async and networking: `tokio`, `hyper`, `tower`, `axum`, `tonic`, `reqwest`
- Databases: `sqlx`, `diesel`, `rusqlite`
- Parallelism: `rayon`, `crossbeam`
- Parsing and text: `regex`, `itertools`, `memchr`
- Macros: `syn`, `quote`
- Utilities: `rand`, `chrono`, `time`, `uuid`, `tempfile`, `walkdir`, `cfg-if`, `itoa`
- Benchmarking: `criterion`, `divan`
- How to evaluate a crate: maintenance activity, release cadence, dependency count, license, MSRV policy, documentation, unsafe usage
- Counting alternatives: how the ecosystem splits among popular choices in each category

---