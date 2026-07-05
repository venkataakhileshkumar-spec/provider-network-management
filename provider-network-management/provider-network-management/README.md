# Provider Network Management

A simple **base project** for managing a health plan's provider network:
adding/updating providers, tracking network and credentialing status,
flagging expiring contracts, and running network adequacy checks against
membership.

Built with Python's standard library only (`sqlite3`, `csv`) — no
external dependencies required.

## Project structure

```
provider-network-management/
├── data/
│   ├── providers.csv        # Seed data: provider roster
│   ├── membership.csv       # Seed data: member counts by county
│   └── network.db           # SQLite database (generated on first run)
├── logs/
│   └── network.log          # Run history (generated on first run)
├── src/
│   ├── config.py             # Paths, valid statuses, adequacy ratios
│   ├── logger.py             # Shared logging setup
│   ├── database.py           # Schema creation + CSV seeding
│   ├── provider_repository.py# CRUD operations on providers
│   ├── network_adequacy.py   # Provider-to-member ratio analysis
│   └── main.py                # CLI entry point
├── requirements.txt
└── README.md
```

## Run

No external packages needed — just Python 3.

```bash
python -m src.main
```

This opens an interactive menu:

```
=== Provider Network Management ===
1. List all providers
2. Search / filter providers
3. Add a new provider
4. Update network / credentialing status
5. Terminate a provider
6. Contracts expiring soon
7. Network adequacy report
0. Exit
```

### Non-interactive modes

```bash
python -m src.main --report            # print the network adequacy report and exit
python -m src.main --expiring 90        # list contracts expiring in the next 90 days
python -m src.main --reset              # wipe and reseed the database from the CSVs
```

## Core concepts

**Providers** are tracked with:
- `network_status`: `IN_NETWORK`, `OUT_OF_NETWORK`, or `TERMINATED`
- `credentialing_status`: `ACTIVE`, `PENDING`, `EXPIRED`, or `REVOKED`
- `contract_effective_date` / `contract_termination_date`

**Network adequacy** compares the number of `ACTIVE` + `IN_NETWORK`
providers per specialty in each county against a target ratio (members
per provider), configurable in `config.ADEQUACY_RATIOS`, e.g.:

```python
ADEQUACY_RATIOS = {
    "Primary Care": 1500,   # 1 PCP per 1,500 members
    "Cardiology": 5000,     # 1 cardiologist per 5,000 members
    ...
}
```

Any (county, specialty) combination short of the required count is
flagged `DEFICIENT` — the kind of gap analysis a network management or
compliance team runs regularly.

**Credentialing worklist**: `expiring_credentials()` surfaces any
provider whose contract is due to end within N days, so re-credentialing
or renegotiation can happen before a lapse.

## Extending this base project

- Add a real credentialing workflow (e.g. document upload, verification steps, approval states)
- Add provider-facing self-service (address/specialty updates go to a pending-approval queue instead of writing directly)
- Swap SQLite for Postgres by changing the connection logic in `database.py`
- Add a REST API layer (FastAPI/Flask) on top of `provider_repository.py` — it's already a clean service layer
- Add geographic distance-based adequacy (time/distance standards) instead of pure ratio-based adequacy
- Add audit logging of who changed what status and when (append a `changed_by`/`changed_at` history table)
