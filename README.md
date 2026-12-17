# AI-Powered Mission-Critical Grocery Retail Systems

**Grocery pricing validation and incident recovery** · Built by [Alem Mekru](https://github.com/AlemMekru)

I built this project to show how an application support team can catch conflicting promotional prices before a grocery chain imports them, investigate a failed overnight job, and verify that the corrected file is safe to load.

The simulation covers **300 stores, 100 products and 30,000 store-specific prices**. It uses synthetic data so anyone can reproduce the failure and recovery without access to a retailer’s systems.

**Current release:** Rule-based validation, incident recovery and Oracle reconciliation. The project title reflects a longer-term goal of adding AI-assisted incident analysis. The current workflow uses no AI model.

[Incident investigation](incidents/INC-001/README.md) · [Control-M execution report](docs/controlm-execution-report.md) · [Oracle schema](database/scripts/001_create_retail_schema.sql) · [About the author](#about-the-author)

## What the system does

| Support task | Implementation |
| --- | --- |
| Monitor a pricing batch | BMC Control-M Workbench runs in Docker and calls a C# ASP.NET Core 10 API on Ubuntu. |
| Diagnose a failure | The Python validator identifies the conflicting store, SKU, line number and prices. The API returns HTTP 422 and the Control-M job fails. |
| Recover the feed | An operator runs a Python script to compare the incident file with the approved feed, quarantine the extra row and preserve the original evidence. |
| Verify the data | The operator revalidates the recovered CSV. A separate Oracle ETL process loads the approved baseline and reconciles row counts before committing. |

## INC-001 · Two prices for the same bananas

At store `STR002`, the approved promotional price for `SKU00001` was **CAD 4.00**. A second row listed **CAD 0.01**. Both prices were positive and below the regular price of CAD 4.70, so a range check alone would have accepted either one. Comparing the two rows with the approved feed showed which price to keep.

| Stage | Observed result |
| --- | --- |
| Baseline | Control-M reported `Ended OK` for 30,000 valid rows. |
| Detection | The incident file contained 30,001 rows and 30,000 unique store–product pairs. Control-M reported `Ended Not OK` with exit code 1. |
| Investigation | Lines 102 and 30,002 disagreed on the promotional price for bananas at `STR002`, SKU `SKU00001`. The approved feed matched line 102. |
| Recovery | An operator ran the recovery script against the approved reference. It quarantined one row and preserved the original input. |
| Verification | The recovered file passed validation with 30,000 unique rows and zero errors. The API returned HTTP 200. |

The discrepancy was **CAD 3.99 per unit**. The simulation did not model sales or financial losses.

## System architecture

```mermaid
flowchart TD
    C["Control-M Workbench in Docker"] -->|HTTP POST| A["ASP.NET Core 10 API on Ubuntu"]
    A --> V["Python pricing validator"]
    V -->|Exit code and logs| A
    A -->|HTTP response| C
    R["Operator runs recovery script"] --> Q["Quarantined row"]
    R --> F["Recovered CSV"]
    F -->|Revalidation| V
    L["Operator runs Oracle loader"] -->|Checks approved CSV| V
    L -->|After validation| D["Oracle Database 26ai"]
```

The two [Control-M workflows](controlm/workflows/) were run on demand. They exercise validation for the approved feed and the incident feed. Recovery and the initial Oracle load were separate operator actions.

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

## About the author

**[Alem Mekru](https://github.com/AlemMekru)** · Alemzewd Mekru Alemayehu · Burnaby, British Columbia, Canada

I’m a software engineer with 13 years of experience building and supporting StakeTracker at SustaiNet Software International. My work included diagnosing production issues across C#, ASP.NET, SQL Server and third-party integrations, testing fixes and coordinating releases.

I built this independent project to bring that experience into grocery retail. My focus was on the evidence a support analyst needs to explain a failed job, decide which record to quarantine and confirm that recovery worked. I designed the Oracle schema, wrote the API and Python scripts, configured the Control-M workflows and documented the incident.

## License

[MIT](LICENSE)

