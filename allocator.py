"""Fungsi alokasi armada untuk job."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from models import Job


def worst_fit(job: "Job", sisa: dict[str, int], urutan: list[str]) -> str | None:
    """Pilih armada dengan sisa kapasitas terbesar yang masih mencukupi job.

    Hanya armada yang disebut dalam ``urutan`` yang dipertimbangkan. Jika ada
    beberapa armada dengan sisa yang sama, id terkecil yang dipilih. Fungsi
    tidak mengubah ``sisa`` maupun ``urutan``.
    """
    kandidat = [
        armada_id
        for armada_id in urutan
        if sisa.get(armada_id, -1) >= job.kebutuhan
    ]
    if not kandidat:
        return None
    return min(kandidat, key=lambda armada_id: (-sisa[armada_id], armada_id))


def first_fit(job: "Job", sisa: dict[str, int], urutan: list[str]) -> str | None:
    """Pilih armada pertama dalam ``urutan`` yang masih mencukupi job.

    Fungsi tidak mengubah ``sisa`` maupun ``urutan``.
    """
    for armada_id in urutan:
        if sisa.get(armada_id, -1) >= job.kebutuhan:
            return armada_id
    return None
