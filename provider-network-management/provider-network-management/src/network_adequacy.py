"""
network_adequacy.py
--------------------
Computes network adequacy: for each (county, specialty) combination,
compares the number of ACTIVE, IN_NETWORK providers against the
membership-based target ratio defined in config.ADEQUACY_RATIOS, and
flags any gaps.

This is the kind of check a payer runs regularly to make sure the
network has enough in-network, credentialed providers to serve its
membership -- a real regulatory requirement in many states/programs.
"""

import math
from src import config
from src.database import get_connection
from src.logger import get_logger

log = get_logger("network_adequacy")


def _required_ratio(specialty: str) -> int:
    return config.ADEQUACY_RATIOS.get(specialty, config.DEFAULT_RATIO)


def adequacy_report() -> list:
    """
    Returns a list of dicts, one per (county, specialty) combination
    that has either providers or a defined adequacy standard, e.g.:

    {
        "county": "Cook",
        "specialty": "Primary Care",
        "member_count": 45000,
        "active_in_network_providers": 1,
        "required_providers": 30,
        "gap": 29,
        "status": "DEFICIENT"
    }
    """
    conn = get_connection()
    try:
        membership_rows = conn.execute("SELECT * FROM membership").fetchall()
        membership = {r["county"]: r["member_count"] for r in membership_rows}

        specialties = sorted(config.ADEQUACY_RATIOS.keys())
        report = []

        for county, member_count in membership.items():
            for specialty in specialties:
                active_count = conn.execute(
                    """SELECT COUNT(*) FROM providers
                       WHERE county = ? AND specialty = ?
                       AND network_status = 'IN_NETWORK'
                       AND credentialing_status = 'ACTIVE'""",
                    (county, specialty),
                ).fetchone()[0]

                ratio = _required_ratio(specialty)
                required = math.ceil(member_count / ratio)
                gap = max(0, required - active_count)

                report.append({
                    "county": county,
                    "specialty": specialty,
                    "member_count": member_count,
                    "active_in_network_providers": active_count,
                    "required_providers": required,
                    "gap": gap,
                    "status": "DEFICIENT" if gap > 0 else "ADEQUATE",
                })

        report.sort(key=lambda r: (-r["gap"], r["county"], r["specialty"]))
        return report
    finally:
        conn.close()


def print_report(report: list = None) -> None:
    report = report if report is not None else adequacy_report()

    header = f"{'County':<10} {'Specialty':<15} {'Members':>8} {'Active':>7} {'Required':>9} {'Gap':>5}  Status"
    print(header)
    print("-" * len(header))
    for row in report:
        print(
            f"{row['county']:<10} {row['specialty']:<15} {row['member_count']:>8} "
            f"{row['active_in_network_providers']:>7} {row['required_providers']:>9} "
            f"{row['gap']:>5}  {row['status']}"
        )

    deficient = [r for r in report if r["status"] == "DEFICIENT"]
    print()
    print(f"Summary: {len(deficient)} of {len(report)} (county, specialty) combinations are DEFICIENT")
