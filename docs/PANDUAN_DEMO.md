# 🎬 Panduan Demo — skenario, input tiap dashboard, dan skrip penjelasan agen

Panduan ini melengkapi `docs/SKRIP_PRESENTASI.md` (slide 22). Setiap anggota mendemokan **agen dan dashboard
miliknya sendiri**. Semua nilai input dan hasil yang tertulis di sini sudah dicoba pada kode `main` (commit `83aa15a`),
jadi angka yang muncul di layar seharusnya sama.

| Urutan | Pembicara | Dashboard | Durasi |
|---|---|---|---|
| 1 | Syakirah | 🌐 Control Center · `http://127.0.0.1:8500` | 1:30 |
| 2 | Amel | 🚢 OceanLine · `http://127.0.0.1:8501` | 1:15 |
| 3 | Jovi | ⚓ SmartPort · `http://127.0.0.1:8502` | 1:30 |
| 4 | Amar | 🚚 GlobalCargo · `http://127.0.0.1:8503` | 1:15 |
| 5 | Adit | 📦 ImportExport · `http://127.0.0.1:8504` | 1:15 |
| 6 | Iko | 🛃 Customs · `http://127.0.0.1:8505` (atau web app `/ui/`) | 2:15 |

---

## 1. Ceritanya: satu hari kacau di Pelabuhan Nusa Raya

Demo memakai **dua skenario** yang dijalankan dari Control Center.

**Babak 1 · S1 "Cuaca buruk: V001 terlambat ±4 jam"** (dipakai Syakirah, Amel, Jovi, Amar, Adit)
Pukul 01:00 badai melanda rute kapal **V001 (MV Ocean Pioneer)**: angin 35 knot, gelombang 3,6 m. Kapal yang dijadwalkan
tiba **08:00 WIB** diperkirakan baru tiba **12:00 WIB**, padahal dermaga B1 sudah dipesan dan kapal lain antre di
belakangnya. Agen-agen harus:
1. menyadari keterlambatan (OceanLine),
2. menawar jadwal sandar baru (SmartPort ↔ OceanLine), **dengan karyawan OceanLine ikut memutuskan**,
3. menjadwal ulang truk (GlobalCargo),
4. sementara importir masih menunggu dokumen SHP-003 yang belum lengkap (ImportExport).

**Babak 2 · S0 "Kondisi normal" dengan petugas sungguhan** (dipakai Iko)
Hari normal, tapi petugas simulasi dimatikan. Semua deklarasi impor menunggu keputusan petugas Bea Cukai. Salah satunya,
**SHP-006**, dideklarasikan hanya 29% dari nilai wajarnya.

Dua titik **human-in-the-loop** sengaja ditampilkan: **karyawan OceanLine** yang memutuskan tawaran dermaga (Amel), dan
**petugas Bea Cukai** yang memutuskan rilis barang (Iko).

---

## 2. Persiapan (H-0, 30 menit sebelum tampil)

Semua di satu laptop, oleh Syakirah kecuali yang ditandai.

1. Pastikan tidak ada instance lain yang memakai port 8000–8505, lalu jalankan dari folder proyek di branch `main`:
   ```powershell
   python run_all.py --open
   ```
2. Tunggu 12 proses menyala. Run pertama melatih model ML (±30 detik).
3. Login di keenam dashboard (tombol **Masuk**; peran sudah terisi sendiri).
4. Pemanasan: Control Center → **Jalankan Skenario** → S1 → **Kerja sama ekosistem** → jalankan sekali, tunggu selesai.
5. **Amel:** OceanLine → tab **Jadwal Sandar** → nyalakan sakelar **"Saya yang memutuskan"** (mode manual).
   Mode ini tetap aktif walaupun skenario di-reset, jadi cukup dinyalakan sekali sebelum demo.
6. Susun tab browser berurutan 8500 → 8505. Zoom browser 110–125%.
7. Di setiap dashboard, nyalakan **perbarui otomatis** di panel kiri bila ada.
8. Siapkan folder `docs/screenshots/` di jendela lain sebagai cadangan.

**Setelah presentasi:** Amel mematikan lagi sakelar **"Saya yang memutuskan"**. Kalau lupa, skenario berikutnya
(termasuk evaluasi) akan menunggu keputusan karyawan.

---

## 3. Langkah demo, input, dan skrip agen

### Demo 1 · Syakirah · 🌐 Control Center · 1:30

**Input**
| Tab | Isian | Nilai |
|---|---|---|
| Jalankan Skenario | Skenario | **S1 - Cuaca buruk: V001 terlambat ±4 jam** |
| | Strategi | **Kerja sama ekosistem** |
| | Proxy petugas Bea Cukai tersimulasi | **ON** |
| | Jeda antar pesan | **0,4** detik |
| | Tombol | **▶️ Reset & jalankan skenario** |
| Panel kiri | Perbarui otomatis | **ON** |
| Percakapan Agen | (cukup ditonton) | |

**Yang muncul:** status skenario berjalan ±25 detik lalu **DONE**. Di Percakapan Agen terlihat pesan `start_of_day`,
`weather_update`, `eta_update`, lalu `PROPOSE` dari SmartPort ke OceanLine. Negosiasi **berhenti menunggu keputusan
karyawan OceanLine** (karena mode manual Amel aktif).

**Skrip agen**
> "Di Control Center ada satu agen: **coordinator agent**. Ia tidak memerintah perusahaan mana pun. Tugasnya tiga:
> mengantar semua pesan antar-agen lewat message bus supaya tercatat, menyuntikkan perubahan lingkungan seperti badai,
> dan menjadi **penengah** kalau dua perusahaan buntu bernegosiasi.
> Saya jalankan skenario badai dengan cara kerja sama. Di diagram ini, pesan mengalir langsung antar-agen:
> OceanLine mendeteksi kapal telat, SmartPort mengirim tawaran jadwal baru. Sekarang tawaran itu menunggu keputusan
> karyawan OceanLine. Amel, silakan."

---

### Demo 2 · Amel · 🚢 OceanLine · 1:15

**Input**
| Tab | Isian | Nilai |
|---|---|---|
| Kapan Tiba? | (lihat kartu V001) | |
| Kapan Tiba? → "Coba sendiri" | Gelombang / Angin / Jarak | **3,6 m / 35 knot / 126 mil laut** (nilai bawaan) → **Hitung** |
| | Lalu ubah ke cuaca tenang | **1,0 m / 10 knot** (jarak tetap 126) → **Hitung** |
| Jadwal Sandar | Kotak "Tawaran masuk dari SmartPort" | baca saran AI |
| | Pesan untuk SmartPort | `Kapal kami membawa kontainer prioritas untuk pabrik` |
| | Tombol | **↩️ Tawar balik: minta opsi C** |

**Yang muncul**
- Kartu V001: jadwal awal **08:00 WIB**, perkiraan baru **12:00 WIB**.
- Coba sendiri, badai: telat **±4,1 jam** (rentang 3,2–4,2 jam). Cuaca tenang: telat **±0,6 jam**.
- Kotak tawaran: SmartPort menawarkan **opsi A**. Saran AI: *"Opsi A merugikan Rp37,7 jt, melebihi batas ronde ini
  (Rp15,0 jt). Opsi C hanya Rp15,0 jt."* Setelah tombol diklik, muncul "Keputusan terkirim: tawar balik opsi C", dan
  di cerita tawar-menawar SmartPort menerima opsi C.

**Skrip agen**
> "OceanLine punya tiga agen. **ETA agent** memantau cuaca dan posisi kapal, lalu memprediksi jam tiba dengan Gradient
> Boosting. Untuk V001, ia memperkirakan telat sekitar empat jam: dari 08:00 menjadi 12:00. Kalau saya isi badai,
> gelombang 3,6 meter dan angin 35 knot, hasilnya telat 4,1 jam. Kalau cuacanya tenang, hanya sekitar setengah jam.
> Karena selisihnya lebih dari setengah jam, ETA agent otomatis memberi peringatan ke SmartPort.
> Agen kedua, **negotiation agent**, menilai tawaran jadwal dari terminal dengan menghitung kerugian kami. Biasanya ia
> memutuskan sendiri, tapi hari ini saya mengambil alih sebagai karyawan. SmartPort menawarkan opsi A, yang membuat kami
> rugi Rp37,7 juta. AI menyarankan minta opsi C yang hanya Rp15 juta. Saya setuju dengan sarannya: saya tawar balik
> minta opsi C, dengan pesan bahwa kapal kami membawa kontainer prioritas.
> Agen ketiga, **manifest agent**, membagikan daftar muatan ke Bea Cukai dan kabar kedatangan ke importir.
> Jovi akan menunjukkan bagaimana SmartPort menanggapi tawaran saya."

---

### Demo 3 · Jovi · ⚓ SmartPort · 1:30

**Input**
| Tab | Isian | Nilai |
|---|---|---|
| Tawar-menawar | (lihat negosiasi terbaru) | |
| Jadwal Berubah Apa? | (bandingkan versi) | versi **2** vs **3** |
| Coba Atur Ulang | Kapal yang jam tibanya diubah | **V001** |
| | Jam tiba baru | **15,0** (= 15:00 WIB) |
| | Cara menghitung jadwal | **Terbaik untuk semua pihak** → **Hitung jadwal** |
| | Lalu ganti cara | **Siapa datang duluan dilayani duluan** → **Hitung jadwal** |

**Yang muncul**
- Tawar-menawar: ronde 1 SmartPort menawarkan A, OceanLine (keputusan karyawan) minta C, SmartPort **setuju opsi C**.
- Jadwal Berubah Apa?: versi 3 adalah hasil negosiasi; V001 mendapat crane tambahan di B1 dan tidak telat berangkat.
- Coba Atur Ulang (V001 tiba 15:00): rata-rata kapal menunggu **0,08 jam** untuk "Terbaik untuk semua pihak" dibanding
  **0,33 jam** (maksimal 2 jam) untuk "Siapa datang duluan".

**Skrip agen**
> "SmartPort punya tiga agen. **Berth planning agent** menyusun jadwal dermaga dengan Mixed-Integer Programming. Begitu
> menerima kabar V001 telat, ia menghitung ulang dan menemukan tiga opsi. Ia menawarkan opsi A yang paling menguntungkan
> terminal. Karyawan OceanLine tadi minta opsi C, yaitu menambah satu mobile crane. Agen kami menimbang: biaya crane
> Rp18 juta masih dalam batas konsesi, dan opsi C juga terbaik untuk seluruh pelabuhan, jadi ia **setuju**. Hasilnya
> jadwal versi 3 ini.
> Di tab Coba Atur Ulang, saya bisa menguji sendiri: kalau V001 tiba jam 15:00, optimizer kami membuat rata-rata kapal
> menunggu hanya 0,08 jam, dibanding 0,33 jam kalau pakai cara antre biasa.
> Agen kedua, **operations monitor**, memantau crane; kalau crane rusak, ia memicu penjadwalan ulang. Agen ketiga,
> **yard agent**, menghitung kapan kontainer selesai dibongkar dan sudah dirilis Bea Cukai, lalu mengabarkan ke
> GlobalCargo. Amar akan menunjukkan apa yang dilakukan truk."

---

### Demo 4 · Amar · 🚚 GlobalCargo · 1:15

**Input**
| Tab | Isian | Nilai |
|---|---|---|
| Jadwal Truk | (lihat versi jadwal terbaru) | |
| Rute Jalan | (lihat rute Pelabuhan → Cikarang) | |
| Risiko Telat (AI) → "Coba sendiri" | nilai bawaan (sisa waktu 1,5 j, 6 kontainer, rute 84 mnt, kemacetan 1,0, 2 trip berurutan, 3 truk, porsi belum rilis 0, jam sibuk 0,3, malam 0) | **Hitung** |
| | Lalu kondisi banjir: sisa waktu **−0,5**, rute **156**, kemacetan **1,6**, trip berurutan **4**, truk **2**, porsi belum rilis **0,5**, jam sibuk **0,6** | **Hitung** |

**Yang muncul**
- Jadwal Truk: jadwal sudah diperbarui mengikuti jam kontainer siap yang baru (versi jadwal naik dari 7 ke 8).
- Risiko Telat, kondisi normal: peluang telat **17% (RENDAH)**. Kondisi banjir: **99,6% (TINGGI)**.

**Skrip agen**
> "GlobalCargo punya tiga agen. **Fleet planning agent** menjadwalkan truk dengan VRPTW: setiap kontainer adalah satu
> pekerjaan dengan jam siap dan batas waktu gudang importir. Begitu SmartPort mengabarkan jam kontainer V001 yang baru,
> ia langsung menjadwal ulang truk. Ini jadwal terbarunya. Dalam mode kerja sama, kontainer yang dendanya paling besar
> bagi importir didahulukan.
> **Route agent** menghitung rute tercepat dengan Dijkstra. Kalau tol Bekasi–Cikarang banjir, rutenya otomatis pindah
> lewat Kalimalang, dari 84 menjadi 156 menit.
> Fleet planning agent juga punya model AI yang memperkirakan peluang telat. Untuk kondisi normal, peluangnya 17%,
> rendah. Kalau saya isi kondisi banjir, rute 156 menit, jalan padat, separuh kontainer belum dirilis, peluangnya naik
> ke 99,6%.
> Agen ketiga, **commercial agent**, menjawab permintaan penawaran truk dari importir dengan Contract Net. Adit akan
> menunjukkan sisi importirnya."

---

### Demo 5 · Adit · 📦 ImportExport · 1:15

**Input**
| Tab | Isian | Nilai |
|---|---|---|
| Dokumen Sudah Lengkap? | Pilih pengiriman | **SHP-003** |
| Cek Dokumen dengan AI | Teks dokumen | contoh invoice bawaan → **🔎 Baca dengan AI** |
| | Ganti teks dengan packing list di bawah | → **🔎 Baca dengan AI** |
| Untuk Teknisi (bila sempat) | Data mentah API (XML) | |

Teks packing list untuk ditempel:
```
PACKING LIST
Packing List No: PL-0451-001
Shipper: Shenzhen Microtech Co., Ltd
Consignee: PT ImportExport Corp
B/L No: OLSU2611003
Number of Packages: 240 cartons
Gross Weight: 18,400 kg
Net Weight: 17,900 kg
Containers: 4 x 40HC
```

**Yang muncul**
- SHP-003: **INCOMPLETE**, kurang Persetujuan Impor dan sertifikat asal (COO AIFTA). Pengiriman lain COMPLETE.
- Contoh invoice: jenis **INVOICE**, keyakinan **97,7%**; data terambil: nomor invoice INV-0451-001, HS 8542.31,
  nilai USD 480.000, jumlah 120.000, asal China.
- Packing list: jenis **PACKING_LIST**, keyakinan **88%**; data terambil: berat kotor 18.400 kg, B/L OLSU2611003.

**Skrip agen**
> "ImportExport punya dua agen. **Document agent** membaca dokumen dagang dengan NLP: menebak jenis dokumennya, mengambil
> data penting, lalu mengecek kelengkapan dengan tujuh aturan. Ini contohnya: SHP-003 belum lengkap karena kurang
> Persetujuan Impor dan sertifikat asal, jadi agen kami memberi tahu SmartPort dan kapal V002 berstatus pending.
> Saya coba langsung. Ini invoice: AI yakin 97,7% bahwa ini invoice, dan mengambil nomor invoice, kode HS, nilai, dan
> negara asalnya. Kalau saya tempel packing list, AI mengenalinya sebagai packing list dan mengambil berat dan nomor B/L.
> Untuk pengiriman yang lengkap, document agent menyusun pemberitahuan impor dan mengirimnya ke Bea Cukai.
> Agen kedua, **procurement agent**, memesan truk ke GlobalCargo dan memantau apakah barang sampai sebelum batas produksi.
> Kalau perlu truk ekspres, ia boleh menyetujui sendiri sampai Rp50 juta; di atas itu harus disetujui Trade Officer.
> Dan perhatikan, API kami memakai XML berbahasa Indonesia. Iko akan menunjukkan apa yang terjadi di Bea Cukai."

---

### Demo 6 · Iko · 🛃 Customs · 2:15

**Input**
| Di mana | Isian | Nilai |
|---|---|---|
| Control Center → Jalankan Skenario | Skenario | **S0 - Kondisi normal** |
| | Strategi | **Kerja sama ekosistem** |
| | Proxy petugas Bea Cukai tersimulasi | **OFF** |
| | Tombol | **▶️ Reset & jalankan skenario** (tunggu ±20 detik sampai DONE) |
| Customs → Antrian Petugas, kartu **SHP-006** | Jalur final | biarkan **MERAH** |
| | Catatan | kosongkan dulu → klik **⏸️ Tahan** |
| | Catatan (setelah muncul peringatan) | `Nilai pabean hanya 29% dari referensi, perlu pemeriksaan fisik` → **⏸️ Tahan** |
| Customs → Antrian Petugas, kartu **SHP-002** | Jalur final | biarkan **HIJAU** → **✅ Setujui** |
| Customs → Riwayat Keputusan (bila sempat) | | |

Alternatif yang lebih menarik untuk kartu SHP-006: buka web app petugas `http://127.0.0.1:8005/ui/` → klik kartu SHP-006
→ tunjukkan alur langkah, cek silang dokumen, dan alasan AI → **Tahan** dari sana.

**Yang muncul**
- Antrian berisi **5 deklarasi** menunggu petugas: SHP-001 KUNING, SHP-002 HIJAU, SHP-004 HIJAU, SHP-005 KUNING,
  **SHP-006 MERAH**.
- SHP-006: alasan AI *"P3 nilai pabean 29% dari nilai referensi (indikasi undervaluation berat)"* dan *"P4 skor anomali
  persentil 97%"*; deklarasi cocok dengan manifest OceanLine.
- Klik Tahan tanpa catatan: muncul peringatan **"Isi alasan dulu sebelum memilih Tahan"**.
- SHP-002 disetujui: status menjadi **RELEASED**, lalu SmartPort dan GlobalCargo menerima kabar rilis dan menjadwal truk.

**Skrip agen**
> "Bea Cukai punya dua agen, dan keduanya **tidak boleh memutuskan rilis**. **Verification agent** mencocokkan deklarasi
> impor dengan manifest kapal dari OceanLine. **Risk agent** menilai risiko dengan Isolation Forest dan aturan kebijakan,
> lalu merekomendasikan jalur hijau, kuning, atau merah beserta alasannya.
> Untuk membuktikannya, saya matikan petugas simulasi dan menjalankan hari normal. Sekarang lima deklarasi menunggu
> keputusan saya sebagai petugas. SHP-006 direkomendasikan merah: nilainya hanya 29% dari nilai wajar, dan skor
> anomalinya di persentil 97. Kalau saya klik Tahan tanpa alasan, sistem menolak; petugas wajib menulis alasan. Saya
> isi alasannya, lalu tahan.
> SHP-002 direkomendasikan hijau dan cocok dengan manifest, jadi saya setujui. Begitu saya setujui, Bea Cukai
> mengabarkan rilis ke SmartPort dan importir, dan truk GlobalCargo langsung dijadwalkan. Semua keputusan tercatat di
> riwayat dan audit, termasuk apakah petugas mengikuti atau menolak saran AI.
> Itu satu hari dari hulu ke hilir. Amel akan menjelaskan hasil evaluasi di 27 run."

---

## 4. Kalau ada yang tidak berjalan

| Gejala | Penyebab | Yang dilakukan |
|---|---|---|
| Di OceanLine tidak ada "Tawaran masuk dari SmartPort" | Sakelar "Saya yang memutuskan" belum menyala saat S1 dijalankan | Amel menyalakan sakelar, Syakirah menjalankan S1 sekali lagi |
| Negosiasi sudah "disepakati" sebelum Amel memutuskan | Mode manual mati, agen AI memutuskan sendiri | Lanjutkan saja: Amel menjelaskan bahwa AI memutuskan tawar balik opsi C dengan alasan yang sama |
| Dashboard tidak berubah setelah skenario | Perbarui otomatis mati | Nyalakan perbarui otomatis di panel kiri, atau tekan **R** di browser |
| Antrian Bea Cukai kosong | Proxy petugas masih ON saat S0 dijalankan | Jalankan ulang S0 dengan proxy **OFF** |
| Halaman error / server mati | Instance lain memakai port yang sama | Tutup semua jendela Python, jalankan ulang `python run_all.py --open`; sementara itu jelaskan dari `docs/screenshots/` |

---

## 5. Ringkasan agen (untuk menjawab pertanyaan)

| Perusahaan | Agen | Tugas | Memicu / dipicu oleh |
|---|---|---|---|
| 🌐 Control Center | coordinator_agent | Mengantar pesan, menyuntik gangguan, menengahi negosiasi buntu (Nash bargaining) | Semua pesan; `MEDIATION_REQUEST` dari SmartPort |
| 🚢 OceanLine | eta_agent | Prediksi jam tiba (Gradient Boosting), peringatan bila selisih > 0,5 jam | Cuaca → `eta_update` ke SmartPort |
| | negotiation_agent | Menilai tawaran dermaga dengan kerugian OceanLine; bisa diambil alih karyawan | `PROPOSE` dari SmartPort → `ACCEPT` / `COUNTER_PROPOSE` |
| | manifest_agent | Membagikan manifest ke Bea Cukai dan kabar kedatangan ke importir | Awal hari |
| ⚓ SmartPort | berth_planning_agent | Jadwal dermaga (MIP), negosiasi jendela sandar | `eta_update`, status dokumen → `PROPOSE` / `CONFIRM` |
| | operations_monitor_agent | Memantau crane & dermaga | Crane rusak → penjadwalan ulang |
| | yard_agent | Jam kontainer siap (bongkar + rilis Bea Cukai) | Rilis Bea Cukai → `container_availability` ke GlobalCargo |
| 🚚 GlobalCargo | fleet_planning_agent | Jadwal truk (VRPTW) + model peluang telat | `container_availability`, truk ditarik → `delivery_plan` |
| | route_agent | Rute tercepat (Dijkstra) | Jalan ditutup / macet |
| | commercial_agent | Menjawab permintaan penawaran truk (Contract Net) | `CFP` dari ImportExport → `PROPOSE` |
| 📦 ImportExport | document_agent | Klasifikasi & ekstraksi dokumen (NLP), cek kelengkapan R1–R7, ajukan PIB | Dokumen diterima → `customs_declaration` |
| | procurement_agent | Kontrak truk, pantau batas produksi, truk ekspres (otonom ≤ Rp50 jt) | `delivery_plan` → `CFP` / `ACCEPT` |
| 🛃 Customs | verification_agent | Mencocokkan deklarasi dengan manifest | Manifest dari OceanLine |
| | risk_agent | Skor risiko (Isolation Forest + P1–P9), rekomendasi jalur | Deklarasi baru → antrian petugas |
| | *petugas manusia* | Setujui / Tahan / Tolak | Rilis → `customs_release` ke SmartPort & ImportExport |
