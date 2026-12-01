# 🎬 Panduan Demo — skenario, input tiap dashboard, dan skrip penjelasan agen

Panduan ini melengkapi `docs/SKRIP_PRESENTASI.md` (slide 22). Setiap anggota mendemokan **agen dan dashboard
miliknya sendiri**, dengan menunjukkan **fitur-fitur agennya satu per satu** (total demo ±12½ menit). Semua nilai input dan hasil yang tertulis di sini sudah dicoba pada kode `main` (commit `83aa15a`),
jadi angka yang muncul di layar seharusnya sama.

| Urutan | Pembicara | Dashboard | Durasi |
|---|---|---|---|
| 1 | Syakirah | 🌐 Control Center · `http://127.0.0.1:8500` | 2:00 |
| 2 | Amel | 🚢 OceanLine · `http://127.0.0.1:8501` | 2:00 |
| 3 | Jovi | ⚓ SmartPort · `http://127.0.0.1:8502` | 2:00 |
| 4 | Amar | 🚚 GlobalCargo · `http://127.0.0.1:8503` | 2:00 |
| 5 | Adit | 📦 ImportExport · `http://127.0.0.1:8504` | 2:00 |
| 6 | Iko | 🛃 Customs · `http://127.0.0.1:8505` dan web app `/ui/` | 2:30 |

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

## 3. Langkah demo: fitur tiap agen, input, dan skrip

Setiap pembicara menunjukkan **fitur-fitur agennya** satu per satu. Untuk setiap fitur ada: tab yang dibuka, apa yang
diklik atau diisi, apa yang muncul di layar, dan kalimat untuk menjelaskannya. Urutan fitur sudah disusun supaya
ceritanya nyambung dengan pembicara sebelum dan sesudahnya.

---

### Demo 1 · Syakirah · 🌐 Control Center (8500) · 2:00

**Agen:** koordinator (kantor pos sekaligus wasit). **Fitur yang ditunjukkan:** menjalankan kejadian, menonton
percakapan agen, ringkasan kondisi pelabuhan, jejak keputusan.

**Fitur 1 · Menjalankan kejadian** (tab **Jalankan Skenario**)
- Isi: Skenario **S1 - Cuaca buruk**, Strategi **Kerja sama ekosistem**, Proxy petugas **ON**, Jeda **0,4** detik →
  **▶️ Reset & jalankan skenario**. Nyalakan **perbarui otomatis** di panel kiri.
- Muncul: status berjalan, langkah demi langkah, lalu **DONE** dalam ±25 detik.
> "Ini layar Control Center. Di sini kami bisa membuat kejadian di pelabuhan. Saya pilih badai yang membuat kapal V001
> telat, dan saya pilih cara kerja sama. Begitu saya klik, semua perusahaan di-reset ke awal hari, lalu badainya datang."

**Fitur 2 · Menonton percakapan antar-agen** (tab **Percakapan Agen**)
- Muncul: diagram panah pesan antar-perusahaan, tabel pesan, dan kotak "Siapa mengirim ke siapa".
> "Setiap panah di sini adalah satu pesan dari satu agen ke agen lain. Lihat: OceanLine mengabari dermaga bahwa kapalnya
> telat, lalu SmartPort mengirim tawaran jadwal baru. Tidak ada yang saya suruh. Semua pesan lewat koordinator, jadi
> semuanya tercatat dan bisa diperiksa ulang."

**Fitur 3 · Kondisi seluruh pelabuhan dalam sekali lihat** (tab **Ringkasan Ekosistem**)
- Muncul: skor J, biaya total, ketepatan waktu, status 5 perusahaan, untung-rugi tiap perusahaan, jadwal dermaga.
> "Tab ini seperti papan skor. Angka besarnya adalah nilai rapor pelabuhan, J. Makin kecil makin baik. Di bawahnya ada
> status kelima perusahaan dan untung-rugi masing-masing, supaya terlihat tidak ada yang dikorbankan."

**Fitur 4 · Alasan di balik setiap keputusan** (tab **Jejak Keputusan AI**)
- Buka satu keputusan SmartPort.
> "Setiap keputusan agen dicatat di sini: apa yang ia lihat, bagaimana ia menimbang, dan apa yang ia pilih. Jadi kalau
> ada yang bertanya kenapa jadwalnya berubah, jawabannya ada.
> Sekarang tawaran dari dermaga sedang menunggu jawaban karyawan OceanLine. Amel, silakan."

---

### Demo 2 · Amel · 🚢 OceanLine (8501) · 2:00

**Agen:** peramal jam tiba (`eta_agent`), juru runding (`negotiation_agent`), pembagi data muatan (`manifest_agent`).
**Fitur yang ditunjukkan:** prediksi jam tiba, simulasi cuaca, peta kapal, mengambil alih negosiasi.

**Fitur 1 · Prediksi jam tiba beserta alasannya** (tab **Kapan Tiba?**)
- Muncul: kartu tiap kapal. V001: jadwal **08:00 WIB**, perkiraan **12:00 WIB**, rentang tebakan, dan kalimat alasan
  telat (gelombang tinggi, angin kencang).
> "OceanLine punya tiga agen. Yang pertama, agen peramal jam tiba. Ia belajar dari ribuan perjalanan kapal sebelumnya.
> Untuk V001, ia memperkirakan kapal yang harusnya tiba jam 8 pagi baru tiba sekitar jam 12. Ia juga memberi rentang,
> paling cepat dan paling lambat, dan menjelaskan kenapa: gelombangnya tinggi dan anginnya kencang."

**Fitur 2 · Coba sendiri: bagaimana kalau cuacanya begini?** (tab **Kapan Tiba?**, bagian bawah)
- Isi: Gelombang **3,6**, Angin **35**, Jarak **126** → **Hitung**. Lalu Gelombang **1,0**, Angin **10** → **Hitung**.
- Muncul: telat **±4,1 jam** (rentang 3,2–4,2), lalu telat **±0,6 jam**.
> "Saya bisa mencoba sendiri. Kalau badai, gelombang 3,6 meter dan angin 35 knot, kapal telat sekitar 4 jam. Kalau
> lautnya tenang, cuma setengah jam. Begitu telatnya lebih dari setengah jam, agen ini otomatis mengabari dermaga."

**Fitur 3 · Peta posisi kapal** (tab **Di Mana Kapalnya?**)
- Klik pilihan **Satelit**, lalu kembali ke **Peta jalan**.
> "Di peta ini terlihat posisi kapal-kapal kami dan sisa perjalanannya ke pelabuhan. Bisa dilihat sebagai peta jalan
> atau citra satelit. Kalau kunci data AIS dipasang, kapal sungguhan di Laut Jawa juga ikut muncul sebagai titik abu-abu."

**Fitur 4 · Karyawan mengambil alih tawar-menawar** (tab **Jadwal Sandar**)
- Sakelar **"Saya yang memutuskan"** sudah ON sejak persiapan. Muncul kotak **"Tawaran masuk dari SmartPort"**: opsi A,
  saran AI *"Opsi A merugikan Rp37,7 jt… Opsi C hanya Rp15,0 jt."*
- Isi pesan: `Kapal kami membawa kontainer prioritas untuk pabrik` → klik **↩️ Tawar balik: minta opsi C**.
> "Agen kedua adalah juru runding. Biasanya ia menjawab tawaran dermaga sendiri, tapi karyawan bisa mengambil alih
> dengan sakelar ini. SmartPort menawarkan pilihan A yang bikin kami rugi 37,7 juta. AI memberi saran: minta pilihan C,
> ruginya cuma 15 juta. Keputusan tetap di tangan saya. Saya ikuti sarannya dan tulis alasannya.
> Agen ketiga, pembagi data muatan, mengirim daftar isi kapal ke Bea Cukai dan kabar kedatangan ke importir.
> Jovi akan menunjukkan bagaimana dermaga menanggapi."

---

### Demo 3 · Jovi · ⚓ SmartPort (8502) · 2:00

**Agen:** penyusun jadwal dermaga (`berth_planning_agent`), pemantau crane (`operations_monitor_agent`), lapangan
kontainer (`yard_agent`). **Fitur yang ditunjukkan:** tawar-menawar dari sisi dermaga, perbandingan jadwal, simulasi
jadwal, kontainer siap diambil.

**Fitur 1 · Tawar-menawar dari sisi dermaga** (tab **Tawar-menawar**)
- Muncul: ronde 1 SmartPort menawarkan A, OceanLine (keputusan karyawan) minta C, SmartPort **setuju C**; tabel opsi
  A/B/C dengan untung-rugi terminal dan rata-rata kapal menunggu.
> "SmartPort punya tiga agen. Yang utama, agen penyusun jadwal dermaga. Kalau jadwal barunya menggeser kapal mitra, ia
> tidak langsung memaksakan, tapi menawarkan dulu. Tadi ia menawarkan A, dan Amel minta C. Agen kami menimbang: tambah
> satu crane memang keluar 18 juta, tapi masih dalam batas, dan pilihan C juga paling baik untuk seluruh pelabuhan.
> Jadi ia setuju."

**Fitur 2 · Jadwal sebelum dan sesudah** (tab **Jadwal Berubah Apa?**)
- Bandingkan versi **2** dan **3**.
> "Setiap kali ada kejadian, jadwal disusun ulang dan disimpan sebagai versi baru. Di sini terlihat versi sebelum dan
> sesudah badai: V001 dapat crane tambahan di dermaga B1 dan tetap berangkat tepat waktu."

**Fitur 3 · Coba atur ulang jadwal** (tab **Coba Atur Ulang**)
- Isi: Kapal **V001**, Jam tiba baru **15,0**, cara **Terbaik untuk semua pihak** → **Hitung jadwal**. Lalu cara
  **Siapa datang duluan dilayani duluan** → **Hitung jadwal**.
- Muncul: rata-rata kapal menunggu **0,08 jam** (sekitar 5 menit) dibanding **0,33 jam** (20 menit).
> "Ini alat bantu untuk perencana dermaga. Misalnya V001 ternyata baru tiba jam 3 sore. Kalau jadwal disusun komputer
> kami, kapal rata-rata cuma menunggu 5 menit. Kalau pakai antre biasa, siapa datang duluan dilayani duluan, 20 menit.
> Hasilnya hanya simulasi, tidak dikirim ke perusahaan lain."

**Fitur 4 · Kontainer siap diambil** (tab **Kontainer Siap Diambil?**)
- Muncul: daftar kontainer untuk truk (jam selesai bongkar, status rilis Bea Cukai) dan isi lapangan penumpukan.
> "Agen kedua, pemantau crane: kalau ada crane rusak, ia minta jadwal disusun ulang. Agen ketiga, agen lapangan
> kontainer, menghitung kapan kontainer selesai dibongkar. Kontainer baru boleh keluar gerbang kalau sudah dirilis Bea
> Cukai. Begitu siap, agen ini mengabari perusahaan truk. Amar, silakan."

---

### Demo 4 · Amar · 🚚 GlobalCargo (8503) · 2:00

**Agen:** pengatur truk (`fleet_planning_agent`, termasuk AI peluang telat), pencari rute (`route_agent`), penjual jasa
truk (`commercial_agent`). **Fitur yang ditunjukkan:** jadwal truk, rute tercepat, peringatan dini telat, armada dan kontrak.

**Fitur 1 · Jadwal truk yang menyesuaikan sendiri** (tab **Jadwal Truk**)
- Muncul: diagram jadwal per truk (garis merah = sekarang), versi jadwal terbaru.
> "GlobalCargo punya tiga agen. Yang pertama, agen pengatur truk. Ia membagi tugas: truk mana mengambil kontainer mana,
> jam berapa, supaya semua barang sampai sebelum batas waktu pabrik. Begitu dermaga mengabari jam kontainer yang baru,
> jadwal ini langsung disusun ulang. Kontainer yang dendanya paling mahal kalau telat didahulukan."

**Fitur 2 · Rute tercepat** (tab **Rute Jalan**)
- Biarkan nilai bawaan: **Dari Pelabuhan**, **Ke gudang Cikarang**. Tunjukkan juga tabel "Waktu tempuh pelabuhan → tiap gudang".
> "Agen kedua, pencari rute, mirip Google Maps. Ia mencari jalan tercepat dari pelabuhan ke gudang pelanggan. Kalau tol
> Bekasi–Cikarang banjir, ia langsung memindahkan rute lewat Kalimalang, dari 84 menit jadi 156 menit."

**Fitur 3 · Peringatan dini peluang telat** (tab **Risiko Telat (AI)**)
- Lihat tabel peluang telat per pengiriman. Lalu "Coba sendiri": nilai bawaan → **Hitung**; lalu kondisi banjir (sisa
  waktu **−0,5**, rute **156**, kemacetan **1,6**, trip berurutan **4**, truk **2**, porsi belum rilis **0,5**, jam sibuk
  **0,6**) → **Hitung**.
- Muncul: **17% (RENDAH)** lalu **99,6% (TINGGI)**.
> "Jadwal truk disusun seolah-olah perjalanan selalu lancar. Padahal di lapangan ada macet dan antre. Jadi agen ini
> punya AI yang memperkirakan peluang telat tiap kiriman. Kondisi normal, 17%, aman. Kalau seperti saat banjir, hampir
> 100%. Kalau peluangnya di atas 60%, agen memberi peringatan dini. Peringatan ini tidak mengubah jadwal; keputusannya
> tetap di manusia."

**Fitur 4 · Armada, kontainer, dan kontrak** (tab **Truk, Kontainer & Kontrak**)
- Muncul: daftar truk, kesiapan kontainer, kontrak dengan pelanggan, isi penawaran harga.
> "Agen ketiga, penjual jasa truk. Kalau importir minta penawaran harga truk, agen inilah yang menghitung dan menjawab.
> Kontrak yang sudah disepakati tersimpan di sini. Penawaran truk subkon di atas 50 juta harus disetujui manajer.
> Adit akan menunjukkan sisi importirnya."

---

### Demo 5 · Adit · 📦 ImportExport (8504) · 2:00

**Agen:** pembaca dokumen (`document_agent`), pengadaan (`procurement_agent`). **Fitur yang ditunjukkan:** cek
kelengkapan dokumen, AI pembaca dokumen, persetujuan dan truk, data XML.

**Fitur 1 · Cek kelengkapan dokumen** (tab **Dokumen Sudah Lengkap?**)
- Pilih pengiriman **SHP-003**.
- Muncul: alur langkah (dokumen diterima → dicek AI → diajukan ke Bea Cukai → rilis → truk), hasil 7 aturan dengan ✓/✗,
  dan kotak merah: kurang **Persetujuan Impor** dan **COO AIFTA**. Bisa membuka isi asli dokumen.
> "ImportExport punya dua agen. Yang pertama, agen pembaca dokumen. Ia mengecek apakah dokumen dagang sudah lengkap dan
> isinya saling cocok, dengan tujuh aturan. Contohnya SHP-003: izin impor dan surat asal barangnya belum ada. Jadi agen
> kami memberi tahu dermaga supaya kapal V002 ditunda dulu. Untuk yang sudah lengkap, agen ini mengajukan laporan impor
> ke Bea Cukai."

**Fitur 2 · AI pembaca dokumen** (tab **Cek Dokumen dengan AI**)
- Contoh invoice sudah terisi → **🔎 Baca dengan AI**. Lalu tempel teks packing list di bawah → **🔎 Baca dengan AI**.
- Muncul: **INVOICE 97,7%** (nomor invoice, kode HS 8542.31, nilai USD 480.000, jumlah 120.000, asal China), lalu
  **PACKING_LIST 88%** (berat kotor 18.400 kg, B/L OLSU2611003).
> "Saya coba langsung. Ini invoice: AI yakin 97% ini invoice, dan mengambil nomor invoice, kode barang, nilai, dan negara
> asalnya. Saya ganti dengan daftar kemasan: AI mengenalinya dan mengambil berat serta nomor dokumen kapal. Kalau
> teksnya acak, AI akan bilang tidak dikenali, bukan asal menebak."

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

**Fitur 3 · Persetujuan dan truk** (tab **Persetujuan & Truk**)
- Muncul: bagian "Menunggu keputusan kamu" (biasanya kosong), kontrak truk dengan GlobalCargo, dan status laporan impor
  (PIB) ke Bea Cukai.
> "Agen kedua, agen pengadaan. Ia memesan truk ke GlobalCargo lewat penawaran harga, dan kontraknya ada di sini. Kalau
> barang berisiko telat, ia bisa mengusulkan truk ekspres. Biaya tambahan sampai 50 juta boleh ia setujui sendiri. Di
> atas itu, usulannya muncul di kotak ini dan Trade Officer yang memutuskan. Hari ini tidak ada yang melewati batas,
> jadi kotaknya kosong. Kalau penawaran truk terlalu mahal, saya juga bisa minta penawaran ulang dari sini."

**Fitur 4 · Data dalam format XML** (tab **Untuk Teknisi** → **Data mentah API (XML)**)
> "Satu hal yang unik: sistem kami mengirim data dalam format XML berbahasa Indonesia, beda dari perusahaan lain. Berkat
> penerjemah di Control Center, semuanya tetap bisa dibandingkan. Iko, silakan."

---

### Demo 6 · Iko · 🛃 Customs (8505) · 2:30

**Agen:** pencocok data (`verification_agent`), penilai risiko (`risk_agent`), dan **petugas manusia**. **Fitur yang
ditunjukkan:** antrian petugas dengan penjelasan AI, keputusan petugas, cek silang dan "apa yang mengubah jalur" di web
app, riwayat keputusan.

**Persiapan fitur:** Control Center → **Jalankan Skenario** → **S0 - Kondisi normal**, Strategi **Kerja sama
ekosistem**, Proxy petugas **OFF** → **▶️ Reset & jalankan skenario**, tunggu ±20 detik sampai DONE.

**Fitur 1 · Antrian petugas dengan penjelasan AI** (tab **Antrian Petugas**)
- Muncul: **5 deklarasi** menunggu: SHP-001 KUNING, SHP-002 HIJAU, SHP-004 HIJAU, SHP-005 KUNING, **SHP-006 MERAH**.
  Setiap kartu punya warna jalur, alasan AI, dan garis waktu tunggu dibanding target.
> "Bea Cukai punya dua agen, dan dua-duanya tidak boleh memutuskan. Supaya terlihat, saya matikan petugas otomatis dan
> menjalankan hari normal. Sekarang lima kiriman menunggu saya. Agen penilai risiko sudah memberi saran jalur dan
> alasannya. Yang paling atas paling mendesak."

**Fitur 2 · Keputusan petugas yang wajib beralasan** (kartu **SHP-006**, lalu **SHP-002**)
- SHP-006: alasan AI *"nilai pabean 29% dari nilai referensi"* dan *"skor anomali persentil 97%"*. Klik **⏸️ Tahan**
  tanpa catatan → muncul **"Isi alasan dulu sebelum memilih Tahan."** Isi `Nilai pabean hanya 29% dari referensi, perlu
  pemeriksaan fisik` → **⏸️ Tahan**.
- SHP-002 (HIJAU) → **✅ Setujui**.
> "SHP-006 disarankan merah: nilainya cuma 29% dari harga wajar, dan polanya sangat tidak biasa dibanding ribuan kiriman
> lain. Kalau saya tahan tanpa alasan, sistem menolak; petugas wajib menulis alasan. Kalau mau merilis yang merah pun
> harus mencentang konfirmasi pemeriksaan fisik. Saya tulis alasannya, lalu tahan.
> SHP-002 hijau dan cocok dengan data kapal, jadi saya setujui. Begitu saya klik, dermaga dan importir langsung
> dikabari, dan truk otomatis dijadwalkan."

**Fitur 3 · Cek silang dan "apa yang mengubah jalur"** (web app petugas `http://127.0.0.1:8005/ui/` → kartu SHP-006)
- Muncul: alur langkah deklarasi, perbandingan per kolom dari 3 sumber (laporan importir, dokumen asli hasil AI
  ImportExport, manifest OceanLine), bagian "Apa yang mengubah jalur?", dan tenggat dari jadwal bongkar kapal.
> "Ini aplikasi khusus petugas. Agen pencocok data membandingkan tiga sumber sekaligus: laporan importir, dokumen asli
> yang dibaca AI ImportExport, dan daftar muatan dari OceanLine. Di bagian ini AI juga menjelaskan apa yang harus berubah
> supaya jalurnya turun. Untuk SHP-006, kalau nilai yang dilaporkan minimal USD 252.000, jalurnya turun dari merah ke
> kuning. Jadi petugas tahu persis apa yang perlu ditanyakan ke importir."

**Fitur 4 · Riwayat keputusan dan belajar dari petugas** (tab **Riwayat Keputusan**, opsional tab **Agen & Pesan**)
- Muncul: keputusan tadi, berdampingan dengan saran AI saat itu, ditandai mengikuti atau menolak saran AI. Di Agen &
  Pesan terlihat permintaan dokumen otomatis ke ImportExport untuk SHP-005.
> "Semua keputusan saya tercatat di sini, berdampingan dengan saran AI-nya, termasuk apakah saya mengikuti saran itu
> atau tidak. Catatan ini tidak bisa diubah diam-diam. Dari catatan ini AI juga bisa mengusulkan perbaikan ambang, tapi
> perubahan aturan tetap harus disetujui petugas. Dan kalau dokumen kurang meyakinkan, seperti SHP-005, agen kami
> otomatis meminta dokumen tambahan ke ImportExport.
> Itulah satu hari dari awal sampai akhir. Amel akan menunjukkan hasil pengujian lengkapnya."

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
