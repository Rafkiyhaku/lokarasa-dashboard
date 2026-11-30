"""Pipeline Pembersihan Data (Data Cleaning) & Pembentukan Metrik Turunan."""

import os
import re
import json
import numpy as np
import pandas as pd


def _parse_rupiah(val):
    if pd.isna(val):
        return np.nan
    s = re.sub(r"[^0-9]", "", str(val))
    return float(s) if s else np.nan


def clean_all_data(raw_dir="data/raw", clean_dir="data/clean"):
    os.makedirs(clean_dir, exist_ok=True)

    branches = pd.read_csv(os.path.join(raw_dir, "branches.csv"))
    menu_cost = pd.read_csv(os.path.join(raw_dir, "menu_cost.csv"))
    tables = pd.read_csv(os.path.join(raw_dir, "tables.csv"))
    orders = pd.read_csv(os.path.join(raw_dir, "orders.csv"))
    order_items = pd.read_csv(os.path.join(raw_dir, "order_items.csv"))
    inventory = pd.read_csv(os.path.join(raw_dir, "inventory.csv"))
    feedback = pd.read_csv(os.path.join(raw_dir, "feedback.csv"))

    audit_log = []

    # 1. Hapus duplikat pada orders
    orders_rows_before = len(orders)
    dup_count = int(orders.duplicated(subset=["order_id"]).sum())
    orders = orders.drop_duplicates(subset=["order_id"], keep="first").copy()
    orders_rows_after = len(orders)
    audit_log.append({
        "masalah": "Data duplikat (orders.order_id)",
        "jumlah_ditemukan": dup_count,
        "teknik": "drop_duplicates(subset=['order_id'], keep='first')",
        "alasan": "Mencegah penghitungan ganda pada total omzet dan jumlah pesanan.",
        "jumlah_setelah": int(orders.duplicated(subset=["order_id"]).sum()),
        "jumlah_baris_sebelum": f"orders: {orders_rows_before}",
        "jumlah_baris_sesudah": f"orders: {orders_rows_after}",
    })

    # 2. Perbaiki tipe data salah pada menu_cost.selling_price & orders.order_datetime
    menu_rows_before = len(menu_cost)
    non_numeric_before = int(pd.to_numeric(menu_cost["selling_price"], errors="coerce").isna().sum())
    menu_cost["selling_price"] = menu_cost["selling_price"].apply(_parse_rupiah).astype(int)
    orders["order_datetime"] = pd.to_datetime(orders["order_datetime"], errors="coerce")
    non_numeric_after = int(pd.to_numeric(menu_cost["selling_price"], errors="coerce").isna().sum())
    audit_log.append({
        "masalah": "Tipe data salah (menu_cost.selling_price bukan numerik)",
        "jumlah_ditemukan": non_numeric_before,
        "teknik": "Regex stripping non-digit & konversi integer; parsing datetime",
        "alasan": "Agar kalkulasi margin menu dan agregasi waktu berjalan akurat.",
        "jumlah_setelah": non_numeric_after,
        "jumlah_baris_sebelum": f"menu_cost: {menu_rows_before}",
        "jumlah_baris_sesudah": f"menu_cost: {len(menu_cost)}",
    })

    # 3. Standardisasi format tidak konsisten pada orders.order_type (tanpa .fillna)
    valid_types = {"Dine-In", "Takeaway", "Delivery"}
    inconsistent_count = int((~orders["order_type"].isin(valid_types)).sum())
    mapping_ot = {
        "dine-in": "Dine-In",
        "dine in": "Dine-In",
        "takeaway": "Takeaway",
        "take away": "Takeaway",
        "delivery": "Delivery",
    }
    orders["order_type"] = (
        orders["order_type"]
        .astype(str)
        .str.strip()
        .str.lower()
        .map(mapping_ot)
    )
    assert orders["order_type"].isna().sum() == 0, "Ditemukan NaN pada order_type setelah mapping!"

    # Pengecekan konsistensi order_type dengan table_id dan dine_duration_min
    dine_in_tanpa_table = int(((orders["order_type"] == "Dine-In") & (orders["table_id"].isna())).sum())
    non_dine_in_dengan_table = int(((orders["order_type"] != "Dine-In") & (orders["table_id"].notna())).sum())
    non_dine_in_dengan_durasi = int(((orders["order_type"] != "Dine-In") & (orders["dine_duration_min"] > 0)).sum())
    assert dine_in_tanpa_table == 0, f"Ada {dine_in_tanpa_table} pesanan Dine-In tanpa table_id!"
    assert non_dine_in_dengan_table == 0, f"Ada {non_dine_in_dengan_table} pesanan non-Dine-In dengan table_id!"

    audit_log.append({
        "masalah": "Format tidak konsisten (orders.order_type)",
        "jumlah_ditemukan": inconsistent_count,
        "teknik": "Normalisasi strip/lowercase + mapping ke 3 kategori baku (tanpa fillna)",
        "alasan": "Menghindari pemecahan kategori yang sama pada grafik dan filter.",
        "jumlah_setelah": int((~orders["order_type"].isin(valid_types)).sum()),
        "jumlah_baris_sebelum": f"orders: {len(orders)}",
        "jumlah_baris_sesudah": f"orders: {len(orders)}",
    })

    # Hitung nilai kosong asli SEBELUM outlier diubah menjadi NaN
    miss_prep_asli = int(orders["prep_time_min"].isna().sum())
    miss_pay_asli = int(orders["payment_method"].isna().sum())
    miss_rev_asli = int(feedback["review_text"].isna().sum())
    total_missing_found = miss_prep_asli + miss_pay_asli + miss_rev_asli

    # 4. Tangani outlier tidak wajar (prep_time_min < 2 atau > 60 mnt)
    orders_rows_clean_start = len(orders)
    outlier_mask = (orders["prep_time_min"] < 2) | (orders["prep_time_min"] > 60)
    outlier_count = int(outlier_mask.sum())
    orders.loc[outlier_mask, "prep_time_min"] = np.nan

    # 5. Tangani nilai kosong (termasuk NaN hasil konversi outlier)
    fb_rows_before = len(feedback)
    orders["prep_time_min"] = orders.groupby("branch_id")["prep_time_min"].transform(
        lambda s: s.fillna(round(s.median(), 1))
    )
    orders["payment_method"] = orders["payment_method"].fillna(orders["payment_method"].mode()[0])
    feedback = feedback.dropna(subset=["review_text"]).copy()

    outlier_after = int(((orders["prep_time_min"] < 2) | (orders["prep_time_min"] > 60)).sum())
    audit_log.append({
        "masalah": "Outlier tidak wajar (orders.prep_time_min < 2 atau > 60 mnt)",
        "jumlah_ditemukan": outlier_count,
        "teknik": "Konversi outlier ekstrem menjadi NaN lalu imputasi median per cabang",
        "alasan": "Nilai negatif (-5 mnt) dan 185 mnt adalah error pencatatan yang mendistorsi rata-rata.",
        "jumlah_setelah": outlier_after,
        "jumlah_baris_sebelum": f"orders: {orders_rows_clean_start}",
        "jumlah_baris_sesudah": f"orders: {len(orders)}",
    })

    remaining_missing = int(
        orders["prep_time_min"].isna().sum()
        + orders["payment_method"].isna().sum()
        + feedback["review_text"].isna().sum()
    )
    audit_log.append({
        "masalah": "Nilai kosong (prep_time_min, payment_method, review_text)",
        "jumlah_ditemukan": total_missing_found,
        "teknik": "Imputasi median (prep_time), modus (payment), drop kosong (review_text)",
        "alasan": "Menjaga distribusi numerik tetap stabil sekaligus mencegah bias pada analisis teks.",
        "jumlah_setelah": remaining_missing,
        "jumlah_baris_sebelum": f"orders: {orders_rows_clean_start}, feedback: {fb_rows_before}",
        "jumlah_baris_sesudah": f"orders: {len(orders)}, feedback: {len(feedback)}",
    })

    # METRIK TURUNAN (BAB 4.5)
    menu_cost["unit_profit"] = menu_cost["selling_price"] - menu_cost["food_cost"]
    menu_cost["margin_pct"] = ((menu_cost["selling_price"] - menu_cost["food_cost"]) / menu_cost["selling_price"] * 100).round(2)
    menu_cost["low_margin_flag"] = menu_cost["margin_pct"] < 25.0

    orders["order_date"] = orders["order_datetime"].dt.date.astype(str)
    orders["order_hour"] = orders["order_datetime"].dt.hour
    orders["day_of_week"] = orders["order_datetime"].dt.day_name()
    orders["is_delayed"] = orders["prep_time_min"] > 15.0

    inventory["is_critical_stock"] = inventory["current_stock"] <= inventory["reorder_point"]
    inventory["stock_coverage_days"] = (inventory["current_stock"] / inventory["daily_usage"]).round(1)
    inventory["monthly_usage_qty"] = (inventory["daily_usage"] * 30).round(1)
    inventory["waste_rate_pct"] = (inventory["waste_qty_30d"] / inventory["monthly_usage_qty"] * 100).round(2)

    order_items = order_items.merge(
        menu_cost[["menu_id", "menu_name", "category", "station", "margin_pct"]],
        on="menu_id",
        how="left",
    )

    branches.to_csv(os.path.join(clean_dir, "branches.csv"), index=False)
    menu_cost.to_csv(os.path.join(clean_dir, "menu_cost.csv"), index=False)
    tables.to_csv(os.path.join(clean_dir, "tables.csv"), index=False)
    orders.to_csv(os.path.join(clean_dir, "orders.csv"), index=False)
    order_items.to_csv(os.path.join(clean_dir, "order_items.csv"), index=False)
    inventory.to_csv(os.path.join(clean_dir, "inventory.csv"), index=False)
    feedback.to_csv(os.path.join(clean_dir, "feedback.csv"), index=False)

    with open(os.path.join(clean_dir, "cleaning_audit_log.json"), "w", encoding="utf-8") as f:
        json.dump(audit_log, f, indent=2, ensure_ascii=False)

    return pd.DataFrame(audit_log)


if __name__ == "__main__":
    print(clean_all_data().to_string(index=False))
