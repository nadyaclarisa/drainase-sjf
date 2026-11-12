# AGENTS.md

## Status proyek

Implementasi simulasi sudah berjalan: models, scheduler (SJF, FCFS), allocator
(Worst-Fit, First-Fit), simulator, metrics, main, generator dataset, dan tes unit.

## Perintah

- Pasang dependensi: `pip install -r requirements.txt`
- Jalankan semua skenario: `python main.py`
- Jalankan satu skenario: `python main.py --skenario <nama>`
- Semua tes: `python -m unittest discover -s tests`
- Satu berkas tes: `python -m unittest tests.test_scheduler` (jalankan dari folder root proyek)

## Catatan

- Python 3.10+ (memakai sintaks `X | None`).
- Urutan armada pada simulasi adalah urut id.
- Tes generator dataset menulis ulang `data/skenario/*.csv` (hasil identik karena seed tetap).
- Jangan commit `__pycache__/` dan `.venv/` (sudah ada di `.gitignore`).
