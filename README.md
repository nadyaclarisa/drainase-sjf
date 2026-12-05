# Simulasi Penjadwalan dan Alokasi Armada Pembersihan Drainase

Simulasi berbasis algoritma sistem operasi untuk pembersihan drainase kota:

- **Penjadwalan titik drainase:** SJF (Shortest Job First), dibandingkan dengan FCFS.
- **Alokasi armada:** Worst-Fit, dibandingkan dengan First-Fit.
- **Anti-starvation:** SJF dengan aging (`prioritas = burst - k * lama_menunggu`) dan
  opsi prioritas job darurat.
- **Konfigurasi utama yang dibandingkan:** FCFS + First-Fit, SJF + Worst-Fit,
  SJF + Aging + Worst-Fit, SJF + Aging + Darurat + Worst-Fit.

Data bersifat **simulasi sintetis**, bukan data lapangan (lihat `docs/asumsi_dataset.md`).

## Kebutuhan

- Python 3.10 atau lebih baru
- Library: pandas, matplotlib, scipy (`requirements.txt`)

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
python sensitivitas_k.py             # sensitivitas koefisien aging k (Tabel 4.7)
python perbandingan_antar_k.py      # perbandingan berpasangan antar nilai k (koreksi Holm)
python sensitivitas_abg.py          # sensitivitas koefisien alpha/beta/gamma
python galat_estimasi.py             # ketahanan SJF terhadap galat estimasi durasi
python perbandingan_best_fit.py      # perbandingan First-Fit, Worst-Fit, Best-Fit
```

Keluaran ada di folder `hasil/`: `perbandingan.csv` dan grafik `.png` per metrik.
`eksperimen.py` menghasilkan `eksperimen_mentah.csv`, `eksperimen_ringkasan.csv`,
`eksperimen_uji.csv` (uji Wilcoxon dan t berpasangan, koreksi Holm), dan grafik
`eks_*.png` dengan error bar. Skrip analisis tambahan menghasilkan CSV
`sensitivitas_*`, `galat_estimasi_*`, `antar_k_*`, dan `best_fit_*` di folder `hasil/`.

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
| `sensitivitas_k.py` | Sensitivitas koefisien aging `k` |
| `perbandingan_antar_k.py` | Perbandingan berpasangan antar nilai `k` dan prioritas darurat |
| `sensitivitas_abg.py` | Sensitivitas koefisien estimasi durasi `alpha,beta,gamma` |
| `galat_estimasi.py` | Ketahanan SJF terhadap galat estimasi durasi |
| `perbandingan_best_fit.py` | Perbandingan alokator First-Fit, Worst-Fit, Best-Fit |
| `scripts/generate_dataset.py` | Pembuat dataset skenario (seed tetap) |
| `data/` | Dataset contoh dan skenario |
| `docs/` | Asumsi dataset dan hitung manual |
| `tests/` | Tes unit |
