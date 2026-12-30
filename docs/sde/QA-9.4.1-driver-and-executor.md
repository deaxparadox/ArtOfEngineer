<a id="topic-9-4-1"></a>
# 9.4.1 Driver and executor

Acme's monthly dispatch archive has grown beyond the size of a convenient pandas run. The team can rent several machines for the morning report. The first question is what those machines should do. Sending the whole archive to each one would repeat all the work. Sending everything to the notebook would leave the other machines idle. Spark gives the application a coordinator and a way to assign parts of the computation to workers.

## 9.4.1.1 Decide what belongs at the coordinator

In a Spark application, the **driver** runs the main program and coordinates execution. In PySpark, Python sends Spark operations to a Java Virtual Machine (JVM), the runtime used by the Spark engine. The driver's Spark context talks to a **cluster manager**, which allocates processes and resources for applications. An **executor** is a process assigned to the application on a worker machine. It runs tasks and can hold data used by later tasks. For operations that execute Python functions, Spark can run those functions in Python worker processes alongside the executor's JVM.

A **partition** is a piece of the data that can be handed to a task. A **task** is one unit of scheduled work, usually operating on one partition in a given stage. A stage is a set of tasks that can execute the same step on their partitions. One executor can run many tasks over its lifetime, and it can run some concurrently if its resources permit.

```text
Driver -> cluster manager -> resources for executors
Driver -> tasks -> executor processes -> partition work
Driver <- selected results and task status <- executors
```

For Acme, the driver decides which time window and columns the report needs. Executors can handle the assigned partitions of dispatches. The driver only needs the final site counts, so the work can stay close to the data until there is a small result to return.

## 9.4.1.2 Follow four dispatches through two tasks

In the runnable example, the driver starts from the four validated dispatch IDs in [9.3.1 pandas](QA-9.3.1-pandas.md#topic-9-3-1). The records fit in a Python list here so we can see exactly how they are divided. `parallelize(events, 2)` constructs a partitioned collection from that list. Spark calls this collection an **RDD**, or resilient distributed dataset. For larger inputs, the starting collection would normally come from a dataset the tasks can read without first loading every record into the driver's Python process.

```python
def inspect_partition(events):
    context = TaskContext.get()
    event_ids = tuple(event_id for event_id, _site in events)
    yield context.partitionId(), os.getpid(), event_ids
```

`mapPartitions` supplies the function with an iterator for one partition. `TaskContext.get()` retrieves the context for the running Spark task, and `os.getpid()` returns the Python process ID. The function yields one small report. In this fixture, partition 0 yields IDs `e1` and `e2`, and partition 1 yields `e3` and `e8`. The driver receives those two reports with `collect()`.

Run [trace_dispatch_tasks.py](code/9.4.1/trace_dispatch_tasks.py) with `python code/9.4.1/trace_dispatch_tasks.py` after installing the dependencies in the [9.4 setup guide](code/README.md#run-9-4). The examples use Python 3.13.11, PySpark 4.1.1, and OpenJDK 21. The actual run observed distinct Python worker process IDs from the driver's Python process ID. The process IDs vary each run. The `SparkSession` in the complete program is the entry point to Spark. The surrounding `with` block stops it on exit. In `local[2]`, one JVM on the local machine handles scheduling and runs tasks on up to two Spark task threads. The reported process IDs belong to the Python workers running the Python function.

## 9.4.1.3 Keep data movement deliberate

The tuple of event IDs is safe here because it holds two entries. For a real report, a partition function might yield a few aggregates instead. Calling `collect` on all events would serialize the result and bring it into driver memory. Size the driver for the results it receives. Executor memory serves the distributed tasks. Limit the collected result to data the driver can handle, or write large outputs from Spark to storage.

Suppose Acme puts a Python counter in the driver and increments it inside the task function. Spark sends the function and the values it captures for task execution. A task in a Python worker changes its own state. Its increment does not update the driver's counter, and a task may be attempted again after a failure. Returning records to a Spark reduction lets the engine combine the logical task outputs. An external side effect, such as writing a custom receipt from inside a task, needs its own retry policy.

## 9.4.1.4 Try it yourself

Acme has 24 readable input partitions and two executors. An engineer says that adding two executors means Spark will create twice as many input tasks. What actually changes?

<details>
<summary>Worked answer</summary>

The stage has 24 partition tasks if the input layout stays the same. More executors can supply more places to run those tasks concurrently, subject to allocated cores and other work. There may still be several waves of tasks. A new input partitioning could change the task count. A repeatedly failing task could also have several attempts while still representing the same partition.

</details>

The driver coordinates work once Spark has something to execute. The operations that describe the requested data can accumulate before that moment. [9.4.2 Lazy evaluation](QA-9.4.2-lazy-evaluation.md#topic-9-4-2)

## 9.4.1.5 Complete runnable example

```python file=trace_dispatch_tasks.py
import os

from pyspark import TaskContext
from pyspark.sql import SparkSession


def inspect_partition(events):
    context = TaskContext.get()
    event_ids = tuple(event_id for event_id, _site in events)
    yield context.partitionId(), os.getpid(), event_ids


def main():
    with (
        SparkSession.builder.master("local[2]")
        .appName("Acme task boundaries")
        .config("spark.ui.enabled", "false")
        .config("spark.driver.host", "127.0.0.1")
        .config("spark.driver.bindAddress", "127.0.0.1")
        .getOrCreate()
    ) as spark:
        driver_pid = os.getpid()
        events = [("e1", "A"), ("e2", "B"), ("e3", "A"), ("e8", "B")]
        partitions = spark.sparkContext.parallelize(events, 2)
        reports = sorted(partitions.mapPartitions(inspect_partition).collect())

        assert [(part, ids) for part, _, ids in reports] == [
            (0, ("e1", "e2")),
            (1, ("e3", "e8")),
        ]
        assert all(pid != driver_pid for _, pid, _ in reports)
        print("Driver Python process:", driver_pid)
        for partition, pid, event_ids in reports:
            print("Partition", partition, "| Python worker", pid, "| events", event_ids)


if __name__ == "__main__":
    main()
```

## Sources

- [Apache Spark 4.1.1 Cluster Mode Overview](https://spark.apache.org/docs/4.1.1/cluster-overview.html). Defines the driver, cluster manager, executors, jobs, stages, and tasks.
- [Apache Spark 4.1.1 Submitting Applications](https://spark.apache.org/docs/4.1.1/submitting-applications.html#master-urls). Defines `local[K]` as local execution with K worker threads.
- [Apache Spark 4.1.1 RDD Programming Guide, Understanding closures](https://spark.apache.org/docs/4.1.1/rdd-programming-guide.html#understanding-closures). Explains task-side copies and their relation to the driver's state.
- [PySpark 4.1.1 TaskContext](https://spark.apache.org/docs/4.1.1/api/python/reference/api/pyspark.TaskContext.html). Documents task and partition information inside running tasks.

Verified on: 2026-12-30
