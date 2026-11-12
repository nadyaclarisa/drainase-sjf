"""Antarmuka baris perintah untuk simulasi armada drainase.

main.py adalah satu-satunya lapisan I/O selain fungsi loader di models.py.
Semua logika simulasi tetap di simulator, scheduler, allocator, dan metrics.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Callable

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from allocator import first_fit, worst_fit
from metrics import hitung_metrik
from models import Armada, Job, load_armada, load_jobs
from scheduler import buat_sjf_prioritas, pilih_fcfs, pilih_sjf
from simulator import simulasikan

DATA_DIR = Path(__file__).resolve().parent / "data" / "skenario"
HASIL_DIR = Path(__file__).resolve().parent / "hasil"

# Koefisien aging (menit prioritas per menit menunggu). Asumsi model.
K_AGING = 0.5

KONFIGURASI: list[
    tuple[
        str,
        Callable[..., Job],
        Callable[[Job, dict[str, int], list[str]], str | None],
    ]
] = [
    ("FCFS + First-Fit", pilih_fcfs, first_fit),
    ("SJF + Worst-Fit", pilih_sjf, worst_fit),
    ("SJF + Aging + Worst-Fit", buat_sjf_prioritas(k=K_AGING), worst_fit),
    (
        "SJF + Aging + Darurat + Worst-Fit",
        buat_sjf_prioritas(k=K_AGING, utamakan_darurat=True),
        worst_fit,
    ),
]

METRIK_GRAFIK = [
    "avg_waiting",
    "avg_turnaround",
    "utilisasi",
    "fragmentasi",
    "kapasitas_cadangan",
    "max_waiting",
    "avg_waiting_darurat",
]

JUDUL_GRAFIK = {
    "avg_waiting": "Rata-rata Waiting Time per Skenario",
    "avg_turnaround": "Rata-rata Turnaround Time per Skenario",
    "utilisasi": "Utilisasi Armada per Skenario",
    "fragmentasi": "Fragmentasi Kapasitas per Skenario",
    "kapasitas_cadangan": "Kapasitas Cadangan per Skenario",
    "max_waiting": "Waiting Time Maksimum per Skenario",
    "avg_waiting_darurat": "Rata-rata Waiting Time Job Darurat per Skenario",
}

LABEL_Y = {
    "avg_waiting": "Waiting Time (menit)",
    "avg_turnaround": "Turnaround Time (menit)",
    "utilisasi": "Utilisasi",
    "fragmentasi": "Fragmentasi",
    "kapasitas_cadangan": "Kapasitas Cadangan",
    "max_waiting": "Waiting Time Maksimum (menit)",
    "avg_waiting_darurat": "Waiting Time Job Darurat (menit)",
}

NAMA_FILE_GRAFIK = {
    "avg_waiting": "avg_waiting.png",
    "avg_turnaround": "avg_turnaround.png",
    "utilisasi": "utilisasi.png",
    "fragmentasi": "fragmentasi.png",
    "kapasitas_cadangan": "kapasitas_cadangan.png",
    "max_waiting": "max_waiting.png",
    "avg_waiting_darurat": "avg_waiting_darurat.png",
}


def daftar_scenario() -> list[str]:
    """Daftar nama skenario yang tersedia di data/skenario/."""
    nama = sorted(
        path.stem[len("jobs_"):]
        for path in DATA_DIR.glob("jobs_*.csv")
    )
    return nama


def jalankan_scenario(nama: str, kumpulan: list[dict]) -> None:
    """Jalankan satu skenario untuk kedua konfigurasi dan kumpulkan metrik."""
    path_jobs = DATA_DIR / f"jobs_{nama}.csv"
    path_armada = DATA_DIR / f"armada_{nama}.csv"
    jobs = load_jobs(path_jobs)
    # Urutan armada = urut id, sesuai keputusan desain.
    armada_list = sorted(load_armada(path_armada), key=lambda a: a.id)

    for nama_konfigurasi, fungsi_jadwal, fungsi_alokasi in KONFIGURASI:
        hasil = simulasikan(jobs, armada_list, fungsi_jadwal, fungsi_alokasi)
        metrik = hitung_metrik(hasil, jobs, armada_list)
        baris = {"skenario": nama, "konfigurasi": nama_konfigurasi}
        baris.update(metrik)
        kumpulan.append(baris)


def buat_grafik(df: pd.DataFrame) -> None:
    """Buat dan simpan satu grafik batang per metrik ke hasil/."""
    HASIL_DIR.mkdir(parents=True, exist_ok=True)
    skenario = sorted(df["skenario"].unique())
    konfigurasi_list = list(dict.fromkeys(df["konfigurasi"]))  # urutan KONFIGURASI
    posisi = range(len(skenario))
    lebar = 0.8 / len(konfigurasi_list)

    for metrik in METRIK_GRAFIK:
        fig, ax = plt.subplots()
        for i, konfigurasi in enumerate(konfigurasi_list):
            nilai = []
            for s in skenario:
                baris = df[
                    (df["skenario"] == s) & (df["konfigurasi"] == konfigurasi)
                ]
                if baris.empty:
                    nilai.append(float("nan"))
                else:
                    nilai.append(float(baris.iloc[0][metrik]))
            geser = (i - (len(konfigurasi_list) - 1) / 2) * lebar
            ax.bar(
                [p + geser for p in posisi],
                nilai,
                width=lebar,
                label=konfigurasi,
            )

        ax.set_title(JUDUL_GRAFIK[metrik])
        ax.set_xlabel("Skenario")
        ax.set_ylabel(LABEL_Y[metrik])
        ax.set_xticks(list(posisi))
        ax.set_xticklabels(skenario, rotation=45, ha="right")
        ax.legend(title="Konfigurasi")
        fig.tight_layout()
        fig.savefig(HASIL_DIR / NAMA_FILE_GRAFIK[metrik], dpi=200)
        plt.close(fig)


def main(argv: list[str] | None = None) -> int:
    """Titik masuk antarmuka baris perintah."""
    parser = argparse.ArgumentParser(
        description="Simulasi penjadwalan dan alokasi armada drainase."
    )
    parser.add_argument(
        "--skenario",
        help="Nama skenario yang dijalankan (default: semua skenario).",
    )
    argumen = parser.parse_args(argv)

    daftar_nama = [argumen.skenario] if argumen.skenario else daftar_scenario()
    kumpulan: list[dict] = []

    for nama in daftar_nama:
        jalankan_scenario(nama, kumpulan)

    df = pd.DataFrame(kumpulan)
    HASIL_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(HASIL_DIR / "perbandingan.csv", index=False)

    print(df.to_string(index=False))

    if not df.empty:
        buat_grafik(df)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
