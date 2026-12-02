"""Uji ketahanan SJF terhadap galat estimasi durasi.

Pada praktik lapangan, durasi pengerjaan yang dipakai penjadwal hanyalah
estimasi. Skrip ini memisahkan keduanya: penjadwal (SJF, SJF + aging)
mengurutkan job berdasarkan durasi estimasi = durasi sebenarnya dikali
faktor acak seragam U(1 - e, 1 + e), dibulatkan, minimal 1 menit, sedangkan
simulator tetap memakai durasi sebenarnya untuk waktu selesai. FCFS tidak
memakai durasi sehingga tidak terpengaruh.

Seed, skenario, dan prosedur uji sama dengan eksperimen.py (Wilcoxon
berpasangan, koreksi Holm atas seluruh uji pada skrip ini). Faktor acak
memakai generator terpisah per (skenario, seed, e) sehingga hasil dapat
direproduksi.

Keluaran di hasil/:
    galat_estimasi_mentah.csv     metrik per galat, skenario, konfigurasi, seed
    galat_estimasi_ringkasan.csv  rata-rata dan reduksi vs FCFS
    galat_estimasi_uji.csv        hasil uji statistik berpasangan

Pemakaian:
    python galat_estimasi.py
    python galat_estimasi.py --seed 50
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
from main import K_AGING  # noqa: E402
from metrics import hitung_metrik  # noqa: E402
from models import Job  # noqa: E402
from scheduler import pilih_fcfs  # noqa: E402
from sensitivitas_abg import bangun_data_mentah  # noqa: E402
from simulator import simulasikan  # noqa: E402

HASIL_DIR = Path(__file__).resolve().parent / "hasil"
GALAT = [0.0, 0.20, 0.40]  # 0.0 = estimasi sempurna (sama dengan eksperimen utama)


def estimasi_durasi(jobs: list[Job], galat: float, rng: random.Random) -> dict[str, int]:
    """Durasi estimasi per id job: burst * U(1 - galat, 1 + galat), minimal 1."""
    est = {}
    for job in jobs:
        faktor = rng.uniform(1 - galat, 1 + galat) if galat > 0 else 1.0
        est[job.id] = max(1, int(job.burst * faktor + 0.5))
    return est


def buat_penjadwal_estimasi(est: dict[str, int], k: float = 0.0):
    """SJF (k = 0) atau SJF + aging yang mengurutkan berdasarkan durasi estimasi.

    prioritas = estimasi - k * lama_menunggu; tie-break arrival lalu id.
    """

    def pilih(antrean: list[Job], waktu: int = 0) -> Job:
        if not antrean:
            raise ValueError("Antrean kosong: tidak ada job untuk dipilih.")

        def kunci(job: Job) -> tuple:
            menunggu = max(0, waktu - job.arrival)
            return (est[job.id] - k * menunggu, job.arrival, job.id)

        return min(antrean, key=kunci)

    return pilih


def jalankan(n_seed: int = 30) -> pd.DataFrame:
    baris = []
    for galat in GALAT:
        for skenario in SKENARIO_EKSPERIMEN:
            for i in range(n_seed):
                seed = SEED_AWAL + i
                jobs, _, armada = bangun_data_mentah(skenario, seed)
                rng = random.Random(f"galat-{skenario}-{seed}-{galat}")
                est = estimasi_durasi(jobs, galat, rng)
                konfigurasi = [
                    ("FCFS + First-Fit", pilih_fcfs, first_fit),
                    ("SJF + Worst-Fit", buat_penjadwal_estimasi(est), worst_fit),
                    (
                        "SJF + Aging + Worst-Fit",
                        buat_penjadwal_estimasi(est, k=K_AGING),
                        worst_fit,
                    ),
                ]
                for nama_konf, f_jadwal, f_alokasi in konfigurasi:
                    hasil = simulasikan(jobs, armada, f_jadwal, f_alokasi)
                    metrik = hitung_metrik(hasil, jobs, armada)
                    baris.append(
                        {
                            "galat": galat,
                            "skenario": skenario,
                            "seed": seed,
                            "konfigurasi": nama_konf,
                            "avg_waiting": metrik["avg_waiting"],
                            "max_waiting": metrik["max_waiting"],
                        }
                    )
    return pd.DataFrame(baris)


def ringkas(mentah: pd.DataFrame) -> pd.DataFrame:
    rata = (
        mentah.groupby(["galat", "skenario", "konfigurasi"], sort=False)[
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


# (label, konfigurasi A, galat A, konfigurasi B, galat B); selisih = A - B.
def uji(mentah: pd.DataFrame) -> pd.DataFrame:
    baris = []
    for galat in GALAT[1:]:
        perbandingan = [
            ("SJF(estimasi) vs FCFS", "SJF + Worst-Fit", galat, "FCFS + First-Fit", galat),
            ("Aging(estimasi) vs FCFS", "SJF + Aging + Worst-Fit", galat, "FCFS + First-Fit", galat),
            ("SJF(estimasi) vs SJF(sempurna)", "SJF + Worst-Fit", galat, "SJF + Worst-Fit", 0.0),
        ]
        for skenario in SKENARIO_EKSPERIMEN:
            sub = mentah[mentah["skenario"] == skenario]
            for label, konf_a, g_a, konf_b, g_b in perbandingan:
                a = sub[(sub["konfigurasi"] == konf_a) & (sub["galat"] == g_a)]
                b = sub[(sub["konfigurasi"] == konf_b) & (sub["galat"] == g_b)]
                a = a.set_index("seed")["avg_waiting"]
                b = b.set_index("seed")["avg_waiting"]
                hasil = uji_berpasangan(a.tolist(), b.tolist())
                baris.append(
                    {
                        "galat": galat,
                        "skenario": skenario,
                        "perbandingan": label,
                        "rata_A": a.mean(),
                        "rata_B": b.mean(),
                        **hasil,
                    }
                )
    df = pd.DataFrame(baris)
    df["p_wilcoxon_holm"] = koreksi_holm(df["p_wilcoxon"].tolist())
    df["signifikan"] = df["p_wilcoxon_holm"] < ALPHA_UJI
    return df


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Uji ketahanan SJF terhadap galat estimasi durasi."
    )
    parser.add_argument("--seed", type=int, default=30)
    argumen = parser.parse_args(argv)
    if argumen.seed < 2:
        parser.error("--seed minimal 2 agar uji statistik bisa dihitung.")

    mentah = jalankan(argumen.seed)
    ringkasan = ringkas(mentah)
    hasil_uji = uji(mentah)

    HASIL_DIR.mkdir(parents=True, exist_ok=True)
    mentah.to_csv(HASIL_DIR / "galat_estimasi_mentah.csv", index=False)
    ringkasan.to_csv(HASIL_DIR / "galat_estimasi_ringkasan.csv", index=False)
    hasil_uji.to_csv(HASIL_DIR / "galat_estimasi_uji.csv", index=False)

    for kolom, judul in [
        ("reduksi_sjf_pct", "SJF + Worst-Fit"),
        ("reduksi_aging_pct", "SJF + Aging + Worst-Fit"),
    ]:
        tabel = ringkasan.pivot(index="galat", columns="skenario", values=kolom)
        print(f"Reduksi rata-rata waktu tunggu {judul} vs FCFS + First-Fit (%):")
        print(
            tabel[SKENARIO_EKSPERIMEN].to_string(float_format=lambda x: f"{x:.1f}")
        )
        print()
    print(f"Seed per skenario: {argumen.seed}. Hasil lengkap di hasil/.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
