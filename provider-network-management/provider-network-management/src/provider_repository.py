"""
provider_repository.py
-----------------------
CRUD operations for provider records, plus search/filter helpers.
This is the layer any CLI, API, or UI would call into -- it never
touches SQL directly outside this file.
"""

import datetime
from src import config
from src.database import get_connection
from src.logger import get_logger

log = get_logger("provider_repository")


class ValidationError(Exception):
    pass


def _validate(network_status: str, credentialing_status: str) -> None:
    if network_status not in config.VALID_NETWORK_STATUSES:
        raise ValidationError(
            f"Invalid network_status '{network_status}'. Must be one of {config.VALID_NETWORK_STATUSES}"
        )
    if credentialing_status not in config.VALID_CREDENTIALING_STATUSES:
        raise ValidationError(
            f"Invalid credentialing_status '{credentialing_status}'. "
            f"Must be one of {config.VALID_CREDENTIALING_STATUSES}"
        )


def add_provider(
    provider_id: str,
    provider_name: str,
    npi: str,
    specialty: str,
    county: str,
    network_status: str = "IN_NETWORK",
    credentialing_status: str = "PENDING",
    contract_effective_date: str = None,
    contract_termination_date: str = None,
) -> None:
    _validate(network_status, credentialing_status)

    conn = get_connection()
    try:
        existing = conn.execute(
            "SELECT 1 FROM providers WHERE provider_id = ?", (provider_id,)
        ).fetchone()
        if existing:
            raise ValidationError(f"Provider '{provider_id}' already exists")

        conn.execute(
            """INSERT INTO providers
               (provider_id, provider_name, npi, specialty, county, network_status,
                credentialing_status, contract_effective_date, contract_termination_date)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                provider_id, provider_name, npi, specialty, county,
                network_status, credentialing_status,
                contract_effective_date, contract_termination_date,
            ),
        )
        conn.commit()
        log.info(f"Added provider {provider_id} ({provider_name}, {specialty}, {county})")
    finally:
        conn.close()


def update_status(
    provider_id: str,
    network_status: str = None,
    credentialing_status: str = None,
) -> None:
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM providers WHERE provider_id = ?", (provider_id,)
        ).fetchone()
        if not row:
            raise ValidationError(f"Provider '{provider_id}' not found")

        new_network_status = network_status or row["network_status"]
        new_credentialing_status = credentialing_status or row["credentialing_status"]
        _validate(new_network_status, new_credentialing_status)

        conn.execute(
            """UPDATE providers
               SET network_status = ?, credentialing_status = ?
               WHERE provider_id = ?""",
            (new_network_status, new_credentialing_status, provider_id),
        )
        conn.commit()
        log.info(
            f"Updated provider {provider_id}: network_status={new_network_status}, "
            f"credentialing_status={new_credentialing_status}"
        )
    finally:
        conn.close()


def terminate_provider(provider_id: str, termination_date: str = None) -> None:
    """Convenience method: marks a provider TERMINATED as of a given date."""
    termination_date = termination_date or datetime.date.today().isoformat()

    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT 1 FROM providers WHERE provider_id = ?", (provider_id,)
        ).fetchone()
        if not row:
            raise ValidationError(f"Provider '{provider_id}' not found")

        conn.execute(
            """UPDATE providers
               SET network_status = 'TERMINATED', contract_termination_date = ?
               WHERE provider_id = ?""",
            (termination_date, provider_id),
        )
        conn.commit()
        log.info(f"Terminated provider {provider_id} effective {termination_date}")
    finally:
        conn.close()


def get_provider(provider_id: str) -> dict:
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM providers WHERE provider_id = ?", (provider_id,)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def search_providers(
    specialty: str = None,
    county: str = None,
    network_status: str = None,
    credentialing_status: str = None,
    name_contains: str = None,
) -> list:
    """Flexible search -- any combination of filters may be supplied."""
    query = "SELECT * FROM providers WHERE 1=1"
    params = []

    if specialty:
        query += " AND specialty = ?"
        params.append(specialty)
    if county:
        query += " AND county = ?"
        params.append(county)
    if network_status:
        query += " AND network_status = ?"
        params.append(network_status)
    if credentialing_status:
        query += " AND credentialing_status = ?"
        params.append(credentialing_status)
    if name_contains:
        query += " AND provider_name LIKE ?"
        params.append(f"%{name_contains}%")

    query += " ORDER BY county, specialty, provider_name"

    conn = get_connection()
    try:
        rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def list_all_providers() -> list:
    return search_providers()


def expiring_credentials(days_ahead: int = 60) -> list:
    """
    Returns providers whose contract_termination_date falls within the
    next `days_ahead` days -- useful for a re-credentialing worklist.
    """
    cutoff = (datetime.date.today() + datetime.timedelta(days=days_ahead)).isoformat()
    today = datetime.date.today().isoformat()

    conn = get_connection()
    try:
        rows = conn.execute(
            """SELECT * FROM providers
               WHERE contract_termination_date IS NOT NULL
               AND contract_termination_date != ''
               AND contract_termination_date BETWEEN ? AND ?
               ORDER BY contract_termination_date""",
            (today, cutoff),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()
