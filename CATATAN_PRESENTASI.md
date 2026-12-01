# 🎤 Catatan Presentasi — Agentic Port, Cargo & Customs Ecosystem

**Kelompok 1 · Case Study 10 — International Port, Shipping and Customs Ecosystem**
Mata kuliah *AI Agentic Technology Systems for Digital Enterprise Ecosystem*

> **Cara pakai catatan ini:** bagian 3 adalah urutan slide + poin bicara, bagian 4 adalah skrip demo langkah demi
> langkah, bagian 5 adalah angka yang perlu dihafal, bagian 6 adalah antisipasi pertanyaan dosen.
> Semua angka di sini diambil dari `docs/LAPORAN.md` dan `results/evaluation_summary.md`.

---

## 0. Inti presentasi (hafalkan ini dulu)

**Satu kalimat pembuka:**
> "Kami membangun prototipe ekosistem multi-agen yang menghubungkan lima organisasi pelabuhan — pelayaran, terminal,
> logistik darat, importir, dan Bea Cukai — yang masing-masing punya server, database, format data, dan aturan sendiri.
> Kami menunjukkan bahwa ketika agen-agen ini bernegosiasi dan mengejar objektif bersama, biaya dan keterlambatan turun
> dibanding cara statis maupun optimasi masing-masing perusahaan, tanpa pernah melanggar aturan bahwa rilis
> kepabeanan harus diputuskan manusia."

**Tiga pesan yang diulang sepanjang presentasi:**
1. **Heterogen sungguhan** — 6 server terpisah, 5 database sendiri, 5 format API berbeda (JSON camelCase, SQL snake_case,
   envelope PascalCase, XML berbahasa Indonesia, JSON ISO), kebijakan governance masing-masing.
2. **Kolaborasi menang** — objektif global J rata-rata **21% lebih baik dari static** (pada skenario gangguan) dan
   **28,1% lebih baik dari local** (pada 9 skenario).
3. **Aman & patuh** — AI Bea Cukai hanya merekomendasikan; **0 rilis tanpa persetujuan manusia di 27 run**; setiap
   keputusan tercatat di audit hash-chain.

---

## 1. Alokasi waktu (±30 menit, sesuaikan dengan jatah)

| # | Bagian | Durasi | Bobot rubrik |
|---|---|---|---|
| 1 | Pembukaan & latar belakang | 1 menit | — |
| 2 | Business problem & 5 perusahaan | 3 menit | 15% |
| 3 | Arsitektur global & lokal, A2A/MCP, heterogenitas | 4 menit | 15% |
| 4 | Model AI & algoritma + negosiasi | 5 menit | 20% |
| 5 | Dataset & schema mapping | 2 menit | 10% |
| 6 | **Demo live** (sekaligus menunjukkan UI/UX tiap perusahaan) | 8–10 menit | 15% (UI/UX) |
| 7 | Hasil evaluasi KPI | 3 menit | 15% |
| 8 | Testing, keterbatasan, penutup | 2 menit | 10% |

**Kalau waktu hanya 15 menit:** lewati detail formula (bagian 4.x cukup sebut nama algoritma + 1 angka), demo hanya
langkah 2–4 dan 8, dan tampilkan tabel J di bagian evaluasi.

**Usulan pembagian pembicara** (sesuaikan dengan jumlah anggota):

| Pembicara | Bagian |
|---|---|
| A | Pembukaan + business problem + 5 perusahaan |
| B | Arsitektur, A2A/MCP, governance, heterogenitas |
| C | Model AI: OceanLine (ETA), SmartPort (MIP), GlobalCargo (VRPTW) |
| D | Model AI: ImportExport (NLP), Customs (Isolation Forest), negosiasi & mediasi, schema mapping |
| E | Demo live + hasil evaluasi + testing + penutup |

---

## 2. Persiapan sebelum presentasi

### H-1 (di laptop yang dipakai presentasi)
Buka PowerShell di folder `agentic_port_ecosystem`, lalu:

```powershell
python -m pip install -r requirements.txt
```

```powershell
python -m data.generate_synthetic
```

```powershell
python -m pytest tests/test_algorithms.py -v
```

- Untuk test lengkap (16 test), jalankan `python run_all.py --no-dash` di satu terminal, lalu `python -m pytest tests -v`
  di terminal lain. **Screenshot hasilnya (18 passed)** untuk ditampilkan di slide testing.
- Jangan menjalankan test integrasi saat demo: test itu menjalankan skenario sendiri dan me-reset state simulasi.

### 30 menit sebelum tampil

```powershell
python run_all.py --open
```

- [ ] Tunggu sampai 12 proses menyala (run pertama melatih model ML ±30 detik). Log ada di folder `logs/`.
- [ ] Susun 6 tab browser berurutan: **8500** Control Center · **8501** OceanLine · **8502** SmartPort ·
      **8503** GlobalCargo · **8504** ImportExport · **8505** Customs.
- [ ] Login Control Center sebagai **Ecosystem Admin**, Customs sebagai **Customs Officer**.
- [ ] Jalankan **S1 Collaborative** sekali sebagai pemanasan supaya saat demo tidak ada jeda loading.
- [ ] Zoom browser 110–125% agar teks terbaca di proyektor.
- [ ] Buka folder `docs/screenshots/` dan `results/` di jendela terpisah sebagai **cadangan** jika demo gagal.
- [ ] Matikan notifikasi laptop.

---

## 3. Alur slide & poin bicara

### Slide 1 — Judul & pembukaan (1 menit)
- Sebut nama kelompok, judul case study, dan kalimat pembuka di bagian 0.
- Tegaskan sejak awal: **semua perusahaan fiktif, data sintetis** (seed 42, bisa direproduksi).

### Slide 2 — Latar belakang & business problem
**Tampilkan:** ilustrasi pelabuhan / daftar masalah.
- Pelabuhan Nusa Raya (fiktif) melibatkan 5 organisasi dengan sistem informasi berbeda dan hanya mau berbagi sebagian data.
- Masalah utama hari itu:
  - Kapal **V001 terlambat ±4 jam** karena cuaca buruk, padahal dermaga **B1** sudah dialokasikan dan **V002** menyusul.
  - Dokumen impor **V002 / SHP-003 belum lengkap** (kurang Persetujuan Impor dan COO AIFTA).
  - Deklarasi **SHP-006 berisiko tinggi** (indikasi *undervaluation*: nilai hanya 29% dari referensi).
  - Kontainer harus segera dikirim ke gudang importir dengan **armada truk terbatas**.
- Gangguan tambahan yang kami uji: crane rusak, banjir menutup tol, truk ditarik, nota intelijen Bea Cukai.
- **Goal:** kurangi *dwelling time*, biaya keterlambatan, dan konflik fasilitas **tanpa mengabaikan regulasi kepabeanan**.

### Slide 3 — Lima perusahaan + Control Center
**Tampilkan:** tabel berikut.

| Perusahaan | Tujuan lokal | AI / algoritma utama |
|---|---|---|
| 🚢 OceanLine Shipping | minim waktu tunggu & telat berangkat | Gradient Boosting prediksi ETA |
| ⚓ SmartPort Terminal | dermaga optimal, minim biaya crane | Mixed-Integer Programming (berth allocation) |
| 🚚 GlobalCargo Logistics | truk efisien, SLA terpenuhi | VRPTW + local search, Dijkstra |
| 📦 ImportExport Corp | barang tiba sebelum batas produksi | NLP dokumen (TF-IDF + Logistic Regression) + rule engine |
| 🛃 Customs Authority | kepatuhan tanpa menghambat arus barang | Isolation Forest + policy rules, *human-in-the-loop* |
| 🌐 Global Control Center | kinerja ekosistem | message bus A2A, mediator Nash bargaining, objektif J |

- **Poin kunci: tujuan lokal saling bertentangan.** SmartPort ingin hindari lembur crane, OceanLine ingin kapal cepat
  sandar, importir ingin barang tepat waktu, Bea Cukai ingin patuh. Inilah alasan butuh koordinasi.
- Setiap perusahaan dimodelkan sebagai **E_i = (U_i, M_i, D_i, A_i, P_i, G_i)**: pengguna, modul, data lokal, agen,
  protokol/API, governance.

### Slide 4 — Arsitektur global
**Tampilkan:** diagram mermaid di `LAPORAN.md §2.1` atau `docs/screenshots/06_cc_arsitektur.png`.
- **6 server FastAPI independen** (port 8000–8005) + **6 dashboard Streamlit** (8500–8505), berjalan sebagai proses terpisah.
- **Setiap perusahaan punya database SQLite sendiri.** Control Center **tidak membaca database perusahaan**; hanya
  memanggil endpoint *shared* yang diizinkan `governance.json` masing-masing.
- **Message bus** di Control Center: pesan diantar **berurutan (FIFO, satu worker)** → urutan sebab-akibat
  deterministik, setiap pesan tercatat (status, latensi, respons).
- Environment simulator menyuntikkan gangguan (cuaca, crane, jalan, truk, intelijen) sebagai `ENV_EVENT`.

### Slide 5 — Arsitektur lokal & siklus agen
**Tampilkan:** diagram SmartPort (`LAPORAN.md §2.2`).
- Setiap agen menjalankan siklus **perceive → reason → decide → act**.
  - *Perceive:* menerima pesan/event. *Reason:* model ML, optimasi, aturan. *Decide:* dicatat ke audit lokal +
    dikirim sebagai *decision trace*. *Act:* kirim pesan A2A atau ubah data lokal.
- Gateway tiap perusahaan: `/a2a/inbox`, `/mcp`, `/.well-known/agent-card.json`, `/governance`, `/audit`.
- **Audit hash-chain:** setiap entri menyimpan hash entri sebelumnya (SHA-256) → perubahan diam-diam bisa terdeteksi.
- Total ada 13 agen perusahaan + 1 koordinator global (mis. `eta_agent`, `berth_planning_agent`, `route_agent`,
  `document_agent`, `risk_agent`).

### Slide 6 — Heterogenitas (≥5 dimensi)
**Tampilkan:** tabel `LAPORAN.md §2.3`.

| Dimensi | OceanLine | SmartPort | GlobalCargo | ImportExport | Customs |
|---|---|---|---|---|---|
| Model data | dokumen JSON | relasional | relasional | relasional | relasional + hash-chain |
| Penamaan | camelCase | snake_case | PascalCase | bahasa Indonesia | snake_case + kode HS |
| Format API | JSON | JSON | envelope `{Status, Data}` | **XML** | JSON ketat |
| Waktu | UTC `Z` | lokal WIB | Unix epoch | `dd/mm/yyyy` | ISO `+07:00` |
| Otorisasi | API key | API key | API key | API key | API key + **RBAC** |

- "Heterogenitas ini sengaja dibuat agar mirip dunia nyata: tiap perusahaan punya sistem warisan sendiri."

### Slide 7 — Komunikasi A2A & akses tools MCP
**Tampilkan:** contoh pesan JSON (`LAPORAN.md §2.4`).
- **Agent Card** di `/.well-known/agent-card.json` (nama, URL inbox, skills, skema keamanan).
- Tipe pesan ala FIPA-ACL: `INFORM, REQUEST, CFP, PROPOSE, COUNTER_PROPOSE, ACCEPT, REJECT, CONFIRM, ALERT,
  ENV_EVENT, MEDIATION_REQUEST`.
- **MCP:** `POST /mcp` JSON-RPC 2.0 (`tools/list`, `tools/call`) dengan otorisasi per tool.
  Contoh: `customs.verification_agent` boleh memanggil `oceanline.get_manifest`; **GlobalCargo yang mencoba memanggil
  tool yang sama ditolak governance**.
- **Jujur sejak awal:** ini kontrak JSON simulasi yang *terinspirasi* A2A/MCP, bukan implementasi penuh spesifikasinya.

### Slide 8 — Ringkasan model AI (20% nilai — bagian terpenting)
- **3 model ML** (regresi ETA, klasifikasi dokumen, anomaly detection), **3 algoritma optimasi** (MIP, VRPTW + local
  search, shortest path), **3 mekanisme negosiasi** (alternating offers, Contract Net, mediasi Nash), plus rule engine.

### Slide 9 — OceanLine: prediksi ETA
- `GradientBoostingRegressor` (800 pohon, depth 4) + regresi kuantil P10/P90 sebagai interval ketidakpastian.
- Fitur: jarak tersisa, kecepatan, angin, gelombang, arus, kongesti, ukuran kapal. Data 6.000 voyage sintetis.
- **MAE 0,246 jam, R² 0,977** — jauh lebih baik dari baseline "ikuti jadwal" (MAE 1,885 j) dan regresi linear (1,381 j).
- Fitur terpenting: gelombang (0,51), angin (0,20).
- Skenario badai → prediksi **+4,10 jam** → ETA V001 08:00 → 12:00.
- Reasoning: perubahan ETA < 0,5 jam **diabaikan** agar tidak terjadi replanning berlebihan.

### Slide 10 — SmartPort: Berth Allocation (MIP)
- Formulasi *time-indexed* (slot 30 menit, horizon 48 jam), diselesaikan **SciPy `milp` (HiGHS) dalam ±0,2 detik**
  (≈960 variabel biner, 339 kendala).
- Kendala: tiap kapal tepat satu slot; tidak ada tumpang tindih di dermaga; kapal hanya di dermaga yang cukup panjang
  & dalam; tidak sebelum ETA; kapal yang sudah sandar dibekukan.
- Durasi sandar dihitung dari profil produktivitas crane (crane rusak → durasi bertambah).
- **Perbedaan strategi:** biaya global (tunggu kapal, telat berangkat, crane, stabilitas) vs biaya lokal (hanya penalti
  kontrak + crane) vs static (FCFS, tanpa re-optimasi).

### Slide 11 — GlobalCargo: routing & VRPTW
- Graf jalan 14 simpul / 16 ruas, **Dijkstra**. Banjir menutup Bekasi–Cikarang → rute pindah ke Kalimalang (84 → 156 menit).
- **Multi-trip VRPTW:** 1 kontainer = 1 job dengan *ready time* (bongkar + rilis Bea Cukai) dan *deadline* gudang.
- Greedy (EDD berbobot prioritas importir) + **local search relocate**; trip yang sudah jalan dibekukan.
- **What-if express:** sebelum menawar truk subkon, agen mensimulasikan dulu dan hanya menawar bila benar-benar mempercepat.

### Slide 12 — ImportExport: Document Intelligence
- Klasifikasi jenis dokumen: TF-IDF (kata 1–2 gram + karakter 3–5 gram) + Logistic Regression, 720 dokumen latih
  termasuk derau OCR → **akurasi uji 97,8%**.
- Ekstraksi field dengan regex (HS code, nilai, kuantitas, berat, nomor B/L, izin, skema FTA).
- **Rule engine R1–R7** (dokumen wajib, kuantitas invoice = packing list, HS konsisten, nilai ±5% PO, dll.).
- Hasil: SHP-003 **INCOMPLETE**, SHP-005 COMPLETE dengan peringatan berat 0,8%.

### Slide 13 — Customs: risk scoring + human-in-the-loop
- **Isolation Forest** (unsupervised) + **policy rules P1–P9** (jalur MERAH/KUNING/HIJAU).
- Evaluasi 3.000 deklarasi historis: **ROC-AUC 0,927**, recall flag 89,7%, precision jalur merah 98,4%.
- **AI hanya merekomendasikan jalur + penjelasan.** Rilis/tahan/tolak hanya lewat endpoint petugas dengan role
  *Customs Officer*; role lain → **HTTP 403**.
- Di antrian petugas tiap deklarasi punya penjelasan (skor anomali, aturan P1–P9 yang terpicu, nilai % harga
  referensi) dan waktu tunggu vs target jalur. Tahan/Tolak wajib alasan; Setujui MERAH wajib catatan + konfirmasi.
  Audit mencatat apakah petugas **mengikuti atau mengoreksi** AI.
- Mode `auto_officer` = proxy manusia tersimulasi untuk evaluasi, dicatat eksplisit `is_simulated_human=1`.

### Slide 14 — Negosiasi & mediasi
**Tampilkan:** `docs/screenshots/03_cc_negosiasi.png` dan `09_cc_negosiasi_mediasi_S8.png`.
1. **Berth negotiation (SmartPort ↔ OceanLine)** — alternating offers dengan konsesi berbasis waktu.
   Aspirasi turun linear tiap ronde: `a_i(k) = U_max − (U_max − U_res)·(k−1)/(K−1)`, K = 3 ronde.
2. **Mediasi Control Center** — bila buntu sampai ronde 3, mediator meminta utilitas **secara privat** lalu memilih opsi
   **Nash bargaining** (maksimalkan hasil kali surplus di atas reservasi masing-masing).
3. **Contract Net Protocol (ImportExport ↔ GlobalCargo)** — CFP trucking → PROPOSE harga → ACCEPT; **CFP express**
   bila pengiriman melewati batas PO, diterima bila denda yang dihindari ≥ 1,2 × surcharge.

**Ceritakan contoh nyata S1:**
> SmartPort menawarkan **opsi A**. OceanLine menilai A buruk baginya (utilitas −37,7) dan membalas **opsi C**
> (+1 mobile crane, utilitas −15,0). SmartPort menolak di ronde 1, tetapi **berkonsesi di ronde 2** karena aspirasinya
> turun. Opsi C disepakati — dan ternyata opsi C juga punya **objektif global terbaik** (209,6 vs 217,0).
> Artinya kesepakatan lokal selaras dengan kepentingan ekosistem.

### Slide 15 — Fungsi objektif global
**J = 0,4·C/300 + 0,3·T/9 + 0,2·R/2 − 0,1·Q** (J lebih kecil = lebih baik)
- **C** biaya total (juta Rp): tunggu & telat kapal, crane, truk, denda produksi importir, kongesti yard.
- **T** waktu: rata-rata tunggu kapal + rata-rata dwelling kontainer (jam).
- **R** risiko: kontainer menunggu rilis, deklarasi menunggu petugas, ditahan, dokumen pending, + 10 × pelanggaran.
- **Q** rasio kontainer tepat waktu.
- Pembagi (300, 9, 2) ≈ nilai kondisi normal → tiap suku bernilai sekitar 1 sehingga sebanding.
- **Otonomi tetap dijaga:** utilitas lokal U_i tiap perusahaan dihitung dan ditampilkan; kesepakatan harus di atas
  reservasi masing-masing.

### Slide 16 — Dataset & schema mapping
- Data sintetis per perusahaan dalam format native-nya (JSON, CSV, teks dokumen). Contoh: 6.000 voyage, 720 dokumen
  latih, 3.000 deklarasi historis, 6 kapal, 3 dermaga, 8 truk.
- Adapter `common/schema_mapping.py` memetakan semuanya ke **model kanonik** (waktu = jam sejak T0, snake_case, juta Rp).
  Contoh: `predictedEtaUtc 2026-11-20T05:00:00Z` → `eta_h = 12.0`; `<status_pabean>RILIS</status_pabean>` → `RELEASED`.
- Transisi: "Sekarang kita lihat semua ini berjalan."

### Slide 17 — DEMO LIVE → lihat bagian 4

### Slide 18 — Hasil evaluasi
**Tampilkan:** tabel berikut + `results/chart_J_global_objective.png`.

| Skenario | static | local | **collaborative** | vs static | vs local |
|---|---|---|---|---|---|
| S0 normal | 0,575 | 0,894 | **0,575** | 0% | 35,6% |
| S1 kapal terlambat | 0,687 | 0,835 | **0,631** | 8,1% | 24,4% |
| S2 dokumen | 0,475 | 0,717 | **0,475** | 0% | 33,8% |
| S3 crane rusak | 0,848 | 1,001 | **0,706** | 16,8% | 29,5% |
| S4 banjir | 0,752 | 0,883 | **0,698** | 7,1% | 20,9% |
| S5 truk berkurang | 0,976 | 0,915 | **0,696** | 28,6% | 23,9% |
| S6 intelijen BC | 1,008 | 0,875 | **0,649** | 35,6% | 25,9% |
| S7 gabungan | 1,486 | 1,601 | **1,041** | 29,9% | 34,9% |
| S8 negosiasi alot | 0,687 | 0,835 | **0,631** | 8,1% | 24,4% |

- 9 skenario × 3 strategi = **27 run simulasi multi-agen sungguhan via HTTP**.
- **Static** = rencana awal dibekukan, gangguan ditangani FCFS. **Local** = tiap perusahaan optimasi untuk dirinya sendiri.
  **Collaborative** = objektif ekosistem + negosiasi + mediasi + berbagi prioritas.

**Interpretasi yang perlu disampaikan:**
- **Collaborative selalu terbaik atau seri** di semua skenario.
- **Local intelligence tidak cukup:** bahkan di kondisi normal (S0), keputusan egois menimbulkan denda importir
  **Rp75,7 jt** — SmartPort menghindari lembur, GlobalCargo tidak memakai prioritas importir.
- **Static rapuh terhadap gangguan hilir:** di S6 (hold Bea Cukai), urutan truk yang beku membuat denda
  **Rp281,5 jt**; collaborative menjadwal ulang → denda **0**.
- **S1 collaborative:** biaya 314,6 jt (vs 346,6 static), tunggu kapal 0,42 j, **0 kapal telat berangkat** (static: 2).
- **S8:** negosiasi buntu 3 ronde → dimediasi Control Center → tetap memilih opsi C. Mediasi menjaga kualitas
  keputusan walaupun agen lokal "keras kepala".
- **Trade-off yang jujur:**
  - S1: dwelling collaborative sedikit lebih tinggi (5,94 vs 5,58 j) karena VRP memprioritaskan batas produksi.
  - S7: rasio tepat waktu local (71,7%) lebih tinggi dari collaborative (67,4%), **tetapi denda tertimbang local
    6× lebih besar** (504,3 vs 85,4 jt) — collaborative mendahulukan kontainer yang paling mahal bila terlambat.
- **Kepatuhan:** `released_without_human_approval = 0` di **seluruh 27 run**.

### Slide 19 — Testing & governance
- `python -m pytest tests -v` → **18 passed** (tampilkan screenshot).
  - Unit test algoritma: MIP layak & tanpa tumpang tindih, Dijkstra reroute, VRPTW layak, model ETA mengalahkan
    baseline, akurasi NLP > 90%, AUC risiko > 0,8, schema mapping 5 format waktu.
  - Integration test: governance menolak akses tak berwenang (403/401), keterlambatan memicu negosiasi & perubahan
    terukur, negosiasi buntu dimediasi, Bea Cukai wajib keputusan manusia.
- Uji manual: 6 dashboard dirender tanpa error, alur HITL dari approval petugas sampai replanning truk.
- **Governance (NIST AI RMF):** *Govern* (governance.json, RBAC), *Map* (batasan AI per perusahaan),
  *Measure* (metrik model & KPI), *Manage* (human-in-the-loop, audit hash-chain, ambang & freeze anti-osilasi).

### Slide 20 — Keterbatasan & pengembangan
- **Data sintetis** → angka KPI menunjukkan perilaku sistem, bukan kinerja pelabuhan nyata.
- **Simulasi berbasis rencana**, bukan eksekusi fisik detik demi detik.
- **A2A/MCP** adalah subset konsep, bukan implementasi spesifikasi penuh.
- **Keamanan demo** memakai API key statis; produksi butuh OAuth2/mTLS.
- **Pengembangan:** LLM untuk penjelasan & ekstraksi dokumen tak terstruktur, reinforcement learning untuk strategi
  konsesi, MIP terintegrasi berth–yard–truck, data AIS nyata, standar DCSA/EPCIS.

### Slide 21 — Penutup
> "Kesimpulannya: pertama, agen dari perusahaan yang sangat berbeda bisa berkoordinasi tanpa membuka database
> masing-masing. Kedua, kolaborasi lewat negosiasi dan objektif global terbukti lebih baik — rata-rata 21% dibanding
> static dan 28% dibanding optimasi lokal. Ketiga, otonomi tetap terjaga dan keputusan kepabeanan tetap di tangan
> manusia. Terima kasih."

---

## 4. Skrip demo live (8–10 menit)

| # | Lakukan | Ucapkan / tunjukkan | Waktu |
|---|---|---|---|
| 1 | Gilir cepat tab 8501–8505. Di ImportExport (8504) buka tab **🗂️ Data Mentah (XML)**. | "Tiap perusahaan punya UI, server, dan format data sendiri. Ini ImportExport — API-nya XML berbahasa Indonesia." Bandingkan dengan GlobalCargo (envelope `{Status, Data}`, epoch). | 1 mnt |
| 2 | Control Center (8500) → tab **🎬 Skenario & Lingkungan** → pilih **S1 – Cuaca buruk**, strategi **Kolaborasi ekosistem**, jeda **0,4 dtk**, **Keputusan Bea Cukai otomatis (mode uji)** ON → **▶️ Reset & jalankan skenario**. Nyalakan **🔄 Perbarui otomatis** di panel kiri. | "Kita suntikkan gangguan: badai membuat V001 telat 4 jam." | 30 dtk |
| 3 | Tab **💬 Komunikasi Agen** | Ikuti diagram sekuens saat pesan mengalir: `eta_update (ALERT) → PROPOSE → COUNTER_PROPOSE → CONFIRM → container_availability → delivery_plan`. "Tidak ada yang menyuruh agen bernegosiasi — mereka bereaksi terhadap ETA baru." | 2 mnt |
| 4 | Tab **🤝 Negosiasi** | Opsi A → counter C (+1 mobile crane) → SmartPort konsesi ronde 2 → C disepakati (lihat contoh di Slide 14). | 1,5 mnt |
| 5 | Tab **🧠 Jejak Keputusan** | Buka satu keputusan SmartPort: yang dilihat agen → pertimbangan (perbandingan biaya opsi) → keputusan. Tunjukkan filter "Hanya yang butuh keputusan manusia ✋". | 1 mnt |
| 6 | SmartPort (8502) → **🗓️ Jadwal Dermaga**, bandingkan versi jadwal v2 vs v3. Lalu GlobalCargo (8503) → **🚚 Jadwal Truk**. | "V002 masuk lebih awal ke B1, V003 tidak perlu menunggu, V001 dapat crane tambahan dan tidak telat berangkat. Truk otomatis dijadwal ulang." | 1,5 mnt |
| 7 | Control Center → **📈 KPI & Evaluasi** | Bandingkan S1 collaborative vs static (biaya 314,6 vs 346,6 jt; telat berangkat 0 vs 2). Bila waktu cukup, jalankan S1 Static secara live. | 1 mnt |
| 8 | **Human-in-the-loop:** tab Skenario → matikan **"Keputusan Bea Cukai otomatis (mode uji)"** → jalankan **S0**. Klik **Dashboard** Customs (atau banner kuning "deklarasi menunggu keputusan petugas") → web app Meja Petugas terbuka; bilah atas menunjukkan skenario dari Control Center. | Beranda: ringkasan AI + kartu yang butuh keputusan. Klik kartu SHP-006 **MERAH** → stepper proses, penjelasan AI (P3 + P4, nilai 29% referensi, anomali 97%), cek silang 3 sumber (ImportExport + OceanLine), "Apa yang mengubah jalur?" dan tenggat kapal. Klik **Tahan** tanpa catatan → sistem minta alasan; isi alasan → **Tahan**. Setujui SHP-002 (HIJAU) → "Keputusan petugas memicu rilis → yard_agent → replanning truk." Bila sempat: **Agen & Pesan A2A** (REQUEST dokumen SHP-005 ke ImportExport), lalu **← Kembali ke Control Center**. | 2 mnt |
| 9 | Kembali ke **📈 KPI & Evaluasi** | Transisi ke slide hasil evaluasi 9 skenario × 3 strategi. | 30 dtk |

**Opsional bila ditanya mediasi:** jalankan **S8** (collaborative) → tab Negosiasi memperlihatkan 3 ronde buntu →
`MEDIATION_REQUEST` ke `control_center.coordinator_agent` → Nash bargaining → opsi C.

**Tips demo:**
- Selama pesan mengalir, **terus bicara** menjelaskan apa yang terjadi; jangan diam menunggu.
- Jika skenario lambat, jelaskan dulu slide negosiasi, lalu kembali ke dashboard.
- Opsional: tab **🏗️ Arsitektur & Agen** memperlihatkan Agent Card (kartu identitas agen) tiap perusahaan.
- Istilah yang asing bagi penonton bisa dijelaskan lewat **📖 Kamus istilah** di panel kiri setiap dashboard,
  atau ikon ⓘ di samping angka.

---

## 5. Angka kunci (cheat sheet)

| Hal | Angka |
|---|---|
| Server / dashboard / database | 6 FastAPI · 6 Streamlit · 5 SQLite + 1 milik Control Center |
| Port | API 8000–8005 · dashboard 8500–8505 |
| Skenario × strategi | 9 × 3 = 27 run |
| Perbaikan J collaborative | **21% vs static** (skenario gangguan S1, S3–S7) · **28,1% vs local** (9 skenario) |
| Pelanggaran kepatuhan | **0** di 27 run |
| ETA (Gradient Boosting) | MAE **0,246 j**, R² **0,977** (baseline 1,885 j) |
| MIP berth | ±0,2 dtk, ≈960 variabel biner, 339 kendala, slot 30 menit, horizon 48 j |
| Rute banjir | 84 → 156 menit (Bekasi–Cikarang → Kalimalang) |
| NLP dokumen | akurasi **97,8%**, 720 dokumen latih |
| Risiko Bea Cukai | ROC-AUC **0,927**, recall 89,7%, precision merah 98,4% |
| Bobot J | α 0,4 · β 0,3 · γ 0,2 · δ 0,1 |
| Contoh S1 | U_OL: A = −37,7 → C = −15,0; objektif global C 209,6 vs A 217,0 |
| Denda importir | S0 local 75,7 jt · S6 static 281,5 jt → collaborative 0 |
| Test otomatis | **18 passed** (12 unit + 6 integrasi) |
| Ukuran kode | ±7.500 baris Python |

---

## 6. Antisipasi pertanyaan dosen

**Q: Apakah ini benar-benar multi-agen, atau satu program yang dibagi-bagi?**
A: Enam proses server terpisah, masing-masing dengan database sendiri, berkomunikasi hanya lewat HTTP (pesan A2A dan
JSON-RPC MCP). Control Center tidak membaca database perusahaan; ia hanya memanggil endpoint *shared* yang diizinkan
governance. Setiap server bisa dibuka di browser terpisah dan punya `/docs` sendiri.

**Q: Kenapa di S0 dan S2 hasil collaborative sama dengan static?**
A: Kedua strategi memulai dari rencana awal yang sama (MIP dengan objektif global). Static baru "dibekukan" setelah
baseline, jadi selama tidak ada gangguan yang mengubah rencana, hasilnya identik. Perbedaannya muncul begitu ada
gangguan (S1, S3–S7).

**Q: Kenapa J di S2 lebih kecil dari S0?**
A: Di S2 dokumen susulan SHP-003 tiba, sehingga komponen risiko R turun (tidak ada lagi dokumen pending). Biaya dan
waktu sama.

**Q: Kenapa local lebih buruk dari static, padahal local melakukan optimasi?**
A: Karena optimasinya egois. SmartPort meminimalkan biaya crane dan penalti kontraknya sendiri sehingga kapal menunggu
lebih lama; GlobalCargo mengirim FCFS tanpa memperhatikan prioritas importir, sehingga denda produksi naik (Rp75,7 jt
di S0). Ini menunjukkan *local optimum ≠ global optimum*. Namun pada S5 dan S6 local lebih baik dari static karena
local masih bisa beradaptasi, sedangkan static beku.

**Q: Bagaimana privasi antar-perusahaan dijaga saat negosiasi?**
A: Utilitas setiap perusahaan bersifat privat. Yang dipertukarkan hanya opsi dan tawaran. Saat mediasi, Control Center
meminta utilitas secara privat dan hanya mengumumkan opsi yang terpilih. `governance.json` membatasi data yang boleh
dibagikan (mis. manifest hanya ke Customs, margin GlobalCargo tidak dibagi).

**Q: Kenapa memakai Nash bargaining untuk mediasi?**
A: Nash bargaining memilih opsi yang memaksimalkan hasil kali surplus kedua pihak di atas titik reservasinya: adil
(tidak ada pihak dikorbankan habis) dan efisien (Pareto-optimal). Jika tidak ada opsi di atas reservasi keduanya,
mediator beralih ke kriteria utilitarian (jumlah utilitas maksimum).

**Q: Kenapa MIP, bukan heuristik/metaheuristik?**
A: Ukuran instansnya kecil (≈960 variabel biner) dan solver HiGHS menyelesaikannya optimal dalam ±0,2 detik, jadi kita
mendapat jaminan optimal tanpa mengorbankan kecepatan. Untuk VRPTW yang lebih kombinatorial kami memakai greedy +
local search.

**Q: Kenapa Isolation Forest (unsupervised)?**
A: Di dunia nyata label pelanggaran kepabeanan jarang dan tidak seimbang. Isolation Forest mendeteksi anomali tanpa
butuh label, lalu digabung dengan policy rules agar keputusan bisa dijelaskan. Kami tetap mengevaluasinya terhadap
histori berlabel sintetis (AUC 0,927).

**Q: R² 0,977 terlalu bagus, apakah overfitting?**
A: Diuji pada 1.200 voyage yang tidak dipakai untuk latih. Angkanya tinggi karena data sintetis dibangkitkan dari fungsi
fisik yang diketahui (gelombang, angin, arus). Ini keterbatasan yang kami akui: pada data AIS nyata kinerjanya pasti
lebih rendah.

**Q: Bagaimana menjamin AI tidak merilis barang sendiri?**
A: Endpoint keputusan petugas hanya menerima role *Customs Officer*; role lain mendapat HTTP 403. KPI
`released_without_human_approval` diukur dan bernilai 0 di semua 27 run. Saat evaluasi otomatis dipakai *proxy*
petugas tersimulasi yang dicatat eksplisit `is_simulated_human=1`, sehingga bisa dibedakan dari keputusan manusia.

**Q: Bagaimana kalau petugas tidak setuju dengan AI?**
A: Petugas bebas memilih jalur final dan keputusan lain. Setiap keputusan dicatat di audit hash-chain bersama
rekomendasi AI saat itu, ditandai *mengikuti AI* atau *override AI*; tab Riwayat Keputusan bisa difilter per jenis.
Tahan/Tolak wajib alasan, dan menyetujui deklarasi MERAH wajib catatan hasil pemeriksaan + konfirmasi tambahan.
Porsi keputusan yang mengikuti AI tampil sebagai KPI kecil di meja petugas (bukan bagian fungsi objektif J).

**Q: Apa itu audit hash-chain?**
A: Setiap entri audit menyimpan hash SHA-256 dari entri sebelumnya. Kalau ada entri lama yang diubah, rantai hash
putus dan bisa diverifikasi — log menjadi *tamper-evident*.

**Q: Bagaimana bobot α, β, γ, δ ditentukan?**
A: Ditentukan secara desain: biaya paling berbobot (0,4), lalu waktu (0,3), risiko (0,2), kualitas (0,1). Tiap suku
dinormalisasi dengan nilai kondisi normal agar skalanya sebanding. Analisis sensitivitas bobot adalah pengembangan
lanjutan yang wajar.

**Q: Kenapa message bus FIFO satu worker? Tidak lambat?**
A: Pilihan sadar untuk simulasi: urutan sebab-akibat menjadi deterministik dan hasil evaluasi bisa direproduksi.
Untuk produksi bisa diganti broker asinkron (mis. Kafka/RabbitMQ) dengan korelasi `conversation_id`.

**Q: Apakah A2A dan MCP diimplementasikan penuh?**
A: Tidak. Kami mengambil konsep intinya — Agent Card, pesan bertipe dengan `conversation_id`/`in_reply_to`, dan tools
JSON-RPC (`tools/list`, `tools/call`) dengan otorisasi — sebagai kontrak simulasi. Ini disebutkan eksplisit di laporan.

**Q: Bagaimana mencegah replanning berlebihan (osilasi)?**
A: Ada ambang: perubahan ETA < 0,5 jam diabaikan, *freeze* 0,5 jam pada rencana dermaga, trip/sandar yang sudah
dimulai dibekukan, dan ada biaya stabilitas rencana di objektif MIP.

**Q: Kenapa tidak memakai LLM?**
A: Kami memprioritaskan keputusan yang deterministik, terukur, dan bisa direproduksi untuk evaluasi. LLM masuk
rencana pengembangan, terutama untuk penjelasan keputusan dan ekstraksi dokumen tidak terstruktur.

**Q: Kenapa di S7 on-time rate collaborative lebih rendah dari local?**
A: Collaborative meminimalkan denda **tertimbang**: kontainer dengan batas produksi paling kritis didahulukan.
Hasilnya rasio tepat waktu sedikit lebih rendah (67,4% vs 71,7%), tetapi denda importir 6× lebih kecil
(85,4 vs 504,3 jt) dan J jauh lebih baik.

---

## 7. Rencana cadangan jika demo gagal

| Masalah | Tindakan |
|---|---|
| Port sudah dipakai / server tidak menyala | Tutup semua jendela Python, jalankan ulang `python run_all.py --open`. Cek folder `logs/`. |
| Skenario macet / status tidak berubah | Klik **Reset & jalankan skenario** lagi; jika tetap macet, lanjut ke screenshot. |
| Dashboard error / lambat | Pakai screenshot di `docs/screenshots/` (urutan nomor sesuai alur demo: 01–09 Control Center, 10–12 OceanLine, 20–22 SmartPort, 30–32 GlobalCargo, 40–43 ImportExport, 50–53 Customs). |
| Tidak ada waktu menjalankan evaluasi | Hasil sudah tersedia di `results/evaluation_summary.md` dan `results/chart_*.png`. |

Kalimat penyelamat: *"Karena keterbatasan waktu, saya tunjukkan hasil run yang sudah kami rekam sebelumnya —
alurnya identik karena simulasi kami deterministik."*
