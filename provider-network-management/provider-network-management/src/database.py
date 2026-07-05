"""
database.py
-----------
Owns the SQLite schema for the provider network system and handles
first-run seeding from the sample CSV files in data/.
"""

import sqlite3
import csv
import os
from src import config
from src.logger import get_logger

log = get_logger("database")

SCHEMA = """
CREATE TABLE IF NOT EXISTS providers (
    provider_id             TEXT PRIMARY KEY,
    provider_name           TEXT NOT NULL,
    npi                     TEXT NOT NULL,
    specialty               TEXT NOT NULL,
    county                  TEXT NOT NULL,
    network_status          TEXT NOT NULL,
    credentialing_status    TEXT NOT NULL,
    contract_effective_date TEXT,
    contract_termination_date TEXT
);

CREATE TABLE IF NOT EXISTS membership (
    county          TEXT PRIMARY KEY,
    member_count    INTEGER NOT NULL
);
"""


def get_connection() -> sqlite3.Connection:
    os.makedirs(config.DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(config.DB_FILE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(reset: bool = False) -> None:
    """
    Creates tables if they don't exist. If reset=True, drops and
    reseeds everything from the CSV files (useful for demos/tests).
    """
    conn = get_connection()
    try:
        if reset:
            log.info("Resetting database (dropping existing tables)")
            conn.executescript("DROP TABLE IF EXISTS providers; DROP TABLE IF EXISTS membership;")

        conn.executescript(SCHEMA)

        provider_count = conn.execute("SELECT COUNT(*) FROM providers").fetchone()[0]
        if provider_count == 0:
            _seed_providers(conn)

        membership_count = conn.execute("SELECT COUNT(*) FROM membership").fetchone()[0]
        if membership_count == 0:
            _seed_membership(conn)

        conn.commit()
        log.info(f"Database ready at {config.DB_FILE}")
    finally:
        conn.close()


def _seed_providers(conn: sqlite3.Connection) -> None:
    log.info(f"Seeding providers from {config.PROVIDERS_SEED_FILE}")
    with open(config.PROVIDERS_SEED_FILE, newline="") as f:
        reader = csv.DictReader(f)
        rows = [
            (
                r["provider_id"], r["provider_name"], r["npi"], r["specialty"],
                r["county"], r["network_status"], r["credentialing_status"],
                r["contract_effective_date"] or None,
                r["contract_termination_date"] or None,
            )
            for r in reader
        ]
    conn.executemany(
        """INSERT INTO providers
           (provider_id, provider_name, npi, specialty, county, network_status,
            credentialing_status, contract_effective_date, contract_termination_date)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        rows,
    )
    log.info(f"Seeded {len(rows)} providers")


def _seed_membership(conn: sqlite3.Connection) -> None:
    log.info(f"Seeding membership from {config.MEMBERSHIP_SEED_FILE}")
    with open(config.MEMBERSHIP_SEED_FILE, newline="") as f:
        reader = csv.DictReader(f)
        rows = [(r["county"], int(r["member_count"])) for r in reader]
    conn.executemany(
        "INSERT INTO membership (county, member_count) VALUES (?, ?)", rows
    )
    log.info(f"Seeded membership for {len(rows)} counties")
