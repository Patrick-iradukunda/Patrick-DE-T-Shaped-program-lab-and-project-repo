from datetime import datetime
import pandas as pd
from src.config import EMAIL_REGEX, VALID_REGIONS, QUALITY_THRESHOLD, get_logger

logger = get_logger(__name__)


class DataQualityValidator:
    def __init__(self, df: pd.DataFrame, threshold: float = QUALITY_THRESHOLD):
        self.df = df
        self.threshold = threshold
        self.results: list[dict] = []
        self.total_records = len(df)

    def _record_check(self, check_name: str, description: str, failed_count: int, total_count: int) -> dict:
        pass_rate = 1 - (failed_count / total_count) if total_count > 0 else 1.0
        result = {
            "check": check_name,
            "description": description,
            "total": total_count,
            "passed": total_count - failed_count,
            "failed": failed_count,
            "pass_rate": round(pass_rate, 4),
            "status": "PASS" if pass_rate >= self.threshold else "FAIL",
        }
        self.results.append(result)
        return result

    def check_not_null(self, column: str, description: str) -> dict:
        return self._record_check(
            f"NOT NULL: {column}", description,
            int(self.df[column].isna().sum()), self.total_records,
        )

    def check_unique(self, column: str, description: str) -> dict:
        non_null_values = self.df[column].dropna()
        return self._record_check(
            f"UNIQUE: {column}", description,
            int(non_null_values.duplicated().sum()), len(non_null_values),
        )

    def check_regex(self, column: str, pattern: str, description: str) -> dict:
        non_null_values = self.df[column].dropna()
        return self._record_check(
            f"REGEX: {column}", description,
            int((~non_null_values.str.match(pattern, na=False)).sum()), len(non_null_values),
        )

    def check_values_in_set(self, column: str, valid_values: list, description: str) -> dict:
        non_null_values = self.df[column].dropna()
        return self._record_check(
            f"VALUES IN SET: {column}", description,
            int((~non_null_values.isin(valid_values)).sum()), len(non_null_values),
        )

    def check_date_range(self, column: str, min_date: str, max_date: str, description: str) -> dict:
        non_null_values = self.df[column].dropna()
        in_range = non_null_values.between(pd.Timestamp(min_date), pd.Timestamp(max_date))
        return self._record_check(
            f"DATE RANGE: {column}", description,
            int((~in_range).sum()), len(non_null_values),
        )

    def generate_report(self) -> pd.DataFrame:
        report_df = pd.DataFrame(self.results)
        logger.info("=" * 60)
        logger.info("DATA QUALITY REPORT")
        logger.info("=" * 60)
        for result in self.results:
            icon = "✓" if result["status"] == "PASS" else "✗"
            logger.info(
                f"  [{icon}] {result['check']}: {result['pass_rate']:.1%} "
                f"({result['failed']} failed of {result['total']})"
            )
        all_passed = (report_df["status"] == "PASS").all()
        logger.info("=" * 60)
        logger.info(f"  OVERALL: {'ALL CHECKS PASSED ✓' if all_passed else 'SOME CHECKS FAILED ✗'}")
        logger.info("=" * 60)
        return report_df


def run_quality_checks(df: pd.DataFrame) -> pd.DataFrame:
    validator = DataQualityValidator(df)
    validator.check_not_null("email", "Every customer must have an email address")
    validator.check_not_null("first_name", "Every customer must have a first name")
    validator.check_not_null("region", "Every customer must be assigned to a region for campaign segmentation")
    validator.check_not_null("phone", "Every customer must have a phone number")
    validator.check_unique("email", "Emails must be unique after deduplication")
    validator.check_regex("email", EMAIL_REGEX, "Emails must be in valid format")
    validator.check_values_in_set("region", VALID_REGIONS, "Region must be US, EU, or APAC")
    validator.check_date_range(
        "registration_date", "2010-01-01", datetime.now().strftime("%Y-%m-%d"),
        "Registration dates must be between 2010 and today",
    )
    return validator.generate_report()
