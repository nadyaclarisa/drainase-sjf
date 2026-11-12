"""Fungsi penjadwalan job.

Semua fungsi menerima ``antrean`` dan ``waktu`` (waktu simulasi saat ini,
opsional). ``waktu`` dibutuhkan oleh aging untuk menghitung lama menunggu.
"""

from collections.abc import Callable
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from models import Job


def pilih_sjf(antrean: list["Job"], waktu: int = 0) -> "Job":
    """Pilih job dengan burst terkecil, lalu arrival terkecil, lalu id terkecil.

    Antrean tidak diubah. Jika antrean kosong, ValueError akan dilempar.
    """
    if not antrean:
        raise ValueError("Antrean kosong: tidak ada job untuk dipilih.")
    return min(antrean, key=lambda job: (job.burst, job.arrival, job.id))


def pilih_fcfs(antrean: list["Job"], waktu: int = 0) -> "Job":
    """Pilih job dengan arrival terkecil, lalu id terkecil.

    Antrean tidak diubah. Jika antrean kosong, ValueError akan dilempar.
    """
    if not antrean:
        raise ValueError("Antrean kosong: tidak ada job untuk dipilih.")
    return min(antrean, key=lambda job: (job.arrival, job.id))


def buat_sjf_prioritas(
    k: float = 0.0, utamakan_darurat: bool = False
) -> Callable[..., "Job"]:
    """Buat fungsi penjadwal SJF dengan aging dan/atau prioritas darurat.

    Prioritas efektif job (nilai lebih kecil dipilih lebih dulu)::

        prioritas = burst - k * lama_menunggu,  lama_menunggu = max(0, waktu - arrival)

    - ``k = 0``: SJF murni (tanpa aging).
    - ``k > 0``: aging. Makin lama menunggu, makin kecil prioritas efektif,
      sehingga job besar tidak tertahan selamanya (anti-starvation).
    - ``utamakan_darurat = True``: job ``darurat=True`` selalu dipilih lebih
      dulu daripada job biasa; di antara sesama kelas dipakai aturan di atas.

    Tie-break: arrival terkecil, lalu id terkecil.
    """
    if k < 0:
        raise ValueError("Koefisien aging k tidak boleh negatif.")

    def pilih(antrean: list["Job"], waktu: int = 0) -> "Job":
        if not antrean:
            raise ValueError("Antrean kosong: tidak ada job untuk dipilih.")

        def kunci(job: "Job") -> tuple:
            menunggu = max(0, waktu - job.arrival)
            kelas = 0 if (not utamakan_darurat or job.darurat) else 1
            return (kelas, job.burst - k * menunggu, job.arrival, job.id)

        return min(antrean, key=kunci)

    return pilih
