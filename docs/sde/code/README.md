# Runnable textbook examples

Each complete lesson example is saved under its study-unit directory. The lesson links to the file and reproduces its complete contents, in addition to the smaller explained fragments used to develop it. Keep the runnable file and complete inline block identical when revising either one.

Run commands from `docs/sde` using Python 3.13. Standard-library examples need no third-party Python packages. They create temporary data or use loopback interfaces as described in their lessons. The PostgreSQL registration lab additionally requires a working Docker daemon and an already downloaded `postgres:18` image; it creates and removes an isolated disposable container and its anonymous volumes. It never pulls an image implicitly.

Check numbering, local links, diagrams, and exact inline/file equality:

```sh
python code/check_examples.py
```

Execute the Python examples, including the PostgreSQL registration lab:

```sh
python code/check_examples.py --run
```

Select a group or unit with `--prefix 5.4` or `--prefix 5.4.9`. Topic 5.4.8 is conceptual and has no executable example. Passing these focused examples does not establish production deployment guarantees; each lesson states the evidence and limits specific to its experiment.

Run the 5.5 design-catalogue examples independently:

```sh
python code/check_examples.py --prefix 5.5 --run
```

The voice-platform lesson includes both a control-state example and a separate four-case test file. All examples use synthetic data; provider adapters and deployment limits are identified in the corresponding lesson.

Run the low-level design examples independently:

```sh
python code/check_examples.py --prefix 5.6 --run
```

Run the non-functional design examples independently:

```sh
python code/check_examples.py --prefix 5.7 --run
```

Run the distributed-systems depth examples independently:

```sh
python code/check_examples.py --prefix 5.10 --run
```

The 5.10 consensus examples are scheduled protocol-rule models. Unit 5.10.9 uses local SQLite transactions, and 5.10.11 starts child processes and exits them abruptly against temporary SQLite files. These checks do not run a production consensus cluster, real broker, or external provider.

Run the architectural-judgment examples independently:

```sh
python code/check_examples.py --prefix 5.11 --run
```

Unit 5.11.2 is conceptual and has no runnable example. Units 5.11.1 and 5.11.4 exercise local SQLite transactions; 5.11.3 computes a synthetic scheduling/cache-cost model rather than a production performance measurement.

Run the scenario-precision examples independently:

```sh
python code/check_examples.py --prefix 5.12 --run
```

Both 5.12 examples calculate hypothetical workload records. They generate no network load and establish neither measured throughput nor a deployed latency objective.

To run the 6.1 latency example and check all three lessons, use the section prefix.

```sh
python code/check_examples.py --prefix 6.1 --run
```

The example computes percentiles and timely-success counts from synthetic question outcomes. Units 6.1.1 and 6.1.2 are incident walkthroughs.

Use the 6.2 prefix to check the twist drills and run both examples.

```sh
python code/check_examples.py --prefix 6.2 --run
```

Unit 6.2.2 recovers selected values using two in-memory SQLite connections. Unit 6.2.5 reconciles synthetic HTTP statuses and application outcomes. The other drills use worked incident walkthroughs.

Use the 6.3 prefix to check the scenario cards and run the three local examples.

```sh
python code/check_examples.py --prefix 6.3 --run
```

The log example uses a temporary directory on Linux. The planner-cost and tool-argument examples use synthetic records and run without provider calls.

Use the 6.4 prefix to check the five debugging lessons and run both examples.

```sh
python code/check_examples.py --prefix 6.4 --run
```

The examples score labeled evidence and responses from the hypothetical Guide incident. Both use synthetic records without calls to an index, model, or evaluator.

Use the 6.9 prefix to check the experimentation lessons and run the paired comparison.

```sh
python code/check_examples.py --prefix 6.9 --run
```

The comparison resamples synthetic, reviewed outcomes. It makes no model or provider calls.

Use the 6.10 prefix to check the operational drills and run their local fixtures.

```sh
python code/check_examples.py --prefix 6.10 --run
```

These fixtures use simulated events and synthetic data in the Python 3.13 standard library. They make no provider, broker, or production calls.

Use the 6.11 prefix to run the cost allocation and task-outcome examples.

```sh
python code/check_examples.py --prefix 6.11 --run
```

Both examples use synthetic billing and outcome records with the Python 3.13 standard library.

Use the 8.1 prefix to run the model fundamentals examples. In a Python 3.13 virtual environment, install the two example dependencies first.

```sh
python -m pip install 'tiktoken==0.12.0' 'jsonschema==4.25.1'
python code/check_examples.py --prefix 8.1 --run
```

The tokenizer example may download public vocabulary data on its first run. The examples make no generation or hosted embedding calls. Unit 8.1.5 also uses the existing regression exercise from 6.4.5.

Use the 8.2 prefix to check the RAG architecture lessons and run their Python examples. Install FastEmbed in a Python 3.13 virtual environment. On the first run, execute the two model examples directly to download the public model files before running the checker, which gives each example 60 seconds.

```sh
python -m pip install 'fastembed==0.7.4'
python code/8.2.3/search_embeddings.py
python code/8.2.6/rerank_policy.py
python code/check_examples.py --prefix 8.2 --run
```

The embedding and reranking examples run on the local CPU. The checker verifies that the SQL example matches its lesson. To execute it against PostgreSQL 18 with pgvector 0.8.7, follow [the vector stores lesson](../QA-8.2.4-vector-stores-pgvector-and-pinecone.md#topic-8-2-4).

Use the 8.3 prefix to run the orchestration examples. In a Python 3.13 virtual environment, install the LangGraph packages used in units 8.3.5 and 8.3.6.

```sh
python -m pip install 'langgraph==1.3.6' 'langgraph-checkpoint-sqlite==3.2.0'
python code/check_examples.py --prefix 8.3 --run
```

Unit 8.3.5 reopens a real checkpoint in a temporary SQLite database. Unit 8.3.6 uses an in-memory saver to exercise graph interruption, resumption, and streaming. The other examples run with the Python standard library and prepared inputs. All examples run locally without model inference or provider requests.

Use the 8.4 prefix to run the MCP examples. In a Python 3.13 virtual environment, install the pinned 1.x SDK used in unit 8.4.2.

```sh
python -m pip install 'mcp==1.30.0'
python code/check_examples.py --prefix 8.4 --run
```

Unit 8.4.2 runs a loopback HTTP fixture and an MCP server subprocess over stdio. The other examples use the Python standard library and prepared tool proposals or records. The labs make no model or remote service calls.

Use the 8.5 prefix to run the agent memory examples. The context projection and SQLite preference labs use the Python 3.13 standard library. The memory scope lab uses the same LangGraph release as 8.3.

```sh
python -m pip install 'langgraph==1.3.6'
python code/check_examples.py --prefix 8.5 --run
```

The examples run locally. The SQLite lab reopens a temporary database to test retention and forgetting. The LangGraph lab checks thread and namespace behavior with in-memory stores.

Use the 8.6 prefix to run the prompting and safety examples. Unit 8.6.4 uses the same JSON Schema validator as 8.1. The other runnable examples use the Python 3.13 standard library.

```sh
python -m pip install 'jsonschema==4.25.1'
python code/check_examples.py --prefix 8.6 --run
```

The examples use synthetic data and prepared model proposals with no live service calls. Units 8.6.6 and 8.6.7 are conceptual walkthroughs.

Use the 8.7 prefix to run the real-time voice examples with the Python 3.13 standard library.

```sh
python code/check_examples.py --prefix 8.7 --run
```

The latency lab calculates milestones from supplied durations. The interruption lab tests prepared decisions at a known playout offset. Both use synthetic data and run without a microphone, audio playback, or provider calls.

Use the 8.9 prefix to run the model and mathematics examples. In Python 3.13, install the pinned dependencies for NumPy, the text baseline, the tokenizer, and the CPU training loop. The other runnable examples use the standard library.

```sh
python -m pip install 'numpy==2.3.5' 'scikit-learn==1.8.0' 'tiktoken==0.12.0'
python -m pip install 'torch==2.9.1+cpu' --extra-index-url https://download.pytorch.org/whl/cpu
python code/8.9.10/inspect_token_boundaries.py
python code/check_examples.py --prefix 8.9 --run
```

Run the tokenizer lab directly on first use to populate the public vocabulary cache. The examples use synthetic data and run locally. The attention lab checks masked outputs, and the KV-cache lab calculates raw memory and logical attention pairs. Units 8.9.11 and 8.9.13 are conceptual walkthroughs.

Use the 8.10 prefix for the retrieval and index internals examples. Use Python 3.13 and install the pinned CPU dependencies for the Faiss benchmark. The other examples use the standard library. The incremental ingestion example requires SQLite 3.35 or later and was run with SQLite 3.45.1.

```sh
python -m pip install 'numpy==2.3.5' 'faiss-cpu==1.13.2'
python code/check_examples.py --prefix 8.10 --run
```

The benchmark indexes synthetic vectors and reports build time, serialized size, median search time, and exact-neighbor recall. The ingestion, migration, experiment, and tenant-isolation examples use local fixtures and require no search service.

Use the 8.11 prefix for the durable execution examples. They run with the Python 3.13 standard library. The checkpoint and idempotency examples use temporary SQLite databases and were checked with SQLite 3.45.1.

```sh
python code/check_examples.py --prefix 8.11 --run
```

The examples use synthetic visit and policy records. They exercise restart recovery, concurrent retries, approval changes, cancellation, parallel timeouts, and deterministic replay without a live model or external writer.

Use the 8.12 prefix for the adaptation and inference labs. The four model labs use Python 3.13, PyTorch 2.9.1 CPU, Transformers 4.57.3, and PEFT 0.18.0. The profile reports Linux process memory units. Other labs use the standard library.

```sh
python -m pip install 'torch==2.9.1+cpu' --extra-index-url https://download.pytorch.org/whl/cpu
python -m pip install 'transformers==4.57.3' 'peft==0.18.0'
```

Fetch the public checkpoint and tokenizer before running the checker, which allows 60 seconds per example. The weights are about 257 MiB on disk and are loaded in float32. Run the model scripts sequentially on a memory-constrained machine. From `docs/sde`:

```sh
export GUIDE_MODEL_PATH=/tmp/guide-smollm2-135m-8-12
export GUIDE_ADAPTER_PATH=/tmp/guide-router-adapter-8-12
HF_HUB_DISABLE_XET=1 hf download HuggingFaceTB/SmolLM2-135M-Instruct \
    config.json generation_config.json tokenizer.json tokenizer_config.json \
    special_tokens_map.json model.safetensors \
    --revision 12fd25f77366fa6b3b4b768ec3050bf629380bac --local-dir "$GUIDE_MODEL_PATH"
python code/8.12.5/train_router.py --save-adapter "$GUIDE_ADAPTER_PATH"
python code/check_examples.py --prefix 8.12 --run
```

The checker refits the training example as a standalone exercise and evaluates the saved adapter from `GUIDE_ADAPTER_PATH`. To run only the held-out comparison, use `python code/8.12.6/evaluate_router.py` with both paths set. Without an adapter path, the evaluator fits the same recipe in memory. To run only the CPU profile, use `python code/8.12.10/profile_local_model.py` with the model path set. The measured runs use synthetic case data and local inference. Provider logic is exercised with prepared responses and clocks.

Use the 8.13 prefix for the data lifecycle and security boundary labs. The 11 Python examples use Python 3.13 and synthetic inputs. The lifecycle and cleanup examples use SQLite and were tested with SQLite 3.45.1.

```sh
python code/check_examples.py --prefix 8.13 --run
```

The checker verifies the PostgreSQL file against the lesson. To execute it, use a disposable PostgreSQL 16 cluster. The lab was tested with PostgreSQL 16.16. The commands below use installed PostgreSQL server utilities as your regular OS user. The server listens only on a Unix socket in a private temporary directory. Local trust authentication in this fixture is limited by access to that directory.

```sh
(
    set -e
    pg_lab=$(mktemp -d /tmp/guide-8-13-pg.XXXXXX)
    pg_bin=$(pg_config --bindir)
    "$pg_bin/initdb" -D "$pg_lab/data" --username=guide_lab \
        --auth-local=trust --auth-host=scram-sha-256 --no-locale --encoding=UTF8
    "$pg_bin/pg_ctl" -D "$pg_lab/data" \
        -o "-c listen_addresses='' -k $pg_lab -p 58413" \
        -l "$pg_lab/postgres.log" -w start
    trap '"$pg_bin/pg_ctl" -D "$pg_lab/data" -m fast -w stop' EXIT
    psql -X -h "$pg_lab" -p 58413 -U guide_lab -d postgres \
        -f code/8.13.9/verify_tenant_row_policy.sql
)
```

The fixture creates and drops its temporary table and test role. The subshell stops the instance. The examples check local application boundaries and PostgreSQL row policy behavior with synthetic evidence and no model service.

Use the 8.14 prefix for the voice and multimodal labs. The voice examples use Python 3.13 with prepared events and no microphone or model service. The session-recovery fixture uses SQLite and was checked with SQLite 3.45.1.

For the two OCR examples, install Tesseract 5 with English language data and ensure DejaVu Sans is available at `/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf`. The recorded run used Tesseract 5.3.4 and Pillow 12.2.0. If Tesseract is outside your executable search path, set `GUIDE_TESSERACT` to its path and `TESSDATA_PREFIX` to the directory containing `eng.traineddata` when needed.

```sh
python -m pip install 'Pillow==12.2.0'
python code/check_examples.py --prefix 8.14 --run
```

The OCR scripts make a synthetic scan in memory and pass temporary PNG files to the local engine. No source document, customer data, or generated audio is required. Run the examples individually from the index below if installing OCR tooling is impractical.

Use Python 3.13 from the SDE directory to run the 8.15 integrated Guide demo. The lexical demo uses the standard library and SQLite 3.35 or newer. It creates a disposable database and exercises scoped retrieval, a draft retry, and revocation while search is stale.

```sh
python code/8.15.1/guide_lab.py
python code/8.15.1/guide_lab.py --ask 'Who approves Saturday entry at Site A?'
```

Use a separate virtual environment for the local model evaluation so its FastEmbed dependencies can coexist with the OCR lab’s different Pillow version. Fetch the pinned public artifacts once. The evaluator reads those paths locally and runs on CPU.

```sh
python -m pip install 'torch==2.9.1+cpu' --extra-index-url https://download.pytorch.org/whl/cpu
python -m pip install 'fastembed==0.7.4' 'onnxruntime==1.32.0' 'numpy==2.3.5' 'transformers==4.57.3'

export GUIDE_BGE_PATH=/tmp/guide-bge-8-15
export GUIDE_RERANK_PATH=/tmp/guide-minilm-8-15
export GUIDE_MODEL_PATH=/tmp/guide-smollm2-8-15

HF_HUB_DISABLE_XET=1 hf download Qdrant/bge-small-en-v1.5-onnx-q \
    config.json model_optimized.onnx special_tokens_map.json tokenizer.json tokenizer_config.json vocab.txt \
    --revision aa8f8b060edb00e03bfdd08813a2949946c8ba55 --local-dir "$GUIDE_BGE_PATH"
HF_HUB_DISABLE_XET=1 hf download Xenova/ms-marco-MiniLM-L-6-v2 \
    config.json onnx/model.onnx special_tokens_map.json tokenizer.json tokenizer_config.json vocab.txt \
    --revision a09144355adeed5f58c8ed011d209bf8ee5a1fec --local-dir "$GUIDE_RERANK_PATH"
HF_HUB_DISABLE_XET=1 hf download HuggingFaceTB/SmolLM2-135M-Instruct \
    config.json generation_config.json tokenizer.json tokenizer_config.json special_tokens_map.json model.safetensors \
    --revision 12fd25f77366fa6b3b4b768ec3050bf629380bac --local-dir "$GUIDE_MODEL_PATH"
python code/check_examples.py --prefix 8.15 --run
```

Both programs use synthetic policy and visit data. The model evaluator reports measured CPU and wall time and an illustrative conversion to dollars. No hosted inference, real billing, or actual visit access is involved.

Use the 9.1 prefix for the parcel-dispatch labs. They use the Python 3.13 standard library and synthetic records. Three examples use in-memory SQLite databases and were tested with SQLite 3.45.1. The batch and streaming lab replays a finite arrival schedule without a broker.

```sh
python code/check_examples.py --prefix 9.1 --run
```

Use the 9.2 prefix to run the dimensional modelling comparisons. All three scripts use Python 3.13, synthetic dispatch data, and in-memory SQLite, tested with SQLite 3.45.1.

```sh
python code/check_examples.py --prefix 9.2 --run
```

Use Python 3.13 for the 9.3 dispatch export examples. The generator replay uses the standard library. Run all four examples in a virtual environment with the library versions used for verification.

```sh
python -m venv /tmp/sde-dispatch-9-3
. /tmp/sde-dispatch-9-3/bin/activate
python -m pip install 'numpy==2.3.5' 'pandas==3.0.3' 'pyarrow==27.0.0' 'fastavro==1.15.0' \
    'pydantic==2.13.4' 'pandera[pandas]==0.37.1'
python code/check_examples.py --prefix 9.3 --run
```

The formats comparison writes its four files to a temporary directory and removes them on exit. The other examples use synthetic data in memory.

<a id="run-9-4"></a>

The seven 9.4 Spark examples were verified with Python 3.13.11, PySpark 4.1.1, and OpenJDK 21. Use Java 17 or 21 on your executable search path or set `JAVA_HOME` to its installation. Use a dedicated Python environment for the Spark examples. The PySpark 4.1.1 download is about 455 MB and includes Spark's Java archives.

```sh
python -m venv /tmp/sde-spark-9-4
. /tmp/sde-spark-9-4/bin/activate
python -m pip install 'pyspark==4.1.1'
SPARK_LOCAL_IP=127.0.0.1 python code/check_examples.py --prefix 9.4 --run
```

Each example starts and stops its own Spark session in `local[2]` and uses synthetic data. The file examples use temporary directories. The results describe local plans, partition row counts, and file layout. Plan metrics and optimization choices on a cluster depend on the workload and settings.

<a id="run-9-5"></a>

Use Python 3.13 for the 9.5 pipeline examples. The retry and backfill scripts use the standard library and were tested with SQLite 3.45.1.

```sh
python code/check_examples.py --prefix 9.5.2 --run
python code/check_examples.py --prefix 9.5.3 --run
```

Use a dedicated environment for Airflow 3.1.8. The example registers a copy of the DAG in its disposable fixture bundle and uses a temporary metadata database. Run from the SDE directory with Python 3.13.

```sh
(
    set -e
    airflow_venv=$(mktemp -d /tmp/sde-airflow-9-5.XXXXXX)
    python -m venv "$airflow_venv"
    "$airflow_venv/bin/python" -m pip install 'apache-airflow==3.1.8' \
        --constraint 'https://raw.githubusercontent.com/apache/airflow/constraints-3.1.8/constraints-3.13.txt'
    airflow_state=$(mktemp -d /tmp/sde-airflow-state-9-5.XXXXXX)
    export AIRFLOW_HOME="$airflow_state"
    export AIRFLOW__DATABASE__SQL_ALCHEMY_CONN="sqlite:///$AIRFLOW_HOME/airflow.db"
    export AIRFLOW__CORE__DAGS_FOLDER="$AIRFLOW_HOME/dags"
    export AIRFLOW__CORE__LOAD_EXAMPLES=False
    mkdir -p "$AIRFLOW__CORE__DAGS_FOLDER"
    cp code/9.5.1/daily_dispatch_dag.py "$AIRFLOW__CORE__DAGS_FOLDER/"
    "$airflow_venv/bin/airflow" db migrate
    "$airflow_venv/bin/python" code/check_examples.py --prefix 9.5.1 --run
)
```

The Airflow test executes one run through the local test harness. Its metadata and task logs remain in the temporary Airflow directory. The script does not start a long-running scheduler or API service.

Run the dbt example in a separate environment. It builds both model cases with DuckDB and removes its temporary project and database on exit.

```sh
(
    set -e
    dbt_venv=$(mktemp -d /tmp/sde-dbt-9-5.XXXXXX)
    python -m venv "$dbt_venv"
    "$dbt_venv/bin/python" -m pip install 'dbt-core==1.11.11' 'dbt-duckdb==1.11.1' 'duckdb==1.4.4'
    "$dbt_venv/bin/python" code/check_examples.py --prefix 9.5.4 --run
)
```

<a id="run-9-6"></a>

Use Python 3.13 for the 9.6 pipeline reliability examples. The schema compatibility lab uses fastavro 1.15.0. The other four use the standard library. The transactional processing and change capture examples were tested with SQLite 3.45.1.

```sh
(
    set -e
    reliability_venv=$(mktemp -d /tmp/sde-reliability-9-6.XXXXXX)
    python -m venv "$reliability_venv"
    "$reliability_venv/bin/python" -m pip install 'fastavro==1.15.0'
    "$reliability_venv/bin/python" code/check_examples.py --prefix 9.6 --run
)
```

The labs use synthetic input, simulated stream progress and positions, actual Avro encoding, and local SQLite transactions.

<a id="run-9-7"></a>

The 9.7.1 example uses a disposable local Kafka broker, tested with the official Kafka 4.1.1 Docker image, Python 3.13.11, and confluent-kafka 2.16.1. Use a running Docker daemon and an available host port 19092. The client connects to a loopback endpoint and uses synthetic data. The container is stopped and automatically removed at the end of the command. Unit 9.7.2 is a documented architecture comparison.

```sh
(
    set -e
    kafka_venv=$(mktemp -d /tmp/sde-kafka-client-9-7.XXXXXX)
    python -m venv "$kafka_venv"
    "$kafka_venv/bin/python" -m pip install 'confluent-kafka==2.16.1'
    docker pull apache/kafka:4.1.1

    kafka_lab_broker=$(docker run --pull=never --rm -d \
        -p 127.0.0.1:19092:9092 \
        -e KAFKA_NODE_ID=1 \
        -e KAFKA_PROCESS_ROLES=broker,controller \
        -e KAFKA_LISTENERS=PLAINTEXT://:9092,CONTROLLER://127.0.0.1:9093 \
        -e KAFKA_ADVERTISED_LISTENERS=PLAINTEXT://127.0.0.1:19092 \
        -e KAFKA_LISTENER_SECURITY_PROTOCOL_MAP=PLAINTEXT:PLAINTEXT,CONTROLLER:PLAINTEXT \
        -e KAFKA_CONTROLLER_LISTENER_NAMES=CONTROLLER \
        -e KAFKA_INTER_BROKER_LISTENER_NAME=PLAINTEXT \
        -e KAFKA_CONTROLLER_QUORUM_VOTERS=1@127.0.0.1:9093 \
        -e KAFKA_OFFSETS_TOPIC_REPLICATION_FACTOR=1 \
        -e KAFKA_GROUP_INITIAL_REBALANCE_DELAY_MS=0 \
        -e KAFKA_HEAP_OPTS='-Xms256m -Xmx512m' \
        apache/kafka:4.1.1)
    trap 'docker stop --time 5 "$kafka_lab_broker" >/dev/null 2>&1 || true' EXIT
    export ACME_KAFKA_BOOTSTRAP=127.0.0.1:19092
    "$kafka_venv/bin/python" code/check_examples.py --prefix 9.7 --run
)
```

The 9.8 project uses a local SQLite source, PyArrow, DuckDB, and Airflow. Install the pinned dependencies from the [dispatch project README](9.8.1/README.md). From `docs/sde`, `python code/check_examples.py --prefix 9.8 --run` checks the lesson and runs the successful DAG. Use `python -B code/9.8.1/test_dispatch_project.py` to run the replay, rollback, and failed-DAG checks in the same environment.

The 10.1 examples use Python 3.13. The invoice reader needs Tesseract on `PATH`, English recognition data, and Pillow. The verified run used Tesseract 5.3.4 and Pillow 12.2.0. On Ubuntu, the system packages are `tesseract-ocr` and `tesseract-ocr-eng`. Verify that `tesseract --list-langs` includes `eng` before running the examples. From `docs/sde`, use an isolated Python environment.

```sh
ocr_env=$(mktemp -d /tmp/sde-ocr-venv.XXXXXX)
python -m venv "$ocr_env"
"$ocr_env/bin/python" -m pip install 'Pillow==12.2.0'
"$ocr_env/bin/python" code/check_examples.py --prefix 10.1 --run
```

The 10.1.2 evidence check also runs on its own with `python -B code/10.1.2/check_invoice_evidence.py`. It uses Python's standard library and fixed examples of recognized spans and model proposals.

For the rest of Chapter 10, keep the Tesseract and Pillow setup above. Use the same Python 3.13 environment for the additional dependencies. The PaddleOCR example runs on a CPU and can download its two pretrained models on first use. The TEDS example uses APTED and the PDF replay example uses pypdfium2.

```sh
"$ocr_env/bin/python" -m pip install 'apted==1.0.3' 'pypdfium2==5.9.0'
"$ocr_env/bin/python" -m pip install 'paddlepaddle==3.3.1' 'paddleocr==3.6.0' 'paddlex==3.6.1'
"$ocr_env/bin/python" code/check_examples.py --prefix 10 --run
```

Chapter 11 uses Python 3.13 and OpenSSL for the loopback TLS example. The signal-draining example uses POSIX signals and was verified on Linux. Run `python code/check_examples.py --prefix 11 --run` for the Python and structure checks. Run `sh code/11.1.3/verify_lab.sh` for the Docker Compose smoke and replacement drill. The [local freight lab](11.1.3/README.md) explains setup and inspection. The [Terraform state example](../QA-11.6.5-infrastructure-as-code-fundamentals.md#topic-11-6-5) and [Kubernetes rollout rehearsal](../QA-11.9.6-hands-on-kubernetes-depth.md#topic-11-9-6) give their own isolated run commands.

Chapter 12's JavaScript examples use Node.js 24.18.0. Run `python code/check_examples.py --prefix 12 --run` for the six standalone modules. The [freight monitor lab](12.3.1/README.md) includes pinned Next.js, React and Tailwind dependencies and steps for building the app and running its Chromium tests.

Chapter 13 uses Linux, Python 3.13 and Node.js 24.18.0. The loopback drills use `curl`, `ss`, `dig` and `dnsmasq` as described in the [freight troubleshooting lab](13.5.7/README.md). Run `python code/check_examples.py --prefix 13 --run` for the standalone examples. The same guide has optional Docker commands for the bounded filesystem, namespace and OOM demonstrations.

Chapter 14 uses Python 3.13. Install `hypothesis==6.165.7` in an isolated environment before running `python code/check_examples.py --prefix 14 --run`. The [freight correctness lab](14.2.1/README.md) has separate commands for the five PostgreSQL and RabbitMQ integration tests.

Chapter 15 uses Python 3.13 on Linux. Run `python code/check_examples.py --prefix 15 --run` for the standalone checks. Run the [freight capacity lab](15.6.1/README.md) for the timed comparison and saturation sweep. The [query-plan runner](15.2.4/run_plan.sh) uses disposable PostgreSQL 17 and Docker.

Chapter 16 uses Python 3.13 and Git. The [freight feature-delivery lab](16.7.2/README.md) generates a disposable repository and provides commands for the baseline, regression, patches, mixed-version check, and recovery.

Chapter 17 uses Python 3.13, SQLite, and disposable PostgreSQL and RabbitMQ containers. The [integrated evidence guide](17.3.1/README.md) links the recovery and assistant exercises, benchmark and evaluation data, and the local check script.

## Example index

- 5.3.1: [balancing_trace.py](5.3.1/balancing_trace.py) — [lesson](../QA-5.3.1-l4-vs-l7-load-balancers-and-balancing-algorithms.md).
- 5.3.2: [proxy_trace.py](5.3.2/proxy_trace.py) — [lesson](../QA-5.3.2-reverse-proxy.md).
- 5.3.3: [gateway_policy.py](5.3.3/gateway_policy.py) — [lesson](../QA-5.3.3-api-gateway.md).
- 5.3.4: [cache_race.py](5.3.4/cache_race.py) — [lesson](../QA-5.3.4-caching-layers-eviction-and-invalidation.md).
- 5.3.6: [replica_trace.py](5.3.6/replica_trace.py) — [lesson](../QA-5.3.6-replication.md).
- 5.3.7: [shard_route.py](5.3.7/shard_route.py) — [lesson](../QA-5.3.7-sharding-and-partitioning.md).
- 5.3.8: [index_plan.py](5.3.8/index_plan.py) — [lesson](../QA-5.3.8-indexing.md).
- 5.3.11: [redelivery.py](5.3.11/redelivery.py) — [lesson](../QA-5.3.11-queue-stream-ordering-acknowledgement-redelivery-and-dlq.md).
- 5.3.12: [event_replay.py](5.3.12/event_replay.py) — [lesson](../QA-5.3.12-polling-sse-and-websocket.md).
- 5.3.13: [blob_publish.py](5.3.13/blob_publish.py) — [lesson](../QA-5.3.13-blob-storage.md).
- 5.3.14: [inverted_search.py](5.3.14/inverted_search.py) — [lesson](../QA-5.3.14-inverted-index-search-concept.md).
- 5.3.15: [token_bucket.py](5.3.15/token_bucket.py) — [lesson](../QA-5.3.15-token-bucket-rate-limiting.md).
- 5.3.16: [leaky_schedule.py](5.3.16/leaky_schedule.py) — [lesson](../QA-5.3.16-leaky-bucket-rate-limiting.md).
- 5.3.17: [sliding_window.py](5.3.17/sliding_window.py) — [lesson](../QA-5.3.17-sliding-window-rate-limiting.md).
- 5.3.18: [id_layout.py](5.3.18/id_layout.py) — [lesson](../QA-5.3.18-id-generation.md).
- 5.3.19: [hash_ring.py](5.3.19/hash_ring.py) — [lesson](../QA-5.3.19-consistent-hashing.md).
- 5.3.20: [bloom_check.py](5.3.20/bloom_check.py) — [lesson](../QA-5.3.20-bloom-filter.md).
- 5.3.21: [fencing_trace.py](5.3.21/fencing_trace.py) — [lesson](../QA-5.3.21-distributed-locks.md).
- 5.4.1: [retained_identity.py](5.4.1/retained_identity.py) — [lesson](../QA-5.4.1-idempotent-consumers-and-idempotency-keys.md).
- 5.4.2: [webhook_duplicates.py](5.4.2/webhook_duplicates.py) — [lesson](../QA-5.4.2-deduplication-and-webhook-duplicate-handling.md).
- 5.4.3: [outbox_race.py](5.4.3/outbox_race.py) — [lesson](../QA-5.4.3-outbox-pattern-and-enqueue-before-commit-race.md).
- 5.4.4: [completion_crash.py](5.4.4/completion_crash.py) — [lesson](../QA-5.4.4-closing-the-gap-between-job-success-and-acknowledgement.md).
- 5.4.5: [retry_budget.py](5.4.5/retry_budget.py) — [lesson](../QA-5.4.5-retries-with-backoff-and-jitter.md).
- 5.4.6: [deadline_and_effect.py](5.4.6/deadline_and_effect.py) — [lesson](../QA-5.4.6-timeouts.md).
- 5.4.7: [breaker_state.py](5.4.7/breaker_state.py) — [lesson](../QA-5.4.7-circuit-breaker.md).
- 5.4.9: [registration_races.py](5.4.9/registration_races.py) — [lesson](../QA-5.4.9-unique-constraints-row-locks-and-optimistic-locking-for-concurrent-registrations.md).
- 5.4.10: [ownership_cutover.py](5.4.10/ownership_cutover.py) — [lesson](../QA-5.4.10-monolith-to-microservices-migration-strangler-pattern-and-shared-data-dependencies.md).
- 5.5.1: [url_shortener.py](5.5.1/url_shortener.py) — [lesson](../QA-5.5.1-url-shortener.md).
- 5.5.2: [admission_service.py](5.5.2/admission_service.py) — [lesson](../QA-5.5.2-rate-limiter.md).
- 5.5.3: [notification_state.py](5.5.3/notification_state.py) — [lesson](../QA-5.5.3-notification-service.md).
- 5.5.4: [revision_pipeline.py](5.5.4/revision_pipeline.py) — [lesson](../QA-5.5.4-file-upload-and-processing-pipeline.md).
- 5.5.5: [scheduler_claims.py](5.5.5/scheduler_claims.py) — [lesson](../QA-5.5.5-job-scheduler-and-task-queue.md).
- 5.5.6: [conversation_log.py](5.5.6/conversation_log.py) — [lesson](../QA-5.5.6-chat-and-real-time-updates.md).
- 5.5.7: [wallet_journal.py](5.5.7/wallet_journal.py) — [lesson](../QA-5.5.7-payments-wallet-and-fund-transfer.md).
- 5.5.8: [seat_holds.py](5.5.8/seat_holds.py) — [lesson](../QA-5.5.8-booking-system.md).
- 5.5.9: [order_flow.py](5.5.9/order_flow.py) — [lesson](../QA-5.5.9-e-commerce-order-flow.md).
- 5.5.10: [tenant_boundaries.py](5.5.10/tenant_boundaries.py) — [lesson](../QA-5.5.10-multi-tenant-saas.md).
- 5.5.11: [feed_projection.py](5.5.11/feed_projection.py) — [lesson](../QA-5.5.11-news-feed.md).
- 5.5.12: [prefix_generations.py](5.5.12/prefix_generations.py) — [lesson](../QA-5.5.12-autocomplete.md).
- 5.5.13: [id_ranges.py](5.5.13/id_ranges.py) — [lesson](../QA-5.5.13-unique-id-service.md).
- 5.5.14: [event_windows.py](5.5.14/event_windows.py) — [lesson](../QA-5.5.14-event-and-analytics-ingestion.md).
- 5.5.15: [assistant_boundary.py](5.5.15/assistant_boundary.py) — [lesson](../QA-5.5.15-enterprise-assistant.md).
- 5.5.16: [answer_cache.py](5.5.16/answer_cache.py) — [lesson](../QA-5.5.16-high-volume-chatbot.md).
- 5.5.17: [document_validation.py](5.5.17/document_validation.py) — [lesson](../QA-5.5.17-document-intelligence-pipeline.md).
- 5.5.18: [tests/test_turns.py](5.5.18/tests/test_turns.py) — [lesson](../QA-5.5.18-voice-agent-platform.md).
- 5.5.18: [voice_turns.py](5.5.18/voice_turns.py) — [lesson](../QA-5.5.18-voice-agent-platform.md).
- 5.5.19: [durable_actions.py](5.5.19/durable_actions.py) — [lesson](../QA-5.5.19-agent-workflow-engine.md).
- 5.5.20: [dataset_publication.py](5.5.20/dataset_publication.py) — [lesson](../QA-5.5.20-end-to-end-data-pipeline.md).
- 5.6.1: [report_service.py](5.6.1/report_service.py) — [lesson](../QA-5.6.1-solid.md).
- 5.6.2: [composed_delivery.py](5.6.2/composed_delivery.py) — [lesson](../QA-5.6.2-composition-vs-inheritance.md).
- 5.6.3: [retrieval_strategy.py](5.6.3/retrieval_strategy.py) — [lesson](../QA-5.6.3-strategy-pattern.md).
- 5.6.4: [export_factory.py](5.6.4/export_factory.py) — [lesson](../QA-5.6.4-factory-pattern.md).
- 5.6.5: [local_observers.py](5.6.5/local_observers.py) — [lesson](../QA-5.6.5-observer-pattern.md).
- 5.6.6: [document_states.py](5.6.6/document_states.py) — [lesson](../QA-5.6.6-state-pattern.md).
- 5.6.7: [thread_safety.py](5.6.7/thread_safety.py) — [lesson](../QA-5.6.7-thread-safety-basics.md).
- 5.6.8: [parking_lot.py](5.6.8/parking_lot.py) — [lesson](../QA-5.6.8-parking-lot-from-scratch.md).
- 5.6.9: [lru_cache.py](5.6.9/lru_cache.py) — [lesson](../QA-5.6.9-lru-cache-from-scratch.md).
- 5.6.10: [rate_limiter.py](5.6.10/rate_limiter.py) — [lesson](../QA-5.6.10-rate-limiter-from-scratch.md).
- 5.6.11: [expense_ledger.py](5.6.11/expense_ledger.py) — [lesson](../QA-5.6.11-splitwise-ledger-from-scratch.md).
- 5.6.12: [seat_booking.py](5.6.12/seat_booking.py) — [lesson](../QA-5.6.12-bookmyshow-lld-from-scratch.md).
- 5.7.1: [export_boundary.py](5.7.1/export_boundary.py) — [lesson](../QA-5.7.1-security-and-multi-tenancy-design-review.md).
- 5.7.2: [request_evidence.py](5.7.2/request_evidence.py) — [lesson](../QA-5.7.2-observability.md).
- 5.7.3: [cost_model.py](5.7.3/cost_model.py) — [lesson](../QA-5.7.3-cost.md).
- 5.7.4: [slo_budget.py](5.7.4/slo_budget.py) — [lesson](../QA-5.7.4-reliability-and-slos.md).
- 5.10.1: [history_orders.py](5.10.1/history_orders.py) — [lesson](../QA-5.10.1-linearizability-vs-serializability.md).
- 5.10.2: [causal_visibility.py](5.10.2/causal_visibility.py) — [lesson](../QA-5.10.2-eventual-causal-and-session-consistency.md).
- 5.10.3: [quorum_sets.py](5.10.3/quorum_sets.py) — [lesson](../QA-5.10.3-replication-quorums-and-partitions.md).
- 5.10.4: [election_votes.py](5.10.4/election_votes.py) — [lesson](../QA-5.10.4-leader-election-and-consensus.md).
- 5.10.5: [leader_write_boundary.py](5.10.5/leader_write_boundary.py) — [lesson](../QA-5.10.5-leader-election-vs-write-safety.md).
- 5.10.6: [consensus_log_trace.py](5.10.6/consensus_log_trace.py) — [lesson](../QA-5.10.6-small-consensus-log-trace.md).
- 5.10.7: [clock_orders.py](5.10.7/clock_orders.py) — [lesson](../QA-5.10.7-physical-vs-logical-clocks.md).
- 5.10.8: [ordered_projection.py](5.10.8/ordered_projection.py) — [lesson](../QA-5.10.8-ordering-scope-and-event-delivery.md).
- 5.10.9: [lease_fences.py](5.10.9/lease_fences.py) — [lesson](../QA-5.10.9-leases-and-fencing-tokens.md).
- 5.10.10: [locked_side_effect.py](5.10.10/locked_side_effect.py) — [lesson](../QA-5.10.10-limits-of-distributed-lock-side-effect-safety.md).
- 5.10.11: [crash_boundaries.py](5.10.11/crash_boundaries.py) — [lesson](../QA-5.10.11-commit-publish-consume-ack-crash-boundaries.md).
- 5.10.12: [uncertain_outcomes.py](5.10.12/uncertain_outcomes.py) — [lesson](../QA-5.10.12-boundary-guarantees-and-reconciliation.md).
- 5.11.1: [quota_invariant.py](5.11.1/quota_invariant.py) — [lesson](../QA-5.11.1-business-invariants-and-consistency-boundaries.md).
- 5.11.3: [component_evidence.py](5.11.3/component_evidence.py) — [lesson](../QA-5.11.3-justify-queues-caches-and-service-splits.md).
- 5.11.4: [projection_migration.py](5.11.4/projection_migration.py) — [lesson](../QA-5.11.4-migration-path-when-constraints-change.md).
- 5.12.1: [workload_dimensions.py](5.12.1/workload_dimensions.py) — [lesson](../QA-5.12.1-scale-time-peaks-payloads-concurrency-and-mix.md).
- 5.12.2: [explicit_scenarios.py](5.12.2/explicit_scenarios.py) — [lesson](../QA-5.12.2-replace-vague-scale-claims-with-explicit-assumptions.md).
- 6.1.3: [latency_percentiles.py](6.1.3/latency_percentiles.py) — [lesson](../QA-6.1.3-measure-latency-percentiles.md).
- 6.2.2: [recover_approval_notes.py](6.2.2/recover_approval_notes.py) — [lesson](../QA-6.2.2-destructive-migration.md).
- 6.2.5: [reconcile_stream_outcomes.py](6.2.5/reconcile_stream_outcomes.py) — [lesson](../QA-6.2.5-flat-error-rate-despite-the-symptom.md).
- 6.3.16: [open_log_file.py](6.3.16/open_log_file.py) — [lesson](../QA-6.3.16-disk-and-log-growth.md).
- 6.3.21: [planner_cost_ledger.py](6.3.21/planner_cost_ledger.py) — [lesson](../QA-6.3.21-planner-agent-cost-increases-tenfold.md).
- 6.3.30: [validate_tool_arguments.py](6.3.30/validate_tool_arguments.py) — [lesson](../QA-6.3.30-tool-call-schema-failures.md).
- 6.4.2: [context_recall.py](6.4.2/context_recall.py) — [lesson](../QA-6.4.2-diagnose-low-context-recall.md).
- 6.4.5: [guide_policy_regression.py](6.4.5/guide_policy_regression.py) — [lesson](../QA-6.4.5-add-a-regression-case.md).
- 6.5.2: [structured_logging.py](6.5.2/structured_logging.py) — [lesson](../QA-6.5.2-structured-logging.md).
- 6.5.8: [otel_trace.py](6.5.8/otel_trace.py) — [lesson](../QA-6.5.8-opentelemetry.md).
- 6.5.10: [availability_burn.rules.yml](6.5.10/availability_burn.rules.yml) and [availability_burn.test.yml](6.5.10/availability_burn.test.yml) — [lesson](../QA-6.5.10-burn-rate-alerts.md).
- 6.5.12: [health_probes.py](6.5.12/health_probes.py) — [lesson](../QA-6.5.12-health-checks.md).
- 6.5.13: [guide_telemetry.py](6.5.13/guide_telemetry.py) — [lesson](../QA-6.5.13-python-observability-stack.md).
- 6.6.2: [retrieval_metrics.py](6.6.2/retrieval_metrics.py) — [lesson](../QA-6.6.2-retrieval-metrics.md).
- 6.6.4: [agent_trace_metrics.py](6.6.4/agent_trace_metrics.py) — [lesson](../QA-6.6.4-agent-metrics.md).
- 6.6.6: [release_gate.py](6.6.6/release_gate.py) — [lesson](../QA-6.6.6-gating-prompt-and-model-changes.md).
- 6.7.3: [workflow_usage.py](6.7.3/workflow_usage.py) — [lesson](../QA-6.7.3-token-usage-and-workflow-cost.md).
- 6.7.7: [semantic_cache.py](6.7.7/semantic_cache.py) — [lesson](../QA-6.7.7-semantic-caching.md).
- 6.7.8: [reconcile_batch.py](6.7.8/reconcile_batch.py) — [lesson](../QA-6.7.8-batch-apis.md).
- 6.7.9: [agent_budget.py](6.7.9/agent_budget.py) — [lesson](../QA-6.7.9-agent-step-and-token-caps.md).
- 6.8.1: [guide_api.py](6.8.1/guide_api.py) — [lesson](../QA-6.8.1-instrument-a-fastapi-app.md).
- 6.8.2: [guide_rag.py](6.8.2/guide_rag.py) — [lesson](../QA-6.8.2-instrument-a-rag-app.md).
- 6.8.3: [run_drills.py](6.8.3/run_drills.py) — [lesson](../QA-6.8.3-break-things-in-the-exercise-environment.md).
- 6.9.3: [paired_selector_eval.py](6.9.3/paired_selector_eval.py) — [lesson](../QA-6.9.3-controlled-paired-evaluation.md).
- 6.10.1: [provider_outage.py](6.10.1/provider_outage.py) — [lesson](../QA-6.10.1-model-provider-outage.md).
- 6.10.2: [stream_outcome.py](6.10.2/stream_outcome.py) — [lesson](../QA-6.10.2-partial-stream-failure.md).
- 6.10.3: [retry_storm.py](6.10.3/retry_storm.py) — [lesson](../QA-6.10.3-retry-storm.md).
- 6.10.4: [queue_age.py](6.10.4/queue_age.py) — [lesson](../QA-6.10.4-growing-queue-age.md).
- 6.10.5: [permission_index.py](6.10.5/permission_index.py) — [lesson](../QA-6.10.5-permission-index-mismatch.md).
- 6.10.6: [source_quarantine.py](6.10.6/source_quarantine.py) — [lesson](../QA-6.10.6-poisoned-source-content.md).
- 6.10.7: [recovery_gate.py](6.10.7/recovery_gate.py) — [lesson](../QA-6.10.7-mitigate-and-verify-recovery.md).
- 6.11.1: [cost_ledger.py](6.11.1/cost_ledger.py) — [lesson](../QA-6.11.1-account-for-the-full-workflow-cost.md).
- 6.11.2: [task_economics.py](6.11.2/task_economics.py) — [lesson](../QA-6.11.2-cost-per-successful-task.md).
- 8.1.1: [inspect_tokens.py](8.1.1/inspect_tokens.py) — [lesson](../QA-8.1.1-tokens.md).
- 8.1.2: [context_budget.py](8.1.2/context_budget.py) — [lesson](../QA-8.1.2-context-window.md).
- 8.1.3: [decode_one_step.py](8.1.3/decode_one_step.py) — [lesson](../QA-8.1.3-temperature-and-top-p.md).
- 8.1.4: [rank_embeddings.py](8.1.4/rank_embeddings.py) — [lesson](../QA-8.1.4-embeddings.md).
- 8.1.6: [validate_policy_answer.py](8.1.6/validate_policy_answer.py) — [lesson](../QA-8.1.6-structured-output.md).
- 8.1.7: [draft_tool_flow.py](8.1.7/draft_tool_flow.py) — [lesson](../QA-8.1.7-function-and-tool-calling.md).
- 8.1.8: [model_rounds.py](8.1.8/model_rounds.py) — [lesson](../QA-8.1.8-cost-and-latency.md).
- 8.2.1: [chunk_policy.py](8.2.1/chunk_policy.py) — [lesson](../QA-8.2.1-ingestion-and-chunk-strategies.md).
- 8.2.2: [evidence_units.py](8.2.2/evidence_units.py) — [lesson](../QA-8.2.2-coherent-multimodal-chunks.md).
- 8.2.3: [search_embeddings.py](8.2.3/search_embeddings.py) — [lesson](../QA-8.2.3-embeddings-and-cosine-similarity.md).
- 8.2.4: [rank_policy.sql](8.2.4/rank_policy.sql) — [lesson](../QA-8.2.4-vector-stores-pgvector-and-pinecone.md).
- 8.2.5: [fuse_search.py](8.2.5/fuse_search.py) — [lesson](../QA-8.2.5-hybrid-search.md).
- 8.2.6: [rerank_policy.py](8.2.6/rerank_policy.py) — [lesson](../QA-8.2.6-reranking.md).
- 8.2.7: [rewrite_query.py](8.2.7/rewrite_query.py) — [lesson](../QA-8.2.7-query-rewriting.md).
- 8.2.8: [merge_shard_results.py](8.2.8/merge_shard_results.py) — [lesson](../QA-8.2.8-large-document-indexes.md).
- 8.3.2: [react_access.py](8.3.2/react_access.py) — [lesson](../QA-8.3.2-react.md).
- 8.3.3: [plan_review.py](8.3.3/plan_review.py) — [lesson](../QA-8.3.3-plan-and-execute.md).
- 8.3.4: [route_access.py](8.3.4/route_access.py) — [lesson](../QA-8.3.4-router-architectures.md).
- 8.3.5: [checkpoint_review.py](8.3.5/checkpoint_review.py) — [lesson](../QA-8.3.5-langgraph-state-and-checkpointing.md).
- 8.3.6: [review_interrupt.py](8.3.6/review_interrupt.py) — [lesson](../QA-8.3.6-langgraph-human-in-the-loop-and-streaming.md).
- 8.3.7: [draft_contract.py](8.3.7/draft_contract.py) — [lesson](../QA-8.3.7-tool-design.md).
- 8.3.8: [review_guard.py](8.3.8/review_guard.py) — [lesson](../QA-8.3.8-guardrails.md).
- 8.3.9: [bounded_review.py](8.3.9/bounded_review.py) — [lesson](../QA-8.3.9-loop-and-budget-limits.md).
- 8.3.10: [select_executor.py](8.3.10/select_executor.py) — [lesson](../QA-8.3.10-multi-provider-and-agent-routing.md).
- 8.3.11: [choose_fallback.py](8.3.11/choose_fallback.py) — [lesson](../QA-8.3.11-fallback.md).
- 8.4.2: [policy_over_mcp.py](8.4.2/policy_over_mcp.py) — [lesson](../QA-8.4.2-mcp-vs-http-and-agent-tools.md).
- 8.4.3: [score_tool_choices.py](8.4.3/score_tool_choices.py) — [lesson](../QA-8.4.3-how-agents-pick-tools.md).
- 8.4.5: [admit_catalogue.py](8.4.5/admit_catalogue.py) — [lesson](../QA-8.4.5-tool-allowlists-and-version-pinning.md).
- 8.4.6: [isolate_policy_and_drafts.py](8.4.6/isolate_policy_and_drafts.py) — [lesson](../QA-8.4.6-isolate-privileged-tools.md).
- 8.5.1: [thread_context.py](8.5.1/thread_context.py) — [lesson](../QA-8.5.1-short-term-memory.md).
- 8.5.2: [remember_preference.py](8.5.2/remember_preference.py) — [lesson](../QA-8.5.2-long-term-memory.md).
- 8.5.3: [verify_memory_scope.py](8.5.3/verify_memory_scope.py) — [lesson](../QA-8.5.3-verify-the-memory-taxonomy.md).
- 8.6.1: [build_policy_prompt.py](8.6.1/build_policy_prompt.py) — [lesson](../QA-8.6.1-prompting-techniques.md).
- 8.6.2: [bound_policy_route.py](8.6.2/bound_policy_route.py) — [lesson](../QA-8.6.2-prompt-injection-and-prevention.md).
- 8.6.3: [project_badge_context.py](8.6.3/project_badge_context.py) — [lesson](../QA-8.6.3-personally-identifiable-information.md).
- 8.6.4: [validate_policy_output.py](8.6.4/validate_policy_output.py) — [lesson](../QA-8.6.4-output-validation.md).
- 8.6.5: [versioned_policy_cache.py](8.6.5/versioned_policy_cache.py) — [lesson](../QA-8.6.5-consistent-answers-caching-and-determinism.md).
- 8.7.1: [voice_latency_budget.py](8.7.1/voice_latency_budget.py) — [lesson](../QA-8.7.1-stt-llm-tts-latency-budget.md).
- 8.7.2: [interrupted_playout.py](8.7.2/interrupted_playout.py) — [lesson](../QA-8.7.2-interruptions.md).
- 8.9.1: [score_passages.py](8.9.1/score_passages.py) — [lesson](../QA-8.9.1-vectors-tensors-dot-products-and-norms.md).
- 8.9.2: [badge_probabilities.py](8.9.2/badge_probabilities.py) — [lesson](../QA-8.9.2-probability-and-conditional-probability.md).
- 8.9.3: [route_entropy.py](8.9.3/route_entropy.py) — [lesson](../QA-8.9.3-entropy-and-cross-entropy.md).
- 8.9.4: [fit_latency_slope.py](8.9.4/fit_latency_slope.py) — [lesson](../QA-8.9.4-gradients-and-basic-statistical-estimation.md).
- 8.9.5: [diagnose_quality.py](8.9.5/diagnose_quality.py) — [lesson](../QA-8.9.5-mathematics-for-retrieval-training-and-evaluation.md).
- 8.9.6: [audit_split_groups.py](8.9.6/audit_split_groups.py) — [lesson](../QA-8.9.6-train-validation-test-splits-and-leakage.md).
- 8.9.7: [route_thresholds.py](8.9.7/route_thresholds.py) — [lesson](../QA-8.9.7-overfitting-and-precision-recall.md).
- 8.9.8: [train_badge_router.py](8.9.8/train_badge_router.py) — [lesson](../QA-8.9.8-supervised-learning-and-optimization.md).
- 8.9.9: [lexical_router_baseline.py](8.9.9/lexical_router_baseline.py) — [lesson](../QA-8.9.9-implement-a-small-baseline.md).
- 8.9.10: [inspect_token_boundaries.py](8.9.10/inspect_token_boundaries.py) — [lesson](../QA-8.9.10-tokenization.md).
- 8.9.12: [size_kv_cache.py](8.9.12/size_kv_cache.py) — [lesson](../QA-8.9.12-prefill-decode-and-kv-cache.md).
- 8.9.14: [cosine_and_attention.py](8.9.14/cosine_and_attention.py) — [lesson](../QA-8.9.14-implement-cosine-and-attention.md).
- 8.9.15: [inspect_torch_router.py](8.9.15/inspect_torch_router.py) — [lesson](../QA-8.9.15-tensor-shapes-gradients-and-training-loop.md).
- 8.10.1: [rank_policy_terms.py](8.10.1/rank_policy_terms.py) — [lesson](../QA-8.10.1-lexical-retrieval-bm25-and-dense-retrieval.md#topic-8-10-1).
- 8.10.2: [fuse_policy_ranks.py](8.10.2/fuse_policy_ranks.py) — [lesson](../QA-8.10.2-hybrid-fusion.md#topic-8-10-2).
- 8.10.4: [compare_vector_metrics.py](8.10.4/compare_vector_metrics.py) — [lesson](../QA-8.10.4-embedding-normalization-and-similarity.md#topic-8-10-4).
- 8.10.8: [benchmark_hnsw.py](8.10.8/benchmark_hnsw.py) — [lesson](../QA-8.10.8-benchmark-approximate-retrieval.md#topic-8-10-8).
- 8.10.10: [apply_policy_events.py](8.10.10/apply_policy_events.py) — [lesson](../QA-8.10.10-incremental-ingestion-and-deduplication.md#topic-8-10-10).
- 8.10.12: [switch_embedding_generation.py](8.10.12/switch_embedding_generation.py) — [lesson](../QA-8.10.12-embedding-version-migration-and-rollback.md#topic-8-10-12).
- 8.10.13: [compare_retrieval_variants.py](8.10.13/compare_retrieval_variants.py) — [lesson](../QA-8.10.13-controlled-retrieval-experiments.md#topic-8-10-13).
- 8.10.14: [check_scoped_evidence.py](8.10.14/check_scoped_evidence.py) — [lesson](../QA-8.10.14-query-categories-and-tenant-permissions.md#topic-8-10-14).
- 8.11.1: [load_review_state.py](8.11.1/load_review_state.py) — [lesson](../QA-8.11.1-typed-and-versioned-state.md#topic-8-11-1).
- 8.11.2: [resume_draft_checkpoint.py](8.11.2/resume_draft_checkpoint.py) — [lesson](../QA-8.11.2-checkpoint-boundaries.md#topic-8-11-2).
- 8.11.3: [replay_review_decision.py](8.11.3/replay_review_decision.py) — [lesson](../QA-8.11.3-deterministic-logic-and-model-outputs.md#topic-8-11-3).
- 8.11.4: [cancel_review_run.py](8.11.4/cancel_review_run.py) — [lesson](../QA-8.11.4-resumability-and-cancellation.md#topic-8-11-4).
- 8.11.5: [reserve_review_budget.py](8.11.5/reserve_review_budget.py) — [lesson](../QA-8.11.5-time-step-and-token-budgets.md#topic-8-11-5).
- 8.11.6: [validate_draft_arguments.py](8.11.6/validate_draft_arguments.py) — [lesson](../QA-8.11.6-tool-contracts-and-argument-validation.md#topic-8-11-6).
- 8.11.7: [authorize_review_write.py](8.11.7/authorize_review_write.py) — [lesson](../QA-8.11.7-authorization-in-application-code.md#topic-8-11-7).
- 8.11.8: [retry_draft_write.py](8.11.8/retry_draft_write.py) — [lesson](../QA-8.11.8-idempotent-side-effects.md#topic-8-11-8).
- 8.11.9: [reconcile_review_draft.py](8.11.9/reconcile_review_draft.py) — [lesson](../QA-8.11.9-compensation-and-reconciliation.md#topic-8-11-9).
- 8.11.10: [bind_review_approval.py](8.11.10/bind_review_approval.py) — [lesson](../QA-8.11.10-bind-approval-to-exact-action.md#topic-8-11-10).
- 8.11.11: [resume_review_proposal.py](8.11.11/resume_review_proposal.py) — [lesson](../QA-8.11.11-resume-with-approved-arguments.md#topic-8-11-11).
- 8.11.12: [merge_parallel_reads.py](8.11.12/merge_parallel_reads.py) — [lesson](../QA-8.11.12-parallel-tool-failures-and-shared-state.md#topic-8-11-12).
- 8.11.13: [replay_minimal_history.py](8.11.13/replay_minimal_history.py) — [lesson](../QA-8.11.13-trace-replay-and-sensitive-data.md#topic-8-11-13).
- 8.11.14: [close_review_run.py](8.11.14/close_review_run.py) — [lesson](../QA-8.11.14-terminal-success-and-failure.md#topic-8-11-14).
- 8.11.15: [compare_review_paths.py](8.11.15/compare_review_paths.py) — [lesson](../QA-8.11.15-compare-agent-with-fixed-workflow.md#topic-8-11-15).
- 8.12.2: [routing_cases.py](8.12.2/routing_cases.py) — [lesson](../QA-8.12.2-dataset-quality-task-fit-and-maintenance.md#topic-8-12-2).
- 8.12.4: [quantize_router_weights.py](8.12.4/quantize_router_weights.py) — [lesson](../QA-8.12.4-quantization-concepts.md#topic-8-12-4).
- 8.12.5: [train_router.py](8.12.5/train_router.py) — [lesson](../QA-8.12.5-small-accessible-fine-tuning-experiment.md#topic-8-12-5).
- 8.12.6: [evaluate_router.py](8.12.6/evaluate_router.py) — [lesson](../QA-8.12.6-compare-held-out-model-quality-latency-and-cost.md#topic-8-12-6).
- 8.12.7: [estimate_serving_memory.py](8.12.7/estimate_serving_memory.py) — [lesson](../QA-8.12.7-weight-and-kv-cache-memory-budgets.md#topic-8-12-7).
- 8.12.8: [count_batch_padding.py](8.12.8/count_batch_padding.py) — [lesson](../QA-8.12.8-precision-and-batching.md#topic-8-12-8).
- 8.12.9: [trace_inference_queue.py](8.12.9/trace_inference_queue.py) — [lesson](../QA-8.12.9-throughput-latency-and-concurrency.md#topic-8-12-9).
- 8.12.10: [profile_local_model.py](8.12.10/profile_local_model.py) — [lesson](../QA-8.12.10-profile-a-small-local-model.md#topic-8-12-10).
- 8.12.11: [share_request_deadline.py](8.12.11/share_request_deadline.py) — [lesson](../QA-8.12.11-provider-abstraction-and-request-deadlines.md#topic-8-12-11).
- 8.12.12: [plan_rate_limit_backoff.py](8.12.12/plan_rate_limit_backoff.py) — [lesson](../QA-8.12.12-rate-limits-and-backoff.md#topic-8-12-12).
- 8.12.13: [normalize_model_response.py](8.12.13/normalize_model_response.py) — [lesson](../QA-8.12.13-model-version-changes-and-schema-compatibility.md#topic-8-12-13).
- 8.12.14: [choose_qualified_fallback.py](8.12.14/choose_qualified_fallback.py) — [lesson](../QA-8.12.14-quality-aware-fallback.md#topic-8-12-14).
- 8.12.15: [check_local_runtime_contract.py](8.12.15/check_local_runtime_contract.py) — [lesson](../QA-8.12.15-verify-provider-and-runtime-assumptions.md#topic-8-12-15).
- 8.13.1: [accept_evidence_reference.py](8.13.1/accept_evidence_reference.py) — [lesson](../QA-8.13.1-retrieved-documents-and-tool-results-as-untrusted-input.md#topic-8-13-1).
- 8.13.2: [guard_draft_dispatch.py](8.13.2/guard_draft_dispatch.py) — [lesson](../QA-8.13.2-instruction-data-and-application-permission-boundaries.md#topic-8-13-2).
- 8.13.4: [scope_answer_cache.py](8.13.4/scope_answer_cache.py) — [lesson](../QA-8.13.4-cache-keys-and-authorization-version-scope.md#topic-8-13-4).
- 8.13.5: [admit_preference_memory.py](8.13.5/admit_preference_memory.py) — [lesson](../QA-8.13.5-memory-write-policy-and-provenance.md#topic-8-13-5).
- 8.13.6: [apply_memory_lifecycle.py](8.13.6/apply_memory_lifecycle.py) — [lesson](../QA-8.13.6-user-correction-deletion-and-retention.md#topic-8-13-6).
- 8.13.7: [resolve_memory_candidates.py](8.13.7/resolve_memory_candidates.py) — [lesson](../QA-8.13.7-memory-poisoning-resistance.md#topic-8-13-7).
- 8.13.8: [propagate_source_deletion.py](8.13.8/propagate_source_deletion.py) — [lesson](../QA-8.13.8-propagate-revocations-and-deletions-to-derived-data.md#topic-8-13-8).
- 8.13.9: [check_tenant_boundaries.py](8.13.9/check_tenant_boundaries.py) — [lesson](../QA-8.13.9-test-cross-tenant-leakage.md#topic-8-13-9).
- 8.13.9: [verify_tenant_row_policy.sql](8.13.9/verify_tenant_row_policy.sql) — [lesson](../QA-8.13.9-test-cross-tenant-leakage.md#topic-8-13-9).
- 8.13.10: [check_untrusted_boundaries.py](8.13.10/check_untrusted_boundaries.py) — [lesson](../QA-8.13.10-test-untrusted-content-and-tool-response-boundaries.md#topic-8-13-10).
- 8.13.11: [check_draft_argument_gate.py](8.13.11/check_draft_argument_gate.py) — [lesson](../QA-8.13.11-test-unsafe-tool-arguments.md#topic-8-13-11).
- 8.13.12: [check_response_and_log_projection.py](8.13.12/check_response_and_log_projection.py) — [lesson](../QA-8.13.12-test-sensitive-output-and-log-leakage.md#topic-8-13-12).
- 8.14.1: [stream_review_turn.py](8.14.1/stream_review_turn.py) — [lesson](../QA-8.14.1-streaming-stt-llm-and-tts.md#topic-8-14-1).
- 8.14.2: [replay_endpoint_decisions.py](8.14.2/replay_endpoint_decisions.py) — [lesson](../QA-8.14.2-endpointing.md#topic-8-14-2).
- 8.14.3: [fence_playout_on_interrupt.py](8.14.3/fence_playout_on_interrupt.py) — [lesson](../QA-8.14.3-voice-interruption-and-cancellation.md#topic-8-14-3).
- 8.14.4: [commit_transcript_segments.py](8.14.4/commit_transcript_segments.py) — [lesson](../QA-8.14.4-partial-transcripts.md#topic-8-14-4).
- 8.14.5: [resume_committed_voice_turn.py](8.14.5/resume_committed_voice_turn.py) — [lesson](../QA-8.14.5-voice-session-recovery.md#topic-8-14-5).
- 8.14.6: [grade_voice_turn_budgets.py](8.14.6/grade_voice_turn_budgets.py) — [lesson](../QA-8.14.6-voice-latency-and-error-budgets.md#topic-8-14-6).
- 8.14.7: [preprocess_review_page.py](8.14.7/preprocess_review_page.py) — [lesson](../QA-8.14.7-image-and-page-preprocessing.md#topic-8-14-7).
- 8.14.8: [trace_extracted_fields.py](8.14.8/trace_extracted_fields.py) — [lesson](../QA-8.14.8-structured-extraction-and-provenance.md#topic-8-14-8).
- 8.14.9: [review_multimodal_draft.py](8.14.9/review_multimodal_draft.py) — [lesson](../QA-8.14.9-human-review-of-multimodal-evidence.md#topic-8-14-9).
- 8.15.1: [guide_lab.py](8.15.1/guide_lab.py) — [lesson](../QA-8.15.1-build-the-permission-aware-genai-system.md#topic-8-15-1).
- 8.15.2: [evaluate_guide.py](8.15.2/evaluate_guide.py) — [lesson](../QA-8.15.2-defend-model-retrieval-and-orchestration-choices.md#topic-8-15-2).
- 9.1.2: [compare_dispatch_queries.py](9.1.2/compare_dispatch_queries.py) — [lesson](../QA-9.1.2-oltp-vs-olap.md#topic-9-1-2).
- 9.1.3: [replay_dispatch_window.py](9.1.3/replay_dispatch_window.py) — [lesson](../QA-9.1.3-batch-vs-streaming.md#topic-9-1-3).
- 9.1.4: [compare_transform_boundaries.py](9.1.4/compare_transform_boundaries.py) — [lesson](../QA-9.1.4-etl-vs-elt.md#topic-9-1-4).
- 9.1.6: [publish_dispatch_layers.py](9.1.6/publish_dispatch_layers.py) — [lesson](../QA-9.1.6-medallion-architecture.md#topic-9-1-6).
- 9.2.1: [compare_dispatch_schemas.py](9.2.1/compare_dispatch_schemas.py) — [lesson](../QA-9.2.1-star-vs-snowflake-schemas.md#topic-9-2-1).
- 9.2.2: [check_dispatch_grain.py](9.2.2/check_dispatch_grain.py) — [lesson](../QA-9.2.2-facts-dimensions-and-grain.md#topic-9-2-2).
- 9.2.3: [version_dispatch_sites.py](9.2.3/version_dispatch_sites.py) — [lesson](../QA-9.2.3-slowly-changing-dimensions-scd-types.md#topic-9-2-3).
- 9.3.1: [summarize_dispatches.py](9.3.1/summarize_dispatches.py) — [lesson](../QA-9.3.1-pandas.md#topic-9-3-1).
- 9.3.2: [batch_dispatch_rows.py](9.3.2/batch_dispatch_rows.py) — [lesson](../QA-9.3.2-generators.md#topic-9-3-2).
- 9.3.3: [compare_dispatch_formats.py](9.3.3/compare_dispatch_formats.py) — [lesson](../QA-9.3.3-csv-and-json-vs-parquet-and-avro.md#topic-9-3-3).
- 9.3.4: [validate_dispatch_batch.py](9.3.4/validate_dispatch_batch.py) — [lesson](../QA-9.3.4-validation-with-pydantic-and-pandera-concept.md#topic-9-3-4).
- 9.4.1: [trace_dispatch_tasks.py](9.4.1/trace_dispatch_tasks.py) — [lesson](../QA-9.4.1-driver-and-executor.md#topic-9-4-1).
- 9.4.2: [inspect_lazy_dispatch_query.py](9.4.2/inspect_lazy_dispatch_query.py) — [lesson](../QA-9.4.2-lazy-evaluation.md#topic-9-4-2).
- 9.4.3: [trace_dispatch_shuffle.py](9.4.3/trace_dispatch_shuffle.py) — [lesson](../QA-9.4.3-shuffle.md#topic-9-4-3).
- 9.4.4: [compare_dispatch_partitions.py](9.4.4/compare_dispatch_partitions.py) — [lesson](../QA-9.4.4-partitioning.md#topic-9-4-4).
- 9.4.5: [compare_site_join_plans.py](9.4.5/compare_site_join_plans.py) — [lesson](../QA-9.4.5-broadcast-joins.md#topic-9-4-5).
- 9.4.6: [split_hot_site.py](9.4.6/split_hot_site.py) — [lesson](../QA-9.4.6-skew.md#topic-9-4-6).
- 9.4.7: [compact_dispatch_files.py](9.4.7/compact_dispatch_files.py) — [lesson](../QA-9.4.7-small-files.md#topic-9-4-7).
- 9.5.1: [daily_dispatch_dag.py](9.5.1/daily_dispatch_dag.py) — [lesson](../QA-9.5.1-airflow-dags.md#topic-9-5-1).
- 9.5.2: [publish_dispatch_once.py](9.5.2/publish_dispatch_once.py) — [lesson](../QA-9.5.2-idempotent-tasks-and-retries.md#topic-9-5-2).
- 9.5.3: [backfill_dispatch_days.py](9.5.3/backfill_dispatch_days.py) — [lesson](../QA-9.5.3-backfills.md#topic-9-5-3).
- 9.5.4: [build_dispatch_models.py](9.5.4/build_dispatch_models.py) — [lesson](../QA-9.5.4-dbt-concept.md#topic-9-5-4).
- 9.6.1: [reconcile_late_dispatches.py](9.6.1/reconcile_late_dispatches.py) — [lesson](../QA-9.6.1-late-arriving-data.md#topic-9-6-1).
- 9.6.2: [commit_dispatch_and_offset.py](9.6.2/commit_dispatch_and_offset.py) — [lesson](../QA-9.6.2-exactly-once-vs-at-least-once-processing.md#topic-9-6-2).
- 9.6.3: [check_dispatch_schema_versions.py](9.6.3/check_dispatch_schema_versions.py) — [lesson](../QA-9.6.3-schema-evolution.md#topic-9-6-3).
- 9.6.4: [gate_dispatch_publication.py](9.6.4/gate_dispatch_publication.py) — [lesson](../QA-9.6.4-data-quality-checks.md#topic-9-6-4).
- 9.6.5: [mirror_parcels_from_change_log.py](9.6.5/mirror_parcels_from_change_log.py) — [lesson](../QA-9.6.5-change-data-capture-cdc-concept.md#topic-9-6-5).
- 9.7.1: [replay_kafka_dispatches.py](9.7.1/replay_kafka_dispatches.py) — [lesson](../QA-9.7.1-kafka-basics.md#topic-9-7-1).
- 9.8.1: [run_dispatch_project.py](9.8.1/run_dispatch_project.py) — [lesson](../QA-9.8.1-build-source-parquet-transform-warehouse-with-airflow.md#topic-9-8-1).
- 9.8.2: [test_dispatch_project.py](9.8.1/test_dispatch_project.py) — [lesson](../QA-9.8.2-include-tests-and-a-readme.md#topic-9-8-2).
- 10.1.1: [read_freight_invoice.py](10.1.1/read_freight_invoice.py) — [lesson](../QA-10.1.1-classical-ocr-plus-rules.md#topic-10-1-1).
- 10.1.2: [check_invoice_evidence.py](10.1.2/check_invoice_evidence.py) — [lesson](../QA-10.1.2-ocr-plus-layout-plus-llm-structuring.md#topic-10-1-2).
- 10.2.1: [prepare_invoice_scan.py](10.2.1/prepare_invoice_scan.py) — [lesson](../QA-10.2.1-deskew-denoise-and-dpi.md#topic-10-2-1).
- 10.2.2: [read_tesseract_spans.py](10.2.2/read_tesseract_spans.py) — [lesson](../QA-10.2.2-tesseract.md#topic-10-2-2).
- 10.2.3: [read_paddle_lines.py](10.2.3/read_paddle_lines.py) — [lesson](../QA-10.2.3-paddleocr.md#topic-10-2-3).
- 10.2.5: [rebuild_invoice_rows.py](10.2.5/rebuild_invoice_rows.py) — [lesson](../QA-10.2.5-table-and-key-field-extraction.md#topic-10-2-5).
- 10.3.1: [measure_invoice_text.py](10.3.1/measure_invoice_text.py) — [lesson](../QA-10.3.1-character-error-rate-cer-and-word-error-rate-wer.md#topic-10-3-1).
- 10.3.2: [match_invoice_regions.py](10.3.2/match_invoice_regions.py) — [lesson](../QA-10.3.2-layout-intersection-over-union-iou.md#topic-10-3-2).
- 10.3.3: [score_invoice_table.py](10.3.3/score_invoice_table.py) — [lesson](../QA-10.3.3-table-teds.md#topic-10-3-3).
- 10.4.1: [check_review_cutoffs.py](10.4.1/check_review_cutoffs.py) — [lesson](../QA-10.4.1-confidence-scoring-and-human-review.md#topic-10-4-1).
- 10.4.2: [cost_invoice_pages.py](10.4.2/cost_invoice_pages.py) — [lesson](../QA-10.4.2-cost-per-page.md#topic-10-4-2).
- 10.4.4: [process_pdf_pages_once.py](10.4.4/process_pdf_pages_once.py) — [lesson](../QA-10.4.4-large-document-handling-with-lazy-loading-and-queues.md#topic-10-4-4).
- 11.1.3: [compose.yaml](11.1.3/compose.yaml) — [lesson](../QA-11.1.3-docker-compose.md#topic-11-1-3).
- 11.3.2: [verify_freight_tls.py](11.3.2/verify_freight_tls.py) — [lesson](../QA-11.3.2-tls.md#topic-11-3-2).
- 11.4.1: [prometheus.yaml](11.4.1/prometheus.yaml) — [lesson](../QA-11.4.1-prometheus.md#topic-11-4-1).
- 11.5.1: [routing.py](11.5.1/routing.py) — [lesson](../QA-11.5.1-lint-and-type-checks.md#topic-11-5-1).
- 11.5.2: [check_schema_change.py](11.5.2/check_schema_change.py) — [lesson](../QA-11.5.2-meaningful-tests-and-migration-checks.md#topic-11-5-2).
- 11.7.5: [drain_one_job.py](11.7.5/drain_one_job.py) — [lesson](../QA-11.7.5-graceful-shutdown-and-queue-draining.md#topic-11-7-5).
- 11.8.4: [restore_freight.py](11.8.4/restore_freight.py) — [lesson](../QA-11.8.4-restore-into-a-clean-environment.md#topic-11-8-4).
- 11.9.5: [freight.yaml](11.9.5/freight.yaml) — [lesson](../QA-11.9.5-kubernetes-deployments-services-probes-and-rollouts.md#topic-11-9-5).
- 12.1.1: [scope.mjs](12.1.1/scope.mjs) — [lesson](../QA-12.1.1-var-let-and-const.md#topic-12-1-1).
- 12.1.2: [job-history.mjs](12.1.2/job-history.mjs) — [lesson](../QA-12.1.2-closures.md#topic-12-1-2).
- 12.1.3: [status-callbacks.mjs](12.1.3/status-callbacks.mjs) — [lesson](../QA-12.1.3-callbacks.md#topic-12-1-3).
- 12.1.4: [status-promises.mjs](12.1.4/status-promises.mjs) — [lesson](../QA-12.1.4-promises.md#topic-12-1-4).
- 12.1.5: [read-job-status.mjs](12.1.5/read-job-status.mjs) — [lesson](../QA-12.1.5-async-await.md#topic-12-1-5).
- 12.1.6: [task-order.mjs](12.1.6/task-order.mjs) — [lesson](../QA-12.1.6-javascript-event-loop.md#topic-12-1-6).
- 12.3.1–12.3.3: [Freight monitor and browser checks](12.3.1/README.md) — [rendering lesson](../QA-12.3.1-next-js-rendering-basics.md#topic-12-3-1).
- 13.1.1: [inspect_worker_lifecycle.py](13.1.1/inspect_worker_lifecycle.py) — [lesson](../QA-13.1.1-process-and-thread-lifecycle.md#topic-13-1-1).
- 13.1.2: [observe_worker_wait.py](13.1.2/observe_worker_wait.py) — [lesson](../QA-13.1.2-scheduling-and-context-switches.md#topic-13-1-2).
- 13.1.3: [lost_completion.py](13.1.3/lost_completion.py) — [lesson](../QA-13.1.3-race-conditions.md#topic-13-1-3).
- 13.1.4: [render_slots.py](13.1.4/render_slots.py) — [lesson](../QA-13.1.4-mutexes-and-semaphores.md#topic-13-1-4).
- 13.1.5: [lock_order.py](13.1.5/lock_order.py) — [lesson](../QA-13.1.5-deadlock-conditions.md#topic-13-1-5).
- 13.1.6: [send_job_to_renderer.py](13.1.6/send_job_to_renderer.py) — [lesson](../QA-13.1.6-inter-process-communication.md#topic-13-1-6).
- 13.2.2: [touch_page_memory.py](13.2.2/touch_page_memory.py) — [lesson](../QA-13.2.2-virtual-memory-and-paging.md#topic-13-2-2).
- 13.2.5: [share_file_offset.py](13.2.5/share_file_offset.py) — [lesson](../QA-13.2.5-file-descriptors-and-sockets.md#topic-13-2-5).
- 13.2.6: [flush_acceptance.py](13.2.6/flush_acceptance.py) — [lesson](../QA-13.2.6-buffered-io.md#topic-13-2-6).
- 13.2.8: [watch_renderer_channels.py](13.2.8/watch_renderer_channels.py) — [lesson](../QA-13.2.8-readiness-multiplexing.md#topic-13-2-8).
- 13.4.3: [reuse_status_connection.py](13.4.3/reuse_status_connection.py) — [lesson](../QA-13.4.3-connection-reuse.md#topic-13-4-3).
- 13.4.6: [multiplex-freight.mjs](13.4.6/multiplex-freight.mjs) — [lesson](../QA-13.4.6-http-multiplexing.md#topic-13-4-6).
- 13.5.1: [refused_then_listening.py](13.5.1/refused_then_listening.py) — [lesson](../QA-13.5.1-investigate-a-refused-connection.md#topic-13-5-1).
- 13.5.2: [check_freight_dns.py](13.5.2/check_freight_dns.py) — [lesson](../QA-13.5.2-investigate-dns-failure.md#topic-13-5-2).
- 13.5.3: [exhaust_open_files.py](13.5.3/exhaust_open_files.py) — [lesson](../QA-13.5.3-investigate-exhausted-file-descriptor-limits.md#topic-13-5-3).
- 13.5.4: [inspect_slow_renderer.py](13.5.4/inspect_slow_renderer.py) — [lesson](../QA-13.5.4-investigate-a-slow-downstream.md#topic-13-5-4).
- 13.5.6: [shutdown_during_request.py](13.5.6/shutdown_during_request.py) — [lesson](../QA-13.5.6-investigate-shutdown-during-a-request.md#topic-13-5-6).
- 13.5.7: [Freight troubleshooting lab](13.5.7/README.md) — [lesson](../QA-13.5.7-use-curl-process-socket-inspection-logs-and-traces-to-narrow-the-cause.md#topic-13-5-7).
- 14.2.1: [Freight correctness lab](14.2.1/README.md) — [lesson](../QA-14.2.1-database-backed-tests-with-migrations-constraints-and-transactions.md#topic-14-2-1).
- 14.3.2: [apply_status_events.py](14.3.2/apply_status_events.py) — [lesson](../QA-14.3.2-delayed-and-out-of-order-events.md#topic-14-3-2).
- 14.3.4: [check_cancellation_boundary.py](14.3.4/check_cancellation_boundary.py) — [lesson](../QA-14.3.4-cancellation.md#topic-14-3-4).
- 14.3.5: [check_retry_budget.py](14.3.5/check_retry_budget.py) — [lesson](../QA-14.3.5-partial-failures-and-dependency-outages.md#topic-14-3-5).
- 14.4.4: [check_setup_cleanup.py](14.4.4/check_setup_cleanup.py) — [lesson](../QA-14.4.4-test-cleanup-and-resource-leaks.md#topic-14-4-4).
- 14.5.4: [freight_state_machine.py](14.5.4/freight_state_machine.py) — [lesson](../QA-14.5.4-generate-operation-sequences.md#topic-14-5-4).
- 14.5.5: [shrink_inventory_failure.py](14.5.5/shrink_inventory_failure.py) — [lesson](../QA-14.5.5-explain-counterexamples.md#topic-14-5-5).
- 14.6.1: [check_orchestration.py](14.6.1/check_orchestration.py) — [lesson](../QA-14.6.1-deterministic-orchestration-authorization-and-schema-checks.md#topic-14-6-1).
- 14.6.2: [check_provider_contract.py](14.6.2/check_provider_contract.py) — [lesson](../QA-14.6.2-provider-contract-tests.md#topic-14-6-2).
- 14.6.3: [score_freight_outputs.py](14.6.3/score_freight_outputs.py) — [lesson](../QA-14.6.3-dataset-based-quality-evaluation.md#topic-14-6-3).
- 15.2.1: [measure_invoice_time.py](15.2.1/measure_invoice_time.py) — [lesson](../QA-15.2.1-cpu-vs-wall-clock-time.md#topic-15-2-1).
- 15.2.2: [find_retained_invoices.py](15.2.2/find_retained_invoices.py) — [lesson](../QA-15.2.2-allocation-and-memory-growth.md#topic-15-2-2).
- 15.2.3: [probe_invoice_event_loop.py](15.2.3/probe_invoice_event_loop.py) — [lesson](../QA-15.2.3-event-loop-blocking.md#topic-15-2-3).
- 15.2.4: [inspect_invoice_plan.sql](15.2.4/inspect_invoice_plan.sql) — [lesson](../QA-15.2.4-database-query-plans.md#topic-15-2-4).
- 15.2.7: [measure_invoice_json.py](15.2.7/measure_invoice_json.py) — [lesson](../QA-15.2.7-serialization-overhead.md#topic-15-2-7).
- 15.3.1: [invoice_queue_area.py](15.3.1/invoice_queue_area.py) — [lesson](../QA-15.3.1-little-s-law-under-its-assumptions.md#topic-15-3-1).
- 15.3.2: [estimate_queue_delay.py](15.3.2/estimate_queue_delay.py) — [lesson](../QA-15.3.2-utilization-and-queueing.md#topic-15-3-2).
- 15.3.5: [count_retry_attempts.py](15.3.5/count_retry_attempts.py) — [lesson](../QA-15.3.5-retry-amplification.md#topic-15-3-5).
- 15.3.6: [replay_freight_arrivals.py](15.3.6/replay_freight_arrivals.py) — [lesson](../QA-15.3.6-coordinated-omission.md#topic-15-3-6).
- 15.5.2: [measure_invoice_stream.py](15.5.2/measure_invoice_stream.py) — [lesson](../QA-15.5.2-inter-token-latency.md#topic-15-5-2).
- 15.5.7: [account_for_cancelled_stream.py](15.5.7/account_for_cancelled_stream.py) — [lesson](../QA-15.5.7-cancellation-waste.md#topic-15-5-7).
- 15.6.1: [Freight capacity lab](15.6.1/README.md) — [lesson](../QA-15.6.1-publish-a-reproducible-baseline-and-compare-one-change.md#topic-15-6-1).
- 16.7.2: [Freight feature-delivery lab](16.7.2/README.md) — [lesson](../QA-16.7.2-implement-the-feature-with-targeted-tests.md#topic-16-7-2).
- 17.1.2: [Freight backend recovery lab](17.1.2/README.md) — [lesson](../QA-17.1.2-implement-the-multi-tenant-worker.md#topic-17-1-2).
- 17.2.1: [Permission-aware freight assistant](17.2.1/README.md) — [lesson](../QA-17.2.1-build-permission-aware-document-retrieval.md#topic-17-2-1).
- 17.3.1: [Integrated evidence guide](17.3.1/README.md) — [lesson](../QA-17.3.1-publish-reproducible-setup-and-contracts.md#topic-17-3-1).
- 17.3.2: [Local integration checks](17.3.2/check_labs.sh) — [lesson](../QA-17.3.2-run-ci-and-publish-reproducible-evidence.md#topic-17-3-2).
