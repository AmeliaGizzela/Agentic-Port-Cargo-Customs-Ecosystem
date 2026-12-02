# 📐 Rencana: Catatan Projek untuk Seluruh Agen

> Dokumen ini adalah **rencana**, belum catatannya. Tujuannya menyepakati isi, struktur, sumber data, dan cara kerja
> sebelum catatan lengkap ditulis. Dasar rencana: `catatan_projek.html` (catatan Amel, fokus OceanLine, 2 Des 2026)
> dan kode di `main` (`c36925e`) serta branch `revisi/oceanline` (`056f089`).

---

## 1. Analisis catatan yang sudah ada (`catatan_projek.html`)

### Isinya
19 bagian dalam 3 kelompok:
- **Gambaran umum (1–4):** ringkasan, tim, cara menjalankan, arsitektur.
- **OceanLine (5–11), sangat detail:** peran & 3 agen, database (2 tabel fisik + 5 koleksi dokumen, ERD, contoh dokumen
  JSON), koneksi masuk/keluar (8 jenis pesan A2A + akses REST/MCP pihak lain), 14 endpoint API beserta izinnya, AI
  prediksi ETA (data, fitur, metrik, catatan jujur), negosiasi & mode "Saya yang memutuskan" (diagram status,
  timeout 120 detik), dashboard 5 tab.
- **Ekosistem (12–19):** alur S1 (14 langkah), objektif J, 3 strategi & 9 skenario, **perusahaan lain hanya 1 tabel
  ringkas**, keamanan & governance, pengujian (109 test), perbaikan & sisa, audit sinkronisasi API, kamus istilah.

### Yang sudah bagus (dipertahankan di catatan baru)
- Angka diambil dari **kode, database live, dan hasil evaluasi**, bukan dari ingatan.
- Diagram Mermaid tersimpan sebagai sumber (`docs/diagram/*.mmd`), jadi bisa dirender ulang.
- Ada bagian **"jujur saat presentasi"** (misalnya R² tinggi karena data sintetis).
- Ada **audit sinkronisasi API** (§18): status tiap interface SINKRON / BOCOR / SEMANTIK / RUSAK.
- Bahasanya mudah dipahami, setiap bagian menjawab pertanyaan yang jelas.

### Yang kurang untuk catatan seluruh agen
| # | Kekurangan | Dampak |
|---|---|---|
| 1 | SmartPort, GlobalCargo, ImportExport, Customs, dan Control Center hanya mendapat **satu baris** di §14 | Tidak ada database, API, koneksi, AI, HITL, dan dashboard untuk 5 sistem lain |
| 2 | Diagram ERD dan diagram koneksi hanya ada untuk OceanLine | Sulit memahami alur data perusahaan lain |
| 3 | Beberapa isi bergantung pada branch **`revisi/oceanline`** yang **belum di-merge ke `main`** (2 commit: perbaikan integrasi dan catatan HTML) | Angka seperti **109 test** dan fitur **AI_TIMEOUT 120 detik** belum ada di `main`; di `main` ada **104 test** |
| 4 | Fitur HITL di perusahaan lain tidak dijelaskan: persetujuan ekspres ImportExport (> Rp50 jt), peringatan dini GlobalCargo (≥ 60%), web app petugas Customs (cek silang 3 sumber, counterfactual, belajar dari petugas) | Gambaran "manusia memutuskan" hanya terlihat dari OceanLine dan Customs |
| 5 | Objektif J ditulis tanpa dasar pembagi (300 / 9 / 2) | Dosen sudah menanyakan dasarnya; hasil analisis sensitivitas belum tercatat |
| 6 | Catatan pribadi ("Aku" di tabel tim) | Perlu bahasa netral kalau menjadi catatan tim |

---

## 2. Tujuan catatan baru

Satu catatan tim yang menjelaskan **keenam sistem (5 perusahaan + Control Center) dengan kedalaman yang sama seperti
bagian OceanLine**, supaya siapa pun di tim (dan dosen) bisa menjawab untuk perusahaan mana pun:
*agennya apa saja, datanya disimpan di mana, mengirim dan menerima apa dari siapa, AI-nya apa dan seberapa bagus,
kapan manusia memutuskan, dan apa yang masih kurang.*

---

## 3. Struktur yang diusulkan

### Bagian A · Gambaran umum
1. Ringkasan projek (dari §1, angka diperbarui)
2. Tim & pembagian (nama lengkap + NIM, PIC, branch, role, port)
3. Cara menjalankan (dari §3)
4. Arsitektur ekosistem (dari §4 + tabel heterogenitas)

### Bagian B · Satu bab per sistem (6 bab, template sama)
| Bab | Sistem | PIC |
|---|---|---|
| 5 | 🌐 Global Agentic Control Center | Syakirah |
| 6 | 🚢 OceanLine Shipping | Amel (isi diambil dari catatan yang ada) |
| 7 | ⚓ SmartPort Terminal | Jovi |
| 8 | 🚚 GlobalCargo Logistics | Amar |
| 9 | 📦 ImportExport Corp | Adit |
| 10 | 🛃 Customs Authority | Iko |

**Template setiap bab (8 subbagian):**
| Sub | Isi | Contoh dari OceanLine |
|---|---|---|
| x.1 Peran & agen | Fungsi perusahaan; tabel agen: nama, tugas, keputusan yang dibuat | 3 agen: eta, negotiation, manifest |
| x.2 Database | Tabel fisik, kolom penting, ERD, jumlah baris setelah S1, contoh satu record | `documents` + `auditEvents`, 5 koleksi |
| x.3 Koneksi | Diagram masuk/keluar; tabel pesan A2A (arah, tipe, isi, kegunaan); siapa membaca datanya lewat REST/MCP dan izinnya | 8 pesan A2A, MCP `get_manifest` |
| x.4 API | Tabel endpoint: metode, path, isi, siapa boleh | 14 endpoint |
| x.5 AI & algoritma | Model/algoritma, data latih, fitur, metrik, contoh kasus, **catatan jujur** | Gradient Boosting, MAE 0,246 jam |
| x.6 Manusia dalam keputusan | Kapan manusia memutuskan, batas otonomi AI, apa yang terjadi kalau manusia diam | Mode karyawan, timeout 120 detik |
| x.7 Dashboard | Tabel tab: pertanyaan yang dijawab dan isinya | 5 tab |
| x.8 Perbaikan & sisa | Yang sudah diperbaiki (dengan branch/commit) dan yang masih terbuka | daftar §17 |

### Bagian C · Ekosistem
11. Alur skenario: S1 rinci (14 langkah), lalu S2–S8 masing-masing satu paragraf + perusahaan yang terdampak
12. Objektif J: komponen C/T/R/Q, **dasar pembagi dan hasil uji sensitivitas** (80 kombinasi bobot, 3 aturan pembagi)
13. Keamanan & governance: alur cek akses, tabel resource × konsumen untuk 5 `governance.json`
14. Pengujian & hasil evaluasi: jumlah test per file, 27 run, angka utama
15. Audit sinkronisasi API: tabel semua interface antar-agen (diperluas dari §18)
16. Pekerjaan sisa lintas tim (gabungan x.8 + temuan audit), diurutkan prioritas
17. Kamus istilah (dari §19, ditambah istilah SmartPort/GlobalCargo/ImportExport/Customs)

---

## 4. Isi awal yang sudah diketahui per sistem

Bahan ini sudah tersedia dari kode `main` dan catatan revisi tiap PIC; saat menulis tinggal diverifikasi dan dirinci.

| Sistem | Agen | Tabel database | AI / algoritma | Manusia memutuskan | Tab dashboard |
|---|---|---|---|---|---|
| 🌐 Control Center | coordinator (bus + mediator) | messages, trace, env_events, kpi_snapshots, scenario_runs | Nash bargaining, objektif J | Ecosystem Admin menjalankan skenario | 8: Ringkasan Ekosistem, Jalankan Skenario, Percakapan Agen, Tawar-menawar, Jejak Keputusan AI, Hasil & Evaluasi, Data Bersama, Arsitektur |
| 🚢 OceanLine | eta, negotiation, manifest | documents, auditEvents | Gradient Boosting ETA + kuantil P10/P90 | Mode "Saya yang memutuskan" | 5: Hari Ini, Di Mana Kapalnya?, Kapan Tiba?, Jadwal Sandar, Untuk Teknisi |
| ⚓ SmartPort | berth_planning, yard, operations_monitor | berth, vessel_call, berth_plan, plan_meta, container_batch, yard_block, negotiation, audit_log | MIP (scipy milp/HiGHS), konsesi linear | Rencana yang memindahkan > 3 kapal (aturan governance; **belum ditegakkan di kode**) | 6: Hari Ini, Jadwal Berubah Apa?, Coba Atur Ulang, Tawar-menawar, Kontainer Siap Diambil?, Untuk Teknisi |
| 🚚 GlobalCargo | fleet_planning, route, commercial | Truck, RoadNode, RoadEdge, Contract, TransportJob, PendingAvailability, TripPlan, PlanMeta, ShipmentRisk, Quote, AuditLog | VRPTW + local search, Dijkstra, Gradient Boosting peluang telat | Penawaran subkon > Rp50 jt (Logistics Manager); peringatan dini ≥ 60% | 6: Hari Ini, Jadwal Truk, Rute Jalan, Risiko Telat (AI), Truk/Kontainer/Kontrak, Untuk Teknisi |
| 📦 ImportExport | document, procurement | pesanan_pembelian, pengiriman, dokumen, pemberitahuan_impor, kontrak_angkutan, permintaan_penawaran, persetujuan_ekspres, permintaan_dokumen, log_audit | TF-IDF + Logistic Regression, aturan R1–R7, Contract Net | Ekspres > Rp50 jt, PIB manual, tender ulang (Trade Officer) | 5: Hari Ini, Dokumen Sudah Lengkap?, Cek Dokumen dengan AI, Persetujuan & Truk, Untuk Teknisi |
| 🛃 Customs | risk, verification + meja petugas | declarations, risk_assessments, officer_decisions, document_checks, hs_reference, origin_risk, intel_alerts, document_requests, manifests, audit_trail | Isolation Forest + aturan P1–P9, counterfactual, belajar dari petugas | **Semua** rilis/tahan/tolak (Customs Officer) | 8 tab Streamlit + web app `:8005/ui` |

Jumlah endpoint native di `main`: OceanLine 14 · SmartPort 10 · GlobalCargo 11 · ImportExport 15 · Customs 22.

---

## 5. Sumber data & cara memverifikasi

| Bagian | Sumber | Cara cek |
|---|---|---|
| Agen, handler, pesan A2A | `enterprises/*/agents.py`, `control_center/server.py` | Baca kelas `Agent` dan `on_<task>`; cocokkan dengan log bus setelah S1 |
| Database | `SCHEMA` di tiap `agents.py`/`repo.py`; file `runtime/*.db` | Jalankan S1, hitung baris per tabel, ambil satu contoh record |
| API & izin | `enterprises/*/server.py` + `governance.json` | Daftar `@app.get/post` + resource guard; uji 401/403 untuk satu contoh |
| AI & metrik | `*_model.py`, `models/*metrics.json`, test | Ambil metrik dari file metrics hasil latih, bukan dari dokumen lama |
| Dashboard | `dashboards/app_*.py` | Daftar `st.tabs` + `ui.hint` per tab; screenshot dari `docs/screenshots/` |
| Evaluasi & test | `results/`, `python -m pytest tests` | Jalankan ulang; catat jumlah lulus per file |
| Perbaikan & sisa | Catatan revisi di `CATATAN_PROJEK.md` + catatan Amel §17–18 | Cek status tiap butir di `main` |

Semua angka diambil dengan menjalankan ekosistem dari **`main`** (instance terpisah), lalu dicatat tanggal dan
commit-nya di kaki catatan.

---

## 6. Diagram yang perlu dibuat

Mengikuti pola Amel (`docs/diagram/*.mmd`, dirender dengan Mermaid CLI):

| Diagram | Jumlah | Status |
|---|---|---|
| Arsitektur ekosistem | 1 | ✅ ada (`01_arsitektur.mmd`, branch `revisi/oceanline`) |
| ERD database per sistem | 6 | OceanLine ✅ ada; 5 lainnya baru |
| Koneksi masuk/keluar per sistem | 6 | OceanLine ✅ ada; 5 lainnya baru |
| Diagram status HITL | 4 | OceanLine ✅ ada; Customs, ImportExport, GlobalCargo baru |
| Alur pesan S1 | 1 | ✅ ada |
| Komposisi J, alur cek akses | 2 | ✅ ada |

Total diagram baru: **±14**.

---

## 7. Format & lokasi

- **Sumber utama: Markdown** `docs/CATATAN_EKOSISTEM.md` (mudah diedit tim, terbaca di GitHub, diagram Mermaid tampil
  langsung di GitHub).
- **Opsional: versi HTML** seperti catatan Amel (`docs/catatan_ekosistem.html`), dibuat dari Markdown yang sama
  supaya isinya tidak dobel.
- Catatan Amel (`catatan_projek.html`) tetap disimpan sebagai **catatan rinci OceanLine** dan dirujuk dari bab 6.

---

## 8. Langkah kerja

| # | Langkah | Hasil |
|---|---|---|
| 1 | Sepakati rencana ini (struktur, format, basis branch) | Rencana final |
| 2 | Jalankan ekosistem dari `main` terisolasi, S0 dan S1, ambil data database, log bus, metrik, test | Bahan angka |
| 3 | Tulis Bagian A dan C (gambaran umum & ekosistem) | Draf bab 1–4, 11–17 |
| 4 | Tulis 6 bab sistem dengan template yang sama | Draf bab 5–10 |
| 5 | Buat ±14 diagram baru | `docs/diagram/*.mmd` + SVG |
| 6 | Setiap PIC meninjau bab miliknya (lewat PR) | Koreksi dari pemilik sistem |
| 7 | Rapikan, buat versi HTML (opsional), merge ke `main` | Catatan final |

---

## 9. Keputusan yang perlu disepakati sebelum mulai menulis

1. **Basis branch:** pakai `main` saja, atau tunggu `revisi/oceanline` (perbaikan integrasi + 109 test + AI_TIMEOUT)
   di-merge dulu? Saran: **merge dulu**, supaya catatan tidak langsung usang.
2. **Format:** Markdown saja, atau Markdown + HTML seperti catatan Amel?
3. **Kedalaman bab non-OceanLine:** setara penuh dengan OceanLine (8 subbagian + 3 diagram per sistem), atau versi
   ringkas (tanpa ERD dan contoh record)?
4. **Objektif J:** catat apa adanya (pembagi 300/9/2 + hasil uji sensitivitas), atau tunggu keputusan tim soal
   penggantian pembagi?
