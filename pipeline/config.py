"""Paths and constants. Change SOURCE_FILE when a new UPU release arrives."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE_FILE = ROOT / "data" / "raw" / "UPU_Statistics_1999-2024_all_countries_all_data_09.12.26.xlsx"
SOURCE_LABEL = "UPU Postal Statistics 1999-2024, all countries, all data"
SOURCE_DATE = "09.12.26"
REGISTRY_FILE = ROOT / "data" / "registry" / "indicator-registry_v20.1.csv"
DIST = ROOT / "dist"
DOMAIN = "postalsector.com"
SITE_NAME = "Postal Intelligence Portal"

REGIONAL_SHEETS = ("Industrial", "LAC", "Europe", "Asia", "Arab", "Africa")
STACKED_SHEET = "COUNTRY_FACTS"
GDP_SHEET = "DIM_GDP_WB"     # GDP growth (annual %) per country and year, a sheet of the same workbook

# Administrations knowingly excluded (no current ISO country).
EXCLUDED_ADMINISTRATIONS = {"[DEPRECATED] - Serbia and Montenegro"}

EXCHANGE_RATE = "1.5"      # national currency per SDR
USA_ISO3 = "USA"
FIRST_YEAR, LAST_YEAR = 1999, 2024
