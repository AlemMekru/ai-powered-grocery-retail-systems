# AI-Powered Mission-Critical Grocery Retail Systems

**Enterprise Application Support, Incident Management & Workflow Automation**

[**Alem Mekru**](https://github.com/AlemMekru) · Senior Software Engineer · MSc in Artificial Intelligence · PhD Researcher in Applied AI

Before stores open, a retail support team needs to know whether each store has one approved promotional price for every product. If the overnight feed fails, the team must identify the affected records, explain the failure and verify the correction before the next import.

This independent engineering project simulates that workflow across **300 stores, 100 products and 30,000 store-specific prices**. It connects batch job monitoring, application diagnostics, data recovery and Oracle reconciliation using synthetic retail data.

**Current release** · Pricing validation and recovery use deterministic rules. The planned AI component will help analysts interpret job logs and propose next steps. An operator will retain control over recovery decisions.

[Incident report](incidents/INC-001/README.md) · [Control-M execution report](docs/controlm-execution-report.md) · [Run the demo](#reproduce-the-incident) · [Roadmap](#roadmap)

## Business scenarios

| Operational question | How the current release answers it |
| --- | --- |
| Is the overnight promotion file ready to import? | Check required fields, prices, currency and duplicate store–product pairs. |
| Why did the batch job fail? | Trace the Control-M result through the API response to the exact CSV line, store, SKU and conflicting prices. |
| Which price should the store use? | Compare incoming rows with the approved reference file and quarantine unmatched records. |
| Is the corrected file complete? | Revalidate the recovered file and verify that all 30,000 unique prices remain. |
| Did Oracle receive the approved baseline? | Reconcile row counts before commit and verify the committed data from a separate SQL session. |

## Technology stack

| Component | Technology | Implementation |
| --- | --- | --- |
| Workload automation | BMC Control-M Workbench 9.20.200, Automation API | [JSON job definitions](controlm/workflows/) for baseline and incident validation |
| Application services | C#, ASP.NET Core 10, Kestrel | [REST API](src/GroceryRetail.Api/Program.cs) for health checks, validation and execution logs |
| Data integration | Python 3.12, CSV, python-oracledb | [ETL scripts](etl/) for generation, validation, quarantine, recovery and batch loading |
| Relational database | Oracle Database 26ai via FreeSQL, SQL | [Store, product and pricing tables](database/scripts/001_create_retail_schema.sql) with primary keys, foreign keys and check constraints |
| Infrastructure | Ubuntu Server 24.04 LTS, Docker Engine | Control-M runs in a container. The API and Python scripts run on the host. |
| Operations | Bash, curl, awk | HTTP checks and conversion of validation failures into job exit codes |
| Version control | Git, GitHub | Source, workflows, SQL scripts, synthetic test data and incident documentation |

## Implementation status

- [x] Deploy Control-M Workbench on Ubuntu with Docker and verify Automation API authentication.
- [x] Execute the [baseline job](controlm/workflows/nightly_pricing_validation.json) and inspect its status, output and event log.
- [x] Reproduce a [failed pricing job](controlm/workflows/pricing_incident_001.json) and trace it to one conflicting record.
- [x] Run recovery manually, quarantine the extra row and verify the recovered file through the API.
- [x] Load the approved baseline into Oracle and independently verify 30,400 rows across three tables.
- [ ] Schedule recurring runs and add an operator approval step before automated recovery.
- [ ] Evaluate AI-assisted diagnosis against documented incidents.

## System architecture

```mermaid
flowchart TD
    J["Control-M job in Docker"] -->|POST scenario| A["ASP.NET Core API"]
    A --> V["Python validator"]
    V -->|API requests only| H["HTTP 200 or 422"]
    H --> S["Control-M job status"]
    R["Operator runs recovery"] --> Q["Quarantine CSV"]
    R --> F["Recovered CSV"]
    F -->|Revalidate| V
    B["Approved baseline CSV"] -->|Reference| R
    B --> L["Operator runs Oracle loader"]
    L -->|Local validation| V
    L -->|After successful validation| D["Oracle batch insert and reconciliation"]
```

The two Control-M jobs were run on demand. The Oracle loader independently calls the validator and checks its exit code. Only the API path produces an HTTP response. Recovery and database loading are separate operator actions.

## INC-001 · Conflicting promotional prices

At store `STR002`, the approved promotional price for `SKU00001` was **CAD 4.00**. A second row listed **CAD 0.01**. Both prices were positive and below the regular price of CAD 4.70, so a range check alone would have accepted either one. Comparing the two rows with the approved feed showed which price to keep.

| Stage | Observed result |
| --- | --- |
| Baseline | Control-M reported `Ended OK` for 30,000 valid rows. |
| Detection | The incident file contained 30,001 rows and 30,000 unique store–product pairs. Control-M reported `Ended Not OK` with exit code 1. |
| Investigation | Lines 102 and 30,002 disagreed on the promotional price for bananas at `STR002`, SKU `SKU00001`. The approved feed matched line 102. |
| Recovery | An operator ran the recovery script against the approved reference. It quarantined one row and preserved the original input. |
| Verification | The recovered file passed validation with 30,000 unique rows and zero errors. The API returned HTTP 200. |

The discrepancy was **CAD 3.99 per unit**. The simulation did not model sales or financial losses.

## Engineering objectives

- **Make failures diagnosable.** Connect job output to an execution ID and a specific source record so another analyst can reproduce the issue.
- **Preserve evidence.** Keep the original incident file and write rejected rows separately with their source line numbers.
- **Protect the database.** Validate before loading, enforce a unique store–SKU pair and roll back failed imports.
- **Verify recovery independently.** Check the recovered file and use SQL to verify the approved baseline in Oracle.

## Reproduce the incident

Run from the repository root with Python 3.12. The included CSV files let you start directly with validation. To regenerate the synthetic inputs, run `python3 etl/generate_retail_data.py`.

```bash
python3 etl/validate_pricing.py data/input/pricing_valid.csv

# Expected failure for INC-001
python3 etl/validate_pricing.py data/input/pricing_incident_001.csv
echo "Expected exit code 1, received $?"

python3 etl/recover_pricing.py
python3 etl/validate_pricing.py data/output/pricing_recovered.csv
```

Inspect [the quarantined record](data/output/pricing_quarantine.csv) and compare it with the [approved feed](data/input/pricing_valid.csv).

## Test the API

With the .NET 10 SDK and Python 3 available, start the API from the repository root.

```bash
dotnet run --project src/GroceryRetail.Api --urls http://127.0.0.1:5080
```

In a second terminal, run the following checks.

```bash
curl -i http://127.0.0.1:5080/api/health
for scenario in valid incident recovered; do
  curl -i -X POST "http://127.0.0.1:5080/api/pricing/validate?scenario=$scenario"
  echo
done
```

Expect HTTP 200 for health, 200 for valid, 422 for incident and 200 for recovered. The recovered scenario reads an existing recovery file.

**Control-M setup.** The workflow definitions use the lab's Docker bridge gateway at `172.17.0.1:5080`. The loopback-only command above supports local tests. For container access, bind the API to the host's Docker bridge address as well and adjust both workflow URLs to match. Keep the demo on an isolated development network.

## Load and reconcile Oracle data

The [initial loader](etl/load_pricing_oracle.py) validates `pricing_valid.csv`, checks that the target tables are empty, inserts batches of up to 1,000 rows and reconciles counts before committing. It rolls back on insertion or reconciliation errors. The verified load used the approved baseline file.

1. Run [001_create_retail_schema.sql](database/scripts/001_create_retail_schema.sql) once in an empty Oracle schema.
2. Set `ORACLE_USER`, `ORACLE_PASSWORD` and `ORACLE_DSN` privately in the loader's environment. Use the TCPS connection details from your database provider. Keep credentials out of Git.
3. Run the loader from the repository root using the tested dependencies.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install oracledb==26.2.0 python-dotenv==1.2.4
python etl/load_pricing_oracle.py
```

A separate Oracle worksheet query confirmed **300 stores, 100 products and 30,000 prices** after commit.

```sql
SELECT 'STORES' AS table_name, COUNT(*) AS record_count FROM stores
UNION ALL
SELECT 'PRODUCTS', COUNT(*) FROM products
UNION ALL
SELECT 'PRODUCT_PRICES', COUNT(*) FROM product_prices;
```

Use this lookup to check the affected item against the approved baseline. Expect CAD 4.70 regular and CAD 4.00 promotional.

```sql
SELECT s.store_id, p.sku, p.product_name,
       pp.regular_price, pp.promotional_price, pp.currency
FROM product_prices pp
JOIN stores s ON s.store_id = pp.store_id
JOIN products p ON p.sku = pp.sku
WHERE s.store_id = 'STR002' AND p.sku = 'SKU00001';
```

## Roadmap

The following scenarios and technologies are planned or under consideration.

| Area | Proposed work |
| --- | --- |
| AI-assisted incident diagnosis | Evaluate whether an LLM can summarize a failed job, cite the relevant log lines and recommend checks using retrieval-augmented generation (RAG) over runbooks. |
| Human oversight | Explore read-only access to diagnostic tools through Model Context Protocol (MCP). Require human approval before any corrective action. |
| Database troubleshooting | Use Oracle execution plans to investigate slow queries and explore PL/SQL for reconciliation and audit procedures. |
| Retail operations | Extend the simulation to inventory reconciliation, point-of-sale transaction exceptions and supplier feed validation. |
| Application server support | Explore a Java service on WildFly to simulate failures across application boundaries. |

## Author

**[Alem Mekru](https://github.com/AlemMekru)** · Burnaby, British Columbia, Canada  
Senior Software Engineer | MSc in Artificial Intelligence | PhD Researcher in Applied AI

My work spans enterprise software engineering and applied AI. I’m interested in how support teams can use AI to investigate operational failures while keeping each recommendation traceable to evidence and each recovery decision under human control.

## License

[MIT](LICENSE)

