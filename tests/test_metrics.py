"""Tes unit untuk metrics."""

import math
import unittest
from dataclasses import replace
from pathlib import Path

from allocator import first_fit, worst_fit
from models import (
    Armada,
    HasilJob,
    HasilSimulasi,
    Job,
    LogAlokasi,
    load_armada,
    load_jobs,
)
from metrics import hitung_metrik
from scheduler import pilih_fcfs, pilih_sjf
from simulator import simulasikan

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


class TestMetrics(unittest.TestCase):
    def test_utilisasi_dataset_sesuai_manual(self) -> None:
        jobs = load_jobs(DATA_DIR / "jobs.csv")
        armada_list = load_armada(DATA_DIR / "armada.csv")

        hasil_sjf = simulasikan(jobs, armada_list, pilih_sjf, worst_fit)
        hasil_fcfs = simulasikan(jobs, armada_list, pilih_fcfs, first_fit)

        metrik_sjf = hitung_metrik(hasil_sjf, jobs, armada_list)
        metrik_fcfs = hitung_metrik(hasil_fcfs, jobs, armada_list)

        self.assertAlmostEqual(metrik_sjf["utilisasi"], 95 / 180)
        self.assertAlmostEqual(metrik_fcfs["utilisasi"], 95 / 180)
        self.assertAlmostEqual(metrik_sjf["avg_waiting"], 0.4)
        self.assertAlmostEqual(metrik_sjf["avg_turnaround"], 4.2)
        self.assertAlmostEqual(metrik_fcfs["avg_waiting"], 1.2)
        self.assertAlmostEqual(metrik_fcfs["avg_turnaround"], 5.0)

    def test_hasil_kosong(self) -> None:
        hasil = HasilSimulasi()
        armada_list = [Armada("A1", "truk", 10)]

        metrik = hitung_metrik(hasil, [], armada_list)

        self.assertEqual(metrik["avg_waiting"], 0.0)
        self.assertEqual(metrik["avg_turnaround"], 0.0)
        self.assertEqual(metrik["max_waiting"], 0.0)
        self.assertEqual(metrik["utilisasi"], 0.0)
        self.assertEqual(metrik["fragmentasi"], 0.0)
        self.assertEqual(metrik["kapasitas_cadangan"], 0.0)
        self.assertEqual(metrik["jumlah_tidak_terlayani"], 0)

    def test_semua_job_tidak_terlayani(self) -> None:
        armada_list = [Armada("A1", "truk", 5)]
        hasil = HasilSimulasi(
            tidak_terlayani=["J1", "J2"],
            total_waktu=0,
        )
        jobs = [
            Job("J1", "Lokasi 1", 0, 4, 6),
            Job("J2", "Lokasi 2", 0, 2, 7),
        ]

        metrik = hitung_metrik(hasil, jobs, armada_list)

        self.assertEqual(metrik["avg_waiting"], 0.0)
        self.assertEqual(metrik["avg_turnaround"], 0.0)
        self.assertEqual(metrik["max_waiting"], 0.0)
        self.assertEqual(metrik["utilisasi"], 0.0)
        self.assertEqual(metrik["fragmentasi"], 0.0)
        self.assertEqual(metrik["kapasitas_cadangan"], 0.0)
        self.assertEqual(metrik["jumlah_tidak_terlayani"], 2)

    def test_total_sisa_nol_dan_fragmentasi(self) -> None:
        armada_list = [Armada("A1", "truk", 10), Armada("A2", "truk", 6)]
        hasil_job = [
            HasilJob("J1", "A1", 0, 3, 10, 0, 3),
        ]
        hasil = HasilSimulasi(
            hasil_job=hasil_job,
            total_waktu=3,
            log_alokasi=[
                # total_sisa = 4 + 2 = 6, terbesar = 4 => 1 - 4/6 = 1/3
                LogAlokasi(waktu=0, sisa={"A1": 4, "A2": 2}),
                # total_sisa = 0 => entri bernilai 0, sisa terbesar = 0
                LogAlokasi(waktu=3, sisa={"A1": 0, "A2": 0}),
            ],
        )

        metrik = hitung_metrik(hasil, [], armada_list)

        self.assertAlmostEqual(metrik["utilisasi"], (10 * 3) / ((10 + 6) * 3))
        self.assertAlmostEqual(metrik["fragmentasi"], (1 / 3 + 0) / 2)
        self.assertAlmostEqual(metrik["kapasitas_cadangan"], (4 + 0) / 2)
        self.assertEqual(metrik["max_waiting"], 0)

    def test_metrik_semua_kunci(self) -> None:
        armada_list = [Armada("A1", "truk", 5)]
        hasil_job = [
            HasilJob("J1", "A1", 0, 3, 2, 0, 3),
            HasilJob("J2", "A1", 1, 2, 3, 3, 5),
        ]
        hasil = HasilSimulasi(
            hasil_job=hasil_job,
            tidak_terlayani=["J3"],
            total_waktu=5,
            log_alokasi=[
                LogAlokasi(waktu=0, sisa={"A1": 3}),
                LogAlokasi(waktu=3, sisa={"A1": 2}),
            ],
        )

        metrik = hitung_metrik(hasil, [], armada_list)

        self.assertAlmostEqual(metrik["avg_waiting"], (0 + 2) / 2)
        self.assertAlmostEqual(metrik["avg_turnaround"], (3 + 4) / 2)
        self.assertEqual(metrik["max_waiting"], 2)
        self.assertAlmostEqual(metrik["utilisasi"], (2 * 3 + 3 * 2) / (5 * 5))
        self.assertAlmostEqual(metrik["fragmentasi"], (0 + (1 - 2 / 2)) / 2)
        self.assertAlmostEqual(metrik["kapasitas_cadangan"], (3 + 2) / 2)
        self.assertEqual(metrik["jumlah_tidak_terlayani"], 1)
        self.assertEqual(
            set(metrik),
            {
                "avg_waiting",
                "avg_turnaround",
                "max_waiting",
                "avg_waiting_darurat",
                "utilisasi",
                "fragmentasi",
                "kapasitas_cadangan",
                "jumlah_tidak_terlayani",
            },
        )

    def test_avg_waiting_darurat(self) -> None:
        armada_list = [Armada("A1", "truk", 5)]
        jobs = [
            Job("J1", "Jl. A", 0, 3, 2),
            Job("D1", "Jl. B", 1, 2, 3, darurat=True),
            Job("D2", "Jl. C", 2, 2, 1, darurat=True),
        ]
        hasil = HasilSimulasi(
            hasil_job=[
                HasilJob("J1", "A1", 0, 3, 2, 0, 3),
                HasilJob("D1", "A1", 1, 2, 3, 3, 5),
                HasilJob("D2", "A1", 2, 2, 1, 7, 9),
            ],
            total_waktu=9,
            log_alokasi=[],
        )

        metrik = hitung_metrik(hasil, jobs, armada_list)

        # waiting D1 = 3 - 1 = 2, waiting D2 = 7 - 2 = 5 -> rata-rata 3,5
        self.assertAlmostEqual(metrik["avg_waiting_darurat"], 3.5)

    def test_avg_waiting_darurat_nan_jika_tidak_ada_darurat(self) -> None:
        armada_list = [Armada("A1", "truk", 5)]
        jobs = [Job("J1", "Jl. A", 0, 3, 2)]
        hasil = HasilSimulasi(
            hasil_job=[HasilJob("J1", "A1", 0, 3, 2, 0, 3)],
            total_waktu=3,
            log_alokasi=[],
        )

        metrik = hitung_metrik(hasil, jobs, armada_list)

        self.assertTrue(math.isnan(metrik["avg_waiting_darurat"]))


if __name__ == "__main__":
    unittest.main()
