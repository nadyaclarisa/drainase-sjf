"""Simulator event-driven untuk penjadwalan dan alokasi armada."""

from collections.abc import Callable
from dataclasses import dataclass

from models import Armada, HasilJob, HasilSimulasi, Job, LogAlokasi

FungsiJadwal = Callable[..., Job]
FungsiAlokasi = Callable[[Job, dict[str, int], list[str]], str | None]


@dataclass
class _JobAktif:
    """Job yang sedang dikerjakan di dalam simulator."""

    job: Job
    armada_id: str
    finish: int


def simulasikan(
    jobs: list[Job],
    armada_list: list[Armada],
    fungsi_jadwal: FungsiJadwal,
    fungsi_alokasi: FungsiAlokasi,
) -> HasilSimulasi:
    """Jalankan simulasi event-driven.

    ``fungsi_jadwal`` menerima antrean dan waktu simulasi saat ini, lalu
    mengembalikan satu job.
    ``fungsi_alokasi`` menerima job, sisa kapasitas per armada, dan urutan id
    armada; ia mengembalikan id armada atau None.
    """
    if not jobs:
        return HasilSimulasi()

    _validasi_input(jobs, armada_list)

    kapasitas_maks = max(
        (armada.kapasitas for armada in armada_list), default=-1
    )
    dapat_dijadwalkan: list[Job] = []
    tidak_terlayani: list[str] = []
    for job in jobs:
        if job.kebutuhan > kapasitas_maks:
            tidak_terlayani.append(job.id)
        else:
            dapat_dijadwalkan.append(job)

    if not dapat_dijadwalkan:
        return HasilSimulasi(
            tidak_terlayani=tidak_terlayani,
            total_waktu=0,
        )

    dapat_dijadwalkan.sort(key=lambda job: (job.arrival, job.id))
    sisa = {armada.id: armada.kapasitas for armada in armada_list}
    urutan = [armada.id for armada in armada_list]
    antrean: list[Job] = []
    job_aktif: list[_JobAktif] = []
    hasil_job: list[HasilJob] = []
    log_alokasi: list[LogAlokasi] = []
    indeks_job = 0
    waktu = min(job.arrival for job in jobs)

    while True:
        # 1. Lepas job yang selesai pada atau sebelum waktu sekarang.
        if job_aktif:
            masih_aktif: list[_JobAktif] = []
            for aktif in job_aktif:
                if aktif.finish <= waktu:
                    sisa[aktif.armada_id] += aktif.job.kebutuhan
                else:
                    masih_aktif.append(aktif)
            job_aktif = masih_aktif

        # 2. Masukkan job yang sudah arrival ke antrean.
        while (
            indeks_job < len(dapat_dijadwalkan)
            and dapat_dijadwalkan[indeks_job].arrival <= waktu
        ):
            antrean.append(dapat_dijadwalkan[indeks_job])
            indeks_job += 1

        # 3. Alokasikan selama fungsi jadwal memilih job yang muat.
        while antrean:
            kandidat = list(antrean)
            job_terpilih = fungsi_jadwal(kandidat, waktu)
            if job_terpilih is None:
                raise ValueError(
                    "Fungsi jadwal mengembalikan None padahal antrean tidak kosong."
                )
            if job_terpilih not in antrean:
                raise ValueError(
                    "Fungsi jadwal memilih job yang tidak ada di antrean."
                )

            armada_id = fungsi_alokasi(
                job_terpilih, dict(sisa), list(urutan)
            )
            if armada_id is None:
                # SJF ketat: jangan lompat ke job lain.
                break
            if armada_id not in sisa:
                raise ValueError(
                    f"Fungsi alokasi mengembalikan id armada tidak dikenal: "
                    f"{armada_id!r}."
                )
            if sisa[armada_id] < job_terpilih.kebutuhan:
                raise ValueError(
                    f"Fungsi alokasi memilih armada {armada_id} yang tidak "
                    f"mencukupi kebutuhan job {job_terpilih.id}."
                )

            antrean.remove(job_terpilih)
            sisa[armada_id] -= job_terpilih.kebutuhan
            finish = waktu + job_terpilih.burst
            hasil_job.append(
                HasilJob(
                    job_id=job_terpilih.id,
                    armada_id=armada_id,
                    arrival=job_terpilih.arrival,
                    burst=job_terpilih.burst,
                    kebutuhan=job_terpilih.kebutuhan,
                    start=waktu,
                    finish=finish,
                )
            )
            log_alokasi.append(LogAlokasi(waktu=waktu, sisa=dict(sisa)))
            job_aktif.append(_JobAktif(job_terpilih, armada_id, finish))

        # 4. Maju ke event berikutnya.
        next_arrival = (
            dapat_dijadwalkan[indeks_job].arrival
            if indeks_job < len(dapat_dijadwalkan)
            else None
        )
        next_finish = min(
            (aktif.finish for aktif in job_aktif), default=None
        )

        if next_arrival is None and next_finish is None:
            if antrean:
                raise RuntimeError(
                    "Antrean tidak kosong tetapi tidak ada event berikutnya."
                )
            break
        if next_arrival is None:
            waktu = next_finish
        elif next_finish is None:
            waktu = next_arrival
        else:
            waktu = min(next_arrival, next_finish)

    total_waktu = 0
    if hasil_job:
        total_waktu = max(
            hasil.finish for hasil in hasil_job
        ) - min(job.arrival for job in jobs)

    return HasilSimulasi(
        hasil_job=hasil_job,
        tidak_terlayani=tidak_terlayani,
        total_waktu=total_waktu,
        log_alokasi=log_alokasi,
    )


def _validasi_input(jobs: list[Job], armada_list: list[Armada]) -> None:
    if len({job.id for job in jobs}) != len(jobs):
        raise ValueError("ID job harus unik.")
    if len({armada.id for armada in armada_list}) != len(armada_list):
        raise ValueError("ID armada harus unik.")
