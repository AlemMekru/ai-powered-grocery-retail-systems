import csv
import logging
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

INPUT = DATA / "input"
OUTPUT = DATA / "output"

OUTPUT.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(OUTPUT / "pricing_recovery.log"),
        logging.StreamHandler()
    ]
)


def read_csv(filepath):
    with open(filepath, encoding="utf-8", newline="") as file:
        reader = csv.reader(file)
        return next(reader), list(reader)


def write_csv(filepath, headers, records):
    with open(filepath, "w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(headers)
        writer.writerows(records)


def recover_pricing():

    logging.info("INC-001 | Starting pricing recovery")

    headers, approved = read_csv(INPUT / "pricing_valid.csv")

    source_headers, incoming = read_csv(
        INPUT / "pricing_incident_001.csv"
    )

    if headers != source_headers:
        logging.error("Source and reference schemas differ")
        return 2

    reference = Counter(tuple(row) for row in approved)

    recovered = []
    quarantined = []

    for line, row in enumerate(incoming, start=2):

        record = tuple(row)

        if reference[record] > 0:
            recovered.append(row)
            reference[record] -= 1
        else:
            quarantined.append([line] + row)

            logging.warning(
                "INC-001 | Quarantined line=%s | Store=%s | SKU=%s",
                line,
                row[0] if row else "UNKNOWN",
                row[1] if len(row) > 1 else "UNKNOWN"
            )

    write_csv(
        OUTPUT / "pricing_quarantine.csv",
        ["source_line"] + headers,
        quarantined
    )

    if any(reference.values()):
        logging.error("Recovery blocked: approved records missing")
        return 1

    write_csv(
        OUTPUT / "pricing_recovered.csv",
        headers,
        recovered
    )

    logging.info("Source records: %s", len(incoming))
    logging.info("Quarantined records: %s", len(quarantined))
    logging.info("Recovered records: %s", len(recovered))
    logging.info("RECOVERY SUCCESSFUL - Pending validation")

    return 0


if __name__ == "__main__":
    raise SystemExit(recover_pricing())