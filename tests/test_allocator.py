"""Tes unit untuk allocator."""

import unittest
from dataclasses import dataclass

from allocator import first_fit, worst_fit


@dataclass(frozen=True)
class Job:
    """Fixture minimal; allocator hanya membutuhkan atribut kebutuhan."""

    kebutuhan: int


class TestAllocator(unittest.TestCase):
    def test_worst_fit_dan_first_fit_memilih_armada_berbeda(self) -> None:
        job = Job(kebutuhan=4)
        sisa = {"A1": 5, "A2": 6, "A3": 4}
        urutan = ["A1", "A2", "A3"]

        pilihan_first_fit = first_fit(job, sisa, urutan)
        pilihan_worst_fit = worst_fit(job, sisa, urutan)

        self.assertEqual(pilihan_first_fit, "A1")
        self.assertEqual(pilihan_worst_fit, "A2")
        self.assertNotEqual(pilihan_first_fit, pilihan_worst_fit)

    def test_exact_fit(self) -> None:
        job = Job(kebutuhan=4)
        sisa = {"A1": 4, "A2": 3}
        urutan = ["A1", "A2"]

        self.assertEqual(first_fit(job, sisa, urutan), "A1")
        self.assertEqual(worst_fit(job, sisa, urutan), "A1")

    def test_tidak_ada_armada_yang_cukup(self) -> None:
        job = Job(kebutuhan=4)
        sisa = {"A1": 3, "A2": 2}
        urutan = ["A1", "A2"]

        self.assertIsNone(first_fit(job, sisa, urutan))
        self.assertIsNone(worst_fit(job, sisa, urutan))

    def test_worst_fit_tie_sisa_sama_memilih_id_terkecil(self) -> None:
        job = Job(kebutuhan=4)
        sisa = {"A1": 5, "A2": 5, "A3": 4}
        urutan = ["A2", "A1", "A3"]

        self.assertEqual(worst_fit(job, sisa, urutan), "A1")

    def test_first_fit_mengikuti_urutan(self) -> None:
        job = Job(kebutuhan=4)
        sisa = {"A1": 5, "A2": 6}
        urutan = ["A2", "A1"]

        self.assertEqual(first_fit(job, sisa, urutan), "A2")

    def test_input_tidak_berubah(self) -> None:
        job = Job(kebutuhan=4)
        sisa = {"A1": 5, "A2": 6, "A3": 4}
        urutan = ["A1", "A2", "A3"]
        sisa_sebelum = dict(sisa)
        urutan_sebelum = list(urutan)

        first_fit(job, sisa, urutan)
        worst_fit(job, sisa, urutan)

        self.assertEqual(sisa, sisa_sebelum)
        self.assertEqual(urutan, urutan_sebelum)


if __name__ == "__main__":
    unittest.main()
