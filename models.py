"""Model data dan loader CSV untuk simulasi armada drainase."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd


@dataclass
class Job:
    """Job pembersihan drainase."""

    id: str
    lokasi: str
    arrival: int
    burst: int
    kebutuhan: int
    darurat: bool = False
    start: int | None = None
    finish: int | None = None
    armada_id: str | None = None

    def __post_init__(self) -> None:
        if not self.id:
            raise ValueError("ID job tidak boleh kosong.")
        if self.arrival < 0:
            raise ValueError(f"Arrival job {self.id} tidak boleh negatif.")
        if self.burst < 0:
            raise ValueError(f"Burst job {self.id} tidak boleh negatif.")
        if self.kebutuhan < 0:
            raise ValueError(f"Kebutuhan job {self.id} tidak boleh negatif.")

    @property
    def waiting_time(self) -> int | None:
        """Waiting time job, atau None jika job belum mulai."""
        if self.start is None:
            return None
        return self.start - self.arrival

    @property
    def turnaround_time(self) -> int | None:
        """Turnaround time job, atau None jika job belum selesai."""
        if self.finish is None:
            return None
        return self.finish - self.arrival


@dataclass
class Armada:
    """Armada pembersih dengan kapasitas slot."""

    id: str
    jenis: str
    kapasitas: int
    sisa: int = field(init=False)
    free_at: int = 0
    busy_time: int = 0

    def __post_init__(self) -> None:
        if not self.id:
            raise ValueError("ID armada tidak boleh kosong.")
        if self.kapasitas < 0:
            raise ValueError(f"Kapasitas armada {self.id} tidak boleh negatif.")
        if self.free_at < 0:
            raise ValueError(f"free_at armada {self.id} tidak boleh negatif.")
        if self.busy_time < 0:
            raise ValueError(f"busy_time armada {self.id} tidak boleh negatif.")
        self.sisa = self.kapasitas


@dataclass(frozen=True)
class HasilJob:
    """Hasil penjadwalan satu job."""

    job_id: str
    armada_id: str
    arrival: int
    burst: int
    kebutuhan: int
    start: int
    finish: int

    @property
    def waiting_time(self) -> int:
        """Waiting time job yang sudah dijadwalkan."""
        return self.start - self.arrival

    @property
    def turnaround_time(self) -> int:
        """Turnaround time job yang sudah dijadwalkan."""
        return self.finish - self.arrival


@dataclass(frozen=True)
class LogAlokasi:
    """Catatan sisa kapasitas semua armada setelah satu keputusan alokasi."""

    waktu: int
    sisa: dict[str, int]


@dataclass
class HasilSimulasi:
    """Hasil lengkap satu kali simulasi."""

    hasil_job: list[HasilJob] = field(default_factory=list)
    tidak_terlayani: list[str] = field(default_factory=list)
    total_waktu: int = 0
    log_alokasi: list[LogAlokasi] = field(default_factory=list)


def _validasi_kolom(data: pd.DataFrame, wajib: set[str], path: str | Path) -> None:
    hilang = sorted(wajib - set(data.columns))
    if hilang:
        raise ValueError(
            f"Kolom wajib tidak ditemukan di {path}: {', '.join(hilang)}"
        )


def _baca_teks(nilai: Any, nama: str, path: str | Path, nomor: int) -> str:
    if pd.isna(nilai):
        raise ValueError(f"Nilai {nama} kosong pada baris data ke-{nomor} di {path}.")
    teks = str(nilai).strip()
    if not teks:
        raise ValueError(f"Nilai {nama} kosong pada baris data ke-{nomor} di {path}.")
    return teks


def _baca_int(nilai: Any, nama: str, path: str | Path, nomor: int) -> int:
    if pd.isna(nilai):
        raise ValueError(f"Nilai {nama} kosong pada baris data ke-{nomor} di {path}.")
    try:
        angka = float(nilai)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            f"Nilai {nama} pada baris data ke-{nomor} di {path} harus berupa angka."
        ) from exc
    if not angka.is_integer():
        raise ValueError(
            f"Nilai {nama} pada baris data ke-{nomor} di {path} harus bilangan bulat."
        )
    hasil = int(angka)
    if hasil < 0:
        raise ValueError(
            f"Nilai {nama} pada baris data ke-{nomor} di {path} tidak boleh negatif."
        )
    return hasil


def _baca_bool(nilai: Any, nama: str, path: str | Path, nomor: int) -> bool:
    if pd.isna(nilai):
        return False
    if isinstance(nilai, bool):
        return nilai
    teks = str(nilai).strip().lower()
    if teks in {"true", "1", "ya", "yes", "y"}:
        return True
    if teks in {"false", "0", "tidak", "no", "n"}:
        return False
    raise ValueError(
        f"Nilai {nama} pada baris data ke-{nomor} di {path} harus berupa boolean."
    )


def _pastikan_id_unik(ids: list[str], jenis: str) -> None:
    duplikat = sorted({id_ for id_ in ids if ids.count(id_) > 1})
    if duplikat:
        raise ValueError(f"ID {jenis} duplikat: {', '.join(duplikat)}")


def load_jobs(path: str | Path) -> list[Job]:
    """Muat job dari CSV.

    Kolom wajib: id, lokasi, arrival, burst, kebutuhan.
    Kolom opsional: darurat (default False).
    """
    data = pd.read_csv(path)
    _validasi_kolom(data, {"id", "lokasi", "arrival", "burst", "kebutuhan"}, path)

    jobs: list[Job] = []
    for nomor, baris in enumerate(data.to_dict(orient="records"), start=1):
        jobs.append(
            Job(
                id=_baca_teks(baris["id"], "id", path, nomor),
                lokasi=_baca_teks(baris["lokasi"], "lokasi", path, nomor),
                arrival=_baca_int(baris["arrival"], "arrival", path, nomor),
                burst=_baca_int(baris["burst"], "burst", path, nomor),
                kebutuhan=_baca_int(
                    baris["kebutuhan"], "kebutuhan", path, nomor
                ),
                darurat=_baca_bool(
                    baris.get("darurat", False), "darurat", path, nomor
                ),
            )
        )

    _pastikan_id_unik([job.id for job in jobs], "job")
    return jobs


def load_armada(path: str | Path) -> list[Armada]:
    """Muat armada dari CSV dengan kolom wajib id, jenis, kapasitas."""
    data = pd.read_csv(path)
    _validasi_kolom(data, {"id", "jenis", "kapasitas"}, path)

    armada_list: list[Armada] = []
    for nomor, baris in enumerate(data.to_dict(orient="records"), start=1):
        armada_list.append(
            Armada(
                id=_baca_teks(baris["id"], "id", path, nomor),
                jenis=_baca_teks(baris["jenis"], "jenis", path, nomor),
                kapasitas=_baca_int(
                    baris["kapasitas"], "kapasitas", path, nomor
                ),
            )
        )

    _pastikan_id_unik([armada.id for armada in armada_list], "armada")
    return armada_list
