# 1.3 Zero-Cost Abstractions: High-Level Code, Low-Level Control

The stats job for the ingest service from [section 1.2](QA-1.2-no-garbage-collector-what-it-buys-and-costs.md) is going into Rust. Its task is small: given a batch of lines, add up the length of every line that starts with `host:`. A developer who spent the last few years in C writes it the way C taught them, with an index and a `while` loop. Another developer, who spent them in Python, reads the pull request and asks for it to be rewritten as a chain of `filter`, `map` and `sum`, because it reads like a sentence.

The first developer objects, and the objection is reasonable. Every layer of abstraction they have met in a high-level language cost something at run time: a function call, an allocation, a lookup. If the chain creates an object for each step and calls through each one for every line, then ten million lines pay for it ten million times. Readable code and fast code have always been a trade.

Rust's claim is that, for a large class of abstractions, the trade does not exist. This section tests that claim, first by measuring it, then by looking at the machine code the compiler actually produces, and finally by finding where it stops being true. The measurements here are mine, taken on one machine; the principle is older than Rust.

## 1.3.1 Where an abstraction's cost comes from

An **abstraction** is a way to say what you want without saying how it is done: a function hides its steps, a class hides its fields, an iterator chain hides the loop. The "how" does not disappear. Something still has to run, and if the language runs it in a general-purpose way, the generality costs time. A call that must look up which function to run at that moment costs more than one whose target is fixed. A value that must be allocated on the heap costs more than one that sits in a register. A check that runs on every access costs more than none.

Python makes this cost easy to see, because the same task can be written both ways. The Python version of our stats job, as a plain loop and as a generator expression, on ten million lines:

```python
def by_loop(lines):
    total = 0
    for l in lines:
        if l.startswith("host:"):
            total += len(l)
    return total

def by_genexp(lines):
    return sum(len(l) for l in lines if l.startswith("host:"))
```

I ran both on CPython 3.12.3, three times each. The loop took about 852 ms every time, and the generator expression took between 827 and 834 ms. The abstraction cost nothing extra here, and the generator version was even slightly faster. That does not mean Python is "zero-cost". It means that the interpreter already pays a fixed price for every element, deciding what each operation is and where its data lives, and writing the same work as a loop or an expression does not change that price. We will see in a moment how far that price is from the machine's limit.

## 1.3.2 The principle, in its original wording

The idea that an abstraction can cost nothing was stated precisely by Bjarne Stroustrup, who designed C++. In his 2012 paper "Foundations of C++" he writes that C++ implementations obey the zero-overhead principle: "What you don't use, you don't pay for. And further: What you do use, you couldn't hand code any better."

The sentence has two halves, and they make different promises. The first half is about the features you leave out. If your program never uses a feature, it should not carry any cost for that feature's existence, which is why Rust has no garbage collector running in the background of programs that do not need one (section 1.2). The second half is about the features you use. When you use an abstraction, it should compile to what you would have written by hand. The Rust Book cites this exact passage when it introduces iterators as a zero-cost abstraction, meaning that using the abstraction imposes no additional run-time overhead.

Notice the phrase "run-time". Zero-cost is a claim about what the finished program does while it executes. It is not a claim about how long the compiler takes, how big the file is, or how the program behaves when the optimizer is switched off. We will meet each of those in section 1.3.5. First, let us test the claim on our stats job.

## 1.3.3 Testing the claim: the same job twice

Here are both developers' versions in Rust, side by side. Each takes a slice of string references, written `&[&str]`, which is a view over a sequence of lines without owning them, and returns the total length of the lines that start with `host:`:

```rust
#[inline(never)]
pub fn by_loop(lines: &[&str]) -> usize {
    let mut total = 0;
    let mut i = 0;
    while i < lines.len() {
        if lines[i].starts_with("host:") {
            total += lines[i].len();
        }
        i += 1;
    }
    total
}

#[inline(never)]
pub fn by_iter(lines: &[&str]) -> usize {
    lines
        .iter()
        .filter(|l| l.starts_with("host:"))
        .map(|l| l.len())
        .sum()
}
```

The first function is the C developer's: `i` is an index that starts at zero, `total` remembers the running sum, and `lines[i]` reads the element at that position. The second is the Python developer's. `.iter()` produces an iterator over the lines. `.filter(...)` keeps only those for which the closure `|l| l.starts_with("host:")` is true (a closure is a small anonymous function written inline, and `l` is its parameter). `.map(...)` turns each kept line into its length. `.sum()` adds them up. Chapters 26 and 27 explain closures and iterators fully; for now it is enough to read the chain as a pipeline. The `#[inline(never)]` attribute asks the compiler not to merge either function into its caller. It is there only so that each function exists as its own piece of code that we can inspect and time separately.

First, time. I built a vector of ten million lines, one in three starting with `host:`, and ran each function three times, compiled with `rustc -O` (optimizations on):

| Round | Loop (ms) | Iterator chain (ms) |
|---:|---:|---:|
| 1 | 34.3 | 28.6 |
| 2 | 32.2 | 30.5 |
| 3 | 29.2 | 28.5 |

The two are within run-to-run noise of each other, and both are close to thirty times faster than the Python timings in section 1.3.1 for the same task. I will come back to that second observation, because it is easy to attribute to the wrong cause.

Timing says the two behave the same. It does not say why, and a measurement this coarse could hide a difference. The stronger test is to look at what the compiler produced. The command `rustc -O --emit asm` writes the **assembly**, the human-readable form of the machine instructions the processor will execute. I extracted the body of each function, normalized the labels, and compared them. Each function is 30 lines of assembly, and the only difference between them is the name on a bookkeeping line at the end. The instructions are the same, in the same order.

Here is the core of that shared code, abridged, with the labels renamed and my annotations added. It is x86-64 assembly, the instruction set of most laptops and servers, compiled with `rustc` 1.99.1:

```text
 addq  $16, %r8         ; step to the next &str (16 bytes each)
 cmpq  %r8, %rsi        ; reached the end of the slice?
 je    done
 movq  8(%rdi,%r8), %r9 ; r9 = this line's length
 cmpq  $5, %r9          ; shorter than "host:" (5 bytes)?
 jb    next             ;   then it cannot match: skip it
 movq  (%rdi,%r8), %r10 ; r10 = pointer to the line's bytes
 movl  (%r10), %r11d    ; load the first 4 bytes
 xorl  %edx, %r11d      ; compare with "host" (0x74736f68)
 movzbl 4(%r10), %r10d  ; load the 5th byte
 xorl  $58, %r10d       ; compare with ':' (58)
 orl   %r11d, %r10d     ; zero only if all 5 bytes matched
 cmovneq %rcx, %r9      ; no match: use 0, not the length
 addq  %r9, %rax        ; total += length
```

Read it as a translation of the loop. A `&str` is two machine words, a pointer and a length, which is why the walk steps by 16. `starts_with("host:")` has become a length check and two comparisons: four bytes at once for "host" and one byte for the colon, because the compiler knows the pattern is a constant five bytes. The `if` has turned into a conditional move, so there is no branch to mispredict. Nothing in this loop calls a function. The closures, the `filter`, the `map` and the `sum` have all vanished into straight-line instructions, and the bounds check on `lines[i]` in the hand-written loop has gone too, because the compiler can see that `i` never reaches `lines.len()`.

## 1.3.4 Why the layers disappear

The assembly shows that the abstraction left no trace. The reason is in how Rust types are built, and it is worth understanding because it is also where the limits come from.

Each step in the chain returns a new value whose type records exactly what it does. `.filter(...)` does not return a generic "iterator", it returns a `Filter` that holds the underlying iterator and the specific closure, and `.map(...)` wraps that in a `Map`. The full type of our chain, spelled out, mentions the exact closure by its unique compiler-generated identity. When the compiler reaches the call to `.sum()`, it knows precisely which code runs at every step, with nothing to look up at run time. With every call target known, the compiler can **inline** the calls, which means pasting a function's body into the place it was called, and once the bodies are in one place, the optimizer can merge the loops, fold the constants and remove the checks it proves unnecessary.

The mechanism that makes the types so specific is called **monomorphization**. A generic function, one written once for any type that satisfies some requirement, is compiled separately for each concrete type it is used with. You can see this directly. The function below finds the largest element of a slice for any type that can be compared and copied:

```rust
#[inline(never)]
pub fn longest<T: PartialOrd + Copy>(xs: &[T]) -> T {
    let mut best = xs[0];
    for &x in xs {
        if x > best {
            best = x;
        }
    }
    best
}

fn main() {
    println!("{}", longest(&[3u32, 9, 4]));
    println!("{}", longest(&[1.5f64, 0.5]));
    println!("{}", longest(&[1u8, 2]));
}
```

`T` is a placeholder for a type, and `PartialOrd + Copy` says which types are allowed: those that can be compared with `>` and duplicated freely. The program prints `9`, `1.5` and `2`. Compiled with optimizations and inspected as assembly, it contains three separate copies of `longest`, one specialized for `u32`, one for `f64` and one for `u8`. Each copy uses the comparison instruction suited to its type, which is how a single piece of generic source runs as fast as three hand-written versions. This is the "couldn't hand-code any better" half of the principle in action, and also the first of its costs. Three copies mean more machine code to produce and store, and the next section collects the costs together.

## 1.3.5 Where "zero-cost" stops

The principle is easy to overread, so let us put its limits on the table.

**Optimization has to be on.** I also compiled the same benchmark without `-O`, which is the default of a plain `rustc` or `cargo build`. The loop took about 85 to 89 ms and the iterator chain about 129 to 134 ms, so in the unoptimized build the chain was roughly one and a half times slower than the loop, and both were three to four times slower than the optimized versions. Without optimization the compiler does not inline, so each adapter is a real function call. The abstraction is free only after the optimizer has removed it. This is why Rust performance measurements are made with release builds (`cargo build --release`, which we meet in Chapter 4), and why a timing taken from a debug build says nothing about the language's speed.

**The price moves to compile time and file size.** Monomorphization means the compiler does more work, and the program contains one copy of generic code per type used. That is a real cost, paid by the developer waiting for the build and by the size of the binary, and it grows with the number of distinct types.

**Zero-cost means no extra cost, and the work itself still costs.** An abstraction that does more work than the hand-written code does not become free. I measured a variant of our job that first collects the matching lengths into a vector and then sums them. It allocates memory and writes ten million values it then reads back, which the direct `.sum()` never does. It took 48 to 55 ms against 28 to 35 ms for summing directly, three runs each. Nothing in the language forced that cost on us. We asked for a stored result, and Rust charged for it. The honest reading of the principle is that Rust does not add costs you did not ask for.

**Some abstractions do cost, and you choose them.** Option types, to take one that looks like it should, are free in an interesting way. I printed the sizes of a few types. `&str` takes 16 bytes and `Option<&str>` also takes 16, and `Box<u64>` and `Option<Box<u64>>` both take 8: the compiler uses the fact that a reference or box can never be null, so the all-zero pattern is free to mean "none", and the optional version needs no extra space. But `u32` takes 4 bytes while `Option<u32>` takes 8, because a `u32` can hold any bit pattern and there is no spare value, so an extra tag is needed. That tag is what you would have had to add by hand as well, which is why it still counts as zero-cost in Stroustrup's sense. Other abstractions are different in kind. A trait object, a value used through a runtime-chosen implementation of a trait, calls its methods through a table of function pointers, and shared ownership with `Rc` or `Arc` maintains a count. Those are costs you opt into, in the sense that the ordinary path of the language does not take them. In my test of a generic function against the same function through a trait object, over ten million lines, the two were within noise of each other, which shows that in a loop dominated by other work the indirect call may not matter. It does not show that it is free in general, and Chapter 57 comes back to the question.

**It is a design goal and not a proof.** That the two functions compile to identical code is a fact about this compiler version, this processor family and this function. A different optimizer, or a more complicated chain, may do worse, and it is good practice to look when performance matters.

Now back to the second observation from the timing table: Rust ran the job about thirty times faster than Python. That gap is not an effect of abstraction. Python's loop and its generator expression were equally slow, while both Rust versions were equally fast, so the difference comes from what executes the code: an interpreter deciding what to do at every step, against machine instructions chosen once, at compile time. Abstraction cost is a separate question, which is whether going up a level slows you down within one language, and in Rust the answer is mostly no. The two timings cover different programs written for different data layouts, so treat "thirty times" as a shape and not a benchmark.

## 1.3.6 Low-level control: the other half of the promise

The title of this section has two halves. So far we covered the high-level half: you can write the pipeline. The low-level half is that when the pipeline is not what you want, nothing in the language stops you from stepping down. You can write the indexed loop, as the C developer did, and get the same result. You decide whether a value lives on the stack or the heap, whether to reserve capacity for a vector in advance, whether data is borrowed or copied (section 1.1), and when the memory is released (section 1.2). You can choose a generic function and get specialized code, or a trait object and get one shared copy, as a conscious trade.

For our service, this means the two developers need not argue. The iterator version is the one to merge, since it reads as a description of the job and costs what the hand-written loop costs. The loop remains available for the unusual spot where the pipeline cannot say what is needed. What changes is that the choice between them is made on readability, and not on a fear of a hidden price.

## 1.3.7 Try it yourself

1. In the table in section 1.3.3 the two functions took the same time, and the assembly was identical. Add a third function that does the same job but first collects the matching lines into a `Vec<&str>` and then sums their lengths. Predict whether it will be faster, the same or slower than `by_iter`, and say why before you time it.
2. Compile the benchmark once with `rustc -O` and once with plain `rustc`. In which build is the iterator chain slower than the loop, and what does the compiler stop doing that makes that happen?
3. Add a fourth call to `longest` in the monomorphization example, using `i64`. How many specialized copies do you expect in the assembly, and why?

**Solutions.**

1. Slower. The collecting version allocates a vector and writes every matching line into it before reading it back, which the direct sum never does. I measured the same pattern with lengths in place of lines: 48 to 55 ms against 28 to 35 ms. The principle says Rust adds no cost you did not ask for. It does not say that work you ask for is free.
2. The plain build. Without `-O` the compiler does not inline, so the closures and adapters are real function calls, and I measured about 129 to 134 ms for the chain against about 85 to 89 ms for the loop. With `-O` the calls are inlined and merged, and the difference disappears.
3. Four, one each for `u32`, `f64`, `u8` and `i64`. A call with the same type as an earlier one reuses its copy, so the count follows the number of distinct types the function is used with. I verified the three-type version of this program by compiling it to assembly and counting the specialized copies of `longest`; the four-type case follows from the same rule.

## Closing thought

The old assumption that readable code must be slower than hand-written code came from languages that run abstractions as extra steps while the program executes. Rust runs them at compile time, so the pipeline you wrote and the loop you would have written reach the processor as the same instructions. You are still billed, in build time and file size and in any work you ask for, but you are not billed for the layer of words you put between yourself and the machine.

## Sources

- [The Rust Programming Language, 13.4 Comparing Performance: Loops vs. Iterators](https://doc.rust-lang.org/book/ch13-04-performance.html): the statement that iterators compile to roughly the same code as hand-written loops, the definition of a zero-cost abstraction, and the quotation of Stroustrup's principle.
- [Bjarne Stroustrup, "Foundations of C++" (ETAPS 2012)](https://www.stroustrup.com/ETAPS-corrected-draft.pdf): the zero-overhead principle in its original wording: "What you don't use, you don't pay for. And further: What you do use, you couldn't hand code any better."
- [The Rust Programming Language, 10.1 Generic Data Types (Performance of Code Using Generics)](https://doc.rust-lang.org/book/ch10-01-syntax.html): monomorphization, and the statement that generics add no run-time cost compared with concrete types.
- [std::option, Representation](https://doc.rust-lang.org/std/option/index.html): the documented null pointer optimization that lets `Option` of a reference or `Box` take no extra space.

The Python timings used CPython 3.12.3 and the Rust timings used `rustc` 1.99.1 (edition 2024) on one AMD Ryzen 5 5500U laptop, three rounds each, so they illustrate relative shapes and are not benchmarks. The assembly comparison, the type-size printout, the three-copy check of `longest`, the collect-then-sum variant and the trait-object comparison were all run on the same setup. The stats job and the two developers are a hypothetical scenario written for this section. The roadmap lists Rust 1.100.1 as current stable, and generated assembly and diagnostics can differ between releases.

Verified on: 2026-12-11
