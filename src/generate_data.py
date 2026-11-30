"""Generator Dataset Sintetis LokaRasa Kitchen (7 Tabel Berelasi).

Menghasilkan data mentah di data/raw/ selama 30 hari (1-30 Oktober 2026)
dengan >2.000 transaksi dan 5 masalah kualitas data realistis yang sengaja
disisipkan tanpa merusak konsistensi relasi antar kolom (Bab 4.1-4.4).
"""

import os
import numpy as np
import pandas as pd


def generate_raw_dataset(output_dir="data/raw", seed=42):
    os.makedirs(output_dir, exist_ok=True)
    rng = np.random.default_rng(seed)

    # 1. Tabel branches (4 cabang di Sumatera Barat dengan koordinat riil)
    branches = pd.DataFrame([
        {"branch_id": "BR-01", "branch_name": "LokaRasa Khatib Sulaiman", "city": "Padang", "latitude": -0.9142, "longitude": 100.3607, "total_tables": 14, "manager_name": "Budi Santoso"},
        {"branch_id": "BR-02", "branch_name": "LokaRasa Pondok", "city": "Padang", "latitude": -0.9598, "longitude": 100.3592, "total_tables": 11, "manager_name": "Rina Marlina"},
        {"branch_id": "BR-03", "branch_name": "LokaRasa Jam Gadang", "city": "Bukittinggi", "latitude": -0.3051, "longitude": 100.3695, "total_tables": 12, "manager_name": "Dedi Kurniawan"},
        {"branch_id": "BR-04", "branch_name": "LokaRasa Sudirman", "city": "Payakumbuh", "latitude": -0.2274, "longitude": 100.6327, "total_tables": 10, "manager_name": "Sari Wahyuni"},
    ])

    # 2. Tabel menu_cost (16 menu lintas 4 kategori & 4 station)
    menu_rows = [
        ("MN-01", "Iga Bakar Sambal Ijo", "Main Course", "Grill", 62000, 49500, 15),      # Margin 20.16% (LOW)
        ("MN-02", "Beef Rendang Bowl", "Main Course", "Wok", 48000, 37500, 12),          # Margin 21.88% (LOW)
        ("MN-03", "Ayam Bakar Madu Rempah", "Main Course", "Grill", 42000, 22000, 15),   # Margin 47.62%
        ("MN-04", "Nasi Goreng Dendeng Balado", "Main Course", "Wok", 39000, 18500, 10), # Margin 52.56%
        ("MN-05", "Sate Maranggi Loka", "Main Course", "Grill", 54000, 41500, 15),       # Margin 23.15% (LOW)
        ("MN-06", "Soto Padang Spesial", "Main Course", "Wok", 38000, 17000, 10),        # Margin 55.26%
        ("MN-07", "Ikan Nila Bakar Rica", "Main Course", "Grill", 46000, 27000, 15),     # Margin 41.30%
        ("MN-08", "Tahu Cabe Garam", "Appetizer", "Fryer", 24000, 8500, 8),              # Margin 64.58%
        ("MN-09", "Perkedel Jagung Renyah", "Appetizer", "Fryer", 22000, 7500, 8),       # Margin 65.91%
        ("MN-10", "Singkong Thailand Keju", "Appetizer", "Fryer", 25000, 9500, 9),       # Margin 62.00%
        ("MN-11", "Es Kopi Susu Aren", "Beverage", "Bar", 26000, 8200, 5),               # Margin 68.46%
        ("MN-12", "Teh Talua Modern", "Beverage", "Bar", 24000, 7800, 6),                # Margin 67.50%
        ("MN-13", "Es Jeruk Kasturi Mint", "Beverage", "Bar", 20000, 5500, 5),           # Margin 72.50%
        ("MN-14", "Matcha Latte Nusantara", "Beverage", "Bar", 29000, 11000, 5),         # Margin 62.07%
        ("MN-15", "Es Campur Durian Loka", "Dessert", "Bar", 32000, 19500, 6),           # Margin 39.06%
        ("MN-16", "Pisang Goreng Gula Aren", "Dessert", "Fryer", 24000, 8000, 8),        # Margin 66.67%
    ]
    menu_cost = pd.DataFrame(
        menu_rows,
        columns=["menu_id", "menu_name", "category", "station", "selling_price", "food_cost", "target_prep_min"]
    )

    # 3. Tabel tables (47 meja di 4 cabang)
    table_records = []
    t_idx = 1
    for _, br in branches.iterrows():
        for num in range(1, br["total_tables"] + 1):
            cap = int(rng.choice([2, 4, 4, 6], p=[0.25, 0.45, 0.15, 0.15]))
            zone = "Indoor AC" if num <= br["total_tables"] * 0.65 else "Semi-Outdoor"
            table_records.append({
                "table_id": f"TB-{t_idx:03d}",
                "branch_id": br["branch_id"],
                "table_number": f"M-{num:02d}",
                "capacity": cap,
                "zone": zone,
            })
            t_idx += 1
    tables = pd.DataFrame(table_records)

    # 4 & 5. Tabel orders & order_items (30 hari: 1-30 Okt 2026)
    dates = pd.date_range("2026-10-01", "2026-10-30", freq="D")
    branch_weights = {"BR-01": 0.36, "BR-02": 0.24, "BR-03": 0.27, "BR-04": 0.13}
    branch_ids = list(branch_weights.keys())
    branch_probs = list(branch_weights.values())

    menu_probs = np.array([
        0.105, 0.095, 0.085, 0.080, 0.070, 0.065, 0.055,
        0.055, 0.045, 0.035,
        0.095, 0.055, 0.055, 0.040,
        0.035, 0.030
    ])
    menu_probs = menu_probs / menu_probs.sum()

    hours = np.arange(10, 22)
    hour_probs = np.array([0.03, 0.07, 0.15, 0.13, 0.06, 0.05, 0.05, 0.07, 0.13, 0.14, 0.08, 0.04])
    hour_probs = hour_probs / hour_probs.sum()

    orders_list = []
    items_list = []
    order_seq = 1
    item_seq = 1

    branch_coord_map = branches.set_index("branch_id")[["latitude", "longitude"]].to_dict("index")
    tables_by_branch = {
        b: tables[tables["branch_id"] == b]["table_id"].tolist() for b in branch_ids
    }
    menu_lookup = menu_cost.set_index("menu_id").to_dict("index")

    for dt in dates:
        is_weekend = dt.dayofweek >= 5
        daily_orders = int(rng.integers(82, 102)) if is_weekend else int(rng.integers(58, 74))

        for _ in range(daily_orders):
            order_id = f"ORD-{order_seq:05d}"
            order_seq += 1

            b_id = str(rng.choice(branch_ids, p=branch_probs))
            hr = int(rng.choice(hours, p=hour_probs))
            mn = int(rng.integers(0, 60))
            order_dt = dt + pd.Timedelta(hours=hr, minutes=mn)

            order_type = str(rng.choice(["Dine-In", "Takeaway", "Delivery"], p=[0.60, 0.20, 0.20]))
            table_id = str(rng.choice(tables_by_branch[b_id])) if order_type == "Dine-In" else np.nan
            payment = str(rng.choice(["QRIS", "Cash", "Debit/Credit", "E-Wallet"], p=[0.46, 0.24, 0.16, 0.14]))

            n_items = int(rng.choice([1, 2, 3, 4], p=[0.24, 0.44, 0.23, 0.09]))
            chosen_menus = rng.choice(menu_cost["menu_id"].values, size=n_items, replace=False, p=menu_probs)

            total_amount = 0
            stations_in_order = []

            for m_id in chosen_menus:
                m_info = menu_lookup[m_id]
                qty = int(rng.choice([1, 2, 3], p=[0.70, 0.24, 0.06]))
                subtotal = qty * m_info["selling_price"]
                item_profit = qty * (m_info["selling_price"] - m_info["food_cost"])
                total_amount += subtotal
                stations_in_order.append(m_info["station"])

                items_list.append({
                    "order_item_id": f"OI-{item_seq:06d}",
                    "order_id": order_id,
                    "menu_id": m_id,
                    "quantity": qty,
                    "unit_price": m_info["selling_price"],
                    "unit_cost": m_info["food_cost"],
                    "subtotal": subtotal,
                    "item_profit": item_profit,
                })
                item_seq += 1

            is_peak = hr in [12, 13, 18, 19, 20]
            has_grill = "Grill" in stations_in_order
            has_wok = "Wok" in stations_in_order

            if has_grill:
                base_prep = rng.normal(12.2, 2.5)
                if is_peak:
                    base_prep += rng.uniform(2.2, 5.0)
                if b_id in ["BR-01", "BR-03"]:
                    base_prep += rng.uniform(0.6, 1.8)
            elif has_wok:
                base_prep = rng.normal(9.8, 2.0)
                if is_peak:
                    base_prep += rng.uniform(1.2, 3.0)
            elif "Fryer" in stations_in_order:
                base_prep = rng.normal(7.5, 1.5)
                if is_peak:
                    base_prep += rng.uniform(0.6, 1.6)
            else:
                base_prep = rng.normal(4.8, 1.1)
                if is_peak:
                    base_prep += rng.uniform(0.4, 1.2)

            prep_time = round(max(3.0, float(base_prep)), 1)
            status = str(rng.choice(["Completed", "Cancelled"], p=[0.97, 0.03]))

            b_lat = branch_coord_map[b_id]["latitude"]
            b_lon = branch_coord_map[b_id]["longitude"]
            cust_lat = round(b_lat + float(rng.normal(0, 0.018)), 5)
            cust_lon = round(b_lon + float(rng.normal(0, 0.018)), 5)

            dine_duration = int(rng.integers(50, 95)) if order_type == "Dine-In" else 0

            orders_list.append({
                "order_id": order_id,
                "order_datetime": order_dt.strftime("%Y-%m-%d %H:%M:%S"),
                "branch_id": b_id,
                "table_id": table_id,
                "order_type": order_type,
                "status": status,
                "prep_time_min": prep_time,
                "dine_duration_min": dine_duration,
                "total_amount": total_amount,
                "payment_method": payment,
                "customer_lat": cust_lat,
                "customer_lon": cust_lon,
            })

    orders = pd.DataFrame(orders_list)
    order_items = pd.DataFrame(items_list)

    # 6. Tabel inventory (agregat 30 hari per cabang & bahan)
    ingredients_spec = [
        ("Daging Sapi Iga & Sirloin", "Protein", "kg", 145000, 4.8, 10.0),
        ("Daging Ayam Segar", "Protein", "kg", 42000, 8.5, 15.0),
        ("Ikan Nila Segar", "Protein", "kg", 38000, 4.5, 9.0),
        ("Beras Solok Premium", "Karbohidrat", "kg", 17000, 14.0, 30.0),
        ("Cabai Hijau & Merah", "Sayur & Bumbu", "kg", 52000, 3.0, 6.0),
        ("Santan Kelapa Segar", "Bahan Segar", "liter", 24000, 6.0, 11.0),
        ("Daun Kemangi & Lalapan", "Bahan Segar", "kg", 28000, 2.2, 4.5),
        ("Biji Kopi Arabika Solok", "Minuman", "kg", 195000, 1.2, 3.0),
        ("Susu UHT Full Cream", "Minuman", "liter", 21000, 6.5, 13.0),
        ("Minyak Goreng Premium", "Dry Goods", "liter", 19500, 7.5, 16.0),
    ]
    inv_records = []
    inv_seq = 1
    for b_id in branch_ids:
        scale = branch_weights[b_id] / 0.25
        for ing_name, cat, unit, u_cost, base_usage, base_rop in ingredients_spec:
            daily_use = round(base_usage * scale * rng.uniform(0.92, 1.12), 1)
            rop = round(base_rop * scale, 1)

            if (b_id == "BR-01" and ing_name in ["Daging Sapi Iga & Sirloin", "Santan Kelapa Segar", "Cabai Hijau & Merah"]) or \
               (b_id == "BR-03" and ing_name in ["Ikan Nila Segar", "Daun Kemangi & Lalapan"]) or \
               (b_id == "BR-02" and ing_name in ["Daging Sapi Iga & Sirloin"]):
                cur_stock = round(rop * rng.uniform(0.45, 0.85), 1)
            else:
                cur_stock = round(rop * rng.uniform(1.25, 2.35), 1)

            if cat in ["Bahan Segar", "Sayur & Bumbu"]:
                waste_ratio = rng.uniform(0.085, 0.135)
            elif ing_name in ["Ikan Nila Segar", "Daging Sapi Iga & Sirloin"]:
                waste_ratio = rng.uniform(0.055, 0.095)
            else:
                waste_ratio = rng.uniform(0.015, 0.040)

            waste_qty = round(daily_use * 30 * waste_ratio, 1)
            waste_cost = int(round(waste_qty * u_cost))

            inv_records.append({
                "item_id": f"INV-{inv_seq:03d}",
                "branch_id": b_id,
                "ingredient_name": ing_name,
                "category": cat,
                "current_stock": cur_stock,
                "reorder_point": rop,
                "unit": unit,
                "unit_cost": u_cost,
                "daily_usage": daily_use,
                "waste_qty_30d": waste_qty,
                "waste_cost_30d": waste_cost,
            })
            inv_seq += 1
    inventory = pd.DataFrame(inv_records)

    # 7. Tabel feedback (17 kalimat template untuk ~30% pesanan selesai)
    pos_reviews = [
        "Rasa iga bakar mantap banget bumbu meresap pelayanan ramah tempat nyaman",
        "Nasi goreng dendeng enak porsi pas suasana bersih cocok buat keluarga",
        "Es kopi susu aren juara cepat disajikan harga sesuai kualitas mantap",
        "Soto padang gurih hangat pelayanan cepat tempat strategis nyaman",
        "Ayam bakar madu lembut bumbu autentik nusantara staff sangat ramah",
        "Tempat estetik bersih wifi kencang minuman segar cocok untuk nongkrong",
        "Teh talua modern unik enak banget bakal balik lagi bareng teman",
        "Menu lengkap rasa konsisten enak pelayanan kasir cepat dan informatif",
    ]
    neg_delay_reviews = [
        "Pesanan lama banget keluar padahal lapar iga bakar telat datang sudah agak dingin",
        "Waktu tunggu terlalu lama pas jam makan siang antri panjang station grill lambat",
        "Makanan enak tapi penyajian lama banget hampir setengah jam menunggu pesanan",
        "Delivery telat datang makanan sudah dingin sambal kurang hangat tolong dipercepat",
        "Antri meja penuh saat weekend pelayanan dapur lambat pesanan datang tidak bersamaan",
        "Tunggu lama sekali di jam sibuk malam staff kewalahan pesanan iga bakar telat",
    ]
    neu_reviews = [
        "Rasa cukup enak standar porsi lumayan waktu tunggu agak lama saat ramai",
        "Tempat oke nyaman harga sedikit mahal untuk porsi daging tapi rasa lumayan",
        "Minuman cepat datang makanan utama agak lama tapi secara umum masih oke",
    ]

    completed_orders = orders[orders["status"] == "Completed"].copy()
    sample_fb = completed_orders.sample(frac=0.30, random_state=seed)
    fb_records = []
    fb_seq = 1
    for _, row in sample_fb.iterrows():
        is_delayed = row["prep_time_min"] > 15.0
        if is_delayed and rng.random() < 0.70:
            rating = int(rng.choice([1, 2, 3], p=[0.18, 0.42, 0.40]))
            sentiment = "Negatif"
            text = str(rng.choice(neg_delay_reviews))
        elif rng.random() < 0.14:
            rating = 3
            sentiment = "Netral"
            text = str(rng.choice(neu_reviews))
        else:
            rating = int(rng.choice([4, 5], p=[0.35, 0.65]))
            sentiment = "Positif"
            text = str(rng.choice(pos_reviews))

        fb_records.append({
            "feedback_id": f"FB-{fb_seq:04d}",
            "order_id": row["order_id"],
            "branch_id": row["branch_id"],
            "rating": rating,
            "sentiment": sentiment,
            "review_text": text,
            "review_date": row["order_datetime"][:10],
        })
        fb_seq += 1
    feedback = pd.DataFrame(fb_records)

    # =====================================================================
    # SENGAJA SISIPKAN 5 MASALAH KUALITAS DATA DI DATA MENTAH (BAB 4.4)
    # =====================================================================
    orders_raw = orders.copy()
    feedback_raw = feedback.copy()
    menu_raw = menu_cost.copy()

    # A. Nilai kosong
    orders_raw.loc[rng.choice(orders_raw.index, size=24, replace=False), "prep_time_min"] = np.nan
    orders_raw.loc[rng.choice(orders_raw.index, size=18, replace=False), "payment_method"] = np.nan
    feedback_raw.loc[rng.choice(feedback_raw.index, size=15, replace=False), "review_text"] = np.nan

    # B. Outlier tidak wajar
    outlier_idx = rng.choice(orders_raw.dropna(subset=["prep_time_min"]).index, size=10, replace=False)
    orders_raw.loc[outlier_idx[:5], "prep_time_min"] = -5.0
    orders_raw.loc[outlier_idx[5:], "prep_time_min"] = 185.0

    # C. Format tidak konsisten (ubah penulisan saja secara deterministik, tipe asli terjaga)
    messy_ot_idx = rng.choice(orders_raw.index, size=45, replace=False)
    varian_penulisan = {
        "Dine-In": ["dine in", "DINE-IN"],
        "Takeaway": ["TAKEAWAY ", "take away"],
        "Delivery": ["delivery", "Delivery "],
    }
    for pos, idx in enumerate(messy_ot_idx):
        nilai_asli = orders_raw.at[idx, "order_type"]
        orders_raw.at[idx, "order_type"] = varian_penulisan[nilai_asli][pos % 2]

    # D. Tipe data salah pada menu_cost
    menu_raw["selling_price"] = menu_raw["selling_price"].astype(str)
    menu_raw.loc[0, "selling_price"] = "Rp 62.000"
    menu_raw.loc[3, "selling_price"] = "Rp 39.000"

    # E. Data duplikat
    dup_rows = orders_raw.sample(n=18, random_state=seed)
    orders_raw = pd.concat([orders_raw, dup_rows], ignore_index=True)

    branches.to_csv(os.path.join(output_dir, "branches.csv"), index=False)
    menu_raw.to_csv(os.path.join(output_dir, "menu_cost.csv"), index=False)
    tables.to_csv(os.path.join(output_dir, "tables.csv"), index=False)
    orders_raw.to_csv(os.path.join(output_dir, "orders.csv"), index=False)
    order_items.to_csv(os.path.join(output_dir, "order_items.csv"), index=False)
    inventory.to_csv(os.path.join(output_dir, "inventory.csv"), index=False)
    feedback_raw.to_csv(os.path.join(output_dir, "feedback.csv"), index=False)

    return {
        "branches": len(branches),
        "menu_cost": len(menu_raw),
        "tables": len(tables),
        "orders": len(orders_raw),
        "order_items": len(order_items),
        "inventory": len(inventory),
        "feedback": len(feedback_raw),
    }


if __name__ == "__main__":
    print("Dataset mentah berhasil dibuat:", generate_raw_dataset())
