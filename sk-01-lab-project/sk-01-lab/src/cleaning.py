import re
import numpy as np
import pandas as pd
from src.config import EMAIL_REGEX, REGION_MAP, get_logger

logger = get_logger(__name__)


def standardize_emails(series: pd.Series) -> pd.Series:
    return (
        series
        .astype(str)
        .str.strip()
        .str.lower()
        .str.replace(r"\s+", "", regex=True)
        .replace({"nan": np.nan, "none": np.nan, "": np.nan})
    )


def validate_emails(series: pd.Series) -> pd.Series:
    return series.str.match(EMAIL_REGEX, na=False)


def standardize_phone_numbers(series: pd.Series) -> pd.Series:
    def _clean(phone):
        if pd.isna(phone) or str(phone).strip() in ("", "nan", "None"):
            return np.nan
        phone = str(phone).strip()
        has_plus = phone.startswith("+")
        digits = re.sub(r"[^\d]", "", phone)
        if len(digits) < 7:
            return np.nan
        return f"+{digits}" if has_plus else digits

    return series.apply(_clean)


def standardize_names(series: pd.Series) -> pd.Series:
    return (
        series
        .astype(str)
        .str.strip()
        .str.replace(r"\s+", " ", regex=True)
        .str.title()
        .replace({"Nan": np.nan, "None": np.nan, "": np.nan})
    )


def standardize_regions(series: pd.Series) -> pd.Series:
    return (
        series
        .astype(str)
        .str.strip()
        .str.lower()
        .map(REGION_MAP)
    )


def clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    logger.info("STEP 2: Cleaning & Standardization")
    df = df.copy()

    df["email_raw"] = df["email"].copy()
    df["email"] = standardize_emails(df["email"])
    df["email_valid"] = validate_emails(df["email"])

    df["first_name"] = standardize_names(df["first_name"])
    df["last_name"] = standardize_names(df["last_name"])
    df["phone"] = standardize_phone_numbers(df["phone"])
    df["region"] = standardize_regions(df["region"])
    df["registration_date"] = pd.to_datetime(df["registration_date"], errors="coerce")

    logger.info(f"  Invalid emails:  {(~df['email_valid']).sum()}")
    logger.info(f"  Null regions:    {df['region'].isna().sum()}")
    logger.info(f"  Records cleaned: {len(df)}")
    return df
