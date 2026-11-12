"""Tes unit untuk scheduler."""

import unittest
from dataclasses import dataclass

from scheduler import buat_sjf_prioritas, pilih_fcfs, pilih_sjf


@dataclass(frozen=True)
class Job:
    """Fixture minimal untuk menguji scheduler (tanpa bergantung pada models)."""

    id: str
    arrival: float
    burst: float
    darurat: bool = False


class TestScheduler(unittest.TestCase):
    def test_pilih_sjf_normal(self) -> None:
        jobs = [Job("J1", 0, 8), Job("J2", 0, 3), Job("J3", 1, 5)]

        self.assertEqual(pilih_sjf(jobs), Job("J2", 0, 3))

    def test_pilih_sjf_tie_break_arrival(self) -> None:
        jobs = [Job("J1", 2, 3), Job("J2", 1, 3)]

        self.assertEqual(pilih_sjf(jobs), Job("J2", 1, 3))

    def test_pilih_sjf_tie_break_id(self) -> None:
        jobs = [Job("J2", 0, 3), Job("J1", 0, 3)]

        self.assertEqual(pilih_sjf(jobs), Job("J1", 0, 3))

    def test_pilih_fcfs_normal(self) -> None:
        jobs = [Job("J1", 2, 8), Job("J2", 0, 3), Job("J3", 1, 5)]

        self.assertEqual(pilih_fcfs(jobs), Job("J2", 0, 3))

    def test_pilih_fcfs_tie_break_id(self) -> None:
        jobs = [Job("J2", 0, 3), Job("J1", 0, 5)]

        self.assertEqual(pilih_fcfs(jobs), Job("J1", 0, 5))

    def test_antrean_satu_elemen(self) -> None:
        jobs = [Job("J1", 0, 3)]

        self.assertEqual(pilih_sjf(jobs), Job("J1", 0, 3))
        self.assertEqual(pilih_fcfs(jobs), Job("J1", 0, 3))

    def test_antrean_kosong(self) -> None:
        with self.assertRaisesRegex(ValueError, "kosong"):
            pilih_sjf([])
        with self.assertRaisesRegex(ValueError, "kosong"):
            pilih_fcfs([])

    def test_antrean_tidak_berubah(self) -> None:
        jobs = [Job("J1", 0, 3), Job("J2", 0, 1), Job("J3", 1, 2)]
        sebelum = list(jobs)

        pilih_sjf(jobs)
        self.assertEqual(jobs, sebelum)

        pilih_fcfs(jobs)
        self.assertEqual(jobs, sebelum)

    def test_aging_k_nol_sama_dengan_sjf_murni(self) -> None:
        jobs = [Job("J1", 0, 8), Job("J2", 3, 3), Job("J3", 1, 5)]
        pilih = buat_sjf_prioritas(k=0.0)

        self.assertEqual(pilih(jobs, 10), pilih_sjf(jobs))

    def test_aging_job_lama_mengalahkan_job_pendek_baru(self) -> None:
        besar = Job("BIG", 0, 10)
        kecil = Job("S1", 9, 2)
        jobs = [besar, kecil]

        # SJF murni memilih job kecil; dengan aging, job besar yang sudah
        # menunggu 10 menit (10 - 1*10 = 0) mengalahkan job kecil (2 - 1*1 = 1).
        self.assertEqual(pilih_sjf(jobs, 10), kecil)
        self.assertEqual(buat_sjf_prioritas(k=1.0)(jobs, 10), besar)

    def test_aging_belum_menunggu_tidak_mengubah_urutan(self) -> None:
        jobs = [Job("BIG", 5, 10), Job("S1", 5, 2)]

        self.assertEqual(buat_sjf_prioritas(k=1.0)(jobs, 5), Job("S1", 5, 2))

    def test_prioritas_darurat_didahulukan(self) -> None:
        biasa = Job("J1", 0, 2)
        darurat = Job("D1", 5, 9, darurat=True)
        jobs = [biasa, darurat]

        self.assertEqual(pilih_sjf(jobs, 5), biasa)
        self.assertEqual(
            buat_sjf_prioritas(utamakan_darurat=True)(jobs, 5), darurat
        )

    def test_prioritas_darurat_sesama_darurat_pilih_terpendek(self) -> None:
        jobs = [Job("D1", 0, 9, True), Job("D2", 1, 4, True), Job("J1", 0, 1)]
        pilih = buat_sjf_prioritas(utamakan_darurat=True)

        self.assertEqual(pilih(jobs, 2), Job("D2", 1, 4, True))

    def test_k_negatif_ditolak(self) -> None:
        with self.assertRaises(ValueError):
            buat_sjf_prioritas(k=-0.1)

    def test_prioritas_antrean_kosong(self) -> None:
        with self.assertRaisesRegex(ValueError, "kosong"):
            buat_sjf_prioritas(k=1.0)([], 0)


if __name__ == "__main__":
    unittest.main()
