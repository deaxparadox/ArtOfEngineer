<a id="topic-9-1-5"></a>
# 9.1.5 Lake, warehouse, and lakehouse

The shift dashboard has a reliable site count. Now the support team wants to examine approved scanner diagnostic files around missing scans. The report is a table, so the first proposal is to convert every diagnostic file into rows and load them into the same system. The files contain device-specific fields that change with firmware. Acme needs somewhere to retain the approved files while keeping the dashboard's site and time definitions stable.

## 9.1.5.1 Give reports and files useful homes

A **data warehouse** is an analytical data system organized around managed tables and queries. Acme can publish a table of dispatch events with a defined representation for time and site, plus a table containing a published count per site and interval. A warehouse gives people a common place to query the data. What makes the figures comparable is the team's agreement on what constitutes a dispatch, which rows qualify, and when the figures refresh. Storing a table in a warehouse is only one part of that work. Warehouse engines differ in how they handle storage, compute, and files.

A **data lake** is a repository for data in file or object form, often with data accessed by multiple compute tools. Object storage holds each object as bytes with an address or key. Acme can keep permitted diagnostic files as they arrived, alongside processed dispatch data saved in a format such as **Parquet**, which stores values from the same column together within a file. A notebook can inspect the diagnostics while an analytical engine reads a few columns of the event data. Different tools can work from the same storage if they can read the formats and have permission to do so.

That flexibility creates obligations. Someone still has to say which files are authoritative, how long they survive, what each field means, and who can read them. Validated tables can live in a lake, and a warehouse can accept raw or flexible data. The warehouse and lake labels describe the organizing approach rather than a rule about which data types may enter.

| Acme's question | Warehouse-oriented answer | Lake-oriented answer |
| --- | --- | --- |
| Where do analysts get the site count? | Query a published table with managed access | Query through an engine that can read and interpret the curated data |
| Where do device diagnostics go? | Model needed fields, or use file and flexible-type support where available | Keep approved files in source form and parse them as needed |
| What work remains with either choice? | Define the measure, owners, access, and refresh | Define file ownership, discovery, access, and the measure consumers use |

## 9.1.5.2 Make a set of files behave like a table

Acme could publish the report separately in a warehouse and leave the source files in a lake. That works, but now there are two systems to keep aligned. Suppose the team instead wants both its SQL dashboard and a diagnostic notebook to read the same curated dispatch table on object storage.

At first the table is a directory of Parquet files. A correction puts `a-new.parquet` into the directory and then removes `a-old.parquet`. A reader that lists the directory between those operations sees both files and can double-count their shared events. Deleting the old file first gives readers a period in which they can see neither. The ability to write a well-formed individual file does not make a multi-file table change atomic.

A **lakehouse** applies warehouse-style table management on data lake storage so compatible engines can work with shared tables. In the Apache Iceberg table format, a table's **metadata** describes its schema and tracks **snapshots**, which identify the file set for each committed table state. A writer prepares new files and metadata, then atomically changes the pointer to the current metadata. An **atomic** change is visible as a single step. With a catalog that supplies the required commit operation, readers that resolve the table through its metadata use a committed snapshot.

```text
Snapshot 41 -> a-old.parquet + b.parquet
Snapshot 42 -> a-new.parquet + b.parquet

Commit: current snapshot pointer moves from 41 to 42
```

Here a **catalog** helps engines locate a named table and its current metadata. A reader already pinned to snapshot 41 can keep reading its files while they remain retained. A new reader can open snapshot 42 after the commit. Listing all objects under the table's prefix bypasses that selection and can read both versions. Parquet determines how a file holds columns. Iceberg metadata determines which files make up the table seen by a compatible reader.

## 9.1.5.3 Account for the work that remains

In Acme's example a lakehouse can avoid a wholesale copy of the curated events for each compatible engine. It still needs someone to manage the catalog, control access to files as well as tables, and maintain compatible engine and table-format versions. Many tiny per-scan files can make planning and opening files expensive. **Compaction** combines small files into larger ones while preserving the table's logical records. Snapshot and file retention also matter, since an old snapshot can keep an old version of a file reachable. The table's snapshot boundary solves the partial-publication problem for that table. A report that reads several tables still needs a strategy for selecting consistent versions across them.

For Acme's initial dashboard, a managed warehouse plus approved diagnostic files could meet every requirement with familiar tools. Shared access to the same curated tables becomes more valuable when several teams regularly need both file-based workflows and SQL analytics. Compare the work of synchronizing duplicate copies with the work of maintaining shared tables, using the actual freshness and access requirements.

## 9.1.5.4 Try it yourself

Both report engines can open Parquet files. One reads Acme's Iceberg table through its catalog. The other lists objects and opens every Parquet file under the table path. Will they necessarily agree just after the correction in the diagram?

<details>
<summary>Worked answer</summary>

The first engine selects the files from one committed snapshot. The second engine can see `a-old.parquet`, `a-new.parquet`, and `b.parquet` together while both snapshots remain retained. They can disagree even though both parse the Parquet correctly. The second engine needs compatible table-format support or an export of a specific published version.

</details>

A committed table tells the reader which files belong together. The pipeline still has to tell the reader which rows arrived, which were validated, and which represent a published measure. [9.1.6 Medallion architecture](QA-9.1.6-medallion-architecture.md#topic-9-1-6)

## Sources

- [Armbrust et al., Lakehouse: A New Generation of Open Platforms that Unify Data Warehousing and Advanced Analytics](https://www.databricks.com/wp-content/uploads/2020/12/cidr_lakehouse.pdf). Sections 2 and 3 describe the warehouse/lake split and the proposed management layer over open files. CIDR 2021.
- [Apache Iceberg table specification, Optimistic Concurrency](https://iceberg.apache.org/spec/#optimistic-concurrency). Specifies the snapshot and metadata change used in the file replacement example.
- [Apache Parquet overview](https://parquet.apache.org/docs/overview/). Identifies Parquet as a column-oriented file format for efficient analytical access.

Verified on: 2026-12-29
