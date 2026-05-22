import json
import time
import requests
import numpy as np
import pandas as pd
from pathlib import Path
from src.config import INPUT_DIR, STANDARD_SCHEMA, get_logger

logger = get_logger(__name__)


def ingest_website_csv(filepath: Path) -> pd.DataFrame:
    logger.info(f"Ingesting website CSV: {filepath}")

    df = pd.read_csv(
        filepath,
        encoding="iso-8859-1",
        dtype={"Phone": str},
        parse_dates=["Registration Date"],
        na_values=["", "N/A", "null", "NULL", "none", "NaN"],
    )

    df.columns = (
        df.columns
        .str.strip()
        .str.lower()
        .str.replace(r"[^\w]", "_", regex=True)
        .str.replace(r"_+", "_", regex=True)
        .str.strip("_")
    )

    df = df.rename(columns={
        "customeremail": "email",
        "registration_date": "registration_date",
        "optout": "opt_out",
    })

    test_mask = df["email"].str.contains(r"@test\.shopstream\.com$", na=False, case=False)
    removed = test_mask.sum()
    df = df[~test_mask].copy()
    logger.info(f"  Removed {removed} test accounts")

    df["source"] = "website"
    logger.info(f"  Ingested {len(df)} records from website CSV")
    return df


def ingest_crm_json(filepath: Path) -> pd.DataFrame:
    logger.info(f"Ingesting CRM JSON: {filepath}")

    raw = json.loads(filepath.read_text())
    df = pd.json_normalize(raw["customers"], sep="_")

    df = df.rename(columns={
        "profile_first_name": "first_name",
        "profile_last_name": "last_name",
    })

    df["registration_date"] = pd.to_datetime(df["registration_date"], errors="coerce")
    df["source"] = "crm"

    logger.info(f"  Ingested {len(df)} records from CRM JSON")
    return df


_MAX_RETRIES = 3


def ingest_crm_api(api_url: str, api_key: str) -> pd.DataFrame:
    logger.info("Ingesting CRM API (paginated)...")
    all_records: list[dict] = []
    page = 1

    while True:
        data = _fetch_page(api_url, api_key, page)
        if not data.get("customers"):
            break
        all_records.extend(data["customers"])
        logger.info(f"  Fetched page {page} ({len(data['customers'])} records)")
        if page >= data.get("total_pages", 1):
            break
        page += 1

    df = pd.json_normalize(all_records, sep="_")
    df["source"] = "crm"
    logger.info(f"  Ingested {len(df)} records from CRM API")
    return df


def _fetch_page(api_url: str, api_key: str, page: int) -> dict:
    delay = 2
    for attempt in range(1, _MAX_RETRIES + 1):
        try:
            resp = requests.get(
                api_url,
                headers={"Authorization": f"Bearer {api_key}"},
                params={"page": page, "per_page": 500},
                timeout=30,
            )
            resp.raise_for_status()
            return resp.json()
        except requests.exceptions.HTTPError as exc:
            status = exc.response.status_code if exc.response else None
            if status in (500, 503, 429) and attempt < _MAX_RETRIES:
                logger.warning(f"  HTTP {status} on page {page}, retrying in {delay}s…")
                time.sleep(delay)
                delay *= 2
                continue
            raise
        except requests.exceptions.RequestException as exc:
            if attempt < _MAX_RETRIES:
                logger.warning(f"  Network error on page {page}: {exc}. Retrying in {delay}s…")
                time.sleep(delay)
                delay *= 2
                continue
            raise
    raise RuntimeError(f"Failed to fetch page {page} after {_MAX_RETRIES} attempts.")


_COLSPECS = [
    (0, 10), (10, 60), (60, 120), (120, 140), (140, 145), (145, 155), (155, 160),
]
_COL_NAMES = ["customer_id", "full_name", "email", "phone",
               "region_code", "registration_date", "status"]


def ingest_erp_fixed_width(filepath: Path) -> pd.DataFrame:
    logger.info(f"Ingesting ERP fixed-width: {filepath}")

    df = pd.read_fwf(filepath, colspecs=_COLSPECS, names=_COL_NAMES, dtype=str, encoding="utf-8")

    for col in df.select_dtypes(include="object").columns:
        df[col] = df[col].str.strip()

    name_split = df["full_name"].str.split(n=1, expand=True)
    df["first_name"] = name_split[0] if 0 in name_split.columns else np.nan
    df["last_name"] = name_split[1] if 1 in name_split.columns else np.nan
    df["registration_date"] = pd.to_datetime(df["registration_date"], format="%Y-%m-%d", errors="coerce")
    df["region"] = df["region_code"]
    df["source"] = "erp"

    logger.info(f"  Ingested {len(df)} records from ERP")
    return df


def _align_schema(df: pd.DataFrame) -> pd.DataFrame:
    for col in STANDARD_SCHEMA:
        if col not in df.columns:
            df[col] = np.nan
    return df[STANDARD_SCHEMA].copy()


def ingest_all_sources() -> pd.DataFrame:
    logger.info("=" * 60)
    logger.info("STEP 1: Data Ingestion")

    frames = [
        _align_schema(ingest_website_csv(INPUT_DIR / "website_customers.csv")),
        _align_schema(ingest_crm_json(INPUT_DIR / "crm_export.json")),
        _align_schema(ingest_erp_fixed_width(INPUT_DIR / "erp_customers.txt")),
    ]

    combined = pd.concat(frames, ignore_index=True)
    logger.info(f"Total records combined: {len(combined)}")
    for source in combined["source"].unique():
        logger.info(f"  {source}: {(combined['source'] == source).sum()} records")

    return combined
