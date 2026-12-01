# 🚢 Redesain UI OceanLine: mudah dimengerti orang awam

> Usulan desain dan alur untuk `dashboards/app_oceanline.py` (port 8501).
> Target: dosen, teman sekelas, atau orang yang **belum pernah lihat projek ini** bisa paham dalam 1 menit
> *"ini dashboard apa, kapalnya di mana, telat atau tidak, dan kenapa."*
> **API tidak perlu diubah.** Semua data yang dibutuhkan sudah ada di endpoint OceanLine yang sekarang (lihat bagian 7).

---

## 1. Masalah UI yang sekarang

Hasil membaca `app_oceanline.py`:

| # | Masalah | Contoh di kode sekarang | Akibat buat orang awam |
|---|---|---|---|
| 1 | **Terlalu banyak tab (8)**, campur antara tab untuk operator dan tab teknis | Ringkasan, Pelacakan, Prediksi ETA (ML), Negosiasi, Manifest, Agen & Pesan, Data Explorer, Audit & Governance | Bingung mulai dari mana |
| 2 | **Istilah teknis tanpa penjelasan** | `Utilitas U_OL`, `MAE`, `R²`, `P10/P90`, `aspirasi`, `A2A`, `governance`, `TEU`, `kn`, `nm` | Angka tidak berarti apa-apa |
| 3 | **Halaman pertama langsung 6 angka + tabel 11 kolom** | `st.columns(6)` + `fleet_rows()` | Informasi penting ("kapal mana yang telat?") tenggelam |
| 4 | **Tab Prediksi dibuka dengan metrik akurasi model**, bukan hasil prediksinya | MAE, R², baseline di baris paling atas | Yang dilihat duluan justru yang paling teknis |
| 5 | **Negosiasi ditampilkan sebagai tabel angka utilitas** | kolom `U_OL opsi A (jt)`, `Aspirasi OceanLine (jt)` | Ceritanya ("terminal menawar, kita menolak, lalu sepakat") tidak kelihatan |
| 6 | **Halaman kosong hanya bilang "jalankan skenario dari Control Center"** | `st.info("Belum ada prediksi...")` | Orang awam tidak tahu Control Center itu apa dan di mana |
| 7 | **Tidak ada penjelasan "ini buat apa"** di tiap tab | — | Penonton tidak tahu tujuan tiap halaman |

---

## 2. Hasil riset: prinsip UI yang dipakai

| Prinsip | Sumber / asal | Cara dipakai di OceanLine |
|---|---|---|
| **Overview first, zoom and filter, details on demand** | Ben Shneiderman, *Visual Information-Seeking Mantra* (1996) | Halaman pertama = ringkasan status. Detail (tabel, angka model) disembunyikan di expander. |
| **Progressive disclosure** (tampilkan yang penting dulu, sisanya bisa dibuka) | Nielsen Norman Group | Tab teknis (Agen, Data, Audit, Manifest) dikumpulkan ke satu tab "Untuk Teknisi". |
| **Match between system and the real world** (pakai bahasa pengguna) | Heuristik #2 Jakob Nielsen | "Utilitas U_OL" → "Kerugian OceanLine (Rp)". "P10–P90" → "Paling cepat – paling lambat". |
| **Pola pelacakan paket** (status bertahap: dikirim → di jalan → tiba) | Aplikasi kurir & pelacak kapal (Shopee/JNE, Flightradar, MarineTraffic) | Tiap kapal punya **timeline**: Berlayar → Menunggu dermaga → Sandar → Bongkar → Berangkat. |
| **Lampu lalu lintas** (hijau/kuning/merah) + ikon + teks, jangan warna saja | Pedoman aksesibilitas WCAG 1.4.1 | ✅ Tepat waktu · ⚠️ Telat < 2 jam · 🔴 Telat ≥ 2 jam. Warna selalu disertai teks. |
| **Plain language**: kalimat pendek, kata sehari-hari, angka dibulatkan | Pedoman GOV.UK / plainlanguage.gov | "Kapal Nusantara Jaya tiba 4 jam lebih lambat karena gelombang tinggi" daripada tabel. |
| **Empty state yang membantu** (beri tahu kenapa kosong + langkah berikutnya) | Material Design, *Empty states* | "Belum ada kejadian. Buka Control Center (link) → pilih skenario S1 → klik Jalankan." |

**Satu pertanyaan per halaman.** Ini inti redesainnya: tiap tab menjawab **satu pertanyaan** yang ditanyakan orang awam.

---

## 3. Struktur baru: 8 tab → 5 tab

| Tab baru | Pertanyaan yang dijawab | Isi diambil dari tab lama |
|---|---|---|
| 🏠 **Hari Ini** | "Bagaimana kondisi armada sekarang? Ada masalah?" | Ringkasan |
| 🗺️ **Di Mana Kapalnya?** | "Kapal-kapal ada di mana?" | Pelacakan Kapal |
| ⏱️ **Kapan Tiba?** | "Kapan kapal sampai, dan kenapa telat?" | Prediksi ETA (ML) |
| 🤝 **Jadwal Sandar** | "Kapal sandar di dermaga mana, jam berapa, dan bagaimana kesepakatannya?" | Negosiasi Sandar + jendela sandar |
| 🔧 **Untuk Teknisi** | "Bagaimana sistemnya bekerja di belakang?" | Manifest, Agen & Pesan, Data Explorer, Audit & Governance (masing-masing jadi sub-bagian/expander) |

Di **atas setiap tab** ada kotak kecil yang sama polanya:

```
ℹ️  Halaman ini untuk apa?
    <satu kalimat tujuan>
    Cara baca: <1–2 kalimat cara membaca warna/angka>
```

Pakai `st.expander("ℹ️ Halaman ini untuk apa?", expanded=True)` supaya bisa ditutup oleh yang sudah paham.

---

## 4. Alur pengguna

### 4.1 Alur umum (orang awam membuka dashboard)

```mermaid
flowchart TD
    A[Buka dashboard OceanLine :8501] --> B[Login: Fleet Operator]
    B --> C[🏠 Hari Ini]
    C --> D{Ada kapal telat?}
    D -- Tidak --> E[Banner hijau: Semua kapal tepat waktu]
    E --> F[🗺️ Di Mana Kapalnya? lihat posisi di peta]
    D -- Ya --> G[Banner merah/kuning: X kapal telat]
    G --> H[Klik kartu kapal yang telat]
    H --> I[⏱️ Kapan Tiba? jam tiba baru + alasan telat]
    I --> J[🤝 Jadwal Sandar: dermaga & jam sandar baru hasil kesepakatan]
    J --> K{Mau tahu cara kerjanya?}
    K -- Ya --> L[🔧 Untuk Teknisi: pesan antar-agen, data mentah, audit]
    K -- Tidak --> M[Selesai]
    C -. halaman kosong .-> N[Panduan: buka Control Center → jalankan skenario S1]
```

### 4.2 Alur cerita saat demo (skenario S1: badai)

Ini urutan yang enak diceritakan ke penonton. Tiap langkah = satu tab.

```mermaid
sequenceDiagram
    participant C as Cuaca (badai)
    participant OL as OceanLine
    participant SP as SmartPort
    participant CC as Control Center
    C->>OL: Gelombang tinggi di rute V001
    Note over OL: ⏱️ Kapan Tiba?<br/>AI memprediksi telat ±4 jam<br/>(08:00 → 12:00 WIB)
    OL->>SP: "Kapal V001 akan telat 4 jam"
    SP->>OL: Tawaran jadwal sandar (opsi A)
    Note over OL: 🤝 Jadwal Sandar<br/>Opsi A merugikan kita Rp37,7 jt
    OL->>SP: Tawar balik: opsi C (+1 crane)
    SP->>OL: Setuju opsi C (ronde 2)
    Note over OL: 🏠 Hari Ini<br/>Status V001: ⚠️ telat, tapi tidak telat berangkat
    OL-->>CC: Semua pesan & keputusan tercatat
```

**Narasi singkat untuk tiap tab saat demo:**
1. 🏠 *"Ini layar utama OceanLine. Ada 1 kapal yang telat, ditandai merah."*
2. 🗺️ *"Kapalnya masih di sini, di Laut Jawa, dan sedang kena cuaca buruk."*
3. ⏱️ *"AI memprediksi kapal tiba jam 12:00, bukan 08:00. Penyebab utamanya gelombang tinggi. Perkiraan paling cepat 11:30, paling lambat 12:40."*
4. 🤝 *"Karena telat, jadwal dermaga harus diatur ulang. Terminal menawarkan opsi A, kami menawar opsi C, akhirnya disepakati di ronde 2."*
5. 🔧 *"Kalau mau lihat di balik layar: ini pesan-pesan antar-agen dan log auditnya."*

---

## 5. Desain per halaman (wireframe)

> Nama kapal, jam, dan angka rupiah di wireframe ini **hanya contoh tampilan**. Di dashboard nanti nilainya diambil dari API.

### 5.1 🏠 Hari Ini

```
┌──────────────────────────────────────────────────────────────────────┐
│ ℹ️ Halaman ini untuk apa?                                            │
│ Melihat kondisi semua kapal OceanLine hari ini dalam sekali lihat.   │
│ Cara baca: ✅ hijau = tepat waktu · ⚠️ kuning = telat sedikit ·      │
│ 🔴 merah = telat ≥ 2 jam.                                            │
├──────────────────────────────────────────────────────────────────────┤
│ 🔴 1 dari 4 kapal terlambat. Jadwal sandar sudah diatur ulang.       │  ← banner status (1 kalimat)
├──────────────┬──────────────┬──────────────┬─────────────────────────┤
│ Kapal dipantau│ Kapal telat  │ Total menunggu│ Biaya akibat menunggu  │  ← maksimal 4 angka
│      4        │   1 🔴       │   0,4 jam     │   Rp 12 jt             │
├──────────────┴──────────────┴──────────────┴─────────────────────────┤
│ KAPAL KAMI                                                           │
│ ┌────────────────────────────┐ ┌────────────────────────────┐        │  ← kartu per kapal
│ │ 🚢 V001 · Nusantara Jaya   │ │ 🚢 V002 · Samudra Biru     │        │
│ │ 🔴 Telat 4 jam             │ │ ✅ Tepat waktu             │        │
│ │ Tiba: 12:00 WIB (jadwal 08)│ │ Tiba: 10:00 WIB            │        │
│ │ Dermaga B1 · sandar 12:30  │ │ Dermaga B1 · sandar 10:00  │        │
│ │ Berlayar ●──○──○──○ Berangkat│ │ ...                       │        │  ← timeline mini
│ │ [Lihat detail →]           │ │                            │        │
│ └────────────────────────────┘ └────────────────────────────┘        │
│ ▸ Lihat semua kapal (tabel lengkap)                                  │  ← tabel lama di expander
│ ▸ Kapal pelayaran lain (simulasi)                                    │
└──────────────────────────────────────────────────────────────────────┘
```

Perubahan dari versi lama:
- 6 metrik → **4 metrik** yang langsung dimengerti. `Utilitas U_OL` dipindah ke tab Jadwal Sandar dengan nama "Kerugian OceanLine".
- Tabel 11 kolom → **kartu per kapal** (pakai `st.container(border=True)` dalam `st.columns`). Tabel tetap ada di expander.
- Pill `strategi: collaborative` → teks awam: *"Mode: kerja sama dengan pelabuhan"* (static = "jadwal tetap", local = "atur sendiri").
- **Timeline mini** per kapal: `Berlayar → Menunggu dermaga → Sandar/bongkar → Berangkat` (status dari `berthWindow.status`).

### 5.2 🗺️ Di Mana Kapalnya?

```
┌──────────────────────────────────────────────────────────────────────┐
│ ℹ️ Melihat posisi kapal di peta.                                     │
│ Cara baca: 🔵 biru = kapal OceanLine · 🟠 oranye = kapal perusahaan  │
│ lain · 🔴 merah = pelabuhan · ⚪ abu-abu = kapal sungguhan (AIS).     │
│ Garis biru = sisa perjalanan menuju pelabuhan.                       │
├──────────────────────────────────────────────────────────────────────┤
│ [Peta jalan | Satelit]   [✓] Tampilkan kapal sungguhan (AIS)         │
│ ┌──────────────────────────────────────────────────────────────────┐ │
│ │                        PETA (520 px)                             │ │
│ └──────────────────────────────────────────────────────────────────┘ │
│ Klik/hover titik kapal: nama · tiba jam berapa · kecepatan km/jam    │
│ ▸ Daftar posisi (tabel)                                              │
└──────────────────────────────────────────────────────────────────────┘
```

- Legenda peta sudah ada, tinggal ditulis ulang dengan bahasa awam di kotak info.
- **Kecepatan:** tampilkan `18 knot (±33 km/jam)`. Orang awam lebih paham km/jam (1 knot = 1,852 km/jam).
- Pesan status AIS dipendekkan: *"Kapal sungguhan: tidak aktif (butuh kunci AISStream)"*. Detail teknis taruh di `help=`.
- Tabel `Lintang/Bujur` masuk expander. Orang awam tidak butuh koordinat.

### 5.3 ⏱️ Kapan Tiba?

Urutan dibalik: **hasil dulu, akurasi model belakangan.**

```
┌──────────────────────────────────────────────────────────────────────┐
│ ℹ️ AI memperkirakan jam tiba tiap kapal berdasarkan cuaca, gelombang,│
│ arus, dan kepadatan pelabuhan.                                       │
│ Cara baca: titik = perkiraan AI · batang = rentang paling cepat sampai│
│ paling lambat.                                                       │
├──────────────────────────────────────────────────────────────────────┤
│ PERKIRAAN TIBA                                                       │
│ V001 Nusantara Jaya   Jadwal 08:00 → Perkiraan 12:00 WIB  🔴 +4 jam  │
│   Paling cepat 11:30 · paling lambat 12:40                           │
│   Kenapa? "Gelombang tinggi 3,6 m dan angin 35 knot"  ← dari `reason`│
│ V002 Samudra Biru     Jadwal 10:00 → Perkiraan 10:00 WIB  ✅         │
│ [grafik batang rentang per kapal]                                    │
├──────────────────────────────────────────────────────────────────────┤
│ 🧪 COBA SENDIRI: "Bagaimana kalau cuacanya begini?"                   │
│ Gelombang [====o----] 3,6 m   (tenang · sedang · tinggi · badai)     │
│ Angin     [=====o---] 35 knot                                        │
│ Jarak ke pelabuhan [==o------] 126 mil laut (±233 km)                │
│ ▸ Pengaturan lanjutan (arus, kepadatan, ukuran kapal)                │
│ [Hitung]  →  "Kapal diperkirakan telat 3 jam 50 menit               │
│              (paling cepat 3 j 10 m, paling lambat 4 j 30 m)"        │
├──────────────────────────────────────────────────────────────────────┤
│ ▸ Seberapa akurat AI ini?                                            │
│   "Rata-rata meleset ±15 menit. Kalau hanya percaya jadwal, meleset  │
│    ±1 jam 53 menit." (MAE 0,246 j vs baseline 1,885 j, R² 0,977)     │
│   [grafik faktor paling berpengaruh: gelombang, angin, ...]          │
└──────────────────────────────────────────────────────────────────────┘
```

- **MAE** diterjemahkan: `0,246 jam` → *"rata-rata meleset ±15 menit"*. Angka asli tetap ditulis kecil dalam kurung.
- **P10/P90** → *"paling cepat / paling lambat"* (ditambah catatan kecil: 8 dari 10 kali hasilnya ada di rentang ini).
- **Jam desimal → jam & menit:** `3,83 jam` → `3 jam 50 menit`.
- **Slider what-if:** 3 slider utama (gelombang, angin, jarak). 4 sisanya masuk "Pengaturan lanjutan". Tambahkan label kategori (tenang/sedang/tinggi/badai).
- **Feature importance** diberi judul *"Faktor yang paling memengaruhi keterlambatan"* dengan nama fitur dalam bahasa Indonesia.

### 5.4 🤝 Jadwal Sandar

Negosiasi ditampilkan sebagai **percakapan**, bukan tabel.

```
┌──────────────────────────────────────────────────────────────────────┐
│ ℹ️ Saat kapal telat, jadwal dermaga harus diatur ulang. Agen AI      │
│ OceanLine tawar-menawar otomatis dengan terminal SmartPort.          │
│ Cara baca: makin kecil kerugian, makin baik untuk OceanLine.         │
├──────────────────────────────────────────────────────────────────────┤
│ JADWAL SANDAR TERKINI                                                │
│ Kapal │ Dermaga │ Mulai  │ Selesai │ Status                          │
│ V001  │ B1      │ 12:30  │ 20:00   │ ✅ Disepakati                   │
│ V002  │ B1      │ 10:00  │ 12:30   │ 🟦 Sedang bongkar               │
├──────────────────────────────────────────────────────────────────────┤
│ CERITA TAWAR-MENAWAR (NEG-001 · ✅ sepakat di ronde 2)               │
│  ⚓ SmartPort  Ronde 1: "Kami tawarkan opsi A"                        │
│  🚢 OceanLine  "Opsi A bikin kami rugi Rp37,7 jt. Kami minta opsi C   │
│                (+1 crane), rugi kami cuma Rp15 jt."                  │
│  ⚓ SmartPort  Ronde 2: "Oke, kami setuju opsi C."                    │
│  ✅ Disepakati: opsi C                                                │
│ [grafik: kerugian OceanLine per opsi, opsi yang disepakati hijau]    │
│ ▸ Detail angka per ronde (tabel lama)                                │
│ 🔒 Hitungan kerugian ini rahasia OceanLine, tidak dikirim ke terminal.│
└──────────────────────────────────────────────────────────────────────┘
```

- Pakai `st.chat_message("⚓")` / `st.chat_message("🚢")` untuk tiap ronde. Bentuk chat langsung terbaca sebagai tawar-menawar.
- **U_OL (negatif)** → *"Kerugian OceanLine Rp X jt"* (tampilkan nilai positif: `-37,7` → `rugi Rp37,7 jt`).
- **Aspirasi** → *"Batas yang masih kami terima"*. Jelaskan: tiap ronde batasnya makin longgar, supaya cepat sepakat.
- Kalau dimediasi (S8): tambahkan bubble 🌐 Control Center: *"Kalian buntu 3 ronde. Saya pilih opsi yang paling adil untuk kedua pihak: opsi C."*

### 5.5 🔧 Untuk Teknisi

Satu tab, isinya 4 expander (semua tertutup):

| Expander | Isi (dari tab lama) | Kalimat penjelas |
|---|---|---|
| 📄 Manifest muatan | tab Manifest + uji akses | "Daftar isi kapal. Data rahasia: hanya OceanLine dan Bea Cukai yang boleh lihat. Klik tombol untuk membuktikan perusahaan lain ditolak." |
| 🧠 Agen & pesan | tab Agen & Pesan | "Agen = program AI kecil yang bekerja otomatis. Di sini terlihat pesan yang mereka kirim ke perusahaan lain." |
| 🗂️ Data mentah API | tab Data Explorer | "Format asli data OceanLine (JSON, waktu UTC). Dashboard menerjemahkannya ke WIB." |
| 🔒 Aturan akses & audit | tab Audit & Governance | "Siapa boleh akses apa, dan catatan semua kejadian yang tidak bisa diubah diam-diam." |

---

## 6. Kamus: istilah teknis → bahasa awam

| Di UI lama | Ganti jadi | Penjelasan di `help=` (tooltip ⓘ) |
|---|---|---|
| ETA | Perkiraan tiba | *Estimated Time of Arrival* |
| Delay | Terlambat | |
| Utilitas U_OL | Kerugian OceanLine | U = −(biaya tunggu + denda telat berangkat). 0 = tidak rugi. |
| MAE | Rata-rata meleset | *Mean Absolute Error* pada data uji |
| R² | Tingkat kecocokan model (0–100%) | 0,977 → 97,7% |
| P10 / P90 | Paling cepat / paling lambat | 8 dari 10 kali hasil ada di rentang ini |
| Aspirasi | Batas yang masih kami terima | Turun tiap ronde supaya cepat sepakat |
| Jendela sandar (berth window) | Jadwal sandar | |
| Dermaga B1 | Dermaga B1 | (tetap) |
| kn (knot) | knot (± km/jam) | 1 knot = 1,852 km/jam |
| nm | mil laut (± km) | 1 mil laut = 1,852 km |
| TEU | kontainer 20 kaki | *Twenty-foot Equivalent Unit* |
| Indeks kongesti | Kepadatan pelabuhan (0 = sepi, 1 = sangat padat) | |
| Strategi static / local / collaborative | Jadwal tetap / atur sendiri / kerja sama | |
| A2A | Pesan antar-agen | *Agent-to-Agent* |
| MCP | Akses alat (tools) | *Model Context Protocol* |
| Governance | Aturan akses data | |
| Manifest (BC 1.1) | Daftar muatan kapal | |
| Konsinyi | Penerima barang | |

Saran: buat satu dict `ISTILAH = {...}` di atas file dan pakai untuk label + `help=`, supaya konsisten di semua tab.

---

## 7. Data yang dipakai (API tetap, tidak perlu diubah)

| Tab baru | Endpoint OceanLine | Field yang dipakai |
|---|---|---|
| 🏠 Hari Ini | `/api/v1/shared/kpi`, `/api/v1/vessels`, `/admin/config` | `localKpi.*`, `vessels[].name / currentEtaUtc / voyage.scheduledEtaUtc / delayHours / berthWindow / cargo`, `sim_time_h`, `strategy` |
| 🗺️ Di Mana Kapalnya? | `/api/v1/vessels`, `/api/v1/ais/live` | `livePosition`, `voyage.plannedSpeedKn`, `ownFleet`, data AIS |
| ⏱️ Kapan Tiba? | `/api/v1/etaPredictions`, `/api/v1/eta/predict`, `/api/v1/model` | `predictions[].rawDelayHours / p10 / p90 / reason / predictedEtaUtc`, `mae_h`, `r2`, `feature_importance` |
| 🤝 Jadwal Sandar | `/api/v1/negotiations`, `/api/v1/berthWindows` | `negotiations[].rounds[].offer / utilities / aspiration`, `status`, `agreedOption`, `berthWindows[]` |
| 🔧 Untuk Teknisi | `/api/v1/manifests`, `/mcp`, `/.well-known/agent-card.json`, `/governance`, `/audit`, dll. | (sama seperti sekarang, lewat `ui.agents_panel`, `ui.explorer`, `ui.governance_panel`, `ui.audit_panel`) |

Karena endpoint tidak berubah, komunikasi dashboard ↔ API OceanLine ↔ perusahaan lain **tidak terganggu**.

---

## 8. Urutan pengerjaan (checklist)

Dikerjakan di branch `revisi/oceanline`. Urut dari yang paling terasa dampaknya:

- [ ] **1. Kamus istilah**: buat dict `ISTILAH`, ganti semua label teknis (bagian 6). Paling cepat, dampak paling besar.
- [ ] **2. Kotak "ℹ️ Halaman ini untuk apa?"** di atas setiap tab.
- [ ] **3. Ringkas jadi 5 tab** (bagian 3). Pindahkan Manifest, Agen, Data, Audit ke expander di tab 🔧.
- [ ] **4. Hari Ini**: banner status 1 kalimat + 4 metrik + kartu per kapal + timeline mini. Tabel lama ke expander.
- [ ] **5. Kapan Tiba?**: balik urutan (hasil dulu, akurasi model di expander paling bawah). Format jam desimal → "X jam Y menit".
- [ ] **6. Jadwal Sandar**: negosiasi sebagai percakapan (`st.chat_message`).
- [ ] **7. Empty state**: semua `st.info("Belum ada...")` diganti panduan 3 langkah + link ke Control Center (`ui.dash_url("control_center")`).
- [ ] **8. Peta**: legenda awam, kecepatan dalam km/jam, koordinat ke expander.
- [ ] **9. Uji ke orang awam**: minta 1–2 orang di luar tim membuka dashboard tanpa dijelaskan, lalu tanya 3 hal:
      *"Ada kapal yang telat? Kapan tibanya? Kenapa telat?"* Kalau bisa jawab dalam 1 menit, berhasil.
- [ ] **10. Screenshot baru** `docs/screenshots/10_*`, `11_*`, `12_*` (dan tambah untuk tab baru).

**Catatan teknis Streamlit:**
- Kartu: `with st.container(border=True):` di dalam `st.columns(2)` atau `st.columns(3)`.
- Banner: `st.error` / `st.warning` / `st.success` sesuai jumlah kapal telat.
- Metrik dengan perbandingan: `st.metric("Perkiraan tiba", "12:00", delta="+4 jam", delta_color="inverse")`.
- Percakapan: `with st.chat_message("assistant", avatar="🚢"): st.write(...)`.
- Format jam: buat helper `fmt_jam(3.83)` → `"3 jam 50 menit"`.
