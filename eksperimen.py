"""Eksperimen banyak seed + uji statistik untuk perbandingan konfigurasi.

Untuk tiap skenario, dataset dibangkitkan ulang dengan N seed berbeda (di
memori, tanpa menulis CSV), lalu semua konfigurasi di main.KONFIGURASI
dijalankan pada dataset yang sama. Konfigurasi dibandingkan secara
berpasangan (paired) per seed memakai uji Wilcoxon signed-rank dan uji t
berpasangan, dengan koreksi Holm untuk perbandingan berganda.

Keluaran di hasil/:
    eksperimen_mentah.csv     metrik per skenario, konfigurasi, dan seed
    eksperimen_ringkasan.csv  rata-rata dan simpangan baku per skenario/konfigurasi
    eksperimen_uji.csv        hasil uji statistik berpasangan
    eks_<metrik>.png          grafik batang dengan error bar (simpangan baku)

Pemakaian:
    python eksperimen.py                 # 30 seed
    python eksperimen.py --seed 50       # 50 seed
"""

from __future__ import annotations

import argparse
import math
import random
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent / "scripts"))

from allocator import first_fit, worst_fit  # noqa: E402
from generate_dataset import JOBS_HEADER, SCENARIOS  # noqa: E402
from main import KONFIGURASI  # noqa: E402
from metrics import hitung_metrik  # noqa: E402
from models import Armada, Job  # noqa: E402
from scheduler import pilih_fcfs, pilih_sjf  # noqa: E402
from simulator import simulasikan  # noqa: E402

# Konfigurasi ablasi: memisahkan efek penjadwal dari efek alokator.
KONFIGURASI_ABLASI = [
    ("FCFS + Worst-Fit", pilih_fcfs, worst_fit),
    ("SJF + First-Fit", pilih_sjf, first_fit),
]
KONFIGURASI_EKSPERIMEN = KONFIGURASI + KONFIGURASI_ABLASI
NAMA_KONFIGURASI_UTAMA = [nama for nama, _, _ in KONFIGURASI]

HASIL_DIR = Path(__file__).resolve().parent / "hasil"

# Skenario dasar. Skenario sensitivitas tidak dipakai di sini karena
# eksperimen banyak seed sudah memvariasikan data secara acak.
SKENARIO_EKSPERIMEN = [
    "ringan",
    "berat",
    "kapasitas_terbatas",
    "darurat",
    "darurat_padat",
    "ekstrem",
]

SEED_AWAL = 1000  # terpisah dari seed tetap 1-9 pada generate_dataset.py
ALPHA_UJI = 0.05

METRIK = [
    "avg_waiting",
    "avg_turnaround",
    "max_waiting",
    "avg_waiting_darurat",
    "utilisasi",
    "fragmentasi",
    "kapasitas_cadangan",
    "jumlah_tidak_terlayani",
]

METRIK_GRAFIK = [
    "avg_waiting",
    "max_waiting",
    "avg_waiting_darurat",
    "fragmentasi",
    "kapasitas_cadangan",
]

# (label, konfigurasi A, konfigurasi B, metrik yang diuji). Selisih = A - B.
PERBANDINGAN = [
    (
        "SJF+WF vs FCFS+FF",
        "SJF + Worst-Fit",
        "FCFS + First-Fit",
        [
            "avg_waiting",
            "avg_turnaround",
            "max_waiting",
            "utilisasi",
            "fragmentasi",
            "kapasitas_cadangan",
            "jumlah_tidak_terlayani",
            "avg_waiting_darurat",
        ],
    ),
    (
        "Aging vs SJF murni",
        "SJF + Aging + Worst-Fit",
        "SJF + Worst-Fit",
        ["avg_waiting", "max_waiting"],
    ),
    (
        "Worst-Fit vs First-Fit (jadwal FCFS)",
        "FCFS + Worst-Fit",
        "FCFS + First-Fit",
        ["fragmentasi", "kapasitas_cadangan", "utilisasi", "avg_waiting"],
    ),
    (
        "Worst-Fit vs First-Fit (jadwal SJF)",
        "SJF + Worst-Fit",
        "SJF + First-Fit",
        ["fragmentasi", "kapasitas_cadangan", "utilisasi", "avg_waiting"],
    ),
    (
        "SJF vs FCFS (alokator Worst-Fit)",
        "SJF + Worst-Fit",
        "FCFS + Worst-Fit",
        ["avg_waiting", "max_waiting"],
    ),
    (
        "Aging+Darurat vs Aging",
        "SJF + Aging + Darurat + Worst-Fit",
        "SJF + Aging + Worst-Fit",
        ["avg_waiting_darurat", "avg_waiting", "max_waiting"],
    ),
]


def bangun_dataset(
    nama: str, seed: int
) -> tuple[list[Job], list[Armada]]:
    """Bangkitkan satu dataset skenario ``nama`` dengan seed tertentu."""
    fungsi = SCENARIOS[nama][1]
    baris_jobs, baris_armada = fungsi(random.Random(seed))
    jobs = []
    for baris in baris_jobs:
        d = dict(zip(JOBS_HEADER, baris))
        jobs.append(
            Job(
                id=d["id"],
                lokasi=d["lokasi"],
                arrival=int(d["arrival"]),
                burst=int(d["burst"]),
                kebutuhan=int(d["kebutuhan"]),
                darurat=str(d["darurat"]) == "True",
            )
        )
    armada = [Armada(b[0], b[1], int(b[2])) for b in baris_armada]
    armada.sort(key=lambda a: a.id)
    return jobs, armada


def jalankan_eksperimen(n_seed: int = 30) -> pd.DataFrame:
    """Jalankan semua skenario x seed x konfigurasi; kembalikan tabel mentah."""
    baris = []
    for nama in SKENARIO_EKSPERIMEN:
        for i in range(n_seed):
            seed = SEED_AWAL + i
            jobs, armada = bangun_dataset(nama, seed)
            for nama_konf, fungsi_jadwal, fungsi_alokasi in KONFIGURASI_EKSPERIMEN:
                hasil = simulasikan(jobs, armada, fungsi_jadwal, fungsi_alokasi)
                metrik = hitung_metrik(hasil, jobs, armada)
                baris.append(
                    {
                        "skenario": nama,
                        "seed": seed,
                        "konfigurasi": nama_konf,
                        **metrik,
                    }
                )
    return pd.DataFrame(baris)


def ringkas(mentah: pd.DataFrame) -> pd.DataFrame:
    """Rata-rata dan simpangan baku tiap metrik per skenario dan konfigurasi."""
    urutan_konf = list(dict.fromkeys(mentah["konfigurasi"]))
    kolom = []
    for m in METRIK:
        kolom += [f"{m}_mean", f"{m}_std"]
    baris = []
    for (skenario, konf), grup in mentah.groupby(
        ["skenario", "konfigurasi"], sort=False
    ):
        isi = {"skenario": skenario, "konfigurasi": konf, "n": len(grup)}
        for m in METRIK:
            isi[f"{m}_mean"] = grup[m].mean()
            isi[f"{m}_std"] = grup[m].std(ddof=1)
        baris.append(isi)
    df = pd.DataFrame(baris)
    df["_k"] = df["konfigurasi"].map({k: i for i, k in enumerate(urutan_konf)})
    df["_s"] = df["skenario"].map(
        {s: i for i, s in enumerate(SKENARIO_EKSPERIMEN)}
    )
    return df.sort_values(["_s", "_k"]).drop(columns=["_s", "_k"])


def uji_berpasangan(a: list[float], b: list[float]) -> dict:
    """Uji Wilcoxon dan t berpasangan untuk selisih a - b (per seed).

    Jika semua selisih nol, kedua p-value = 1. Jika selisih konstan bukan
    nol (variansi nol), p-value = 0.
    """
    selisih = [x - y for x, y in zip(a, b)]
    n = len(selisih)
    rata = sum(selisih) / n if n else float("nan")
    if n < 2:
        return {
            "n": n,
            "selisih_rata": rata,
            "dz": float("nan"),
            "p_wilcoxon": float("nan"),
            "p_t": float("nan"),
        }
    sd = pd.Series(selisih).std(ddof=1)
    if all(abs(d) < 1e-12 for d in selisih):
        return {
            "n": n,
            "selisih_rata": 0.0,
            "dz": 0.0,
            "p_wilcoxon": 1.0,
            "p_t": 1.0,
        }
    if sd < 1e-12:
        p_t = 0.0
    else:
        p_t = float(stats.ttest_rel(a, b).pvalue)
    p_w = float(stats.wilcoxon(a, b).pvalue)
    dz = rata / sd if sd >= 1e-12 else float("inf")
    return {
        "n": n,
        "selisih_rata": rata,
        "dz": dz,
        "p_wilcoxon": p_w,
        "p_t": p_t,
    }


def koreksi_holm(p_values: list[float]) -> list[float]:
    """Koreksi Holm-Bonferroni; p NaN dibiarkan NaN."""
    idx = [i for i, p in enumerate(p_values) if not math.isnan(p)]
    urut = sorted(idx, key=lambda i: p_values[i])
    m = len(urut)
    hasil = [float("nan")] * len(p_values)
    maks = 0.0
    for rank, i in enumerate(urut):
        adj = min(1.0, (m - rank) * p_values[i])
        maks = max(maks, adj)
        hasil[i] = maks
    return hasil


def jalankan_uji(mentah: pd.DataFrame) -> pd.DataFrame:
    """Semua perbandingan berpasangan per skenario dan metrik."""
    baris = []
    for label, konf_a, konf_b, daftar_metrik in PERBANDINGAN:
        for skenario in SKENARIO_EKSPERIMEN:
            sub = mentah[mentah["skenario"] == skenario]
            a = sub[sub["konfigurasi"] == konf_a].set_index("seed")
            b = sub[sub["konfigurasi"] == konf_b].set_index("seed")
            for metrik in daftar_metrik:
                pasangan = pd.concat([a[metrik], b[metrik]], axis=1).dropna()
                if pasangan.empty:
                    continue
                hasil = uji_berpasangan(
                    pasangan.iloc[:, 0].tolist(), pasangan.iloc[:, 1].tolist()
                )
                baris.append(
                    {
                        "perbandingan": label,
                        "skenario": skenario,
                        "metrik": metrik,
                        "rata_A": pasangan.iloc[:, 0].mean(),
                        "rata_B": pasangan.iloc[:, 1].mean(),
                        **hasil,
                    }
                )
    df = pd.DataFrame(baris)
    df["p_wilcoxon_holm"] = koreksi_holm(df["p_wilcoxon"].tolist())
    df["signifikan"] = df["p_wilcoxon_holm"] < ALPHA_UJI
    df["arah"] = df.apply(_arah, axis=1)
    return df


def _arah(baris: pd.Series) -> str:
    if not baris["signifikan"]:
        return "tidak berbeda signifikan"
    return "A lebih rendah" if baris["selisih_rata"] < 0 else "A lebih tinggi"


def buat_grafik(ringkasan: pd.DataFrame) -> None:
    """Grafik batang rata-rata dengan error bar simpangan baku."""
    HASIL_DIR.mkdir(parents=True, exist_ok=True)
    skenario = [s for s in SKENARIO_EKSPERIMEN if s in set(ringkasan["skenario"])]
    konfigurasi = [
        k for k in NAMA_KONFIGURASI_UTAMA if k in set(ringkasan["konfigurasi"])
    ]
    lebar = 0.8 / len(konfigurasi)
    for metrik in METRIK_GRAFIK:
        fig, ax = plt.subplots(figsize=(10, 5))
        for i, konf in enumerate(konfigurasi):
            rata, galat = [], []
            for s in skenario:
                baris = ringkasan[
                    (ringkasan["skenario"] == s)
                    & (ringkasan["konfigurasi"] == konf)
                ]
                rata.append(float(baris[f"{metrik}_mean"].iloc[0]))
                galat.append(float(baris[f"{metrik}_std"].iloc[0]))
            geser = (i - (len(konfigurasi) - 1) / 2) * lebar
            ax.bar(
                [p + geser for p in range(len(skenario))],
                rata,
                width=lebar,
                yerr=galat,
                capsize=2,
                label=konf,
            )
        ax.set_title(f"{metrik} (rata-rata ± simpangan baku, banyak seed)")
        ax.set_xlabel("Skenario")
        ax.set_ylabel(metrik)
        ax.set_xticks(range(len(skenario)))
        ax.set_xticklabels(skenario, rotation=30, ha="right")
        ax.legend(title="Konfigurasi", fontsize=8)
        fig.tight_layout()
        fig.savefig(HASIL_DIR / f"eks_{metrik}.png", dpi=200)
        plt.close(fig)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Eksperimen banyak seed dan uji statistik."
    )
    parser.add_argument(
        "--seed", type=int, default=30, help="Jumlah seed per skenario (default 30)."
    )
    argumen = parser.parse_args(argv)
    if argumen.seed < 2:
        parser.error("--seed minimal 2 agar uji statistik bisa dihitung.")

    mentah = jalankan_eksperimen(argumen.seed)
    ringkasan = ringkas(mentah)
    uji = jalankan_uji(mentah)

    HASIL_DIR.mkdir(parents=True, exist_ok=True)
    mentah.to_csv(HASIL_DIR / "eksperimen_mentah.csv", index=False)
    ringkasan.to_csv(HASIL_DIR / "eksperimen_ringkasan.csv", index=False)
    uji.to_csv(HASIL_DIR / "eksperimen_uji.csv", index=False)
    buat_grafik(ringkasan)

    pd.set_option("display.width", 200)
    tampil = uji[uji["metrik"].isin(["avg_waiting", "max_waiting", "avg_waiting_darurat"])]
    print(
        tampil[
            [
                "perbandingan",
                "skenario",
                "metrik",
                "rata_A",
                "rata_B",
                "p_wilcoxon_holm",
                "arah",
            ]
        ].to_string(index=False, float_format=lambda x: f"{x:.3f}")
    )
    print(f"\nSeed per skenario: {argumen.seed}. Hasil lengkap di folder hasil/.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
