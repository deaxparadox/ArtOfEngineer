<a id="chapter-25"></a>

# Chapter 25: Concurrency in LLD

[Chapter 21](p2c21-QA-Object-Oriented-Design-Foundations.md) built objects that keep themselves valid. That promise was made with one caller at a time in mind. This chapter lets many callers in at once, using a theatre's seat booking as the running example: first inside one program, then across several.

Read the pages in order. Each starts from a question the previous one leaves open.

- <a id="topic-25-1"></a>[25.1 Thread-safe class design and immutability](QA-25.1-thread-safe-classes-and-immutability.md)
- <a id="topic-25-2"></a>[25.2 Locks, semaphores, atomic operations and concurrent collections](QA-25.2-locks-semaphores-and-concurrent-collections.md)
- <a id="topic-25-3"></a>[25.3 Race conditions, deadlocks, livelocks and starvation](QA-25.3-races-deadlocks-livelocks-and-starvation.md)
- <a id="topic-25-4"></a>[25.4 Producer-consumer, reader-writer and thread pools](QA-25.4-producer-consumer-reader-writer-and-thread-pools.md)
- <a id="topic-25-5"></a>[25.5 Preventing double booking and lost updates](QA-25.5-preventing-double-booking-and-lost-updates.md)
