"""Data loader untuk aplikasi dashboard LokaRasa Kitchen."""

import os
import pandas as pd


def load_clean_data(clean_dir="data/clean"):
    """Memuat seluruh 7 tabel bersih ke dalam dictionary DataFrame."""
    data = {
        "branches": pd.read_csv(os.path.join(clean_dir, "branches.csv")),
        "menu_cost": pd.read_csv(os.path.join(clean_dir, "menu_cost.csv")),
        "tables": pd.read_csv(os.path.join(clean_dir, "tables.csv")),
        "orders": pd.read_csv(os.path.join(clean_dir, "orders.csv")),
        "order_items": pd.read_csv(os.path.join(clean_dir, "order_items.csv")),
        "inventory": pd.read_csv(os.path.join(clean_dir, "inventory.csv")),
        "feedback": pd.read_csv(os.path.join(clean_dir, "feedback.csv")),
    }
    data["orders"]["order_datetime"] = pd.to_datetime(data["orders"]["order_datetime"])
    data["orders"]["order_date_dt"] = pd.to_datetime(data["orders"]["order_date"])
    return data
