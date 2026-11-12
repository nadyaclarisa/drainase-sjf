# Asumsi Dataset Skenario Simulasi Drainase

Dokumen ini menjelaskan distribusi parameter tiap skenario yang dihasilkan oleh
`scripts/generate_dataset.py`, alasan pemilihannya, dan keterbatasan data sebagai
data simulasi.

## 1. Skenario dan distribusi parameter

Semua file dihasilkan dengan `random.Random(seed)` menggunakan seed tetap per
skenario. Semua nilai adalah bilangan bulat, dibulatkan, dan minimal 1.

| Skenario | Jumlah job | Arrival | Burst (menit, dari rumus) | Kebutuhan | Armada | Kapasitas armada | Catatan |
|---|---:|---:|---:|---:|---:|---:|---|
| ringan | 10 | 0-5 | 2-4 | 1-6 | 3-5 | 8-12 | Beban ringan, kapasitas lebih dari cukup. |
| berat | 100 | 0-50 | 3-11 | 1-8 | 5-8 | 10-15 | Beban berat untuk menguji skalabilitas simulasi. |
| kapasitas_terbatas | 50 | 0-30 | 4-11 | 1-6 (kecuali 2-3 job) | 2-3 | 4-6 | Armada sedikit dan kecil. 2-3 job sengaja memiliki kebutuhan 7-10 sehingga tidak terlayani. |
| darurat | 30 + 3-5 darurat | 0-20 | 2-5 | 1-6 | 4 | 6-10 | Job darurat (`darurat=True`) datang di t=10-15. |
| darurat_padat | 60 + 5 darurat | 0-20 | 2-11 | 1-6 | 2 | 6-8 | Beban padat (armada sedikit); 5 job darurat datang di t=10-15. Dipakai untuk menguji prioritas darurat. |
| ekstrem | 60 | 0-20 | 2-3 atau 20-31 | 1-6 | 3 | 8-12 | Sekitar 75% burst besar, 25% burst kecil; worst-case SJF dengan antrean panjang. |
| sensitivitias_1 | 100 | perturb ±20% | koefisien ±20% | perturb ±20% | 5-8 | perturb ±20% | Varian 'berat', seed 6. |
| sensitivitias_2 | 100 | perturb ±20% | koefisien ±20% | perturb ±20% | 5-8 | perturb ±20% | Varian 'berat', seed 7. |
| sensitivitias_3 | 100 | perturb ±20% | koefisien ±20% | perturb ±20% | 5-8 | perturb ±20% | Varian 'berat', seed 8. |

### 1.1 Kolom jobs.csv

- `id`: `J1`, `J2`, ... (job biasa) atau `D1`, `D2`, ... (job darurat).
- `lokasi`: dipilih secara acak dari daftar 10 jalan kota.
- `arrival`: waktu kedatangan dalam menit.
- `volume`: volume sedimen (m3).
- `panjang`: panjang saluran (m).
- `akses`: faktor kesulitan akses lokasi (1 = mudah, 2 = sedang, 3 = sulit).
- `burst`: durasi pembersihan dalam menit, dihitung dari rumus pada bagian 1.2.
- `kebutuhan`: jumlah slot kapasitas armada yang dibutuhkan.
- `darurat`: `False` untuk job biasa, `True` untuk job darurat.

### 1.2 Kolom armada.csv

- `id`: `A1`, `A2`, ...
- `jenis`: dipilih dari `truk vacuum`, `ekskavator kecil`, `kru manual`, `truk tong`, `sapu jalan`.
- `kapasitas`: jumlah slot kerja armada.

### 1.2 Rumus estimasi burst time

```
burst = round(ALPHA * volume + BETA * panjang + GAMMA * akses)    (minimal 1 menit)
ALPHA = 0,3 menit per m3 sedimen
BETA  = 0,05 menit per meter saluran
GAMMA = 1,0 menit per tingkat kesulitan akses
```

Contoh: volume 10 m3, panjang 40 m, akses 2 → 0,3*10 + 0,05*40 + 1*2 = 7 menit.

ALPHA, BETA, dan GAMMA adalah **asumsi model**, dipilih agar rentang burst
sebanding dengan rancangan awal (sekitar 2-12 menit untuk beban normal; sekitar
20-32 menit untuk job besar pada skenario ekstrem). Nilainya belum dikalibrasi
dengan data lapangan. Skenario `sensitivitias_*` memperturbasi ketiga koefisien
sebesar +-20% per varian untuk menguji kepekaan hasil terhadap asumsi ini.

## 2. Alasan pemilihan parameter

- **Kapasitas cukup (ringan/berat):** memastikan sebagian besar job dapat dilayani, sehingga metrik waiting time dan turnaround time dominan daripada jumlah job tidak terlayani.
- **Kapasitas terbatas:** memaksa antrean menempel dan menghasilkan job tidak terlayani, berguna untuk menguji `max_waiting` sebagai indikator starvation.
- **Job darurat:** menguji dynamic arrival (job yang datang setelah simulasi dimulai).
- **Darurat padat:** menguji prioritas darurat saat antrean benar-benar menumpuk; pada skenario `darurat` biasa antrean hampir kosong sehingga prioritas tidak terlihat dampaknya.
- **Worst-case SJF:** banyak job burst besar dengan sedikit burst kecil memungkinkan pengamatan efek penjadwalan SJF terhadap job kecil yang datang lewat.
- **Sensitivitas:** perturbasi ±20% pada burst dan kapasitas menguji seberapa sensitif hasil metrik terhadap variasi input, dengan seed berbeda agar variasi independen.
- **Semua kebutuhan <= kapasitas terbesar:** berlaku untuk semua skenario kecuali 2-3 job sengaja di `kapasitas_terbatas`, sehingga skenario lain tidak memiliki job yang structurally tidak dapat dilayani.

## 3. Status data dan batasan penelitian

Semua data di sini adalah **data simulasi sintetik**, bukan data lapangan dari
dinasi pembersihan drainase nyata. Oleh karena itu:

- Nilai `arrival`, `burst`, `kebutuhan`, dan `kapasitas` adalah asumsi model,
  bukan ukuran aktual di lapangan.
- Hasil simulasi yang dihasilkan memiliki batasan sebagaimana model yang
  mendasarinya (misalnya model shared slot, tidak ada preemption, dan
  tie-break deterministik).
- Dataset ini ditujukan untuk menguji keabsahan logika simulator dan metrik,
  bukan untuk pengambilan keputusan operasional tanpa validasi data lapangan.
