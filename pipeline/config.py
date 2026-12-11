"""Paths and constants. Change the file names here when a new release of a workbook arrives."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
# Three workbooks, joined on ISO-3 (UPU names are mapped to ISO-3 through Country Definitions).
UPU_FILE = RAW / "UPU_Statistics_1999-2024_all_countries_all_data_11.12.26.xlsx"   # COUNTRY_FACTS, DIM_INDICATOR
COUNTRY_FILE = RAW / "Country_Definitions_10.12.26.xlsx"   # DIM_COUNTRY, OPERATOR_FACTS, REGULATOR_FACTS
WB_FILE = RAW / "WB_Statistics_2025.xlsx"                   # World Bank GDP tables, keyed by ISO-3
SOURCE_FILE = UPU_FILE
SOURCE_LABEL = "UPU Postal Statistics 1999-2024, all countries, all data"
SOURCE_DATE = "11.12.26"
REGISTRY_FILE = ROOT / "data" / "registry" / "indicator-registry_v20.1.csv"
DIST = ROOT / "dist"
DOMAIN = "postalsector.com"
SITE_NAME = "Postal Intelligence Portal"

FACTS_SHEET = "COUNTRY_FACTS"        # every UPU fact; the regional sheets are never read (Paul, Dec 11)
INDICATOR_SHEET = "DIM_INDICATOR"
GDP_GROWTH_SHEET = "DIM_GDPGRTH_WB(ZG)"   # GDP growth (annual %), NY.GDP.MKTP.KD.ZG
GDP_LCU_SHEET = "DIM_GDP_WB(CN)"         # GDP (current LCU), NY.GDP.MKTP.CN

# Administrations knowingly excluded (no current ISO country).
EXCLUDED_ADMINISTRATIONS = {"[DEPRECATED] - Serbia and Montenegro"}

EXCHANGE_RATE = "1.5"      # national currency per SDR
USA_ISO3 = "USA"
FIRST_YEAR, LAST_YEAR = 1999, 2024

# Currency changeovers, for comparing revenue in national currency (5.1 x 1.5) with World Bank
# GDP in current LCU. The World Bank states every year in today's currency; UPU's 1.5 is in the
# currency of the day. Each entry is (old units per new unit, legal changeover year): the fixed
# legal conversion rate. The year UPU itself switches is read from 1.5 (search near the legal
# year), and earlier rates are divided by the factor. Croatia's rate is from Paul (Dec 11).
CURRENCY_CHANGEOVERS: dict[str, list[tuple[float, int]]] = {
    # Euro
    "AUT": [(13.7603, 2002)], "BEL": [(40.3399, 2002)], "DEU": [(1.95583, 2002)], "ESP": [(166.386, 2002)],
    "FIN": [(5.94573, 2002)], "FRA": [(6.55957, 2002)], "GRC": [(340.75, 2002)], "IRL": [(0.787564, 2002)],
    "ITA": [(1936.27, 2002)], "LUX": [(40.3399, 2002)], "NLD": [(2.20371, 2002)], "PRT": [(200.482, 2002)],
    "SVN": [(239.64, 2007)], "CYP": [(0.585274, 2008)], "MLT": [(0.4293, 2008)], "SVK": [(30.126, 2009)],
    "EST": [(15.6466, 2011)], "LVA": [(0.702804, 2014)], "LTU": [(3.4528, 2015)], "HRV": [(7.5345, 2023)],
    # Redenominations
    "TUR": [(1_000_000, 2005)], "ROU": [(10_000, 2005)], "MDG": [(5, 2005)], "AZE": [(5_000, 2006)],
    "MOZ": [(1_000, 2006)], "GHA": [(10_000, 2007)], "VEN": [(1_000, 2008)], "ZMB": [(1_000, 2013)],
    "BLR": [(10_000, 2016)], "MRT": [(10, 2018)], "STP": [(1_000, 2018)],
}
CHANGEOVER_SEARCH = 3   # years either side of the legal year in which UPU's switch is looked for
# A five-year window is left out of the national-currency comparison when GDP converted to SDR
# with 1.5 changes by more than this factor: a currency unit change not listed above.
UNIT_BREAK_FACTOR = 10

# Likely UPU reporting breaks in 5.1, flagged (never removed) on the revenue vs GDP chart:
# iso3 -> (year before, year after). Any five-year window holding both years is flagged.
REPORTING_BREAKS: dict[str, tuple[int, int]] = {
    "UKR": (2023, 2024), "COM": (2023, 2024), "NAM": (2021, 2022), "LSO": (2019, 2020), "ETH": (2019, 2020),
}
