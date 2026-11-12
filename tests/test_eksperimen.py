"""Tes untuk eksperimen banyak seed dan uji statistik."""

import math
import unittest

from eksperimen import (
    SKENARIO_EKSPERIMEN,
    bangun_dataset,
    jalankan_eksperimen,
    jalankan_uji,
    koreksi_holm,
    uji_berpasangan,
)


class TestUjiStatistik(unittest.TestCase):
    def test_koreksi_holm(self) -> None:
        hasil = koreksi_holm([0.01, 0.04, 0.03])

        self.assertAlmostEqual(hasil[0], 0.03)
        self.assertAlmostEqual(hasil[1], 0.06)
        self.assertAlmostEqual(hasil[2], 0.06)

    def test_koreksi_holm_nan_dibiarkan(self) -> None:
        hasil = koreksi_holm([0.01, float("nan")])

        self.assertAlmostEqual(hasil[0], 0.01)
        self.assertTrue(math.isnan(hasil[1]))

    def test_semua_selisih_nol_p_satu(self) -> None:
        hasil = uji_berpasangan([1, 2, 3, 4], [1, 2, 3, 4])

        self.assertEqual(hasil["p_wilcoxon"], 1.0)
        self.assertEqual(hasil["p_t"], 1.0)
        self.assertEqual(hasil["selisih_rata"], 0.0)

    def test_selisih_jelas_p_kecil(self) -> None:
        a = [float(x) for x in range(1, 21)]
        b = [x + 5 + (i % 3) * 0.1 for i, x in enumerate(a)]

        hasil = uji_berpasangan(a, b)

        self.assertLess(hasil["p_wilcoxon"], 0.001)
        self.assertLess(hasil["p_t"], 0.001)
        self.assertLess(hasil["selisih_rata"], 0)


class TestEksperimen(unittest.TestCase):
    def test_dataset_reprodusibel(self) -> None:
        jobs_1, armada_1 = bangun_dataset("ekstrem", 1234)
        jobs_2, armada_2 = bangun_dataset("ekstrem", 1234)

        self.assertEqual(jobs_1, jobs_2)
        self.assertEqual(armada_1, armada_2)

    def test_seed_berbeda_dataset_berbeda(self) -> None:
        jobs_1, _ = bangun_dataset("berat", 1)
        jobs_2, _ = bangun_dataset("berat", 2)

        self.assertNotEqual(jobs_1, jobs_2)

    def test_jalankan_eksperimen_dua_seed(self) -> None:
        mentah = jalankan_eksperimen(n_seed=2)

        # 6 skenario x 2 seed x 6 konfigurasi (4 utama + 2 ablasi)
        self.assertEqual(len(mentah), len(SKENARIO_EKSPERIMEN) * 2 * 6)
        self.assertEqual(mentah["konfigurasi"].nunique(), 6)

    def test_jalankan_uji_punya_kolom_wajib(self) -> None:
        mentah = jalankan_eksperimen(n_seed=3)

        uji = jalankan_uji(mentah)

        for kolom in (
            "perbandingan",
            "skenario",
            "metrik",
            "selisih_rata",
            "p_wilcoxon",
            "p_wilcoxon_holm",
            "signifikan",
            "arah",
        ):
            self.assertIn(kolom, uji.columns)
        self.assertFalse(uji.empty)


if __name__ == "__main__":
    unittest.main()
