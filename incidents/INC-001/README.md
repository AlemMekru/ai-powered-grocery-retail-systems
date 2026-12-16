# INC-001 — Conflicting Promotional Pricing

## Incident Overview

| Attribute | Details |
|---|---|
| Incident ID | INC-001 |
| Date | December 16, 2026 |
| Environment | Simulated Enterprise Retail Environment |
| Application | Grocery Pricing ETL |
| Category | Data Integrity |
| Priority | High — simulated classification |
| Status | Resolved and Validated |
| Affected Store | STR002 |
| Affected SKU | SKU00001 |

## Executive Summary

An overnight promotional pricing dataset contained a conflicting
duplicate record. Pre-import validation detected the discrepancy
and rejected the dataset.

The recovery process isolated the conflicting record, preserved
the original source data and successfully restored a validated
dataset containing 30,000 pricing records.

## Business Impact

The conflicting record could have resulted in an incorrect
promotional price being distributed to a retail location.

| Attribute | Value |
|---|---:|
| Regular price | $4.70 |
| Approved promotional price | $4.00 |
| Incorrect promotional price | $0.01 |
| Potential revenue difference per unit | $3.99 |

No live customer transactions were involved.

## Incident Timeline

| Time | Event |
|---|---|
| 08:54:24 | Baseline validation initiated |
| 08:54:25 | Baseline validation passed |
| 08:55:20 | Conflicting duplicate detected |
| 08:58:56 | Recovery process initiated |
| 08:58:57 | Incorrect record quarantined |
| 08:59:34 | Post-recovery validation initiated |
| 08:59:35 | Recovery successfully validated |

## Root Cause Analysis

The simulated incoming pricing file contained two records
with the same store identifier and product SKU but conflicting
promotional prices.

The duplicate was deliberately introduced to reproduce
a realistic upstream data integrity failure.

### Evidence

| Source Line | Store | SKU | Promotional Price |
|---|---|---|---:|
| 102 | STR002 | SKU00001 | $4.00 |
| 30002 | STR002 | SKU00001 | $0.01 |

The approved reference dataset confirmed the correct
promotional price of $4.00.

## Corrective Actions

1. Identified the conflicting store and SKU combination.
2. Investigated the original source records.
3. Verified pricing against the approved reference dataset.
4. Quarantined the conflicting record.
5. Generated a recovered pricing dataset.
6. Re-executed pricing validation.
7. Confirmed zero remaining validation errors.

## Recovery Results

| Metric | Before | After |
|---|---:|---:|
| Total records | 30,001 | 30,000 |
| Unique records | 30,000 | 30,000 |
| Validation errors | 1 | 0 |
| Process exit code | 1 | 0 |

Recovery script execution time: approximately 267 milliseconds.

## Preventive Recommendations

- Enforce unique store and SKU constraints.
- Implement upstream pricing validation.
- Introduce automated batch failure notifications.
- Maintain quarantine and reconciliation audit trails.
- Require approval before applying pricing corrections.
- Integrate validation with Control-M workflow dependencies.

## Technical Components

- Python ETL
- CSV data processing
- Decimal-based financial validation
- Linux-compatible process exit codes
- Structured application logging
- Automated data reconciliation

## Resolution

The recovered dataset passed all implemented validation checks
and is ready for downstream database import.

## Scope

This incident was reproduced using synthetic retail data.
Database import, Control-M orchestration and AI-assisted
diagnosis are subsequent implementation milestones.