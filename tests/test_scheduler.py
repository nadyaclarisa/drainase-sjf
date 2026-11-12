"""Tes unit untuk scheduler."""

import unittest
from dataclasses import dataclass

from scheduler import pilih_fcfs, pilih_sjf


@dataclass(frozen=True)
class Job:
    """Fixture minimal untuk menguji scheduler.

    models.py belum diisi dan instruksi melarang mengubah file lain, sehingga
    tes memakai objek dengan atribut yang dibutuhkan scheduler.
    """

    id: str
    arrival: float
    burst: float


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


if __name__ == "__main__":
    unittest.main()
