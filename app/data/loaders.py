import json

import pandas as pd

from app.core.config import DATA_DIR


def load_properties() -> pd.DataFrame:
    base_df = pd.read_csv(DATA_DIR / "properties.csv")
    base_df["location_normalized"] = base_df["location"].str.lower()
    base_df["property_type_normalized"] = base_df["property_type"].str.lower()
    if "image_url" not in base_df.columns:
        base_df["image_url"] = ""
    if "listing_url" not in base_df.columns:
        base_df["listing_url"] = ""
    return base_df


def load_faqs():
    with open(DATA_DIR / "faqs.json", "r", encoding="utf-8") as fh:
        return json.load(fh)


def load_company_knowledge() -> str:
    with open(DATA_DIR / "company_knowledge.md", "r", encoding="utf-8") as fh:
        return fh.read()


def load_global_properties() -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / "global_properties.csv")
