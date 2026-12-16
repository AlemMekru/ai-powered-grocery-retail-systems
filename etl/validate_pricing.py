import csv
import sys
import logging
from decimal import Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "data" / "output"
OUTPUT.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(OUTPUT / "pricing_validation.log"),
        logging.StreamHandler()
    ]
)

REQUIRED_FIELDS = [
    "store_id",
    "sku",
    "product_name",
    "category",
    "regular_price",
    "promotional_price",
    "currency"
]


def validate_pricing(filepath):

    seen = {}
    errors = []
    total = 0

    logging.info("Starting grocery pricing validation")
    logging.info("Input file: %s", filepath.name)

    with open(filepath, encoding="utf-8", newline="") as file:

        reader = csv.DictReader(file)

        if not set(REQUIRED_FIELDS).issubset(reader.fieldnames or []):
            logging.error("Invalid CSV header")
            return 2

        for line, row in enumerate(reader, start=2):

            total += 1

            if any(not (row.get(f) or "").strip()
                   for f in REQUIRED_FIELDS):
                errors.append(f"Line {line}: Missing required field")
                continue

            store = row["store_id"].strip()
            sku = row["sku"].strip()
            key = (store, sku)

            try:
                regular = Decimal(row["regular_price"])
                promo = Decimal(row["promotional_price"])

                if not regular.is_finite() or not promo.is_finite():
                    raise InvalidOperation

            except InvalidOperation:
                errors.append(
                    f"Line {line}: Invalid price for {store}/{sku}"
                )
                continue

            if regular <= 0 or promo <= 0:
                errors.append(
                    f"Line {line}: Non-positive price for {store}/{sku}"
                )

            if promo > regular:
                errors.append(
                    f"Line {line}: Promotional price exceeds regular price "
                    f"for {store}/{sku}"
                )

            if row["currency"].strip() != "CAD":
                errors.append(
                    f"Line {line}: Invalid currency for {store}/{sku}"
                )

            if key in seen:
                previous = seen[key]

                if previous != (regular, promo):
                    errors.append(
                        f"INC-001 | Line {line} | "
                        f"Conflicting duplicate pricing | "
                        f"Store={store} | SKU={sku} | "
                        f"OriginalPromo={previous[1]} | "
                        f"IncomingPromo={promo}"
                    )
                else:
                    errors.append(
                        f"Line {line}: Duplicate record {store}/{sku}"
                    )
            else:
                seen[key] = (regular, promo)

    logging.info("Records processed: %s", total)
    logging.info("Unique records: %s", len(seen))
    logging.info("Validation errors: %s", len(errors))

    if not total:
        logging.error("VALIDATION FAILED: Empty pricing file")
        return 1

    if errors:
        for error in errors:
            logging.error(error)

        logging.error("VALIDATION FAILED - Price import blocked")
        return 1

    logging.info("VALIDATION SUCCESSFUL - Ready for import")
    return 0


if __name__ == "__main__":

    if len(sys.argv) != 2:
        print("Usage: python3 validate_pricing.py <csv_file>")
        sys.exit(2)

    try:
        sys.exit(validate_pricing(Path(sys.argv[1])))
    except (OSError, csv.Error, UnicodeError) as error:
        logging.error("Unable to process file: %s", error)
        sys.exit(2)