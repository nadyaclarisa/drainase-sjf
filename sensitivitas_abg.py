"""Uji sensitivitas koefisien estimasi durasi (alpha, beta, gamma).

Durasi job = pembulatan(alpha * volume + beta * panjang + gamma * akses),
minimal 1 menit. Skrip ini memvariasikan koefisien sebesar +-20% (satu per
satu, lalu ketiganya bersamaan), membangkitkan ulang durasi dari volume,
panjang, dan akses pada dataset yang sama, lalu membandingkan SJF dengan FCFS.
Seed, skenario, dan prosedur uji sama dengan eksperimen.py (Wilcoxon
berpasangan, koreksi Holm atas seluruh uji pada skrip ini).

Keluaran di hasil/:
    sensitivitas_abg_mentah.csv     metrik per varian, skenario, konfigurasi, seed
    sensitivitas_abg_ringkasan.csv  rata-rata dan reduksi waktu tunggu SJF vs FCFS
    sensitivitas_abg_uji.csv        hasil uji statistik berpasangan

Pemakaian:
    python sensitivitas_abg.py
    python sensitivitas_abg.py --seed 50
"""

from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent / "scripts"))

from allocator import first_fit, worst_fit  # noqa: E402
from eksperimen import (  # noqa: E402
    ALPHA_UJI,
    SEED_AWAL,
    SKENARIO_EKSPERIMEN,
    koreksi_holm,
    uji_berpasangan,
)
from generate_dataset import (  # noqa: E402
    ALPHA,
    BETA,
    GAMMA,
    JOBS_HEADER,
    SCENARIOS,
    hitung_burst,
)
from main import K_AGING  # noqa: E402
from metrics import hitung_metrik  # noqa: E402
from models import Armada, Job  # noqa: E402
from scheduler import buat_sjf_prioritas, pilih_fcfs, pilih_sjf  # noqa: E402
from simulator import simulasikan  # noqa: E402

HASIL_DIR = Path(__file__).resolve().parent / "hasil"
PERUBAHAN = 0.20

# (nama varian, pengali alpha, pengali beta, pengali gamma)
VARIAN = [
    ("dasar", 1.0, 1.0, 1.0),
    ("alpha -20%", 1 - PERUBAHAN, 1.0, 1.0),
    ("alpha +20%", 1 + PERUBAHAN, 1.0, 1.0),
    ("beta -20%", 1.0, 1 - PERUBAHAN, 1.0),
    ("beta +20%", 1.0, 1 + PERUBAHAN, 1.0),
    ("gamma -20%", 1.0, 1.0, 1 - PERUBAHAN),
    ("gamma +20%", 1.0, 1.0, 1 + PERUBAHAN),
    ("semua -20%", 1 - PERUBAHAN, 1 - PERUBAHAN, 1 - PERUBAHAN),
    ("semua +20%", 1 + PERUBAHAN, 1 + PERUBAHAN, 1 + PERUBAHAN),
]

KONFIGURASI = [
    ("FCFS + First-Fit", pilih_fcfs, first_fit),
    ("SJF + Worst-Fit", pilih_sjf, worst_fit),
    ("SJF + Aging + Worst-Fit", buat_sjf_prioritas(k=K_AGING), worst_fit),
]

# (label, konfigurasi A, konfigurasi B); selisih = A - B pada avg_waiting.
PERBANDINGAN = [
    ("SJF+WF vs FCFS+FF", "SJF + Worst-Fit", "FCFS + First-Fit"),
    ("Aging+WF vs FCFS+FF", "SJF + Aging + Worst-Fit", "FCFS + First-Fit"),
]


def bangun_data_mentah(nama: str, seed: int):
    """Dataset skenario beserta (volume, panjang, akses) tiap job.

    Mengembalikan (jobs, faktor, armada). ``faktor[i]`` adalah tuple
    (volume, panjang, akses) milik ``jobs[i]``.
    """
    fungsi = SCENARIOS[nama][1]
    baris_jobs, baris_armada = fungsi(random.Random(seed))
    jobs, faktor = [], []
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
        faktor.append((d["volume"], d["panjang"], d["akses"]))
    armada = [Armada(b[0], b[1], int(b[2])) for b in baris_armada]
    armada.sort(key=lambda a: a.id)
    return jobs, faktor, armada


def terapkan_koefisien(
    jobs: list[Job],
    faktor: list[tuple],
    peng_a: float,
    peng_b: float,
    peng_g: float,
) -> list[Job]:
    """Salinan ``jobs`` dengan durasi dihitung ulang dari koefisien baru."""
    hasil = []
    for job, (volume, panjang, akses) in zip(jobs, faktor):
        burst = hitung_burst(
            volume,
            panjang,
            akses,
            ALPHA * peng_a,
            BETA * peng_b,
            GAMMA * peng_g,
        )
        hasil.append(
            Job(
                id=job.id,
                lokasi=job.lokasi,
                arrival=job.arrival,
                burst=burst,
                kebutuhan=job.kebutuhan,
                darurat=job.darurat,
            )
        )
    return hasil


def jalankan(n_seed: int = 30) -> pd.DataFrame:
    baris = []
    for nama_varian, pa, pb, pg in VARIAN:
        for skenario in SKENARIO_EKSPERIMEN:
            for i in range(n_seed):
                seed = SEED_AWAL + i
                jobs, faktor, armada = bangun_data_mentah(skenario, seed)
                jobs_v = terapkan_koefisien(jobs, faktor, pa, pb, pg)
                for nama_konf, f_jadwal, f_alokasi in KONFIGURASI:
                    hasil = simulasikan(jobs_v, armada, f_jadwal, f_alokasi)
                    metrik = hitung_metrik(hasil, jobs_v, armada)
                    baris.append(
                        {
                            "varian": nama_varian,
                            "skenario": skenario,
                            "seed": seed,
                            "konfigurasi": nama_konf,
                            "avg_waiting": metrik["avg_waiting"],
                            "max_waiting": metrik["max_waiting"],
                            "jumlah_tidak_terlayani": metrik[
                                "jumlah_tidak_terlayani"
                            ],
                        }
                    )
    return pd.DataFrame(baris)


def ringkas(mentah: pd.DataFrame) -> pd.DataFrame:
    """Rata-rata waktu tunggu per konfigurasi dan reduksi SJF terhadap FCFS."""
    rata = (
        mentah.groupby(["varian", "skenario", "konfigurasi"], sort=False)[
            "avg_waiting"
        ]
        .mean()
        .unstack("konfigurasi")
        .reset_index()
    )
    fcfs = rata["FCFS + First-Fit"]
    rata["reduksi_sjf_pct"] = (fcfs - rata["SJF + Worst-Fit"]) / fcfs * 100
    rata["reduksi_aging_pct"] = (
        (fcfs - rata["SJF + Aging + Worst-Fit"]) / fcfs * 100
    )
    return rata


def uji(mentah: pd.DataFrame) -> pd.DataFrame:
    baris = []
    for nama_varian, *_ in VARIAN:
        for skenario in SKENARIO_EKSPERIMEN:
            sub = mentah[
                (mentah["varian"] == nama_varian)
                & (mentah["skenario"] == skenario)
            ]
            for label, konf_a, konf_b in PERBANDINGAN:
                a = sub[sub["konfigurasi"] == konf_a].set_index("seed")
                b = sub[sub["konfigurasi"] == konf_b].set_index("seed")
                hasil = uji_berpasangan(
                    a["avg_waiting"].tolist(), b["avg_waiting"].tolist()
                )
                baris.append(
                    {
                        "varian": nama_varian,
                        "skenario": skenario,
                        "perbandingan": label,
                        "rata_A": a["avg_waiting"].mean(),
                        "rata_B": b["avg_waiting"].mean(),
                        **hasil,
                    }
                )
    df = pd.DataFrame(baris)
    df["p_wilcoxon_holm"] = koreksi_holm(df["p_wilcoxon"].tolist())
    df["signifikan"] = df["p_wilcoxon_holm"] < ALPHA_UJI
    return df


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Uji sensitivitas koefisien alpha, beta, gamma."
    )
    parser.add_argument("--seed", type=int, default=30)
    argumen = parser.parse_args(argv)
    if argumen.seed < 2:
        parser.error("--seed minimal 2 agar uji statistik bisa dihitung.")

    mentah = jalankan(argumen.seed)
    ringkasan = ringkas(mentah)
    hasil_uji = uji(mentah)

    HASIL_DIR.mkdir(parents=True, exist_ok=True)
    mentah.to_csv(HASIL_DIR / "sensitivitas_abg_mentah.csv", index=False)
    ringkasan.to_csv(HASIL_DIR / "sensitivitas_abg_ringkasan.csv", index=False)
    hasil_uji.to_csv(HASIL_DIR / "sensitivitas_abg_uji.csv", index=False)

    tabel = ringkasan.pivot(
        index="varian", columns="skenario", values="reduksi_sjf_pct"
    )
    urutan = [v[0] for v in VARIAN]
    print("Reduksi rata-rata waktu tunggu SJF+Worst-Fit vs FCFS+First-Fit (%):")
    print(
        tabel.loc[urutan, SKENARIO_EKSPERIMEN].to_string(
            float_format=lambda x: f"{x:.1f}"
        )
    )
    print(f"\nSeed per skenario: {argumen.seed}. Hasil lengkap di hasil/.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
