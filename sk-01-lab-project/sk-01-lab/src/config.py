from pathlib import Path
import logging

BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_DIR = BASE_DIR / "data" / "raw"
OUTPUT_DIR = BASE_DIR / "data" / "processed"
LOG_DIR = BASE_DIR / "logs"

for _d in (INPUT_DIR, OUTPUT_DIR, LOG_DIR):
    _d.mkdir(parents=True, exist_ok=True)


def get_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        logger.setLevel(logging.INFO)
        fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s — %(message)s")

        fh = logging.FileHandler(LOG_DIR / "pipeline.log", encoding="utf-8")
        fh.setFormatter(fmt)

        sh = logging.StreamHandler()
        sh.setFormatter(fmt)

        logger.addHandler(fh)
        logger.addHandler(sh)
    return logger


VALID_REGIONS: list[str] = ["US", "EU", "APAC"]

EMAIL_REGEX: str = r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$"

QUALITY_THRESHOLD: float = 0.95

SOURCE_PRIORITY: dict[str, int] = {
    "crm": 1,
    "website": 2,
    "erp": 3,
    "marketing": 4,
}

STANDARD_SCHEMA: list[str] = [
    "email",
    "first_name",
    "last_name",
    "phone",
    "region",
    "registration_date",
    "opt_out",
    "source",
]

REGION_MAP: dict[str, str] = {
    "us": "US", "usa": "US", "united states": "US",
    "north america": "US", "na": "US", "amer": "US", "america": "US",
    "eu": "EU", "europe": "EU", "emea": "EU",
    "eur": "EU", "european union": "EU",
    "apac": "APAC", "asia": "APAC", "asia pacific": "APAC",
    "ap": "APAC", "asia-pacific": "APAC",
}
