"""Generator skenario simulasi armada drainase.

Semua angka dihasilkan dengan random.Random(seed) agar reprodusibel.
Seed tetap per skenario, semua bilangan bulat, dibulatkan, dan minimal 1.
Output: pasangan files jobs_<nama>.csv dan armada_<nama>.csv di data/skenario/.

Burst time TIDAK lagi diacak langsung, tetapi dihitung dari tiga variabel:

    burst = round(ALPHA * volume + BETA * panjang + GAMMA * akses)   (minimal 1)

dengan volume sedimen (m3), panjang saluran (m), dan faktor akses lokasi
(1 = mudah, 2 = sedang, 3 = sulit). ALPHA, BETA, GAMMA adalah asumsi model
(menit per satuan), bukan hasil pengukuran lapangan.
"""

import csv
import random
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "skenario"

# Koefisien estimasi burst time (menit per satuan). Asumsi model.
ALPHA = 0.3   # menit per m3 sedimen
BETA = 0.05   # menit per meter saluran
GAMMA = 1.0   # menit per tingkat kesulitan akses (1-3)

JOBS_HEADER = [
    "id",
    "lokasi",
    "arrival",
    "volume",
    "panjang",
    "akses",
    "burst",
    "kebutuhan",
    "darurat",
]
IDX_KEBUTUHAN = JOBS_HEADER.index("kebutuhan")
ARMADA_HEADER = ["id", "jenis", "kapasitas"]

LOKASI = [
    "Jl. Merdeka",
    "Jl. Sudirman",
    "Jl. Diponegoro",
    "Jl. Ahmad Yani",
    "Jl. Veteran",
    "Jl. Gajah Mada",
    "Jl. Thamrin",
    "Jl. Hayam Wuruk",
    "Jl. Pintu Besar",
    "Jl. Kali Besar",
]

JENIS_ARMADA = [
    "truk vacuum",
    "ekskavator kecil",
    "kru manual",
    "truk tong",
    "sapu jalan",
]


def _tulis_csv(path: Path, header: list[str], rows: list[list]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def _bulat_int(x: float) -> int:
    return max(1, int(round(x)))


def _perturb(x: int, rng: random.Random, pct: float = 0.20) -> int:
    faktor = 1 + rng.uniform(-pct, pct)
    return _bulat_int(x * faktor)


def hitung_burst(
    volume: float,
    panjang: float,
    akses: float,
    alpha: float = ALPHA,
    beta: float = BETA,
    gamma: float = GAMMA,
) -> int:
    """Estimasi burst time (menit): alpha*volume + beta*panjang + gamma*akses."""
    return _bulat_int(alpha * volume + beta * panjang + gamma * akses)


# Profil variabel per jenis beban: (rentang volume, rentang panjang, rentang akses).
PROFIL_RINGAN = ((1, 5), (10, 40), (1, 2))
PROFIL_NORMAL = ((1, 12), (10, 100), (1, 3))
PROFIL_DARURAT = ((1, 4), (10, 40), (1, 2))
PROFIL_KECIL = ((1, 2), (10, 20), (1, 1))
PROFIL_BESAR = ((35, 55), (150, 250), (2, 3))


def _baris_job(
    rng: random.Random,
    id_: str,
    arrival: int,
    profil: tuple,
    kebutuhan: int,
    darurat: str = "False",
    alpha: float = ALPHA,
    beta: float = BETA,
    gamma: float = GAMMA,
) -> list:
    """Satu baris job; burst dihitung dari volume, panjang, dan akses."""
    (v_min, v_maks), (p_min, p_maks), (a_min, a_maks) = profil
    volume = rng.randint(v_min, v_maks)
    panjang = rng.randint(p_min, p_maks)
    akses = rng.randint(a_min, a_maks)
    burst = hitung_burst(volume, panjang, akses, alpha, beta, gamma)
    return [
        id_,
        rng.choice(LOKASI),
        arrival,
        volume,
        panjang,
        akses,
        burst,
        kebutuhan,
        darurat,
    ]


def buat_ringan(rng: random.Random) -> tuple[list[list], list[list]]:
    """10 job, kapasitas cukup."""
    jobs = [
        _baris_job(
            rng, f"J{i+1}", rng.randint(0, 5), PROFIL_RINGAN, rng.randint(1, 6)
        )
        for i in range(10)
    ]
    armada = [
        [f"A{i+1}", rng.choice(JENIS_ARMADA), rng.randint(8, 12)]
        for i in range(rng.randint(3, 5))
    ]
    return jobs, armada


def buat_berat(rng: random.Random) -> tuple[list[list], list[list]]:
    """100 job, kapasitas cukup."""
    jobs = [
        _baris_job(
            rng, f"J{i+1}", rng.randint(0, 50), PROFIL_NORMAL, rng.randint(1, 8)
        )
        for i in range(100)
    ]
    armada = [
        [f"A{i+1}", rng.choice(JENIS_ARMADA), rng.randint(10, 15)]
        for i in range(rng.randint(5, 8))
    ]
    return jobs, armada


def buat_kapasitas_terbatas(rng: random.Random) -> tuple[list[list], list[list]]:
    """50 job, armada sedikit dan kecil; 2-3 job sengaja tidak terlayani."""
    jobs = [
        _baris_job(
            rng, f"J{i+1}", rng.randint(0, 30), PROFIL_NORMAL, rng.randint(1, 6)
        )
        for i in range(50)
    ]
    # Sengaja masukkan 2-3 job dengan kebutuhan > kapasitas armada terbesar.
    for _ in range(rng.randint(2, 3)):
        idx = rng.randrange(50)
        jobs[idx][IDX_KEBUTUHAN] = rng.randint(7, 10)
    armada = [
        [f"A{i+1}", rng.choice(JENIS_ARMADA), rng.randint(4, 6)]
        for i in range(rng.randint(2, 3))
    ]
    return jobs, armada


def buat_darurat(rng: random.Random) -> tuple[list[list], list[list]]:
    """30 job + beberapa job darurat=True dengan arrival di tengah simulasi."""
    jobs = [
        _baris_job(
            rng, f"J{i+1}", rng.randint(0, 20), PROFIL_DARURAT, rng.randint(1, 6)
        )
        for i in range(30)
    ]
    for i in range(rng.randint(3, 5)):
        jobs.append(
            _baris_job(
                rng,
                f"D{i+1}",
                rng.randint(10, 15),
                PROFIL_DARURAT,
                rng.randint(1, 5),
                darurat="True",
            )
        )
    armada = [
        [f"A{i+1}", rng.choice(JENIS_ARMADA), rng.randint(6, 10)]
        for i in range(4)
    ]
    return jobs, armada


def buat_darurat_padat(rng: random.Random) -> tuple[list[list], list[list]]:
    """Beban padat (armada sedikit) + 5 job darurat di tengah antrean."""
    jobs = [
        _baris_job(
            rng, f"J{i+1}", rng.randint(0, 20), PROFIL_NORMAL, rng.randint(1, 6)
        )
        for i in range(60)
    ]
    for i in range(5):
        jobs.append(
            _baris_job(
                rng,
                f"D{i+1}",
                rng.randint(10, 15),
                PROFIL_DARURAT,
                rng.randint(1, 5),
                darurat="True",
            )
        )
    armada = [
        [f"A{i+1}", rng.choice(JENIS_ARMADA), rng.randint(6, 8)]
        for i in range(2)
    ]
    return jobs, armada


def buat_ekstrem(rng: random.Random) -> tuple[list[list], list[list]]:
    """Banyak burst besar + sedikit burst kecil (worst-case SJF)."""
    n_job = 60
    n_kecil = n_job // 4
    jobs = []
    for i in range(n_job):
        profil = PROFIL_KECIL if i < n_kecil else PROFIL_BESAR
        jobs.append(
            _baris_job(
                rng, f"J{i+1}", rng.randint(0, 20), profil, rng.randint(1, 6)
            )
        )
    rng.shuffle(jobs)
    armada = [
        [f"A{i+1}", rng.choice(JENIS_ARMADA), rng.randint(8, 12)]
        for i in range(3)
    ]
    return jobs, armada


def buat_sensitivitias(
    rng: random.Random, variasi: int
) -> tuple[list[list], list[list]]:
    """Varian 'berat': koefisien burst (ALPHA, BETA, GAMMA) dan arrival,
    kebutuhan, kapasitas diperturbasi +-20%."""
    alpha = ALPHA * (1 + rng.uniform(-0.20, 0.20))
    beta = BETA * (1 + rng.uniform(-0.20, 0.20))
    gamma = GAMMA * (1 + rng.uniform(-0.20, 0.20))
    jobs = [
        _baris_job(
            rng,
            f"J{i+1}",
            _perturb(rng.randint(0, 50), rng),
            PROFIL_NORMAL,
            _perturb(rng.randint(1, 8), rng),
            alpha=alpha,
            beta=beta,
            gamma=gamma,
        )
        for i in range(100)
    ]
    armada = [
        [f"A{i+1}", rng.choice(JENIS_ARMADA), _perturb(rng.randint(10, 15), rng)]
        for i in range(rng.randint(5, 8))
    ]
    return jobs, armada


SCENARIOS = {
    "ringan": (1, lambda rng: buat_ringan(rng)),
    "berat": (2, lambda rng: buat_berat(rng)),
    "kapasitas_terbatas": (3, lambda rng: buat_kapasitas_terbatas(rng)),
    "darurat": (4, lambda rng: buat_darurat(rng)),
    "ekstrem": (5, lambda rng: buat_ekstrem(rng)),
    "darurat_padat": (9, lambda rng: buat_darurat_padat(rng)),
    "sensitivitias_1": (6, lambda rng: buat_sensitivitias(rng, 1)),
    "sensitivitias_2": (7, lambda rng: buat_sensitivitias(rng, 2)),
    "sensitivitias_3": (8, lambda rng: buat_sensitivitias(rng, 3)),
}


def generate_all() -> None:
    """Hasilkan semua skenario ke data/skenario/."""
    for nama, (seed, fungsi) in SCENARIOS.items():
        rng = random.Random(seed)
        jobs, armada = fungsi(rng)
        _tulis_csv(DATA_DIR / f"jobs_{nama}.csv", JOBS_HEADER, jobs)
        _tulis_csv(DATA_DIR / f"armada_{nama}.csv", ARMADA_HEADER, armada)


def main() -> None:
    generate_all()
    print("Hasil generate dataset:")
    print(f"{'skenario':<22} {'jobs':>6} {'armada':>8}")
    for nama in SCENARIOS:
        path_jobs = DATA_DIR / f"jobs_{nama}.csv"
        path_armada = DATA_DIR / f"armada_{nama}.csv"
        with open(path_jobs, encoding="utf-8") as f:
            n_jobs = sum(1 for _ in f) - 1
        with open(path_armada, encoding="utf-8") as f:
            n_armada = sum(1 for _ in f) - 1
        print(f"{nama:<22} {n_jobs:>6} {n_armada:>8}")


if __name__ == "__main__":
    main()
