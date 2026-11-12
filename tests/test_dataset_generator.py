"""Tes ringan untuk generator dataset."""

import csv
import unittest
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from generate_dataset import (  # noqa: E402
    ALPHA,
    BETA,
    DATA_DIR,
    GAMMA,
    generate_all,
    hitung_burst,
)
from models import load_armada, load_jobs  # noqa: E402


class TestDatasetGenerator(unittest.TestCase):
    def setUp(self) -> None:
        generate_all()

    def test_output_reprodusibel(self) -> None:
        """Seed sama harus menghasilkan file byte-identik."""
        hasil_pertama = {
            path.name: path.read_bytes() for path in DATA_DIR.glob("*.csv")
        }
        generate_all()
        for path in DATA_DIR.glob("*.csv"):
            self.assertEqual(
                path.read_bytes(),
                hasil_pertama[path.name],
                f"File {path.name} tidak reprodusibel.",
            )

    def test_semua_csv_bisa_dimuai(self) -> None:
        """Semua CSV skenario harus lolos load_jobs / load_armada."""
        for path in sorted(DATA_DIR.glob("jobs_*.csv")):
            load_jobs(path)
        for path in sorted(DATA_DIR.glob("armada_*.csv")):
            load_armada(path)

    def test_kapasitas_terbatas_memiliki_job_tidak_terlayani(self) -> None:
        """Skenario kapasitas_terbatas harus punya 2-3 job tidak terlayani."""
        armada = load_armada(DATA_DIR / "armada_kapasitas_terbatas.csv")
        jobs = load_jobs(DATA_DIR / "jobs_kapasitas_terbatas.csv")
        kapasitas_maks = max(a.kapasitas for a in armada)
        tidak_cukup = [j for j in jobs if j.kebutuhan > kapasitas_maks]
        self.assertGreaterEqual(len(tidak_cukup), 2)
        self.assertLessEqual(len(tidak_cukup), 3)

    def test_hitung_burst_nilai_dikenal(self) -> None:
        """Contoh hitung manual: 0,3*10 + 0,05*40 + 1*2 = 7."""
        self.assertEqual(hitung_burst(10, 40, 2), 7)

    def test_hitung_burst_minimal_satu(self) -> None:
        self.assertEqual(hitung_burst(0, 0, 0), 1)

    def test_burst_sesuai_rumus(self) -> None:
        """Burst di CSV (selain sensitivitas) harus sama dengan hasil rumus."""
        for path in sorted(DATA_DIR.glob("jobs_*.csv")):
            if "sensitivitias" in path.name:
                continue  # koefisien sengaja diperturbasi per varian
            with open(path, newline="", encoding="utf-8") as f:
                for baris in csv.DictReader(f):
                    harapan = hitung_burst(
                        float(baris["volume"]),
                        float(baris["panjang"]),
                        float(baris["akses"]),
                        ALPHA,
                        BETA,
                        GAMMA,
                    )
                    self.assertEqual(
                        int(baris["burst"]),
                        harapan,
                        f"Burst {baris['id']} di {path.name} tidak sesuai rumus.",
                    )

    def test_burst_selalu_positif(self) -> None:
        for path in sorted(DATA_DIR.glob("jobs_*.csv")):
            for job in load_jobs(path):
                self.assertGreaterEqual(job.burst, 1)

    def test_darurat_padat_memiliki_job_darurat(self) -> None:
        jobs = load_jobs(DATA_DIR / "jobs_darurat_padat.csv")
        jumlah_darurat = sum(1 for j in jobs if j.darurat)
        self.assertEqual(jumlah_darurat, 5)

    def test_semua_skenario_tergenerate(self) -> None:
        expected = [
            "ringan",
            "berat",
            "kapasitas_terbatas",
            "darurat",
            "ekstrem",
            "darurat_padat",
            "sensitivitias_1",
            "sensitivitias_2",
            "sensitivitias_3",
        ]
        for nama in expected:
            self.assertTrue(
                (DATA_DIR / f"jobs_{nama}.csv").exists(),
                f"jobs_{nama}.csv tidak ditemukan.",
            )
            self.assertTrue(
                (DATA_DIR / f"armada_{nama}.csv").exists(),
                f"armada_{nama}.csv tidak ditemukan.",
            )


if __name__ == "__main__":
    unittest.main()
