# Simulasi Penjadwalan dan Alokasi Armada Pembersihan Drainase

Simulasi berbasis algoritma sistem operasi untuk pembersihan drainase kota:

- **Penjadwalan titik drainase:** SJF (Shortest Job First), dibandingkan dengan FCFS.
- **Alokasi armada:** Worst-Fit, dibandingkan dengan First-Fit.
- **Anti-starvation:** SJF dengan aging (`prioritas = burst - k * lama_menunggu`) dan
  opsi prioritas job darurat.
- **Konfigurasi yang dibandingkan** (9 skenario): FCFS + First-Fit, SJF + Worst-Fit,
  SJF + Aging + Worst-Fit, SJF + Aging + Darurat + Worst-Fit.

Data bersifat **simulasi sintetis**, bukan data lapangan (lihat `docs/asumsi_dataset.md`).

## Kebutuhan

- Python 3.10 atau lebih baru
- Library: pandas, matplotlib (`requirements.txt`)

## Instalasi

```bash
python -m venv .venv
# Windows:  .venv\Scripts\activate
# Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

## Cara menjalankan

```bash
python scripts/generate_dataset.py   # (opsional) buat ulang dataset skenario
python main.py                       # jalankan semua skenario
python main.py --skenario ekstrem    # jalankan satu skenario
python eksperimen.py                 # eksperimen 30 seed + uji statistik
python eksperimen.py --seed 50       # jumlah seed bisa diubah
```

Keluaran ada di folder `hasil/`: `perbandingan.csv` dan grafik `.png` per metrik.
`eksperimen.py` menghasilkan `eksperimen_mentah.csv`, `eksperimen_ringkasan.csv`,
`eksperimen_uji.csv` (uji Wilcoxon dan t berpasangan, koreksi Holm), dan grafik
`eks_*.png` dengan error bar.

## Menjalankan tes

```bash
python -m unittest discover -s tests
```

Catatan: tes generator dataset menulis ulang `data/skenario/*.csv`. Karena seed tetap,
isinya identik dengan sebelumnya.

## Struktur proyek

| File / folder | Fungsi |
|---|---|
| `models.py` | Struktur data (Job, Armada, hasil) dan pembaca CSV |
| `scheduler.py` | `pilih_sjf`, `pilih_fcfs`, `buat_sjf_prioritas` (aging, darurat) |
| `allocator.py` | `worst_fit`, `first_fit` |
| `simulator.py` | Simulator event-driven |
| `metrics.py` | Waiting, turnaround, utilisasi, fragmentasi, kapasitas cadangan |
| `main.py` | Menjalankan semua skenario, menyimpan CSV dan grafik |
| `eksperimen.py` | Banyak seed, ringkasan, uji statistik berpasangan, grafik error bar |
| `scripts/generate_dataset.py` | Pembuat dataset skenario (seed tetap) |
| `data/` | Dataset contoh dan skenario |
| `docs/` | Asumsi dataset dan hitung manual |
| `tests/` | Tes unit |
