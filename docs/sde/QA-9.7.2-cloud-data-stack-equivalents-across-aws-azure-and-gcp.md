<a id="topic-9-7-2"></a>
# 9.7.2 Cloud data stack equivalents across AWS, Azure, and GCP

Acme is moving its dispatch pipeline to a cloud account. Operations still needs a provisional view during the shift, and finance still needs a reproducible daily report. Three proposed architectures use different product names. The useful comparison starts with what happens to `e3`, the Site A dispatch that occurred at 09:07 and reached the pipeline at 09:12.

## 9.7.2.1 Give each service a responsibility

Acme needs somewhere to accept events, somewhere to retain the approved inputs, and somewhere to run the calculations. The systems that coordinate the rebuild and serve the result have their own jobs. These responsibilities can live in several services or overlap inside one service.

```text
Scanner -> event intake -> live window update
                |
                v
         archived input -> scheduled rebuild -> report
```

The lower path gives Acme an independent way to repair a report after live window state expires. A rebuild selects a sealed input manifest for a historical day and checks the result before publication, as in [9.5.3 Backfills](QA-9.5.3-backfills.md#topic-9-5-3). The live updater can publish an earlier result while the archive retains what later correction needs. The **sink** is the destination that receives the processor's output. Its write and commit rules determine how a corrected report replaces the prior one.

The table shows representative options in Amazon Web Services (AWS), Microsoft Azure, and Google Cloud Platform (GCP). Each row compares a job in Acme's design. Products in the same row can have different APIs, operating models, and execution semantics.

| Job | AWS | Azure | Google Cloud |
| --- | --- | --- | --- |
| Accept a feed of events | Amazon Kinesis Data Streams or Amazon Managed Streaming for Apache Kafka (MSK) | Azure Event Hubs, including its Kafka protocol endpoint | Pub/Sub or Managed Service for Apache Kafka |
| Retain approved exports and Parquet | Amazon S3 | Azure Data Lake Storage, built on Azure Blob Storage | Cloud Storage |
| Process the live window | Amazon Managed Service for Apache Flink | Azure Stream Analytics | Dataflow running an Apache Beam pipeline |
| Rebuild a day with Spark | AWS Glue Spark jobs | Azure Databricks compute | Managed Service for Apache Spark |
| Schedule and monitor the daily workflow | Amazon Managed Workflows for Apache Airflow (MWAA) | Azure Data Factory pipelines | Managed Service for Apache Airflow |
| Serve analytical SQL reports | Amazon Redshift | Azure Synapse Analytics dedicated SQL pool | BigQuery |

Older Google Cloud material may refer to Dataproc for managed Spark clusters and Cloud Composer for managed Airflow. The corresponding product documentation now uses the names in the table. Azure Data Factory fills the scheduling role using its own pipeline model, so a Python Airflow DAG from [9.5.1](QA-9.5.1-airflow-dags.md#topic-9-5-1) would need to be translated to Data Factory activities or deployed on an Airflow runtime. Managed Airflow environments can host DAGs, with the deployed version, provider packages, and access settings checked for each environment.

## 9.7.2.2 Match the intake service to how the consumer resumes

If the team wants to preserve existing Kafka producers and consumers, Amazon MSK and Google's Managed Service for Apache Kafka run Apache Kafka. Event Hubs exposes a Kafka protocol endpoint to compatible clients while the underlying service is Event Hubs. Acme should check the client operations and features it needs, including group behavior and transactions for the selected tier, before treating an existing application as portable. [9.7.1 Kafka basics](QA-9.7.1-kafka-basics.md#topic-9-7-1)

Kinesis Data Streams and Pub/Sub can also occupy the intake role. A **shard** is a subdivision of a Kinesis stream. Kinesis assigns sequence numbers to its records, and a stream consumer resumes from a position in each shard. The position and checkpoint handling belong to that consumer's API and framework. With Pub/Sub, a **subscription** tracks delivery for a reader, and subscribers **acknowledge** messages to mark them complete. Acme can arrange independent subscriptions for audit and reports, and can configure retention and seek for supported replay. Where ordering matters, Pub/Sub can deliver in order for the same key with ordering enabled on the subscription and publishes for that key in the same region.

The handoff to Acme's report sink remains important. For example, Pub/Sub exactly-once delivery for eligible pull subscriptions controls redelivery of a message after a successful acknowledgement, within the documented regional scope. If the process writes the report and fails before acknowledgement, the destination needs to recognize the repeat. A new publish of the same dispatch can also have a different message ID. Preserve Acme's event ID across a broker migration so the report can enforce the invariant taught in [9.6.2 Exactly-once vs at-least-once processing](QA-9.6.2-exactly-once-vs-at-least-once-processing.md#topic-9-6-2).

## 9.7.2.3 Follow the same late event through each architecture

One AWS design lets MSK retain the incoming dispatches while a Flink application computes early counts. An archive writer retains approved events in S3 for rebuilds. MWAA can coordinate a Glue Spark job that reads the chosen input revision and prepares the corrected report for Redshift. One Azure design uses Event Hubs for intake, Stream Analytics for the live window, and Data Lake Storage for the archive. A Data Factory pipeline can coordinate a Databricks rebuild and a load into a Synapse SQL pool. On Google Cloud, Dataflow can process the live stream from Pub/Sub. Cloud Storage can retain the approved inputs, Managed Airflow can coordinate the Spark rebuild, and BigQuery can hold the published report.

The processors give Acme different ways to express the event-time and late-data policy from [9.6.1](QA-9.6.1-late-arriving-data.md#topic-9-6-1). An acceptance check for all three designs uses the same first three dispatches from the late-data example, `e1`, `e2`, and `e3`. The first count shows A=1 and B=1. When `e3` arrives, the corrected result for the original window shows A=2 and B=1. Replaying `e3` should preserve that count. If the live processor has already expired the window, the historical rebuild needs to recover it from a sealed source. The service lists above describe design candidates. They were compared using provider documentation, and there are no deployed measurements for Acme.

The cost comparison starts with workload measurements. Acme needs to know peak arrival rate, required retention, frequency of reruns, and how much data each report scans. Long-lived stream processing, object retention, data transfer, batch rebuilds, and repeated SQL reads all draw on different resources. A short live retention period can reduce the amount of broker history to keep while increasing reliance on the archive. The regional setup, runtime versions, connector capabilities, and recovery behavior should be part of the design comparison before choosing an account or tier.

## 9.7.2.4 Try it yourself

Acme replaces a Kafka topic that kept enough history for a 36-hour outage with a Pub/Sub design that retains just 24 hours of replayable history. It keeps a seven-day archive of the full approved event feed. After a 36-hour outage, how should the team recover its daily report, and which identity should survive the migration?

<details>
<summary>Worked answer</summary>

The intake service only has the latest 24 hours in this scenario, so part of the missed range needs the archive. Choose a fixed archive boundary covering the missing part, and use a deliberate handoff or overlap when catch-up joins the live stream. Acme's stable event ID lets its destination recognize repeats in the overlap. The teams need to verify coverage and publish a corrected version for each affected interval. Copying a Kafka offset to a Pub/Sub subscription would leave the actual recovery boundary unspecified.

</details>

Choose the cloud services by the recovery and publication guarantees the report needs. With those written down, Acme can change the components and still test the same report behavior.

## Sources

- AWS event intake. [Amazon MSK Developer Guide](https://docs.aws.amazon.com/msk/latest/developerguide/what-is-msk.html) and [Kinesis Data Streams terminology](https://docs.aws.amazon.com/streams/latest/dev/key-concepts.html) describe managed Kafka and shard-based streaming.
- AWS storage, execution, and serving. [Amazon S3](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html), [Managed Service for Apache Flink](https://docs.aws.amazon.com/managed-flink/latest/java/what-is.html), [AWS Glue Spark jobs](https://docs.aws.amazon.com/glue/latest/dg/add-job.html), [Amazon MWAA](https://docs.aws.amazon.com/mwaa/latest/userguide/what-is-mwaa.html), and [Amazon Redshift](https://docs.aws.amazon.com/redshift/latest/mgmt/welcome.html) document the roles in the AWS design.
- Microsoft Azure event intake. [Event Hubs for Apache Kafka](https://learn.microsoft.com/en-us/azure/event-hubs/azure-event-hubs-apache-kafka-overview) and [Event Hubs concepts](https://learn.microsoft.com/en-us/azure/event-hubs/event-hubs-features) explain protocol support, partitions, and consumer progress.
- Microsoft Azure storage, execution, and serving. [Data Lake Storage](https://learn.microsoft.com/en-us/azure/storage/blobs/data-lake-storage-introduction), [Stream Analytics](https://learn.microsoft.com/en-us/azure/stream-analytics/stream-analytics-introduction), [Databricks compute](https://learn.microsoft.com/en-us/azure/databricks/compute/), [Data Factory](https://learn.microsoft.com/en-us/azure/data-factory/introduction), and [Synapse dedicated SQL pool](https://learn.microsoft.com/en-us/azure/synapse-analytics/sql-data-warehouse/sql-data-warehouse-overview-what-is) document the roles in the Azure design.
- Google Cloud event intake. [Managed Service for Apache Kafka](https://docs.cloud.google.com/managed-service-for-apache-kafka/docs/overview), [Pub/Sub ordering](https://docs.cloud.google.com/pubsub/docs/ordering), [Pub/Sub replay](https://docs.cloud.google.com/pubsub/docs/replay-overview), and [Pub/Sub exactly-once delivery](https://docs.cloud.google.com/pubsub/docs/exactly-once-delivery) explain the two intake models and the scope of subscription behavior.
- Google Cloud storage, execution, and serving. [Cloud Storage](https://docs.cloud.google.com/storage/docs/introduction), [Dataflow](https://docs.cloud.google.com/dataflow/docs/overview), [Managed Service for Apache Spark](https://docs.cloud.google.com/managed-spark/docs/concepts/clusters-overview), [Managed Service for Apache Airflow](https://docs.cloud.google.com/composer/docs), and [BigQuery](https://docs.cloud.google.com/bigquery/docs/introduction) document the roles in the Google Cloud design. [The April 28, 2026 release notes](https://docs.cloud.google.com/knowledge-catalog/docs/release-notes#April_28_2026) record the Spark and Airflow product naming changes.

Verified on: 2026-12-30
