# 🌐 Redesain UI/UX Control Center: dari "panel data" jadi "ruang kendali yang bercerita"

> Usulan desain untuk `dashboards/app_control_center.py` (port 8500).
> Target: dosen, penguji, atau teman yang **belum pernah melihat projek ini** bisa menjawab dalam 1 menit:
> *"dashboard ini untuk apa, apa yang harus saya klik dulu, apa yang terjadi, dan apakah hasilnya bagus?"*
> **API Control Center tidak perlu diubah.** Semua data sudah tersedia dari endpoint yang ada (lihat bagian 9).
> Prototipe interaktif alur baru: lihat bagian 10.

---

## 1. Sebenarnya Control Center itu untuk apa?

Bayangkan **menara kontrol bandara**, tapi untuk pelabuhan. Ada 5 perusahaan (pelayaran, terminal, truk,
importir, Bea Cukai) yang masing-masing punya agen AI sendiri. Mereka bekerja sendiri-sendiri, tapi harus saling
berkoordinasi saat ada masalah (kapal telat, crane rusak, jalan banjir, dokumen kurang).

**Control Center tidak memerintah perusahaan-perusahaan itu.** Ia adalah tempat untuk:

| # | Kegunaan | Pertanyaan yang dijawab | Siapa yang butuh |
|---|---|---|---|
| 1 | **Memicu kejadian** (skenario gangguan) | "Bagaimana kalau kapal V001 telat 4 jam karena badai?" | Presenter / Ecosystem Admin |
| 2 | **Menonton reaksi agen** | "Siapa memberi tahu siapa? Siapa menawar apa? Kenapa memutuskan begitu?" | Dosen, penonton demo |
| 3 | **Menengahi kalau buntu** (mediator) | "Kalau terminal dan pelayaran tidak sepakat, siapa yang memutuskan?" | Sistem (otomatis), ditampilkan ke penonton |
| 4 | **Menilai hasil** | "Apakah kerja sama antar-agen lebih baik daripada tanpa kerja sama?" | Dosen, penguji, laporan |
| 5 | **Membuktikan arsitektur** | "Benarkah 5 sistem itu terpisah, beda format data, dan saling dibatasi aksesnya?" | Penguji teknis |

Kalimat satu baris yang harus muncul di layar pertama:

> **"Di sini kamu memicu gangguan di pelabuhan, lalu menonton 5 perusahaan dan agen AI-nya menyelesaikannya bersama,
> dan melihat apakah hasilnya lebih baik daripada kalau mereka bekerja sendiri-sendiri."**

Kegunaan 1, 2, dan 4 adalah **alur utama** (dipakai saat demo). Kegunaan 3 tampil di dalam alur 2. Kegunaan 5 adalah
**detail teknis** dan boleh disembunyikan dari pengguna awam.

---

## 2. Masalah UI/UX yang sekarang

Hasil membaca `app_control_center.py` (420 baris, 8 tab) dan mencobanya langsung saat menjalankan S1/S8:

| # | Masalah | Contoh di dashboard sekarang | Akibatnya |
|---|---|---|---|
| 1 | **Tidak ada titik mulai.** Tab pertama langsung 11 kotak angka. | Tab 🌐 Ekosistem: J, C, T, R, Q, tunggu kapal, dwelling, negosiasi, menunggu petugas, kontrak express, pelanggaran | Pengguna tidak tahu harus klik apa dulu |
| 2 | **Aksi utama tersembunyi.** Tombol menjalankan skenario ada di tab ke-2. | "▶️ Reset & jalankan skenario" di tab 🎬 | Orang membuka tab 1, melihat angka nol, bingung |
| 3 | **Angka tampil sebelum ada data.** | Sebelum skenario: "J 0.85 · C 0 jt · Q 0%" | Terlihat seperti sistem rusak / hasil buruk |
| 4 | **Istilah teknis tanpa penjelasan** | `J`, `C/T/R/Q`, `dwelling`, `auto_officer`, `adaptive`, `A2A`, `CFP`, `U_SP`, `Nash bargaining`, `perceive → reason`, `E_i = (U_i, M_i, …)` | Angka tidak bermakna bagi orang awam |
| 5 | **Pilihan strategi tidak dijelaskan dengan bahasa awam** | Radio "Static / Local intelligence / Collaborative (ekosistem)" | Penonton tidak paham apa yang dibandingkan |
| 6 | **Kontrol utama dan kontrol lanjutan bercampur** | Satu halaman berisi skenario + strategi + toggle proxy petugas + slider jeda + reset + start_of_day + injeksi event manual | Terlalu banyak keputusan sekaligus |
| 7 | **Cerita terpecah ke 3 tab.** Untuk paham satu kejadian harus bolak-balik. | 💬 Komunikasi (diagram + tabel + heatmap + JSON), 🤝 Negosiasi (tabel ID percakapan), 🧠 Decision Trace (sampai 60 expander) | Alur sebab-akibat ("badai → telat → tawar-menawar → jadwal baru") tidak terlihat |
| 8 | **Data mentah dijadikan tampilan utama** | `CONV-BERTH-5435405-008`, payload JSON, kolom `first_id`, `n`, `types` | Visual padat tapi tidak informatif |
| 9 | **Status run hanya terlihat di satu tab** dan auto-refresh harus dinyalakan manual di sidebar | Info "RUNNING · langkah…" hanya di tab 🎬; toggle 🔄 di sidebar | Saat demo, layar tidak bergerak kecuali tahu triknya |
| 10 | **Hasil disajikan sebagai nama kolom kode** | `J_global_objective`, `C_total_cost_jt`, tabel snapshot ±40 kolom | Kesimpulan ("kerja sama lebih baik 21–28%") tidak tertulis |
| 11 | **Konten untuk penguji bercampur dengan konten demo** | Tab 🗂️ Data Kanonik dan 🏗️ Arsitektur sejajar dengan tab demo | Menambah beban kognitif |
| 12 | **Tidak ada glosarium / bantuan kontekstual** | — | Setiap istilah harus dijelaskan presenter secara lisan |

---

## 3. Prinsip desain yang dipakai

| Prinsip | Sumber | Penerapan di Control Center |
|---|---|---|
| **Satu tujuan per layar** | Pola *task-oriented design* | Tiap tab menjawab satu pertanyaan (bagian 4) |
| **Alur bertahap (wizard / stepper)** | Pola *guided flow* Material Design | Pilih → Jalankan → Ikuti → Nilai |
| **Overview first, details on demand** | Shneiderman (1996) | Ringkasan kalimat dulu; tabel & JSON di expander / tab teknis |
| **Progressive disclosure** | Nielsen Norman Group | Pengaturan lanjutan (proxy petugas, jeda pesan, injeksi manual) disembunyikan |
| **Bahasa pengguna, bukan bahasa sistem** | Heuristik #2 Nielsen | "Biaya total ekosistem" bukan `C_total_cost_jt`; "Kerja sama" bukan "Collaborative" |
| **Visibility of system status** | Heuristik #1 Nielsen | Bilah status skenario selalu tampil di atas, refresh otomatis saat berjalan |
| **Empty state yang mengarahkan** | Material Design | "Belum ada skenario. Mulai dari langkah 1 →" bukan angka 0 |
| **Narasi sebab-akibat (storytelling with data)** | Cole Nussbaumer Knaflic | Linimasa kejadian ditulis sebagai kalimat; angka mendukung cerita |
| **Warna + ikon + teks** | WCAG 1.4.1 | Hijau/kuning/merah selalu disertai ikon & label |
| **Konsisten dengan dashboard lain** | `docs/REDESAIN_OCEANLINE.md` | Pola "ℹ️ Halaman ini untuk apa?", tab teknis terpisah, bahasa awam |

---

## 4. Struktur baru: 8 tab → 5 tab yang berurutan

| # | Tab baru | Pertanyaan yang dijawab | Diambil dari tab lama |
|---|---|---|---|
| 1 | 🏠 **Mulai di Sini** | "Ini apa, dan kondisi ekosistem sekarang bagaimana?" | 🌐 Ekosistem (diringkas) |
| 2 | 🎬 **Jalankan Skenario** | "Gangguan apa yang mau saya uji, dan dengan cara kerja yang mana?" | 🎬 Skenario & Lingkungan |
| 3 | 📖 **Apa yang Terjadi?** | "Siapa melakukan apa, kenapa, dan bagaimana mereka sepakat?" | 💬 Komunikasi + 🤝 Negosiasi + 🧠 Decision Trace (digabung jadi satu cerita) |
| 4 | 📊 **Hasilnya Bagus?** | "Apakah kerja sama lebih baik? Seberapa?" | 📈 KPI & Evaluasi |
| 5 | 🔧 **Untuk Penguji** | "Bagaimana sistem bekerja di belakang?" | 🗂️ Data Kanonik + 🏗️ Arsitektur + data mentah dari tab 💬/🧠 |

Penomoran tab (1 → 4) sengaja dibuat terlihat, supaya pengguna tahu urutannya. Tab 5 diberi label jelas
"boleh dilewati".

### Elemen global (tampil di semua tab)

1. **Bilah status skenario** di bawah header, selalu terlihat:
   - Kosong: `⚪ Belum ada skenario dijalankan · Mulai dari tab 🎬 Jalankan Skenario`
   - Berjalan: `🔵 S1 Cuaca buruk · Kerja sama · Langkah 3/4: gangguan 01:00 · ▓▓▓▓▓░░ 62%` + refresh otomatis
   - Selesai: `🟢 S1 selesai · 58 pesan · 1 negosiasi · Lihat cerita → | Lihat hasil →`
   - Gagal: `🔴 Skenario gagal: server SmartPort mati · Cara memperbaiki →`
2. **Refresh otomatis menyala sendiri** saat status RUNNING, dan mati saat DONE. Toggle manual dipindah ke pengaturan lanjutan.
3. **Glosarium** di sidebar (`st.popover("📘 Istilah")`) berisi istilah di bagian 7.
4. **Kotak "ℹ️ Halaman ini untuk apa?"** di atas setiap tab (pola yang sama dengan OceanLine).

---

## 5. Rancangan per tab

### Tab 1 · 🏠 Mulai di Sini

Tujuan: dalam 10 detik pengguna paham kegunaan dashboard dan tahu langkah berikutnya.

```
┌──────────────────────────────────────────────────────────────────────┐
│ ℹ️ Di sini kamu memicu gangguan di pelabuhan, lalu menonton 5        │
│    perusahaan & agen AI-nya menyelesaikannya bersama.                │
├──────────────────────────────────────────────────────────────────────┤
│  Peta ekosistem (diagram sederhana, bukan tabel):                    │
│                                                                      │
│   🚢 OceanLine ──ETA──▶ ⚓ SmartPort ──kontainer siap──▶ 🚚 GlobalCargo │
│        ▲                     ▲                              │        │
│        │                     │ izin keluar                  ▼        │
│   🛃 Bea Cukai ◀──deklarasi── 📦 ImportExport ◀──pengiriman───┘        │
│                     (semua pesan lewat 🌐 Control Center)            │
│   Tiap kotak: 🟢 aktif / 🔴 mati + "3 agen"                           │
├──────────────────────────────────────────────────────────────────────┤
│  Cara pakai (3 langkah):                                             │
│  ① Pilih gangguan  →  ② Tonton ceritanya  →  ③ Lihat hasilnya        │
│                     [ ▶ Mulai: pilih skenario ]                      │
├──────────────────────────────────────────────────────────────────────┤
│  Hasil terakhir (hanya tampil bila sudah ada run):                   │
│  "S1 Cuaca buruk, cara Kerja sama: biaya 315 jt, semua kontainer     │
│   tepat waktu, 0 rilis tanpa petugas."   [Lihat cerita] [Lihat hasil]│
└──────────────────────────────────────────────────────────────────────┘
```

Yang **dihapus dari layar pertama**: 11 kotak metrik, pill `auto_officer`/`adaptive`, grafik utilitas U_i, Gantt dermaga.
Semuanya pindah ke tab 📊 Hasil (bagian yang relevan) atau tab 🔧.

### Tab 2 · 🎬 Jalankan Skenario

Tujuan: memilih gangguan dan cara kerja dengan paling sedikit keputusan.

**Langkah A: Pilih gangguan** (kartu, bukan dropdown). Tiap kartu berisi ikon, judul awam, satu kalimat cerita,
dan perusahaan yang terdampak:

| Kartu | Judul awam | Cerita singkat | Terdampak |
|---|---|---|---|
| S0 | ☀️ Hari normal | Tidak ada gangguan, sebagai pembanding | semua |
| S1 | ⛈️ Kapal telat karena badai | Kapal V001 tiba ±4 jam lebih lambat, padahal dermaganya sudah dipesan | 🚢 ⚓ 🚚 |
| S2 | 📄 Dokumen susulan tiba | Dokumen impor SHP-003 yang kurang akhirnya lengkap | 📦 🛃 ⚓ |
| S3 | 🏗️ Crane rusak | 2 dari 3 crane di dermaga B1 rusak, bongkar muat melambat | ⚓ 🚢 |
| S4 | 🌊 Jalan tol banjir | Tol Bekasi–Cikarang tertutup, truk harus memutar | 🚚 📦 |
| S5 | 🚚 Truk berkurang | 4 truk ditarik untuk inspeksi rem | 🚚 📦 |
| S6 | 🔎 Peringatan Bea Cukai | Ada indikasi pelanggaran untuk barang tertentu dari China | 🛃 ⚓ 🚚 |
| S7 | 🌪️ Hari kacau | Badai + dokumen + crane + banjir sekaligus | semua |
| S8 | 🤝 Negosiasi alot | Seperti S1, tapi kedua pihak keras kepala, jadi Control Center menengahi | 🚢 ⚓ 🌐 |

**Langkah B: Pilih cara kerja** (3 kartu dengan analogi):

| Nama teknis | Label baru | Analogi satu kalimat |
|---|---|---|
| static | 🧊 **Tanpa reaksi** | "Rencana pagi dipakai terus walau ada masalah." |
| local | 🏝️ **Sendiri-sendiri** | "Tiap perusahaan memperbaiki rencananya sendiri tanpa berunding." |
| collaborative | 🤝 **Kerja sama** *(disarankan)* | "Perusahaan saling memberi kabar, menawar, dan mencari solusi terbaik bersama." |

**Langkah C: tombol besar** `▶ Jalankan "Kapal telat karena badai" dengan cara Kerja sama`.
Label tombol menyebut pilihan, sehingga pengguna yakin apa yang akan terjadi.

**Pengaturan lanjutan** (expander tertutup, untuk presenter):
- "Petugas Bea Cukai disimulasikan" (dulu "Proxy petugas Bea Cukai tersimulasi") + penjelasan kapan dimatikan
- "Kecepatan tayang" (dulu "Jeda antar pesan"): *Cepat / Normal (untuk demo) / Lambat*
- Reset ekosistem, mulai hari manual, injeksi event manual

**Saat berjalan**: muncul stepper `① Reset → ② Hari normal → ③ Gangguan → ④ Selesai` dengan langkah aktif disorot,
dan tombol `📖 Tonton ceritanya sekarang →`.

### Tab 3 · 📖 Apa yang Terjadi?

Tujuan: menampilkan **satu cerita sebab-akibat**, bukan tiga tab data.

**Bagian atas: linimasa naratif** (dibangun dari `/trace` + `/a2a/messages`, dikelompokkan per waktu simulasi):

```
01:00  ⛈️ Lingkungan   Badai di rute kapal V001 (angin 35 knot, gelombang 3,6 m)
01:00  🚢 OceanLine    AI memprediksi V001 tiba ±4 jam lebih lambat  → memberi tahu SmartPort
01:00  ⚓ SmartPort    Menghitung ulang jadwal dermaga, menemukan 3 opsi (A, B, C)
01:00  ⚓ → 🚢          Menawarkan opsi A                                  [ronde 1]
01:00  🚢 → ⚓          Menolak A, meminta opsi C (+1 crane tambahan)       [ronde 1]
01:00  ⚓ SmartPort    Menerima C pada ronde 2 (masih di atas batas rugi)  ✅ SEPAKAT
01:00  🚚 GlobalCargo  Menjadwal ulang truk sesuai jam kontainer siap
```

- Setiap baris = **satu kalimat bahasa awam** + ikon perusahaan berwarna.
- Tombol kecil `kenapa?` membuka penalaran agen (isi Decision Trace) dalam bahasa yang sudah dirapikan.
- Tombol `pesan asli` membuka JSON (untuk penguji).
- Filter sederhana: *Semua · Hanya yang penting (keputusan & kesepakatan) · Butuh manusia ✋*.

**Bagian tengah: kartu negosiasi** (bila ada), gaya percakapan:

```
⚓ SmartPort: "Saya tawarkan opsi A: V001 sandar di B1 jam 13:30."
🚢 OceanLine: "Terlalu lama menunggu. Bagaimana opsi C: sandar 12:30 dengan crane tambahan?"
⚓ SmartPort: "Biayanya Rp18 jt, tapi masih masuk batas. Setuju."  ✅ Disepakati di ronde 2
```

Tabel opsi (U_SP, objektif global, rata tunggu) disembunyikan di expander "Lihat perhitungan opsi". Kolom diberi
nama awam: "Untung-rugi terminal", "Skor ekosistem", "Rata-rata kapal menunggu".
Bila dimediasi (S8): kartu tambahan `🌐 Control Center: "Kalian buntu 3 ronde. Saya pilih opsi C karena paling
adil bagi kedua pihak (Nash bargaining)."`

**Bagian bawah: diagram alur pesan yang disederhanakan**: 6 jalur, panah hanya untuk pesan penting; tabel/heatmap
lama pindah ke tab 🔧.

### Tab 4 · 📊 Hasilnya Bagus?

Tujuan: menjawab "lebih baik atau tidak" dengan **kalimat kesimpulan dulu**, angka kemudian.

1. **Kalimat kesimpulan** (dihitung otomatis dari `/evaluation` atau run terakhir), misalnya:
   > "Pada skenario gangguan, cara **Kerja sama** rata-rata **21% lebih baik** daripada *Tanpa reaksi* dan
   > **28% lebih baik** daripada *Sendiri-sendiri*." (angka mengikuti `results/evaluation_summary.md`)
2. **4 kartu KPI berbahasa awam** (sebelum gangguan → sesudah gangguan, dengan panah dan warna):

   | Kartu | Dari metrik | Arti untuk orang awam |
   |---|---|---|
   | 💰 Biaya total | `C_total_cost_jt` | "Total kerugian semua perusahaan (juta Rp)" |
   | ⏱️ Kapal menunggu | `avg_vessel_wait_h` | "Rata-rata kapal antre sebelum sandar" |
   | 📦 Kontainer tepat waktu | `Q_on_time_rate` | "Berapa persen kontainer sampai sesuai janji" |
   | 🛡️ Kepatuhan | `compliance_violations` + `awaiting_officer` | "Rilis tanpa izin petugas: 0 ✅" |

3. **Skor ekosistem J** ditampilkan sebagai satu angka besar dengan keterangan "makin kecil makin baik" dan tooltip
   rumus. Huruf C/T/R/Q tidak ditampilkan sebagai kotak terpisah.
4. **Grafik perbandingan 3 cara kerja** per skenario (label sumbu pakai judul awam, warna konsisten:
   abu = Tanpa reaksi, oranye = Sendiri-sendiri, hijau = Kerja sama).
5. **"Siapa untung, siapa rugi"**: utilitas U_i per perusahaan sebagai bar horizontal berlabel kalimat.
6. Tabel snapshot lengkap & tabel evaluasi 27 run → expander "Data lengkap".

### Tab 5 · 🔧 Untuk Penguji (boleh dilewati)

Pakai `st.segmented_control` dengan 5 bagian, mengikuti pola tab teknis di OceanLine:
*Pesan A2A mentah · Jejak keputusan mentah · Data kanonik & schema mapping · Arsitektur & model E_i · Registry & Agent Card*.
Isinya **dipindah tanpa dihapus** dari tab lama, sehingga bukti teknis untuk penilaian tetap lengkap.

---

## 6. Alur pengguna

### 6.1 Alur demo (presenter)

```mermaid
flowchart LR
    A[🏠 Mulai di Sini<br/>paham tujuan] --> B[🎬 pilih kartu S1<br/>+ Kerja sama]
    B --> C[▶ Jalankan]
    C --> D[Bilah status: berjalan<br/>refresh otomatis]
    D --> E[📖 Apa yang Terjadi?<br/>linimasa + kartu negosiasi]
    E --> F[📊 Hasilnya Bagus?<br/>kalimat kesimpulan + 4 KPI]
    F --> G{Bandingkan?}
    G -- ya --> B2[🎬 ulangi S1<br/>dengan Tanpa reaksi] --> F
    G -- HITL --> H[⚙️ Lanjutan: matikan<br/>petugas simulasi → S0] --> I[Dashboard Customs :8505<br/>petugas memutuskan]
```

### 6.2 Alur penguji

`🏠 → 🔧 Untuk Penguji → (Arsitektur → Schema mapping → Pesan mentah)` tanpa harus menjalankan skenario.

---

## 7. Kamus bahasa: istilah teknis → label di layar

| Istilah sekarang | Label baru di layar | Penjelasan (untuk glosarium / tooltip) |
|---|---|---|
| Objektif global J | **Skor ekosistem** | Satu angka gabungan biaya, waktu, risiko, dan ketepatan; makin kecil makin baik |
| C · biaya ekosistem | **Biaya total** | Kerugian semua perusahaan dalam juta Rupiah |
| T · tunggu kapal + dwelling | **Waktu tunggu** | Kapal antre + kontainer menumpuk di pelabuhan (jam) |
| R · risiko | **Risiko** | Kontainer ditahan, dokumen belum lengkap, menunggu petugas |
| Q · tepat waktu | **Tepat waktu** | Persen kontainer tiba sebelum batas waktu |
| Dwelling | **Kontainer menumpuk** | Lama kontainer menunggu diangkut dari pelabuhan |
| static / local / collaborative | **Tanpa reaksi / Sendiri-sendiri / Kerja sama** | Tiga cara kerja yang dibandingkan |
| auto_officer / Proxy petugas tersimulasi | **Petugas Bea Cukai disimulasikan** | Bila mati, petugas sungguhan harus menekan Setujui/Tahan di dashboard Customs |
| A2A / message bus | **Pesan antar-agen** | Semua pesan lewat Control Center agar tercatat |
| CFP / PROPOSE / COUNTER_PROPOSE | **Minta penawaran / Menawarkan / Menawar balik** | Tahap negosiasi |
| Decision Trace / perceive → reason → decide → act | **Alasan keputusan** | Apa yang dilihat agen, bagaimana ia menimbang, apa yang diputuskan |
| U_i / U_SP | **Untung-rugi perusahaan** | Pendapatan dikurangi biaya dan penalti perusahaan itu |
| Nash bargaining | **Pilihan paling adil** | Opsi yang memberi keuntungan seimbang bagi kedua pihak |

---

## 8. Rencana implementasi (bertahap, tiap tahap bisa di-demo)

| Tahap | Isi | File | Perkiraan |
|---|---|---|---|
| **1. Fondasi** | Kamus label (`LABELS`, `GLOSSARY`) di satu tempat; bilah status global; refresh otomatis saat RUNNING; empty state | `app_control_center.py` | ½ hari |
| **2. Struktur tab** | 8 → 5 tab; pindahkan isi lama ke tab 🔧 tanpa menghapus | `app_control_center.py` | ½ hari |
| **3. Mulai di Sini + Jalankan Skenario** | Diagram ekosistem, kartu skenario & cara kerja, tombol berlabel, stepper progres, pengaturan lanjutan di expander | `app_control_center.py` | 1 hari |
| **4. Apa yang Terjadi?** | Fungsi `build_story(trace, messages)` → linimasa kalimat; kartu negosiasi gaya chat; filter "penting saja" | `app_control_center.py` | 1 hari |
| **5. Hasilnya Bagus?** | Kalimat kesimpulan otomatis, 4 kartu KPI, grafik 3 cara kerja berlabel awam | `app_control_center.py` | ½ hari |
| **6. Uji & dokumen** | Uji keterbacaan (bagian 11), screenshot baru `docs/screenshots/0*_cc_*`, update CATATAN_PRESENTASI | dokumen | ½ hari |

Catatan teknis:
- **Tidak ada perubahan API.** Semua data berasal dari endpoint yang sudah dipakai (`/scenario/*`, `/sim/*`, `/a2a/messages`,
  `/trace`, `/kpi`, `/kpi/history`, `/evaluation`, `/registry`, `/ecosystem/state`, `/schema-mapping`, SmartPort `/api/negotiations`).
- Deskripsi awam & ikon per skenario disimpan sebagai kamus di dashboard (bukan di `control_center/scenarios.py`), agar API tidak berubah.
- Tetap **satu role (Ecosystem Admin)** dan login tetap ada, sesuai CATATAN_PROJEK.
- Komponen Streamlit yang dipakai: `st.tabs`, `st.container(border=True)` (kartu), `st.segmented_control`, `st.popover`
  (glosarium), `st.progress` (stepper), `st.fragment(run_every=…)` (refresh otomatis), `st.expander`.

---

## 9. Pemetaan data: dari mana setiap elemen baru diambil

| Elemen baru | Endpoint | Field |
|---|---|---|
| Bilah status & stepper | `GET /scenario/status` | `run.status`, `run.step`, `run.scenario`, `run.strategy`, `pending` |
| Peta ekosistem (lampu hijau/merah) | `GET /registry` | `health`, `status.agents` |
| Kartu skenario | `GET /scenarios` | `scenarios[*].title/description/events` |
| Linimasa cerita | `GET /trace`, `GET /a2a/messages` | `sim_time_h`, `agent`, `action`, `decision`, `reasoning`; `sender`, `receiver`, `message_type`, `task` |
| Kartu negosiasi | SmartPort `GET /api/negotiations` | `log`, `options`, `agreed_option`, `status` |
| Kalimat kesimpulan & grafik | `GET /evaluation` | `J_global_objective` per `scenario` × `strategy` |
| 4 kartu KPI (sebelum → sesudah) | `GET /scenario/status` | `run.baseline`, `run.after` |
| Untung-rugi perusahaan | `GET /kpi` | `local_utilities` |

---

## 10. Prototipe interaktif

Prototipe klik-able alur baru (5 tab, kartu skenario, simulasi bilah status, linimasa cerita, kartu negosiasi, dan
kalimat kesimpulan) dibuat sebagai halaman web terpisah, supaya tim bisa mencoba alurnya sebelum kode diubah.

**Prototipe online:** https://claude.ai/artifact/UsdkYBXeXadQZHo5r1douf (privat; pemilik perlu membagikannya lewat menu Share agar tim bisa membuka)
**Versi lokal (tanpa akun):** buka `docs/prototipe/control_center_redesain.html` langsung di browser.

Cara mencoba: tab 1 → **Mulai: pilih skenario** → pilih kartu S1 atau S8 → **Jalankan** → ikuti bilah status → tab 3 (cerita &
percakapan negosiasi) → tab 4 (kesimpulan, KPI, grafik). Tombol **✏️ Catatan desain** di kanan atas menampilkan alasan
setiap keputusan desain beserta rujukan ke bagian README ini. Tombol **📘 Istilah** membuka glosarium.

Angka di prototipe diambil dari `results/evaluation_summary.md` dan run S1/S8 di dashboard yang sekarang, jadi
bentuknya realistis.

---

## 11. Cara mengukur berhasil atau tidak

Uji ke 3 orang yang belum pernah melihat projek (teman di luar kelompok), tanpa dibantu:

| Uji | Tugas | Target |
|---|---|---|
| **Uji 5 detik** | Lihat tab pertama 5 detik, lalu jawab: "dashboard ini untuk apa?" | 3/3 menjawab mirip kalimat di bagian 1 |
| **Tugas 1** | "Jalankan skenario kapal telat dengan cara kerja sama." | Berhasil < 30 detik, tanpa salah tab |
| **Tugas 2** | "Ceritakan apa yang terjadi setelah badai." | Bisa menyebut: telat → menawar → sepakat → truk dijadwal ulang |
| **Tugas 3** | "Apakah kerja sama lebih baik? Berapa persen?" | Menjawab benar dari kalimat kesimpulan < 20 detik |
| **Istilah** | Hitung berapa kali bertanya "ini artinya apa?" | ≤ 1 kali per orang |

Bandingkan dengan dashboard lama menggunakan tugas yang sama untuk bahan slide "sebelum vs sesudah".

---

## 12. Yang sengaja tidak diubah

- Logika server, API, governance, dan alur human-in-the-loop Bea Cukai.
- Login dengan satu role (*Ecosystem Admin*).
- Semua bukti teknis tetap ada (dipindah ke tab 🔧, bukan dihapus), karena dibutuhkan untuk penilaian arsitektur.
