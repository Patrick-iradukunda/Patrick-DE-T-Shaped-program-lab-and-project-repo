import argparse
from datetime import datetime
from src.config import OUTPUT_DIR, get_logger
from src.utils import generate_synthetic_data
from src.ingestion import ingest_all_sources
from src.cleaning import clean_dataframe
from src.deduplication import deduplicate_customers
from src.validation import run_quality_checks

logger = get_logger(__name__)


def filter_golden_records(df):
    before = len(df)

    df = df[df["email_valid"] == True].copy()
    df = df.dropna(subset=["email", "region", "phone"])
    df = df.drop_duplicates(subset=["email"], keep="first")

    removed = before - len(df)
    logger.info(f"  Records removed by golden filter: {removed}")
    logger.info(f"  Golden records ready: {len(df)}")
    return df


def run_pipeline() -> None:
    pipeline_start = datetime.now()
    logger.info("=" * 60)
    logger.info("SHOPSTREAM CUSTOMER DATA QUALITY PIPELINE")
    logger.info(f"Run started: {pipeline_start.isoformat()}")
    logger.info("=" * 60)

    combined_df = ingest_all_sources()
    input_record_count = len(combined_df)

    cleaned_df = clean_dataframe(combined_df)

    deduplicated_df = deduplicate_customers(cleaned_df)

    logger.info("STEP 4: Filtering Golden Records")
    golden_df = filter_golden_records(deduplicated_df)

    logger.info("STEP 5: Quality Validation")
    quality_report = run_quality_checks(golden_df)

    logger.info("STEP 6: Exporting Results")

    if "opt_out" in golden_df.columns:
        golden_df["opt_out"] = golden_df["opt_out"].fillna(False).astype(bool)

    parquet_path = OUTPUT_DIR / "golden_customers.parquet"
    golden_df.to_parquet(parquet_path, index=False, engine="pyarrow", compression="gzip")
    logger.info(f"  Parquet: {parquet_path} ({parquet_path.stat().st_size / 1024:.1f} KB)")

    csv_path = OUTPUT_DIR / "golden_customers.csv"
    golden_df.to_csv(csv_path, index=False, encoding="utf-8-sig")
    logger.info(f"  CSV: {csv_path}")

    quality_report_path = OUTPUT_DIR / "quality_report.csv"
    quality_report.to_csv(quality_report_path, index=False)
    logger.info(f"  Quality report: {quality_report_path}")

    duration = (datetime.now() - pipeline_start).total_seconds()
    passed_checks = (quality_report["status"] == "PASS").sum()
    total_checks = len(quality_report)

    logger.info("=" * 60)
    logger.info("PIPELINE COMPLETE")
    logger.info(f"  Input records:        {input_record_count:,}")
    logger.info(f"  Golden records:       {len(golden_df):,}")
    logger.info(f"  Duplicates removed:   {input_record_count - len(golden_df):,}")
    logger.info(f"  Quality checks:       {passed_checks}/{total_checks} passed")
    logger.info(f"  Duration:             {duration:.1f}s")
    logger.info("=" * 60)
    logger.info("Next step: open eda_report.ipynb to explore the golden dataset.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="ShopStream Customer Data Quality Pipeline")
    parser.add_argument(
        "--generate",
        action="store_true",
        help="Generate synthetic source data files before running the pipeline.",
    )
    args = parser.parse_args()

    if args.generate:
        logger.info("Generating synthetic source data...")
        generate_synthetic_data()

    run_pipeline()
