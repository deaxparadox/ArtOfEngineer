<a id="topic-2-6-2"></a>

# 2.6.2 Cancellation cleanup and timeout propagation

The document service now reserves its processing slots correctly. A request reaches its deadline while a job is running. The handler reports a timeout, returns its reservation, and admits another job. But the first job is still closing its response stream. For a while, two operations consume the capacity intended for one.

The slot lock was correct. Its lifetime was attached to the wrong event. A request finishing its wait is not the same as its job finishing cleanup. We will keep the request deadline, but move the job's ownership and capacity accounting to a scope that survives that request.

**Scope:** [2.6.2 Cancellation cleanup and timeout propagation](README.md#topic-2-6-2): shared deadlines, expiry versus external cancellation and operation failure, cancellation settlement, shielded waits with retained ownership, cleanup failures, capacity release, and cooperative shutdown. Task-population and leak prevention continue in [2.6.3](README.md#topic-2-6-3).

**Prerequisites:** [2.6.1 Reservations and locks](QA-2.6.1-shared-mutable-state-and-locks.md#topic-2-6-1), [2.3.3 Timeouts and cancellation](QA-2.3.3-timeouts-and-cancellation.md#topic-2-3-3), and [2.5.4 Resource cleanup](QA-2.5.4-resource-cleanup.md#topic-2-5-4). The earlier lessons establish CancelledError, timeout scopes, and interruptible finally blocks. Here we build an explicit ownership policy from those mechanisms.

**Setup:** CPython 3.13.11, Linux, pytest 9.0.2, standard library only. All processing jobs are hypothetical, controlled with asyncio events. The examples use one asyncio runtime, its default task factory, ordinary async operation factories, and cooperative work that propagates cancellation. No real provider, socket, GPU, thread worker, or remote write is involved.

## 2.6.2.1 Ask which event really frees the slot

A cancellation request asks a task to stop. It does not report that the task has stopped. At an appropriate suspension point, the task receives CancelledError, unwinds its body, and may enter finally to close resources. If that close awaits something, the task is still alive while the close progresses.

Consider a job with three observable states. It first announces work started, then waits for permission to finish work. On normal exit or cancellation, it announces cleanup started and waits for permission to finish cleanup. A slot should remain occupied until that last step settles.

```text
work running -> cancellation arrives -> cleanup waiting -> done
     |                  |                    |             |
   occupied           occupied             occupied       free
```

The request has a different lifecycle. It may stop waiting during cleanup, but that does not change the job's state. Returning capacity when the request raises TimeoutError would erase an obligation that still exists.

A narrow fix is to await job cleanup before returning from the request. That keeps ownership simple, and is appropriate when the request is allowed to wait. It also means observed response time can exceed the nominal work budget. If the service instead needs the request to stop waiting while cleanup continues, something longer-lived must retain the job and retrieve its eventual result.

**Try it:** does placing the reservation's release in the request handler's finally prove that the job has stopped?

**Answer:** no. It proves that the handler reached its exit path. The release belongs to the lifecycle of the work being bounded. The handler can remain the owner only if its exit path actually settles that work first.

## 2.6.2.2 Carry one deadline through the request

Suppose the request budget is two seconds. Preparation consumes 0.6 seconds. Giving the next phase a fresh two-second timeout allows up to 2.6 seconds before accounting for cleanup. A later retry that resets the budget extends it again.

Instead, calculate a **deadline**, an absolute point on the event loop's monotonic clock, once at request entry. Pass that same point to later stages. A monotonic clock measures forward progress independently of wall-clock adjustments; loop.time provides the clock used by timeout_at in this runtime.

```python
# Partial request-entry pattern; owner implementation follows below.
loop = asyncio.get_running_loop()
deadline = loop.time() + 2.0
job = owner.start(operation_factory, deadline=deadline)
answer = await owner.result(job, deadline=deadline)
```

After the illustrative 0.6-second preparation, approximately 1.4 seconds remains because the deadline has not moved. The numbers explain the arithmetic; they are not a benchmark or a promise of precise scheduling. An already exhausted budget should reject new work before calling its factory. Do not create an expensive operation and hope an immediately expired timeout will undo that start.

Use this deadline only within its compatible local clock domain. A remote service cannot interpret an arbitrary loop.time value from another process. Propagating a network budget requires an explicit protocol and clock/remaining-time policy. Local expiry also does not guarantee that remote work is cancelled or that prior side effects disappear.

**Small variation:** preparation now consumes the entire two seconds. What should start do?

**Answer:** reject before invoking the operation factory. A cancelled task that never began cannot run cleanup inside its coroutine body; avoiding the acquisition in the first place is clearer than depending on such cleanup.

## 2.6.2.3 Decide which cancellation crosses which boundary

awaiting a task directly lets cancellation of the waiting task propagate into that await. In the request we want more explicit control: the request may stop waiting, but the job must remain tracked until it settles. asyncio.shield lets us await the job without automatically forwarding the waiter's cancellation into it.

Shielding does not stop the request from receiving CancelledError. Nor does it retain an owner for the job or prevent someone else from cancelling the job directly. We will retain the job in an application-owned set, and explicitly request its cancellation when the request expires or is cancelled.

```text
request timeout scope -> cancels request's wait
                              |
                              v
                         request reports expiry
                              |
                              v
owner retains job -> asks it to cancel -> waits for settlement
```

The owner may wait later at application shutdown, rather than inside the request's response path. Until settlement, the job remains in the active set and consumes a slot. The set therefore records live obligations, not just requests that are still awaiting answers.

There are three different failures to preserve. The request's own deadline can expire; its caller can cancel it; or the operation can raise its own TimeoutError. A broad `except TimeoutError: return "request timed out"` cannot tell them apart. CancelledError is a BaseException subclass, so an ordinary except Exception also does not catch it.

Our result method uses a timeout scope around the shielded wait. Outside that scope, it checks whether this particular scope expired before translating to RequestExpired. If an operation raises TimeoutError while the scope has not expired, the original exception propagates unchanged. External cancellation remains CancelledError. This reasoning depends on this controlled wrapper and its normal asyncio task behavior; expired is not a universal decoder for arbitrary nested/grouped exceptions.

## 2.6.2.4 Retain the job without repeatedly interrupting its cleanup

The request expiry path asks the job to cancel and immediately leaves. Later, application shutdown will also see that active job. Calling cancel again while it awaits cleanup could interrupt the cleanup we are trying to finish, as 2.5.4 demonstrated.

For this cooperative owner, request cancellation only if the job is unfinished and has no outstanding cancellation request. Task.cancelling reports the number of cancellation requests minus uncancel calls; it is not a completion flag. This check avoids our own request and shutdown paths deliberately issuing a second cancellation. It cannot prevent an external caller from cancelling the task, and work that suppresses cancellation violates this example's cooperation assumption.

```python
# Partial helper; the complete version is part of JobOwner below.
if not job.done() and job.cancelling() == 0:
    job.cancel()
```

The important change is not stronger shielding. It is that a stable owner can say, “this job is still using my capacity, and I will observe its end.” A done callback removes completed jobs from the active set and retrieves any exception. Retrieving a late exception prevents leaving it unobserved; it does not turn a failed job into success.

We retain failure counts and the last failure's class name instead of an unbounded collection of exception/traceback objects. That is a small bounded diagnostic policy for this lesson, not a complete incident-reporting system. An actual service should route suitable sanitized failure evidence into its operational reporting, as discussed in [2.5.3](QA-2.5.3-configuration-and-logging.md#topic-2-5-3).

## 2.6.2.5 Complete request/job owner

Save job_owner.py in a fresh scratch directory. Construct and use this owner in one running event loop; its start method performs admission and registration without awaiting. It is not thread-safe and does not coordinate service processes. Operation factories must be ordinary zero-argument async callables returning coroutines, without reentrant submission or a custom eager task factory.

```python file=job_owner.py
import asyncio


class NoCapacity(Exception):
    pass


class RequestExpired(TimeoutError):
    pass


class JobOwner:
    def __init__(self, capacity=1):
        if type(capacity) is not int or capacity <= 0:
            raise ValueError("capacity must be a positive integer")
        self._loop = asyncio.get_running_loop()
        self._capacity = capacity
        self._active = set()
        self._closing = False
        self.failed = 0
        self.last_failure_type = None

    @property
    def active(self):
        return len(self._active)

    def _check_loop(self):
        if asyncio.get_running_loop() is not self._loop:
            raise RuntimeError("owner belongs to another loop")

    def start(self, operation_factory, *, deadline=None):
        self._check_loop()
        if self._closing:
            raise RuntimeError("owner is closing")
        if deadline is not None and deadline <= self._loop.time():
            raise RequestExpired("request budget exhausted before admission")
        if self.active >= self._capacity:
            raise NoCapacity("jobs still occupy processing capacity")
        job = asyncio.create_task(operation_factory())
        self._active.add(job)
        job.add_done_callback(self._observe)
        return job

    def _observe(self, job):
        if job not in self._active:
            return
        self._active.remove(job)
        if not job.cancelled():
            error = job.exception()
            if error is not None:
                self.failed += 1
                self.last_failure_type = type(error).__name__

    @staticmethod
    def _cancel_once(job):
        if not job.done() and job.cancelling() == 0:
            job.cancel()

    async def result(self, job, *, deadline=None):
        self._check_loop()
        scope = asyncio.timeout_at(deadline)
        try:
            async with scope:
                return await asyncio.shield(job)
        except TimeoutError as error:
            if scope.expired():
                self._cancel_once(job)
                raise RequestExpired("request deadline expired") from error
            raise
        except asyncio.CancelledError:
            self._cancel_once(job)
            raise

    async def aclose(self):
        self._check_loop()
        self._closing = True
        jobs = tuple(self._active)
        for job in jobs:
            self._cancel_once(job)
        if jobs:
            await asyncio.gather(*jobs, return_exceptions=True)
            for job in jobs:
                self._observe(job)
```

start calls the factory only after the admission checks. create_task schedules the coroutine; the set then retains it and the callback defines when its slot is released. Under the stated default task factory, no task body runs between these synchronous statements. Passing an already-created coroutine would be the wrong interface: a rejected submission could leave it unawaited, and any earlier acquisition would already have happened.

result accepts task handles returned by this owner; it is not a generic task-adoption API. A job that has already completed can supply its result immediately, even near an expired deadline, because timeout_at is cooperative rather than an instantaneous hard gate. start performs the explicit pre-admission expiry check; the result wait handles expiry while suspended. Do not interpret this helper as a strict wall-clock cutoff on already available results.

aclose first stops new admissions, asks unfinished uncancelled jobs to stop, then awaits their outcomes. gather with return_exceptions=True settles the group without turning one job failure into an early exit that abandons another job. _observe is idempotent for a job already removed by its done callback. A callback may run slightly after the task becomes done, so occupancy is briefly conservative, never permission to admit too early.

The policy for late failure is explicit: result propagates a job failure to a waiting caller; aclose retrieves remaining outcomes and updates diagnostics rather than raising those job failures anew. The shutdown caller must inspect/report failed outcomes according to its policy. No job error is being asserted to be a successful operation simply because aclose returns.

**Try it:** why not clear the active set as soon as aclose starts?

**Answer:** the set would no longer represent live obligations, and a cancelled shutdown could lose the owner's references to unfinished jobs. Keep each job tracked until its own terminal state has been observed.

## 2.6.2.6 Give the experiment independent work and cleanup gates

The controlled operation below makes the distinction visible. started means work was entered. finish_work permits a normal result. cleanup_started means the finally block began. finish_cleanup permits it to settle. Setting cleanup_failure makes that final phase raise a controlled exception instead of reporting clean release.

```python file=controlled_job.py
import asyncio


class ControlledJob:
    def __init__(self, *, cleanup_failure=None):
        self.started = asyncio.Event()
        self.finish_work = asyncio.Event()
        self.cleanup_started = asyncio.Event()
        self.finish_cleanup = asyncio.Event()
        self.cleanup_failure = cleanup_failure
        self.events = []

    async def run(self):
        self.events.append("work started")
        self.started.set()
        try:
            await self.finish_work.wait()
            return "summary"
        finally:
            self.events.append("cleanup started")
            self.cleanup_started.set()
            await self.finish_cleanup.wait()
            if self.cleanup_failure is not None:
                raise self.cleanup_failure
            self.events.append("cleanup finished")
```

For the expiry experiment, start this job, wait for started, and then await result with a short future deadline. The timer cancels the request's suspended shielded wait. result reports RequestExpired and asks the job to cancel; the job enters cleanup, which is still blocked on finish_cleanup. A new submission must be rejected while active remains one.

When finish_cleanup opens, the task finishes unwinding cancellation and the owner observes it. Only then does active become zero. If cleanup instead raises OSError, the request's earlier expiry response does not change retroactively; the owner records a late failed outcome for reporting. This is why abandoning a shielded job is more than a memory-leak risk: it can hide a real cleanup failure.

The deadline test uses a small real timer solely to trigger cancellation. It asserts lifecycle states, not elapsed-time bounds. Events supply the causal evidence that a timeout reached the request while cleanup remained outstanding.

## 2.6.2.7 Appendix: verify propagation and retained obligations

Save test_job_owner.py beside the two modules. An independent two-second timeout guards each test's event handshakes and scenario so a broken signal fails instead of hanging the suite. This is still cooperative asyncio cancellation, not protection against a blocked interpreter thread or noncooperative native call.

```python file=test_job_owner.py
import asyncio
import pytest
from controlled_job import ControlledJob
from job_owner import JobOwner, NoCapacity, RequestExpired


def run(scenario):
    async def guarded():
        async with asyncio.timeout(2):
            await scenario()
    asyncio.run(guarded(), debug=True)


def test_normal_result_waits_for_cleanup():
    async def scenario():
        owner, work = JobOwner(), ControlledJob()
        job = owner.start(work.run)
        try:
            await work.started.wait()
            work.finish_work.set()
            await work.cleanup_started.wait()
            assert owner.active == 1 and not job.done()
            work.finish_cleanup.set()
            assert await owner.result(job) == "summary"
        finally:
            work.finish_cleanup.set()
            await owner.aclose()
        assert owner.active == 0 and owner.failed == 0
    run(scenario)


def test_expiry_keeps_capacity_until_cleanup_finishes():
    async def scenario():
        owner, work = JobOwner(), ControlledJob()
        job = owner.start(work.run)
        try:
            await work.started.wait()
            deadline = asyncio.get_running_loop().time() + 0.01
            with pytest.raises(RequestExpired):
                await owner.result(job, deadline=deadline)
            await work.cleanup_started.wait()
            assert owner.active == 1 and not job.done()
            with pytest.raises(NoCapacity):
                owner.start(work.run)
            work.finish_cleanup.set()
        finally:
            work.finish_cleanup.set()
            await owner.aclose()
        assert job.cancelled() and owner.active == 0
        assert work.events == ["work started", "cleanup started", "cleanup finished"]
    run(scenario)


def test_external_request_cancel_is_not_relabelled_as_timeout():
    async def scenario():
        owner, work = JobOwner(), ControlledJob()
        job = owner.start(work.run)
        request = asyncio.create_task(owner.result(job))
        try:
            await work.started.wait()
            request.cancel()
            with pytest.raises(asyncio.CancelledError):
                await request
            await work.cleanup_started.wait()
            assert owner.active == 1 and not job.done()
        finally:
            work.finish_cleanup.set()
            await owner.aclose()
            await asyncio.gather(request, return_exceptions=True)
        assert owner.active == 0
    run(scenario)


def test_operation_timeout_error_keeps_its_identity():
    async def scenario():
        owner = JobOwner()
        failure = TimeoutError("controlled dependency timeout")
        async def operation():
            raise failure
        job = owner.start(operation)
        try:
            with pytest.raises(TimeoutError) as caught:
                await owner.result(job, deadline=asyncio.get_running_loop().time() + 1)
            assert caught.value is failure
            assert not isinstance(caught.value, RequestExpired)
        finally:
            await owner.aclose()
        assert owner.failed == 1 and owner.last_failure_type == "TimeoutError"
    run(scenario)


def test_late_cleanup_failure_is_observed_after_request_expiry():
    async def scenario():
        owner = JobOwner()
        work = ControlledJob(cleanup_failure=OSError("controlled close failure"))
        job = owner.start(work.run)
        try:
            await work.started.wait()
            with pytest.raises(RequestExpired):
                await owner.result(job, deadline=asyncio.get_running_loop().time() + 0.01)
            await work.cleanup_started.wait()
            assert owner.active == 1
        finally:
            work.finish_cleanup.set()
            await owner.aclose()
        assert not job.cancelled()
        assert isinstance(job.exception(), OSError)
        assert owner.active == 0
        assert owner.failed == 1 and owner.last_failure_type == "OSError"
    run(scenario)


def test_shutdown_does_not_issue_second_cancellation_during_cleanup():
    async def scenario():
        owner, work = JobOwner(), ControlledJob()
        job = owner.start(work.run)
        await work.started.wait()
        with pytest.raises(RequestExpired):
            await owner.result(job, deadline=asyncio.get_running_loop().time() + 0.01)
        await work.cleanup_started.wait()
        shutdown = asyncio.create_task(owner.aclose())
        try:
            await asyncio.sleep(0)
            assert not shutdown.done() and not job.done()
            assert job.cancelling() == 1
            with pytest.raises(RuntimeError, match="closing"):
                owner.start(work.run)
        finally:
            work.finish_cleanup.set()
            await shutdown
        assert "cleanup finished" in work.events and owner.active == 0
    run(scenario)


def test_exhausted_budget_does_not_call_factory():
    async def scenario():
        owner = JobOwner()
        calls = []
        def factory():
            calls.append("created")
            raise AssertionError("expired work must not be constructed")
        with pytest.raises(RequestExpired):
            owner.start(factory, deadline=asyncio.get_running_loop().time() - 1)
        assert calls == [] and owner.active == 0
        await owner.aclose()
    run(scenario)


def test_cancel_before_job_body_starts_is_still_accounted_for():
    async def scenario():
        owner = JobOwner()
        entered = []
        async def operation():
            entered.append("entered")
        job = owner.start(operation)
        await owner.aclose()
        assert job.cancelled() and entered == []
        assert owner.active == 0
    run(scenario)
```

```bash
python3 -m venv .venv
.venv/bin/python -m pip install pytest==9.0.2
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest -q
```

Expected result: eight passing cases with asyncio debug enabled. The shutdown test uses sleep(0) to yield one scheduling turn to the explicitly created shutdown task, not to guess an elapsed duration. It then inspects closing admission and outstanding cleanup directly. The already-expired admission test and pre-start cancellation test verify that cleanup is not assumed to run in a coroutine that never began.

## 2.6.2.8 The request can finish before its obligation does

Our service can now stop a request's wait without pretending the job has stopped. The price is real: cleanup continues to occupy capacity, shutdown may wait beyond the original request budget, and late failure needs reporting after the request is gone. If cleanup never cooperates, this owner can wait indefinitely; wrapping aclose in another timeout requests cancellation but does not create a hard-kill guarantee.

This owner is intentionally not an interruption-proof shutdown supervisor. A fresh cancellation directed at aclose while it gathers can propagate into its awaited group and interrupt cleanup. It must run in a controlled application-shutdown scope; repeated cancellation, process death, external task mutation, and noncooperative work need a stronger application-specific recovery policy. For ordinary request-scoped child work that can be settled before returning, TaskGroup or direct structured awaiting is often simpler than this detached-wait policy.

For remote model jobs or writes, local task settlement is still not proof of remote rollback, stopped billing, or released remote capacity. If remote work can outlive its transport, the reservation/reconciliation policy must represent that uncertainty instead of immediately treating a closed local task as a global free slot.

**Independent exercise:** a retry layer receives a two-second budget, waits until 1.8 seconds has elapsed, then starts a retry with a fresh two-second timeout. The request returns while cleanup is pending, and its finally releases the slot. Identify the two broken accounting rules and propose a corrected ownership path.

**Solution:** the retry reset extends the caller's budget instead of consuming the original deadline. Pass the original deadline and reject new attempts when no time remains. The finally releases request-local waiting state, but unfinished job cleanup still needs capacity. Either settle the job before returning, accepting longer response latency, or keep it in an explicitly retained owner that holds capacity until its tracked obligation settles and reports late failures. Neither path can infer a remote outcome from a local timeout alone.

A timeout ends an expectation of timely progress; it does not erase the work already owned. Preserve that ownership through cleanup, and deadline propagation becomes a policy you can explain rather than a chain of exceptions that happens to return quickly.

## Sources

- Python Software Foundation, [Python 3.13: Coroutines and Tasks, timeouts](https://docs.python.org/3.13/library/asyncio-task.html#timeouts). Supports timeout_at, expiry inspection, cancellation translation, and cooperative timing; the lesson tests operation versus wrapper timeout behavior.
- Python Software Foundation, [Python 3.13: Shielding from cancellation](https://docs.python.org/3.13/library/asyncio-task.html#shielding-from-cancellation) and [Task objects](https://docs.python.org/3.13/library/asyncio-task.html#task-object). Support shielded awaits, retained task references, cancel/cancelling/done behavior, and outcome inspection. No protection from every external cancellation is claimed.
- Python Software Foundation, [Python 3.13: asyncio exceptions](https://docs.python.org/3.13/library/asyncio-exceptions.html). Supports CancelledError's BaseException inheritance and the distinction from built-in TimeoutError.
- Python Software Foundation, [Python 3.13: loop.time](https://docs.python.org/3.13/library/asyncio-eventloop.html#asyncio.loop.time). Supports a local monotonic deadline clock; remote deadline propagation is explicitly outside the experiment.

Verification: executed on Linux with CPython 3.13.11 and pytest 9.0.2, with unrelated plugin auto-loading disabled and asyncio debug enabled. All 8 focused cases passed; collection confirmed the expected scenarios. Tests checked normal cleanup settlement, capacity retained after request expiry, external cancellation propagation, dependency TimeoutError identity, observed late cleanup failure, shutdown avoiding its own second cancellation, pre-admission budget rejection, and cancellation before a job body starts. Timer-triggered tests assert lifecycle states rather than elapsed-time ceilings. All 5 primary reference URLs and applicable fragments, local links/anchors, numbering, ASCII diagram widths, whitespace, and README linkage were checked. Earlier lessons and study checkboxes remain unchanged. Noncooperative work, external/repeated cancellation of shutdown, custom task factories, real remote effects, and process-failure recovery were not exercised or claimed as verified.

Verified on: 2026-12-10
