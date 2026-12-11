"""Turn the raw Online Retail II workbook into the cleaned CSV the dashboard reads.

Download the workbook first (UCI Machine Learning Repository, dataset 502):

    curl -L -o online_retail_II.xlsx "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
    unzip online_retail_II.zip

then run:

    python scripts/prepare_data.py online_retail_II.xlsx

The output is written to data/retail_sales_2011.csv.gz.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

CATEGORY_RULES = [
    ("Christmas & Seasonal", ["CHRISTMAS", "XMAS", "ADVENT", "SANTA", "REINDEER", "SNOWMAN", "NOEL"]),
    ("Party & Bunting", ["BUNTING", "PARTY", "GARLAND", "CONFETTI", "CAKEPOP", "CAKE POP"]),
    ("Lighting", ["NIGHT LIGHT", "LIGHT", "LED", "LAMP", "T-LIGHT", "TLIGHT", "TEALIGHT", "CANDLE", "LANTERN"]),
    ("Kitchen & Dining", ["MUG", "CUP", "TEAPOT", "BOWL", "PLATE", "JUG", "CAKE", "TEA ", "COFFEE", "CUTLERY",
                          "JAR", "BOTTLE", "GLASS", "BAKING", "SCALE", "BREAD BIN", "PANTRY", "JELLY", "EGG",
                          "MILK", "JAM MAKING", "CUTTING BOARD", "OVEN"]),
    ("Bath & Beauty", ["SOAP", "LIP GLOSS", "PLASTERS", "BATH", "HAND CREAM", "NAIL", "WASHBAG", "SPONGE"]),
    ("Storage & Furniture", ["BASKET", "CABINET", "SHELF", "STORAGE", "DRAWER", "RACK", "SUITCASE", "TROLLEY",
                             "HOOK", "HANGER", "CUBE"]),
    ("Bags & Cases", ["BAG", "SHOPPER", "PURSE", "WALLET", "CASE", "BOX", "TIN"]),
    ("Stationery & Craft", ["CARD", "PAPER", "NOTEBOOK", "JOURNAL", "PEN ", "PENCIL", "STICKER", "WRAP",
                            "ENVELOPE", "CHALK", "RIBBON", "TAPE", "PAINT SET", "MEMO", "BOARD", "CLIP"]),
    ("Textiles & Soft Furnishing", ["TOWEL", "APRON", "CUSHION", "SCARF", "DOORMAT", "MAT ", "THROW", "BLANKET",
                                    "TEA COSY", "PEG", "FABRIC", "SEWING"]),
    ("Toys & Games", ["TOY", "GAME", "DOLL", "PUZZLE", "PLAYHOUSE", "SKIPPING", "BALLOON", "TEDDY", "BEAR",
                      "SPACEBOY", "WOODEN ANIMALS", "JIGSAW"]),
    ("Home Decor", ["DECORATION", "ORNAMENT", "FRAME", "SIGN", "CLOCK", "HEART", "DOORSTOP", "WALL ", "WORD",
                    "LETTER", "PLAQUE", "VASE", "POT", "FIGURINE", "PHOTO"]),
    ("Garden & Outdoor", ["GARDEN", "PLANT", "WATERING", "BIRD", "PARASOL", "WINDMILL", "FLYTRAP", "SEED",
                          "FLOWER", "PICNIC"]),
]

NON_PRODUCT_CODES = ["POST", "D", "M", "BANK CHARGES", "DOT", "CRUK", "PADS", "C2", "S", "AMAZONFEE", "GIFT"]
ADJUSTMENT_CODES = ["B", "TEST001", "TEST002", "ADJUST", "SP1002"]


def category_of(description: str) -> str:
    text = str(description).upper()
    for name, keywords in CATEGORY_RULES:
        if any(keyword in text for keyword in keywords):
            return name
    return "Other"


def main(source: str) -> None:
    frame = pd.read_excel(source, sheet_name="Year 2010-2011", engine="calamine")
    print(f"raw rows: {len(frame):,}")

    frame = frame.dropna(subset=["Invoice", "StockCode", "Description", "InvoiceDate"])
    frame["Invoice"] = frame["Invoice"].astype(str).str.strip()
    frame["StockCode"] = frame["StockCode"].astype(str).str.strip().str.upper()
    frame["Description"] = frame["Description"].astype(str).str.strip()

    # cancellations and non-merchandise lines would distort revenue
    frame = frame[~frame["Invoice"].str.startswith("C")]
    frame = frame[~frame["StockCode"].isin(NON_PRODUCT_CODES)]
    frame = frame[~frame["StockCode"].isin(ADJUSTMENT_CODES)]
    frame = frame[~frame["Description"].str.upper().str.contains("ADJUST|BAD DEBT")]
    frame = frame[(frame["Quantity"] > 0) & (frame["Price"] > 0)]

    frame["InvoiceDate"] = pd.to_datetime(frame["InvoiceDate"])
    frame["CustomerType"] = np.where(frame["Customer ID"].isna(), "Guest", "Registered")
    frame["Customer ID"] = frame["Customer ID"].astype("Int64")
    frame["Category"] = frame["Description"].map(category_of)
    frame["Revenue"] = (frame["Quantity"] * frame["Price"]).round(2)

    frame = frame.rename(columns={"Customer ID": "CustomerID", "Price": "UnitPrice"})
    frame = frame[["Invoice", "StockCode", "Description", "Quantity", "InvoiceDate", "UnitPrice",
                   "Revenue", "CustomerID", "CustomerType", "Country", "Category"]]
    frame = frame.sort_values(["InvoiceDate", "Invoice"]).reset_index(drop=True)

    target = Path(__file__).resolve().parent.parent / "data" / "retail_sales_2011.csv.gz"
    target.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(target, index=False, compression="gzip", date_format="%Y-%m-%d %H:%M")
    print(f"clean rows: {len(frame):,} -> {target}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "online_retail_II.xlsx")
