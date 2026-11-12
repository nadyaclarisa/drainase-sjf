"""Tes unit untuk simulator."""

import copy
import unittest
from pathlib import Path

from allocator import first_fit, worst_fit
from models import Armada, Job, load_armada, load_jobs
from scheduler import buat_sjf_prioritas, pilih_fcfs, pilih_sjf
from simulator import simulasikan

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


class TestSimulator(unittest.TestCase):
    def test_dataset_manual_sesuai_acuan(self) -> None:
        jobs = load_jobs(DATA_DIR / "jobs.csv")
        armada_list = load_armada(DATA_DIR / "armada.csv")

        hasil_sjf = simulasikan(jobs, armada_list, pilih_sjf, worst_fit)
        hasil_fcfs = simulasikan(jobs, armada_list, pilih_fcfs, first_fit)

        acuan_sjf = {
            "J1": (0, 8),
            "J2": (0, 3),
            "J3": (0, 2),
            "J4": (2, 7),
            "J5": (0, 1),
        }
        acuan_fcfs = {
            "J1": (0, 8),
            "J2": (0, 3),
            "J3": (0, 2),
            "J4": (1, 6),
            "J5": (5, 6),
        }

        for hasil, acuan in (
            (hasil_sjf, acuan_sjf),
            (hasil_fcfs, acuan_fcfs),
        ):
            peta = {item.job_id: item for item in hasil.hasil_job}
            self.assertEqual(set(peta), set(acuan))
            self.assertEqual(hasil.tidak_terlayani, [])
            self.assertEqual(hasil.total_waktu, 9)
            self.assertEqual(len(hasil.log_alokasi), 5)

            for job_id, (waiting, turnaround) in acuan.items():
                self.assertEqual(peta[job_id].waiting_time, waiting)
                self.assertEqual(peta[job_id].turnaround_time, turnaround)

            rata_waiting = sum(
                item.waiting_time for item in hasil.hasil_job
            ) / len(hasil.hasil_job)
            rata_turnaround = sum(
                item.turnaround_time for item in hasil.hasil_job
            ) / len(hasil.hasil_job)

            if hasil is hasil_sjf:
                self.assertAlmostEqual(rata_waiting, 0.4)
                self.assertAlmostEqual(rata_turnaround, 4.2)
            else:
                self.assertAlmostEqual(rata_waiting, 1.2)
                self.assertAlmostEqual(rata_turnaround, 5.0)

    def test_dua_job_bersamaan_di_satu_armada(self) -> None:
        jobs = [
            Job("J1", "Lokasi 1", 0, 5, 4),
            Job("J2", "Lokasi 2", 0, 5, 6),
        ]
        armada_list = [Armada("A1", "truk", 10)]

        hasil = simulasikan(jobs, armada_list, pilih_sjf, worst_fit)

        self.assertEqual(len(hasil.hasil_job), 2)
        self.assertEqual(
            [item.job_id for item in hasil.hasil_job], ["J1", "J2"]
        )
        for item in hasil.hasil_job:
            self.assertEqual(item.armada_id, "A1")
            self.assertEqual(item.start, 0)
            self.assertEqual(item.finish, 5)

        self.assertEqual(
            [log.sisa for log in hasil.log_alokasi],
            [{"A1": 6}, {"A1": 0}],
        )
        self.assertEqual(hasil.total_waktu, 5)

    def test_job_terlalu_besar_tidak_terlayani(self) -> None:
        jobs = [
            Job("J1", "Lokasi 1", 0, 4, 6),
            Job("J2", "Lokasi 2", 0, 2, 3),
        ]
        armada_list = [Armada("A1", "truk", 5)]

        hasil = simulasikan(jobs, armada_list, pilih_sjf, worst_fit)

        self.assertEqual(hasil.tidak_terlayani, ["J1"])
        self.assertEqual(len(hasil.hasil_job), 1)
        self.assertEqual(hasil.hasil_job[0].job_id, "J2")
        self.assertEqual(hasil.hasil_job[0].start, 0)
        self.assertEqual(hasil.hasil_job[0].finish, 2)
        self.assertEqual(hasil.total_waktu, 2)

    def test_input_tidak_berubah(self) -> None:
        jobs = load_jobs(DATA_DIR / "jobs.csv")
        armada_list = load_armada(DATA_DIR / "armada.csv")
        jobs_sebelum = copy.deepcopy(jobs)
        armada_sebelum = copy.deepcopy(armada_list)

        simulasikan(jobs, armada_list, pilih_fcfs, first_fit)

        self.assertEqual(jobs, jobs_sebelum)
        self.assertEqual(armada_list, armada_sebelum)
        for job in jobs:
            self.assertIsNone(job.start)
            self.assertIsNone(job.finish)
            self.assertIsNone(job.armada_id)

    def test_deterministik(self) -> None:
        jobs = load_jobs(DATA_DIR / "jobs.csv")
        armada_list = load_armada(DATA_DIR / "armada.csv")

        hasil_pertama = simulasikan(
            jobs, armada_list, pilih_sjf, worst_fit
        )
        hasil_kedua = simulasikan(
            jobs, armada_list, pilih_sjf, worst_fit
        )

        self.assertEqual(hasil_pertama, hasil_kedua)

    def test_runtime_error_jika_tidak_ada_event(self) -> None:
        jobs = [Job("J1", "Lokasi 1", 0, 2, 1)]
        armada_list = [Armada("A1", "truk", 1)]

        with self.assertRaisesRegex(RuntimeError, "event berikutnya"):
            simulasikan(
                jobs,
                armada_list,
                pilih_sjf,
                lambda job, sisa, urutan: None,
            )

    def test_aging_mengurangi_waiting_job_besar(self) -> None:
        """Dengan aging, job besar tidak menunggu sampai semua job kecil habis."""
        armada_list = [Armada("A1", "truk", 1)]
        jobs = [
            Job("F", "Jl. A", 0, 3, 1),
            Job("BIG", "Jl. B", 0, 10, 1),
        ] + [Job(f"S{i}", "Jl. C", 2, 2, 1) for i in range(1, 6)]

        murni = simulasikan(jobs, armada_list, pilih_sjf, worst_fit)
        aging = simulasikan(
            jobs, armada_list, buat_sjf_prioritas(k=5.0), worst_fit
        )

        tunggu_murni = {h.job_id: h.waiting_time for h in murni.hasil_job}
        tunggu_aging = {h.job_id: h.waiting_time for h in aging.hasil_job}
        self.assertEqual(tunggu_murni["BIG"], 13)
        self.assertEqual(tunggu_aging["BIG"], 3)
        self.assertEqual(len(aging.hasil_job), len(jobs))


if __name__ == "__main__":
    unittest.main()
