"""Perhitungan KPI (termasuk Occupancy Rate dinamis & penanganan non-Dine-In),
Panel Insight Otomatis (5 Aturan Bisnis dengan seluruh ambang di THRESHOLDS),
dan Validasi KPI (Bab 7.2)."""

import os
import pandas as pd

# Seluruh ambang batas utama & tingkat keparahan disimpan terpusat
THRESHOLDS = {
    "low_margin_pct": 25.0,
    "low_margin_high_severity_pct": 22.0,
    "critical_stock_high_days": 1.2,
    "delayed_branch_pct": 20.0,
    "delayed_branch_high_pct": 30.0,
    "high_waste_rate_pct": 8.0,
    "high_waste_rate_high_pct": 10.0,
    "low_rating": 4.0,
    "low_rating_high_severity": 3.85,
}


def filter_datasets(data, start_date, end_date, selected_branches, selected_categories, selected_order_types=None):
    """Menerapkan filter global dashboard secara transparan sesuai cakupan tiap tabel:
    - Filter Tanggal, Cabang, & Jenis Layanan -> orders, order_items, feedback.
    - Filter Kategori Menu -> order_items & menu_cost (omzet, laba, margin, V-01, V-02, V-09).
    - Filter Cabang -> inventory & tables (inventory bersifat agregat 30 hari tanpa kolom tanggal).
    """
    orders_ops = data["orders"].copy()
    items_all = data["order_items"].copy()
    branches = data["branches"].copy()
    inventory = data["inventory"].copy()
    feedback = data["feedback"].copy()
    menu_cost = data["menu_cost"].copy()
    tables = data["tables"].copy()

    if selected_branches:
        orders_ops = orders_ops[orders_ops["branch_id"].isin(selected_branches)]
        branches = branches[branches["branch_id"].isin(selected_branches)]
        inventory = inventory[inventory["branch_id"].isin(selected_branches)]
        feedback = feedback[feedback["branch_id"].isin(selected_branches)]
        tables = tables[tables["branch_id"].isin(selected_branches)]

    orders_ops = orders_ops[
        (orders_ops["order_date_dt"].dt.date >= start_date)
        & (orders_ops["order_date_dt"].dt.date <= end_date)
    ]

    if selected_order_types:
        orders_ops = orders_ops[orders_ops["order_type"].isin(selected_order_types)]

    feedback = feedback[feedback["order_id"].isin(orders_ops["order_id"])]
    items_in_scope = items_all[items_all["order_id"].isin(orders_ops["order_id"])]

    all_cats = set(data["menu_cost"]["category"].unique().tolist())
    is_cat_filtered = bool(selected_categories) and (set(selected_categories) != all_cats)

    if selected_categories:
        items_filtered = items_in_scope[items_in_scope["category"].isin(selected_categories)]
        menu_cost = menu_cost[menu_cost["category"].isin(selected_categories)]
    else:
        items_filtered = items_in_scope

    jumlah_hari = max(1, (end_date - start_date).days + 1)
    has_dine_in_selected = True if not selected_order_types else ("Dine-In" in selected_order_types)

    return {
        "orders": orders_ops,
        "order_items": items_filtered,
        "order_items_all_cat": items_in_scope,
        "branches": branches,
        "inventory": inventory,
        "feedback": feedback,
        "menu_cost": menu_cost,
        "tables": tables,
        "jumlah_hari": jumlah_hari,
        "is_cat_filtered": is_cat_filtered,
        "has_dine_in_selected": has_dine_in_selected,
    }


def hitung_okupansi(orders, tables, branches, jam_operasional=12, jumlah_hari=30):
    """Menghitung Occupancy Rate keseluruhan, per cabang, dan khusus jam puncak.

    Asumsi:
    - Jam operasional restoran: pukul 10:00-22:00 WIB (12 jam/hari).
    - Jam puncak: pukul 12, 13, 18, 19, dan 20 WIB (5 jam/hari).
    - Terisi = jumlah dine_duration_min dari pesanan Completed bertipe Dine-In.
    - Kapasitas = total_tables x (jam x 60 menit) x jumlah_hari.
    """
    jam_puncak = [12, 13, 18, 19, 20]
    durasi_puncak = len(jam_puncak)

    if len(orders) == 0 or len(branches) == 0 or jumlah_hari <= 0:
        return {"overall_pct": 0.0, "peak_pct": 0.0, "per_branch": pd.DataFrame()}

    dine_comp = orders[(orders["status"] == "Completed") & (orders["order_type"] == "Dine-In")].copy()
    if "order_hour" not in dine_comp.columns:
        dine_comp["order_hour"] = pd.to_datetime(dine_comp["order_datetime"]).dt.hour

    meja_per_cabang = tables.groupby("branch_id")["table_id"].nunique().rename("jml_meja_aktual")
    br_df = branches[["branch_id", "branch_name", "city", "total_tables"]].merge(
        meja_per_cabang, on="branch_id", how="left"
    )
    br_df["jml_meja"] = br_df["jml_meja_aktual"].fillna(br_df["total_tables"]).astype(int)

    rows = []
    for _, br in br_df.iterrows():
        b_id = br["branch_id"]
        b_dine = dine_comp[dine_comp["branch_id"] == b_id]
        b_peak = b_dine[b_dine["order_hour"].isin(jam_puncak)]

        terisi_menit = float(b_dine["dine_duration_min"].sum())
        kapasitas_menit = int(br["jml_meja"]) * (jam_operasional * 60) * jumlah_hari
        occ_pct = (terisi_menit / kapasitas_menit * 100) if kapasitas_menit > 0 else 0.0

        terisi_puncak = float(b_peak["dine_duration_min"].sum())
        kapasitas_puncak = int(br["jml_meja"]) * (durasi_puncak * 60) * jumlah_hari
        occ_peak_pct = (terisi_puncak / kapasitas_puncak * 100) if kapasitas_puncak > 0 else 0.0

        rows.append({
            "branch_id": b_id,
            "branch_name": br["branch_name"],
            "city": br["city"],
            "total_tables": int(br["jml_meja"]),
            "dine_in_orders": len(b_dine),
            "avg_duration_min": round(float(b_dine["dine_duration_min"].mean()), 1) if len(b_dine) else 0.0,
            "terisi_menit": int(terisi_menit),
            "kapasitas_menit": int(kapasitas_menit),
            "occupancy_rate_pct": round(occ_pct, 2),
            "peak_occupancy_rate_pct": round(occ_peak_pct, 2),
        })

    per_branch_df = pd.DataFrame(rows)
    total_meja = int(br_df["jml_meja"].sum())
    total_terisi = float(dine_comp["dine_duration_min"].sum())
    total_kapasitas = total_meja * (jam_operasional * 60) * jumlah_hari
    overall_pct = (total_terisi / total_kapasitas * 100) if total_kapasitas > 0 else 0.0

    total_terisi_puncak = float(dine_comp[dine_comp["order_hour"].isin(jam_puncak)]["dine_duration_min"].sum())
    total_kapasitas_puncak = total_meja * (durasi_puncak * 60) * jumlah_hari
    peak_pct = (total_terisi_puncak / total_kapasitas_puncak * 100) if total_kapasitas_puncak > 0 else 0.0

    return {
        "overall_pct": round(overall_pct, 2),
        "peak_pct": round(peak_pct, 2),
        "per_branch": per_branch_df,
    }


def compute_kpis(filtered, jam_operasional=12):
    """Menghitung KPI utama operasional & keuangan sesuai filter aktif."""
    orders = filtered["orders"]
    completed = orders[orders["status"] == "Completed"]
    items = filtered["order_items"][filtered["order_items"]["order_id"].isin(completed["order_id"])]
    inventory = filtered["inventory"]
    branches = filtered["branches"]
    tables = filtered["tables"]
    feedback = filtered["feedback"]
    jumlah_hari = filtered["jumlah_hari"]
    has_dine_in = filtered.get("has_dine_in_selected", True)

    total_revenue = float(items["subtotal"].sum()) if len(items) else 0.0
    total_profit = float(items["item_profit"].sum()) if len(items) else 0.0
    total_orders = int(len(completed))
    avg_order_value = (total_revenue / total_orders) if total_orders > 0 else 0.0
    avg_prep_time = float(completed["prep_time_min"].mean()) if total_orders else 0.0
    delayed_rate = float(completed["is_delayed"].mean() * 100) if total_orders else 0.0
    profit_margin = (total_profit / total_revenue * 100) if total_revenue > 0 else 0.0

    if has_dine_in:
        okupansi = hitung_okupansi(
            orders, tables, branches, jam_operasional=jam_operasional, jumlah_hari=jumlah_hari
        )
        occ_val = okupansi["overall_pct"]
        peak_occ_val = okupansi["peak_pct"]
        occ_per_br = okupansi["per_branch"]
    else:
        occ_val = None
        peak_occ_val = None
        occ_per_br = pd.DataFrame()

    food_waste_cost_30d = float(inventory["waste_cost_30d"].sum()) if len(inventory) else 0.0
    avg_waste_rate = float(inventory["waste_rate_pct"].mean()) if len(inventory) else 0.0
    avg_rating = float(feedback["rating"].mean()) if len(feedback) else 0.0
    critical_stock_count = int(inventory["is_critical_stock"].sum()) if len(inventory) else 0

    return {
        "total_revenue": total_revenue,
        "total_profit": total_profit,
        "total_orders": total_orders,
        "avg_order_value": round(avg_order_value, 0),
        "avg_prep_time": round(avg_prep_time, 2),
        "delayed_rate": round(delayed_rate, 2),
        "occupancy_rate": occ_val,
        "peak_occupancy_rate": peak_occ_val,
        "occupancy_per_branch": occ_per_br,
        "has_dine_in": has_dine_in,
        "profit_margin": round(profit_margin, 2),
        "food_waste_cost_30d": round(food_waste_cost_30d, 0),
        "avg_waste_rate": round(avg_waste_rate, 2),
        "avg_rating": round(avg_rating, 2),
        "critical_stock_count": critical_stock_count,
        "jumlah_hari": jumlah_hari,
    }


def generate_insights(menu_cost, inventory, completed_orders, feedback, thresholds=None, branches=None):
    """Panel Insight Otomatis berbasis 5 aturan bisnis (R-01 s.d. R-05).
    Mengembalikan DataFrame terstruktur 6 kolom dan aman bila DataFrame input kosong.
    """
    th = thresholds if thresholds is not None else THRESHOLDS
    kolom = ["kode_aturan", "peringatan", "tingkat", "objek", "temuan", "tindakan_disarankan"]
    rows = []

    branch_map = {}
    if branches is not None and len(branches) > 0:
        branch_map = dict(zip(branches["branch_id"], branches["branch_name"]))

    def _nama_cabang(b_id):
        return f"{b_id} ({branch_map[b_id]})" if b_id in branch_map else str(b_id)

    # R-01: Low Margin Alert
    if menu_cost is not None and len(menu_cost) > 0:
        low_m = menu_cost[menu_cost["margin_pct"] < th["low_margin_pct"]].sort_values("margin_pct")
        for _, r in low_m.iterrows():
            rows.append({
                "kode_aturan": "R-01",
                "peringatan": "Low Margin Alert",
                "tingkat": "Tinggi" if r["margin_pct"] < th["low_margin_high_severity_pct"] else "Sedang",
                "objek": f"Menu: {r['menu_name']}",
                "temuan": f"Margin {r['margin_pct']:.2f}% (< {th['low_margin_pct']:.0f}%); Harga Rp {int(r['selling_price']):,}, Cost Rp {int(r['food_cost']):,}",
                "tindakan_disarankan": "Lakukan repricing bertahap (+5-8%), standarisasi gramasi porsi, atau negosiasi ulang pemasok protein.",
            })

    # R-02: Critical Stock Alert
    if inventory is not None and len(inventory) > 0:
        crit_inv = inventory[inventory["current_stock"] <= inventory["reorder_point"]].sort_values("stock_coverage_days")
        for _, r in crit_inv.iterrows():
            rows.append({
                "kode_aturan": "R-02",
                "peringatan": "Critical Stock Alert",
                "tingkat": "Tinggi" if r["stock_coverage_days"] <= th["critical_stock_high_days"] else "Sedang",
                "objek": f"{_nama_cabang(r['branch_id'])} - {r['ingredient_name']}",
                "temuan": f"Stok {r['current_stock']} {r['unit']} <= ROP {r['reorder_point']} {r['unit']} (sisa {r['stock_coverage_days']} hari)",
                "tindakan_disarankan": "Terbitkan Purchase Order (PO) darurat hari ini ke tim Pengadaan.",
            })

    # R-03: Delayed Order Alert
    if completed_orders is not None and len(completed_orders) > 0:
        br_delay = completed_orders.groupby("branch_id", as_index=False).agg(
            total_orders=("order_id", "count"),
            delayed_pct=("is_delayed", lambda s: s.mean() * 100),
            avg_prep=("prep_time_min", "mean"),
        )
        high_delay = br_delay[br_delay["delayed_pct"] > th["delayed_branch_pct"]].sort_values("delayed_pct", ascending=False)
        for _, r in high_delay.iterrows():
            rows.append({
                "kode_aturan": "R-03",
                "peringatan": "Delayed Order Alert",
                "tingkat": "Tinggi" if r["delayed_pct"] >= th["delayed_branch_high_pct"] else "Sedang",
                "objek": f"Cabang: {_nama_cabang(r['branch_id'])}",
                "temuan": f"Pesanan terlambat {r['delayed_pct']:.1f}% (> {th['delayed_branch_pct']:.0f}%); avg prep {r['avg_prep']:.1f} mnt ({int(r['total_orders'])} order)",
                "tindakan_disarankan": "Tambah 1 prep-cook paruh waktu di station Grill pada jam puncak (12-14 & 18-20 WIB) dan terapkan pre-marination.",
            })

    # R-04: High Food Waste Alert
    if inventory is not None and len(inventory) > 0:
        ing_waste = inventory.groupby("ingredient_name", as_index=False).agg(
            avg_waste_rate=("waste_rate_pct", "mean"),
            total_waste_cost=("waste_cost_30d", "sum"),
        )
        high_w = ing_waste[ing_waste["avg_waste_rate"] > th["high_waste_rate_pct"]].sort_values("total_waste_cost", ascending=False)
        for _, r in high_w.iterrows():
            rows.append({
                "kode_aturan": "R-04",
                "peringatan": "High Food Waste Alert",
                "tingkat": "Tinggi" if r["avg_waste_rate"] >= th["high_waste_rate_high_pct"] else "Sedang",
                "objek": f"Bahan: {r['ingredient_name']}",
                "temuan": f"Rata-rata waste {r['avg_waste_rate']:.2f}% (> {th['high_waste_rate_pct']:.0f}%); kerugian Rp {int(r['total_waste_cost']):,}/30 hari",
                "tindakan_disarankan": "Terapkan disiplin penyimpanan FIFO, evaluasi par-level pembelian bahan segar, dan audit suhu chiller.",
            })

    # R-05: Low Rating Alert
    if feedback is not None and len(feedback) > 0:
        br_rate = feedback.groupby("branch_id", as_index=False).agg(
            avg_rating=("rating", "mean"),
            n_reviews=("rating", "count"),
        )
        low_r = br_rate[br_rate["avg_rating"] < th["low_rating"]].sort_values("avg_rating")
        for _, r in low_r.iterrows():
            rows.append({
                "kode_aturan": "R-05",
                "peringatan": "Low Rating Alert",
                "tingkat": "Tinggi" if r["avg_rating"] < th["low_rating_high_severity"] else "Sedang",
                "objek": f"Cabang: {_nama_cabang(r['branch_id'])}",
                "temuan": f"Rata-rata rating {r['avg_rating']:.2f}/5.0 (< {th['low_rating']:.1f}) dari {int(r['n_reviews'])} ulasan",
                "tindakan_disarankan": "Percepat SLA station Grill, gunakan kemasan thermal untuk delivery, dan beri voucher kompensasi untuk keterlambatan > 25 mnt.",
            })

    return pd.DataFrame(rows, columns=kolom)


def validasi_kpi_csv(kpis_full, clean_dir="data/clean", jam_operasional=12, jumlah_hari=30):
    """Memvalidasi konsistensi KPI dashboard terhadap hitungan independen langsung dari CSV bersih (Bab 7.2)."""
    df_ord = pd.read_csv(os.path.join(clean_dir, "orders.csv"))
    df_oi = pd.read_csv(os.path.join(clean_dir, "order_items.csv"))
    df_br = pd.read_csv(os.path.join(clean_dir, "branches.csv"))

    sum_sub = df_oi.groupby("order_id")["subtotal"].sum().rename("sum_subtotal")
    cek_total = df_ord[["order_id", "total_amount"]].merge(sum_sub, on="order_id", how="left")
    mismatch = int((cek_total["total_amount"] != cek_total["sum_subtotal"]).sum())

    ord_comp = df_ord[df_ord["status"] == "Completed"]
    oi_comp = df_oi[df_oi["order_id"].isin(ord_comp["order_id"])]

    rev_comp = float(ord_comp["total_amount"].sum())
    profit_comp = float(((oi_comp["unit_price"] - oi_comp["unit_cost"]) * oi_comp["quantity"]).sum())
    orders_comp = int((df_ord["status"] == "Completed").sum())
    avg_prep_comp = round(float(ord_comp["prep_time_min"].sum() / orders_comp), 2)
    delayed_comp = round(float((ord_comp["prep_time_min"] > 15.0).sum() / orders_comp * 100), 2)
    margin_comp = round(float(profit_comp / rev_comp * 100), 2)
    dine_min = float(ord_comp.loc[ord_comp["order_type"] == "Dine-In", "dine_duration_min"].sum())
    kap_min = int(df_br["total_tables"].sum()) * (jam_operasional * 60) * jumlah_hari
    occ_comp = round(float(dine_min / kap_min * 100), 2)

    pasangan = [
        ("Total Revenue", kpis_full["total_revenue"], rev_comp),
        ("Total Profit", kpis_full["total_profit"], profit_comp),
        ("Total Orders", kpis_full["total_orders"], orders_comp),
        ("Avg Prep Time", kpis_full["avg_prep_time"], avg_prep_comp),
        ("Delayed Orders %", kpis_full["delayed_rate"], delayed_comp),
        ("Profit Margin", kpis_full["profit_margin"], margin_comp),
        ("Occupancy Rate", kpis_full["occupancy_rate"], occ_comp),
    ]
    rows = []
    for nama, vp, vc in pasangan:
        sel = round(abs(float(vp) - float(vc)), 4)
        rows.append({
            "KPI": nama,
            "Nilai Dashboard": vp,
            "Nilai Pembanding (CSV)": vc,
            "Selisih": sel,
            "Status": "Sesuai" if sel < 1e-6 else "Tidak Sesuai",
        })
    return pd.DataFrame(rows), mismatch
