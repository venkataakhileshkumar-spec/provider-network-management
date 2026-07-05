"""
config.py
---------
Central configuration for the Provider Network Management system.
"""

import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DATA_DIR = os.path.join(BASE_DIR, "data")
LOG_DIR = os.path.join(BASE_DIR, "logs")

PROVIDERS_SEED_FILE = os.path.join(DATA_DIR, "providers.csv")
MEMBERSHIP_SEED_FILE = os.path.join(DATA_DIR, "membership.csv")

DB_FILE = os.path.join(DATA_DIR, "network.db")
LOG_FILE = os.path.join(LOG_DIR, "network.log")

VALID_NETWORK_STATUSES = {"IN_NETWORK", "OUT_OF_NETWORK", "TERMINATED"}
VALID_CREDENTIALING_STATUSES = {"ACTIVE", "PENDING", "EXPIRED", "REVOKED"}

# Network adequacy standard: minimum number of ACTIVE, IN_NETWORK providers
# required per specialty for every N members in a county.
# e.g. 1 Primary Care provider per 1,500 members; 1 specialist per 5,000 members.
ADEQUACY_RATIOS = {
    "Primary Care": 1500,
    "Pediatrics": 2000,
    "Psychiatry": 3000,
    "Cardiology": 5000,
    "Pulmonology": 6000,
    "Endocrinology": 6000,
    "Orthopedics": 6000,
}
DEFAULT_RATIO = 7500  # fallback for any specialty not listed above
