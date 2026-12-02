# 📒 Catatan Projek Ekosistem — Agentic Port, Cargo & Customs Ecosystem

> Catatan tim untuk **keenam sistem** (5 perusahaan + Global Agentic Control Center). Setiap bab sistem memakai
> template yang sama: peran & agen, database, koneksi, API, AI, manusia dalam keputusan, dashboard, perbaikan & sisa.
>
> **Sumber angka:** kode di `main` (commit `c36925e`), ekosistem yang dijalankan dari `main` (S1 kolaboratif, 2 Des 2026),
> file metrik model (`enterprises/*/models/*.json`), `results/`, catatan revisi tiap PIC di `CATATAN_PROJEK.md`, dan catatan
> rinci OceanLine milik Amel (`catatan_projek.html`, branch `revisi/oceanline`).
> **Catatan:** dua commit di branch `revisi/oceanline` (perbaikan integrasi dan catatan HTML) **belum di-merge ke `main`**.
> Isinya ditandai *(belum di main)* di catatan ini.

## Daftar isi
**A · Gambaran umum**: [1 Ringkasan](#1-ringkasan) · [2 Tim](#2-tim--pembagian) · [3 Menjalankan](#3-cara-menjalankan) ·
[4 Arsitektur](#4-arsitektur-ekosistem)
**B · Sistem**: [5 Control Center](#5--global-agentic-control-center) · [6 OceanLine](#6--oceanline-shipping) ·
[7 SmartPort](#7--smartport-terminal) · [8 GlobalCargo](#8--globalcargo-logistics) · [9 ImportExport](#9--importexport-corp) ·
[10 Customs](#10--customs-authority)
**C · Ekosistem**: [11 Skenario](#11-alur-skenario) · [12 Objektif J](#12-objektif-global-j) · [13 Governance](#13-keamanan--governance) ·
[14 Pengujian](#14-pengujian--evaluasi) · [15 Sinkronisasi API](#15-sinkronisasi-api-antar-agen) · [16 Pekerjaan sisa](#16-pekerjaan-sisa-lintas-tim) ·
[17 Kamus](#17-kamus-istilah)

---

# A · Gambaran umum

## 1. Ringkasan

Projek ini mensimulasikan satu hari di **Pelabuhan Nusa Raya** (fiktif). Lima perusahaan dengan sistem berbeda bekerja
sama lewat **agen AI**: pelayaran (OceanLine), terminal (SmartPort), truk (GlobalCargo), importir (ImportExport), dan
Bea Cukai (Customs). **Global Agentic Control Center** menjadi jalur pesan, penengah, dan pengukur kinerja ekosistem.

Pertanyaan yang dijawab: *apakah kecerdasan tingkat ekosistem (berunding dan berbagi informasi) lebih baik daripada
setiap perusahaan mengoptimalkan dirinya sendiri, atau daripada rencana kaku?* Jawabannya diukur dengan **objektif J**
(makin kecil makin baik) pada **9 skenario × 3 strategi = 27 run**.

| Angka utama | Nilai |
|---|---|
| Sistem | 5 perusahaan + 1 Control Center · 6 server API (:8000–8005) · 6 dashboard (:8500–8505) + web app petugas Customs (:8005/ui) |
| Agen | 13 agen perusahaan + 1 koordinator global |
| Pesan A2A di S1 kolaboratif | 58 pesan, semua `DELIVERED` |
| Hasil | Kerja sama rata-rata **21% lebih baik** dari rencana kaku (S1, S3–S7) dan **28,1% lebih baik** dari sendiri-sendiri (9 skenario) |
| Kepatuhan | **0** rilis barang tanpa persetujuan petugas di 27 run |
| Test | **104 lulus** di `main` (82 tanpa server + 22 dengan server) · 109 di branch `revisi/oceanline` *(belum di main)* |

## 2. Tim & pembagian

| Sistem | PIC | Nama lengkap | NIM | Branch | Role tunggal | Port |
|---|---|---|---|---|---|---|
| 🌐 Control Center | Syakirah | ST SYAKIRAH | 25/573284/PPA/07217 | `revisi/control-center` | Ecosystem Admin | API 8000 · UI 8500 |
| 🚢 OceanLine | Amel | Amelia Gizzela Sheehan Auni | 25/574579/PPA/07252 | `revisi/oceanline` | Fleet Operator | API 8001 · UI 8501 |
| ⚓ SmartPort | Jovi | Gregorius Bugen Jovi Sitindaon | 25/573749/PPA/07222 | `revisi/smartport` | Port Planner | API 8002 · UI 8502 |
| 🚚 GlobalCargo | Amar | Amar Ma'ruf | 25/574728/PPA/07257 | `revisi/globalcargo` | Logistics Manager | API 8003 · UI 8503 |
| 📦 ImportExport | Adit | Aditya Nurrohman | 25/574386/PPA/07244 | `revisi/importexport` | Trade Officer | API 8004 · UI 8504 |
| 🛃 Customs | Iko | Aditya Wahyu Wijanarko | 25/574566/PPA/07251 | `revisi/customs` | Customs Officer | API 8005 · UI 8505 · web :8005/ui |

Aturan tim: kerja di branch masing-masing, merge ke `main` lewat PR setelah dicek. Tampilan dashboard mengikuti
`docs/STANDAR_UI.md` (komponen bersama di `dashboards/ui_common.py`).

## 3. Cara menjalankan

```powershell
python -m pip install -r requirements.txt
python run_all.py --open        # 6 server API + 6 dashboard
python run_all.py --no-dash     # hanya server (untuk test)
python -m pytest tests -q       # 104 test (integrasi butuh server menyala)
python -m simulation.run_evaluation   # 27 run -> results/
```

- Buka Control Center `http://127.0.0.1:8500` → **Masuk** → tab **Jalankan Skenario** → pilih S1 → **Reset & jalankan**.
- Run pertama melatih model ML (±30 detik). Log ada di `logs/`.
- Data kapal nyata (AIS) opsional: isi `AISSTREAM_API_KEY` di `.env`.
- Perubahan kode server atau `ui_common.py` baru terbaca setelah `run_all.py` dijalankan ulang.
- Endpoint kendali Control Center (`/scenario/run`, `/sim/*`, `/env/inject`, dan lainnya) wajib header `X-API-Key: cc-demo-key`.

## 4. Arsitektur ekosistem

Perusahaan **tidak saling memanggil langsung untuk urusan kerja**: semua pesan kerja lewat **message bus** Control
Center (antre FIFO, tercatat, bisa ditelusuri). REST/MCP hanya untuk **membaca** data yang diizinkan `governance.json`.

```mermaid
flowchart LR
  ENV["🌦️ Lingkungan<br/>cuaca · crane · jalan · truk · intelijen"] -- ENV_EVENT --> CC
  subgraph CC["🌐 Control Center :8000"]
    BUS["Message bus A2A<br/>/a2a/send → antre → /a2a/inbox"]
    MED["Koordinator / mediator"]
    KPI["KPI & objektif J"]
  end
  OL["🚢 OceanLine :8001<br/>JSON doc store · UTC"] <--> BUS
  SP["⚓ SmartPort :8002<br/>SQL · WIB"] <--> BUS
  GC["🚚 GlobalCargo :8003<br/>{Status,Data} · epoch"] <--> BUS
  IE["📦 ImportExport :8004<br/>XML · dd/mm/yyyy"] <--> BUS
  CU["🛃 Customs :8005<br/>JSON · ISO +07:00"] <--> BUS
  KPI -. "GET shared KPI" .-> OL & SP & GC & IE & CU
  CU -. "MCP get_manifest" .-> OL
  CU -. "REST /api/xml/dokumen" .-> IE
```

| Sistem | Model data | Nama field | Format waktu | AI / algoritma |
|---|---|---|---|---|
| OceanLine | Document store JSON di atas SQLite | camelCase | UTC `…Z` | Gradient Boosting (ETA) + negosiasi konsesi |
| SmartPort | SQL relasional | snake_case | WIB `YYYY-MM-DD HH:MM` | MIP (`scipy.optimize.milp`, HiGHS) |
| GlobalCargo | SQL, respons `{Status, Data}` | PascalCase | epoch detik | VRPTW + Dijkstra + Gradient Boosting peluang telat |
| ImportExport | SQL, API **XML** | bahasa Indonesia | `dd/mm/yyyy HH:MM` | TF-IDF + Logistic Regression + aturan R1–R7 |
| Customs | SQL + audit hash-chain | snake_case | ISO `+07:00` | Isolation Forest + aturan P1–P9 |

Semua pesan A2A memakai **jam simulasi** (`*_h`, jam sejak T0 = 20 Nov 2026 00:00 WIB). Setiap perusahaan mengubahnya
ke format aslinya saat menyimpan (`common/timeutil.py`). Control Center menyatukan semuanya lewat **schema mapping**
(`common/schema_mapping.py`, lihat bab 5).

**Siklus setiap agen:** *perceive* (menerima pesan/event) → *reason* (model ML, optimasi, aturan) → *decide* (dicatat
di audit lokal hash-chain + jejak keputusan Control Center) → *act* (mengirim pesan atau mengubah data lokal).

---

# B · Sistem

## 5. 🌐 Global Agentic Control Center

### 5.1 Peran & agen
Menara pengawas dan kantor pos ekosistem. Tidak memerintah perusahaan dan **tidak pernah membaca database perusahaan**;
hanya melihat isi pesan yang dikirim dan data `shared` yang diizinkan.

| Agen | Tugas | Keputusan |
|---|---|---|
| `control_center.coordinator_agent` | Mengantar pesan, menyuntik kejadian lingkungan, menengahi negosiasi buntu | Saat `MEDIATION_REQUEST`: meminta utilitas OceanLine secara privat, memilih opsi dengan **Nash bargaining** (maks. hasil kali surplus di atas batas minimum), atau utilitarian bila tidak ada opsi di atas batas |

### 5.2 Database
File `control_center/runtime/control_center.db` (SQLite).

| Tabel | Isi | Baris setelah S1 |
|---|---|---|
| `messages` | Semua pesan A2A: pengirim, penerima, tipe, task, payload, status antar, latensi, `run_id` | 58 |
| `trace` | Jejak keputusan semua agen: persepsi, penalaran, keputusan, alternatif, KPI, butuh manusia | 41 |
| `env_events` | Kejadian lingkungan yang disuntikkan | 2 |
| `kpi_snapshots` | KPI ekosistem saat baseline dan setelah gangguan | 2 |
| `scenario_runs` | Riwayat run skenario beserta hasil | per run |
| `comparisons` | Perbandingan 3 strategi sekaligus | — |

### 5.3 Koneksi
- **Masuk:** `POST /a2a/send` dari kelima perusahaan (pengirim harus sama dengan pemilik API key), `POST /trace` (jejak keputusan).
- **Keluar:** mengantar pesan ke `/a2a/inbox` perusahaan penerima (satu worker, berurutan); `REQUEST mediation_utility`
  ke OceanLine dan `INFORM mediation_result` ke SmartPort saat mediasi.
- **Membaca:** `shared/kpi` kelima perusahaan (untuk J), `shared/fleetEta`, `shared/berth-plan`, `Shared/DeliveryStatus`,
  `shared/status-pengiriman` (XML), `shared/declaration-status`, serta `/.well-known/agent-card.json` dan `/agents/status`.

### 5.4 API (port 8000)
| Kelompok | Endpoint | Siapa boleh |
|---|---|---|
| Bus | `POST /a2a/send`, `GET /a2a/messages`, `GET /a2a/conversations` | kunci perusahaan; perusahaan hanya melihat pesannya sendiri |
| Jejak | `POST /trace`, `GET /trace` | kunci perusahaan; perusahaan hanya melihat jejaknya sendiri |
| Kendali simulasi | `POST /scenario/run`, `/scenario/compare`, `/sim/reset`, `/sim/config`, `/sim/start-day`, `/sim/wait-idle`, `/env/inject`, `/bus/config`, `/kpi/snapshot` | **hanya kunci Control Center** (401 tanpa kunci, 403 perusahaan lain), input divalidasi (422) |
| Baca | `/scenario/status`, `/scenarios`, `/sim/config`, `/kpi`, `/kpi/history`, `/registry`, `/ecosystem/state`, `/schema-mapping`, `/evaluation`, `/health` | terbuka *(di branch `revisi/oceanline`, `/kpi`, `/ecosystem/state`, `/registry` diwajibkan kunci admin; belum di main)* |

### 5.5 AI & algoritma
- **Mediasi Nash bargaining:** pilih opsi yang memaksimalkan `(U_SP − d_SP) × (U_OL − d_OL)` dengan `d` = batas minimum
  masing-masing. Pada S8 (buntu 3 ronde) hasilnya opsi C, sama dengan S1.
- **Objektif J** dihitung di `control_center/kpi.py` (lihat bab 12).
- **Schema mapping:** satu adapter per perusahaan menerjemahkan data native ke model kanonik (waktu = jam sejak T0,
  snake_case, juta Rp). Contoh: OceanLine `predictedEtaUtc 2026-11-20T05:00:00Z` → `eta_h = 12.0`; ImportExport
  `<status_pabean>RILIS` → `customs_status = RELEASED`.

### 5.6 Manusia dalam keputusan
Ecosystem Admin memilih skenario, strategi, dan apakah **petugas Bea Cukai disimulasikan** (`auto_officer`). Dengan
auto_officer OFF, semua deklarasi menunggu petugas sungguhan di Customs. Control Center tidak pernah memutuskan rilis.

### 5.7 Dashboard (:8500)
| Tab | Isi |
|---|---|
| Ringkasan Ekosistem | Skor J, biaya, ketepatan waktu, status 5 perusahaan, untung-rugi tiap perusahaan, jadwal dermaga |
| Jalankan Skenario | Pilih skenario, strategi, proxy petugas, jeda pesan; ubah kondisi manual |
| Percakapan Agen | Diagram pesan antar-perusahaan, tabel pesan, "siapa mengirim ke siapa" |
| Tawar-menawar | Negosiasi SmartPort ↔ OceanLine dan langkah tawar lain |
| Jejak Keputusan AI | 60 keputusan terbaru: persepsi, penalaran, keputusan |
| Hasil & Evaluasi | Skor J per skenario × strategi, perbandingan |
| Data Bersama | Pemetaan kolom asli → format bersama, contoh 1 waktu dalam 5 format |
| Arsitektur | Diagram sistem, model E_i per perusahaan, Agent Card |

Rencana penyederhanaan UI ada di `docs/REDESAIN_CONTROL_CENTER.md` (branch `docs/redesain-control-center`).

### 5.8 Perbaikan & sisa
- ✅ Endpoint kendali wajib kunci Control Center, validasi input, lock agar skenario tidak ganda, skenario `FAILED`
  bila perusahaan mati (PR #3).
- ✅ Role tunggal di semua dashboard, login tanpa dropdown (Tahap 1, PR #3).
- ⏳ Dasar pembagi J (300 / 9 / 2) belum terdokumentasi; 9 dan 2 tidak sesuai nilai hari normal (bab 12).
- ⏳ `/scenario/status` tanpa kunci masih memperlihatkan utilitas semua perusahaan (temuan audit Amel).
- ⏳ Status run gagal: server menulis `FAILED`, dashboard menunggu `ERROR`.

---

## 6. 🚢 OceanLine Shipping

> Rincian lengkap (contoh dokumen JSON, diagram status negosiasi) ada di catatan Amel `catatan_projek.html`
> (branch `revisi/oceanline`). Bab ini adalah ringkasannya dengan template yang sama dengan sistem lain.

### 6.1 Peran & agen
Perusahaan pelayaran dengan 4 kapal kontainer (V001, V002, V003, V005); V004 dan V006 milik pelayaran mitra.

| Agen | Tugas | Keputusan |
|---|---|---|
| `eta_agent` | Memperkirakan jam tiba dari cuaca, gelombang, arus, kepadatan | Kirim `eta_update` ke SmartPort bila berubah ≥ 0,5 jam |
| `negotiation_agent` | Menilai tawaran jadwal dermaga dengan kerugian OceanLine `U_OL` | Terima / tawar balik; atau menunggu keputusan karyawan |
| `manifest_agent` | Membagikan daftar muatan | Manifest lengkap ke Bea Cukai; B/L milik ImportExport saja ke ImportExport |

### 6.2 Database
`enterprises/oceanline/runtime/oceanline.db`, pola **document store**: tabel `documents` (koleksi JSON) + `auditEvents`
(hash-chain). Setelah S1: 21 dokumen (`vessels` 6, `manifests` 6, `etaPredictions` 4, `berthWindows` 4,
`negotiations` 1) dan 13 entri audit.

```mermaid
erDiagram
  DOCUMENTS ||--o{ VESSELS : "koleksi"
  DOCUMENTS ||--o{ MANIFESTS : "koleksi"
  DOCUMENTS ||--o{ ETAPREDICTIONS : "koleksi"
  DOCUMENTS ||--o{ BERTHWINDOWS : "koleksi"
  DOCUMENTS ||--o{ NEGOTIATIONS : "koleksi"
  VESSELS ||--o{ MANIFESTS : "membawa"
  VESSELS ||--o| ETAPREDICTIONS : "diprediksi"
  VESSELS ||--o| BERTHWINDOWS : "dijadwalkan"
  DOCUMENTS { text collection PK
    text doc_id PK
    text body "JSON camelCase" }
  ETAPREDICTIONS { string vesselId PK
    float rawDelayHours
    float p10
    float p90
    string predictedEtaUtc }
  NEGOTIATIONS { string negId PK
    json rounds
    string status
    string agreedOption }
```

### 6.3 Koneksi
| Arah | Tipe · task | Isi | Di S1 |
|---|---|---|---|
| Lingkungan → OL | `ENV_EVENT start_of_day`, `weather_update` | cuaca per kapal | 2 |
| OL → SmartPort | `INFORM`/`ALERT eta_update` | eta_h, delay, P10/P90, ukuran kapal | 2 |
| OL → Customs | `INFORM cargo_manifest` | B/L, consignee, HS, kontainer, berat | 4 |
| OL → ImportExport | `INFORM arrival_notice` | kapal, ETA, B/L milik ImportExport | 2 |
| SmartPort → OL | `PROPOSE` / `CONFIRM berth_negotiation`, `INFORM berth_plan` | opsi jadwal, versi rencana | 1 / 1 / 3 |
| OL → SmartPort | `ACCEPT` / `COUNTER_PROPOSE` | opsi pilihan (tanpa angka kerugian) | 1 |
| CC ↔ OL | `REQUEST`/`INFORM mediation_utility` | utilitas tiap opsi (hanya ke mediator) | S8 |

Pihak lain yang membaca: Control Center (`shared/kpi`, `shared/fleetEta`), Customs (MCP `get_manifest`). GlobalCargo
**ditolak 403** untuk manifest.

### 6.4 API (port 8001) · 14 endpoint native + MCP
`/api/v1/vessels`, `/vessels/{id}`, `/ais/live`, `/etaPredictions`, `POST /eta/predict`, `/model`, `/manifests`,
`/negotiations`, `GET/POST /negotiationMode`, `POST /negotiations/{id}/decision`, `/berthWindows`,
`/shared/fleetEta`, `/shared/kpi`. Tool MCP: `get_vessel_eta`, `get_manifest` (Customs saja), `predict_eta`.

### 6.5 AI
| | |
|---|---|
| Model | `GradientBoostingRegressor` (800 pohon, depth 4, lr 0,03) + dua model kuantil P10/P90 |
| Data | 6.000 perjalanan sintetis (4.800 latih / 1.200 uji) |
| Fitur | jarak, kecepatan rencana, angin, gelombang, arus, kepadatan, ukuran kapal; terpenting **gelombang 0,51**, angin 0,20, jarak 0,15 |
| Metrik | MAE **0,246 jam** (≈15 menit) vs 1,885 jam (percaya jadwal) vs 1,381 jam (regresi linear); R² 0,977 |
| Kasus S1 | angin 35 kn, gelombang 3,6 m → telat **4,1 jam** (3,2–4,2) → ETA 08:00 → 12:00 WIB |
| Catatan jujur | Data dibuat dari rumus sendiri, jadi R² tinggi berarti model mempelajari rumusnya, bukan akurat di dunia nyata. Kepadatan pelabuhan ikut menambah telat padahal antrean dermaga sudah dihitung SmartPort. |

### 6.6 Manusia dalam keputusan
Mode **"Saya yang memutuskan"** (tab Jadwal Sandar): tawaran SmartPort berstatus `WAITING_HUMAN`, karyawan memilih
Terima atau Tawar balik + pesan, AI hanya memberi saran (di S1: *opsi A rugi Rp37,7 jt, minta C Rp15 jt*). Mode
bertahan walau skenario di-reset. *(Belum di main: batas waktu 120 detik → AI mengambil alih `AI_TIMEOUT`, dan Control
Center menunggu keputusan karyawan sebelum skenario selesai.)*

### 6.7 Dashboard (:8501)
Hari Ini · Di Mana Kapalnya? (peta jalan/satelit + kapal nyata AIS) · Kapan Tiba? (rentang, alasan, coba sendiri) ·
Jadwal Sandar (mode karyawan, cerita tawar-menawar) · Untuk Teknisi (manifest + uji akses, agen, data mentah, audit).

### 6.8 Perbaikan & sisa
- ✅ Peta jalan/satelit + AIS, role tunggal, what-if dengan validasi 422, uji akses governance dari UI.
- ✅ *(belum di main)* ETA baru dikirim ke Bea Cukai, status tanpa PIB, `AI_TIMEOUT`, catatan HTML + diagram.
- ⏳ Nomor ronde negosiasi berbeda (OceanLine 1, SmartPort 2); hasil mediasi S8 tidak terlihat di OceanLine.
- ⏳ Keputusan kecepatan kapal (percepat vs slow steaming) belum ada.

---

## 7. ⚓ SmartPort Terminal

### 7.1 Peran & agen
Operator terminal: mengatur kapal mana sandar di dermaga mana (B1–B3) dan kapan kontainer boleh diambil truk.

| Agen | Tugas | Keputusan |
|---|---|---|
| `berth_planning_agent` | Menyusun jadwal dermaga (MIP), penjadwalan ulang, negosiasi jendela sandar | Terbitkan rencana baru; bila menggeser kapal mitra → `PROPOSE` dulu; konsesi linear tiap ronde; minta mediasi bila buntu |
| `operations_monitor_agent` | Memantau crane & dermaga | Crane rusak (`crane_breakdown`) → minta jadwal disusun ulang |
| `yard_agent` | Menghitung jam selesai bongkar & kontainer siap (setelah rilis Bea Cukai) | Kirim `container_availability` ke GlobalCargo dan `container_status` ke ImportExport |

### 7.2 Database
`enterprises/smartport/runtime/smartport.db`, SQL relasional ternormalisasi.

| Tabel | Kolom penting | Baris setelah S1 |
|---|---|---|
| `berth` | berth_id, length_m, max_draft_m, cranes, crane_rate, status, degradations | 3 |
| `vessel_call` | vessel_id, carrier, is_partner_agent, loa_m, draft_m, containers, eta_sched, eta_current, doc_status | 6 |
| `berth_plan` | plan_version, vessel_id, berth_id, start_time, end_time, wait_h | 18 (3 versi × 6 kapal) |
| `plan_meta` | plan_version, trigger, strategy, mode, solver, objective, solve_ms, sp_utility, negotiation_id | 3 |
| `container_batch` | batch_id, shipment_id, vessel_id, trucker, containers, customs_status, release_time, hold, lane | 14 |
| `yard_block` | block_id, capacity_teu, used_teu | 4 |
| `negotiation` | neg_id, counterpart, status, round, options_json, offers_json, agreed_option, log_json | 1 |
| `audit_log` | hash-chain | 14 |

```mermaid
erDiagram
  BERTH ||--o{ BERTH_PLAN : "dipakai"
  VESSEL_CALL ||--o{ BERTH_PLAN : "dijadwalkan"
  PLAN_META ||--o{ BERTH_PLAN : "versi"
  VESSEL_CALL ||--o{ CONTAINER_BATCH : "membawa"
  NEGOTIATION ||--o| PLAN_META : "menghasilkan"
  YARD_BLOCK ||--o{ CONTAINER_BATCH : "menampung"
```

### 7.3 Koneksi
| Arah | Tipe · task | Di S1 |
|---|---|---|
| OceanLine → SP | `INFORM`/`ALERT eta_update` | 2 |
| ImportExport → SP | `INFORM document_status` (COMPLETE/INCOMPLETE per kapal) | 2 |
| Customs → SP | `INFORM customs_release` | 5 |
| Lingkungan → SP | `ENV_EVENT crane_breakdown` | S3 |
| SP → OceanLine | `PROPOSE`, `CONFIRM berth_negotiation`, `INFORM berth_plan` | 1, 1, 3 |
| SP → GlobalCargo | `INFORM container_availability` | 7 |
| SP → ImportExport | `INFORM container_status` | 7 |
| SP → Control Center | `MEDIATION_REQUEST berth_mediation` | S8 |

Data dibagikan: `shared/berth-plan` (OceanLine hanya kapal miliknya), ketersediaan kontainer (GlobalCargo hanya yang
trucker-nya GlobalCargo).

### 7.4 API (port 8002) · 10 endpoint + MCP
`/api/berths`, `/vessel-calls`, `/berth-plan`, `/berth-plan/history`, `/yard/container-batches`, `/yard/availability`,
`/negotiations` (Control Center), `POST /planner/what-if`, `/shared/berth-plan`, `/shared/kpi`.
Tool MCP: `get_berth_plan`, `get_container_availability`.

### 7.5 AI & algoritma
| | |
|---|---|
| Model | **Mixed-Integer Programming** time-indexed: slot 30 menit, horizon 48 jam, `scipy.optimize.milp` (HiGHS) |
| Kendala | tiap kapal tepat satu slot mulai; satu kapal per dermaga per slot; LOA ≤ panjang, draft ≤ kedalaman, t ≥ ETA; kapal yang sudah sandar dibekukan (freeze 0,5 jam) |
| Ukuran | ±960 variabel biner, 339 kendala, solve ±0,2 detik |
| Biaya | tunggu kapal Rp12 jt/jam (Rp6 jt bila diberi tahu ≥ 6 jam), telat berangkat Rp10 jt/jam, crane (lembur malam ×1,5), stabilitas rencana; kapal dokumen pending berbobot 0,15 |
| Mode | global = biaya ekosistem; local = penalti kontrak + crane SmartPort saja; static = FCFS tanpa optimasi |
| Negosiasi | alternating offers maks. 3 ronde, konsesi linear sampai batas `max_concession_jt` 40; opsi tambahan "+1 mobile crane" (Rp18 jt) |
| Kasus S1 | opsi A (U_SP 1.778,75) ditawarkan, OceanLine minta C, SmartPort setuju C (U_SP 1.763,25; objektif global 209,6 vs 217,0) |
| What-if | V001 tiba 15:00: rata-rata menunggu 0,08 jam (global) vs 0,33 jam (FCFS) |

### 7.6 Manusia dalam keputusan
Governance mewajibkan **Port Planner** menyetujui rencana yang memindahkan > 3 kapal. **Di kode belum ditegakkan**:
rencana tetap diterbitkan, hanya diberi tanda `human_required` di jejak keputusan. Kontainer tidak pernah keluar gerbang
tanpa status `RELEASED` dari Bea Cukai.

### 7.7 Dashboard (:8502)
Hari Ini (status dermaga) · Jadwal Berubah Apa? (bandingkan dua versi) · Coba Atur Ulang (what-if, hanya simulasi) ·
Tawar-menawar · Kontainer Siap Diambil? (kontainer untuk truk, lapangan penumpukan) · Untuk Teknisi.

### 7.8 Perbaikan & sisa
- ✅ Tabel audit saat startup, Gantt kosong, validasi what-if (branch `revisi/smartport`, sudah di main).
- ⏳ Aturan persetujuan > 3 kapal belum ditegakkan.
- ⏳ Biaya crane internal ikut terkirim ke OceanLine di `berth_plan` (kebocoran data, audit Amel).

---

## 8. 🚚 GlobalCargo Logistics

### 8.1 Peran & agen
Perusahaan truk: menjemput kontainer di pelabuhan dan mengantar ke gudang importir sebelum batas waktu.

| Agen | Tugas | Keputusan |
|---|---|---|
| `fleet_planning_agent` | Jadwal truk (VRPTW multi-trip + local search) + model peluang telat | Jadwal ulang saat ketersediaan/armada berubah; `EARLY_WARNING` bila P(telat) ≥ 60% |
| `route_agent` | Graf jalan & rute tercepat (Dijkstra) | Jalan ditutup/macet → hitung ulang waktu tempuh |
| `commercial_agent` | Menjawab permintaan penawaran (Contract Net) standar & ekspres | Harga berdasarkan biaya & kapasitas (what-if VRP); subkon > Rp50 jt butuh Logistics Manager |

### 8.2 Database
`enterprises/globalcargo/runtime/globalcargo.db`, SQL dengan nama tabel/kolom **PascalCase**.

| Tabel | Kolom penting | Baris setelah S1 |
|---|---|---|
| `Truck` | TruckId, Type (OWN/SUBCON), Status, HomeNode, CostPerTrip, DedicatedShipment | 8 |
| `RoadNode` / `RoadEdge` | node & ruas, Minutes, RoadType, Status, CongestionFactor | 14 / 16 |
| `Contract` | Customer, ShipmentRef, DestinationNode, DeadlineEpoch, Type, PricePerTrip, PenaltyRate | 8 |
| `TransportJob` | JobId (1 kontainer = 1 job), ReadyEpoch, DeadlineEpoch, ReadyStatus, PriorityWeight, Express | 46 |
| `PendingAvailability` | kabar kontainer yang menunggu | 6 |
| `TripPlan` | PlanVersion, JobId, TruckId, Seq, Pickup/Delivered/DoneEpoch | 152 (8 versi) |
| `PlanMeta` | PlanVersion, TriggerName, Strategy, Objective, TrucksUsed, LateContainers | 8 |
| `ShipmentRisk` | PlanVersion, ShipmentRef, LateRisk, RiskLevel, FeaturesJson | 28 |
| `Quote` | penawaran harga | 1 |
| `AuditLog` | hash-chain | 15 |

```mermaid
erDiagram
  CONTRACT ||--o{ TRANSPORTJOB : "1 kontainer = 1 job"
  TRANSPORTJOB ||--o{ TRIPPLAN : "dijadwalkan"
  TRUCK ||--o{ TRIPPLAN : "mengangkut"
  PLANMETA ||--o{ TRIPPLAN : "versi"
  PLANMETA ||--o{ SHIPMENTRISK : "dinilai"
  ROADNODE ||--o{ ROADEDGE : "terhubung"
```

### 8.3 Koneksi
| Arah | Tipe · task | Di S1 |
|---|---|---|
| SmartPort → GC | `INFORM container_availability` | 7 |
| ImportExport → GC | `CFP trucking_request`, `ACCEPT`; `CFP express_request`, `ACCEPT`/`REJECT` | 1, 1 |
| Lingkungan → GC | `truck_breakdown`, `road_closure`, `road_reopen` | S4, S5 |
| GC → ImportExport | `PROPOSE trucking_request` (commercial), `INFORM delivery_plan` | 1, 3 |

Data dibagikan: `Shared/DeliveryStatus` (pelanggan hanya pengirimannya), `RoadNetwork` (ImportExport). Struktur biaya
dan margin tidak dibagikan.

### 8.4 API (port 8003) · 11 endpoint + MCP
`/gc/v2/Fleet`, `/Jobs`, `/TripPlan`, `/RoadNetwork`, `/Route` (404/`NO_ROUTE`), `/Contracts`, `/Shared/DeliveryStatus`,
`/Shared/Kpi`, `/RiskModel`, `/Risk`, `POST /Risk/WhatIf`. Semua respons dibungkus `{Status, Data}`, waktu epoch.
Tool MCP: `shortest_route`, `get_delivery_status`.

### 8.5 AI & algoritma
| | |
|---|---|
| Rute | **Dijkstra** (networkx). Banjir tol Bekasi–Cikarang: 84 → **156 menit** lewat Kalimalang |
| Jadwal | **VRPTW multi-trip**: konstruksi greedy (EDD berbobot prioritas importir pada mode kerja sama; FCFS pada mode lokal) + local search relocate (2.500 evaluasi); trip berjalan dibekukan |
| Objektif kerja sama | Σ bobot prioritas × keterlambatan + SLA + lembur + kongesti yard (0,1 jt/kontainer-jam) + biaya truk |
| Model peluang telat | `GradientBoostingClassifier` (300 pohon, depth 3); data 10.635 baris dari rencana VRPTW yang direalisasikan dengan noise (8.525 latih / 2.110 uji) |
| Metrik | ROC-AUC **0,969**, akurasi 0,90, presisi telat 0,913, recall telat 0,883, Brier 0,07 |
| What-if | kondisi normal **17%** (rendah); kondisi banjir **99,6%** (tinggi) |
| Catatan jujur | Regresi logistik sederhana hampir sama bagusnya (ROC-AUC 0,968). Datanya sintetis dari planner sendiri. Model hanya peringatan dini, tidak mengubah jadwal, jadi angka evaluasi J tidak berubah. |

### 8.6 Manusia dalam keputusan
- Penawaran truk **subkon > Rp50 jt** ditandai butuh **Logistics Manager**.
- Peringatan dini (≥ 60%) muncul sebagai keputusan `EARLY_WARNING` ✋ untuk ditindaklanjuti manusia.
- Truk tidak keluar gerbang tanpa status kontainer `CONFIRMED` (sudah dirilis Bea Cukai).

### 8.7 Dashboard (:8503)
Hari Ini (pengiriman ke pelanggan) · Jadwal Truk (Gantt, garis "sekarang") · Rute Jalan (asal–tujuan, waktu tempuh) ·
Risiko Telat (AI) (tabel peluang + coba sendiri) · Truk, Kontainer & Kontrak (armada, kesiapan, kontrak, penawaran) ·
Untuk Teknisi.

### 8.8 Perbaikan & sisa
- ✅ Model peluang telat + tab baru, `Route` 404/`NO_ROUTE`, metrik tidak lagi "None j", governance `RiskModel` (branch `revisi/globalcargo`).
- ⏳ Penawaran trucking yang ditolak ImportExport (`REJECT`) belum ditangani GlobalCargo; penawaran tidak pernah ditutup (audit Amel: **RUSAK**).

---

## 9. 📦 ImportExport Corp

### 9.1 Peran & agen
Importir pemilik barang: memastikan dokumen lengkap, mengajukan pemberitahuan impor (PIB), dan memesan truk supaya
barang sampai sebelum jam produksi.

| Agen | Tugas | Keputusan |
|---|---|---|
| `document_agent` | Klasifikasi & ekstraksi dokumen (NLP), cek kelengkapan R1–R7, ajukan PIB | Status COMPLETE/INCOMPLETE → kabar ke SmartPort; PIB otomatis ke Customs (`auto_submit_declaration`) |
| `procurement_agent` | Kontrak truk, pantau ETA gudang vs batas PO, negosiasi ekspres | CFP ke GlobalCargo; terima penawaran termurah dalam batas Rp4 jt/trip; ekspres bila manfaat ≥ 1,2 × biaya; > Rp50 jt ditahan untuk Trade Officer |

### 9.2 Database
`enterprises/importexport/runtime/importexport.db`, skema **berbahasa Indonesia**, API XML.

| Tabel | Kolom penting | Baris setelah S1 |
|---|---|---|
| `pesanan_pembelian` | nomor_po, pemasok, kode_hs, nilai_usd, gudang_tujuan, batas_waktu, denda_per_jam_juta, wajib_izin_impor | 6 |
| `pengiriman` | id_pengiriman, nomor_bl, kapal_id, status_dokumen, skor_kesiapan, nomor_aju, status_pabean, jalur, status_angkutan, terlambat_jam | 6 |
| `dokumen` | id_dokumen, jenis_prediksi, keyakinan, teks, hasil_ekstraksi | 25 |
| `pemberitahuan_impor` | nomor_aju, status, payload | 5 |
| `kontrak_angkutan` | penyedia, jenis (STANDAR/EKSPRES), tarif_per_trip, biaya_tambahan_total | 6 |
| `permintaan_penawaran` | jenis, daftar_pengiriman, status | 1 |
| `persetujuan_ekspres` | biaya_tambahan_juta, manfaat_juta, status (MENUNGGU/…), diputuskan_oleh | 0 |
| `log_audit` | hash-chain | 12 |

```mermaid
erDiagram
  PESANAN_PEMBELIAN ||--o{ PENGIRIMAN : "dikirim"
  PENGIRIMAN ||--o{ DOKUMEN : "punya"
  PENGIRIMAN ||--o| PEMBERITAHUAN_IMPOR : "diajukan"
  PERMINTAAN_PENAWARAN ||--o{ KONTRAK_ANGKUTAN : "menghasilkan"
  PENGIRIMAN ||--o| KONTRAK_ANGKUTAN : "diangkut"
  PENGIRIMAN ||--o{ PERSETUJUAN_EKSPRES : "usulan"
```

### 9.3 Koneksi
| Arah | Tipe · task | Di S1 |
|---|---|---|
| OceanLine → IE | `INFORM arrival_notice` | 2 |
| Lingkungan → IE | `ENV_EVENT documents_received` | S2 |
| IE → SmartPort | `INFORM document_status` | 2 |
| IE → Customs | `REQUEST customs_declaration` (PIB) | 5 |
| Customs → IE | `INFORM declaration_received`, `customs_release`; `REQUEST document_request` | 5, 5 |
| IE ↔ GlobalCargo | `CFP` → `PROPOSE` → `ACCEPT` (trucking & ekspres); `INFORM delivery_plan` masuk | 1/1/1, 3 |
| SmartPort → IE | `INFORM container_status` | 7 |

Data dibagikan: `shared/status-pengiriman` (Control Center, GlobalCargo, SmartPort); isi dokumen lengkap hanya untuk
Customs. Nilai PO dan denda internal tidak dibagikan; GlobalCargo hanya menerima bobot prioritas.

### 9.4 API (port 8004) · 15 endpoint (XML) + MCP
`/api/xml/pesanan`, `/pengiriman`, `/dokumen`, `/dokumen/teks`, `/kesiapan`, `POST /dokumen/analisis`, `/model`,
`/kontrak`, `POST /kontrak/tender-ulang`, `/pemberitahuan-impor`, `POST /pemberitahuan-impor/ajukan`,
`/ekspres/persetujuan`, `POST /ekspres/keputusan`, `/shared/status-pengiriman`, `/kpi`.
Tool MCP: `get_document_readiness`.

### 9.5 AI & algoritma
| | |
|---|---|
| Klasifikasi dokumen | **TF-IDF** (kata 1–2 + karakter 3–5) + **Logistic Regression**, 6 jenis (invoice, packing list, B/L, COO, izin impor, asuransi) |
| Data & metrik | 540 latih / 180 uji, akurasi **97,8%**; dokumen dengan keyakinan < 50% diberi label `TIDAK_DIKENALI` |
| Ekstraksi | regex: HS code, nilai, kuantitas, berat, B/L, negara asal |
| Aturan R1–R7 | dokumen wajib, qty = packing list, HS = PO, nilai ±5%, berat ≈ B/L, dll. |
| Contoh | SHP-003 **INCOMPLETE** (kurang Persetujuan Impor & COO AIFTA); invoice contoh → INVOICE 97,7%; packing list → PACKING_LIST 88% |
| Contract Net | CFP → PROPOSE → ACCEPT; ekspres bila denda dihindari ≥ 1,2 × surcharge |
| Catatan jujur | Dokumen latih dibuat dari template, jadi akurasi tinggi wajar; dokumen nyata yang berantakan akan lebih sulit. |

### 9.6 Manusia dalam keputusan
Trade Officer memutuskan: biaya **ekspres > Rp50 jt** (usulan ditahan `MENUNGGU`), pengajuan **PIB manual** bila
`auto_submit_declaration` dimatikan, **tender ulang** bila semua penawaran terlalu mahal, dan koreksi nilai pabean atas
permintaan Bea Cukai. Di skenario standar, usulan ekspres > Rp50 jt **tidak pernah muncul**.

### 9.7 Dashboard (:8504)
Hari Ini · Dokumen Sudah Lengkap? (alur langkah, hasil R1–R7, isi asli dokumen, ajukan PIB manual) · Cek Dokumen dengan
AI (tempel/unggah teks) · Persetujuan & Truk (usulan ekspres, pengiriman tanpa truk + tender ulang, kontrak, status PIB) ·
Untuk Teknisi (data mentah XML).

### 9.8 Perbaikan & sisa
- ✅ 13 perbaikan (startup 500, analisis dokumen crash, proposal tanpa CFP, ekspres > Rp50 jt ditahan, status PIB
  mengikuti Customs, data minimization `/dokumen/teks`, 76 test) (branch `revisi/importexport`).
- ✅ *(belum di main)* `document_request` dari Customs diproses (dulu diabaikan).
- ⏳ `persetujuan_ekspres` tidak pernah terisi di skenario standar; butuh skenario khusus untuk demo.

---

## 10. 🛃 Customs Authority

### 10.1 Peran & agen
Otoritas Bea Cukai: menilai risiko deklarasi impor. **AI hanya merekomendasikan**; rilis, tahan, dan tolak selalu
diputuskan petugas (Customs Officer).

| Agen / pelaku | Tugas | Keputusan |
|---|---|---|
| `verification_agent` | Menyimpan manifest; mencocokkan deklarasi dengan manifest OceanLine dan dokumen asli ImportExport (cek silang 3 sumber) | Minta dokumen tambahan (`document_request`) bila izin lartas tidak ada atau konsistensi < 0,90 |
| `risk_agent` | Skor risiko (Isolation Forest) + aturan P1–P9 + penjelasan | **Rekomendasi** jalur HIJAU/KUNING/MERAH; nota intelijen → rekomendasi TAHAN |
| Meja petugas (manusia) | Setujui / Tahan / Tolak | Tahan/Tolak wajib alasan; rilis MERAH wajib catatan + konfirmasi; hanya role Customs Officer (lainnya 403) |

### 10.2 Database
`enterprises/customs/runtime/customs.db`, SQL + audit hash-chain.

| Tabel | Kolom penting | Baris setelah S1 |
|---|---|---|
| `declarations` | declaration_no, shipment_ref, hs_code, origin_country, customs_value_usd, containers, status, recommended_lane, final_lane, release_at, manifest_match | 5 |
| `risk_assessments` | anomaly_score, anomaly_percentile, recommended_lane, rule_hits, features, reason | 5 |
| `officer_decisions` | officer, role, decision, final_lane, notes, is_simulated_human, ai_lane, followed_ai, wait_h | 5 |
| `document_checks` | hasil cek silang | 0 |
| `hs_reference` / `origin_risk` | nilai referensi per HS, risiko negara asal | 16 / 12 |
| `intel_alerts` | nota intelijen aktif | 0 (S6: 1) |
| `document_requests` | permintaan dokumen ke ImportExport | 0 |
| `manifests` | salinan manifest OceanLine | 6 |
| `audit_trail` | hash-chain | 14 |

```mermaid
erDiagram
  DECLARATIONS ||--o{ RISK_ASSESSMENTS : "dinilai AI"
  DECLARATIONS ||--o{ OFFICER_DECISIONS : "diputuskan petugas"
  DECLARATIONS ||--o{ DOCUMENT_REQUESTS : "minta dokumen"
  DECLARATIONS ||--o| DOCUMENT_CHECKS : "cek silang"
  MANIFESTS ||--o{ DECLARATIONS : "dicocokkan"
  HS_REFERENCE ||--o{ DECLARATIONS : "nilai acuan"
  INTEL_ALERTS }o--o{ DECLARATIONS : "memicu TAHAN"
```

### 10.3 Koneksi
| Arah | Tipe · task | Di S1 |
|---|---|---|
| OceanLine → CU | `INFORM cargo_manifest` | 4 |
| ImportExport → CU | `REQUEST customs_declaration` | 5 |
| Lingkungan → CU | `ENV_EVENT risk_intel` | S6 |
| CU → ImportExport | `INFORM declaration_received`, `customs_release`; `REQUEST document_request` | 5, 5 |
| CU → SmartPort | `INFORM customs_release` | 5 |
| CU → OceanLine | MCP `get_manifest` (cadangan) | — |
| CU → ImportExport | REST `/api/xml/dokumen` (cek silang) | — |

Data dibagikan: hanya **status** deklarasi (ImportExport miliknya, SmartPort status rilis); skor risiko, aturan, dan
nota intelijen **tidak dibagikan** ke siapa pun (sejak revisi Iko, juga tidak masuk jejak keputusan global).

### 10.4 API (port 8005) · 22 endpoint + web app + MCP
Deklarasi & antrian (`/customs/api/declarations`, `/review-queue`, `/declarations/{no}/insights`), keputusan petugas
(`POST/GET /officer/decisions`, `POST /officer/request-documents`, `/officer/kpi`, `/document-requests`), model
(`/risk-model`, `POST /risk/what-if`, `/policy-rules`, `/intel`, `/manifests`), belajar dari petugas
(`/policy-learning`, `POST /policy-learning/apply`, `/reset`), `/a2a-feed`, `shared/declaration-status`, `shared/kpi`,
serta web app `/ui/`. Tool MCP: `get_declaration_status`.

### 10.5 AI & algoritma
| | |
|---|---|
| Model | `IsolationForest` (300 pohon, contamination 0,08) + aturan kebijakan P1–P9 |
| Fitur | rasio nilai/referensi HS, risiko negara asal, skor importir, konsistensi dokumen, berat per kontainer, lartas tanpa izin |
| Data | 3.000 deklarasi historis sintetis (8,7% pelanggaran) |
| Metrik | ROC-AUC **0,927**; recall flag K+M **89,7%**; presisi MERAH **98,4%**; presisi flag K+M 48,9%; porsi jalur 84% HIJAU · 11,8% KUNING · 4,2% MERAH |
| Contoh | SHP-006 **MERAH**: P3 nilai 29% dari referensi + P4 anomali persentil 97%; SHP-002 HIJAU |
| Counterfactual | "Apa yang mengubah jalur": SHP-006 turun ke KUNING bila nilai ≥ USD 252.000 (35% referensi) |
| Belajar dari petugas | Statistik override per aturan → usulan ambang (mis. P5 85% → 88%), berlaku hanya bila Customs Officer menyetujui + alasan |
| Catatan jujur | Metrik dihitung pada data yang sama dengan data latih; aturan P3/P6 memeriksa rasio nilai, sama dengan cara data pelanggaran dibuat, jadi sebagian penilaiannya melingkar. Separuh flag kuning/merah adalah alarm palsu (presisi 48,9%), wajar untuk alat penyaring yang diperiksa manusia. |

### 10.6 Manusia dalam keputusan
**Semua** rilis (SPPB), tahan, dan tolak oleh **Customs Officer**. Mode `auto_officer` hanya proxy manusia untuk
evaluasi KPI dan dicatat `is_simulated_human = 1`. Setiap keputusan tercatat bersama rekomendasi AI saat itu, apakah
mengikuti atau menolak saran AI, dan waktu tunggu dibanding target (HIJAU 0,5 j · KUNING 3 j · MERAH 8 j).

### 10.7 Dashboard (:8505) & web app (:8005/ui)
Streamlit: Antrian Petugas · Riwayat Keputusan · Semua Deklarasi · Model Risiko (what-if) · Aturan Kebijakan ·
Agen & Pesan (permintaan dokumen) · Data Explorer · Audit & Governance.
Web app petugas: kartu per deklarasi, halaman detail dengan alur langkah, cek silang 3 sumber, "apa yang mengubah
jalur", tenggat dari jadwal bongkar kapal, belajar dari petugas.

### 10.8 Perbaikan & sisa
- ✅ Role tunggal, keputusan wajib alasan (422), penjelasan per deklarasi, permintaan dokumen A2A, KPI meja petugas,
  jejak global tanpa skor risiko, web app + fitur A/B/E/F, 7 test baru (branch `revisi/customs`).
- ⏳ `customs_release` mengirim REJECTED sebagai HOLD dan ikut mengirim jalur (lane) ke SmartPort/ImportExport (audit Amel: **SEMANTIK**).

---

# C · Ekosistem

## 11. Alur skenario

### S1 · Kapal telat karena badai (58 pesan)
```mermaid
sequenceDiagram
  participant ENV as Lingkungan
  participant OL as OceanLine
  participant SP as SmartPort
  participant GC as GlobalCargo
  participant IE as ImportExport
  participant CU as Customs
  ENV->>OL: ENV_EVENT weather_update (01:00)
  OL->>SP: ALERT eta_update (V001 +4 jam)
  OL->>CU: INFORM cargo_manifest
  SP->>SP: MIP hitung opsi A, B, C
  SP->>OL: PROPOSE opsi A
  OL->>SP: COUNTER_PROPOSE opsi C
  SP->>OL: CONFIRM opsi C
  SP->>OL: INFORM berth_plan v3
  SP->>GC: INFORM container_availability
  SP->>IE: INFORM container_status
  GC->>GC: VRPTW jadwal ulang + peluang telat
  GC->>IE: INFORM delivery_plan
```

| Skenario | Gangguan | Agen yang bereaksi | Sistem terdampak |
|---|---|---|---|
| S0 | Hari normal | semua (rencana pagi) | semua |
| S1 | Badai, V001 telat ±4 jam | eta → berth_planning ↔ negotiation → yard → fleet_planning | OL, SP, GC, IE |
| S2 | Dokumen SHP-003 susulan lengkap | document → berth_planning, risk | IE, SP, CU |
| S3 | 2 dari 3 crane B1 rusak (34%) | operations_monitor → berth_planning ↔ negotiation | SP, OL |
| S4 | Banjir tol Bekasi–Cikarang | route → fleet_planning | GC, IE |
| S5 | 4 truk ditarik 09:00–19:00 | fleet_planning, commercial ↔ procurement (ekspres) | GC, IE |
| S6 | Nota intelijen HS 8542 asal China | risk → (petugas) → yard → fleet_planning | CU, SP, GC |
| S7 | S1 + S2 + S3 + S4 sekaligus | semua | semua |
| S8 | S1 + batas konsesi ketat | berth_planning ↔ negotiation buntu 3 ronde → coordinator (Nash) | SP, OL, CC |

Strategi: **static** (rencana awal dibekukan, FCFS), **local** (tiap perusahaan optimasi sendiri, prioritas importir
tidak dibagikan), **collaborative** (objektif ekosistem, negosiasi, mediasi, berbagi prioritas).

## 12. Objektif global J

**J = 0,4 · C/300 + 0,3 · T/9 + 0,2 · R/2 − 0,1 · Q** (makin kecil makin baik), dihitung di `control_center/kpi.py`
dari endpoint `shared/kpi` kelima perusahaan.

| Komponen | Isi | Sumber |
|---|---|---|
| C · biaya (juta Rp) | tunggu & telat kapal + crane + truk + denda importir + kongesti yard (0,1 × dwell × trip) | SmartPort, GlobalCargo, ImportExport |
| T · waktu (jam) | rata-rata tunggu kapal + rata-rata dwell kontainer | SmartPort, GlobalCargo |
| R · risiko | menunggu rilis/4 + menunggu petugas + ditahan + dokumen belum lengkap + 10 × rilis tanpa manusia | GlobalCargo, Customs, ImportExport |
| Q · tepat waktu | rasio kontainer terkirim tepat waktu | GlobalCargo |

**Dasar metode:** penjumlahan berbobot yang dinormalisasi (*weighted sum scalarization*), metode paling umum untuk
optimasi multi-tujuan (Marler & Arora, 2004, *Structural and Multidisciplinary Optimization* 26(6):369–395,
DOI 10.1007/s00158-003-0368-6). Bobot 0,4 / 0,3 / 0,2 / 0,1 adalah **pilihan prioritas tim** (biaya > waktu > risiko >
kualitas).

**Dasar pembagi (temuan):** pembagi dimaksudkan sebagai "nilai hari normal". Hanya C = 300 yang cocok (S0: 300,17 jt).
T hari normal = 5,25 jam (bukan 9), R hari normal = 1,0 (bukan 2; tidak pernah di atas 1 di 27 run).

**Uji ketahanan (dari data 27 run):**
| Variasi | Kerja sama terbaik/seri di semua skenario? | vs rencana kaku | vs sendiri-sendiri |
|---|---|---|---|
| Rumus sekarang (300 / 9 / 2) | ✅ | 21,0% | 28,1% |
| Pembagi nilai hari normal (300,17 / 5,25 / 1) | ✅ | 17,7% | 27,2% |
| Normalisasi rentang min–max | ✅ | 32,1% | 64,4% |
| 80 kombinasi bobot (0,1–0,6, jumlah 1) | ✅ di semua 80 | — | — |

Kesimpulan tidak bergantung pada pilihan bobot maupun pembagi. Utilitas lokal `U_i = Revenue − Cost − RiskPenalty`
tetap dihitung per perusahaan, dan setiap kesepakatan harus di atas batas minimum masing-masing.

## 13. Keamanan & governance

```mermaid
flowchart LR
  A["Permintaan + X-API-Key"] --> B{"Kunci milik siapa?"}
  B -- "tidak ada / salah" --> E1["401"]
  B -- "pemilik" --> OK1["200 · data sendiri"]
  B -- "perusahaan lain / CC" --> C{"governance.json<br/>mengizinkan resource?"}
  C -- "tidak" --> E2["403 + dicatat audit"]
  C -- "ya" --> OK2["200 · data dibatasi<br/>(data minimization)"]
```

| Perusahaan | Resource yang dibuka untuk pihak lain | Keputusan wajib manusia | Batas AI |
|---|---|---|---|
| OceanLine | vessels (SP, CC), fleet_eta (SP, IE, CC), manifests (**Customs saja**), tool `get_vessel_eta` (semua) | deviasi rute / ganti pelabuhan | tidak mengendalikan navigasi; AIS hanya konteks |
| SmartPort | berth_plan_shared (OL, GC, IE, CC), availability (GC, IE, CC), negotiations (CC) | rencana > 3 kapal pindah (Port Planner); rilis tanpa SPPB dilarang | kontainer keluar hanya setelah RELEASED |
| GlobalCargo | DeliveryStatus (IE, CC), RoadNetwork (IE, CC), tool `shortest_route` (IE, SP, CC) | subkon > Rp50 jt (Logistics Manager) | tidak mengirim truk tanpa CONFIRMED; ML hanya peringatan |
| ImportExport | status_pengiriman (CC, GC, SP), dokumen (**Customs saja**) | ekspres > Rp50 jt, PIB manual, koreksi nilai (Trade Officer) | tidak mengubah isi dokumen; tidak menyetujui ekspres di atas batas |
| Customs | declaration_status (IE, SP, CC), policy_rules (semua) | **semua** rilis/tahan/tolak (Customs Officer) | tidak dapat memberi persetujuan; hanya rekomendasi |

Setiap perusahaan punya audit **hash-chain**: tiap entri menyimpan hash entri sebelumnya, jadi perubahan diam-diam
terdeteksi. Endpoint kendali Control Center wajib kunci Control Center (bab 5.4).

## 14. Pengujian & evaluasi

| File test | Jumlah | Butuh server |
|---|---|---|
| `tests/test_algorithms.py` | 12 | tidak |
| `tests/test_importexport.py` | 67 | tidak |
| `tests/test_globalcargo.py` | 3 | tidak |
| `tests/test_integration.py` | 6 | ya |
| `tests/test_integration_importexport.py` | 9 | ya |
| `tests/test_customs.py` | 7 | ya |
| **Total** | **104 lulus** (2 Des 2026) | 82 tanpa + 22 dengan server |

Evaluasi 27 run (`results/evaluation_summary.md`): kerja sama selalu terbaik atau seri; 21% lebih baik dari rencana kaku
(S1, S3–S7) dan 28,1% dari sendiri-sendiri (9 skenario); 0 pelanggaran kepatuhan. Pelajaran utama: optimasi lokal
menimbulkan denda importir Rp75,7 jt bahkan di hari normal; rencana kaku membuat denda Rp281,5 jt saat Bea Cukai
menahan barang (S6), kerja sama 0; di S7 ketepatan waktu kerja sama 67,4% < sendiri-sendiri 71,7%, tetapi denda
tertimbangnya 6× lebih kecil.

## 15. Sinkronisasi API antar-agen

Hasil audit Amel (2 Des 2026) diperluas ke semua sistem. Nama field dan format waktu di semua pesan A2A sudah cocok;
masalahnya ada di arti balasan, kebocoran data, dan ketahanan.

| Interface | Status | Catatan |
|---|---|---|
| OL → SP `eta_update` | ✅ SINKRON | SP hanya membaca vessel_id dan eta_h |
| OL → CU `cargo_manifest` | ✅ SINKRON | aman dikirim ulang |
| OL → IE `arrival_notice` | ✅ SINKRON | kiriman ulang tidak membuat PIB/tender ganda |
| IE → SP `document_status` | ✅ SINKRON | hanya COMPLETE/INCOMPLETE per kapal |
| IE → CU `customs_declaration` | ✅ SINKRON | balasan `declaration_received` |
| SP → GC `container_availability` | ✅ SINKRON | hanya kontainer GlobalCargo |
| SP → OL `berth_plan` | ⚠️ BOCOR | biaya crane internal SmartPort ikut terkirim |
| SP ↔ OL negosiasi | ⚠️ KECIL | nomor ronde beda; hasil mediasi tidak terlihat OL |
| CU → SP/IE `customs_release` | ⚠️ SEMANTIK | REJECTED dikirim sebagai HOLD; jalur ikut terkirim |
| IE ↔ GC `trucking_request` | ❌ RUSAK | GlobalCargo tidak menangani REJECT; penawaran tidak ditutup |
| Tool MCP | ⚠️ BOCOR | beberapa tool belum memakai filter data minimization REST |
| Bus pesan | ⚠️ KECIL | pesan yang diabaikan penerima tetap `DELIVERED` |
| `/scenario/status`, `/governance` | ⚠️ BOCOR | tanpa kunci: utilitas semua perusahaan dan batas tawar OL terbaca |

## 16. Pekerjaan sisa lintas tim

Urutan disarankan (dari yang tidak mengubah KPI ke yang mengubah KPI):

| # | Pekerjaan | Sistem | Mengubah KPI? |
|---|---|---|---|
| 1 | Merge branch `revisi/oceanline` (perbaikan integrasi, AI_TIMEOUT, 109 test) | semua | sedikit (pesan +1 di S1/S7/S8) |
| 2 | Tutup kebocoran: biaya crane di `berth_plan`, jalur di `customs_release`, `/scenario/status` tanpa kunci, filter MCP | SP, CU, CC | tidak |
| 3 | GlobalCargo menangani `REJECT` dan menutup penawaran | GC, IE | tidak |
| 4 | Tegakkan persetujuan Port Planner untuk rencana > 3 kapal | SP | mungkin |
| 5 | Samakan nomor ronde & tampilkan hasil mediasi di OceanLine | SP, OL | tidak |
| 6 | Dokumentasikan dasar pembagi J atau ganti ke nilai hari normal, lalu jalankan ulang evaluasi | CC | ya (21% → 17,7%) |
| 7 | Perbarui slide & LAPORAN: jumlah test (104/109), nama tab baru, fitur HITL OceanLine & Customs | dokumen | — |
| 8 | Skenario khusus untuk memicu persetujuan ekspres > Rp50 jt (demo HITL ImportExport) | IE, CC | tidak |

## 17. Kamus istilah

| Istilah | Arti |
|---|---|
| A2A | Agent-to-Agent: pesan antar-agen bertipe (INFORM, REQUEST, CFP, PROPOSE, COUNTER_PROPOSE, ACCEPT, REJECT, CONFIRM, ALERT, ENV_EVENT, MEDIATION_REQUEST) dengan conversation_id |
| MCP | Model Context Protocol: cara agen memanggil "tool" milik perusahaan lain (JSON-RPC di `/mcp`) |
| Agent Card | Kartu identitas agen di `/.well-known/agent-card.json` |
| ETA / P10–P90 | Perkiraan tiba / rentang paling cepat–paling lambat |
| B/L | Bill of Lading, surat muatan kapal |
| PIB / AJU | Pemberitahuan Impor Barang / nomor pengajuannya |
| SPPB | Surat persetujuan pengeluaran barang (rilis Bea Cukai) |
| Lartas | Barang larangan/pembatasan yang butuh izin impor |
| Jalur HIJAU/KUNING/MERAH | Langsung rilis / periksa dokumen / periksa fisik |
| MIP | Mixed-Integer Programming, optimasi jadwal dermaga SmartPort |
| VRPTW | Vehicle Routing Problem with Time Windows, penjadwalan truk GlobalCargo |
| Dijkstra | Algoritma jalur terpendek pada graf jalan |
| TF-IDF | Cara mengubah teks menjadi angka berdasarkan kata yang khas |
| Isolation Forest | Model pendeteksi data yang tidak biasa (anomali) |
| Contract Net | Protokol tender: minta penawaran → menawarkan → menerima |
| Nash bargaining | Cara mediasi yang memilih opsi paling adil (memaksimalkan hasil kali keuntungan kedua pihak) |
| Utilitas U_i | Nilai suatu opsi bagi satu perusahaan (pendapatan − biaya − risiko), juta Rp |
| Objektif J | Nilai rapor pelabuhan: gabungan biaya, waktu, risiko, ketepatan; makin kecil makin baik |
| Dwell | Lama kontainer menunggu di pelabuhan |
| TEU | Satuan kontainer 20 kaki |
| HITL | Human-in-the-loop: manusia memutuskan, AI memberi saran |
| Hash-chain | Catatan berantai; tiap entri menyimpan hash entri sebelumnya sehingga perubahan diam-diam terdeteksi |
| Schema mapping | Penerjemah format data tiap perusahaan ke format bersama |

---

*Dibuat dari kode `main` (`c36925e`), ekosistem yang dijalankan pada 2 Des 2026, dan catatan revisi tiap PIC.
Bab 6 meringkas catatan rinci OceanLine milik Amel. Koreksi untuk bab sistem masing-masing silakan lewat PR.*
