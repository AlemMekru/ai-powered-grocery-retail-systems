"""
Grocery Retail Systems - Oracle Pricing ETL Loader

Loads validated retail pricing data into Oracle Database.
Supports batch inserts, transaction rollback and reconciliation.
"""

import csv
import logging
import os
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

import oracledb
from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parents[1]

INPUT_FILE = ROOT / "data/input/pricing_valid.csv"
VALIDATOR = ROOT / "etl/validate_pricing.py"
LOG_FILE = ROOT / "data/output/oracle_load.log"

BATCH_SIZE = 1000

load_dotenv(ROOT / ".env")

LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(LOG_FILE)
    ]
)


def validate_input():
    logging.info("Starting pre-import validation")

    subprocess.run(
        [sys.executable, str(VALIDATOR), str(INPUT_FILE)],
        cwd=ROOT,
        check=True
    )

    logging.info("Pre-import validation successful")


def extract_data():
    stores = {}
    products = {}
    prices = []

    with INPUT_FILE.open(
        newline="",
        encoding="utf-8-sig"
    ) as file:

        for row in csv.DictReader(file):
            store_id = row["store_id"]
            sku = row["sku"]

            stores[store_id] = (
                store_id,
                f"Grocery Store {store_id}",
                "BC"
            )

            product = (
                sku,
                row["product_name"],
                row["category"]
            )

            if sku in products and products[sku] != product:
                raise ValueError(
                    f"Inconsistent product data for {sku}"
                )

            products[sku] = product

            prices.append((
                store_id,
                sku,
                Decimal(row["regular_price"]),
                Decimal(row["promotional_price"]),
                row["currency"]
            ))

    logging.info("Stores extracted: %d", len(stores))
    logging.info("Products extracted: %d", len(products))
    logging.info("Prices extracted: %d", len(prices))

    if (len(stores), len(products), len(prices)) != (
        300, 100, 30000
    ):
        raise ValueError("Unexpected source record counts")

    return list(stores.values()), list(products.values()), prices


def insert_batches(cursor, sql, records, name):
    for start in range(0, len(records), BATCH_SIZE):
        batch = records[start:start + BATCH_SIZE]
        cursor.executemany(sql, batch)

    logging.info("%s inserted: %d", name, len(records))


def load_data(stores, products, prices):

    with oracledb.connect(
        user=os.environ["ORACLE_USER"],
        password=os.environ["ORACLE_PASSWORD"],
        dsn=os.environ["ORACLE_DSN"]
    ) as connection:

        logging.info("Oracle connection established")

        try:
            with connection.cursor() as cursor:

                cursor.execute("""
                    SELECT
                        (SELECT COUNT(*) FROM stores),
                        (SELECT COUNT(*) FROM products),
                        (SELECT COUNT(*) FROM product_prices)
                    FROM dual
                """)

                if cursor.fetchone() != (0, 0, 0):
                    raise RuntimeError(
                        "Initial load blocked: tables contain data"
                    )

                insert_batches(
                    cursor,
                    """
                    INSERT INTO stores (
                        store_id, store_name, province
                    )
                    VALUES (:1, :2, :3)
                    """,
                    stores,
                    "Stores"
                )

                insert_batches(
                    cursor,
                    """
                    INSERT INTO products (
                        sku, product_name, category
                    )
                    VALUES (:1, :2, :3)
                    """,
                    products,
                    "Products"
                )

                insert_batches(
                    cursor,
                    """
                    INSERT INTO product_prices (
                        store_id,
                        sku,
                        regular_price,
                        promotional_price,
                        currency
                    )
                    VALUES (:1, :2, :3, :4, :5)
                    """,
                    prices,
                    "Product prices"
                )

                cursor.execute("""
                    SELECT
                        (SELECT COUNT(*) FROM stores),
                        (SELECT COUNT(*) FROM products),
                        (SELECT COUNT(*) FROM product_prices)
                    FROM dual
                """)

                actual = cursor.fetchone()
                expected = (len(stores), len(products), len(prices))

                if actual != expected:
                    raise RuntimeError(
                        f"Reconciliation failed: "
                        f"expected={expected}, actual={actual}"
                    )

                logging.info("Record reconciliation successful")

                connection.commit()

                logging.info("Transaction committed successfully")

        except Exception:
            connection.rollback()
            logging.error("Transaction rolled back")
            raise


def main():
    try:
        logging.info("Starting Oracle pricing ETL")

        validate_input()

        stores, products, prices = extract_data()

        load_data(stores, products, prices)

        logging.info("ORACLE PRICING IMPORT SUCCESSFUL")
        return 0

    except subprocess.CalledProcessError as error:
        logging.error("Validation failed. Import blocked")
        return error.returncode

    except Exception:
        logging.exception("Oracle pricing import failed")
        return 2


if __name__ == "__main__":
    sys.exit(main())