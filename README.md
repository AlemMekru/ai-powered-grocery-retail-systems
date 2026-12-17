# Grocery Retail Pricing & Incident Recovery

A simulated grocery pricing feed contained two promotional prices for the same item at one store. The approved price was **CAD 4.00**. The duplicate listed **CAD 0.01**. The validator rejected the file, the API returned HTTP 422, and Control-M recorded a failed job.

This application support lab covers **300 simulated stores, 100 products and 30,000 store–product prices**. All data is synthetic. The first release uses rule-based validation. AI-assisted incident analysis is planned.

[Incident investigation](incidents/INC-001/README.md) · [Control-M execution report](docs/controlm-execution-report.md) · [Oracle schema](database/scripts/001_create_retail_schema.sql)

## Incident INC-001

| Stage | Observed result |
| --- | --- |
| Baseline | Control-M reported `Ended OK` for 30,000 valid rows. |
| Detection | The incident file contained 30,001 rows and 30,000 unique store–product pairs. Control-M reported `Ended Not OK` with exit code 1. |
| Investigation | Lines 102 and 30,002 disagreed on the promotional price for bananas at `STR002`, SKU `SKU00001`. The approved feed matched line 102. |
| Recovery | An operator ran the recovery script against the approved reference. It quarantined one row and preserved the original input. |
| Verification | The recovered file passed validation with 30,000 unique rows and zero errors. The API returned HTTP 200. |

The price difference was CAD 3.99 per unit. No sales or losses were observed in this simulation. Both prices satisfy the database price-range check, so the approved reference is essential for deciding which value to keep.

## How the pieces fit together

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

## License

[MIT](LICENSE)
