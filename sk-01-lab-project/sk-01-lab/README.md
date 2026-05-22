# SK-01 — ShopStream Customer Data Quality Pipeline

A Python data pipeline that ingests customer records from 3 source systems, cleans and standardizes the data, deduplicates across sources, validates quality, and delivers a campaign-ready golden customer dataset.

---

## Business Context

ShopStream has 500K+ customers spread across a CRM, website, and ERP system with no unified view. The marketing team needs a clean, validated dataset before launching a $2M personalized email campaign. Raw data problems include invalid emails, 15+ phone number formats, inconsistent region labels, and duplicate records across sources.

---

## Setup

**1. Create and activate a virtual environment**

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Mac/Linux:

```bash
source .venv/bin/activate
```

**2. Install dependencies**

```bash
pip install -r requirements.txt
```

---

## Running the Pipeline

**First run — generate synthetic source data then run the pipeline:**

```bash
python pipeline.py --generate
```

**Subsequent runs — use existing source files:**

```bash
python pipeline.py
```

**Explore results in Jupyter:**

```bash
jupyter notebook eda_report.ipynb
```

---

## Pipeline Steps

| Step             | Description                                                                                       |
| ---------------- | ------------------------------------------------------------------------------------------------- |
| 1. Ingestion     | Reads website CSV (ISO-8859-1), CRM JSON, and ERP fixed-width file into a unified DataFrame       |
| 2. Cleaning      | Standardizes emails, phone numbers, names, and region labels                                      |
| 3. Deduplication | Groups by email, merges fields using source priority (CRM → Website → ERP), enforces GDPR opt-out |
| 4. Filtering     | Removes records with invalid email, null email, or null region — not usable for campaign delivery |
| 5. Validation    | Runs 7 quality checks and produces a pass/fail report                                             |
| 6. Export        | Writes golden dataset to Parquet and CSV, quality report to CSV                                   |

---

## Quality Checks

All 7 checks must pass at ≥ 95% to clear the pipeline gate.

| Check                         | Rule                                                      |
| ----------------------------- | --------------------------------------------------------- |
| NOT NULL: email               | Every record must have an email                           |
| NOT NULL: first_name          | Every record must have a first name                       |
| NOT NULL: region              | Every record must have a region for campaign segmentation |
| UNIQUE: email                 | No duplicate emails after deduplication                   |
| REGEX: email                  | Email must match valid format                             |
| VALUES IN SET: region         | Region must be US, EU, or APAC                            |
| DATE RANGE: registration_date | Registration date must be between 2010 and today          |

---

## Outputs

| File                                      | Description                                      |
| ----------------------------------------- | ------------------------------------------------ |
| `data/processed/golden_customers.parquet` | Analytics-ready golden dataset (gzip compressed) |
| `data/processed/golden_customers.csv`     | CSV for marketing team upload (UTF-8 BOM)        |
| `data/processed/quality_report.csv`       | Per-check pass/fail summary                      |
| `logs/pipeline.log`                       | Full run log with timestamps                     |

---

## Source Priority

When the same customer appears in multiple systems, field values are taken from the highest-priority source:

```
CRM (1) → Website (2) → ERP (3)
```

Opt-out status is an exception — if **any** source has opt-out set to true, the golden record is marked opted out regardless of source priority.

---

## Dependencies

```
pandas        — data processing
numpy         — numerical operations
matplotlib    — EDA charts
seaborn       — chart styling
requests      — CRM API client (production path)
openpyxl      — Excel support
pyarrow       — Parquet read/write
rapidfuzz     — fuzzy matching (available for extension)

```
