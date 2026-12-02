"""Perbandingan tiga alokator (First-Fit, Worst-Fit, Best-Fit) pada penjadwal SJF.

Best-Fit memilih armada dengan sisa kapasitas terkecil yang masih mencukupi job
(tie-break: id terkecil). Seed, skenario, dan prosedur uji sama dengan
eksperimen.py (Wilcoxon berpasangan, koreksi Holm atas seluruh uji pada skrip
ini). Selisih = Best-Fit - pembanding.

Keluaran di hasil/:
    best_fit_mentah.csv     metrik per skenario, alokator, dan seed
    best_fit_ringkasan.csv  rata-rata dan simpangan baku
    best_fit_uji.csv        hasil uji statistik berpasangan

Pemakaian:
    python perbandingan_best_fit.py
    python perbandingan_best_fit.py --seed 50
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
from scheduler import pilih_sjf  # noqa: E402
from simulator import simulasikan  # noqa: E402

HASIL_DIR = Path(__file__).resolve().parent / "hasil"
METRIK = ["avg_waiting", "fragmentasi", "kapasitas_cadangan"]


def best_fit(job, sisa: dict[str, int], urutan: list[str]) -> str | None:
    """Pilih armada dengan sisa terkecil yang masih mencukupi job."""
    kandidat = [a for a in urutan if sisa.get(a, -1) >= job.kebutuhan]
    if not kandidat:
        return None
    return min(kandidat, key=lambda a: (sisa[a], a))


ALOKATOR = [
    ("First-Fit", first_fit),
    ("Worst-Fit", worst_fit),
    ("Best-Fit", best_fit),
]
PERBANDINGAN = [("Best-Fit vs First-Fit", "Best-Fit", "First-Fit"),
                ("Best-Fit vs Worst-Fit", "Best-Fit", "Worst-Fit")]


def jalankan(n_seed: int = 30) -> pd.DataFrame:
    baris = []
    for nama in SKENARIO_EKSPERIMEN:
        for i in range(n_seed):
            seed = SEED_AWAL + i
            jobs, armada = bangun_dataset(nama, seed)
            for nama_alok, f_alok in ALOKATOR:
                hasil = simulasikan(jobs, armada, pilih_sjf, f_alok)
                metrik = hitung_metrik(hasil, jobs, armada)
                baris.append({"skenario": nama, "seed": seed, "alokator": nama_alok,
                              **{m: metrik[m] for m in METRIK}})
    return pd.DataFrame(baris)


def ringkas(mentah: pd.DataFrame) -> pd.DataFrame:
    kolom = {}
    for m in METRIK:
        kolom[f"{m}_mean"] = (m, "mean")
        kolom[f"{m}_std"] = (m, "std")
    return mentah.groupby(["skenario", "alokator"], sort=False).agg(**kolom).reset_index()


def uji(mentah: pd.DataFrame) -> pd.DataFrame:
    baris = []
    for label, a_nama, b_nama in PERBANDINGAN:
        for skenario in SKENARIO_EKSPERIMEN:
            sub = mentah[mentah["skenario"] == skenario]
            a = sub[sub["alokator"] == a_nama].set_index("seed")
            b = sub[sub["alokator"] == b_nama].set_index("seed")
            for m in METRIK:
                hasil = uji_berpasangan(a[m].tolist(), b[m].tolist())
                baris.append({"perbandingan": label, "skenario": skenario, "metrik": m,
                              "rata_A": a[m].mean(), "rata_B": b[m].mean(), **hasil})
    df = pd.DataFrame(baris)
    df["p_wilcoxon_holm"] = koreksi_holm(df["p_wilcoxon"].tolist())
    df["signifikan"] = df["p_wilcoxon_holm"] < ALPHA_UJI
    return df


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Perbandingan alokator dengan Best-Fit.")
    parser.add_argument("--seed", type=int, default=30)
    argumen = parser.parse_args(argv)
    if argumen.seed < 2:
        parser.error("--seed minimal 2 agar uji statistik bisa dihitung.")
    mentah = jalankan(argumen.seed)
    ringkasan = ringkas(mentah)
    hasil_uji = uji(mentah)
    HASIL_DIR.mkdir(parents=True, exist_ok=True)
    mentah.to_csv(HASIL_DIR / "best_fit_mentah.csv", index=False)
    ringkasan.to_csv(HASIL_DIR / "best_fit_ringkasan.csv", index=False)
    hasil_uji.to_csv(HASIL_DIR / "best_fit_uji.csv", index=False)
    pd.set_option("display.width", 200)
    for m in METRIK:
        print(m)
        print(ringkasan.pivot(index="skenario", columns="alokator", values=f"{m}_mean")
              .loc[SKENARIO_EKSPERIMEN, ["First-Fit", "Worst-Fit", "Best-Fit"]]
              .to_string(float_format=lambda x: f"{x:.3f}"))
        print()
    print(f"Seed per skenario: {argumen.seed}. Hasil lengkap di hasil/.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
