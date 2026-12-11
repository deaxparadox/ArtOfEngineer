# 1.1 The Three Goals: Safety, Speed, Concurrency

Your team runs an ingest service in Python. Customers upload batches of text, and the service reads the first header line of each batch, something like `host: a.example`, to decide which backend should receive it. At low traffic the Python loop that does this is fine. Under load it pins a CPU core, and someone on the team does the sensible thing: they rewrite that one hot loop in C and call it from Python.

For two weeks it is a triumph. Then, at 3 a.m., the service dies. The log has one line in it: `Segmentation fault (core dumped)`. No exception. No traceback. No line number. The process was alive one instant and gone the next, and every batch it was holding went with it.

This section follows that service through three questions. Why did a bug in ten lines of C take the whole process down with no explanation? What would it take for a language to refuse to compile that bug? And once the service has several workers handling batches at once, how does a language keep them from corrupting each other's data? Rust's answer to all three comes from one mechanism, and the three goals in the title are the three sides of it.

A note on framing before we start. Today the official Rust website describes the language under the headings Performance, Reliability and Productivity. The Rust Book describes safe and efficient concurrency as "another of Rust's major goals." The triad in this roadmap, safety, speed and concurrency, is a teaching frame that lines up with those statements: safety and concurrency are the two halves of reliability, and speed is performance. We use it because our scenario has exactly those three pressures.

## 1.1.1 A crash with no traceback

Start with what a segmentation fault is. A running program is given a region of memory by the operating system. If it touches an address outside the regions it is allowed to use, the operating system stops it immediately, and the program has no chance to explain. The name "segmentation fault" is a historical leftover, but the meaning is simple: the program reached for memory that was not its to touch.

So how did a header-parsing loop reach for the wrong memory? Here is a plausible shape of the bug, described in words, since the C does not matter as much as the mistake. The loop receives a pointer to a buffer holding one batch. It finds the first line and keeps a pointer to the start of it, because copying the string would cost time on every batch and speed was the whole point of the rewrite. Then the caller finishes with the batch and frees the buffer. Later, some other part of the program uses the kept pointer to look at the header. The pointer still holds the old address. Nothing in the language tells it that the memory behind that address has been given back.

This family of mistake has a name, **use-after-free**, and the kept pointer is called a **dangling pointer**: it points at memory whose owner has already released it. It is worth being clear about why this bug is so unpleasant. Sometimes the freed memory has not been reused yet, and the old bytes are still sitting there, so the program reads the right header and nothing seems wrong. Sometimes another allocation has landed on the same address, and the program reads someone else's data and routes a batch to the wrong backend. Sometimes the address is no longer mapped at all, and you get the 3 a.m. crash. The same code produces all three outcomes depending on what else happened in the process. Languages describe this situation as **undefined behavior**: the language makes no promise whatsoever about what the program does, so a test that passes today proves nothing about tomorrow.

Python avoids this whole category for you, because you never hold a raw address. You hold a reference, and the interpreter keeps the object alive as long as any reference exists (the mechanism is covered in [the memory management page](../sde/QA-2.2.2-memory-management-and-garbage-collection.md)). The price for that safety is a runtime that does bookkeeping on every object, which is exactly the cost the team was trying to escape when they dropped into C.

How common is the C version of this bug in real software? The Chromium project, which maintains the open-source browser behind Google Chrome, published an analysis of its own security bugs. About 70% of its high-severity security bugs were memory unsafety problems, meaning mistakes with C and C++ pointers, and half of those were use-after-free bugs. The analysis covered 912 high or critical severity bugs since 2015 that affected the Stable channel. These are experienced engineers working under code review and with heavy tooling, and the same class of mistake kept appearing. The lesson to take from this is that the problem is not carelessness. Manual memory management asks a human to track ownership of every allocation in their head, and humans lose track at scale.

## 1.1.2 What would a language have to do to prevent this?

There are two broad ways to remove use-after-free. The first is to take the decision away from the programmer at run time. A **garbage collector** is a piece of the runtime that finds memory nobody can reach any more and frees it for you, so a pointer can never outlive its data. Python, Java, Go and C# all lean on this idea in different forms. It works, and it is the right choice for a very large share of software. Its costs are a runtime that must ship and execute alongside your program, extra bookkeeping memory, and a loss of control over exactly when memory is reclaimed.

The second way is the one the team tried: leave the decision to the programmer, as C and C++ do. That gives complete control and no runtime, and it gives you the 3 a.m. crash.

Rust takes a third route, which is how the Rust Book describes its memory model: memory is managed through a system of **ownership**, a set of rules the compiler checks before the program is ever built. If any rule is broken, the program does not compile. The Book states that none of the ownership features slow the program down while it runs, because the checking happens entirely during compilation. In other words the decision about when memory is safe to free is made by a machine, as with a garbage collector, but it is made at **compile time**, which means while the code is being translated, before it runs anywhere. There is nothing left over to do at **run time**, which means while the program is executing.

```text
 who decides when memory is freed, and when?

 C / C++     programmer       run time    (by convention)
 Python/Java runtime (GC)     run time    (by bookkeeping)
 Rust        compiler         build time  (by checked rules)
```

Read the diagram as a table of where responsibility sits. The first two rows leave a bug to be discovered while the program is running, one by the programmer's discipline and the other by machinery that costs something every time the program runs. Rust's row is different in kind, because a violated rule is reported on your screen, not in your production logs. The next section shows what that looks like on the exact bug that crashed our service.

## 1.1.3 Safety: the same bug, refused at compile time

Here is the Rust version of the mistake, reduced to its essentials. The batch is a `String`, which is Rust's owned, growable text type. Taking the first line of it produces not a copy but a view into the same text, and we try to keep that view alive after the batch itself has been released.

```rust
fn main() {
    let first_header;
    {
        let batch = String::from("host: a.example\nhost: bb.example");
        first_header = batch.lines().next().unwrap();
    }
    println!("{first_header}");
}
```

A few words on the syntax, because a Python reader will want to know what each line is doing. `let` introduces a variable. `first_header` is declared on the first line without a value, and given one later. The braces `{ ... }` open a block, and a variable created inside a block is released when the block ends, so `batch` lives only until the closing brace on line 6. The expression `batch.lines().next().unwrap()` asks for an iterator over the lines of the text, takes the first one, and unwraps the result (the details of `unwrap` belong to later sections; here it simply means "I expect a line to be there"). What we get back is a **reference**, a view that points into `batch` without copying it. That reference is the Rust twin of our dangling C pointer.

I compiled this with `rustc` 1.99.1, edition 2024, and the compiler refuses it:

```text
error[E0597]: `batch` does not live long enough
 --> dangle.rs:5:24
  |
4 |         let batch = String::from("host: a.example\nhost: bb.example");
  |             ----- binding `batch` declared here
5 |         first_header = batch.lines().next().unwrap();
  |                        ^^^^^ borrowed value does not live long enough
6 |     }
  |     - `batch` dropped here while still borrowed
7 |     println!("{first_header}");
  |                ------------ borrow later used here
```

Read it the way you would read a stack trace, from the labels. Line 4 is where the owner `batch` is born. Line 5 is where a view into it is handed to `first_header`. Line 6 is where `batch` goes out of scope and its memory is released. Line 7 is where the view is used again. The compiler has laid the same four events that ended our C service in a row, and noticed that the last one happens after the third. That ordering, use after release, is the entire bug, and it is detected without running anything.

Why can the compiler see this? Because Rust attaches a rule to every reference: a reference may not outlive the thing it points to. To enforce it, the compiler tracks, for each reference, the region of the program in which it might still be used, and checks that the owner is alive across that whole region. This tracking is the subject of the chapters on ownership, references and lifetimes (Chapters 12, 13 and 25). For now keep the idea small: ownership says every value has exactly one owner, and the owner decides when the value dies; a reference borrows the value and has to give it back in time.

There are two honest ways to fix our program, and they correspond to two real design decisions. One is to keep the owner alive for as long as the view is needed:

```rust
fn main() {
    let batch = String::from("host: a.example\nhost: bb.example");
    let first_header = batch.lines().next().unwrap();
    println!("{first_header}");
}
```

This prints `host: a.example`. The other is to copy the header, so the result owns its own memory and no longer depends on `batch`:

```rust
fn main() {
    let first_header;
    {
        let batch = String::from("host: a.example\nhost: bb.example");
        first_header = batch.lines().next().unwrap().to_string();
    }
    println!("{first_header}");
}
```

This also prints `host: a.example`. The only change is `.to_string()`, which makes a fresh `String` that `first_header` owns outright. This is the trade the C team made in the other direction when they chose to keep a pointer to save a copy. In Rust you are free to make either choice, since both are legal, but you cannot make it by accident: the compiler makes you pick one on purpose. Both fixed versions were compiled and run to produce the output shown.

One more scope note. Safe Rust, which is the part of the language you write by default, does not allow this class of bug. The same guarantee covers other memory errors, such as reading past the end of an array, which Rust catches either at compile time or by stopping the program with a clear error instead of reading stray memory. Rust also has an escape hatch for the cases the compiler cannot verify, a keyword called `unsafe`. It exists because some code, such as talking to hardware or to C libraries, cannot be proven safe by rules a compiler can check. We meet it properly in Chapter 59, and the point to carry forward is that the dangerous code is fenced off and labelled, instead of being everywhere.

## 1.1.4 Speed: what "no garbage collector" means in practice

If safety came from a collector, we would be paying the usual price and the C rewrite would have been pointless. Rust's compile-time approach is what lets it keep the speed that motivated the rewrite. The way to see this concretely is to watch when memory is released. Rust lets a type run code at the moment its value dies, through a hook called `Drop`. The program below uses it only to print a message, so that the release becomes visible:

```rust
struct Batch(&'static str);

impl Drop for Batch {
    fn drop(&mut self) {
        println!("freeing {}", self.0);
    }
}

fn main() {
    let _a = Batch("batch A");
    {
        let _b = Batch("batch B");
        println!("inside the inner block");
    }
    println!("after the inner block");
}
```

The first lines define a `Batch` that holds a label and, via `impl Drop`, say what should happen when a `Batch` dies. In `main` we create batch A, open an inner block, create batch B, and print a message. The program printed:

```text
inside the inner block
freeing batch B
after the inner block
freeing batch A
```

Follow it with the ownership rule in mind. Batch B is owned by a variable inside the inner block, so it is released at the closing brace, which is before "after the inner block" is printed. Batch A is owned by a variable in `main`, so it is released when `main` ends, after everything else. The order is fixed by the structure of the code, which means anyone reading it can predict it, and it is identical on every run. No background process decides to clean up later, and no pause appears when it does. Memory use also falls as soon as a batch is finished with, not at some later collection.

This is what "no garbage collector" buys. The cost of freeing memory is paid at a known place in the code, a rough per-batch cost that does not suddenly grow because the runtime decided to look at everything at once. And since there is no runtime machinery to carry, the language can be used where one would be unwelcome, such as small devices, operating system components, or a function called from another language (the official Rust site lists "no runtime or garbage collector" next to its performance claims). I will not quote a benchmark here, because a number about speed means little without a described workload, and the performance chapters later in the roadmap will measure things properly.

The cost of this arrangement is on the programmer's side of the table. You now have to say who owns each value, and the compiler will reject programs it cannot show to be correct, including some that are in fact fine. The `.to_string()` fix above is a small example: the compiler would not let us be vague about who owns the header. The ownership rules are an up-front tax in exchange for not paying at run time, and the next section shows the tax paying off a second time.

## 1.1.5 Concurrency: several workers, one counter

Our ingest service now has to keep up. The team starts four worker threads, and each processes batches and adds to a shared counter of how many it has handled. (A **thread** is an independent path of execution inside one process. Threads share the process's memory, which is exactly what makes them both useful and dangerous. Python's threads are a special case because of a lock in the interpreter, discussed in [the GIL page](../sde/QA-2.2.1-gil.md); in C and Rust, threads really do run at the same time on different cores.)

Why is a shared counter dangerous? Because `total += 1` is not a single step. It reads the current value, adds one, and writes the result back. If two threads both read 10, both compute 11, and both write 11, one increment has vanished, and the counter now disagrees with reality. This is a **data race**: two threads access the same memory at the same time, at least one of them writes, and nothing coordinates them. The Rustonomicon, the book about the language's low-level details, defines it in exactly those terms and adds that a data race is undefined behavior, the same unpredictable territory as the dangling pointer. It has no clean failure mode: the symptom is a number that is occasionally wrong, and it may show up once a week.

Here is the shape of the mistake in Rust. Two workers, each adding one to a plain integer. `thread::scope` is a standard-library helper that starts threads which are guaranteed to finish before the block ends, which lets them borrow local variables:

```rust
use std::thread;

fn main() {
    let mut total = 0;
    thread::scope(|s| {
        s.spawn(|| total += 1);
        s.spawn(|| total += 1);
    });
    println!("{total}");
}
```

The compiler rejects it, with this error (the extra notes pointing into the standard library are cut out):

```text
error[E0499]: cannot borrow `total` as mutable more than once at a time
   --> race.rs:7:17
    |
  5 |     thread::scope(|s| {
    |                    - has type `&'1 Scope<'1, '_>`
  6 |         s.spawn(|| total += 1);
    |         ----------------------
    |         |       |  |
    |         |       |  first borrow occurs due to use of `total` in closure
    |         |       first mutable borrow occurs here
    |         argument requires that `total` is borrowed for `'1`
  7 |         s.spawn(|| total += 1);
    |                 ^^ ----- second borrow occurs due to use of `total` in closure
    |                 |
    |                 second mutable borrow occurs here
```

Notice what the compiler is objecting to. It does not know the word "race". It is applying the same ownership rule from the previous section: a value can be borrowed for writing by only one party at a time. Each closure `|| total += 1` borrows `total` for writing, and two of them overlap. The Rustonomicon says the same thing from the other side: data races are prevented "mostly through Rust's ownership system alone," since it is impossible to alias a mutable reference and so impossible to perform a data race. The Rust Book reports that the team originally expected memory safety and concurrency safety to need two different solutions, and found that ownership and the type system handle both. This is why the three goals in our title are not three features. They are one rule, applied to memory in one case and to threads in the other.

That does not mean the service cannot share a counter. It means the sharing has to be made explicit, in a way the compiler can check. A `Mutex` (short for mutual exclusion) is a lock that lets one thread at a time into a section of code. Wrapping the counter in one turns "everyone writes whenever they like" into "you must take the lock to write":

```rust
use std::sync::Mutex;
use std::thread;

fn main() {
    let total = Mutex::new(0u32);
    thread::scope(|s| {
        for _ in 0..4 {
            s.spawn(|| {
                for _ in 0..1000 {
                    *total.lock().unwrap() += 1;
                }
            });
        }
    });
    println!("{}", total.into_inner().unwrap());
}
```

Four workers each add 1 a thousand times. `total.lock()` waits until the lock is free and hands back a guard, `unwrap()` deals with the case where another thread crashed while holding the lock, and the leading `*` reaches through the guard to the number inside. When the guard goes out of scope at the end of the statement, the lock is released automatically, by the same `Drop` mechanism we watched in 1.1.4. The program printed `4000` when I ran it, and the exactness is the point: no increment can be lost, because only one thread can be inside the increment at once. The type of `Mutex` is what makes this compile: the counter is only reachable through the lock, so there is no way to write it without taking the lock first.

There is a second, subtler protection. Some types are not safe to share between threads at all. `Rc` is a reference-counted pointer whose counter is not thread-safe. If you try to move one into a thread:

```rust
use std::rc::Rc;
use std::thread;

fn main() {
    let total = Rc::new(5);
    let t = Rc::clone(&total);
    thread::spawn(move || println!("{t}")).join().unwrap();
}
```

the compiler answers (again trimmed):

```text
error[E0277]: `Rc<i32>` cannot be sent between threads safely
  --> rc.rs:7:19
   |
 7 |     thread::spawn(move || println!("{t}")).join().unwrap();
   |     ------------- -------^^^^^^^^^^^^^^^^
   |     |             |
   |     |             `Rc<i32>` cannot be sent between threads safely
   = help: within `{closure@rc.rs:7:19: 7:26}`, the trait `Send` is not implemented for `Rc<i32>`
```

A trait is a named capability that a type either has or lacks, and `Send` is the capability "safe to move to another thread." `Rc` does not have it, so the compiler stops you. The replacement, `Arc`, uses an atomic counter and does have it. Chapter 44 explains `Send` and `Sync` fully; what matters here is that thread-safety is part of a type's description, and the compiler checks it at the moment you hand something to a thread.

A limit needs to be stated plainly, because this guarantee is easy to read as larger than it is. Rust prevents **data races**. It does not prevent **race conditions**, which are bugs in the logic of how threads interleave: two workers both deciding to process the same batch, or two locks taken in opposite orders so that each thread waits for the other forever (a **deadlock**). The Rustonomicon is direct about this: preventing general race conditions is mathematically impossible when you do not control the scheduler, so a Rust program can still deadlock or behave nonsensically with incorrect synchronization. What it cannot do, without `unsafe` code, is turn such a bug into memory corruption. A deadlocked service is a bad night; a corrupted one is a worse one, and a harder one to diagnose.

## 1.1.6 One mechanism, three goals, and the price

Step back and look at what the service got.

```text
                 ownership + borrowing rules
                 (checked by the compiler)
                   /          |           \
                  v           v            v
        no dangling      no runtime     no data races
        references       to carry       across threads
           SAFETY         SPEED         CONCURRENCY
```

The diagram shows why the three goals arrive together. The same rules that stop a reference outliving its data also decide when memory is freed without a collector, and the same exclusive-borrow rule that stops two writers on one variable stops two threads writing one counter. Take away ownership and each goal needs its own, separate, run-time mechanism again.

The price is also worth naming, because it is what a learner will actually feel. The compiler is strict and sometimes rejects code that would have worked, so early on you will fight it. Programs that share data freely in Python or Java need to be restructured so that ownership is visible. The guarantee covers memory and data races, and nothing else: logic errors, deadlocks, and panics (a deliberate crash when the program detects an impossible state) remain your responsibility. And every `unsafe` block is a place where you take back the responsibility the compiler normally carries, so the guarantee is only as good as those blocks are small and well-checked.

For the ingest service, the decision is a clean one. The part of the system that parses untrusted text at high speed, shares state across threads, and must not crash at 3 a.m. is the part where the compile-time checks earn their cost. A tool that was never going to handle untrusted input might not need them.

## 1.1.7 Try it yourself

Work these in order. They use the programs above; type them out and run them, as the compiler's messages are the best teacher here.

1. In the first program (the dangling `first_header`), we gave two fixes. Which is cheaper in memory use, and which is safer if the batch is going to be modified later? Explain in terms of who owns the header.
2. In the two-worker program that failed with E0499, change both closures so they only read `total` and print it, for example `println!("worker 1 sees {total}")`. Predict before compiling: does it compile? Why does the rule allow this when it forbade the original?
3. In the `Rc` program, change one word so it compiles, and say why that word is enough.

**Solutions.**

1. Keeping `batch` alive and using the borrowed view is cheaper, since no second string is allocated and the header costs nothing extra. It is the riskier one if the code later wants to change or drop `batch` while the header is still in use, as the compiler would then refuse that change, and you would have to restructure. The `.to_string()` version costs one allocation per header but frees the header from the batch's lifetime entirely, so the batch can be changed or dropped at any time. The question is always the same: who owns the bytes, and for how long?
2. It compiles. I ran it, and it prints `worker 1 sees 7` and `worker 2 sees 7` (in whichever order the threads happen to run). The rule is "any number of readers, or exactly one writer, never both." Two threads that only read cannot interfere with each other, so there is nothing for the rule to stop. This is also the intuition behind data races: a race needs at least one writer.
3. Replace `Rc` with `Arc` (and `use std::sync::Arc;`), with `Arc::new` and `Arc::clone` in place of the `Rc` ones. I ran the version that also prints `total` afterwards, and it prints `5` twice. `Arc` keeps its reference count with atomic operations, which are safe to perform from several threads at once, so it carries the `Send` capability that `Rc` lacks. The cost of those atomic operations is the reason `Rc` exists as the cheaper choice when only one thread is involved.

## Closing thought

The 3 a.m. crash was never really a C problem or a programming-skill problem. It was a question nobody was made to answer: who owns this memory, and for how long? Rust's core idea is that the compiler asks, and a wrong or missing answer is a compile error and not a page at 3 a.m. Safety, speed and concurrency are what that single question buys you.

## Sources

- [The Rust Programming Language, 4.1 What Is Ownership?](https://doc.rust-lang.org/book/ch04-01-what-is-ownership.html): the comparison of garbage collection, manual memory management and Rust's ownership approach, and the statement that ownership is checked by the compiler and does not slow the running program.
- [The Rust Programming Language, 16 Fearless Concurrency](https://doc.rust-lang.org/book/ch16-00-concurrency.html): the statement that safe and efficient concurrency is a major goal, and that ownership and the type system turn many concurrency errors into compile-time errors.
- [The Rustonomicon, Races](https://doc.rust-lang.org/nomicon/races.html): the definition of a data race, the guarantee that safe Rust has none, and why general race conditions and deadlocks are not prevented.
- [Chromium Project, Memory safety](https://www.chromium.org/Home/chromium-security/memory-safety/): the figure of about 70% of high-severity security bugs being memory unsafety, half of them use-after-free, from 912 bugs since 2015.
- [Rust Programming Language home page](https://www.rust-lang.org/): the official headings Performance, Reliability and Productivity, and the "no runtime or garbage collector" statement.

The scenario of the ingest service and its 3 a.m. crash is a hypothetical engineering example written for this section, not a documented incident. All Rust programs and error messages above were compiled and run with `rustc` 1.99.1 (edition 2024) on the author's machine; the current stable release listed in the roadmap is 1.100.1, and the diagnostic wording can change between releases. The Chromium figures are quoted from that page as it stood on the verification date.

Verified on: 2026-12-11
