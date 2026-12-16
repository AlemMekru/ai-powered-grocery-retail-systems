# Control-M Workflow Execution Report

## Overview

Successful end-to-end execution of a grocery retail pricing
validation workflow using BMC Control-M Automation API,
ASP.NET Core and Python ETL.

## Execution Environment

| Component | Technology |
|---|---|
| Operating System | Ubuntu Server 24.04.5 LTS |
| Container Runtime | Docker Engine 29.1.3 |
| Workload Automation | BMC Control-M Workbench 9.20.200 |
| Application Framework | ASP.NET Core 10 |
| ETL Engine | Python 3.12.3 |
| Integration | REST API |

## Workflow Architecture

Control-M Scheduler
→ Control-M Agent
→ ASP.NET Core REST API
→ Python ETL Validation
→ Execution Status and Logging

## Job Execution

| Property | Value |
|---|---|
| Execution Date | December 16, 2026 |
| Application | GroceryRetail |
| Folder | GroceryRetail_Pricing |
| Job Name | Validate_Nightly_Pricing |
| Job ID | workbench:00002 |
| Execution Mode | On-demand |
| Job Type | Command |
| Start Time | 17:01:16 UTC |
| End Time | 17:01:18 UTC |
| OS Completion Status | 0 |
| Final Status | Ended OK |

## Data Validation Results

| Metric | Result |
|---|---:|
| Simulated Stores | 300 |
| Products | 100 |
| Records Processed | 30,000 |
| Unique Records | 30,000 |
| Validation Errors | 0 |
| API Execution Duration | 737 ms |
| Control-M Job Duration | 2 seconds |

## Verified Capabilities

- Jobs-as-Code workflow definitions
- Control-M Automation API authentication
- Workflow build validation
- Job submission and execution
- Cross-platform REST API integration
- Batch data validation
- Job status monitoring
- Execution log retrieval
- Application output analysis

## Business Value

This implementation demonstrates how automated pricing
validation can detect data integrity problems before
downstream retail pricing updates.

## Scope

Executed in a development environment using synthetic
grocery retail data and real Control-M workload automation.