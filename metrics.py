"""Perhitungan metrik simulasi."""

from models import Armada, HasilJob, HasilSimulasi, Job, LogAlokasi


def hitung_metrik(
    hasil: HasilSimulasi,
    jobs: list[Job],
    armada_list: list[Armada],
) -> dict[str, float]:
    """Hitung metrik simulasi dari hasil.

    Rumus:
        avg_waiting = rata-rata waiting_time job terlayani (0 jika kosong)
        avg_turnaround = rata-rata turnaround_time job terlayani (0 jika kosong)
        max_waiting = waiting_time terbesar job terlayani
                      (indikator starvation; 0 jika kosong)
        utilisasi = sum(kebutuhan x burst job terlayani)
                    / (sum kapasitas armada x total_waktu);
                    0 jika total_waktu = 0
        fragmentasi = rata-rata (1 - sisa_terbesar / total_sisa)
                      di seluruh log_alokasi;
                      entri dengan total_sisa = 0 bernilai 0;
                      0 jika log kosong
        kapasitas_cadangan = rata-rata sisa terbesar di seluruh log_alokasi
                             (0 jika log kosong)
        avg_waiting_darurat = rata-rata waiting_time job darurat yang terlayani
                              (NaN jika tidak ada job darurat terlayani)
        jumlah_tidak_terlayani = jumlah id dalam hasil.tidak_terlayani
    """
    served = hasil.hasil_job

    if served:
        avg_waiting = sum(item.waiting_time for item in served) / len(served)
        avg_turnaround = (
            sum(item.turnaround_time for item in served) / len(served)
        )
        max_waiting = max(item.waiting_time for item in served)
    else:
        avg_waiting = 0.0
        avg_turnaround = 0.0
        max_waiting = 0.0

    id_darurat = {job.id for job in jobs if job.darurat}
    waiting_darurat = [
        item.waiting_time for item in served if item.job_id in id_darurat
    ]
    if waiting_darurat:
        avg_waiting_darurat = sum(waiting_darurat) / len(waiting_darurat)
    else:
        avg_waiting_darurat = float("nan")

    total_kapasitas = sum(armada.kapasitas for armada in armada_list)
    total_kerja = sum(item.kebutuhan * item.burst for item in served)
    if hasil.total_waktu == 0:
        utilisasi = 0.0
    else:
        utilisasi = total_kerja / (total_kapasitas * hasil.total_waktu)

    if not hasil.log_alokasi:
        fragmentasi = 0.0
        kapasitas_cadangan = 0.0
    else:
        fragmentasi_total = 0.0
        cadangan_total = 0.0
        for log in hasil.log_alokasi:
            sisa_list = list(log.sisa.values())
            total_sisa = sum(sisa_list)
            sisa_terbesar = max(sisa_list) if sisa_list else 0
            if total_sisa == 0:
                fragmentasi_entry = 0.0
            else:
                fragmentasi_entry = 1 - sisa_terbesar / total_sisa
            fragmentasi_total += fragmentasi_entry
            cadangan_total += sisa_terbesar
        fragmentasi = fragmentasi_total / len(hasil.log_alokasi)
        kapasitas_cadangan = cadangan_total / len(hasil.log_alokasi)

    return {
        "avg_waiting": avg_waiting,
        "avg_turnaround": avg_turnaround,
        "max_waiting": max_waiting,
        "avg_waiting_darurat": avg_waiting_darurat,
        "utilisasi": utilisasi,
        "fragmentasi": fragmentasi,
        "kapasitas_cadangan": kapasitas_cadangan,
        "jumlah_tidak_terlayani": len(hasil.tidak_terlayani),
    }
