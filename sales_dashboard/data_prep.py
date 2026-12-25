"""Loads the raw Stage 1 Excel file and cleans it.

Two cleaning methods are available:
  "recalculated" - broken values are recalculated from the other columns
  "stage1"       - the same steps as the Stage 1 notebook (median filling)
"""
from pathlib import Path

import pandas as pd

RAW_FILE = Path(__file__).parent / "data" / "sales_data_dirty_1200.xlsx"

PRIORITY_NAMES = {"C": "Critical", "H": "High", "M": "Medium", "L": "Low"}

# ISO-3 codes let Plotly place each country on the map
ISO3 = {
    "Albania": "ALB", "Angola": "AGO", "Australia": "AUS", "Austria": "AUT",
    "Azerbaijan": "AZE", "Bangladesh": "BGD", "Belize": "BLZ", "Brunei": "BRN",
    "Bulgaria": "BGR", "Burkina Faso": "BFA", "Cameroon": "CMR", "Cape Verde": "CPV",
    "Costa Rica": "CRI", "Cote D'Ivoire": "CIV",
    "Democratic Republic Of The Congo": "COD", "Djibouti": "DJI", "East Timor": "TLS",
    "Fiji": "FJI", "France": "FRA", "Gabon": "GAB", "Grenada": "GRD", "Haiti": "HTI",
    "Honduras": "HND", "Kenya": "KEN", "Kiribati": "KIR", "Kuwait": "KWT",
    "Kyrgyzstan": "KGZ", "Laos": "LAO", "Lebanon": "LBN", "Lesotho": "LSO",
    "Libya": "LBY", "Lithuania": "LTU", "Macedonia": "MKD", "Madagascar": "MDG",
    "Malaysia": "MYS", "Mali": "MLI", "Mexico": "MEX", "Moldova": "MDA",
    "Monaco": "MCO", "Mongolia": "MNG", "Mozambique": "MOZ", "Myanmar": "MMR",
    "New Zealand": "NZL", "Nicaragua": "NIC", "Niger": "NER", "Norway": "NOR",
    "Pakistan": "PAK", "Portugal": "PRT", "Romania": "ROU", "Russia": "RUS",
    "Rwanda": "RWA", "Samoa": "WSM", "Sao Tome And Principe": "STP",
    "Saudi Arabia": "SAU", "Senegal": "SEN", "Sierra Leone": "SLE", "Slovakia": "SVK",
    "Slovenia": "SVN", "Solomon Islands": "SLB", "South Sudan": "SSD", "Spain": "ESP",
    "Sri Lanka": "LKA", "Switzerland": "CHE", "Syria": "SYR", "The Gambia": "GMB",
    "Turkmenistan": "TKM", "Tuvalu": "TUV", "Zambia": "ZMB",
}


def load_clean_data(method: str = "recalculated") -> pd.DataFrame:
    df = pd.read_excel(RAW_FILE)

    # --- Steps shared by both methods -------------------------------------
    for col in ["Region", "Country", "Item Type", "Sales Channel"]:
        df[col] = df[col].astype(str).str.strip().str.title()
    df["Region"] = df["Region"].str.replace(" And The ", " and the ").str.replace(" And ", " and ")

    df["Units Sold"] = pd.to_numeric(
        df["Units Sold"].astype(str).str.replace(" units", "", regex=False), errors="coerce"
    )
    df.loc[df["Units Sold"] > 100_000, "Units Sold"] = float("nan")
    df.loc[df["Unit Price"] < 0, "Unit Price"] = float("nan")
    df["Order Date"] = pd.to_datetime(df["Order Date"], format="%m/%d/%Y")
    df["Ship Date"] = pd.to_datetime(df["Ship Date"], format="%m/%d/%Y")
    df["Order Priority"] = df["Order Priority"].map(PRIORITY_NAMES)

    # --- Missing and wrong values -----------------------------------------
    if method == "stage1":
        for col in ["Units Sold", "Unit Price", "Total Profit"]:
            df[col] = df[col].fillna(df[col].median())
        df["Order Priority"] = df["Order Priority"].fillna("Medium")
        df["Ship Date"] = df["Ship Date"].fillna(df["Order Date"])
        df = df.drop_duplicates()
    else:
        # Every item type has one fixed price, so a missing price is known
        price_list = df.groupby("Item Type")["Unit Price"].first()
        df["Unit Price"] = df["Item Type"].map(price_list)
        # Total Cost = Units Sold x Unit Cost, and both cost columns are complete
        df["Units Sold"] = (df["Total Cost"] / df["Unit Cost"]).round()
        # A few raw revenues were 1.5x too high, so revenue is recalculated
        df["Total Revenue"] = (df["Units Sold"] * df["Unit Price"]).round(2)
        df["Total Profit"] = (df["Total Revenue"] - df["Total Cost"]).round(2)
        # These two cannot be recalculated, so they are left visibly unknown
        df["Order Priority"] = df["Order Priority"].fillna("Not recorded")
        df = df.drop_duplicates(subset="Order ID")

    # --- New columns -------------------------------------------------------
    df["Units Sold"] = df["Units Sold"].round().astype(int)
    df["Order Year"] = df["Order Date"].dt.year
    df["Profit Margin"] = df["Total Profit"] / df["Total Revenue"]
    df["Shipping Days"] = (df["Ship Date"] - df["Order Date"]).dt.days
    df["ISO3"] = df["Country"].map(ISO3)
    return df.reset_index(drop=True)
