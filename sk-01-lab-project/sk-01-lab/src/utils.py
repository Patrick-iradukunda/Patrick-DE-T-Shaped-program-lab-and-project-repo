import json
import numpy as np
import pandas as pd
from src.config import INPUT_DIR, get_logger

logger = get_logger(__name__)

_FIRST_NAMES = [
    "Maria", "José", "André", "Léa", "François", "Müller", "O'Brien",
    "John", "Jane", "Mike", "Sarah", "Alex", "Chris", "Pat", "Sam",
] * 70

_LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia",
    "Martínez", "Díaz", "López", "González", "Wang", "Kim",
] * 84


def generate_synthetic_data(n: int = 1000) -> None:
    np.random.seed(42)

    emails_pool = [
        f"customer{i}@{'gmail' if i % 3 == 0 else 'yahoo' if i % 3 == 1 else 'company'}.com"
        for i in range(800)
    ]
    emails_pool += ["not-an-email", "missing@", "@nodomain.com", "", "double@@sign.com"]

    regions_messy = (
        ["US", "us", "USA", "united states", "North America"] * 150
        + ["EU", "eu", "Europe", "EMEA", "europe"] * 150
        + ["APAC", "apac", "Asia Pacific", "Asia", "AP"] * 100
        + [None, "", "N/A"] * 80
    )
    np.random.shuffle(regions_messy)

    phones_messy = (
        [
            "+1 (555) 123-4567", "555.123.4567", "5551234567",
            "+44 20 7946 0958", "020 7946 0958",
            "+81-3-1234-5678", "invalid-phone", None,
        ] * 125
    )
    np.random.shuffle(phones_messy)

    _gen_website_csv(n, emails_pool, phones_messy, regions_messy)
    _gen_crm_json(n, emails_pool, phones_messy, regions_messy)
    _gen_erp_fwf(n, emails_pool, phones_messy, regions_messy)

    logger.info("Synthetic data generation complete.")


def _gen_website_csv(n, emails_pool, phones_messy, regions_messy):
    df = pd.DataFrame({
        "CustomerEmail": np.random.choice(emails_pool, n),
        "First Name": [_FIRST_NAMES[i] for i in np.random.randint(0, len(_FIRST_NAMES), n)],
        "Last Name": [_LAST_NAMES[i] for i in np.random.randint(0, len(_LAST_NAMES), n)],
        "Phone": [phones_messy[i % len(phones_messy)] for i in range(n)],
        "Region": [regions_messy[i % len(regions_messy)] for i in range(n)],
        "Registration Date": pd.date_range("2020-01-01", periods=n, freq="4h").strftime("%Y-%m-%d"),
        "OptOut": np.random.choice([0, 1], n, p=[0.85, 0.15]),
    })

    test_rows = pd.DataFrame({
        "CustomerEmail": [f"test{i}@test.shopstream.com" for i in range(20)],
        "First Name": ["Test"] * 20,
        "Last Name": ["Account"] * 20,
        "Phone": [None] * 20,
        "Region": ["US"] * 20,
        "Registration Date": ["2023-01-01"] * 20,
        "OptOut": [0] * 20,
    })
    df = pd.concat([df, test_rows], ignore_index=True)
    df.to_csv(INPUT_DIR / "website_customers.csv", index=False, encoding="iso-8859-1")
    logger.info(f"Generated website CSV: {len(df)} records")


def _gen_crm_json(n, emails_pool, phones_messy, regions_messy):
    records = []
    for i in range(n // 2):
        records.append({
            "id": f"CRM-{i:06d}",
            "email": np.random.choice(emails_pool),
            "profile": {
                "first_name": _FIRST_NAMES[np.random.randint(0, len(_FIRST_NAMES))],
                "last_name": _LAST_NAMES[np.random.randint(0, len(_LAST_NAMES))],
            },
            "phone": phones_messy[i % len(phones_messy)],
            "region": regions_messy[i % len(regions_messy)],
            "registration_date": (
                f"202{np.random.randint(0, 4)}-{np.random.randint(1, 13):02d}-01"
            ),
            "opt_out": bool(np.random.choice([0, 1], p=[0.85, 0.15])),
            "lifetime_value": round(np.random.uniform(50, 5000), 2),
        })
    (INPUT_DIR / "crm_export.json").write_text(json.dumps({"customers": records}))
    logger.info(f"Generated CRM JSON: {len(records)} records")


def _gen_erp_fwf(n, emails_pool, phones_messy, regions_messy):
    lines = []
    for i in range(n // 4):
        email = np.random.choice(emails_pool)
        name = f"{_FIRST_NAMES[i % len(_FIRST_NAMES)]} {_LAST_NAMES[i % len(_LAST_NAMES)]}"
        phone = str(phones_messy[i % len(phones_messy)] or "")
        region = str(regions_messy[i % len(regions_messy)] or "")
        date = f"2019-{np.random.randint(1, 13):02d}-01"
        status = np.random.choice(["ACTIV", "INACT"])
        lines.append(
            f"{str(i):>10}"
            f"{name:<50}"
            f"{email:<60}"
            f"{phone:<20}"
            f"{region:<5}"
            f"{date:<10}"
            f"{status:<5}"
        )
    (INPUT_DIR / "erp_customers.txt").write_text("\n".join(lines), encoding="utf-8")
    logger.info(f"Generated ERP fixed-width: {len(lines)} records")
