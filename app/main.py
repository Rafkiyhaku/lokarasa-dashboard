"""Aplikasi Dashboard Analitik Restoran — LokaRasa Kitchen (v5 Polish).

Jalankan dari root folder proyek:
    streamlit run app/main.py
"""

import os
import sys
import re
import inspect
import streamlit as st
import pandas as pd

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from src.theme import BRAND
from src.load import load_clean_data
from src.generate_data import generate_raw_dataset
from src.clean import clean_all_data
from src.metrics import (
    THRESHOLDS,
    filter_datasets,
    compute_kpis,
    generate_insights,
    validasi_kpi_csv,
)
from src.charts import (
    chart_v01_revenue_trend,
    chart_v02_category_channel,
    chart_v03_peak_heatmap,
    chart_v04_prep_histogram,
    chart_v05_station_boxplot,
    create_v06_order_flowchart_figure,
    create_v07_wordcloud_figure,
    chart_v08_geographic_map,
    chart_v09_menu_engineering_scatter,
    chart_v10_inventory_waste,
    chart_branch_occupancy_bar,
)


# -------------------------------------------------------------------------
# Helper Kompatibilitas width="stretch" vs use_container_width=True
# -------------------------------------------------------------------------
def _supports_width_stretch(func):
    try:
        sig = inspect.signature(func)
        if "width" not in sig.parameters:
            return False
        parts = str(st.__version__).split(".")
        major, minor = int(parts[0]), int(parts[1])
        return (major > 1) or (major == 1 and minor >= 49)
    except Exception:
        return False


def _stretch_kw(func):
    if _supports_width_stretch(func):
        return {"width": "stretch"}
    sig = inspect.signature(func)
    if "use_container_width" in sig.parameters:
        return {"use_container_width": True}
    return {}


def show_plotly(fig):
    st.plotly_chart(
        fig,
        **_stretch_kw(st.plotly_chart),
        config={
            "displaylogo": False,
            "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d", "toggleSpikelines"],
        },
    )


def show_df(df, **extra):
    st.dataframe(df, **_stretch_kw(st.dataframe), hide_index=True, **extra)


def show_pyplot(fig):
    st.pyplot(fig, **_stretch_kw(st.pyplot))


def _md_to_html_inline(text):
    """Konversi sisa **bold** atau *italic* menjadi <b>/<i> agar tidak muncul mentah."""
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", str(text))
    s = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<i>\1</i>", s)
    return s


# -------------------------------------------------------------------------
# Konfigurasi Halaman & Design System CSS
# -------------------------------------------------------------------------
st.set_page_config(
    page_title="LokaRasa Kitchen | Dashboard Analitik Restoran",
    page_icon="🍽️",
    layout="wide",
    initial_sidebar_state="expanded",
)

css_path = os.path.join(ROOT_DIR, "assets", "style.css")
if os.path.exists(css_path):
    with open(css_path, "r", encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)


@st.cache_data(show_spinner="Memuat dataset operasional LokaRasa Kitchen...")
def get_data():
    clean_dir = os.path.join(ROOT_DIR, "data", "clean")
    raw_dir = os.path.join(ROOT_DIR, "data", "raw")
    if not os.path.exists(os.path.join(clean_dir, "orders.csv")):
        generate_raw_dataset(raw_dir, seed=42)
        clean_all_data(raw_dir, clean_dir)
    return load_clean_data(clean_dir)


def render_kpi_card(
    label,
    value,
    subtext="",
    status="primary",
    sub_cls="info",
    chip_text=None,
    progress_pct=None,
    sub_html=None,
):
    chip_html = f'<span class="kpi-chip chip-{status}">{chip_text}</span>' if chip_text else ""
    bar_color_map = {
        "primary": BRAND["primary"],
        "success": BRAND["success"],
        "warning": BRAND["warning"],
        "danger": BRAND["danger"],
        "neutral": "#94A3B8",
    }
    bar_html = ""
    if progress_pct is not None:
        clamped = max(0.0, min(100.0, float(progress_pct)))
        bar_html = (
            f'<div class="kpi-bar-track">'
            f'<div class="kpi-bar-fill" style="width:{clamped:.1f}%;background:{bar_color_map.get(status, BRAND["primary"])};"></div>'
            f'</div>'
        )
    if sub_html is not None:
        sub_block = f'<div class="kpi-sub-row">{sub_html}</div>'
    else:
        sub_block = f'<div class="kpi-sub {sub_cls}">{subtext}</div>'

    st.markdown(
        f"""
        <div class="kpi-card {status}">
            <div class="kpi-top">
                <span class="kpi-label" title="{label}">{label}</span>
                {chip_html}
            </div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-footer">
                {sub_block}
                {bar_html}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_chart_caption(text):
    st.markdown(f'<div class="chart-caption">{_md_to_html_inline(text)}</div>', unsafe_allow_html=True)


def render_insight_cards(
    df_insights,
    max_cards=5,
    title="Panel Insight Otomatis (5 Aturan Bisnis)",
    key_prefix="ins",
    show_expander=True,
    scroll_height=None,
):
    st.markdown(f'<div class="section-header">{title}</div>', unsafe_allow_html=True)
    if df_insights is None or len(df_insights) == 0:
        st.markdown(
            """
            <div class="insight-card success">
                <span class="insight-badge badge-success">AMAN | TIDAK ADA PERINGATAN</span>
                <div class="insight-title">Seluruh indikator berada dalam batas ambang normal</div>
                <div class="insight-detail">Tidak ditemukan pelanggaran aturan bisnis pada kombinasi filter aktif.</div>
                <div class="insight-action">Rekomendasi: Pertahankan standar operasional saat ini.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    tingkat_tersedia = df_insights["tingkat"].unique().tolist()
    df_show = df_insights
    if len(tingkat_tersedia) > 1 and len(df_insights) > 3:
        pilihan_sev = st.radio(
            "Filter Prioritas Peringatan:",
            ["Semua", "Tinggi", "Sedang"],
            horizontal=True,
            key=f"{key_prefix}_sev",
            label_visibility="collapsed",
        )
        if pilihan_sev != "Semua":
            df_show = df_insights[df_insights["tingkat"] == pilihan_sev]

    def _emit_cards():
        for _, row in df_show.head(max_cards).iterrows():
            lvl = "danger" if row["tingkat"] == "Tinggi" else "warning"
            badge_cls = f"badge-{lvl}"
            st.markdown(
                f"""
                <div class="insight-card {lvl}">
                    <span class="insight-badge {badge_cls}">{row['kode_aturan']} · {row['peringatan'].upper()} · {row['tingkat'].upper()}</span>
                    <div class="insight-title">{row['objek']}</div>
                    <div class="insight-detail">{row['temuan']}</div>
                    <div class="insight-action">Tindakan: {row['tindakan_disarankan']}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    if scroll_height is not None:
        try:
            with st.container(height=scroll_height, border=False):
                _emit_cards()
        except TypeError:
            try:
                with st.container(height=scroll_height):
                    _emit_cards()
            except TypeError:
                _emit_cards()
    else:
        _emit_cards()

    if show_expander and len(df_show) > max_cards:
        with st.expander(f"Lihat seluruh {len(df_show)} temuan peringatan (tabel lengkap)"):
            show_df(df_show)


def format_rp(val):
    if val >= 1e6:
        return f"Rp {val / 1e6:,.2f} Jt"
    return f"Rp {val:,.0f}"


# -------------------------------------------------------------------------
# Muat Data & Sidebar Navigasi (Maks. 1 Klik ke 6 Modul) + Filter Global
# -------------------------------------------------------------------------
data = get_data()

min_date = data["orders"]["order_date_dt"].dt.date.min()
max_date = data["orders"]["order_date_dt"].dt.date.max()
branch_options = dict(zip(data["branches"]["branch_name"], data["branches"]["branch_id"]))
all_branch_names = list(branch_options.keys())
all_categories = sorted(data["menu_cost"]["category"].unique().tolist())
all_order_types = ["Dine-In", "Takeaway", "Delivery"]

if "flt_date" not in st.session_state:
    st.session_state["flt_date"] = (min_date, max_date)
if "last_valid_date_range" not in st.session_state:
    st.session_state["last_valid_date_range"] = (min_date, max_date)
if "flt_branches" not in st.session_state:
    st.session_state["flt_branches"] = all_branch_names
if "flt_categories" not in st.session_state:
    st.session_state["flt_categories"] = all_categories
if "flt_order_types" not in st.session_state:
    st.session_state["flt_order_types"] = all_order_types


def _reset_filters():
    st.session_state["flt_date"] = (min_date, max_date)
    st.session_state["last_valid_date_range"] = (min_date, max_date)
    st.session_state["flt_branches"] = all_branch_names
    st.session_state["flt_categories"] = all_categories
    st.session_state["flt_order_types"] = all_order_types


NAV_PAGES = {
    "📊  1. Overview": "1. Overview",
    "🧾  2. Orders & Sales": "2. Orders & Sales",
    "🔥  3. Kitchen Performance": "3. Kitchen Performance",
    "🪑  4. Tables & Occupancy": "4. Tables & Occupancy",
    "📦  5. Inventory & Waste": "5. Inventory & Waste",
    "💰  6. Food Cost & Profit": "6. Food Cost & Profit",
}

PAGE_DESCRIPTIONS = {
    "1. Overview": "Ringkasan eksekutif pendapatan, keterlambatan SLA, profitabilitas, peringatan otomatis, dan sebaran spasial cabang.",
    "2. Orders & Sales": "Analisis kontribusi kategori menu, saluran layanan, pola jam puncak, suara pelanggan, dan alur proses pesanan.",
    "3. Kitchen Performance": "Evaluasi durasi persiapan dapur terhadap batas SLA 15 menit serta identifikasi bottleneck tiap station.",
    "4. Tables & Occupancy": "Pemantauan utilisasi kapasitas 47 meja restoran pada jam operasional (12 jam) dan jam puncak (5 jam).",
    "5. Inventory & Waste": "Kontrol bahan baku kritis di bawah Reorder Point (ROP) dan mitigasi kerugian food waste 30 hari.",
    "6. Food Cost & Profit": "Pemetaan Menu Engineering Matrix untuk menindaklanjuti menu bermargin rendah (< 25%) dan COGS tinggi.",
}

with st.sidebar:
    st.markdown(
        f"""
        <div class="sidebar-brand-card">
            <div class="sidebar-brand-icon">
                <svg width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                    <circle cx="12" cy="6.2" r="2.1" fill="#FFFFFF"/>
                    <path d="M4.5 16.5C4.5 11.8 7.85 8.6 12 8.6C16.15 8.6 19.5 11.8 19.5 16.5H4.5Z" fill="#FFFFFF"/>
                    <rect x="3" y="17.6" width="18" height="2.2" rx="1.1" fill="#FDE6D4"/>
                </svg>
            </div>
            <div class="sidebar-brand-text">
                <span class="brand-wordmark">LokaRasa</span>
                <span class="brand-sub">Kitchen Analytics</span>
            </div>
        </div>
        <div class="sidebar-tagline">{BRAND['tagline']}</div>
        """,
        unsafe_allow_html=True,
    )
    st.divider()

    selected_nav_label = st.radio(
        "Modul Dashboard",
        list(NAV_PAGES.keys()),
        index=0,
    )
    page = NAV_PAGES[selected_nav_label]

    st.divider()
    st.markdown('<div class="sidebar-section-label">Filter Global</div>', unsafe_allow_html=True)

    date_range = st.date_input(
        "Rentang Tanggal",
        min_value=min_date,
        max_value=max_date,
        key="flt_date",
    )
    incomplete_date_selection = False
    if isinstance(date_range, tuple) and len(date_range) == 2:
        start_date, end_date = date_range
        if start_date > end_date:
            start_date, end_date = end_date, start_date
        st.session_state["last_valid_date_range"] = (start_date, end_date)
    else:
        start_date, end_date = st.session_state["last_valid_date_range"]
        incomplete_date_selection = True

    if incomplete_date_selection:
        st.info("Pilih tanggal akhir untuk menerapkan filter tanggal.")

    selected_branch_names = st.multiselect(
        "Cabang Restoran",
        options=all_branch_names,
        key="flt_branches",
    )
    selected_branch_ids = [branch_options[n] for n in selected_branch_names]

    selected_categories = st.multiselect(
        "Kategori Menu",
        options=all_categories,
        key="flt_categories",
    )

    selected_order_types = st.multiselect(
        "Jenis Layanan",
        options=all_order_types,
        key="flt_order_types",
    )

    st.button("↺ Reset Filter Default", on_click=_reset_filters, **_stretch_kw(st.button))

    st.markdown(
        """
        <div class="sidebar-scope-box">
            <strong>Cakupan Filter:</strong><br>
            • <b>Tanggal, Cabang, Layanan:</b> transaksi, dapur, meja, ulasan, &amp; peta.<br>
            • <b>Kategori Menu:</b> omzet, laba, margin, V-01, V-02, V-09, &amp; menu.<br>
            • <b>Inventory &amp; Waste:</b> agregat 30 hari (filter Cabang).
        </div>
        """,
        unsafe_allow_html=True,
    )

# Validasi input filter kosong (User Feedback)
if not selected_branch_ids or not selected_categories or not selected_order_types:
    st.warning("Pilih minimal satu **Cabang**, satu **Kategori Menu**, dan satu **Jenis Layanan** pada sidebar untuk menampilkan visualisasi.")
    st.stop()

filtered = filter_datasets(
    data,
    start_date,
    end_date,
    selected_branch_ids,
    selected_categories,
    selected_order_types,
)

if len(filtered["orders"]) == 0:
    st.info("Tidak ada data transaksi yang cocok dengan kombinasi filter yang dipilih. Coba perluas rentang tanggal atau cabang.")
    st.stop()

kpis = compute_kpis(filtered, jam_operasional=12)
completed_orders = filtered["orders"][filtered["orders"]["status"] == "Completed"]
dine_in_completed_count = int((completed_orders["order_type"] == "Dine-In").sum())
has_valid_dine_in = bool(kpis["has_dine_in"]) and (dine_in_completed_count > 0)

insights_df = generate_insights(
    filtered["menu_cost"],
    filtered["inventory"],
    completed_orders,
    filtered["feedback"],
    thresholds=THRESHOLDS,
    branches=filtered["branches"],
)

# -------------------------------------------------------------------------
# Executive Hero Header Banner + Aligned Action Card (+25% Visual Prominence)
# -------------------------------------------------------------------------
hero_col1, hero_col2 = st.columns([3.35, 1.0], vertical_alignment="center")
with hero_col1:
    st.markdown(
        f"""
        <div class="hero-banner">
            <span class="hero-eyebrow">{BRAND['name']} · Executive BI Dashboard</span>
            <div class="hero-title">{page}</div>
            <div class="hero-desc">{PAGE_DESCRIPTIONS.get(page, '')}</div>
            <div class="hero-pills">
                <span class="hero-pill">📅 Periode: <strong>{start_date.strftime('%d %b %Y')} – {end_date.strftime('%d %b %Y')} ({kpis['jumlah_hari']} hari)</strong></span>
                <span class="hero-pill">🏪 Cabang: <strong>{len(selected_branch_ids)}/{len(branch_options)} aktif</strong></span>
                <span class="hero-pill">🍜 Kategori: <strong>{len(selected_categories)}/{len(all_categories)}</strong></span>
                <span class="hero-pill">🛵 Layanan: <strong>{', '.join(selected_order_types)}</strong></span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with hero_col2:
    st.markdown(
        f"""
        <div class="hero-action-panel">
            <div class="hero-action-title">Ekspor Data Terfilter</div>
            <div class="hero-action-meta">{len(filtered['orders']):,} baris transaksi siap unduh</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    csv_export = filtered["orders"].to_csv(index=False).encode("utf-8")
    if st.download_button(
        "↓  Unduh CSV Terfilter",
        data=csv_export,
        file_name=f"lokarasa_orders_{start_date}_{end_date}.csv",
        mime="text/csv",
        type="primary",
        **_stretch_kw(st.download_button),
    ):
        st.toast("Dataset terfilter berhasil diunduh!", icon="✅")

st.write("")

if filtered["is_cat_filtered"]:
    st.info(
        "Filter **Kategori Menu** aktif: Total Revenue, Total Profit, Profit Margin, V-01, V-02, dan V-09 "
        "menampilkan kontribusi kategori terpilih. Metrik level pesanan (Total Orders, Avg Prep, Delayed Rate, Occupancy Rate) "
        "tetap dihitung pada seluruh pesanan di periode & cabang terpilih."
    )

# =========================================================================
# MODUL 1: OVERVIEW
# =========================================================================
if page == "1. Overview":
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        rev_share_profit = (kpis["total_profit"] / kpis["total_revenue"] * 100) if kpis["total_revenue"] > 0 else 0.0
        render_kpi_card(
            "Total Revenue",
            format_rp(kpis["total_revenue"]),
            f"Laba Kotor: {format_rp(kpis['total_profit'])}",
            status="primary",
            sub_cls="ok",
            chip_text="Lagging",
            progress_pct=min(100.0, rev_share_profit * 1.6),
        )
    with c2:
        render_kpi_card(
            "Total Orders",
            f"{kpis['total_orders']:,}",
            f"Avg Basket: {format_rp(kpis['avg_order_value'])} • Rating {kpis['avg_rating']:.2f}/5",
            status="primary",
            sub_cls="ok" if kpis["avg_rating"] >= 4.0 else "warn",
            chip_text="Lagging",
            progress_pct=min(100.0, kpis["avg_rating"] / 5.0 * 100),
        )
    with c3:
        st_delay = "danger" if kpis["delayed_rate"] > 20 else ("warning" if kpis["delayed_rate"] > 10 else "success")
        sub_delay = "bad" if kpis["delayed_rate"] > 20 else ("warn" if kpis["delayed_rate"] > 10 else "ok")
        render_kpi_card(
            "Delayed Orders",
            f"{kpis['delayed_rate']:.2f}%",
            f"Target <10% • Avg Prep: {kpis['avg_prep_time']:.2f} mnt",
            status=st_delay,
            sub_cls=sub_delay,
            chip_text="SLA >15m",
            progress_pct=min(100.0, kpis["delayed_rate"] * 2.0),
        )
    with c4:
        st_m = "success" if kpis["profit_margin"] >= 40 else "warning"
        fc_ratio = round(100.0 - kpis["profit_margin"], 2) if kpis["profit_margin"] > 0 else 0.0
        margin_cls = "ok" if kpis["profit_margin"] >= 40 else "warn"
        fc_cls = "warn" if fc_ratio > 35 else "ok"
        margin_sub_html = (
            f'<span class="kpi-sub {margin_cls}">Target margin ≥ 40%</span>'
            f'<span class="kpi-sub {fc_cls}">Food Cost: {fc_ratio:.2f}% (ideal 28–35%)</span>'
        )
        render_kpi_card(
            "Profit Margin",
            f"{kpis['profit_margin']:.2f}%",
            status=st_m,
            chip_text="Lagging",
            progress_pct=kpis["profit_margin"],
            sub_html=margin_sub_html,
        )

    st.write("")
    c5, c6, c7 = st.columns(3)
    with c5:
        if has_valid_dine_in:
            render_kpi_card(
                "Occupancy Rate (12 Jam)",
                f"{kpis['occupancy_rate']:.2f}%",
                f"Jam Puncak (5 jam): {kpis['peak_occupancy_rate']:.2f}% • 10:00–22:00 WIB",
                status="primary",
                sub_cls="info",
                chip_text="Lagging",
                progress_pct=min(100.0, kpis["occupancy_rate"] * 4.0),
            )
        else:
            render_kpi_card(
                "Occupancy Rate (12 Jam)",
                "N/A",
                "Tidak ada pesanan Dine-In pada filter ini",
                status="neutral",
                sub_cls="info",
                chip_text="Non-Dine-In",
                progress_pct=0.0,
            )
    with c6:
        render_kpi_card(
            "Food Waste (30 Hari)",
            format_rp(kpis["food_waste_cost_30d"]),
            f"Avg Waste Rate: {kpis['avg_waste_rate']:.2f}% (Agregat 30h · Cabang)",
            status="warning",
            sub_cls="warn",
            chip_text="Agregat 30h",
            progress_pct=min(100.0, kpis["avg_waste_rate"] * 8.0),
        )
    with c7:
        st_cs = "danger" if kpis["critical_stock_count"] > 0 else "success"
        total_inv_items = max(1, len(filtered["inventory"]))
        render_kpi_card(
            "Stok Kritis Bahan",
            f"{kpis['critical_stock_count']} Item",
            f"Stok ≤ Reorder Point dari {total_inv_items} item inventaris cabang",
            status=st_cs,
            sub_cls="bad" if kpis["critical_stock_count"] > 0 else "ok",
            chip_text="Action Req" if kpis["critical_stock_count"] > 0 else "Aman",
            progress_pct=min(100.0, kpis["critical_stock_count"] / total_inv_items * 100 * 3.0),
        )

    st.write("")
    col_left, col_right = st.columns([1.38, 1.0])
    with col_left:
        fig_v01, cap_v01 = chart_v01_revenue_trend(filtered)
        show_plotly(fig_v01)
        render_chart_caption(cap_v01)
    with col_right:
        top_per_rule = insights_df.drop_duplicates(subset=["kode_aturan"], keep="first") if len(insights_df) else insights_df
        render_insight_cards(
            top_per_rule,
            max_cards=5,
            title=f"Panel Insight Otomatis ({len(insights_df)} Temuan)",
            key_prefix="ov",
            show_expander=False,
            scroll_height=395,
        )
        if len(insights_df) > 0:
            with st.expander(f"Buka seluruh {len(insights_df)} temuan dari 5 aturan bisnis"):
                show_df(insights_df)

    map_head1, map_head2 = st.columns([3.0, 1.0], vertical_alignment="bottom")
    with map_head1:
        st.markdown('<div class="section-header">Pemetaan Spasial Kinerja Cabang (Visualisasi Geografis)</div>', unsafe_allow_html=True)
    with map_head2:
        map_style_choice = st.selectbox(
            "Tema Peta:",
            ["carto-positron", "open-street-map"],
            format_func=lambda s: "Carto Positron (Bersih)" if s == "carto-positron" else "OpenStreetMap (Detail)",
            label_visibility="collapsed",
        )
    fig_v08, cap_v08 = chart_v08_geographic_map(filtered, map_style=map_style_choice)
    show_plotly(fig_v08)
    render_chart_caption(cap_v08)

    is_default_all = (
        start_date == min_date
        and end_date == max_date
        and len(selected_branch_ids) == len(branch_options)
        and not filtered["is_cat_filtered"]
        and len(selected_order_types) == 3
    )
    if is_default_all:
        with st.expander("Validasi Akurasi KPI vs Hitungan Independen CSV (Bahan Bab 7.2)"):
            val_df, mismatch_cnt = validasi_kpi_csv(kpis, clean_dir=os.path.join(ROOT_DIR, "data", "clean"))
            show_df(val_df)
            st.caption(
                f"Cek integritas transaksi (`orders.total_amount == sum(order_items.subtotal)`): **{mismatch_cnt} mismatch**. "
                "Validasi ini membuktikan konsistensi perhitungan pipeline terhadap file CSV bersih di `data/clean/`."
            )

# =========================================================================
# MODUL 2: ORDERS & SALES
# =========================================================================
elif page == "2. Orders & Sales":
    c1, c2 = st.columns(2)
    with c1:
        fig_v02, cap_v02 = chart_v02_category_channel(filtered)
        show_plotly(fig_v02)
        render_chart_caption(cap_v02)
    with c2:
        fig_v03, cap_v03 = chart_v03_peak_heatmap(filtered)
        show_plotly(fig_v03)
        render_chart_caption(cap_v03)

    st.markdown('<div class="section-header">Visualisasi Kualitatif: Suara Pelanggan &amp; Alur Proses Pesanan</div>', unsafe_allow_html=True)
    wc_col1, wc_col2 = st.columns([1.22, 1.0])
    with wc_col1:
        sent_opt = st.selectbox("Filter Sentimen Ulasan untuk Word Cloud:", ["Semua", "Negatif", "Positif", "Netral"], index=1)
        fig_wc, cap_wc = create_v07_wordcloud_figure(filtered, sentiment_filter=sent_opt)
        show_pyplot(fig_wc)
        render_chart_caption(cap_wc)
    with wc_col2:
        fb_view = filtered["feedback"].merge(filtered["branches"][["branch_id", "branch_name"]], on="branch_id", how="left")
        if sent_opt != "Semua":
            fb_view = fb_view[fb_view["sentiment"] == sent_opt]
        fb_view = fb_view.sort_values("review_date", ascending=False)
        st.markdown(f"**Sorotan Ulasan Pelanggan ({len(fb_view)} ulasan • {sent_opt})**")

        def _render_review_cards():
            if len(fb_view) == 0:
                st.info("Tidak ada ulasan untuk sentimen yang dipilih.")
                return
            for _, r in fb_view.head(8).iterrows():
                cls = "neg" if r["sentiment"] == "Negatif" else ("pos" if r["sentiment"] == "Positif" else "neu")
                stars = "★" * int(r["rating"]) + "☆" * (5 - int(r["rating"]))
                st.markdown(
                    f"""
                    <div class="review-card {cls}">
                        <div class="review-meta">
                            <span>{r['branch_name']} · {r['review_date']}</span>
                            <span>{stars} ({int(r['rating'])}/5 · {r['sentiment']})</span>
                        </div>
                        <div class="review-body">“{r['review_text']}”</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        try:
            with st.container(height=390, border=False):
                _render_review_cards()
        except TypeError:
            _render_review_cards()

        if len(fb_view) > 0:
            with st.expander(f"Buka tabel lengkap ulasan ({len(fb_view)} baris)"):
                show_df(
                    fb_view[["review_date", "branch_name", "rating", "sentiment", "review_text"]].rename(
                        columns={
                            "review_date": "Tanggal",
                            "branch_name": "Cabang",
                            "rating": "Rating",
                            "sentiment": "Sentimen",
                            "review_text": "Ulasan Lengkap",
                        }
                    ),
                    column_config={"Ulasan Lengkap": st.column_config.TextColumn("Ulasan Lengkap", width="large")},
                )

    st.write("")
    show_pyplot(create_v06_order_flowchart_figure())
    render_chart_caption("Alur proses bisnis end-to-end pesanan LokaRasa Kitchen dari pemesanan hingga pembayaran, menyoroti titik bottleneck utama di Station Grill.")

# =========================================================================
# MODUL 3: KITCHEN PERFORMANCE
# =========================================================================
elif page == "3. Kitchen Performance":
    k1, k2, k3 = st.columns(3)
    with k1:
        render_kpi_card(
            "Avg Preparation Time",
            f"{kpis['avg_prep_time']:.2f} mnt",
            "Batas SLA penyajian maksimal: 15.0 menit",
            status="warning" if kpis["avg_prep_time"] > 12 else "success",
            sub_cls="warn" if kpis["avg_prep_time"] > 12 else "ok",
            chip_text="Leading",
            progress_pct=min(100.0, kpis["avg_prep_time"] / 20.0 * 100),
        )
    with k2:
        render_kpi_card(
            "Delayed Orders Rate",
            f"{kpis['delayed_rate']:.2f}%",
            "Target <10% • Bottleneck sistemik Station Grill",
            status="danger" if kpis["delayed_rate"] > 20 else "warning",
            sub_cls="bad" if kpis["delayed_rate"] > 20 else "warn",
            chip_text="Kritis" if kpis["delayed_rate"] > 20 else "Pantau",
            progress_pct=min(100.0, kpis["delayed_rate"] * 2.0),
        )
    with k3:
        p90 = round(float(completed_orders["prep_time_min"].quantile(0.90)), 1) if len(completed_orders) else 0.0
        render_kpi_card(
            "Persentil 90 Masak",
            f"{p90} mnt",
            "Batas atas 10% pesanan terlama (Tail SLA)",
            status="danger" if p90 > 18 else "primary",
            sub_cls="bad" if p90 > 18 else "info",
            chip_text="Tail SLA",
            progress_pct=min(100.0, p90 / 25.0 * 100),
        )

    st.write("")
    c1, c2 = st.columns(2)
    with c1:
        fig_v04, cap_v04 = chart_v04_prep_histogram(filtered)
        show_plotly(fig_v04)
        render_chart_caption(cap_v04)
    with c2:
        fig_v05, cap_v05, _, _ = chart_v05_station_boxplot(filtered)
        show_plotly(fig_v05)
        render_chart_caption(cap_v05)

    kitchen_ins = insights_df[insights_df["kode_aturan"].isin(["R-03", "R-05"])] if len(insights_df) else insights_df
    render_insight_cards(kitchen_ins, max_cards=6, title="Peringatan Keterlambatan Cabang &amp; Kepuasan Pelanggan (R-03 &amp; R-05)", key_prefix="kit")

# =========================================================================
# MODUL 4: TABLES & OCCUPANCY
# =========================================================================
elif page == "4. Tables & Occupancy":
    o1, o2, o3 = st.columns(3)
    with o1:
        if has_valid_dine_in:
            render_kpi_card(
                "Occupancy Rate (12 Jam)",
                f"{kpis['occupancy_rate']:.2f}%",
                f"Periode aktif: {kpis['jumlah_hari']} hari (10:00–22:00 WIB)",
                status="primary",
                sub_cls="info",
                chip_text="Lagging",
                progress_pct=min(100.0, kpis["occupancy_rate"] * 4.0),
            )
        else:
            render_kpi_card(
                "Occupancy Rate (12 Jam)",
                "N/A",
                "Tidak ada pesanan Dine-In pada filter ini",
                status="neutral",
                sub_cls="info",
                chip_text="Non-Dine-In",
                progress_pct=0.0,
            )
    with o2:
        if has_valid_dine_in:
            render_kpi_card(
                "Occupancy Jam Puncak",
                f"{kpis['peak_occupancy_rate']:.2f}%",
                "Khusus pukul 12, 13, 18, 19, dan 20 WIB (5 jam)",
                status="warning",
                sub_cls="warn",
                chip_text="Peak Hours",
                progress_pct=min(100.0, kpis["peak_occupancy_rate"] * 4.0),
            )
        else:
            render_kpi_card(
                "Occupancy Jam Puncak",
                "N/A",
                "Tidak ada pesanan Dine-In pada filter ini",
                status="neutral",
                sub_cls="info",
                chip_text="Non-Dine-In",
                progress_pct=0.0,
            )
    with o3:
        total_tbl = int(filtered["tables"]["table_id"].nunique())
        total_seats = int(filtered["tables"]["capacity"].sum())
        render_kpi_card(
            "Total Meja Aktif",
            f"{total_tbl} Meja",
            f"Kapasitas {total_seats} kursi di {len(filtered['branches'])} cabang terpilih",
            status="primary",
            sub_cls="ok",
            chip_text="Kapasitas",
            progress_pct=min(100.0, total_tbl / 47.0 * 100),
        )

    st.write("")
    if not has_valid_dine_in:
        st.info("Tidak ada pesanan **Dine-In** pada filter ini. Centang layanan **Dine-In** pada sidebar untuk menampilkan analisis okupansi meja per cabang.")
    else:
        occ_df = kpis["occupancy_per_branch"]
        c1, c2 = st.columns(2)
        with c1:
            fig_occ, cap_occ = chart_branch_occupancy_bar(occ_df, jumlah_hari=kpis["jumlah_hari"])
            show_plotly(fig_occ)
            render_chart_caption(cap_occ)
        with c2:
            fig_v03_t, cap_v03_t = chart_v03_peak_heatmap(filtered)
            show_plotly(fig_v03_t)
            render_chart_caption(cap_v03_t)

        st.markdown('<div class="section-header">Detail Utilisasi Meja per Cabang</div>', unsafe_allow_html=True)
        if len(occ_df):
            show_df(
                occ_df[["branch_name", "city", "total_tables", "dine_in_orders", "avg_duration_min", "occupancy_rate_pct", "peak_occupancy_rate_pct"]].rename(
                    columns={
                        "branch_name": "Cabang",
                        "city": "Kota",
                        "total_tables": "Jumlah Meja",
                        "dine_in_orders": "Order Dine-In",
                        "avg_duration_min": "Avg Durasi (mnt)",
                        "occupancy_rate_pct": "Okupansi 12j (%)",
                        "peak_occupancy_rate_pct": "Okupansi Puncak (%)",
                    }
                ),
                column_config={
                    "Okupansi 12j (%)": st.column_config.ProgressColumn("Okupansi 12j (%)", min_value=0, max_value=25, format="%.2f%%"),
                    "Okupansi Puncak (%)": st.column_config.ProgressColumn("Okupansi Puncak (%)", min_value=0, max_value=25, format="%.2f%%"),
                },
            )

    if not has_valid_dine_in:
        fig_v03_t, cap_v03_t = chart_v03_peak_heatmap(filtered)
        show_plotly(fig_v03_t)
        render_chart_caption(cap_v03_t)

# =========================================================================
# MODUL 5: INVENTORY & WASTE
# =========================================================================
elif page == "5. Inventory & Waste":
    st.info("Catatan: Tabel `inventory` merupakan rekapitulasi **agregat 30 hari** tanpa kolom tanggal, sehingga modul ini merespons **filter Cabang**.")
    inv = filtered["inventory"].merge(filtered["branches"][["branch_id", "branch_name"]], on="branch_id", how="left")
    i1, i2, i3 = st.columns(3)
    with i1:
        crit_cnt = int(inv["is_critical_stock"].sum())
        render_kpi_card(
            "Item Stok Kritis",
            f"{crit_cnt} Item",
            "Stok ≤ Reorder Point (perlu PO darurat segera)",
            status="danger" if crit_cnt > 0 else "success",
            sub_cls="bad" if crit_cnt > 0 else "ok",
            chip_text="Urgent" if crit_cnt > 0 else "Aman",
            progress_pct=min(100.0, crit_cnt / max(1, len(inv)) * 100 * 3.5),
        )
    with i2:
        render_kpi_card(
            "Kerugian Waste (30h)",
            format_rp(kpis["food_waste_cost_30d"]),
            "Total estimasi limbah bahan pada cabang terpilih",
            status="warning",
            sub_cls="warn",
            chip_text="Agregat 30h",
            progress_pct=min(100.0, kpis["food_waste_cost_30d"] / 20e6 * 100),
        )
    with i3:
        render_kpi_card(
            "Rata-rata Rasio Waste",
            f"{kpis['avg_waste_rate']:.2f}%",
            f"Ambang batas peringatan: > {THRESHOLDS['high_waste_rate_pct']:.0f}%",
            status="warning" if kpis["avg_waste_rate"] > 5 else "success",
            sub_cls="warn" if kpis["avg_waste_rate"] > 5 else "ok",
            chip_text="Kontrol Limbah",
            progress_pct=min(100.0, kpis["avg_waste_rate"] * 8.0),
        )

    st.write("")
    c1, c2 = st.columns([1.28, 1.0])
    with c1:
        fig_v10, cap_v10 = chart_v10_inventory_waste(filtered)
        show_plotly(fig_v10)
        render_chart_caption(cap_v10)
    with c2:
        st.markdown('<div class="section-header">Prioritas Restock Darurat (Stok Kritis)</div>', unsafe_allow_html=True)
        crit_tbl = inv[inv["is_critical_stock"]].sort_values("stock_coverage_days")
        if len(crit_tbl):
            def _render_crit_cards():
                for _, r in crit_tbl.iterrows():
                    lvl = "danger" if r["stock_coverage_days"] <= THRESHOLDS["critical_stock_high_days"] else "warning"
                    badge_cls = f"badge-{lvl}"
                    st.markdown(
                        f"""
                        <div class="insight-card {lvl}">
                            <span class="insight-badge {badge_cls}">SISA {r['stock_coverage_days']} HARI · {r['branch_name'].replace('LokaRasa ', '').upper()}</span>
                            <div class="insight-title">{r['ingredient_name']}</div>
                            <div class="insight-detail">Stok saat ini <b>{r['current_stock']} {r['unit']}</b> ≤ Reorder Point <b>{r['reorder_point']} {r['unit']}</b> (pakai {r['daily_usage']} {r['unit']}/hari)</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

            try:
                with st.container(height=425, border=False):
                    _render_crit_cards()
            except TypeError:
                _render_crit_cards()
        else:
            st.success("Seluruh stok bahan pada cabang terpilih berada di atas batas aman.")

    if len(crit_tbl):
        st.markdown('<div class="section-header">Tabel Lengkap Stok Kritis (Action Required)</div>', unsafe_allow_html=True)
        show_df(
            crit_tbl[["branch_name", "ingredient_name", "category", "current_stock", "reorder_point", "unit", "stock_coverage_days", "waste_cost_30d"]].rename(
                columns={
                    "branch_name": "Cabang",
                    "ingredient_name": "Bahan Baku",
                    "category": "Kategori",
                    "current_stock": "Stok Kini",
                    "reorder_point": "Reorder Point",
                    "unit": "Satuan",
                    "stock_coverage_days": "Sisa (Hari)",
                    "waste_cost_30d": "Waste 30h (Rp)",
                }
            ),
            column_config={
                "Sisa (Hari)": st.column_config.ProgressColumn("Sisa (Hari)", min_value=0, max_value=3.0, format="%.1f hari"),
                "Waste 30h (Rp)": st.column_config.NumberColumn("Waste 30h (Rp)", format="Rp %d"),
            },
        )

    inv_ins = insights_df[insights_df["kode_aturan"].isin(["R-02", "R-04"])] if len(insights_df) else insights_df
    render_insight_cards(inv_ins, max_cards=6, title="Peringatan Stok Kritis &amp; Food Waste Tinggi (R-02 &amp; R-04)", key_prefix="inv")

# =========================================================================
# MODUL 6: FOOD COST & PROFIT
# =========================================================================
elif page == "6. Food Cost & Profit":
    f1, f2, f3 = st.columns(3)
    low_m_cnt = int((filtered["menu_cost"]["margin_pct"] < THRESHOLDS["low_margin_pct"]).sum())
    with f1:
        render_kpi_card(
            "Gross Profit Margin",
            f"{kpis['profit_margin']:.2f}%",
            f"Total Laba Kotor: {format_rp(kpis['total_profit'])}",
            status="primary",
            sub_cls="ok",
            chip_text="Profitabilitas",
            progress_pct=kpis["profit_margin"],
        )
    with f2:
        render_kpi_card(
            "Menu Low Margin (<25%)",
            f"{low_m_cnt} Menu",
            "Target bisnis: 0 menu bermargin < 25%",
            status="danger" if low_m_cnt > 0 else "success",
            sub_cls="bad" if low_m_cnt > 0 else "ok",
            chip_text="Repricing" if low_m_cnt > 0 else "Sehat",
            progress_pct=min(100.0, low_m_cnt / max(1, len(filtered["menu_cost"])) * 100 * 3.0),
        )
    with f3:
        avg_fc = round(100.0 - kpis["profit_margin"], 2) if kpis["profit_margin"] > 0 else 0.0
        render_kpi_card(
            "Avg Food Cost Ratio",
            f"{avg_fc:.2f}%",
            "COGS menu daging >75% (ideal F&B: 28–35%)",
            status="warning" if avg_fc > 35 else "success",
            sub_cls="warn" if avg_fc > 35 else "ok",
            chip_text="Temuan Biaya",
            progress_pct=avg_fc,
        )

    st.write("")
    fig_v09, cap_v09 = chart_v09_menu_engineering_scatter(filtered)
    show_plotly(fig_v09)
    render_chart_caption(cap_v09)

    st.markdown('<div class="section-header">Tabel Rincian Profitabilitas &amp; Food Cost per Menu</div>', unsafe_allow_html=True)
    mc_view = filtered["menu_cost"].sort_values("margin_pct", ascending=True).copy()
    mc_view["Status"] = mc_view["margin_pct"].apply(
        lambda x: "🔴 KRITIS (<25%)" if x < THRESHOLDS["low_margin_pct"] else "🟢 AMAN (>=25%)"
    )
    show_df(
        mc_view[["menu_name", "category", "station", "selling_price", "food_cost", "unit_profit", "margin_pct", "Status"]].rename(
            columns={
                "menu_name": "Nama Menu",
                "category": "Kategori",
                "station": "Station",
                "selling_price": "Harga Jual",
                "food_cost": "Food Cost",
                "unit_profit": "Laba/Porsi",
                "margin_pct": "Margin (%)",
            }
        ),
        column_config={
            "Harga Jual": st.column_config.NumberColumn("Harga Jual", format="Rp %d"),
            "Food Cost": st.column_config.NumberColumn("Food Cost", format="Rp %d"),
            "Laba/Porsi": st.column_config.NumberColumn("Laba/Porsi", format="Rp %d"),
            "Margin (%)": st.column_config.ProgressColumn("Margin (%)", min_value=0, max_value=100, format="%.2f%%"),
        },
        height=440,
    )
    margin_ins = insights_df[insights_df["kode_aturan"] == "R-01"] if len(insights_df) else insights_df
    render_insight_cards(margin_ins, max_cards=5, title="Peringatan Profitabilitas Menu (R-01)", key_prefix="fcp")

# -------------------------------------------------------------------------
# Subtle Executive Footer
# -------------------------------------------------------------------------
st.markdown(
    """
    <div class="dashboard-footer">
        <span><strong>LokaRasa Kitchen Analytics</strong> — Proyek Akhir Visualisasi Data (DIF61143) · S1 Informatika, Universitas Andalas</span>
        <span>Design System v5 · 7 Tabel Berelasi · 10 Visualisasi · 5 Aturan Insight Otomatis</span>
    </div>
    """,
    unsafe_allow_html=True,
)
