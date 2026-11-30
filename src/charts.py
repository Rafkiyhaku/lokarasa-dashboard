"""Modul Visualisasi Premium LokaRasa Kitchen (V-01 s.d. V-10) — v5 Polish.

Setiap fungsi grafik mengembalikan (fig, dynamic_caption) dengan tag HTML
<b>...</b> dan <i>...</i> (tanpa markdown ** mentah) agar selalu ter-render
bersih di dalam container caption dashboard.
"""

import math
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import plotly.express as px
import plotly.graph_objects as go
from wordcloud import WordCloud

from src.theme import BRAND, CHART_PALETTE, apply_plotly_theme
from src.metrics import THRESHOLDS


def _short_branch(name):
    """Ringkas prefiks berulang 'LokaRasa ' untuk sumbu/legend agar tidak terpotong."""
    return str(name).replace("LokaRasa ", "").strip()


def _empty_plotly_fig(title, message="Tidak ada data untuk kombinasi filter ini.", height=360):
    fig = go.Figure()
    fig.add_annotation(
        text=message,
        xref="paper",
        yref="paper",
        x=0.5,
        y=0.5,
        showarrow=False,
        font=dict(size=13.5, color=BRAND["text_muted"]),
    )
    return apply_plotly_theme(fig, title, height=height, show_legend=False)


def chart_v01_revenue_trend(filtered):
    """V-01 (Kuantitatif - Line Chart): Tren Pendapatan Harian per Cabang."""
    orders = filtered["orders"][filtered["orders"]["status"] == "Completed"]
    items = (
        filtered["order_items"]
        .merge(orders[["order_id", "order_date", "branch_id"]], on="order_id", how="inner")
        .merge(filtered["branches"][["branch_id", "branch_name"]], on="branch_id", how="left")
    )
    if len(items) == 0:
        return _empty_plotly_fig("V-01 | Tren Pendapatan Harian per Cabang"), "Tidak ada data penjualan pada filter aktif."

    daily = items.groupby(["order_date", "branch_name"], as_index=False)["subtotal"].sum()
    daily["revenue_jt"] = (daily["subtotal"] / 1e6).round(2)
    daily["branch_short"] = daily["branch_name"].apply(_short_branch)

    br_tot = items.groupby("branch_name")["subtotal"].sum().sort_values(ascending=False)
    top_br = br_tot.index[0]
    top_val = br_tot.iloc[0] / 1e6
    day_tot = items.groupby("order_date")["subtotal"].sum()
    peak_day = day_tot.idxmax()
    peak_val = day_tot.max() / 1e6

    order_short = [_short_branch(b) for b in br_tot.index.tolist()]

    fig = px.line(
        daily,
        x="order_date",
        y="revenue_jt",
        color="branch_short",
        category_orders={"branch_short": order_short},
        markers=True,
        color_discrete_sequence=CHART_PALETTE,
        custom_data=["branch_name"],
        labels={"order_date": "Tanggal", "revenue_jt": "Pendapatan (Juta Rp)", "branch_short": ""},
    )
    fig.update_traces(
        line=dict(width=2.5, shape="spline", smoothing=0.35),
        marker=dict(size=5.5, line=dict(width=1.2, color="#FFFFFF")),
        hovertemplate="<b>%{customdata[0]}</b><br>Tanggal: %{x}<br>Omzet: Rp %{y:.2f} Jt<extra></extra>",
    )
    fig.update_layout(hovermode="x unified")
    fig = apply_plotly_theme(
        fig,
        "V-01 | Tren Pendapatan Harian per Cabang",
        subtitle="Pergerakan omzet harian (Juta Rp) berdasarkan transaksi selesai",
        height=440,
        legend_y=-0.27,
        bottom_margin=102,
    )
    caption = (
        f"Pada filter aktif, kontributor omzet tertinggi adalah <b>{top_br}</b> (Rp {top_val:,.2f} Jt). "
        f"Puncak total pendapatan harian (seluruh cabang aktif) tercatat pada <b>{peak_day}</b> sebesar <b>Rp {peak_val:,.2f} Jt</b>."
    )
    return fig, caption


def chart_v02_category_channel(filtered):
    """V-02 (Kuantitatif - Grouped Bar Chart): Penjualan per Kategori Menu & Jenis Layanan."""
    orders = filtered["orders"][filtered["orders"]["status"] == "Completed"]
    merged = filtered["order_items"].merge(
        orders[["order_id", "order_type"]], on="order_id", how="inner"
    )
    if len(merged) == 0:
        return _empty_plotly_fig("V-02 | Penjualan per Kategori & Jenis Layanan"), "Tidak ada data penjualan pada filter aktif."

    agg = merged.groupby(["category", "order_type"], as_index=False)["subtotal"].sum()
    agg["revenue_jt"] = (agg["subtotal"] / 1e6).round(2)

    top_cat = merged.groupby("category")["subtotal"].sum().sort_values(ascending=False)
    top_ch = merged.groupby("order_type")["subtotal"].sum().sort_values(ascending=False)
    total_rev = max(1.0, float(merged["subtotal"].sum()))
    max_y = float(agg["revenue_jt"].max())

    fig = px.bar(
        agg,
        x="category",
        y="revenue_jt",
        color="order_type",
        barmode="group",
        text="revenue_jt",
        category_orders={"category": top_cat.index.tolist(), "order_type": ["Dine-In", "Delivery", "Takeaway"]},
        color_discrete_sequence=[BRAND["primary"], BRAND["secondary"], BRAND["accent"]],
        labels={"category": "Kategori Menu", "revenue_jt": "Pendapatan (Juta Rp)", "order_type": ""},
    )
    fig.update_traces(
        texttemplate="Rp %{text:.1f}jt",
        textposition="outside",
        cliponaxis=False,
        textfont=dict(size=10.5, color=BRAND["text"]),
        marker=dict(line=dict(width=0.6, color="#FFFFFF")),
        hovertemplate="<b>%{x} — %{fullData.name}</b><br>Omzet: Rp %{y:.2f} Jt<extra></extra>",
    )
    fig.update_layout(bargap=0.22, bargroupgap=0.10)
    fig.update_yaxes(range=[0, max_y * 1.18])
    fig = apply_plotly_theme(
        fig,
        "V-02 | Penjualan per Kategori & Jenis Layanan",
        subtitle="Diurutkan dari kategori terbesar; perbandingan antar saluran layanan",
        height=435,
        legend_y=-0.24,
        bottom_margin=92,
    )
    caption = (
        f"Pada filter aktif, kategori terbesar adalah <b>{top_cat.index[0]}</b> "
        f"(Rp {top_cat.iloc[0]/1e6:,.2f} Jt | {top_cat.iloc[0]/total_rev*100:.1f}%), "
        f"dan saluran dominan adalah <b>{top_ch.index[0]}</b> ({top_ch.iloc[0]/total_rev*100:.1f}%)."
    )
    return fig, caption


def chart_v03_peak_heatmap(filtered):
    """V-03 (Kuantitatif - Heatmap): Kepadatan Pesanan Berdasarkan Hari dan Jam Operasional."""
    orders = filtered["orders"][filtered["orders"]["status"] == "Completed"].copy()
    if len(orders) == 0:
        return _empty_plotly_fig("V-03 | Heatmap Jam Puncak Pesanan"), "Tidak ada data pesanan pada filter aktif."

    day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    day_id = {
        "Monday": "Senin",
        "Tuesday": "Selasa",
        "Wednesday": "Rabu",
        "Thursday": "Kamis",
        "Friday": "Jumat",
        "Saturday": "Sabtu",
        "Sunday": "Minggu",
    }
    piv = orders.pivot_table(index="day_of_week", columns="order_hour", values="order_id", aggfunc="count", fill_value=0)
    piv = piv.reindex([d for d in day_order if d in piv.index])
    piv.index = [day_id.get(d, d) for d in piv.index]

    max_val = int(piv.values.max())
    stacked = piv.stack()
    peak_day_id, peak_hr = stacked.idxmax()
    top_hr = int(orders["order_hour"].value_counts().idxmax())

    fig = px.imshow(
        piv,
        text_auto=True,
        aspect="auto",
        color_continuous_scale=[[0.0, "#F8FAFC"], [0.42, "#F2C399"], [0.76, BRAND["secondary"]], [1.0, BRAND["primary"]]],
        labels=dict(x="Jam Operasional (WIB)", y="Hari", color="Order"),
    )
    fig.update_xaxes(dtick=1, side="bottom")
    fig.update_traces(
        textfont=dict(size=10.5),
        hovertemplate="Hari: <b>%{y}</b><br>Jam: <b>%{x}:00 WIB</b><br>Jumlah Pesanan: <b>%{z}</b><extra></extra>",
    )
    fig.update_coloraxes(colorbar=dict(thickness=14, len=0.88, outlinewidth=0))
    fig = apply_plotly_theme(
        fig,
        "V-03 | Heatmap Kepadatan Pesanan (Hari vs Jam)",
        subtitle="Intensitas volume transaksi selesai untuk perencanaan shift staf",
        height=435,
        show_legend=False,
        bottom_margin=58,
    )
    caption = (
        f"Pada filter aktif, kepadatan tertinggi terjadi pada hari <b>{peak_day_id} pukul {int(peak_hr):02d}:00 WIB</b> "
        f"({max_val} pesanan), dengan jam tersibuk keseluruhan pada pukul <b>{top_hr:02d}:00 WIB</b>."
    )
    return fig, caption


def chart_v04_prep_histogram(filtered):
    """V-04 (Kuantitatif - Histogram): Distribusi Waktu Persiapan & Garis Batas SLA 15 Menit.

    Bin tepi diselaraskan presisi pada interval 1,0 menit mulai 2,0 s.d. 26,0
    sehingga pemisahan Tepat Waktu (<=15 mnt) dan Terlambat (>15 mnt) tepat
    bertemu di garis batas SLA 15 menit tanpa kebocoran batang lintas batas.
    """
    completed = filtered["orders"][filtered["orders"]["status"] == "Completed"].copy()
    if len(completed) == 0:
        return _empty_plotly_fig("V-04 | Distribusi Waktu Persiapan Pesanan"), "Tidak ada data pesanan selesai pada filter aktif."

    on_time = completed[~completed["is_delayed"]]["prep_time_min"]
    delayed = completed[completed["is_delayed"]]["prep_time_min"]
    n_delayed = int(len(delayed))
    pct_delayed = completed["is_delayed"].mean() * 100
    avg_p = float(completed["prep_time_min"].mean())

    x_max = max(25.5, float(completed["prep_time_min"].max()) + 1.5)

    fig = go.Figure()
    fig.add_trace(
        go.Histogram(
            x=on_time,
            name="Tepat Waktu (≤ 15 mnt)",
            xbins=dict(start=2.0, end=15.0, size=1.0),
            marker=dict(color=BRAND["primary"], line=dict(width=0.9, color="#FFFFFF")),
            opacity=0.90,
            hovertemplate="Durasi: %{x} mnt<br>Jumlah Pesanan: <b>%{y}</b><extra>Tepat Waktu</extra>",
        )
    )
    fig.add_trace(
        go.Histogram(
            x=delayed,
            name="Terlambat (> 15 mnt)",
            xbins=dict(start=15.0, end=math.ceil(x_max) + 1.0, size=1.0),
            marker=dict(color=BRAND["danger"], line=dict(width=0.9, color="#FFFFFF")),
            opacity=0.88,
            hovertemplate="Durasi: %{x} mnt<br>Jumlah Pesanan: <b>%{y}</b><extra>Terlambat</extra>",
        )
    )
    fig.update_layout(barmode="overlay")

    fig.add_vline(
        x=15.0,
        line_dash="dash",
        line_color=BRAND["warning"],
        line_width=2.4,
        annotation_text="Batas SLA (15 mnt)",
        annotation_position="top right",
        annotation_font=dict(color=BRAND["warning"], size=11, family="Inter, sans-serif"),
        annotation_bgcolor="rgba(255, 251, 235, 0.92)",
        annotation_bordercolor=BRAND["warning"],
        annotation_borderwidth=1,
        annotation_borderpad=3,
    )
    fig.update_xaxes(title_text="Waktu Persiapan (Menit)", range=[2.0, x_max], dtick=5)
    fig.update_yaxes(title_text="Jumlah Pesanan")

    fig = apply_plotly_theme(
        fig,
        "V-04 | Distribusi Waktu Persiapan Pesanan",
        subtitle="Sebaran durasi masak seluruh pesanan selesai terhadap ambang SLA 15 menit",
        height=435,
        legend_y=-0.24,
        bottom_margin=94,
        right_margin=32,
    )
    caption = (
        f"Pada filter aktif, <b>{n_delayed:,} dari {len(completed):,} pesanan ({pct_delayed:.2f}%)</b> "
        f"melewati batas SLA 15 menit dengan rata-rata waktu persiapan <b>{avg_p:.2f} menit</b>."
    )
    return fig, caption


def chart_v05_station_boxplot(filtered):
    """V-05 (Kuantitatif - Box Plot): Waktu Persiapan per Station (Khusus Pesanan Satu-Station)."""
    completed = filtered["orders"][filtered["orders"]["status"] == "Completed"]
    items_all = filtered.get("order_items_all_cat", filtered["order_items"])
    comp_items = items_all[items_all["order_id"].isin(completed["order_id"])]

    if len(comp_items) == 0:
        return _empty_plotly_fig("V-05 | Durasi Masak per Station (Satu-Station)"), "Tidak ada data station pada filter aktif.", 0, 0

    st_per_order = comp_items.groupby("order_id")["station"].nunique()
    single_ids = st_per_order[st_per_order == 1].index
    n_multi = int((st_per_order > 1).sum())

    single_st = (
        comp_items[comp_items["order_id"].isin(single_ids)][["order_id", "station"]]
        .drop_duplicates(subset=["order_id"])
        .merge(completed[["order_id", "prep_time_min"]], on="order_id", how="inner")
    )
    if len(single_st) == 0:
        return _empty_plotly_fig("V-05 | Durasi Masak per Station (Satu-Station)"), "Tidak ada pesanan satu-station pada filter aktif.", 0, n_multi

    med_st = single_st.groupby("station")["prep_time_min"].median().sort_values(ascending=False)
    order_st = med_st.index.tolist()
    counts = single_st["station"].value_counts().to_dict()
    label_map = {st: f"{st}<br>(n={counts.get(st, 0)})" for st in order_st}
    single_st["station_label"] = single_st["station"].map(label_map)
    ordered_labels = [label_map[st] for st in order_st]

    color_map = {
        label_map.get("Grill", ""): BRAND["danger"],
        label_map.get("Wok", ""): BRAND["secondary"],
        label_map.get("Fryer", ""): BRAND["primary"],
        label_map.get("Bar", ""): BRAND["accent"],
    }

    y_max = max(24.0, float(single_st["prep_time_min"].max()) + 2.2)

    fig = px.box(
        single_st,
        x="station_label",
        y="prep_time_min",
        color="station_label",
        category_orders={"station_label": ordered_labels},
        color_discrete_map=color_map,
        points="outliers",
        labels={"station_label": "Station Dapur (pesanan satu-station)", "prep_time_min": "Waktu Persiapan (Menit)"},
    )
    fig.add_hline(
        y=15.0,
        line_dash="dash",
        line_color=BRAND["warning"],
        line_width=2.2,
        annotation_text="Batas SLA 15 mnt",
        annotation_position="top right",
        annotation_font=dict(color=BRAND["warning"], size=11),
        annotation_bgcolor="rgba(255, 251, 235, 0.92)",
    )
    fig.update_yaxes(range=[0, y_max])
    fig = apply_plotly_theme(
        fig,
        "V-05 | Durasi Masak per Station (Satu-Station)",
        subtitle="Mengecualikan pesanan multi-station agar tidak bias silang antar-station",
        height=435,
        show_legend=False,
        bottom_margin=64,
    )
    total_st = max(1, len(single_st) + n_multi)
    slowest_st, slowest_med = med_st.index[0], med_st.iloc[0]
    fastest_st, fastest_med = med_st.index[-1], med_st.iloc[-1]
    caption = (
        f"Menampilkan <b>{len(single_st)} pesanan satu-station</b> ({len(single_st)/total_st*100:.1f}%; "
        f"{n_multi} pesanan multi-station dikecualikan). Station terlama: <b>{slowest_st}</b> (median <b>{slowest_med:.1f} mnt</b>) "
        f"vs tercepat: <b>{fastest_st}</b> (median <b>{fastest_med:.1f} mnt</b>)."
    )
    return fig, caption, len(single_st), n_multi


def create_v06_order_flowchart_figure():
    """V-06 (Kualitatif #1 - Flowchart): Alur Proses Pesanan & Titik Bottleneck."""
    fig, ax = plt.subplots(figsize=(12.2, 4.4), dpi=170)
    fig.patch.set_facecolor(BRAND["surface"])
    ax.set_facecolor(BRAND["surface"])
    ax.set_xlim(0, 12.2)
    ax.set_ylim(0, 4.55)
    ax.axis("off")

    steps = [
        (0.25, 2.25, "1", "Pesanan Masuk", "POS / QR Meja /\nOnline Delivery", BRAND["primary"], "#FFFFFF"),
        (2.60, 2.25, "2", "Validasi & KDS", "Antrean Tiket\nKitchen Display", BRAND["primary_mid"], "#FFFFFF"),
        (4.95, 2.25, "3", "Masak di Station", "Grill / Wok /\nFryer / Bar", BRAND["danger"], "#FFFFFF"),
        (7.30, 2.25, "4", "Quality Check", "Plating, Thermal\nPacking & Cek", BRAND["secondary"], "#FFFFFF"),
        (9.65, 2.25, "5", "Saji & Bayar", "Penyajian Meja &\nPembayaran QRIS", BRAND["success"], "#FFFFFF"),
    ]

    box_w, box_h = 2.08, 1.24
    for x, y, num, title, desc, bg, fg in steps:
        # Subtle drop shadow
        shadow = patches.FancyBboxPatch(
            (x + 0.04, y - 0.06),
            box_w,
            box_h,
            boxstyle="round,pad=0.06,rounding_size=0.18",
            facecolor="#CBD5E1",
            edgecolor="none",
            alpha=0.45,
        )
        ax.add_patch(shadow)

        box = patches.FancyBboxPatch(
            (x, y),
            box_w,
            box_h,
            boxstyle="round,pad=0.06,rounding_size=0.18",
            facecolor=bg,
            edgecolor=BRAND["primary_dark"],
            linewidth=1.1,
        )
        ax.add_patch(box)

        # Circular step number badge
        badge = patches.Circle((x + 0.24, y + box_h - 0.22), 0.16, facecolor="#FFFFFF", edgecolor="none", alpha=0.95)
        ax.add_patch(badge)
        ax.text(x + 0.24, y + box_h - 0.22, num, ha="center", va="center", color=bg, fontsize=8.5, fontweight="bold")

        ax.text(x + box_w / 2 + 0.06, y + 0.85, title, ha="center", va="center", color=fg, fontsize=9.2, fontweight="bold")
        ax.text(x + box_w / 2, y + 0.36, desc, ha="center", va="center", color="#F1F5F9", fontsize=7.9, linespacing=1.3)

    # Connecting arrows
    arrow_xs = [2.39, 4.74, 7.09, 9.44]
    for x_mid in arrow_xs:
        ax.annotate(
            "",
            xy=(x_mid + 0.17, 2.87),
            xytext=(x_mid - 0.04, 2.87),
            arrowprops=dict(arrowstyle="->,head_width=0.28,head_length=0.28", color=BRAND["text"], lw=2.0),
        )

    # Bottleneck callout card
    bottleneck = patches.FancyBboxPatch(
        (3.45, 0.22),
        5.10,
        1.26,
        boxstyle="round,pad=0.10,rounding_size=0.18",
        facecolor=BRAND["danger_bg"],
        edgecolor=BRAND["danger"],
        linewidth=1.7,
        linestyle="--",
    )
    ax.add_patch(bottleneck)
    ax.text(
        6.00,
        1.18,
        "TITIK BOTTLENECK UTAMA — STATION GRILL",
        ha="center",
        va="center",
        color=BRAND["danger"],
        fontsize=8.8,
        fontweight="bold",
    )
    ax.text(
        6.00,
        0.66,
        "Jam Puncak (12:00–14:00 & 18:00–20:00 WIB) • Durasi > 15 mnt\nMemicu 29,52% keterlambatan SLA & mayoritas ulasan negatif pelanggan",
        ha="center",
        va="center",
        color="#7F1D1D",
        fontsize=8.1,
        linespacing=1.45,
    )
    ax.annotate(
        "",
        xy=(5.99, 2.16),
        xytext=(5.99, 1.60),
        arrowprops=dict(arrowstyle="->,head_width=0.32,head_length=0.30", color=BRAND["danger"], lw=2.2),
    )

    ax.text(0.25, 4.18, "V-06 | Alur Proses Bisnis Pesanan LokaRasa Kitchen (Kualitatif)", fontsize=12.5, fontweight="bold", color=BRAND["text"])
    ax.text(0.25, 3.84, "Pemetaan tahapan end-to-end dari pesanan masuk hingga pembayaran beserta titik hambatan utama di dapur.", fontsize=9.0, color=BRAND["text_muted"])
    plt.subplots_adjust(left=0.01, right=0.99, top=0.96, bottom=0.03)
    return fig


def _wc_color_func(sentiment_filter):
    """Palette kontras tinggi (WCAG AA >= 4.5:1 di latar putih) untuk Word Cloud."""
    palettes = {
        "Negatif": ["#7F1D1D", "#991B1B", "#B91C1C", "#C2410C", "#9A3412", "#DC2626"],
        "Positif": ["#14532D", "#15803D", "#0F766E", "#163F4D", "#1E6B52", "#115E59"],
        "Netral": ["#163F4D", "#1F5668", "#B45309", "#92400E", "#334155", "#475569"],
        "Semua": ["#0E2A33", "#163F4D", "#B85C22", "#B45309", "#15803D", "#991B1B"],
    }
    colors = palettes.get(sentiment_filter, palettes["Semua"])

    def _color(word, font_size, position, orientation, random_state=None, **kwargs):
        if random_state is not None:
            return colors[random_state.randint(0, len(colors) - 1)]
        return colors[hash(word) % len(colors)]

    return _color


def create_v07_wordcloud_figure(filtered, sentiment_filter="Semua"):
    """V-07 (Kualitatif #2 - Word Cloud): Analisis Ulasan Pelanggan (High Contrast WCAG AA)."""
    fb = filtered["feedback"].copy()
    if sentiment_filter != "Semua":
        fb = fb[fb["sentiment"] == sentiment_filter]

    stopwords_id = {
        "dan", "yang", "di", "ke", "dari", "untuk", "dengan", "pada", "ini", "itu",
        "saat", "sudah", "agak", "banget", "sekali", "buat", "tapi", "masih", "sangat",
        "hampir", "padahal", "tidak", "tolong", "umum", "secara", "bisa", "lagi", "bareng",
        "akan", "bakal", "karena", "cukup", "sedikit",
    }
    text = " ".join(fb["review_text"].dropna().astype(str).tolist())
    if not text.strip():
        text = "tidak ada ulasan pada filter ini"

    wc = WordCloud(
        width=960,
        height=440,
        background_color=BRAND["surface"],
        stopwords=stopwords_id,
        color_func=_wc_color_func(sentiment_filter),
        max_words=60,
        collocations=False,
        prefer_horizontal=0.85,
        margin=4,
        random_state=42,
    ).generate(text)

    fig, ax = plt.subplots(figsize=(9.6, 4.4), dpi=150)
    fig.patch.set_facecolor(BRAND["surface"])
    ax.imshow(wc, interpolation="bilinear")
    ax.axis("off")
    ax.set_title(
        f"V-07 | Word Cloud Ulasan Pelanggan (Sentimen: {sentiment_filter}, n={len(fb)})",
        fontsize=12.0,
        fontweight="bold",
        color=BRAND["text"],
        loc="left",
        pad=10,
    )
    plt.tight_layout()

    top_words = ", ".join(list(wc.words_.keys())[:5]) if len(fb) > 0 else "-"
    caption = (
        f"Menampilkan <b>{len(fb)} ulasan</b> (sentimen: <i>{sentiment_filter}</i>) dengan palet kontras tinggi (WCAG AA). "
        f"Kata paling dominan: <b>{top_words}</b>. <i>(Catatan: teks berasal dari 17 kalimat template sintetis.)</i>"
    )
    return fig, caption


def chart_v08_geographic_map(filtered, map_style="carto-positron"):
    """V-08 (Geografis #1 - Peta Interaktif): Lokasi Cabang & Omzet Spasial di Sumatera Barat.

    Center dan zoom dihitung otomatis dengan margin aman agar seluruh 4 titik
    cabang (termasuk 2 cabang di Padang) berada nyaman di dalam frame peta.
    """
    orders = filtered["orders"][filtered["orders"]["status"] == "Completed"]
    items = filtered["order_items"].merge(orders[["order_id", "branch_id"]], on="order_id", how="inner")
    if len(orders) == 0 or len(filtered["branches"]) == 0:
        return _empty_plotly_fig("V-08 | Peta Sebaran Cabang Sumatera Barat", height=520), "Tidak ada data cabang pada filter aktif."

    rev_br = items.groupby("branch_id", as_index=False).agg(
        total_revenue=("subtotal", "sum"),
        total_profit=("item_profit", "sum"),
    )
    ord_br = orders.groupby("branch_id", as_index=False).agg(
        total_orders=("order_id", "count"),
        delayed_pct=("is_delayed", lambda s: round(s.mean() * 100, 1)),
    )
    br_map = (
        filtered["branches"]
        .merge(rev_br, on="branch_id", how="left")
        .merge(ord_br, on="branch_id", how="left")
        .fillna(0)
    )
    br_map["revenue_jt"] = (br_map["total_revenue"] / 1e6).round(2)
    br_map["marker_size"] = br_map["revenue_jt"].clip(lower=12)

    lat_min, lat_max = float(br_map["latitude"].min()), float(br_map["latitude"].max())
    lon_min, lon_max = float(br_map["longitude"].min()), float(br_map["longitude"].max())
    lat_span = lat_max - lat_min
    lon_span = lon_max - lon_min
    # Geser center sedikit ke selatan saat multi-cabang agar bubble Padang jauh dari bar atribusi bawah
    center_lat = (lat_min + lat_max) / 2.0 - (0.045 if lat_span > 0.2 else 0.0)
    center_lon = (lon_min + lon_max) / 2.0

    lebar_px, tinggi_px = 960.0, 480.0
    if lat_span == 0.0 or lon_span == 0.0:
        zoom_lvl = 10.6
    else:
        z_lon = math.log2(lebar_px * 360.0 / (512.0 * lon_span * 1.95))
        z_lat = math.log2(tinggi_px * 360.0 / (512.0 * lat_span * 1.95))
        zoom_lvl = max(5.0, min(10.6, min(z_lon, z_lat)))

    common_kwargs = dict(
        data_frame=br_map,
        lat="latitude",
        lon="longitude",
        size="marker_size",
        color="revenue_jt",
        hover_name="branch_name",
        hover_data={
            "city": True,
            "revenue_jt": ":.2f",
            "total_orders": True,
            "delayed_pct": True,
            "marker_size": False,
            "latitude": False,
            "longitude": False,
        },
        color_continuous_scale=[[0.0, "#F2B880"], [0.5, BRAND["secondary"]], [1.0, BRAND["primary"]]],
        size_max=32,
        zoom=round(zoom_lvl, 2),
        center={"lat": center_lat, "lon": center_lon},
        labels={"revenue_jt": "Omzet (Juta Rp)", "city": "Kota", "total_orders": "Pesanan", "delayed_pct": "% Terlambat"},
    )
    if hasattr(px, "scatter_map"):
        fig = px.scatter_map(map_style=map_style, **common_kwargs)
    else:
        fig = px.scatter_mapbox(mapbox_style=map_style, **common_kwargs)

    fig.update_coloraxes(colorbar=dict(thickness=14, len=0.86, outlinewidth=0))
    fig.update_layout(
        title=dict(
            text=(
                f"<b>V-08 | Peta Sebaran Cabang & Performa Omzet Sumatera Barat</b>"
                f"<br><span style='font-size:11.5px;color:{BRAND['text_muted']};font-weight:400;'>"
                f"Ukuran & warna titik merepresentasikan omzet (Juta Rp); peta otomatis menyesuaikan cabang aktif</span>"
            ),
            font=dict(family="Plus Jakarta Sans, Inter, sans-serif", size=14.5, color=BRAND["text"]),
            x=0.0,
            y=0.965,
            yanchor="top",
        ),
        margin=dict(l=6, r=6, t=68, b=10),
        height=505,
        paper_bgcolor="rgba(0,0,0,0)",
    )
    best_br = br_map.sort_values("total_revenue", ascending=False).iloc[0]
    caption = (
        f"Menampilkan <b>{len(br_map)} cabang</b> aktif pada filter. "
        f"Cabang berkinerja omzet tertinggi: <b>{best_br['branch_name']} ({best_br['city']})</b> "
        f"dengan <b>Rp {best_br['revenue_jt']:,.2f} Jt</b> ({int(best_br['total_orders']):,} pesanan, {best_br['delayed_pct']:.1f}% terlambat)."
    )
    return fig, caption


def chart_v09_menu_engineering_scatter(filtered):
    """V-09 (Kuantitatif - Scatter Plot): Volume Penjualan vs Profit Margin Menu.

    Menggunakan pemetaan posisi label anti-tumpang-tindih per menu & anotasi
    garis referensi yang ditempatkan di area kosong sehingga 100% terbaca rapi.
    """
    completed_ids = filtered["orders"].loc[filtered["orders"]["status"] == "Completed", "order_id"]
    items = filtered["order_items"][filtered["order_items"]["order_id"].isin(completed_ids)]
    if len(items) == 0:
        return _empty_plotly_fig("V-09 | Menu Engineering Matrix"), "Tidak ada data menu pada filter aktif."

    agg = items.groupby(["menu_id", "menu_name", "category"], as_index=False).agg(
        total_qty=("quantity", "sum"),
        total_revenue=("subtotal", "sum"),
        total_profit=("item_profit", "sum"),
        margin_pct=("margin_pct", "first"),
    )
    th_m = THRESHOLDS["low_margin_pct"]
    agg["status_margin"] = np.where(
        agg["margin_pct"] < th_m, f"Low Margin (<{th_m:.0f}%)", f"Margin Sehat (>={th_m:.0f}%)"
    )
    agg["revenue_jt"] = (agg["total_revenue"] / 1e6).round(2)

    # Penempatan label presisi per menu untuk mencegah tumpang tindih
    label_pos_map = {
        "Pisang Goreng Gula Aren": "top center",
        "Singkong Thailand Keju": "bottom left",
        "Matcha Latte Nusantara": "bottom right",
        "Perkedel Jagung Renyah": "top center",
        "Es Campur Durian Loka": "bottom left",
        "Ikan Nila Bakar Rica": "top center",
        "Es Jeruk Kasturi Mint": "top left",
        "Tahu Cabe Garam": "bottom left",
        "Teh Talua Modern": "top right",
        "Soto Padang Spesial": "bottom left",
        "Nasi Goreng Dendeng Balado": "top center",
        "Ayam Bakar Madu Rempah": "bottom center",
        "Es Kopi Susu Aren": "top center",
        "Sate Maranggi Loka": "top center",
        "Beef Rendang Bowl": "bottom left",
        "Iga Bakar Sambal Ijo": "top center",
    }

    # Singkatkan sedikit nama sangat panjang hanya pada label plot (hover tetap penuh)
    short_label_map = {
        "Pisang Goreng Gula Aren": "Pisang Goreng Aren",
        "Singkong Thailand Keju": "Singkong Keju",
        "Matcha Latte Nusantara": "Matcha Latte",
        "Perkedel Jagung Renyah": "Perkedel Jagung",
        "Es Campur Durian Loka": "Es Campur Durian",
        "Ikan Nila Bakar Rica": "Ikan Nila Bakar",
        "Nasi Goreng Dendeng Balado": "Nasgor Dendeng",
        "Ayam Bakar Madu Rempah": "Ayam Bakar Madu",
        "Iga Bakar Sambal Ijo": "Iga Bakar Ijo",
        "Es Jeruk Kasturi Mint": "Es Jeruk Kasturi",
    }
    agg["plot_label"] = agg["menu_name"].map(lambda n: short_label_map.get(n, n))
    agg["text_pos"] = agg["menu_name"].map(lambda n: label_pos_map.get(n, "top center"))

    x_min, x_max = float(agg["total_qty"].min()), float(agg["total_qty"].max())
    x_pad = max(35.0, (x_max - x_min) * 0.13)

    fig = go.Figure()
    color_groups = [
        (f"Margin Sehat (>={th_m:.0f}%)", BRAND["primary"]),
        (f"Low Margin (<{th_m:.0f}%)", BRAND["danger"]),
    ]
    max_rev = max(1.0, float(agg["total_revenue"].max()))

    for grp_name, grp_color in color_groups:
        sub = agg[agg["status_margin"] == grp_name]
        if len(sub) == 0:
            continue
        sizes = (np.sqrt(sub["total_revenue"] / max_rev) * 34).clip(lower=11, upper=38)
        fig.add_trace(
            go.Scatter(
                x=sub["total_qty"],
                y=sub["margin_pct"],
                mode="markers+text",
                name=grp_name,
                text=sub["plot_label"],
                textposition=sub["text_pos"].tolist(),
                textfont=dict(size=10, color=BRAND["text"]),
                marker=dict(
                    size=sizes,
                    color=grp_color,
                    opacity=0.88,
                    line=dict(width=1.4, color="#FFFFFF"),
                ),
                customdata=np.stack(
                    [sub["menu_name"], sub["category"], sub["revenue_jt"], sub["total_profit"] / 1e6],
                    axis=-1,
                ),
                hovertemplate=(
                    "<b>%{customdata[0]}</b> (%{customdata[1]})<br>"
                    "Porsi Terjual: <b>%{x:,}</b><br>"
                    "Profit Margin: <b>%{y:.2f}%</b><br>"
                    "Omzet: <b>Rp %{customdata[2]:.2f} Jt</b> | Laba: <b>Rp %{customdata[3]:.2f} Jt</b>"
                    "<extra></extra>"
                ),
            )
        )

    fig.add_hrect(y0=0, y1=th_m, fillcolor=BRAND["danger"], opacity=0.06, line_width=0)
    fig.add_hline(
        y=th_m,
        line_dash="dash",
        line_color=BRAND["danger"],
        line_width=2.0,
        annotation_text=f"Batas Minimum Margin ({th_m:.0f}%)",
        annotation_position="top left",
        annotation_font=dict(color=BRAND["danger"], size=11),
        annotation_bgcolor="rgba(254, 242, 242, 0.92)",
    )
    if len(agg) > 1:
        med_qty = float(agg["total_qty"].median())
        fig.add_vline(
            x=med_qty,
            line_dash="dot",
            line_color=BRAND["neutral"],
            line_width=1.6,
            annotation_text=f"Median Volume ({int(round(med_qty))})",
            annotation_position="bottom right",
            annotation_font=dict(color=BRAND["text_muted"], size=10.5),
            annotation_bgcolor="rgba(248, 250, 252, 0.90)",
        )

    fig.update_xaxes(title_text="Total Porsi Terjual", range=[max(0, x_min - x_pad), x_max + x_pad])
    fig.update_yaxes(title_text="Profit Margin (%)", range=[4, 84])
    fig = apply_plotly_theme(
        fig,
        "V-09 | Menu Engineering Matrix (Volume vs Profit Margin)",
        subtitle="Ukuran gelembung = kontribusi omzet; zona merah bawah = margin < 25%",
        height=495,
        legend_y=-0.20,
        bottom_margin=92,
    )
    low_df = agg[agg["margin_pct"] < th_m].sort_values("margin_pct")
    if len(low_df) > 0:
        low_names = ", ".join(f"{r['menu_name']} ({r['margin_pct']:.1f}%)" for _, r in low_df.iterrows())
        caption = f"Pada filter aktif, ditemukan <b>{len(low_df)} menu bermargin &lt; {th_m:.0f}%</b>: {low_names}."
    else:
        top_star = agg.sort_values("total_profit", ascending=False).iloc[0]
        caption = f"Seluruh {len(agg)} menu pada filter aktif memiliki margin &gt;= {th_m:.0f}%. Kontributor laba tertinggi: <b>{top_star['menu_name']}</b>."
    return fig, caption


def chart_v10_inventory_waste(filtered):
    """V-10 (Kuantitatif - Horizontal Bar Chart): Kerugian Food Waste Tertinggi (Agregat 30 Hari).

    Menggunakan category_orders eksplisit agar urutan selalu 100% descending
    dari kerugian nominal tertinggi ke terendah meskipun terbagi 2 warna status.
    """
    inv = filtered["inventory"].copy()
    if len(inv) == 0:
        return _empty_plotly_fig("V-10 | Kerugian Food Waste per Bahan Baku"), "Tidak ada data inventaris pada filter aktif."

    agg = (
        inv.groupby("ingredient_name", as_index=False)
        .agg(
            waste_cost=("waste_cost_30d", "sum"),
            avg_waste_rate=("waste_rate_pct", "mean"),
            critical_branches=("is_critical_stock", "sum"),
        )
        .sort_values("waste_cost", ascending=False)
    )
    th_w = THRESHOLDS["high_waste_rate_pct"]
    agg["waste_jt"] = (agg["waste_cost"] / 1e6).round(2)
    agg["status_waste"] = np.where(
        agg["avg_waste_rate"] > th_w, f"Waste Tinggi (>{th_w:.0f}%)", f"Terkendali (<={th_w:.0f}%)"
    )

    ordered_desc = agg["ingredient_name"].tolist()
    max_jt = float(agg["waste_jt"].max())

    fig = px.bar(
        agg,
        x="waste_jt",
        y="ingredient_name",
        orientation="h",
        color="status_waste",
        text="waste_jt",
        category_orders={"ingredient_name": ordered_desc},
        custom_data=["avg_waste_rate"],
        color_discrete_map={
            f"Waste Tinggi (>{th_w:.0f}%)": BRAND["danger"],
            f"Terkendali (<={th_w:.0f}%)": BRAND["primary"],
        },
        labels={"waste_jt": "Estimasi Kerugian Waste / 30 Hari (Juta Rp)", "ingredient_name": "Bahan Baku", "status_waste": ""},
    )
    fig.update_traces(
        texttemplate="Rp %{text:.2f}jt",
        textposition="outside",
        cliponaxis=False,
        textfont=dict(size=10.5, color=BRAND["text"]),
        hovertemplate="<b>%{y}</b><br>Kerugian Waste (30h): <b>Rp %{x:.2f} Jt</b><br>Rata-rata Rasio Waste: <b>%{customdata[0]:.2f}%</b><extra></extra>",
    )
    fig.update_xaxes(range=[0, max_jt * 1.26])
    fig = apply_plotly_theme(
        fig,
        "V-10 | Kerugian Food Waste per Bahan Baku (30 Hari)",
        subtitle="Urutan murni dari kerugian nominal tertinggi; merah = rata-rata rasio waste > 8%",
        height=450,
        legend_y=-0.24,
        bottom_margin=96,
        right_margin=36,
    )
    top_cost = agg.iloc[0]
    top_rate = agg.sort_values("avg_waste_rate", ascending=False).iloc[0]
    n_high = int((agg["avg_waste_rate"] > th_w).sum())
    caption = (
        f"Pada cabang aktif (agregat 30 hari): kerugian nominal tertinggi berasal dari <b>{top_cost['ingredient_name']}</b> "
        f"(Rp {top_cost['waste_jt']:,.2f} Jt), sedangkan rasio waste tertinggi pada <b>{top_rate['ingredient_name']}</b> "
        f"({top_rate['avg_waste_rate']:.2f}%). Total <b>{n_high} bahan</b> melewati ambang &gt; {th_w:.0f}%."
    )
    return fig, caption


def chart_branch_occupancy_bar(occ_df, jumlah_hari=30):
    """Grafik pendukung Modul Tables: Okupansi 12 Jam vs Jam Puncak (5 Jam) per Cabang."""
    if occ_df is None or len(occ_df) == 0 or int(occ_df["dine_in_orders"].sum()) == 0:
        return (
            _empty_plotly_fig("Okupansi Meja per Cabang (12 Jam vs Puncak)"),
            "Tidak ada pesanan Dine-In pada filter ini.",
        )

    occ_plot = occ_df.copy()
    occ_plot["branch_short"] = occ_plot["branch_name"].apply(_short_branch)
    df_melt = occ_plot.melt(
        id_vars=["branch_short", "branch_name"],
        value_vars=["occupancy_rate_pct", "peak_occupancy_rate_pct"],
        var_name="periode",
        value_name="okupansi_pct",
    )
    df_melt["periode"] = df_melt["periode"].map({
        "occupancy_rate_pct": "Keseluruhan (12 Jam: 10–22 WIB)",
        "peak_occupancy_rate_pct": "Jam Puncak (5 Jam: 12–13 & 18–20 WIB)",
    })
    max_occ = max(10.0, float(df_melt["okupansi_pct"].max()))

    fig = px.bar(
        df_melt,
        x="branch_short",
        y="okupansi_pct",
        color="periode",
        barmode="group",
        text="okupansi_pct",
        custom_data=["branch_name"],
        color_discrete_sequence=[BRAND["primary"], BRAND["secondary"]],
        labels={"branch_short": "Cabang LokaRasa", "okupansi_pct": "Occupancy Rate (%)", "periode": ""},
    )
    fig.update_traces(
        texttemplate="%{text:.2f}%",
        textposition="outside",
        cliponaxis=False,
        textfont=dict(size=10.5, color=BRAND["text"]),
        hovertemplate="<b>%{customdata[0]}</b><br>%{fullData.name}: <b>%{y:.2f}%</b><extra></extra>",
    )
    fig.update_layout(bargap=0.28, bargroupgap=0.10)
    fig.update_xaxes(tickangle=0)
    fig.update_yaxes(range=[0, max_occ * 1.24])
    fig = apply_plotly_theme(
        fig,
        "Okupansi Meja per Cabang (12 Jam vs Jam Puncak)",
        subtitle=f"Dihitung dinamis untuk rentang filter {jumlah_hari} hari (10:00–22:00 WIB)",
        height=430,
        legend_y=-0.26,
        bottom_margin=98,
    )
    top_b = occ_df.sort_values("occupancy_rate_pct", ascending=False).iloc[0]
    low_b = occ_df.sort_values("occupancy_rate_pct", ascending=True).iloc[0]
    if len(occ_df) > 1:
        caption = (
            f"Pada rentang <b>{jumlah_hari} hari</b> terpilih, okupansi tertinggi di <b>{top_b['branch_name']}</b> "
            f"({top_b['occupancy_rate_pct']:.2f}% | puncak {top_b['peak_occupancy_rate_pct']:.2f}%) dan terendah di "
            f"<b>{low_b['branch_name']}</b> ({low_b['occupancy_rate_pct']:.2f}%). "
            "<i>(Catatan: okupansi jam puncak sedikit overestimate karena seluruh durasi duduk dicatat pada jam mulai pesanan.)</i>"
        )
    else:
        caption = (
            f"Pada rentang <b>{jumlah_hari} hari</b> terpilih, <b>{top_b['branch_name']}</b> mencatat okupansi 12 jam "
            f"<b>{top_b['occupancy_rate_pct']:.2f}%</b> dan jam puncak <b>{top_b['peak_occupancy_rate_pct']:.2f}%</b>."
        )
    return fig, caption
