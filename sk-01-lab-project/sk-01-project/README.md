# SK-01 Capstone — Multi-Source HR Data Integration Pipeline
**Client:** GlobalTech Corp (post-acquisition of AcquiredCo)
**Author:** Patrick Iradukunda | AmaliTech T-Shaped Programme
**Version:** 1.0.0 | Date: 2026-05-18

---

## Business Context

GlobalTech Corp has completed the acquisition of AcquiredCo and needs a unified employee dataset delivered in **10 business days** to support:

- Day 1 integration planning (who is joining, in which role, at what cost)
- Benefits enrollment eligibility verification
- Payroll system migration to the combined company's platform
- Compliance reporting for the merger (headcount by jurisdiction, salary band distribution)

| Risk if Data is Wrong | Business Impact |
|---|---|
| Duplicate employee records | Overpayment; incorrect headcount reported to regulators |
| Currency not converted | Salary bands and compensation analysis are invalid |
| Missing benefits enrollment | Employees miss open enrollment window; legal liability |
| Wrong jurisdiction codes | Compliance reports filed incorrectly; potential fines |

---

## Input Sources

| # | Source System | File | Format | Records | Known Issues |
|---|---|---|---|---|---|
| 1 | GlobalTech HRIS (Workday) | `data/globaltech_hris.csv` | CSV (UTF-8) | 15,000 | Department codes vary by business unit |
| 2 | AcquiredCo HRIS (BambooHR) | `data/acquiredco_api.json` | JSON (paginated) | 3,200 | Employee IDs overlap with GlobalTech range |
| 3 | Combined Payroll (ADP) | `data/payroll_data.xlsx` | Excel / TSV | 19,000 | Mixed currencies; some duplicates |
| 4 | Benefits Provider (MedShield) | `data/benefits_enrollment.xml` | XML | 12,000 | GlobalTech only; not all enrolled |

### Expected Input Schemas

**globaltech_hris.csv**

| Column | Type | Description |
|---|---|---|
| employee_id | integer | Unique numeric employee identifier |
| first_name | string | Employee first name |
| last_name | string | Employee last name |
| email | string | Work email address |
| department | string | Department name or code |
| job_title | string | Job title |
| hire_date | string | Start date (YYYY-MM-DD) |
| country | string | Country of employment |
| employment_type | string | Full-Time / Part-Time / Contractor |
| manager_id | integer | Reporting manager's employee_id (nullable) |

**acquiredco_api.json**

| Field Path | Type | Description |
|---|---|---|
| employee_identifier | string | Unique ID (format: ACQ_XXXXX) |
| name.first | string | First name |
| name.last | string | Last name |
| contact.email | string | Work email |
| assignment.department | string | Department name |
| assignment.role | string | Job title |
| assignment.hire_timestamp | string | ISO 8601 datetime |
| assignment.location | string | Country |
| employment.type | string | FT / PT / CONTRACTOR |
| employment.status | string | Active / Inactive / On Leave |
| manager_employee_id | string | Manager's employee_identifier (nullable) |

**payroll_data.xlsx**

| Column | Type | Description |
|---|---|---|
| employee_id | integer | Employee identifier |
| source | string | Source company name |
| base_salary | string / numeric | Base salary (may include $ or , formatting) |
| currency | string | USD / EUR / GBP |
| pay_frequency | string | Annual / Monthly / Bi-Weekly |
| bonus_target_pct | numeric | Bonus target as percentage |
| effective_date | string | Date salary is effective (YYYY-MM-DD) |

**benefits_enrollment.xml**

| Element | Type | Description |
|---|---|---|
| employee_id | integer | Employee identifier |
| plan_type | string | Health Insurance / Dental / Vision / 401(k) / Life Insurance / HSA |
| coverage_level | string | Individual / Employee+Spouse / Employee+Child / Family |
| enrollment_date | string | Enrollment date (YYYY-MM-DD) |
| premium_employee | numeric | Employee monthly premium contribution |
| premium_employer | numeric | Employer monthly premium contribution |

---

## Pipeline Stages

| Step | Module | Description |
|---|---|---|
| 1 — Ingestion | `src/pipeline/ingest.py` | Load all 4 sources; simulate API pagination; dead-letter logging |
| 2 — Cleaning | `src/pipeline/clean.py` | Name normalisation, ID namespacing, currency conversion, dept taxonomy, date parsing |
| 3 — Enrichment | `main.py` | Merge benefits and salary data into HRIS records |
| 4 — Deduplication | `src/pipeline/dedup.py` | 3-pass dedup + ghost employee detection |
| 5 — Validation | `src/pipeline/validate.py` | 15 quality checks; pipeline gate halts on >2 critical failures |
| 6 — EDA | `notebooks/eda_report.ipynb` | 6-chart analytics report saved at 300 DPI |

---

## Output Files

| File | Format | Description |
|---|---|---|
| `output/golden_dataset.parquet` | Parquet | Full unified, cleaned, deduplicated employee dataset |
| `output/golden_dataset/company_origin=GlobalTech/` | Parquet | GlobalTech partition (6,666 records) |
| `output/golden_dataset/company_origin=AcquiredCo/` | Parquet | AcquiredCo partition (2,474 records) |
| `output/ghost_employees.csv` | CSV | Payroll records with no HRIS match (compliance risk) |
| `output/probable_match_review.csv` | CSV | Fuzzy-matched pairs for HR manual review |
| `output/dead_letters.json` | JSON | Records that failed ingestion (malformed / missing fields) |
| `output/reports/validation_report.csv` | CSV | 15-check data quality report |
| `output/reports/validation_report.html` | HTML | Styled quality report for stakeholders |
| `output/reports/unmapped_departments.csv` | CSV | Department values not found in the taxonomy |
| `output/eda_report.png` | PNG (300 DPI) | 6-panel analytics report (combined figure) |
| `output/pipeline.log` | Log | Full pipeline run log |

---

## Golden Dataset Schema

Full schema of `output/golden_dataset.parquet` (9,140 records, 30 columns):

| Column | Type | Description | Example |
|---|---|---|---|
| employee_id | string | Namespaced unique ID (GT-XXXXXX or AC-XXXXXX) | `GT-000001` |
| source_employee_id | string | Raw ID from source system | `1` |
| first_name | string | Normalised first name (Unicode NFC, Title Case) | `Michael` |
| last_name | string | Normalised last name | `King` |
| email | string | Work email address | `michael.king@globaltech.com` |
| department | string | Raw department value from source | `Manufacturing` |
| department_canonical | string | Mapped to unified taxonomy | `Manufacturing` |
| job_title | string | Job title | `Data Analyst` |
| hire_date | datetime64 | Parsed hire date (normalised to UTC midnight) | `2016-09-21` |
| hire_date_flag | string | Date quality flag: ok / before_1970 / future_date / unparseable | `ok` |
| country | string | Country of employment | `Netherlands` |
| employment_type | string | Normalised: Full-Time / Part-Time / Contractor | `Full-Time` |
| employment_status | string | Active / Inactive / On Leave | `Active` |
| manager_id | string | Namespaced manager ID (GT/AC-XXXXXX); null if unresolvable | `GT-012765` |
| base_salary | string | Raw salary value from source | `76645` |
| base_salary_numeric | float64 | Parsed numeric salary value | `76645.0` |
| base_salary_annual | float64 | Annualised salary (multiplied by pay frequency) | `1992770.0` |
| salary_currency | string | Original currency: USD / EUR / GBP | `EUR` |
| pay_frequency | string | Payment frequency from payroll | `Bi-Weekly` |
| bonus_target_pct | string | Bonus target percentage | `14.8` |
| salary_usd_annual | float64 | Annual salary converted to USD; null if outside $15K–$2M | `83534.33` |
| benefits_enrolled | bool | True if enrolled in at least one benefit plan | `True` |
| plan_type | string | Comma-separated list of enrolled plan types | `Dental` |
| coverage_level | string | Most recent coverage level | `Employee+Child` |
| enrollment_date | datetime64 | Benefits enrollment date | `2024-05-29` |
| enrollment_date_flag | string | Date quality flag | `ok` |
| company_origin | string | Source company: GlobalTech / AcquiredCo | `GlobalTech` |
| source_system | string | Primary originating system | `globaltech_hris` |
| source_systems | string | All contributing systems (comma-separated) | `globaltech_hris,payroll` |
| dedup_method | string | How record was deduplicated: exact_id / email_match / fuzzy_name / single_source | `email_match` |

---

## Ghost Employee Report Schema

`output/ghost_employees.csv` — payroll records with no matching HRIS entry (compliance and fraud risk):

| Column | Description |
|---|---|
| payroll_employee_id | Namespaced employee ID from payroll |
| name | Full name (first + last) |
| salary_usd_annual | Annual salary in USD |
| ghost_flag_reason | Reason flagged as ghost |

---

## Probable Match Review Schema

`output/probable_match_review.csv` — fuzzy-matched cross-company pairs for HR confirmation:

| Column | Description |
|---|---|
| record_1_id | Employee ID of first record |
| record_2_id | Employee ID of second record |
| record_1_name | Full name of first record |
| record_2_name | Full name of second record |
| similarity_score | RapidFuzz token_sort_ratio (0–100) |
| hire_date_diff_days | Difference in hire dates (days) |
| record_1_source | Source system(s) for record 1 |
| record_2_source | Source system(s) for record 2 |
| recommended_action | Always "REVIEW" — HR must confirm or reject |

---

## Data Quality Validation Results

All 15 checks pass at 100% on the golden dataset:

| Check | Type | Result |
|---|---|---|
| NOT_NULL_EMPLOYEE_ID | Not Null | PASS |
| NOT_NULL_FIRST_NAME | Not Null | PASS |
| NOT_NULL_LAST_NAME | Not Null | PASS |
| NOT_NULL_EMAIL | Not Null | PASS |
| NOT_NULL_DEPARTMENT_CANONICAL | Not Null | PASS |
| NOT_NULL_COUNTRY | Not Null | PASS |
| UNIQUE_EMAIL | Unique | PASS |
| UNIQUE_EMPLOYEE_ID | Unique | PASS |
| IN_SET_EMPLOYMENT_TYPE | Values in Set | PASS |
| IN_SET_SALARY_CURRENCY | Values in Set | PASS |
| REGEX_EMAIL | Regex | PASS |
| REGEX_EMPLOYEE_ID | Regex | PASS |
| RANGE_SALARY_USD_ANNUAL | Numeric Range | PASS |
| DATE_HIRE_DATE | Date Range | PASS |
| REF_MANAGER_ID_FK | Referential Integrity | PASS |

---

## Employee ID Namespacing

| Company | Raw ID | Namespaced ID |
|---|---|---|
| GlobalTech | `1042` | `GT-001042` |
| AcquiredCo | `ACQ_1042` | `AC-001042` |

---

## Exchange Rates (Fixed at Pipeline Creation)

| Currency | Rate to USD |
|---|---|
| USD | 1.00 |
| EUR | 1.09 |
| GBP | 1.27 |

---

## How to Run

### 1. Create and activate virtual environment

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Run the pipeline

```bash
python main.py
```

All outputs are written to `output/`. The pipeline log is at `output/pipeline.log`.

### 4. View EDA report

Open `notebooks/eda_report.ipynb` in Jupyter and run all cells:

```bash
jupyter notebook notebooks/eda_report.ipynb
```

The notebook reads the golden dataset and validation report from `output/` and renders all 6 charts plus the validation summary table.

---

## Known Limitations & Assumptions

- **Exchange rates** are fixed at pipeline creation time and are not live-fetched. Re-run the pipeline with updated rates in `clean.py → EXCHANGE_RATES_TO_USD` as needed.
- **Employment status** is defaulted to `Active` for GlobalTech HRIS records because the CSV does not carry this field.
- **Benefits data** covers GlobalTech employees only. AcquiredCo benefits enrollment is not in scope for this pipeline.
- **Ghost employees**: All 19,000 payroll records matched to HRIS records in this dataset, resulting in 0 ghost employees. The output file is still created with headers for downstream process compatibility.
- **Fuzzy matching** (Pass 3) requires `rapidfuzz` and runs in O(n) per date-window. On 9,140 records it takes approximately 6–9 minutes. It is gracefully skipped if `rapidfuzz` is not installed.
- **Salary clamping**: Values outside \$15,000–\$2,000,000 after currency conversion are set to `NA` and logged as warnings. These represent data quality issues in the source payroll system.
- **Manager referential integrity**: Manager IDs that do not resolve to an employee in the golden dataset are set to `NA`. This accounts for managers whose records were in a different company system or were legitimately not in the combined dataset.
- **`payroll_data.xlsx`** may be tab-separated despite the `.xlsx` extension. The ingestion module tries Excel, then TSV, then CSV automatically.
- **Department taxonomy** covers all known codes and names. New values are written to `output/reports/unmapped_departments.csv` for manual review and taxonomy extension.

---

## Change Log

| Version | Date | Author | Notes |
|---|---|---|---|
| 1.0.0 | 2026-05-18 | Patrick Iradukunda | Initial implementation — all 6 deliverables complete |
