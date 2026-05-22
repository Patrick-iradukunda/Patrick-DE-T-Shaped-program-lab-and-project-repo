import pandas as pd
from src.config import SOURCE_PRIORITY, get_logger

logger = get_logger(__name__)


def deduplicate_customers(df: pd.DataFrame) -> pd.DataFrame:
    logger.info("STEP 3: Deduplication")
    initial_count = len(df)

    df = df.copy()
    df["source_priority"] = df["source"].map(SOURCE_PRIORITY).fillna(99)
    df = df.sort_values("source_priority")

    valid_mask = df["email_valid"] == True
    deduped = (
        df[valid_mask]
        .groupby("email", sort=False)
        .apply(_merge_group, include_groups=False)
        .reset_index()
    )

    result = pd.concat([deduped, df[~valid_mask]], ignore_index=True)

    logger.info(f"  Records before: {initial_count}")
    logger.info(f"  Duplicates removed: {initial_count - len(result)}")
    logger.info(f"  Records after: {len(result)}")
    return result


def _merge_group(group: pd.DataFrame) -> pd.Series:
    best = group.iloc[0].copy()

    for col in ["phone", "region", "first_name", "last_name", "registration_date"]:
        if col in group.columns and pd.isna(best.get(col)):
            non_null = group[col].dropna()
            if len(non_null) > 0:
                best[col] = non_null.iloc[0]

    if "opt_out" in group.columns:
        best["opt_out"] = group["opt_out"].fillna(0).astype(bool).any()

    best["sources"] = ",".join(group["source"].unique())
    best["source_count"] = len(group["source"].unique())
    return best
