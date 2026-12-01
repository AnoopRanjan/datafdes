"""Seed data for Learning Track 1 — Data Engineering."""

DATA_ENGINEERING_TRACK = {
    "slug": "data-engineering",
    "name": "Data Engineering",
    "tagline": "Enterprise Lakehouse, Azure Data Platform & Microsoft Fabric Architecture",
    "description": (
        "Master modern enterprise data engineering from dimensional modeling and medallion lakehouses "
        "to Azure Data Factory, ADLS Gen2, Databricks, Apache Spark, Microsoft Fabric, and real-time "
        "streaming ecosystems — tailored for senior .NET and Azure architects."
    ),
    "icon": "bi-database-fill-gear",
    "color": "#0ea5e9",
    "order_index": 1,
}

DATA_ENGINEERING_MODULES = [
    {
        "slug": "de-fundamentals",
        "title": "Data Engineering Fundamentals & Enterprise Modeling",
        "subtitle": "OLTP vs OLAP, ETL vs ELT, Batch vs Streaming, Warehouses, Lakehouses, Star/Snowflake, SCD, CDC, Advanced SQL & Python",
        "order_index": 1,
        "difficulty": "Architect / Senior",
        "estimated_hours": 6.0,
        "topics": [
            "Data Engineering Architecture",
            "OLTP vs OLAP",
            "ETL vs ELT",
            "Batch vs Streaming Processing",
            "Data Warehouse, Data Lake, Lakehouse & Data Marts",
            "Structured, Semi-Structured & Unstructured Data",
            "Data Modeling: Star & Snowflake Schemas",
            "Slowly Changing Dimensions (SCD Types 1, 2, 3)",
            "Change Data Capture (CDC)",
            "Advanced SQL (Window Functions, CTEs, Query Plans)",
            "Python for Data Engineering (Pandas, NumPy, PyArrow)",
        ],
        "architect_bridge": (
            "With 13.5 years in .NET and Azure SQL, you already understand normalized 3NF schemas, Entity Framework, "
            "indexes, and ACID transactions for OLTP workloads. Analytical Data Engineering flips that paradigm: "
            "instead of minimizing write amplification on row-stores, you optimize columnar read throughput (Parquet/Delta), "
            "denormalize into Kimball Star Schemas, track historical state with SCD Type 2, and shift from ETL (transform in-flight "
            "before load) to ELT (land raw immutable events in object storage, then transform via distributed compute)."
        ),
        "content_sections": [
            {
                "heading": "1. Analytical Paradigms: OLTP vs OLAP & ETL vs ELT",
                "body": (
                    "OLTP systems (Azure SQL, PostgreSQL) serve high-concurrency point lookups and normalized 3NF writes. "
                    "OLAP platforms (Fabric Warehouse, Snowflake, Databricks SQL) optimize vectorized columnar scans over billions of rows. "
                    "Modern cloud platforms favor **ELT**: extract raw payloads directly into immutable cloud object storage (ADLS Gen2 / OneLake), "
                    "then execute scalable transformations using SQL or Spark compute. Use **ETL** only when PII must be masked/tokenized prior to landing "
                    "or when legacy targets lack compute elasticity."
                ),
                "bullets": [
                    "Batch Processing: Scheduled micro/macro windows (hourly/daily) for SLA-tolerant reporting and ML feature backfills.",
                    "Streaming Processing: Event-driven sub-second/second pipelines (Event Hubs, Kafka, Spark Structured Streaming) for fraud, telemetry, and live inventory.",
                    "Data Warehouse: Schema-on-write, governed SQL, structured data. Data Lake: Schema-on-read, raw/unstructured files. Lakehouse: ACID transactions + governance directly on open lake storage (Delta/Iceberg).",
                    "Data Marts: Domain-aligned analytical slices (Finance, Supply Chain) served from the Gold layer.",
                ],
            },
            {
                "heading": "2. Data Formats, Modeling, SCD & Change Data Capture",
                "body": (
                    "Enterprise pipelines ingest **Structured** (RDBMS tables), **Semi-Structured** (JSON, XML, Parquet, Avro), and **Unstructured** "
                    "(PDFs, call transcripts, images for AI/RAG). Dimensional modeling organizes analytical Gold layers into **Fact tables** (measurable events) "
                    "and **Dimension tables** (descriptive context). **Star schemas** keep dimensions denormalized for single-hop joins in Power BI/Direct Lake; "
                    "**Snowflake schemas** normalize dimensions when storage/hierarchy reuse outweighs join overhead."
                ),
                "bullets": [
                    "SCD Type 1: Overwrite attribute in place (fixes typos, loses history).",
                    "SCD Type 2: Insert new versioned row with EffectiveFrom, EffectiveTo, IsCurrent (audit-grade historical accuracy).",
                    "SCD Type 3: Add PreviousValue column (tracks limited one-step change).",
                    "CDC (Change Data Capture): Log-based capture (Debezium, Azure SQL CDC, Fabric Mirroring) streams inserts/updates/deletes without heavy SELECT polling.",
                ],
            },
            {
                "heading": "3. Advanced SQL & Python (Pandas / NumPy)",
                "body": (
                    "Senior Data Architects bridge set-based SQL mastery with vectorized Python engineering. Master `ROW_NUMBER()`, `LAG()/LEAD()`, "
                    "`QUALIFY`, `MERGE` upserts, and recursive CTEs for deduplication and SCD2 computation. In Python, leverage **NumPy** vectorized arrays "
                    "and **Pandas** (with PyArrow backend) for rapid profiling, schema validation, and mid-scale transforms before scaling out to PySpark."
                ),
                "bullets": [
                    "Avoid Python row-by-row `.iterrows()` loops; use vectorized NumPy expressions or `np.where` / `pd.merge_asof`.",
                    "Use `MERGE INTO` idempotent upserts so pipeline retries never create duplicate fact rows.",
                ],
            },
        ],
        "code_examples": [
            {
                "title": "SCD Type 2 Deduplication & Windowed Upsert in Analytical SQL",
                "language": "sql",
                "code": (
                    "WITH ranked_cdc AS (\n"
                    "    SELECT\n"
                    "        customer_id,\n"
                    "        tier_name,\n"
                    "        region,\n"
                    "        updated_at,\n"
                    "        ROW_NUMBER() OVER (\n"
                    "            PARTITION BY customer_id\n"
                    "            ORDER BY updated_at DESC\n"
                    "        ) AS rn\n"
                    "    FROM bronze_crm_customers_cdc\n"
                    ")\n"
                    "SELECT customer_id, tier_name, region, updated_at\n"
                    "FROM ranked_cdc\n"
                    "WHERE rn = 1;"
                ),
            },
            {
                "title": "Vectorized Python/Pandas Profiling & Schema Guardrails",
                "language": "python",
                "code": (
                    "import numpy as np\n"
                    "import pandas as pd\n\n"
                    "def enrich_orders(df: pd.DataFrame) -> pd.DataFrame:\n"
                    "    df = df.copy()\n"
                    "    df['order_ts'] = pd.to_datetime(df['order_ts'], utc=True)\n"
                    "    df['net_revenue'] = np.where(\n"
                    "        df['discount_pct'] > 0,\n"
                    "        df['gross_amount'] * (1.0 - df['discount_pct'] / 100.0),\n"
                    "        df['gross_amount'],\n"
                    "    )\n"
                    "    return df.drop_duplicates(subset=['order_id'], keep='last')"
                ),
            },
        ],
        "mermaid_diagram": (
            "flowchart LR\n"
            "    OLTP[OLTP Sources & CDC] -->|Extract| Bronze[Bronze Raw Lake]\n"
            "    Stream[Events & Unstructured] -->|Stream| Bronze\n"
            "    Bronze -->|ELT Deduplicate + SCD2| Silver[Silver Conformed Lakehouse]\n"
            "    Silver -->|Star Schema Facts & Dims| Gold[Gold Data Marts]\n"
            "    Gold --> BI[Power BI / Direct Lake]\n"
            "    Gold --> AI[AI / RAG & ML Features]"
        ),
        "decision_matrix": [
            {
                "scenario": "High-concurrency transactional web API",
                "recommended": "Azure SQL / PostgreSQL (OLTP)",
                "rationale": "Row-level locking, sub-10ms point writes, 3NF integrity.",
            },
            {
                "scenario": "Enterprise multi-domain analytics + AI + streaming",
                "recommended": "Lakehouse (Delta / Fabric / Databricks)",
                "rationale": "Unified ACID storage for BI SQL, Spark ML, and unstructured AI inputs.",
            },
            {
                "scenario": "Strict SQL-only governed financial reporting",
                "recommended": "Cloud Data Warehouse (Fabric Warehouse / Snowflake)",
                "rationale": "Predictable T-SQL/ANSI SQL governance, zero Spark management.",
            },
        ],
        "quiz_questions": [
            {
                "question": "Which Slowly Changing Dimension strategy preserves complete historical state by inserting a new versioned row with EffectiveFrom and EffectiveTo dates?",
                "options": ["SCD Type 0", "SCD Type 1", "SCD Type 2", "SCD Type 3"],
                "answer_index": 2,
                "explanation": "SCD Type 2 tracks full history by closing the previous active record and inserting a new versioned record.",
            },
            {
                "question": "Why do modern cloud architectures prefer ELT over traditional ETL for analytical platforms?",
                "options": [
                    "ELT eliminates the need for data governance",
                    "ELT lands raw immutable data cheaply in object storage first, then leverages elastic cloud compute for transformations",
                    "ETL cannot read relational databases",
                    "ELT removes all schema validation",
                ],
                "answer_index": 1,
                "explanation": "ELT preserves raw replayable data in cloud storage and scales transformation on elastic SQL/Spark engines.",
            },
            {
                "question": "What advantage does a Star Schema provide over a heavily normalized Snowflake Schema for BI consumption?",
                "options": [
                    "Fewer join hops and faster analytical scan performance",
                    "Higher write concurrency for OLTP inserts",
                    "Automatic PII encryption",
                    "Eliminates fact tables",
                ],
                "answer_index": 0,
                "explanation": "Denormalized dimensions in a Star Schema minimize join depth for BI engines like Power BI Direct Lake.",
            },
        ],
        "related_certifications": ["DP-900", "DP-700", "PL-300"],
    },
    {
        "slug": "azure-data-factory",
        "title": "Azure Data Factory & Enterprise Ingestion Orchestration",
        "subtitle": "Pipelines, IR/SHIR, Copy Activity, Mapping Data Flows, Metadata-Driven Dynamic Pipelines, CI/CD & Migration",
        "order_index": 2,
        "difficulty": "Senior / Architect",
        "estimated_hours": 5.5,
        "topics": [
            "ADF Architecture & Control Plane",
            "Pipelines, Activities, Datasets & Linked Services",
            "Integration Runtimes (Azure, Self-Hosted IR, SSIS IR)",
            "Copy Activities & Mapping Data Flows",
            "Parameters, Variables & Expressions",
            "Triggers (Schedule, Tumbling Window, Storage Events)",
            "Incremental Loading & Watermark Pattern",
            "Metadata-Driven & Dynamic Pipelines",
            "Error Handling, Retry & Pipeline Monitoring",
            "Performance Optimization (DIU, Parallel Copy, Staging)",
            "CI/CD for ADF (Git Integration & ARM Templates)",
            "On-Premises to Azure Data Migration",
        ],
        "architect_bridge": (
            "Think of Azure Data Factory as cloud-native orchestration replacing legacy SSIS packages and brittle scheduled Windows services. "
            "As a .NET/Azure architect, map Linked Services to connection strings (backed by Key Vault + Managed Identity), Datasets to typed "
            "data contracts, Activities to workflow tasks, and Integration Runtimes to the network/compute execution boundary (with Self-Hosted IR "
            "bridging private on-premises SQL/Oracle networks securely over outbound HTTPS without opening inbound firewall ports)."
        ),
        "content_sections": [
            {
                "heading": "1. Core ADF Architecture & Integration Runtimes",
                "body": (
                    "ADF separates control-plane orchestration from data-plane execution via **Integration Runtimes (IR)**: "
                    "**Azure IR** handles public/managed-VNet cloud transfers; **Self-Hosted IR (SHIR)** runs on Windows VMs/containers inside customer "
                    "on-premises or private VNets to pull legacy data securely; **Azure-SSIS IR** lifts-and-shifts existing `.dtsx` packages during phased migrations."
                ),
                "bullets": [
                    "Always authenticate Linked Services with System/User-Assigned Managed Identities and Azure Key Vault.",
                    "Deploy SHIR in active-active high-availability node pairs (up to 4 nodes) for enterprise resilience.",
                ],
            },
            {
                "heading": "2. Metadata-Driven Dynamic Pipelines & Incremental Loading",
                "body": (
                    "Never build 200 hardcoded Copy pipelines for 200 ERP tables. Build **one metadata-driven master pipeline**: store source tables, "
                    "watermark columns, target paths, and partition keys in an Azure SQL control table. Use `Lookup` + `ForEach` (with controlled batch concurrency) "
                    "and dynamic dataset parameters (`@item().TableName`) to execute incremental watermark loads (`WHERE UpdatedAt > @watermark`)."
                ),
                "bullets": [
                    "Triggers: Schedule (wall-clock), Tumbling Window (stateful backfills with dependency chaining), Event-based (Event Grid BlobCreated).",
                    "Mapping Data Flows run on managed Spark clusters — use them for visual no-code transforms, or delegate heavy transforms to Databricks/Fabric Notebooks for lower cost and code-first Git control.",
                ],
            },
            {
                "heading": "3. Performance Tuning, Error Handling & CI/CD",
                "body": (
                    "Optimize Copy Activity throughput by tuning **Data Integration Units (DIUs)**, enabling **parallel copy partitions** on large RDBMS tables, "
                    "and using staged copy via Blob/ADLS for cross-cloud transfers. Implement `On Failure` and `On Completion` dependency paths for alerting via "
                    "Webhooks/Logic Apps. For CI/CD, integrate ADF with GitHub/Azure DevOps (`collaboration` branch -> `adf_publish` ARM templates -> Azure DevOps release gates)."
                ),
                "bullets": [
                    "Use Tumbling Window triggers with retry policies for deterministic historical backfills.",
                    "Monitor pipeline runs via Azure Monitor + Log Analytics workbooks for SLA breach alerts.",
                ],
            },
        ],
        "code_examples": [
            {
                "title": "ADF Dynamic Incremental Watermark Query Expression",
                "language": "json",
                "code": (
                    "{\n"
                    "  \"source\": {\n"
                    "    \"type\": \"AzureSqlSource\",\n"
                    "    \"sqlReaderQuery\": {\n"
                    "      \"value\": \"@concat('SELECT * FROM ', item().schema_name, '.', item().table_name, ' WHERE ', item().watermark_col, ' > ''', activity('GetWatermark').output.firstRow.last_loaded, ''' AND ', item().watermark_col, ' <= ''', pipeline().TriggerTime, '''')\",\n"
                    "      \"type\": \"Expression\"\n"
                    "    },\n"
                    "    \"partitionOption\": \"DynamicRange\",\n"
                    "    \"partitionSettings\": { \"partitionColumnName\": \"@item().partition_col\" }\n"
                    "  }\n"
                    "}"
                ),
            }
        ],
        "mermaid_diagram": (
            "flowchart TD\n"
            "    OnPrem[On-Premises SQL / ERP] -->|Outbound TLS 443| SHIR[Self-Hosted IR HA Pair]\n"
            "    Meta[(Metadata Control DB)] -->|Lookup Table List| Master[ADF Master Pipeline]\n"
            "    Master -->|ForEach Dynamic Params| SHIR\n"
            "    SHIR -->|Parallel Copy Parquet| ADLS[ADLS Gen2 Bronze]\n"
            "    Master -->|On Failure| Alert[Azure Monitor / Teams Webhook]"
        ),
        "decision_matrix": [
            {
                "scenario": "Copy 500 on-prem SQL tables into Azure ADLS Gen2",
                "recommended": "ADF Metadata-Driven Copy + SHIR",
                "rationale": "Zero-code parallel ingestion, secure private connectivity, watermark control table.",
            },
            {
                "scenario": "Complex Spark transformations on 10TB JSON",
                "recommended": "ADF Orchestration -> Databricks Notebook Activity",
                "rationale": "Better cost control, Git-tested PySpark unit tests, and Delta Lake optimizations than Mapping Data Flows.",
            },
        ],
        "quiz_questions": [
            {
                "question": "Which Integration Runtime is required to securely copy data from an on-premises SQL Server behind a corporate firewall without opening inbound ports?",
                "options": ["Azure Integration Runtime", "Self-Hosted Integration Runtime (SHIR)", "Managed VNet IR only", "Browser Runtime"],
                "answer_index": 1,
                "explanation": "SHIR initiates outbound HTTPS connections to the Azure Control Plane and executes data movement inside the customer network.",
            },
            {
                "question": "Which ADF trigger type supports stateful backfill dependencies and guaranteed slice-by-slice retry semantics?",
                "options": ["Schedule Trigger", "Storage Event Trigger", "Tumbling Window Trigger", "Manual Debug Trigger"],
                "answer_index": 2,
                "explanation": "Tumbling Window triggers maintain slice state, max concurrency, and dependency chains between time windows.",
            },
        ],
        "related_certifications": ["DP-700", "DP-203", "AZ-305"],
    },
    {
        "slug": "adls-gen2-medallion",
        "title": "Azure Data Lake Storage Gen2 & Medallion Architecture",
        "subtitle": "Hierarchical Namespace, RBAC & POSIX ACLs, Managed Identities, Partitioning, Parquet/Avro, Lifecycle & Bronze/Silver/Gold",
        "order_index": 3,
        "difficulty": "Architect",
        "estimated_hours": 4.5,
        "topics": [
            "ADLS Gen2 Storage Architecture",
            "Hierarchical Namespace (HNS) & ABFSS Protocol",
            "Containers & Directory Taxonomy",
            "Azure RBAC vs POSIX ACLs Security Model",
            "Managed Identities & Service Principals",
            "Data Partitioning Strategies",
            "File Formats: Parquet, Avro, CSV, JSON & Delta",
            "Data Lifecycle Management & Tiering",
            "Bronze, Silver & Gold Medallion Architecture",
            "Data Lake Performance Optimization",
        ],
        "architect_bridge": (
            "If you previously used Azure Blob Storage for .NET app uploads, ADLS Gen2 enables **Hierarchical Namespace (HNS)** on top of Blob storage. "
            "Without HNS, renaming a directory requires copying and deleting every object (`O(N)`). With HNS, directory renames and atomic commits are `O(1)` "
            "metadata operations — essential for Spark/Databricks job commits, POSIX folder ACLs, and high-throughput `abfss://` analytics."
        ),
        "content_sections": [
            {
                "heading": "1. HNS, Containers, RBAC & POSIX ACLs",
                "body": (
                    "ADLS Gen2 combines Azure Blob durability with a real directory tree. Use `abfss://<container>@<account>.dfs.core.windows.net/...` for Spark/Fabric engines. "
                    "Security operates in two layers: **Azure RBAC** (coarse-grained container/account access like *Storage Blob Data Contributor*) and **POSIX ACLs** "
                    "(fine-grained directory/file `rwx` permissions evaluated via Microsoft Entra security groups, requiring `x` traverse permission on parent folders)."
                ),
                "bullets": [
                    "Assign RBAC and ACLs exclusively to Entra ID Security Groups or Managed Identities — never individual user accounts.",
                    "Enable Soft Delete, Versioning (where compatible), and Private Endpoints for enterprise regulated workloads.",
                ],
            },
            {
                "heading": "2. File Formats, Partitioning & Medallion Layers",
                "body": (
                    "Choose formats deliberately: **Parquet** (columnar, compressed, predicate pushdown — ideal for analytical reads), **Avro** (row-based with embedded schema — ideal for Kafka/Event Hubs capture), "
                    "**JSON/CSV** (landing raw interoperability only — convert promptly). Organize storage into **Bronze** (immutable raw history), **Silver** (cleansed, deduplicated, conformed Delta tables), "
                    "and **Gold** (business-ready Star Schema aggregates and AI feature tables)."
                ),
                "bullets": [
                    "Avoid over-partitioning! Target 128 MB–1 GB files per partition; millions of tiny 10 KB files destroy metadata listing throughput.",
                    "Apply Lifecycle Management policies to move stale Bronze partitions from Hot -> Cool -> Archive after 30/90/365 days.",
                ],
            },
        ],
        "code_examples": [
            {
                "title": "Enterprise ADLS Gen2 Medallion Folder & Partition Convention",
                "language": "text",
                "code": (
                    "abfss://lakehouse@stenterpriseprod.dfs.core.windows.net/\n"
                    "├── bronze/sap_erp/orders/ingest_date=2026-12-01/part-0001.parquet\n"
                    "├── silver/core_commerce/dim_customer/          # Delta Lake + Unity Catalog\n"
                    "├── silver/core_commerce/fct_orders/            # Liquid Clustered by order_date\n"
                    "└── gold/executive_finance/monthly_revenue/       # Direct Lake / BI Ready"
                ),
            }
        ],
        "mermaid_diagram": (
            "flowchart LR\n"
            "    Raw[Raw Sources] -->|Append-Only| Bronze[Bronze Layer: Raw Parquet/JSON]\n"
            "    Bronze -->|Validate + Deduplicate + PII Mask| Silver[Silver Layer: Conformed Delta]\n"
            "    Silver -->|Star Schema + KPI Aggs| Gold[Gold Layer: Business Marts]\n"
            "    Bronze -->|Lifecycle 90d| Cool[Cool / Archive Tier]"
        ),
        "decision_matrix": [
            {
                "scenario": "Need fine-grained folder permissions for different business units in one container",
                "recommended": "POSIX ACLs + Entra Security Groups",
                "rationale": "RBAC applies at container/account scope; POSIX ACLs grant per-directory rwx isolation.",
            },
            {
                "scenario": "High-throughput streaming event archive",
                "recommended": "Avro or Parquet in Bronze",
                "rationale": "Avro preserves fast append & schema evolution; Parquet maximizes downstream Spark scan speed.",
            },
        ],
        "quiz_questions": [
            {
                "question": "Why is Hierarchical Namespace (HNS) critical for big data engines like Spark on ADLS Gen2?",
                "options": [
                    "It disables encryption at rest",
                    "It enables atomic O(1) directory renames and POSIX ACLs",
                    "It converts Parquet into CSV automatically",
                    "It eliminates the need for Entra ID",
                ],
                "answer_index": 1,
                "explanation": "HNS treats directories as first-class objects so Spark commit protocols and POSIX ACLs work atomically and fast.",
            },
        ],
        "related_certifications": ["DP-900", "DP-700", "AZ-305"],
    },
    {
        "slug": "databricks-spark",
        "title": "Azure Databricks, Apache Spark & Delta Lake",
        "subtitle": "Control/Data Plane, Spark Execution, PySpark & Spark SQL, Delta Lake ACID, Unity Catalog, Structured Streaming & Tuning",
        "order_index": 4,
        "difficulty": "Senior / Architect",
        "estimated_hours": 6.5,
        "topics": [
            "Databricks Control Plane vs Data Plane Architecture",
            "Apache Spark Architecture (Driver, Executors, DAG, Catalyst)",
            "PySpark & Spark SQL DataFrames",
            "Transformations (Narrow vs Wide) & Lazy Actions",
            "Delta Lake Internals (_delta_log, ACID, Time Travel)",
            "Delta Tables, Liquid Clustering & OPTIMIZE/VACUUM",
            "Unity Catalog (3-Level Namespace, Governance, Lineage)",
            "Databricks Workflows & Delta Live Tables",
            "Spark Structured Streaming & Watermarking",
            "Performance Tuning (AQE, Skew, Broadcast Joins)",
            "Databricks SQL & Serverless Warehouses",
        ],
        "architect_bridge": (
            "If you know LINQ's deferred `IQueryable<T>` execution in .NET, you already grasp Spark's **lazy evaluation**! "
            "Transformations (`filter`, `select`, `withColumn`) build an immutable logical DAG optimized by the Catalyst Optimizer; nothing executes "
            "until an Action (`count`, `write`, `collect`) triggers stage scheduling across distributed Worker Executors. **Delta Lake** adds an ACID "
            "transaction log (`_delta_log` JSON commits) directly over Parquet files in your customer's Azure storage."
        ),
        "content_sections": [
            {
                "heading": "1. Databricks & Spark Distributed Architecture",
                "body": (
                    "Azure Databricks separates the **Control Plane** (Microsoft/Databricks-managed web UI, notebooks, Workflows, Unity Catalog metastore) "
                    "from the **Data Plane** (compute clusters & VNet inside your Azure subscription reading your ADLS Gen2 directly). Inside Spark, the **Driver** "
                    "plans narrow transformations (map/filter — zero network shuffle) and wide transformations (`groupBy`, `join` — stage boundary requiring shuffle)."
                ),
                "bullets": [
                    "Adaptive Query Execution (AQE) dynamically coalesces shuffle partitions and switches skewed joins at runtime.",
                    "Use Broadcast Hash Joins (`F.broadcast(small_df)`) when joining large fact tables with dimensions < 100 MB to avoid expensive shuffles.",
                ],
            },
            {
                "heading": "2. Delta Lake, Unity Catalog & Structured Streaming",
                "body": (
                    "**Delta Lake** brings ACID transactions, schema enforcement/evolution, `MERGE INTO` upserts, and **Time Travel** (`VERSION AS OF`) to Parquet lakes. "
                    "**Unity Catalog** unifies governance across workspaces using a 3-level namespace (`catalog.schema.table`), column masking, row filters, and automated lineage. "
                    "**Structured Streaming** treats a live stream as an unbounded Delta table using **Auto Loader (`cloudFiles`)** and event-time **watermarks**."
                ),
                "bullets": [
                    "Replace legacy Hive partitioning + Z-ORDER with **Liquid Clustering (`CLUSTER BY`)** on modern Delta tables for automatic skew-free layout.",
                    "Run `VACUUM` thoughtfully (default 7-day retention) so Time Travel and concurrent readers never fail.",
                ],
            },
        ],
        "code_examples": [
            {
                "title": "PySpark Auto Loader + Delta MERGE Upsert with Broadcast Join",
                "language": "python",
                "code": (
                    "from pyspark.sql import functions as F\n"
                    "from delta.tables import DeltaTable\n\n"
                    "raw_df = (\n"
                    "    spark.readStream.format('cloudFiles')\n"
                    "    .option('cloudFiles.format', 'json')\n"
                    "    .option('cloudFiles.schemaLocation', 'abfss://bronze@st.dfs.core.windows.net/_schemas/orders')\n"
                    "    .load('abfss://bronze@st.dfs.core.windows.net/orders/')\n"
                    ")\n\n"
                    "def upsert_silver(microbatch_df, batch_id: int):\n"
                    "    deduped = microbatch_df.dropDuplicates(['order_id'])\n"
                    "    target = DeltaTable.forName(spark, 'prod_catalog.silver.fct_orders')\n"
                    "    (target.alias('t').merge(deduped.alias('s'), 't.order_id = s.order_id')\n"
                    "     .whenMatchedUpdateAll()\n"
                    "     .whenNotMatchedInsertAll()\n"
                    "     .execute())"
                ),
            }
        ],
        "mermaid_diagram": (
            "flowchart TD\n"
            "    CP[Databricks Control Plane: UI, Workflows, Unity Catalog] -->|Orchestrates| DP[Customer VNet Data Plane]\n"
            "    DP --> Driver[Spark Driver: Catalyst & DAG]\n"
            "    Driver -->|Narrow & Wide Stages| Exec[Spark Executors]\n"
            "    Exec -->|ACID _delta_log + Parquet| ADLS[(ADLS Gen2 Delta Tables)]\n"
            "    ADLS --> DBSQL[Databricks SQL Serverless]"
        ),
        "decision_matrix": [
            {
                "scenario": "Multi-cloud data & AI engineering with heavy PySpark/ML + custom libraries",
                "recommended": "Azure Databricks + Unity Catalog",
                "rationale": "Best-in-class Spark performance (Photon), MLflow, Mosaic AI, and open Delta/Iceberg interoperability.",
            },
            {
                "scenario": "Joining 2B-row Fact table with 50k-row Dimension table",
                "recommended": "Broadcast Hash Join + Liquid Clustering",
                "rationale": "Eliminates network shuffle of the 2B-row fact table across cluster executors.",
            },
        ],
        "quiz_questions": [
            {
                "question": "Which Delta Lake file tracks ACID transactions, table versions, and file-level statistics?",
                "options": ["_metadata.csv", "_delta_log JSON commit files", "hive-site.xml", "spark.lock"],
                "answer_index": 1,
                "explanation": "The _delta_log directory stores sequential JSON commit logs and Parquet checkpoints guaranteeing ACID isolation.",
            },
            {
                "question": "What does Spark's Adaptive Query Execution (AQE) optimize at runtime?",
                "options": [
                    "Converts Python into C# binaries",
                    "Coalesces shuffle partitions, switches join strategies, and mitigates data skew dynamically",
                    "Replaces Unity Catalog permissions",
                    "Disables lazy evaluation",
                ],
                "answer_index": 1,
                "explanation": "AQE uses runtime stage statistics to re-optimize shuffle partitions, join types, and skewed joins mid-query.",
            },
        ],
        "related_certifications": ["Databricks Data Engineer Associate", "Databricks Data Engineer Professional", "DP-700"],
    },
    {
        "slug": "microsoft-fabric",
        "title": "Microsoft Fabric, OneLake & Real-Time Intelligence",
        "subtitle": "Unified SaaS Architecture, OneLake, Shortcuts, Fabric Lakehouse & Warehouse, Direct Lake, Governance & Fabric vs Databricks/ADF",
        "order_index": 5,
        "difficulty": "Architect",
        "estimated_hours": 6.0,
        "topics": [
            "Microsoft Fabric Unified SaaS Architecture",
            "OneLake: One Copy for the Entire Enterprise",
            "Fabric Data Factory & Mirroring",
            "Fabric Lakehouse vs Fabric Warehouse",
            "Fabric Notebooks & Spark Pools",
            "OneLake Shortcuts (ADLS Gen2, AWS S3, GCS, Dataverse)",
            "Real-Time Intelligence (Eventstreams & KQL Databases)",
            "Power BI Integration & Direct Lake Mode",
            "Fabric Data Governance & Deployment Pipelines",
            "Fabric vs Azure Data Factory",
            "Fabric vs Azure Databricks",
            "Enterprise Fabric Capacity (F-SKU) Architecture",
        ],
        "architect_bridge": (
            "Historically on Azure you had to stitch together ADF + ADLS Gen2 + Azure Synapse + Power BI Premium with separate billing, VNet wiring, "
            "and duplicated copies of data. **Microsoft Fabric** unifies all of those workloads into one SaaS platform on **F-SKU capacity** backed by **OneLake** "
            "(built on ADLS Gen2 + Delta Parquet). For Power BI, **Direct Lake** reads Delta Parquet columns directly from OneLake into VertiPaq memory — "
            "combining Import-mode speed with DirectQuery freshness without scheduled dataset duplication!"
        ),
        "content_sections": [
            {
                "heading": "1. OneLake, Shortcuts & Zero-Copy Architecture",
                "body": (
                    "**OneLake** provides one tenant-wide logical data lake using open Delta-Parquet format. **Shortcuts** create zero-copy virtual pointers "
                    "to existing ADLS Gen2 containers, AWS S3 buckets, Google Cloud Storage, or Dataverse without moving bytes or paying duplicate storage."
                ),
                "bullets": [
                    "Fabric Lakehouse: Spark + Delta tables + T-SQL SQL Analytics Endpoint (read-only SQL over Spark-written tables).",
                    "Fabric Warehouse: Full transactional multi-table T-SQL engine (INSERT/UPDATE/DELETE/stored procs) writing open Delta files to OneLake.",
                ],
            },
            {
                "heading": "2. Real-Time Intelligence, Direct Lake & Enterprise Comparisons",
                "body": (
                    "**Real-Time Intelligence** ingests streaming telemetry via **Eventstreams** into **Eventhouse / KQL Databases** for sub-second log and IoT analytics. "
                    "When advising enterprise customers, clearly compare **Fabric vs ADF** (Fabric Data Factory runs inside unified SaaS capacity; standalone Azure Data Factory "
                    "remains strong for Azure PaaS VNet/SHIR-heavy ingestion) and **Fabric vs Databricks** (choose **Fabric** for Microsoft-centric BI/SQL/SaaS consolidation; "
                    "choose **Databricks** for multi-cloud, heavy custom ML/AI engineering, and fine-grained compute isolation — or combine both via **OneLake Shortcuts**!)."
                ),
                "bullets": [
                    "Note on Synapse: Microsoft Fabric is the strategic successor to Azure Synapse Analytics dedicated/serverless SQL and Synapse Spark.",
                    "Use Fabric Deployment Pipelines (Dev -> Test -> Prod) + Git integration for enterprise DataOps.",
                ],
            },
        ],
        "code_examples": [
            {
                "title": "KQL Query in Fabric Eventhouse for Real-Time Anomaly Detection",
                "language": "sql",
                "code": (
                    "TelemetryEvents\n"
                    "| where Timestamp > ago(15m)\n"
                    "| summarize avg_latency = avg(LatencyMs), p95 = percentile(LatencyMs, 95) by ServiceName, bin(Timestamp, 1m)\n"
                    "| where p95 > 450\n"
                    "| order by Timestamp desc"
                ),
            }
        ],
        "mermaid_diagram": (
            "flowchart TB\n"
            "    subgraph OneLake[OneLake: Single Delta-Parquet Copy]\n"
            "        Shortcuts[Shortcuts: ADLS Gen2 / S3 / Dataverse]\n"
            "        LH[Fabric Lakehouse]\n"
            "        WH[Fabric Warehouse T-SQL]\n"
            "        KQL[Eventhouse KQL DB]\n"
            "    end\n"
            "    FDF[Fabric Data Factory / Mirroring] --> OneLake\n"
            "    ES[Eventstreams] --> KQL\n"
            "    OneLake -->|Direct Lake Zero-Copy| PBI[Power BI Semantic Models]\n"
            "    OneLake --> Purview[Microsoft Purview Governance]"
        ),
        "decision_matrix": [
            {
                "scenario": "Microsoft-first enterprise consolidating Synapse, ADF, and Power BI",
                "recommended": "Microsoft Fabric (DP-700 / DP-600)",
                "rationale": "Single F-SKU capacity, Direct Lake Power BI speed, OneLake zero-copy governance.",
            },
            {
                "scenario": "Already invested in Databricks Unity Catalog + need Power BI speed",
                "recommended": "Databricks Silver/Gold + OneLake Shortcuts -> Fabric Direct Lake",
                "rationale": "Zero data movement: Databricks writes Delta on ADLS Gen2; Fabric Shortcuts expose it instantly to Power BI.",
            },
        ],
        "quiz_questions": [
            {
                "question": "How does Power BI Direct Lake mode achieve Import-like performance without scheduled dataset imports?",
                "options": [
                    "By caching CSV files in the browser",
                    "By loading Delta-Parquet column segments directly from OneLake into Power BI VertiPaq memory on demand",
                    "By translating DAX into MapReduce",
                    "By replicating tables into Azure SQL DB",
                ],
                "answer_index": 1,
                "explanation": "Direct Lake natively mounts Delta-Parquet files from OneLake into the VertiPaq in-memory engine.",
            },
            {
                "question": "Which Fabric feature lets you query existing AWS S3 or ADLS Gen2 Delta tables without copying the underlying files?",
                "options": ["Tumbling Windows", "OneLake Shortcuts", "Linked Services", "PolyBase"],
                "answer_index": 1,
                "explanation": "OneLake Shortcuts create virtual references to external cloud storage locations with zero data duplication.",
            },
        ],
        "related_certifications": ["DP-700", "DP-600", "PL-300"],
    },
    {
        "slug": "modern-data-ecosystem",
        "title": "Modern Data Ecosystem, Governance & Architecture Selection",
        "subtitle": "Snowflake, Kafka, Airflow, Iceberg, dbt, Event Hubs, Synapse, Purview, Data Quality, DataOps & Enterprise Selection",
        "order_index": 6,
        "difficulty": "Architect / Advisor",
        "estimated_hours": 6.0,
        "topics": [
            "Azure Synapse Analytics (Legacy vs Modern Positioning)",
            "Azure SQL Database in Data Architectures",
            "Snowflake Data Cloud",
            "Apache Kafka & Azure Event Hubs",
            "Apache Airflow Orchestration",
            "Apache Iceberg Open Table Format",
            "dbt (Data Build Tool) Analytics Engineering",
            "Microsoft Purview Governance, Catalog & Lineage",
            "Data Quality, Observability & DataOps",
            "Enterprise Architecture Design Patterns & Cost Optimization",
        ],
        "architect_bridge": (
            "As a Data Engineering Advisor or Solutions Architect, customers won't always be pure-Microsoft. You will walk into enterprises running "
            "Snowflake on Azure, Kafka on AKS, Airflow for multi-cloud DAGs, and dbt Core in GitHub Actions. Your superpower is knowing **when to recommend** "
            "each tool, how **Iceberg vs Delta** converge (via Delta UniForm / Iceberg REST catalog), and how **Microsoft Purview** governs the entire estate."
        ),
        "content_sections": [
            {
                "heading": "1. Cross-Platform Data Engineering Technologies",
                "body": (
                    "Understand each specialized platform's sweet spot: **Snowflake** excels at low-ops multi-cloud SQL warehousing, dynamic tables, and cross-org data sharing. "
                    "**dbt** brings software engineering rigor (modular SQL `ref()`, schema tests, docs, CI/CD) to the T in ELT. **Apache Airflow** orchestrates heterogeneous "
                    "Python/cloud DAGs across vendors. **Apache Kafka** (and **Azure Event Hubs** with its Kafka-compatible endpoint) backbone durable event streaming. "
                    "**Apache Iceberg** rivals Delta Lake as the vendor-neutral open table format across Snowflake, Trino, AWS, and Databricks."
                ),
                "bullets": [
                    "Azure Synapse Analytics: Maintain existing deployments, but advise Microsoft Fabric for new greenfield Microsoft-native analytics initiatives.",
                    "Azure SQL Database: Use as operational OLTP store, metadata control DB for ADF, or low-latency serving store for <4TB transactional lookups.",
                ],
            },
            {
                "heading": "2. Governance, Data Quality, DataOps & Cost Optimization",
                "body": (
                    "**Microsoft Purview** delivers unified data cataloging, automated PII classification, cross-system lineage (ADF -> ADLS -> Databricks -> Power BI), "
                    "and data estate health scoring. Pair Purview with **Data Quality** contracts (Great Expectations, dbt tests, Soda) and **DataOps** (automated CI/CD, "
                    "ephemeral dev environments, cluster auto-termination, spot workers, and query-warehouse auto-suspend) to cut cloud waste by 30-50%."
                ),
                "bullets": [
                    "Implement Data Contracts between upstream .NET API producers and downstream Data Engineering consumers to stop silent breaking schema changes.",
                ],
            },
        ],
        "code_examples": [
            {
                "title": "dbt Incremental Model with Data Quality Schema Tests",
                "language": "sql",
                "code": (
                    "{{ config(materialized='incremental', unique_key='event_id', incremental_strategy='merge') }}\n\n"
                    "SELECT\n"
                    "    event_id,\n"
                    "    customer_id,\n"
                    "    event_ts,\n"
                    "    revenue_usd\n"
                    "FROM {{ source('silver', 'clean_events') }}\n"
                    "{% if is_incremental() %}\n"
                    "WHERE event_ts >= (SELECT MAX(event_ts) FROM {{ this }})\n"
                    "{% endif %}"
                ),
            }
        ],
        "mermaid_diagram": (
            "flowchart LR\n"
            "    Events[Kafka / Azure Event Hubs] -->|Stream| Lake[(Delta / Iceberg Lakehouse)]\n"
            "    Airflow[Apache Airflow DAGs] -->|Orchestrate| dbt[dbt Core Transforms]\n"
            "    dbt --> Snowflake[Snowflake / Fabric Warehouse]\n"
            "    Purview[Microsoft Purview] -.->|Lineage & Governance| Lake\n"
            "    Purview -.->|Lineage & Governance| Snowflake"
        ),
        "decision_matrix": [
            {
                "scenario": "Multi-cloud SQL analytics + zero cluster ops + data sharing",
                "recommended": "Snowflake + dbt + Airflow",
                "rationale": "Decoupled compute warehouses scale independently across AWS/Azure/GCP with SQL-first governance.",
            },
            {
                "scenario": "Managed Kafka-compatible ingestion on Azure without managing Zookeeper/KRaft",
                "recommended": "Azure Event Hubs (Kafka endpoint)",
                "rationale": "Drop-in Kafka protocol support with native Azure RBAC, Private Link, and Capture to ADLS.",
            },
            {
                "scenario": "Enterprise data catalog, lineage, and compliance across hybrid Azure & multi-cloud",
                "recommended": "Microsoft Purview",
                "rationale": "Automated scanning, sensitivity labeling, and end-to-end lineage across SQL, ADF, Fabric, and Databricks.",
            },
        ],
        "quiz_questions": [
            {
                "question": "Which tool brings modular SQL dependencies, automated schema tests, and documentation specifically to the Transform (T) layer inside warehouses and lakehouses?",
                "options": ["Apache Kafka", "dbt (Data Build Tool)", "Self-Hosted IR", "Azure Key Vault"],
                "answer_index": 1,
                "explanation": "dbt compiles modular Jinja-SQL models and executes automated data quality assertions directly inside the target warehouse/lakehouse.",
            },
            {
                "question": "Which Azure service provides a managed Kafka-compatible event streaming endpoint with zero broker cluster management?",
                "options": ["Azure Data Factory", "Azure Event Hubs", "Azure SQL Database", "Azure Synapse Serverless"],
                "answer_index": 1,
                "explanation": "Azure Event Hubs exposes a Kafka protocol surface natively while remaining fully PaaS.",
            },
        ],
        "related_certifications": ["DP-700", "AZ-305", "Databricks Data Engineer Associate"],
    },
]
