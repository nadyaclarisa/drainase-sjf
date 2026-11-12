# Simulasi Manual Penjadwalan dan Alokasi Armada Drainase

Dokumen ini menghitung manual dua konfigurasi, yaitu **SJF + Worst-Fit** dan **FCFS + First-Fit**, menggunakan dataset pada `data/jobs.csv` dan `data/armada.csv`.

## 1. Data

### 1.1 Job

| id | lokasi | arrival | burst | kebutuhan | darurat |
|---|---|---|---:|---:|---|
| J1 | Jl. Merdeka | 0 | 8 | 4 | False |
| J2 | Jl. Sudirman | 0 | 3 | 5 | False |
| J3 | Jl. Diponegoro | 1 | 2 | 4 | False |
| J4 | Jl. Ahmad Yani | 2 | 5 | 6 | False |
| J5 | Jl. Veteran | 3 | 1 | 10 | False |

### 1.2 Armada

| id | jenis | kapasitas |
|---|---|---:|
| A1 | truk vacuum | 10 |
| A2 | ekskavator kecil | 6 |
| A3 | kru manual | 4 |

Total kapasitas seluruh armada adalah 10 + 6 + 4 = 20 slot.

## 2. Aturan simulasi

- **Model shared slot:** satu armada boleh melayani beberapa job bersamaan selama total kebutuhan job aktif tidak melebihi kapasitas armada.
- Saat job selesai, kapasitas sebesar kebutuhan job tersebut dikembalikan ke armada.
- Pada waktu `t` yang sama, urutan pemrosesan adalah:
  1. job selesai melepas kapasitas,
  2. job baru masuk antrean,
  3. keputusan alokasi.
- **SJF ketat:** job dengan burst terkecil dipilih lebih dulu. Jika job tersebut belum muat, simulasi menunggu; tidak melompat ke job lain.
- Tidak ada preemption, pemecahan job ke beberapa armada, atau pemindahan job antar-armada.
- Tie-break yang dipakai:
  - SJF: burst terkecil, lalu arrival terkecil, lalu id terkecil.
  - FCFS: arrival terkecil, lalu id terkecil.
  - Worst-Fit: sisa kapasitas terbesar, lalu id armada terkecil.
  - First-Fit: urutan armada A1, A2, A3.
- Semua job memiliki `darurat = False`, sehingga tidak ada prioritas khusus.
- Durasi simulasi adalah waktu selesai job terakhir, yaitu 9 menit.

## 3. Notasi

- `J(burst, kebutuhan)`, misalnya `J2(3,5)` berarti burst 3 menit dan kebutuhan 5 slot.
- `w` adalah waiting time: `start - arrival`.
- `t` adalah turnaround time: `finish - arrival`.
- Sisa kapasitas ditulis dalam urutan A1 / A2 / A3.

## 4. SJF + Worst-Fit

### 4.1 Langkah demi langkah

| Waktu | Kejadian | Antrean sebelum keputusan | Job dipilih | Armada | Sisa A1 | Sisa A2 | Sisa A3 |
|---:|---|---|---|---|---:|---:|---:|
| 0 | J1 dan J2 datang | J1(8,4), J2(3,5) | J2 | A1 | 5 | 6 | 4 |
| 0 | Alokasi berikutnya | J1(8,4) | J1 | A2 | 5 | 2 | 4 |
| 1 | J3 datang | J3(2,4) | J3 | A1 | 1 | 2 | 4 |
| 2 | J4 datang | J4(5,6) | — | — | 1 | 2 | 4 |
| 3 | J2 dan J3 selesai; J5 datang | J4(5,6), J5(1,10) | J5 | A1 | 0 | 2 | 4 |
| 3 | Alokasi berikutnya | J4(5,6) | — | — | 0 | 2 | 4 |
| 4 | J5 selesai | J4(5,6) | J4 | A1 | 4 | 2 | 4 |
| 8 | J1 selesai | kosong | — | — | 4 | 6 | 4 |
| 9 | J4 selesai | kosong | — | — | 10 | 6 | 4 |

Penjelasan keputusan penting:

- Pada `t = 0`, J2 dipilih sebelum J1 karena burst J2 = 3 lebih kecil dari burst J1 = 8. Worst-Fit memilih A1 (sisa 10) untuk J2, lalu A2 (sisa 6) untuk J1.
- Pada `t = 1`, J3 membutuhkan 4 slot. A1 bersisa 5 dan A3 bersisa 4; Worst-Fit memilih A1 karena sisanya lebih besar.
- Pada `t = 2`, J4 membutuhkan 6 slot, tetapi sisa terbesar hanya 4 slot. Sesuai SJF ketat, J4 menunggu.
- Pada `t = 3`, J2 dan J3 selesai. A1 yang bersisa 1 menerima kembali 5 + 4 = 9 slot sehingga menjadi 10. J5 membutuhkan tepat 10 slot dan dipilih karena burst-nya 1, lebih kecil dari burst J4 = 5. A1 terisi penuh oleh J5.
- Pada `t = 4`, J5 selesai dan melepas 10 slot. J4 kemudian mulai di A1 dan selesai pada `t = 9`.
- Pada `t = 8`, J1 selesai dan melepas 4 slot; A2 kembali bersisa 6.

### 4.2 Metrik SJF + Worst-Fit

| Job | Arrival | Start | Finish | Waiting (w) | Turnaround (t) |
|---|---:|---:|---:|---:|---:|
| J1 | 0 | 0 | 8 | 0 | 8 |
| J2 | 0 | 0 | 3 | 0 | 3 |
| J3 | 1 | 1 | 3 | 0 | 2 |
| J4 | 2 | 4 | 9 | 2 | 7 |
| J5 | 3 | 3 | 4 | 0 | 1 |
| **Total** | | | | **2** | **21** |
| **Rata-rata** | | | | **2 / 5 = 0.4** | **21 / 5 = 4.2** |

## 5. FCFS + First-Fit

### 5.1 Langkah demi langkah

| Waktu | Kejadian | Antrean sebelum keputusan | Job dipilih | Armada | Sisa A1 | Sisa A2 | Sisa A3 |
|---:|---|---|---|---|---:|---:|---:|
| 0 | J1 dan J2 datang | J1(8,4), J2(3,5) | J1 | A1 | 6 | 6 | 4 |
| 0 | Alokasi berikutnya | J2(3,5) | J2 | A1 | 1 | 6 | 4 |
| 1 | J3 datang | J3(2,4) | J3 | A2 | 1 | 2 | 4 |
| 2 | J4 datang | J4(5,6) | — | — | 1 | 2 | 4 |
| 3 | J2 dan J3 selesai; J5 datang | J4(5,6), J5(1,10) | J4 | A1 | 0 | 6 | 4 |
| 3 | Alokasi berikutnya | J5(1,10) | — | — | 0 | 6 | 4 |
| 8 | J1 dan J4 selesai | J5(1,10) | J5 | A1 | 0 | 6 | 4 |
| 9 | J5 selesai | kosong | — | — | 10 | 6 | 4 |

Penjelasan keputusan penting:

- Pada `t = 0`, J1 dan J2 sama-sama memiliki arrival 0. Tie-break id memilih J1 lebih dulu. First-Fit menempatkan J1 di A1 (sisa 6), lalu J2 juga di A1 karena sisa 6 masih cukup untuk kebutuhan 5; A1 bersisa 1.
- Pada `t = 1`, J3 membutuhkan 4 slot. A1 hanya bersisa 1, sehingga First-Fit memilih A2 yang bersisa 6.
- Pada `t = 2`, J4 membutuhkan 6 slot, tetapi belum ada armada yang cukup. J4 menunggu.
- Pada `t = 3`, J2 dan J3 selesai. A1 menerima kembali 5 slot sehingga bersisa 6, dan A2 menerima kembali 4 slot sehingga bersisa 6. J4 sudah menunggu sejak `t = 2`, sedangkan J5 baru datang pada `t = 3`; FCFS memilih J4 lebih dulu. J4 menempati A1 dan menghabiskannya.
- J5 membutuhkan 10 slot dan belum muat, sehingga menunggu.
- Pada `t = 8`, J1 dan J4 selesai bersamaan. A1 menerima kembali 4 + 6 = 10 slot. J5 kemudian mulai di A1 dan selesai pada `t = 9`.

### 5.2 Metrik FCFS + First-Fit

| Job | Arrival | Start | Finish | Waiting (w) | Turnaround (t) |
|---|---:|---:|---:|---:|---:|
| J1 | 0 | 0 | 8 | 0 | 8 |
| J2 | 0 | 0 | 3 | 0 | 3 |
| J3 | 1 | 1 | 3 | 0 | 2 |
| J4 | 2 | 3 | 8 | 1 | 6 |
| J5 | 3 | 8 | 9 | 5 | 6 |
| **Total** | | | | **6** | **25** |
| **Rata-rata** | | | | **6 / 5 = 1.2** | **25 / 5 = 5.0** |

## 6. Utilisasi

Total kerja yang dikerjakan adalah jumlah `kebutuhan × burst` untuk semua job:

| Job | Kebutuhan | Burst | Kebutuhan × burst |
|---|---:|---:|---:|
| J1 | 4 | 8 | 32 |
| J2 | 5 | 3 | 15 |
| J3 | 4 | 2 | 8 |
| J4 | 6 | 5 | 30 |
| J5 | 10 | 1 | 10 |
| **Total** | | | **95 slot-menit** |

- Total kapasitas = 10 + 6 + 4 = 20 slot.
- Durasi simulasi = 9 menit.
- Utilisasi = 95 / (20 × 9) = 95 / 180 = 0.527777... = **52.78%**.

Kedua konfigurasi melayani semua job dan memiliki durasi 9 menit, sehingga utilisasinya sama: **95/180 = 52.78%**.

## 7. Perbandingan dengan nilai acuan

### 7.1 Nilai per job

| Job | Acuan SJF (w/t) | Hasil SJF (w/t) | Acuan FCFS (w/t) | Hasil FCFS (w/t) | Status |
|---|---|---|---|---|---|
| J1 | 0/8 | 0/8 | 0/8 | 0/8 | Cocok |
| J2 | 0/3 | 0/3 | 0/3 | 0/3 | Cocok |
| J3 | 0/2 | 0/2 | 0/2 | 0/2 | Cocok |
| J4 | 2/7 | 2/7 | 1/6 | 1/6 | Cocok |
| J5 | 0/1 | 0/1 | 5/6 | 5/6 | Cocok |

### 7.2 Rata-rata dan utilisasi

| Item | Nilai acuan | Hasil manual | Status |
|---|---|---|---|
| SJF avg waiting | 0.4 | 0.4 | Cocok |
| SJF avg turnaround | 4.2 | 4.2 | Cocok |
| FCFS avg waiting | 1.2 | 1.2 | Cocok |
| FCFS avg turnaround | 5.0 | 5.0 | Cocok |
| Utilisasi | 95/180 = 52.78% | 95/180 = 52.78% | Cocok |

## 8. Kesimpulan

Semua nilai per job, rata-rata waiting time, rata-rata turnaround time, dan utilisasi sesuai dengan nilai acuan. **Tidak ada selisih** yang perlu dilaporkan. Dataset dan nilai acuan tidak diubah.
