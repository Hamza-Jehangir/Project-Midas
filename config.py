"""Shared paths and city definitions for the Milestone 3 pipeline."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent
DATA = PROJECT / "datasets"
OUT = ROOT / "outputs"
FIG = ROOT / "figures"

FIRE_PATH = DATA / "Air Composition" / "fire_archive_SV-C2_843719.csv"
EMISSION_PATHS = {
    "pm2_5": DATA / "Industrial Dataset" / "DATA" / "emissions_pm2_5_v5_12_0.csv",
    "nox": DATA / "Industrial Dataset" / "DATA" / "emissions_nox_v5_12_0.csv",
    "co": DATA / "Industrial Dataset" / "DATA" / "emissions_co_v5_12_0.csv",
}
IHME_PATH = DATA / "Healthcare" / "IHME-GBD_2023_DATA-8cecbd64-1.csv"

# Approximate city centroids. Radii are declared proxies, not official boundaries.
CITIES = [
    {"city": "Lahore", "lat": 31.5204, "lon": 74.3587, "province": "Punjab"},
    {"city": "Karachi", "lat": 24.8607, "lon": 67.0011, "province": "Sindh"},
    {"city": "Faisalabad", "lat": 31.4504, "lon": 73.1350, "province": "Punjab"},
    {"city": "Islamabad", "lat": 33.6844, "lon": 73.0479, "province": "Islamabad Capital Territory"},
    {"city": "Rawalpindi", "lat": 33.5651, "lon": 73.0169, "province": "Punjab"},
    {"city": "Multan", "lat": 30.1575, "lon": 71.5249, "province": "Punjab"},
    {"city": "Peshawar", "lat": 34.0151, "lon": 71.5249, "province": "Khyber Pakhtunkhwa"},
    {"city": "Quetta", "lat": 30.1798, "lon": 66.9750, "province": "Balochistan"},
]

RADII_KM = [10, 25, 50]
PRIMARY_RADIUS_KM = 25
GRID_DEG = 0.25

# Primary emissions series used for trends and baselines.
PRIMARY_GAS = "pm2_5"
