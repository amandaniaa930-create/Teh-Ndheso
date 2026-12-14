import os
import glob
import shutil
import datetime
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import streamlit as st
# ==========================================================
# KONFIGURASI HALAMAN & FOLDER DATABASE
# ==========================================================
st.set_page_config(
    page_title="Dashboard Penjualan Teh Ndheso",
    layout="wide"
)
DB_DIR = "db_transaksi"
os.makedirs(DB_DIR, exist_ok=True)
KOLOM_WAJIB = [
    'tanggal', 'no_transaksi', 'produk', 'kategori', 'kanal',
    'qty', 'harga_satuan', 'total_penjualan', 'biaya_satuan',
    'total_biaya', 'margin_satuan', 'laba_bersih', 'musim'
]
# Deteksi otomatis file dasar jika berada di direktori kerja / Colab
for default_file in ["data_transaksi (2).csv", "data_transaksi.csv"]:
    if os.path.exists(default_file) and not os.path.exists(os.path.join(DB_DIR, default_file)):
        shutil.copy(default_file, os.path.join(DB_DIR, default_file)
# ==========================================================
# FUNGSI BANTUAN DATA
# ==========================================================
def get_db_files():
    return sorted([os.path.basename(f) for f in glob.glob(os.path.join(DB_DIR, "*.csv"))])
def load_all_data():
    files = get_db_files()
    if not files:
        return pd.DataFrame(columns=KOLOM_WAJIB)
    dfs = []
    for fname in files:
        fpath = os.path.join(DB_DIR, fname)
        try:
            temp = pd.read_csv(fpath)
            temp.columns = [c.strip().lower() for c in temp.columns]
            if 'tanggal' in temp.columns and 'total_penjualan' in temp.columns:
                temp['sumber_file'] = fname
                dfs.append(temp)
        except Exception as e:
            st.warning(f"Gagal membaca {fname}: {e}")
    if not dfs:
        return pd.DataFrame(columns=KOLOM_WAJIB)
    df = pd.concat(dfs, ignore_index=True)
    df['tanggal_dt'] = pd.to_datetime(df['tanggal'], dayfirst=True, errors='coerce')
    df['bulan'] = df['tanggal_dt'].dt.to_period('M').astype(str)
    for col in ['qty', 'harga_satuan', 'total_penjualan', 'biaya_satuan', 'total_biaya', 'margin_satuan', 'laba_bersih']
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
    return df
def fmt_rp(val):
    if val >= 1_000_000:
        return f"Rp {val/1_000_000:.2f} jt"
    elif val >= 1_000:
        return f"Rp {val/1_000:.0f} rb"
    return f"Rp {val:,.0f}"
# ==========================================================
# SIDEBAR: MANAJEMEN FILE DATABASE & FILTER
# ==========================================================
st.sidebar.header("📂 Manajemen Database")
# 1. Tambah File Database Baru
uploaded_files = st.sidebar.file_uploader(
    "Tambah File Database Baru (.csv)",
    type=["csv"],
    accept_multiple_files=True
)
if uploaded_files:
    for uf in uploaded_files:
        save_path = os.path.join(DB_DIR, uf.name)
        with open(save_path, "wb") as f:
            f.write(uf.getbuffer())
    st.sidebar.success(f"{len(uploaded_files)} file berhasil ditambahkan!")
# 2. Hapus File Database Lama (termasuk file dasar)
db_files = get_db_files()
st.sidebar.markdown("**File Database Aktif:**")
if db_files:
    file_to_delete = st.sidebar.selectbox("Pilih file untuk dihapus:", db_files)
    if st.sidebar.button("🗑 Hapus File Terpilih", type="secondary", use_container_width=True):
        os.remove(os.path.join(DB_DIR, file_to_delete))
        st.sidebar.warning(f"File '{file_to_delete}' telah dihapus.")
        st.rerun()
else:
    st.sidebar.info("Belum ada file database. Silakan unggah file CSV.")
st.sidebar.divider()
st.sidebar.header("🔍Filter Dashboard")
df_all = load_all_data()
kanal_opts = ["Semua"] + (sorted(df_all['kanal'].dropna().unique().tolist()) if not df_all.empty else [])
kat_opts = ["Semua"] + (sorted(df_all['kategori'].dropna().unique().tolist()) if not df_all.empty else [])
selected_kanal = st.sidebar.selectbox("Pilih Kanal:", kanal_opts)
selected_kat = st.sidebar.selectbox("Pilih Kategori:", kat_opts)
# ==========================================================
# JUDUL UTAMA & NAVIGASI TAB
# ==========================================================
st.title("Dashboard Penjualan Teh Ndheso Bulan Mei - Oktober 2026")

tab_kpi, tab_edit, tab_add = st.tabs([
    "📊Dashboard KPI & Grafik",
    "✏ Edit Data Lama",
    "➕ Tambah Data Baru"
])
# ==========================================================
# TAB 1: DASHBOARD KPI & 4 GRAFIK MATPLOTLIB
# ==========================================================
with tab_kpi:
    if df_all.empty:
        st.warning("Database masih kosong. Unggah file `data_transaksi (2).csv` melalui sidebar di sebelah kiri.")
    else:
        df = df_all.copy()
        if selected_kanal != "Semua":
            df = df[df['kanal'] == selected_kanal]
        if selected_kat != "Semua":
            df = df[df['kategori'] == selected_kat]
        if df.empty:
            st.info("Tidak ada data untuk kombinasi filter yang dipilih.")
        else:
            # Kartu KPI
            total_pendapatan = df['total_penjualan'].sum()
            total_laba = df['laba_bersih'].sum()
            margin_pct = (total_laba / total_pendapatan * 100) if total_pendapatan > 0 else 0
            total_qty = int(df['qty'].sum())
            total_transaksi = df['no_transaksi'].nunique()
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Total Pendapatan", f"Rp {total_pendapatan:,.0f}")
            c2.metric("Total Laba Bersih", f"Rp {total_laba:,.0f}", f"Margin {margin_pct:.1f}%")
            c3.metric("Total Terjual", f"{total_qty:,} pcs")
            c4.metric("Total Transaksi", f"{total_transaksi:,}")
            st.divider()
            # Setup Matplotlib 2x2 Grid
            plt.rcParams['axes.edgecolor'] = '#D1D5DB'
            plt.rcParams['axes.linewidth'] = 0.8
            fig, axes = plt.subplots(2, 2, figsize=(16, 11), dpi=110)
            fig.patch.set_facecolor('#F9FAFB')
            # 1. Top 10 Produk Pendapatan Tertinggi (Batang Horizontal)
            ax1 = axes[0, 0]
            ax1.set_facecolor('#FFFFFF')
            top10 = df.groupby('produk')['total_penjualan'].sum().sort_values(ascending=True).tail(10)
            colors_1 = ['#93C5FD'] * (len(top10) - 1) + ['#1D4ED8'] if len(top10) > 0 else []
            bars1 = ax1.barh(top10.index, top10.values, color=colors_1, height=0.65)
            ax1.set_title("1. Top 10 Produk dengan Pendapatan Tertinggi", fontsize=11, fontweight='bold', pad=10)
            ax1.set_xlabel("Pendapatan (Rp)", fontsize=9)
            ax1.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, p: f"{x/1e6:.0f} jt" if x >= 1e6 else f"{x
            ax1.grid(axis='x', linestyle='--', alpha=0.4)
            ax1.set_axisbelow(True)
            ax1.spines['top'].set_visible(False)
            ax1.spines['right'].set_visible(False)
            max_v1 = top10.max() if len(top10) > 0 else 1
            ax1.set_xlim(0, max_v1 * 1.28)
            for bar in bars1:
                w = bar.get_width()
                ax1.text(w + max_v1 * 0.015, bar.get_y() + bar.get_height()/2, fmt_rp(w),
                         va='center', ha='left', fontsize=8.5, fontweight='bold', color='#1F2937')
            # 2. Porsi Pendapatan per Kategori (Batang Horizontal Bertumpuk per Kanal)
            ax2 = axes[0, 1]
            ax2.set_facecolor('#FFFFFF')
            cat_kanal = df.pivot_table(index='kategori', columns='kanal', values='total_penjualan', aggfunc='sum', f
            cat_kanal['Total'] = cat_kanal.sum(axis=1)
            cat_kanal = cat_kanal.sort_values('Total', ascending=True)
            kanal_cols = [c for c in cat_kanal.columns if c != 'Total']
            palette = ['#0F766E', '#F59E0B', '#6366F1', '#EC4899', '#14B8A6']
            left_vals = np.zeros(len(cat_kanal))
            for idx, col in enumerate(kanal_cols):
                ax2.barh(cat_kanal.index, cat_kanal[col], left=left_vals,
                        label=col, color=palette[idx % len(palette)], height=0.6)
                left_vals += cat_kanal[col].values
            ax2.set_title("2. Porsi Pendapatan per Kategori (Bertumpuk per Kanal)", fontsize=11, fontweight='bold', 
            ax2.set_xlabel("Pendapatan (Rp)", fontsize=9)
            ax2.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, p: f"{x/1e6:.0f} jt" if x >= 1e6 else f"{x
            ax2.grid(axis='x', linestyle='--', alpha=0.4)
            ax2.set_axisbelow(True)
            ax2.spines['top'].set_visible(False)
            ax2.spines['right'].set_visible(False)
            ax2.legend(title="Kanal", loc='lower right', frameon=True, fontsize=8.5)
            max_v2 = cat_kanal['Total'].max() if len(cat_kanal) > 0 else 1
            ax2.set_xlim(0, max_v2 * 1.38)
            for i, (_, row) in enumerate(cat_kanal.iterrows()):
                pct = (row['Total'] / total_pendapatan * 100) if total_pendapatan > 0 else 0
                ax2.text(row['Total'] + max_v2 * 0.015, i, f"{fmt_rp(row['Total'])} ({pct:.1f}%)",
                         va='center', ha='left', fontsize=8.5, fontweight='bold', color='#1F2937')
            # 3. Tren Pendapatan Bulanan (Diagram Garis)
            ax3 = axes[1, 0]
            ax3.set_facecolor('#FFFFFF')
            monthly = df.dropna(subset=['tanggal_dt']).groupby('bulan')[['total_penjualan', 'laba_bersih']].sum().re
            x_pos = np.arange(len(monthly))
            ax3.plot(x_pos, monthly['total_penjualan'], marker='o', linewidth=2.5, color='#2563EB', label='Pendapata
            ax3.fill_between(x_pos, monthly['total_penjualan'], color='#2563EB', alpha=0.08)
            ax3.plot(x_pos, monthly['laba_bersih'], marker='s', linewidth=2.0, linestyle='--', color='#10B981', labe
            ax3.set_xticks(x_pos)
            ax3.set_xticklabels(monthly['bulan'])
            ax3.set_title("3. Tren Pendapatan & Laba Bersih Bulanan", fontsize=11, fontweight='bold', pad=10)
            ax3.set_xlabel("Bulan", fontsize=9)
            ax3.set_ylabel("Nilai (Rp)", fontsize=9)
            ax3.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, p: f"{x/1e6:.0f} jt" if x >= 1e6 else f"{x
            ax3.grid(True, linestyle='--', alpha=0.4)
            ax3.spines['top'].set_visible(False)
            ax3.spines['right'].set_visible(False)
            ax3.legend(loc='upper left', frameon=True, fontsize=8.5)
            max_v3 = monthly['total_penjualan'].max() if len(monthly) > 0 else 1
            ax3.set_ylim(0, max_v3 * 1.24)
            for idx, row in monthly.iterrows():
                ax3.annotate(
                    fmt_rp(row['total_penjualan']),
                    xy=(idx, row['total_penjualan']),
                    xytext=(0, 8), textcoords='offset points',
                    ha='center', va='bottom', fontsize=8.5, fontweight='bold', color='#1D4ED8',
                    bbox=dict(boxstyle='round,pad=0.15', fc='white', ec='none', alpha=0.8)
                )
            # 4. Produk Terlaris Menurut Kategori (Batang Horizontal)
            ax4 = axes[1, 1]
            ax4.set_facecolor('#FFFFFF')
            if selected_kat == "Semua":
                prod_cat = df.groupby(['kategori', 'produk'], as_index=False)['qty'].sum()
                best_cat = prod_cat.sort_values('qty', ascending=False).drop_duplicates('kategori')
                best_cat = best_cat.sort_values('qty', ascending=True)
                labels_4 = [f"{r['produk']}\n({r['kategori']})" for _, r in best_cat.iterrows()]
                vals_4 = best_cat['qty'].values
                title_4 = "4. Produk Terlaris (#1 Qty) per Kategori"
            else:
                top_in_cat = df.groupby('produk')['qty'].sum().sort_values(ascending=True).tail(10)
                labels_4 = top_in_cat.index.tolist()
                vals_4 = top_in_cat.values
                title_4 = f"4. Top Produk Terlaris - {selected_kat} (Qty)"
            colors_4 = ['#FDBA74'] * (len(vals_4) - 1) + ['#EA580C'] if len(vals_4) > 0 else []
            bars4 = ax4.barh(labels_4, vals_4, color=colors_4, height=0.65)
            ax4.set_title(title_4, fontsize=11, fontweight='bold', pad=10)
            ax4.set_xlabel("Jumlah Terjual (Qty)", fontsize=9)
            ax4.grid(axis='x', linestyle='--', alpha=0.4)
            ax4.set_axisbelow(True)
            ax4.spines['top'].set_visible(False)
            ax4.spines['right'].set_visible(False)
            max_v4 = max(vals_4) if len(vals_4) > 0 else 1
            ax4.set_xlim(0, max_v4 * 1.25)
            for bar in bars4:
                w = bar.get_width()
                ax4.text(w + max_v4 * 0.015, bar.get_y() + bar.get_height()/2, f"{int(w):,} pcs",
                         va='center', ha='left', fontsize=8.5, fontweight='bold', color='#1F2937')
            plt.tight_layout()
            st.pyplot(fig)
# ==========================================================
# TAB 2: EDIT DATA LAMA (DATA DASAR / FILE DATABASE)
# ==========================================================
with tab_edit:
    st.subheader("Edit Data Transaksi pada File Database")
    if not db_files:
        st.info("Belum ada file database yang tersedia untuk diedit.")
    else:
        target_edit_file = st.selectbox("Pilih file database yang ingin diedit:", db_files, key="edit_select")
        edit_path = os.path.join(DB_DIR, target_edit_file)
        df_edit = pd.read_csv(edit_path)
        st.caption("Klik dua kali pada sel untuk mengedit. Anda juga bisa menghapus baris atau menambah baris di bag
        edited_df = st.data_editor(
            df_edit,
            num_rows="dynamic",
            use_container_width=True,
            height=450
        )
        col_btn1, col_btn2 = st.columns([1, 1])
        with col_btn1:
            if st.button("💾 Simpan Perubahan ke Database", type="primary", use_container_width=True):
                # Hitung ulang kolom kalkulasi agar selalu konsisten
                for col in ['qty', 'harga_satuan', 'biaya_satuan']:
                    if col in edited_df.columns:
                        edited_df[col] = pd.to_numeric(edited_df[col], errors='coerce').fillna(0)
                if all(c in edited_df.columns for c in ['qty', 'harga_satuan', 'biaya_satuan']):
                    edited_df['total_penjualan'] = edited_df['qty'] * edited_df['harga_satuan']
                    edited_df['total_biaya'] = edited_df['qty'] * edited_df['biaya_satuan']
                    edited_df['margin_satuan'] = edited_df['harga_satuan'] - edited_df['biaya_satuan']
                    edited_df['laba_bersih'] = edited_df['total_penjualan'] - edited_df['total_biaya']
                edited_df.to_csv(edit_path, index=False)
                st.success(f"Perubahan berhasil disimpan ke '{target_edit_file}'! Grafik dashboard otomatis diperbar
                st.rerun()
        with col_btn2:
            csv_bytes = edited_df.to_csv(index=False).encode('utf-8')
            st.download_button(
                " ⬇ Unduh File CSV Hasil Edit",
                data=csv_bytes,
                file_name=target_edit_file,
                mime="text/csv",
                use_container_width=True
            )
# ==========================================================
# TAB 3: TAMBAH DATA TRANSAKSI BARU
# ==========================================================
with tab_add:
    st.subheader("Tambah Baris Data Transaksi Baru")
    target_options = db_files if db_files else ["data_transaksi_baru.csv"]
    target_save_file = st.selectbox("Simpan transaksi baru ke file:", target_options, key="add_select")
    existing_produk = sorted(df_all['produk'].dropna().unique().tolist()) if not df_all.empty else []
    existing_kat = sorted(df_all['kategori'].dropna().unique().tolist()) if not df_all.empty else ["Original"]
    existing_kanal = sorted(df_all['kanal'].dropna().unique().tolist()) if not df_all.empty else ["Langsung", "Shope
    with st.form("form_tambah_data", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        tgl_input = c1.date_input("Tanggal Transaksi", value=datetime.date(2026, 10, 31))
        no_trx = c2.text_input("No. Transaksi", placeholder="Contoh: OKT-999")
        kanal_in = c3.selectbox("Kanal Penjualan", existing_kanal)
        c4, c5, c6 = st.columns(3)
        produk_in = c4.text_input("Nama Produk", placeholder="Contoh: Teh Racik Original")
        kat_in = c5.selectbox("Kategori", existing_kat)
        musim_in = c6.text_input("Musim", value="ramai")
        c7, c8, c9 = st.columns(3)
        qty_in = c7.number_input("Qty Terjual", min_value=1, value=1, step=1)
        harga_in = c8.number_input("Harga Satuan (Rp)", min_value=0, value=5000, step=500)
        biaya_in = c9.number_input("Biaya Satuan (Rp)", min_value=0, value=3000, step=500)
        submitted = st.form_submit_button("➕ Tambahkan Transaksi", type="primary", use_container_width=True)
        if submitted:
            if not no_trx.strip() or not produk_in.strip():
               st.error("No. Transaksi dan Nama Produk wajib diisi.")
            else:
                total_penj = qty_in * harga_in
                total_biaya = qty_in * biaya_in
                margin_sat = harga_in - biaya_in
                laba_bersih = total_penj - total_biaya
                tgl_str = f"{tgl_input.day}/{tgl_input.month}/{tgl_input.year}"
                new_row = pd.DataFrame([{
                    'tanggal': tgl_str,
                    'no_transaksi': no_trx.strip(),
                    'produk': produk_in.strip(),
                    'kategori': kat_in,
                    'kanal': kanal_in,
                    'qty': int(qty_in),
                    'harga_satuan': int(harga_in),
                    'total_penjualan': int(total_penj),
                    'biaya_satuan': int(biaya_in),
                    'total_biaya': int(total_biaya),
                    'margin_satuan': int(margin_sat),
                    'laba_bersih': int(laba_bersih),
                    'musim': musim_in.strip()
                }])
                save_path = os.path.join(DB_DIR, target_save_file)
                if os.path.exists(save_path):
                    df_existing = pd.read_csv(save_path)
                    df_updated = pd.concat([df_existing, new_row], ignore_index=True)
                else:
                    df_updated = new_row
                df_updated.to_csv(save_path, index=False)
                st.success(f"Trransaksi **{no_trx}** ({produk_in}, Rp {total_penj:,.0f}) berhasil ditambahkan ke `{ta
                st.rerun()
