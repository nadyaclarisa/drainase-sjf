"""Fungsi penjadwalan job."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from models import Job


def pilih_sjf(antrean: list["Job"]) -> "Job":
    """Pilih job dengan burst terkecil, lalu arrival terkecil, lalu id terkecil.

    Antrean tidak diubah. Jika antrean kosong, ValueError akan dilempar.
    """
    if not antrean:
        raise ValueError("Antrean kosong: tidak ada job untuk dipilih.")
    return min(antrean, key=lambda job: (job.burst, job.arrival, job.id))


def pilih_fcfs(antrean: list["Job"]) -> "Job":
    """Pilih job dengan arrival terkecil, lalu id terkecil.

    Antrean tidak diubah. Jika antrean kosong, ValueError akan dilempar.
    """
    if not antrean:
        raise ValueError("Antrean kosong: tidak ada job untuk dipilih.")
    return min(antrean, key=lambda job: (job.arrival, job.id))
