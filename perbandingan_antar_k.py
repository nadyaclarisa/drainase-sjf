"""Perbandingan berpasangan antar nilai koefisien aging k.

Skrip ini melengkapi sensitivitas_k.py. sensitivitas_k.py membandingkan tiap
nilai k dengan FCFS + First-Fit, sedangkan skrip ini membandingkan nilai k
satu sama lain pada seed dan skenario yang sama (uji Wilcoxon signed-rank
berpasangan, koreksi Holm).

Dua kelompok perbandingan dijalankan:
    1. SJF + Aging + Worst-Fit (tanpa prioritas darurat), untuk waktu tunggu
       rata-rata, waktu tunggu maksimum, dan waktu tunggu job darurat.
    2. SJF + Aging + Darurat + Worst-Fit, untuk waktu tunggu job darurat pada
       skenario yang memiliki job darurat.

Nilai k yang dibandingkan: K_UJI = 0; 0,25; 0,5; 1,0 (semuanya termasuk dalam
NILAI_K pada sensitivitas_k.py). Setiap pasangan nilai k diuji, sehingga ada
6 pasangan. Koreksi Holm diterapkan sekaligus pada seluruh uji kedua kelompok.

Keluaran di hasil/:
    antar_k_ringkasan.csv  rata-rata waktu tunggu job darurat dengan prioritas darurat
    antar_k_uji.csv        hasil uji statistik berpasangan antar nilai k

Pemakaian:
    python perbandingan_antar_k.py
    python perbandingan_antar_k.py --seed 50
"""

from __future__ import annotations

import argparse
import sys
from itertools import combinations
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent / "scripts"))

from allocator import worst_fit  # noqa: E402
from eksperimen import (  # noqa: E402
    ALPHA_UJI,
    SEED_AWAL,
    SKENARIO_EKSPERIMEN,
    bangun_dataset,
    koreksi_holm,
    uji_berpasangan,
)
from metrics import hitung_metrik  # noqa: E402
from scheduler import buat_sjf_prioritas  # noqa: E402
from sensitivitas_k import METRIK, jalankan, nama_konf  # noqa: E402
from simulator import simulasikan  # noqa: E402

HASIL_DIR = Path(__file__).resolve().parent / "hasil"
K_UJI = [0.0, 0.25, 0.5, 1.0]
SKENARIO_DARURAT = ["darurat", "darurat_padat"]


def nama_konf_darurat(k: float) -> str:
    return f"SJF + Aging + Darurat + Worst-Fit (k={k:g})"


def jalankan_darurat(n_seed: int = 30) -> pd.DataFrame:
    """Jalankan SJF dengan aging dan prioritas darurat untuk tiap k di K_UJI."""
    baris = []
    for skenario in SKENARIO_DARURAT:
        for i in range(n_seed):
            seed = SEED_AWAL + i
            jobs, armada = bangun_dataset(skenario, seed)
            for k in K_UJI:
                jadwal = buat_sjf_prioritas(k=k, utamakan_darurat=True)
                hasil = simulasikan(jobs, armada, jadwal, worst_fit)
                metrik = hitung_metrik(hasil, jobs, armada)
                baris.append(
                    {
                        "skenario": skenario,
                        "seed": seed,
                        "k": k,
                        "konfigurasi": nama_konf_darurat(k),
                        **{m: metrik[m] for m in METRIK},
                    }
                )
    return pd.DataFrame(baris)


def ringkas_darurat(mentah: pd.DataFrame) -> pd.DataFrame:
    baris = []
    for (skenario, k), grup in mentah.groupby(["skenario", "k"], sort=False):
        baris.append(
            {
                "skenario": skenario,
                "k": k,
                "n": len(grup),
                "avg_waiting_darurat_mean": grup["avg_waiting_darurat"].mean(),
                "avg_waiting_darurat_std": grup["avg_waiting_darurat"].std(ddof=1),
            }
        )
    return pd.DataFrame(baris)


def _uji_kelompok(
    kelompok: str,
    mentah: pd.DataFrame,
    skenario_daftar: list[str],
    nama,
    metrik_per_skenario,
) -> list[dict]:
    baris = []
    for skenario in skenario_daftar:
        sub = mentah[mentah["skenario"] == skenario]
        for k1, k2 in combinations(K_UJI, 2):
            a = sub[sub["konfigurasi"] == nama(k1)].set_index("seed")
            b = sub[sub["konfigurasi"] == nama(k2)].set_index("seed")
            for m in metrik_per_skenario(skenario):
                pasangan = pd.concat([a[m], b[m]], axis=1).dropna()
                if pasangan.empty:
                    continue
                hasil = uji_berpasangan(
                    pasangan.iloc[:, 0].tolist(), pasangan.iloc[:, 1].tolist()
                )
                baris.append(
                    {
                        "kelompok": kelompok,
                        "skenario": skenario,
                        "k_A": k1,
                        "k_B": k2,
                        "metrik": m,
                        "rata_A": pasangan.iloc[:, 0].mean(),
                        "rata_B": pasangan.iloc[:, 1].mean(),
                        **hasil,
                    }
                )
    return baris


def uji(mentah_aging: pd.DataFrame, mentah_darurat: pd.DataFrame) -> pd.DataFrame:
    def metrik_aging(skenario: str) -> list[str]:
        if skenario in SKENARIO_DARURAT:
            return METRIK
        return ["avg_waiting", "max_waiting"]

    baris = _uji_kelompok(
        "aging", mentah_aging, SKENARIO_EKSPERIMEN, nama_konf, metrik_aging
    )
    baris += _uji_kelompok(
        "aging + darurat",
        mentah_darurat,
        SKENARIO_DARURAT,
        nama_konf_darurat,
        lambda _s: ["avg_waiting_darurat"],
    )
    df = pd.DataFrame(baris)
    df["p_wilcoxon_holm"] = koreksi_holm(df["p_wilcoxon"].tolist())
    df["signifikan"] = df["p_wilcoxon_holm"] < ALPHA_UJI
    return df


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Perbandingan berpasangan antar nilai k.")
    parser.add_argument("--seed", type=int, default=30, help="Jumlah seed per skenario (default 30).")
    argumen = parser.parse_args(argv)
    if argumen.seed < 2:
        parser.error("--seed minimal 2.")

    mentah_aging = jalankan(argumen.seed)
    mentah_darurat = jalankan_darurat(argumen.seed)
    ringkasan = ringkas_darurat(mentah_darurat)
    hasil_uji = uji(mentah_aging, mentah_darurat)

    HASIL_DIR.mkdir(parents=True, exist_ok=True)
    ringkasan.to_csv(HASIL_DIR / "antar_k_ringkasan.csv", index=False)
    hasil_uji.to_csv(HASIL_DIR / "antar_k_uji.csv", index=False)

    pd.set_option("display.width", 160)
    print(ringkasan.to_string(index=False, float_format=lambda x: f"{x:.3f}"))
    print(f"\nJumlah uji (koreksi Holm atas seluruh uji): {len(hasil_uji)}")
    print(f"Seed per skenario: {argumen.seed}. Hasil di hasil/antar_k_*.csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
