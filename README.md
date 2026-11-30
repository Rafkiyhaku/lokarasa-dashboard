# LokaRasa Kitchen — Sistem Dashboard Analitik Restoran (v5 Final)

Proyek Akhir Mata Kuliah **Visualisasi Data (DIF61143)** — Program Studi S1 Informatika, Fakultas Teknologi Informasi, Universitas Andalas.  
Disusun oleh: **Rafki Ahmad Pagamanda** (NIM `2311533016`) | Dosen Pengampu: **Dr. Derisma, MT.**  
**Video Demo:** https://youtu.be/gpHlPu2UBS0?si=5VvQArKrZ_w7ARoa

## Ringkasan Proyek
**LokaRasa Kitchen** (*"Cita Rasa Nusantara, Ritme Modern"*) adalah sistem dashboard analitik restoran multi-cabang (Padang, Bukittinggi, Payakumbuh) yang mengubah data operasional harian menjadi visualisasi interaktif dan panel insight otomatis berbasis 5 aturan bisnis.

### Pembaruan Utama v5 (Audit & UI Polish)
- **Executive Culinary UI (4 Prinsip Good UI Design):** Tipografi *Plus Jakarta Sans* + *Inter*, *Hero Header Banner* dengan deskripsi modul & panel aksi ekspor CSV yang sejajar proporsional, kartu KPI *equal-height* dengan *status chip* & *progress bar* konsisten, kartu ulasan pelanggan yang terbaca penuh, serta konsistensi design token `#163F4D` di seluruh tema (`config.toml`, `theme.py`, dan `style.css`).
- **6 Modul Terintegrasi:** `Overview`, `Orders & Sales`, `Kitchen Performance`, `Tables & Occupancy`, `Inventory & Waste`, dan `Food Cost & Profit`.
- **Perbaikan Kualitas & Aksesibilitas Visualisasi (V-01 s.d. V-10):**
  - **V-01 & Grafik Okupansi:** Nama cabang ringkas di sumbu/legend bebas tumpang tindih dan bebas terpotong.
  - **V-04 (Histogram SLA):** Batas bin diselaraskan presisi pada 15,0 menit, label sumbu-Y berbahasa Indonesia (`Jumlah Pesanan`), serta rentang sumbu-X aman.
  - **V-06 (Flowchart) & V-07 (Word Cloud):** Flowchart dilengkapi badge bernomor & bayangan lembut; Word Cloud memakai palet kontras tinggi memenuhi WCAG AA (>= 4,5:1) sehingga seluruh kata dominan terbaca tajam.
  - **V-08 (Peta Geografis):** Auto-zoom dengan margin aman agar seluruh 4 cabang Sumatera Barat tampil nyaman di dalam frame peta.
  - **V-09 (Menu Engineering Matrix):** Penempatan label anti-bentrok untuk seluruh 16 menu & anotasi garis referensi yang bersih.
  - **V-10 (Food Waste):** Urutan murni descending berdasarkan kerugian nominal tertinggi dengan label nilai bebas klip.
- **100% Sinkron dengan Notebook Colab:** Dataset sintetis 7 tabel berelasi (`seed=42`, 2.043 pesanan selesai selama 30 hari), logika *Occupancy Rate* dinamis, serta seluruh 9 ambang batas insight terpusat di dictionary `THRESHOLDS`.
- **Aset Desain Lengkap (Bab III–VI):** Logo SVG/PNG, **Use Case Diagram**, ERD 7 tabel, Sitemap IA, Arsitektur Sistem, dan **6 wireframe low-fidelity** (`reports/design/`).

## Struktur Folder
```
lokarasa-dashboard/
├── .streamlit/config.toml # Konfigurasi tema Streamlit selaras design token
├── data/
│   ├── raw/               # Dataset mentah (7 tabel CSV + 5 isu kualitas data)
│   └── clean/             # Dataset bersih + cleaning_audit_log.json
├── notebooks/             # Notebook Colab 100% sinkron (01_eksplorasi_pembersihan_visualisasi.ipynb)
├── src/                   # Modul generate_data, clean, load, metrics, charts, theme
├── app/                   # Aplikasi Streamlit interaktif (main.py)
├── assets/                # Logo (SVG/PNG) dan design tokens (style.css)
├── reports/
│   ├── figures/           # Visualisasi statis resolusi tinggi (V-04 s.d. V-07)
│   └── design/            # Use Case, 6 Wireframe, ERD, Sitemap IA, Arsitektur Sistem
├── requirements.txt
└── README.md
```

## Cara Menjalankan di VS Code (Lokal)
1. Ekstrak arsip proyek lalu buka folder `lokarasa-dashboard` di **VS Code**.
2. Buat dan aktifkan virtual environment (disarankan):
   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   # macOS / Linux:
   source .venv/bin/activate
   ```
3. Instal seluruh pustaka:
   ```bash
   pip install -r requirements.txt
   ```
4. Jalankan dashboard interaktif Streamlit:
   ```bash
   streamlit run app/main.py
   ```
5. Buka `http://localhost:8501` di browser.
