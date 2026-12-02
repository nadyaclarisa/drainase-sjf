"""Uji sensitivitas koefisien aging k pada SJF + Aging + Worst-Fit.

SJF murni setara dengan k = 0. Skrip ini memvariasikan k untuk melihat
dampaknya pada waktu tunggu, max waiting, dan waktu tunggu job darurat,
dibandingkan dengan baseline FCFS + First-Fit. Seed, skenario, dan prosedur
uji sama dengan eksperimen.py (Wilcoxon berpasangan, koreksi Holm).

Keluaran di hasil/:
    sensitivitas_k_mentah.csv     metrik per k, skenario, konfigurasi, seed
    sensitivitas_k_ringkasan.csv  rata-rata dan simpangan baku per k/skenario
    sensitivitas_k_uji.csv        hasil uji statistik berpasangan

Pemakaian:
    python sensitivitas_k.py
    python sensitivitas_k.py --seed 50
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent / "scripts"))

from allocator import first_fit, worst_fit  # noqa: E402
from eksperimen import (  # noqa: E402
    ALPHA_UJI,
    SEED_AWAL,
    SKENARIO_EKSPERIMEN,
    bangun_dataset,
    koreksi_holm,
    uji_berpasangan,
)
from metrics import hitung_metrik  # noqa: E402
from scheduler import buat_sjf_prioritas, pilih_fcfs  # noqa: E402
from simulator import simulasikan  # noqa: E402

HASIL_DIR = Path(__file__).resolve().parent / "hasil"
NILAI_K = [0.0, 0.1, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0]
METRIK = ["avg_waiting", "max_waiting", "avg_waiting_darurat"]


def nama_konf(k: float) -> str:
    if k == 0.0:
        return "SJF + Worst-Fit (k=0)"
    return f"SJF + Aging + Worst-Fit (k={k:g})"


def jalankan(n_seed: int = 30) -> pd.DataFrame:
    baris = []
    for skenario in SKENARIO_EKSPERIMEN:
        for i in range(n_seed):
            seed = SEED_AWAL + i
            jobs, armada = bangun_dataset(skenario, seed)
            konfigurasi = [("FCFS + First-Fit", pilih_fcfs, first_fit)]
            for k in NILAI_K:
                konfigurasi.append((nama_konf(k), buat_sjf_prioritas(k=k), worst_fit))
            for nama, f_jadwal, f_alokasi in konfigurasi:
                hasil = simulasikan(jobs, armada, f_jadwal, f_alokasi)
                metrik = hitung_metrik(hasil, jobs, armada)
                baris.append(
                    {
                        "skenario": skenario,
                        "seed": seed,
                        "k": float("nan") if nama == "FCFS + First-Fit" else k,
                        "konfigurasi": nama,
                        **{m: metrik[m] for m in METRIK},
                    }
                )
    return pd.DataFrame(baris)


def ringkas(mentah: pd.DataFrame) -> pd.DataFrame:
    baris = []
    for (skenario, konf), grup in mentah.groupby(["skenario", "konfigurasi"], sort=False):
        isi = {
            "skenario": skenario,
            "konfigurasi": konf,
            "k": grup["k"].iloc[0],
            "n": len(grup),
        }
        for m in METRIK:
            isi[f"{m}_mean"] = grup[m].mean()
            isi[f"{m}_std"] = grup[m].std(ddof=1)
        baris.append(isi)
    df = pd.DataFrame(baris)
    urutan_s = {s: i for i, s in enumerate(SKENARIO_EKSPERIMEN)}
    urutan_k = {"FCFS + First-Fit": -1, **{nama_konf(k): i for i, k in enumerate(NILAI_K)}}
    df["_s"] = df["skenario"].map(urutan_s)
    df["_k"] = df["konfigurasi"].map(urutan_k)
    return df.sort_values(["_s", "_k"]).drop(columns=["_s", "_k"])


def uji(mentah: pd.DataFrame) -> pd.DataFrame:
    baris = []
    for skenario in SKENARIO_EKSPERIMEN:
        sub = mentah[mentah["skenario"] == skenario]
        fcfs = sub[sub["konfigurasi"] == "FCFS + First-Fit"].set_index("seed")
        for k in NILAI_K:
            konf = nama_konf(k)
            a = sub[sub["konfigurasi"] == konf].set_index("seed")
            for m in METRIK:
                pasangan = pd.concat([a[m], fcfs[m]], axis=1).dropna()
                if pasangan.empty:
                    continue
                hasil = uji_berpasangan(pasangan.iloc[:, 0].tolist(), pasangan.iloc[:, 1].tolist())
                baris.append(
                    {
                        "skenario": skenario,
                        "k": k,
                        "perbandingan": f"{konf} vs FCFS+FF",
                        "metrik": m,
                        "rata_A": pasangan.iloc[:, 0].mean(),
                        "rata_B": pasangan.iloc[:, 1].mean(),
                        **hasil,
                    }
                )
    df = pd.DataFrame(baris)
    df["p_wilcoxon_holm"] = koreksi_holm(df["p_wilcoxon"].tolist())
    df["signifikan"] = df["p_wilcoxon_holm"] < ALPHA_UJI
    return df


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Uji sensitivitas koefisien aging k.")
    parser.add_argument("--seed", type=int, default=30, help="Jumlah seed per skenario (default 30).")
    argumen = parser.parse_args(argv)
    if argumen.seed < 2:
        parser.error("--seed minimal 2.")

    mentah = jalankan(argumen.seed)
    ringkasan = ringkas(mentah)
    hasil_uji = uji(mentah)

    HASIL_DIR.mkdir(parents=True, exist_ok=True)
    mentah.to_csv(HASIL_DIR / "sensitivitas_k_mentah.csv", index=False)
    ringkasan.to_csv(HASIL_DIR / "sensitivitas_k_ringkasan.csv", index=False)
    hasil_uji.to_csv(HASIL_DIR / "sensitivitas_k_uji.csv", index=False)

    pd.set_option("display.width", 160)
    fokus = ringkasan[ringkasan["konfigurasi"] != "FCFS + First-Fit"]
    print(fokus[["skenario", "k", "avg_waiting_mean", "max_waiting_mean", "avg_waiting_darurat_mean"]].to_string(index=False, float_format=lambda x: f"{x:.3f}"))
    print(f"\nSeed per skenario: {argumen.seed}. Hasil di hasil/sensitivitas_k_*.csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
