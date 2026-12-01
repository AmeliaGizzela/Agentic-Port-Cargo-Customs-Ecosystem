# 📝 Catatan Projek — Agentic Port, Cargo & Customs Ecosystem

**Kelompok 1 · Case Study 10 — International Port, Shipping and Customs Ecosystem**
Mata kuliah *AI Agentic Technology Systems for Digital Enterprise Ecosystem*

> **Ini catatan bersama — semua anggota boleh edit.**
> - Edit langsung di GitHub (buka file ini → ikon ✏️ → *Commit changes*), atau edit di laptop lalu `git pull` → edit → `git commit` → `git push`.
> - Selalu `git pull` dulu sebelum edit supaya tidak bentrok.
> - Kalau mengubah sesuatu yang penting, tambahkan satu baris di **[Log perubahan](#11-log-perubahan-catatan)** paling bawah.
> - Tanda `_(isi)_` artinya bagian itu masih kosong dan perlu diisi.
> - Catatan ini **ringkasan kerja tim**. Detail lengkap tetap ada di dokumen lain (lihat bagian 1).

---

## Daftar isi
1. [Dokumen penting](#1-dokumen-penting)
2. [Ringkasan projek](#2-ringkasan-projek)
3. [Anggota & pembagian tugas](#3-anggota--pembagian-tugas)
4. [Cara menjalankan](#4-cara-menjalankan)
5. [Peta sistem (6 server + 6 dashboard)](#5-peta-sistem-6-server--6-dashboard)
6. [Skenario & hasil utama](#6-skenario--hasil-utama)
7. [Status Git & branch](#7-status-git--branch)
8. [To-do & hal yang perlu dicek](#8-to-do--hal-yang-perlu-dicek)
9. [Masalah umum & solusinya](#9-masalah-umum--solusinya)
10. [Catatan rapat](#10-catatan-rapat)
11. [Log perubahan catatan](#11-log-perubahan-catatan)

---

## 1. Dokumen penting

| File | Isi | Kapan dibaca |
|---|---|---|
| [`README.md`](README.md) | Cara install, run, demo cepat, struktur folder | Pertama kali setup |
| [`docs/LAPORAN.md`](docs/LAPORAN.md) | Laporan lengkap (business problem, arsitektur, model AI, evaluasi, testing) | Menulis/merevisi laporan |
| [`CATATAN_PRESENTASI.md`](CATATAN_PRESENTASI.md) | Alur slide, skrip demo, angka kunci, antisipasi pertanyaan dosen | Latihan presentasi |
| [`Presentasi_Agentic_Port_Ecosystem.pptx`](Presentasi_Agentic_Port_Ecosystem.pptx) | Slide presentasi | Presentasi |
| [`results/evaluation_summary.md`](results/evaluation_summary.md) | Tabel KPI 9 skenario × 3 strategi (dihasilkan otomatis) | Bagian hasil evaluasi |
| [`results/`](results/) | Grafik `chart_*.png` + CSV hasil evaluasi | Slide hasil |
| [`docs/screenshots/`](docs/screenshots/) | Screenshot tiap dashboard (cadangan kalau demo gagal) | Slide & backup demo |

Link repo GitHub: https://github.com/AmeliaGizzela/Agentic-Port-Cargo-Customs-Ecosystem

---

## 2. Ringkasan projek

Prototipe **sistem multi-agen** yang menghubungkan **5 organisasi pelabuhan fiktif** + **1 Global Agentic Control Center**.
Tiap organisasi punya server, database SQLite, format API, dan aturan governance sendiri. Agen-agennya berkomunikasi
lewat pesan bergaya **A2A** dan memanggil tools bergaya **MCP** untuk menangani gangguan: kapal terlambat, konflik
dermaga, dokumen tidak lengkap, pemeriksaan Bea Cukai, dan penjemputan kontainer.

**Tiga pesan utama:**
1. **Heterogen sungguhan:** 6 server terpisah, 5 database, 5 format API (JSON camelCase, SQL snake_case, envelope PascalCase, XML bahasa Indonesia, JSON ISO).
2. **Kolaborasi menang:** objektif global J rata-rata **21% lebih baik dari static** (skenario gangguan) dan **28,1% lebih baik dari local** (9 skenario).
3. **Aman & patuh:** AI Bea Cukai hanya merekomendasikan; **0 rilis tanpa persetujuan manusia** di 27 run.

**Penting diingat:** semua perusahaan **fiktif**, semua data **sintetis** (seed 42). A2A/MCP di sini adalah kontrak JSON
yang *terinspirasi* spesifikasinya, bukan implementasi penuh.

---

## 3. Anggota & pembagian tugas

> Isi nama masing-masing. Pembagian bagian presentasi di bawah diambil dari usulan di `CATATAN_PRESENTASI.md`, silakan diubah.

| Pembicara | Nama | Bagian presentasi | Bagian kode / laporan yang dipegang |
|---|---|---|---|
| A | _(isi)_ | Pembukaan + business problem + 5 perusahaan | _(isi)_ |
| B | _(isi)_ | Arsitektur, A2A/MCP, governance, heterogenitas | _(isi)_ |
| C | _(isi)_ | Model AI: OceanLine (ETA), SmartPort (MIP), GlobalCargo (VRPTW) | _(isi)_ |
| D | _(isi)_ | Model AI: ImportExport (NLP), Customs (Isolation Forest), negosiasi & mediasi, schema mapping | _(isi)_ |
| E | _(isi)_ | Demo live + hasil evaluasi + testing + penutup | _(isi)_ |

**Tanggal penting**

| Apa | Tanggal | Catatan |
|---|---|---|
| Deadline pengumpulan | _(isi)_ | |
| Presentasi | _(isi)_ | |
| Latihan bareng | _(isi)_ | |

---

## 4. Cara menjalankan

Butuh **Python 3.11+**. Buka terminal di folder `agentic_port_ecosystem`:

```powershell
python -m pip install -r requirements.txt
```

```powershell
python -m data.generate_synthetic
```

```powershell
python run_all.py --open
```

- `run_all.py` menyalakan 6 server FastAPI + 6 dashboard Streamlit. Run pertama melatih model ML (±30 detik). Log ada di `logs/`.
- `python run_all.py --no-dash` = hanya server API (dipakai untuk test integrasi).
- Berhenti: `Ctrl+C`. Di Windows bisa juga klik ganda `run_all.bat`, atau di VS Code tekan `F5`.

**Evaluasi & test**

```powershell
python -m simulation.run_evaluation
```

```powershell
python -m pytest tests -v
```

- Test integrasi butuh `python run_all.py --no-dash` jalan di terminal lain.
- **Jangan** jalankan test integrasi saat demo, karena test itu me-reset state simulasi.

**Opsional: kapal nyata (AIS)**
Salin `.env.example` jadi `.env`, isi `AISSTREAM_API_KEY=` dengan kunci gratis dari https://aisstream.io.
File `.env` **tidak ikut ke GitHub** (sudah di `.gitignore`), jadi tiap orang isi kuncinya sendiri. Tanpa kunci, fitur
ini otomatis nonaktif.

---

## 5. Peta sistem (6 server + 6 dashboard)

| Sistem | API | Dashboard | AI / algoritma | File utama | Role login |
|---|---|---|---|---|---|
| 🌐 Control Center | :8000 | :8500 | Message bus A2A, mediator Nash bargaining, objektif J | `control_center/` | Ecosystem Admin, Auditor |
| 🚢 OceanLine | :8001 | :8501 | Gradient Boosting prediksi ETA (+ layer AIS) | `enterprises/oceanline/eta_model.py`, `ais_feed.py` | Fleet Operator, Commercial Manager, Viewer |
| ⚓ SmartPort | :8002 | :8502 | Mixed-Integer Programming (berth allocation) | `enterprises/smartport/berth_mip.py` | Port Planner, Yard Supervisor, Viewer |
| 🚚 GlobalCargo | :8003 | :8503 | VRPTW + local search, Dijkstra | `enterprises/globalcargo/vrp.py` | Logistics Manager, Dispatcher, Viewer |
| 📦 ImportExport | :8004 | :8504 | NLP dokumen (TF-IDF + LogReg) + rule engine | `enterprises/importexport/doc_nlp.py` | Trade Officer, Procurement Manager, Viewer |
| 🛃 Customs | :8005 | :8505 | Isolation Forest + policy rules, human-in-the-loop | `enterprises/customs/risk_model.py` | Customs Officer, Risk Analyst, Supervisor |

Semua alamat di `http://127.0.0.1:<port>`. Dokumentasi API tiap server: `http://127.0.0.1:<port>/docs`.

**Folder lain**
- `common/`: config, kontrak pesan A2A, agent base, schema mapping, util waktu.
- `data/`: master data skenario + generator data sintetis.
- `dashboards/`: semua dashboard Streamlit (`app_*.py`) + `ui_common.py`.
- `enterprises/<nama>/governance.json`: aturan siapa boleh akses data apa.
- `simulation/run_evaluation.py`: menjalankan 27 run evaluasi.
- `tests/`: unit test (`test_algorithms.py`) dan integration test (`test_integration.py`).

---

## 6. Skenario & hasil utama

**J = 0,4·C/300 + 0,3·T/9 + 0,2·R/2 − 0,1·Q** (makin kecil makin baik).
C = biaya (juta Rp), T = waktu tunggu + dwelling (jam), R = risiko, Q = rasio kontainer tepat waktu.

| Skenario | Static | Local | **Collaborative** |
|---|---|---|---|
| S0 Kondisi normal | 0,575 | 0,894 | **0,575** |
| S1 Cuaca buruk: V001 terlambat ±4 jam | 0,687 | 0,835 | **0,631** |
| S2 Dokumen susulan SHP-003 lengkap | 0,475 | 0,717 | **0,475** |
| S3 Crane B1 rusak (produktivitas 34%) | 0,848 | 1,001 | **0,706** |
| S4 Banjir tol Bekasi–Cikarang | 0,752 | 0,883 | **0,698** |
| S5 4 truk ditarik 09:00–19:00 | 0,976 | 0,915 | **0,696** |
| S6 Nota intelijen Bea Cukai (HS 8542 China) | 1,008 | 0,875 | **0,649** |
| S7 Hari kacau (gabungan) | 1,486 | 1,601 | **1,041** |
| S8 Negosiasi alot → mediasi Control Center | 0,687 | 0,835 | **0,631** |

- **Static** = rencana awal dibekukan. **Local** = tiap perusahaan optimasi untuk dirinya sendiri. **Collaborative** = objektif ekosistem + negosiasi + mediasi.
- Collaborative selalu terbaik atau seri. Angka lengkap: `results/evaluation_summary.md`.

**Metrik model AI**

| Model | Angka |
|---|---|
| ETA (Gradient Boosting) | MAE 0,246 jam, R² 0,977 (baseline 1,885 jam) |
| Berth MIP | ±0,2 detik, ≈960 variabel biner, 339 kendala |
| NLP dokumen | akurasi 97,8% (720 dokumen latih) |
| Risiko Bea Cukai | ROC-AUC 0,927, recall 89,7%, precision jalur merah 98,4% |

---

## 7. Status Git & branch

_Terakhir dicek: 01/12/2026_

| Branch | Isi | Status |
|---|---|---|
| `main` | Versi utama: first commit → layer kapal nyata (AIS) di OceanLine → perbaikan umpan AIS → file presentasi | Aktif |
| `feature/oceanline-map` | Peta street & satelit di dashboard OceanLine | **Belum di-merge ke `main`** |

⚠️ `feature/oceanline-map` dibuat dari *first commit*, sebelum fitur AIS masuk. Kalau di-merge ke `main` akan ada
**konflik di `dashboards/app_oceanline.py`** (dua-duanya mengubah peta OceanLine). Perlu diputuskan bareng siapa yang
merge dan memastikan layer AIS + peta street/satelit tetap jalan dua-duanya.

**Aturan main Git tim** _(silakan diubah/disepakati)_
- `git pull` sebelum mulai kerja.
- Fitur baru dikerjakan di branch sendiri (`feature/<nama-fitur>`), lalu buat Pull Request ke `main`.
- Jangan commit file `.env`, folder `logs/`, `runtime/`, atau `models/` (sudah di-ignore).

---

## 8. To-do & hal yang perlu dicek

> Centang `[x]` kalau sudah selesai, tulis nama di belakangnya.

**Kode**
- [ ] Putuskan & merge `feature/oceanline-map` ke `main` (selesaikan konflik di `dashboards/app_oceanline.py`) — _(PIC)_
- [ ] Jalankan ulang semua test setelah merge — _(PIC)_

**Dokumen & slide**
- [ ] Jumlah test sekarang **17** (12 unit + 5 integrasi; ada test AIS baru), tapi `LAPORAN.md`, `CATATAN_PRESENTASI.md`, dan slide masih menulis **"16 passed"**. Jalankan ulang test, update angkanya, dan ganti screenshot hasil test — _(PIC)_
- [ ] Kalau peta street/satelit di-merge, tambahkan screenshot baru OceanLine di `docs/screenshots/` — _(PIC)_
- [ ] Cek ulang slide sesuai angka terbaru di `results/evaluation_summary.md` — _(PIC)_

**Persiapan presentasi** (detail di `CATATAN_PRESENTASI.md` bagian 2)
- [ ] Tentukan laptop untuk demo dan install semua dependency di sana (H-1) — _(PIC)_
- [ ] Latihan demo live minimal sekali (S1 Collaborative + alur human-in-the-loop Customs) — _(semua)_
- [ ] Siapkan screenshot cadangan dan `results/` kalau demo gagal — _(PIC)_
- [ ] _(tambah to-do lain di sini)_

---

## 9. Masalah umum & solusinya

> Tambahkan di sini kalau menemukan error baru + cara mengatasinya, biar yang lain tidak perlu mencari lagi.

| Masalah | Solusi |
|---|---|
| Port sudah dipakai / server tidak menyala | Tutup semua jendela Python, jalankan ulang `python run_all.py --open`. Cek folder `logs/`. |
| Run pertama lama | Normal, model ML sedang dilatih (±30 detik). |
| Skenario macet / status tidak berubah | Klik **Reset & jalankan skenario** lagi. Kalau tetap macet, pakai screenshot. |
| Peta AIS kosong | Cek `AISSTREAM_API_KEY` di `.env`. Handshake ke AISStream bisa 20–30 detik, dan cakupan kapal di Indonesia terbatas. |
| Test integrasi gagal semua | Pastikan `python run_all.py --no-dash` sudah jalan di terminal lain. |
| _(isi)_ | _(isi)_ |

---

## 10. Catatan rapat

> Salin template di bawah untuk setiap rapat. Rapat terbaru taruh paling atas.

### Rapat — _(dd/mm/yyyy)_
- **Hadir:** _(isi)_
- **Yang dibahas:**
  - _(isi)_
- **Keputusan:**
  - _(isi)_
- **Tugas berikutnya:**
  - [ ] _(tugas)_ — _(siapa)_, deadline _(tanggal)_

---

## 11. Log perubahan catatan

| Tanggal | Siapa | Perubahan |
|---|---|---|
| 01/12/2026 | _(isi)_ | Draft awal catatan projek dibuat |
