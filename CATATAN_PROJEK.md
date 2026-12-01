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

### 3.1 Pembagian revisi per dashboard

**Fokus revisi:** tiap orang pegang **satu dashboard + server API-nya sendiri**. Tugasnya:
1. **Mengembangkan dashboard** (rapikan tampilan, isi tab yang masih kurang).
2. **Membenahi API** yang dipanggil dashboard itu.
3. **Membereskan error** (di dashboard, di server, dan di log).
4. **Satu role per dashboard** (sekarang tiap dashboard punya 2–3 pilihan peran waktu login).
5. **Memastikan dashboard ↔ API-nya sendiri ↔ API perusahaan lain** bisa saling berkomunikasi.

| # | Dashboard | PIC | Branch | Dashboard | Server API | Role tunggal (usulan) |
|---|---|---|---|---|---|---|
| 1 | 🌐 Control Center | Kak Syakira | `revisi/control-center` | `:8500` `dashboards/app_control_center.py` | `:8000` `control_center/server.py` | Ecosystem Admin |
| 2 | 🚢 OceanLine | _(isi nama)_ | `revisi/oceanline` | `:8501` `dashboards/app_oceanline.py` | `:8001` `enterprises/oceanline/server.py` | Fleet Operator |
| 3 | ⚓ SmartPort | Jovi | `revisi/smartport` | `:8502` `dashboards/app_smartport.py` | `:8002` `enterprises/smartport/server.py` | Port Planner |
| 4 | 🚚 GlobalCargo | Amar | `revisi/globalcargo` | `:8503` `dashboards/app_globalcargo.py` | `:8003` `enterprises/globalcargo/server.py` | Logistics Manager |
| 5 | 📦 ImportExport | Adit | `revisi/importexport` | `:8504` `dashboards/app_importexport.py` | `:8004` `enterprises/importexport/server.py` | Trade Officer |
| 6 | 🛃 Customs | Mas Iko | `revisi/customs` | `:8505` `dashboards/app_customs.py` | `:8005` `enterprises/customs/server.py` | Customs Officer |

> Nama role di kolom terakhir baru usulan. Ganti kalau tim sepakat nama lain, tapi **tulis di tabel ini** supaya semua tahu.

### 3.2 Aturan kerja supaya tidak bentrok

- **Tiap orang hanya mengubah file milik dashboard-nya:** `dashboards/app_<nama>.py`, `enterprises/<nama>/*`, `data/<nama>/*`.
- **File bersama** dipakai semua dashboard, jadi jangan diubah sembarangan:
  - `dashboards/ui_common.py` (login, `get`/`post` ke API, header), `common/config.py` (port, role, API key), `common/enterprise_base.py` (route standar `/health`, `/a2a/inbox`, `/mcp`, `/admin/*`), `common/a2a.py`, `common/schema_mapping.py`.
  - Kalau perlu mengubahnya, **bilang dulu di grup**. Kak Syakira (Control Center) yang merge perubahan file bersama.
- **Urutan kerja:**
  1. **Tahap 1 (Kak Syakira, duluan):** ubah `common/config.py` jadi satu role per perusahaan dan sesuaikan `login()` di `ui_common.py` (dropdown peran tidak perlu lagi kalau cuma satu role). Merge ke `main`.
  2. **Tahap 2 (semua, paralel):** `git pull`, buat branch `revisi/<nama>`, kerjakan dashboard masing-masing.
  3. **Tahap 3 (bareng):** tes komunikasi antar-perusahaan (bagian 3.5), jalankan semua test, lalu merge satu per satu lewat Pull Request.
- Satu Pull Request = satu dashboard. Minta minimal satu anggota lain review sebelum merge.

### 3.3 Checklist yang sama untuk semua dashboard

Salin ke catatan masing-masing dan centang:

- [ ] `git pull` → `git switch -c revisi/<nama>`
- [ ] Jalankan `python run_all.py --open`, buka dashboard sendiri, **klik semua tab satu per satu**.
- [ ] Catat setiap kotak merah `Gagal memanggil <perusahaan>/<path>` atau error Streamlit, lalu perbaiki.
- [ ] Cek `logs/api_<nama>.log` dan `logs/dash_<nama>.log`, harus bersih dari `Traceback` / `Error`.
- [ ] Cek tiap endpoint di tabel dashboard-mu (bagian 3.4) lewat Swagger `http://127.0.0.1:<port>/docs`, harus `200` dan datanya muncul di dashboard.
- [ ] Cek route standar server-mu: `/health`, `/.well-known/agent-card.json`, `/governance`, `/audit`.
- [ ] Ubah ke **satu role**: hapus/rapikan pengecekan role lain di dashboard (`user["role"] == ...`) dan di server.
- [ ] Pastikan perusahaan lain yang **tidak diizinkan** `governance.json` tetap ditolak (`403`), dan yang diizinkan tetap bisa.
- [ ] Jalankan skenario S1 dari Control Center, pastikan data di dashboard-mu ikut berubah.
- [ ] Ambil screenshot baru per tab → ganti file lama di `docs/screenshots/`.
- [ ] Tulis daftar perubahan di bagian "Catatan revisi" dashboard-mu (bawah tabel 3.4) → buat Pull Request.

**Contoh cek API cepat di PowerShell** (ganti port, path, dan key sesuai tabel):

```powershell
Invoke-RestMethod http://127.0.0.1:8001/api/v1/vessels -Headers @{ "X-API-Key" = "ol-demo-key" }
```

API key demo (dari `common/config.py`, bukan rahasia): Control Center `cc-demo-key` · OceanLine `ol-demo-key` ·
SmartPort `sp-demo-key` · GlobalCargo `gc-demo-key` · ImportExport `ie-demo-key` · Customs `cu-demo-key`.

### 3.4 Detail tugas per dashboard

#### 1. 🌐 Control Center — Kak Syakira

| | |
|---|---|
| Tab dashboard | Ekosistem · Skenario & Lingkungan · Komunikasi Agen · Negosiasi · Decision Trace · KPI & Evaluasi · Arsitektur & Agen |
| Endpoint yang dipanggil dashboard | `/ecosystem/state` `/scenarios` `/scenario/run` `/scenario/status` `/sim/config` `/sim/reset` `/sim/start-day` `/env/inject` `/env/events` `/a2a/messages` `/a2a/conversations` `/trace` `/kpi` `/kpi/history` `/evaluation` `/registry` `/schema-mapping` |
| Role sekarang → jadi | Ecosystem Admin, Auditor → **Ecosystem Admin** |

Tugas khusus:
- [x] **Tahap 1:** ubah role di `common/config.py` (semua perusahaan) + `login()` di `dashboards/ui_common.py`, merge duluan. _(selesai di branch `revisi/control-center`, tinggal di-merge)_
- [x] Hapus logika `admin = user["role"] == "Ecosystem Admin"` (baris ±27) dan `disabled=not admin` di tombol, karena role-nya tinggal satu.
- [x] `cc_get()` (baris ±33) langsung `.json()` tanpa cek status. Kalau server balas 4xx/5xx, error-nya tidak jelas. Samakan dengan `cc_post()`: cek `status_code` dan tampilkan pesan.
- [x] Tab Negosiasi memanggil langsung `smartport /api/negotiations` (baris ±232). Pastikan diizinkan `enterprises/smartport/governance.json`, atau ganti lewat endpoint shared.
- [x] Pastikan kolom "U_i (peran)" di tab Arsitektur (baris ±376) ikut menampilkan role tunggal.
- [ ] Jadi **koordinator tes komunikasi** (bagian 3.5) dan yang menjalankan `python -m pytest tests -v` terakhir. _(pra-cek di branch ini sudah lulus, lihat di bawah; tes final menunggu semua branch revisi di-merge)_

**Catatan revisi** (branch `revisi/control-center`, 01/12/2026):

*Tahap 1 – role tunggal (file bersama)*
- `common/config.py`: satu role per perusahaan (Fleet Operator, Port Planner, Logistics Manager, Trade Officer, Customs Officer) + `roles: ["Ecosystem Admin"]` untuk Control Center.
- `dashboards/ui_common.py` `login()`: kalau role cuma satu, dropdown diganti field peran yang terkunci. Sesi lama dengan role yang sudah dihapus otomatis disesuaikan.

*Dashboard `app_control_center.py`*
- Logika `admin` dan `disabled=not admin` dihapus.
- `cc_get()` dan `cc_post()` lewat satu helper `_cc_call()` yang cek status 4xx/5xx dan respons non-JSON, lalu tampilkan `Gagal memanggil control_center GET /path → kode: detail`.
- Tombol Reset/Mulai hari/Injeksi hanya menampilkan toast kalau berhasil; Reset menyebut perusahaan yang gagal.
- Tab Negosiasi: akses `smartport /api/negotiations` memang diizinkan (`access.negotiations = ["control_center"]`). Sekarang 401/403/server mati ditampilkan jelas (dulu disembunyikan `quiet=True`), plus info kalau belum ada negosiasi.
- Tab Arsitektur: kolom U_i menampilkan role tunggal + keterangan role Control Center; pemilih Agent Card tidak crash kalau semua server mati.

*API `control_center/server.py`*
- Endpoint kendali (`/scenario/run`, `/sim/reset`, `POST /sim/config`, `/sim/start-day`, `/sim/wait-idle`, `/env/inject`, `/bus/config`, `/kpi/snapshot`) **wajib API key Control Center** (tanpa key → 401, perusahaan lain → 403). Sebelumnya siapa pun bisa menyalakan `auto_officer` Bea Cukai tanpa key.
- `GET /trace` dan `GET /a2a/conversations` wajib key; perusahaan hanya melihat datanya sendiri (sama seperti `/a2a/messages`).
- Validasi input (strategi, angka, boolean, format target event) → 422, bukan 500. `/scenario/run` pakai lock supaya tidak bisa jalan dobel.
- Skenario langsung `FAILED` dengan pesan jelas kalau ada perusahaan yang gagal di-reset/dikonfigurasi; ada `warnings` kalau bus tidak idle.
- `tests/test_integration.py` dan `simulation/run_evaluation.py` sekarang mengirim key Control Center. Test baru `test_control_center_control_endpoints_require_admin_key` → total **18 test**.

*Dokumen*
- Kolom role di bagian 5 dan `docs/LAPORAN.md` disesuaikan; angka test di LAPORAN & CATATAN_PRESENTASI jadi 18.
- Urutan pesan S1 di README, CATATAN_PRESENTASI, dan tabel 3.5 dikoreksi: tidak ada pesan `ACCEPT` terpisah. Yang terjadi: `eta_update → PROPOSE → COUNTER_PROPOSE → CONFIRM`; ACCEPT SmartPort tercatat di log negosiasi.
- Screenshot `docs/screenshots/01`–`09_cc_*.png` diganti.

*Hasil cek (ekosistem dijalankan dari branch ini)*
- `python -m pytest tests -v` → **18 passed**. 8 tab dashboard tanpa kotak error, log `logs/` bersih, S1 dari dashboard → J = 0,6314 (sama dengan hasil evaluasi).
- Pra-cek alur 3.5 no. 1–8 lulus: negosiasi S1, mediasi S8 (3 ronde → MEDIATE C), Contract Net trucking, deklarasi SHP-003, HITL (Setujui SHP-002 → `customs_release` → `delivery_plan`), MCP `get_manifest` (GlobalCargo ditolak), trace dari 5 perusahaan.
- 5 dashboard lain tetap bisa login dengan role tunggal dan semua tabnya tampil.

*Perlu ditindaklanjuti PIC lain (efek Tahap 1 / temuan)*
- **Customs (Mas Iko):** toggle auto_officer di `app_customs.py` masih hanya untuk "Supervisor", yang sekarang tidak ada lagi → pindahkan ke Customs Officer. `risk_agent` masih mengirim skor anomali + rule hits ke decision trace global, padahal `data_minimization` di governance Customs melarangnya → pertimbangkan `share=False` atau ringkas reasoning-nya.
- **ImportExport (Adit):** `governance.json` masih menyebut persetujuan "Procurement Manager".
- **SmartPort (Jovi):** `governance.json` SmartPort mewajibkan persetujuan Port Planner untuk rencana sandar yang memindahkan > 3 kapal, tetapi `publish()` di `enterprises/smartport/agents.py` (±baris 312) langsung menerbitkan rencana dan hanya memberi tanda `human_required`. Tegakkan (tahan rencana sampai disetujui) atau ubah kalimat di governance agar sesuai perilaku kode.
- **Semua:** skrip/tool yang memanggil endpoint kendali Control Center sekarang wajib header `X-API-Key: cc-demo-key`.

#### 2. 🚢 OceanLine — _(isi nama)_

| | |
|---|---|
| Tab dashboard | Ringkasan · Pelacakan Kapal · Prediksi ETA (ML) · Negosiasi Sandar · Manifest · … |
| Endpoint yang dipanggil dashboard | `/api/v1/vessels` `/api/v1/etaPredictions` `/api/v1/eta/predict` `/api/v1/model` `/api/v1/manifests` `/api/v1/negotiations` `/api/v1/berthWindows` `/api/v1/ais/live` `/api/v1/shared/kpi` |
| Endpoint untuk perusahaan lain | `/api/v1/shared/fleetEta` (ETA ke ekosistem), tool MCP `get_manifest` (hanya Customs) |
| Role sekarang → jadi | Fleet Operator, Commercial Manager, Viewer → **Fleet Operator** |

Tugas khusus:
- [ ] Merge branch `feature/oceanline-map` (peta street & satelit) ke `revisi/oceanline`. Selesaikan konflik di `dashboards/app_oceanline.py` supaya **layer AIS dan peta street/satelit dua-duanya jalan**.
- [ ] Tab Pelacakan Kapal: cek peta tetap tampil walau `AISSTREAM_API_KEY` kosong (fitur AIS harus mati dengan rapi, tanpa error).
- [ ] Tab Prediksi ETA: cek form what-if (`POST /api/v1/eta/predict`) dan tampilan interval P10/P90.
- [ ] Cek MCP: Customs boleh panggil `get_manifest`, GlobalCargo harus ditolak.

**Catatan revisi:** _(isi)_

#### 3. ⚓ SmartPort — Jovi

| | |
|---|---|
| Tab dashboard | Ringkasan · Jadwal Dermaga · Optimizer MIP (what-if) · Negosiasi · Yard & Kontainer · … |
| Endpoint yang dipanggil dashboard | `/api/berth-plan` `/api/berth-plan/history` `/api/vessel-calls` `/api/negotiations` `/api/planner/what-if` `/api/yard/container-batches` `/api/yard/availability` `/api/shared/kpi` `/admin/config` |
| Endpoint untuk perusahaan lain | `/api/shared/berth-plan`, `/api/negotiations` (dipakai Control Center) |
| Role sekarang → jadi | Port Planner, Yard Supervisor, Viewer → **Port Planner** |

Tugas khusus:
- [ ] Tab Jadwal Dermaga: cek perbandingan versi jadwal (v2 vs v3) setelah S1 dan grafik Gantt tidak error saat jadwal kosong.
- [ ] Tab Optimizer MIP: cek what-if (`POST /api/planner/what-if`) untuk input ekstrem (kapal di luar horizon, crane rusak).
- [ ] Pastikan `/api/negotiations` tetap bisa dibaca Control Center (dipakai tab Negosiasi di dashboard Kak Syakira).
- [ ] Pastikan `container_availability` ke GlobalCargo terkirim setelah jadwal berubah.

**Catatan revisi:** _(isi)_

#### 4. 🚚 GlobalCargo — Amar

| | |
|---|---|
| Tab dashboard | Ringkasan · Jadwal Truk (VRPTW) · Jaringan Jalan · Job & Kontrak · … |
| Endpoint yang dipanggil dashboard | `/gc/v2/Fleet` `/gc/v2/Jobs` `/gc/v2/TripPlan` `/gc/v2/RoadNetwork` `/gc/v2/Route` `/gc/v2/Contracts` `/gc/v2/Shared/DeliveryStatus` `/gc/v2/Shared/Kpi` |
| Format khusus | Envelope `{Status, Data}`, waktu Unix epoch → dibuka lewat fungsi `data()` di dashboard (baris ±27) |
| Role sekarang → jadi | Logistics Manager, Dispatcher, Viewer → **Logistics Manager** |

Tugas khusus:
- [ ] Cek fungsi `data()` menangani `Status` selain sukses (jangan sampai dashboard crash kalau `Data` kosong).
- [ ] Tab Jaringan Jalan: jalankan S4 (banjir), pastikan rute pindah ke Kalimalang (84 → 156 menit) dan tampil di peta.
- [ ] Tab Jadwal Truk: jalankan S5 (truk ditarik), pastikan jadwal ulang tampil tanpa error.
- [ ] Cek CFP trucking/express dari ImportExport tetap diterima (koordinasi dengan Adit).

**Catatan revisi:** _(isi)_

#### 5. 📦 ImportExport — Adit

| | |
|---|---|
| Tab dashboard | Ringkasan · Pengiriman & Kesiapan Dokumen · Analisis Dokumen (NLP) · Model NLP · Data Mentah (XML) · … |
| Endpoint yang dipanggil dashboard | `/api/xml/pesanan` `/api/xml/pengiriman` `/api/xml/dokumen` `/api/xml/kesiapan` `/api/xml/dokumen/analisis` `/api/xml/model` `/api/xml/kontrak` `/api/xml/pemberitahuan-impor` `/api/xml/shared/status-pengiriman` `/api/xml/kpi` |
| Format khusus | Semua API **XML** berbahasa Indonesia → diparse lewat fungsi `xml()` di dashboard (baris ±28) |
| Role sekarang → jadi | Trade Officer, Procurement Manager, Viewer → **Trade Officer** |

Tugas khusus:
- [ ] Cek fungsi `xml()` tidak crash kalau XML kosong atau server mati.
- [ ] Tab Analisis Dokumen: tes upload/tempel teks dokumen (`POST /api/xml/dokumen/analisis`) dengan dokumen rusak/acak.
- [ ] Route `/api/xml/dokumen/teks` ada di server tapi belum dipakai dashboard. Pakai (mis. untuk lihat isi dokumen) atau hapus.
- [ ] Jalankan S2 (dokumen susulan), pastikan SHP-003 berubah dari INCOMPLETE ke COMPLETE di dashboard.

**Catatan revisi:** _(isi)_

#### 6. 🛃 Customs — Mas Iko

| | |
|---|---|
| Tab dashboard | Antrian Petugas · Deklarasi · Model Risiko · Aturan Kebijakan · Agen & Pesan · … |
| Endpoint yang dipanggil dashboard | `/customs/api/review-queue` `/customs/api/declarations` `/customs/api/officer/decisions` (GET & POST) `/customs/api/risk-model` `/customs/api/risk/what-if` `/customs/api/policy-rules` `/customs/api/intel` `/customs/api/shared/kpi` `/admin/config` |
| Endpoint untuk perusahaan lain | `/customs/api/shared/declaration-status` (status rilis ke SmartPort/GlobalCargo) |
| Role sekarang → jadi | Customs Officer, Risk Analyst, Supervisor → **Customs Officer** |

Tugas khusus (paling sensitif karena menyangkut human-in-the-loop):
- [x] Sekarang toggle "Keputusan Bea Cukai otomatis" hanya bisa diubah **Supervisor** (`app_customs.py` baris ±31 dan ±34). Kalau role tinggal Customs Officer, pindahkan hak itu ke Customs Officer.
- [x] Server tetap harus **menolak keputusan tanpa role petugas** (`enterprises/customs/agents.py` baris ±134). Jangan dihapus. Ini syarat "AI tidak pernah merilis sendiri".
- [x] Test integrasi `test_customs_requires_human_decision` mengirim role `Risk Analyst` dan berharap ditolak. Pastikan tetap lulus.
- [x] Rapikan sebutan "Supervisor" di `agents.py` dan `governance.json` kalau role itu dihapus.
- [x] Alur HITL: matikan mode otomatis → jalankan S0 → Tahan SHP-006 (MERAH) dan Setujui SHP-002 → cek SmartPort dan GlobalCargo ikut berubah.

**Catatan revisi** (branch `revisi/customs`, 01/12/2026 — Mas Iko):

*Role tunggal (wajib 3.4 #6)*
- `OfficerDesk.decide` tetap menolak semua role selain **Customs Officer** (HTTP 403), termasuk tanpa header role. Sebutan Supervisor dihapus dari `agents.py`, `governance.json`, dashboard, `docs/LAPORAN.md` (4.5) dan `CATATAN_PRESENTASI.md`.
- Toggle `auto_officer` di sidebar sekarang untuk Customs Officer.

*Agentic (AI tetap hanya merekomendasikan)*
- **Penjelasan per deklarasi** (`explanation` di `/customs/api/review-queue` & `/customs/api/declarations`): skor anomali + persentil, aturan P1–P9 yang terpicu, nilai % harga referensi, kalimat alasan jalur.
- **Permintaan dokumen A2A:** `verification_agent` mengirim `REQUEST document_request` ke `importexport.document_agent` bila izin lartas tidak ada atau konsistensi dokumen < 0,90 (di S0: SHP-005, konsistensi 0,85). Payload tanpa skor risiko. Otomatis hanya saat **auto_officer OFF** (+ flag `decision_policy.request_missing_documents`), jadi run evaluasi tidak mendapat pesan tambahan. Petugas juga bisa menekan tombol "Minta dokumen" (`POST /customs/api/officer/request-documents`). Terlihat di tab 🤖 Agen & Pesan.
- **Cek keputusan:** Tahan/Tolak wajib alasan; Setujui jalur MERAH wajib catatan + `confirm_red` → kalau tidak, HTTP 422 dan status tidak berubah. Keputusan/jalur yang tidak dikenal juga 422 (dulu jatuh ke REJECTED atau 404).
- **Audit:** tiap keputusan di hash-chain + `officer_decisions` memuat rekomendasi AI, `followed_ai` (mengikuti/override), waktu tunggu dan target jalur. Kolom baru ditambahkan otomatis ke database lama (migrasi).
- **KPI meja petugas** (`GET /customs/api/officer/kpi`, internal Customs, tidak masuk J): antrian yang melewati target (HIJAU 0,5 j · KUNING 3 j · MERAH 8 j), porsi keputusan yang mengikuti AI (semua & manusia nyata), keputusan dalam target, rata-rata tunggu per jalur.
- **Temuan Control Center ditindaklanjuti:** decision trace global dari `risk_agent` tidak lagi memuat skor anomali, aturan, dan isi nota intelijen (sesuai `data_minimization`); detail tetap di audit lokal Customs.

*Dashboard `app_customs.py`*
- Antrian petugas berupa kartu: warna jalur, no. aju & importir, penjelasan AI, garis waktu tunggu vs target, form Setujui/Tahan/Tolak + catatan + centang konfirmasi MERAH. Urut: AI-sarankan-tahan, lalu MERAH → KUNING → HIJAU, lalu paling lama menunggu.
- Tab baru **🗂️ Riwayat Keputusan** (filter jalur, keputusan, mengikuti/override AI, manusia nyata/tersimulasi). Tab Model Risiko: penjelasan bahasa awam, tooltip ⓘ untuk angka, what-if tetap ada. Tab Agen & Pesan: daftar permintaan dokumen.
- Error API tampil jelas seperti `_cc_call` (`Gagal memanggil customs GET /path → kode: detail`); bila server Customs mati hanya muncul satu banner. Gaya mengikuti revisi OceanLine, huruf diperbesar untuk proyektor (dicek di zoom 125%).
- Screenshot `docs/screenshots/50`–`53_customs_*.png` diganti.

*Tahap lanjutan: web app petugas + fitur agentik lintas perusahaan*
- **Web app petugas** di `http://127.0.0.1:8005/ui/` (`enterprises/customs/web/`, HTML/CSS/JS tanpa CDN, bisa offline). Gaya dashboard SaaS minimal: sidebar hitam, kartu per deklarasi dengan progress bar, halaman detail dengan stepper proses (Diterima → Verifikasi → Rekomendasi AI → Keputusan petugas → Status ke SmartPort & ImportExport). Memakai API & agen yang sama. Tidak ada file bersama yang diubah.
- **A. Cek silang 3 sumber:** `verification_agent` membaca dokumen asli hasil NLP ImportExport (`/api/xml/dokumen`, resource `dokumen` yang memang hanya untuk Customs) dan manifest OceanLine, lalu membandingkan per field (nilai, HS, asal, berat, kontainer, consignee, B/L, izin, COO). Contoh: SHP-005 berat packing list 151.200 kg vs B/L 150.000 kg → "toleransi".
- **B. Apa yang mengubah jalur (counterfactual):** perubahan minimal yang menurunkan jalur atau menghapus aturan, mis. SHP-006 MERAH → KUNING bila nilai pabean ≥ USD 252.000 (35% referensi). Langkah yang bisa dilakukan importir ikut dikirim di `REQUEST document_request` ke ImportExport (`how_to_resolve`), tanpa skor risiko.
- **E. Tenggat dari kapal:** ETA di manifest OceanLine → jam selesai bongkar; antrian bisa diurutkan per jam bongkar.
- **F. Belajar dari petugas:** statistik override per aturan → usulan ambang (mis. P5 85% → 88% setelah 2 dari 2 keputusan diturunkan petugas). Berlaku hanya bila Customs Officer menyetujui + alasan (403/422), diaudit `POLICY_THRESHOLD_CHANGE`, antrian dinilai ulang, dan kembali ke default saat reset. Ambang default tidak berubah (`DEFAULT_THRESHOLDS`).
- Screenshot baru `docs/screenshots/54`–`57_customs_web_*.png`.

*Perbaikan: satu tampilan Customs (masukan Amelia setelah mencoba dari Control Center)*
- Masalah: dari Control Center, tautan Customs membuka dashboard Streamlit lama (:8505), sedangkan web app baru hanya lewat tombol. Jadi ada **dua tampilan Customs** yang isinya tumpang tindih.
- Sekarang **:8505 langsung membuka web app** (`app_customs.py` mengarahkan ke `:8005/ui/`; Streamlit lama tanpa `st.html(unsafe_allow_javascript)` memakai iframe penuh layar sebagai cadangan, dan tautan di dalamnya membuka tab baru karena sandbox iframe Streamlit memblokir navigasi tab utama). Tautan Control Center, banner "deklarasi menunggu keputusan petugas", dan tautan dari dashboard lain otomatis membuka web app. Tampilan Streamlit Customs yang lama dihapus.
- Isi Streamlit yang belum ada di web app dipindahkan: **Aturan Kebijakan** (P1–P9, target waktu per jalur, nota intelijen), **Agen & Pesan A2A** (status 2 agen + pesan), **Data Explorer** (9 endpoint asli, tabel + JSON). Mode petugas (auto_officer) dan login simulasi sudah ada.
- **Terhubung ke Control Center:** bilah atas menampilkan status skenario dari Control Center (nama skenario, strategi, berjalan/selesai, waktu simulasi) lewat `GET /customs/api/ecosystem-status`, tombol **← Kembali ke Control Center**, dan tautan ke 4 dashboard perusahaan lain di sidebar.
- Teks tenggat kapal kini berbahasa Indonesia ("1 jam 30 menit", "selesai bongkar sekarang"), bukan "0.0 jam".
- Screenshot `50`–`57` diambil ulang dari :8505, ditambah `58_customs_web_aturan_kebijakan.png`, `59_customs_web_agen_pesan.png`, `60_customs_web_data_explorer.png`.
- Uji dari awal (salinan bersih, tanpa database/model): `run_all.py` siap ±18 detik, 12 proses OK; Control Center → S0 tanpa proxy → banner "5 deklarasi menunggu" → Customs → Tahan SHP-006 (tanpa alasan ditolak, dengan alasan berhasil) → Setujui SHP-002 → **← Kembali ke Control Center** → menunggu petugas 5 → 3, biaya 304 → 291 jt, dwelling 5,7 → 4,8 j. Catatan untuk Control Center: tab Ekosistem baru ter-update setelah Auto-refresh dinyalakan.
- Cek dari Control Center (bukan hanya Customs): `run_all.py` → login Control Center → jalankan S6 tanpa proxy → klik Customs → web app → Setujui SHP-002 & Tahan SHP-001 → pesan `customs_release` → SmartPort `yard_agent` → GlobalCargo `delivery_plan` → ImportExport; KPI Control Center `human_decisions` 2, `released` 1, `on_hold` 1. Semua test (`python -m pytest tests`, server jalan, setelah digabung dengan `main` terbaru) → **106 passed**; evaluasi 27 run identik.

*Hasil cek (ekosistem dijalankan dari branch ini)*
- `python -m pytest tests/test_algorithms.py -v` → 12 passed. `python -m pytest tests -v` (server jalan) → **25 passed** (18 lama + 7 baru di `tests/test_customs.py`).
- `python -m simulation.run_evaluation` → `results/evaluation_summary.md` **identik** dengan versi di `main` (27 run); di `evaluation_results.csv` hanya kolom `runtime_s` yang beda, jumlah pesan sama. Hasil evaluasi tidak di-commit.
- Alur HITL (3.5 no. 6): S0 tanpa proxy → Tahan SHP-006 → SmartPort `HOLD`; Setujui SHP-002 → SmartPort `RELEASED` 00:30, GlobalCargo plan versi naik dan SHP-006 keluar dari jadwal truk. `released_without_human_approval` = 0.
- 8 tab dashboard Customs diklik semua tanpa kotak error; `logs/api_customs.log` dan `logs/dash_customs.log` bersih dari `Traceback`.

*Perlu ditindaklanjuti*
- **Kak Syakira (koordinator test):** setelah branch ini di-merge, total test jadi **25** (16 unit + 9 integrasi). Angka "18 passed" di slide 26, `LAPORAN.md` 7.1, dan cheat sheet `CATATAN_PRESENTASI.md` belum diubah di branch ini karena menyangkut file presentasi bersama.
- **Adit (ImportExport):** `document_agent` belum punya handler `document_request` (pesan diterima `DELIVERED` lalu diabaikan). Kalau mau, tambahkan balasan / tampilkan di dashboard ImportExport.

### 3.5 Tes komunikasi antar-perusahaan (Tahap 3, bareng)

Setelah semua dashboard beres, jalankan **satu laptop** dengan `python run_all.py --open`, lalu cek alur ini. Yang
bertanggung jawab adalah dua PIC di kolom "Dicek oleh".

| # | Alur | Cara memicu | Yang harus terlihat | Dicek oleh | ✓ |
|---|---|---|---|---|---|
| 1 | OceanLine → SmartPort (ETA → negosiasi sandar) | Skenario S1 | Pesan `eta_update (ALERT) → PROPOSE → COUNTER_PROPOSE → CONFIRM` di Control Center (ACCEPT SmartPort tercatat di log tab 🤝 Negosiasi, bukan pesan terpisah); jadwal dermaga berubah | OceanLine + Jovi | [ ] |
| 2 | Negosiasi buntu → mediasi Control Center | Skenario S8 | 3 ronde buntu → `MEDIATION_REQUEST` → opsi C | Kak Syakira + Jovi | [ ] |
| 3 | SmartPort → GlobalCargo (kontainer siap → truk) | Skenario S1 / S3 | `container_availability` → `delivery_plan`; jadwal truk berubah | Jovi + Amar | [ ] |
| 4 | ImportExport ↔ GlobalCargo (Contract Net trucking) | Skenario S0 / S5 | CFP → PROPOSE → ACCEPT; kontrak muncul di dua dashboard | Adit + Amar | [ ] |
| 5 | ImportExport → Customs (dokumen → deklarasi) | Skenario S2 | Deklarasi SHP-003 masuk antrian Customs | Adit + Mas Iko | [ ] |
| 6 | Customs → SmartPort → GlobalCargo (rilis → replanning truk) | S0 dengan mode otomatis OFF, lalu Setujui di Customs | Status rilis berubah, truk dijadwal ulang | Mas Iko + Jovi + Amar | [ ] |
| 7 | Customs → OceanLine (MCP `get_manifest`) | Skenario S6 | Customs boleh, GlobalCargo ditolak `403` | Mas Iko + OceanLine | [ ] |
| 8 | Semua → Control Center (KPI & trace) | Semua skenario | Tab KPI & Decision Trace terisi dari 5 perusahaan | Kak Syakira | [ ] |
| 9 | Test otomatis | `python run_all.py --no-dash` lalu `python -m pytest tests -v` | Semua test lulus (sekarang 18) | Kak Syakira | [ ] |

### 3.6 Pembagian presentasi

Ikut pembagian dashboard: tiap orang menjelaskan **perusahaan + model AI + dashboard** yang dia pegang. Kak Syakira
membuka (business problem, arsitektur, Control Center) dan menutup (hasil evaluasi KPI). Urutan demo mengikuti alur
skenario S1 (lihat `CATATAN_PRESENTASI.md` bagian 4).

### 3.7 Tanggal penting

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

| Sistem | API | Dashboard | AI / algoritma | File utama | Role login (tunggal) |
|---|---|---|---|---|---|
| 🌐 Control Center | :8000 | :8500 | Message bus A2A, mediator Nash bargaining, objektif J | `control_center/` | Ecosystem Admin |
| 🚢 OceanLine | :8001 | :8501 | Gradient Boosting prediksi ETA (+ layer AIS) | `enterprises/oceanline/eta_model.py`, `ais_feed.py` | Fleet Operator |
| ⚓ SmartPort | :8002 | :8502 | Mixed-Integer Programming (berth allocation) | `enterprises/smartport/berth_mip.py` | Port Planner |
| 🚚 GlobalCargo | :8003 | :8503 | VRPTW + local search, Dijkstra | `enterprises/globalcargo/vrp.py` | Logistics Manager |
| 📦 ImportExport | :8004 | :8504 | NLP dokumen (TF-IDF + LogReg) + rule engine | `enterprises/importexport/doc_nlp.py` | Trade Officer |
| 🛃 Customs | :8005 | :8505 | Isolation Forest + policy rules, human-in-the-loop | `enterprises/customs/risk_model.py` | Customs Officer |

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
- [ ] Revisi per dashboard sesuai bagian 3 (checklist detail ada di 3.3–3.5) — _(semua)_
- [ ] Putuskan & merge `feature/oceanline-map` ke `main` (selesaikan konflik di `dashboards/app_oceanline.py`) — _(PIC)_
- [ ] Jalankan ulang semua test setelah merge — _(PIC)_

**Dokumen & slide**
- [x] Jumlah test sekarang **18** (12 unit + 6 integrasi; ada test AIS & test endpoint Control Center). `LAPORAN.md`, `CATATAN_PRESENTASI.md`, dan slide 26 sudah diperbarui (branch `revisi/control-center`). Screenshot terminal "18 passed" untuk cadangan demo tetap diambil H-1 (lihat CATATAN_PRESENTASI bagian 2) — Kak Syakira
- [ ] Kalau peta street/satelit di-merge, tambahkan screenshot baru OceanLine di `docs/screenshots/` — _(PIC)_
- [x] Cek ulang slide sesuai angka terbaru di `results/evaluation_summary.md` — semua angka di slide 3, 19, 24, 25, 28 dan kedua grafik (J per skenario, MAE ETA) cocok dengan `results/` & metrik model. Ditemukan & diperbaiki 1 salah ketik di `docs/LAPORAN.md` (S7 collaborative telat berangkat 2 → **1**) — Kak Syakira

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
| 01/12/2026 | _(isi)_ | Tambah pembagian revisi per dashboard (bagian 3.1–3.6) |
| 01/12/2026 | Kak Syakira (Control Center) | Revisi Control Center + Tahap 1 role tunggal: centang tugas & isi catatan revisi (3.4 no. 1), role di bagian 5, jumlah test 18, urutan pesan S1 di 3.5 |
| 01/12/2026 | Kak Syakira (Control Center) | To-do bagian 8: slide 26 jadi "18 passed", angka slide dicek terhadap `results/`, catatan untuk PIC SmartPort |
| 01/12/2026 | Mas Iko (Customs) | Revisi Customs: centang tugas & isi catatan revisi (3.4 no. 6), role tunggal Customs Officer, penjelasan AI, permintaan dokumen A2A, cek keputusan, KPI petugas, test baru (22 passed) |
| 01/12/2026 | Mas Iko (Customs) | Tahap lanjutan Customs: web app petugas :8005/ui, cek silang 3 sumber, counterfactual, tenggat ETA kapal, belajar dari petugas; 25 passed, evaluasi tidak berubah |
| 01/12/2026 | Mas Iko (Customs) | Satu tampilan Customs: :8505 (tautan Control Center) langsung membuka web app, tambah Aturan Kebijakan / Agen & Pesan / Data Explorer, status skenario Control Center; 106 passed setelah merge main, evaluasi tidak berubah |
