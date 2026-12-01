# 🎤 Skrip Presentasi — Agentic Port, Cargo & Customs Ecosystem

**Kelompok 1 · Case Study 10** · berdasarkan `Presentasi_Agentic_Port_Ecosystem.pptx` (28 slide)
Durasi target **±31 menit** (23 menit slide + 8 menit demo), lalu tanya jawab.

> **Cara pakai:** setiap orang tampil **satu kali** dan membawakan **satu blok slide berurutan**, lalu menyerahkan ke
> pembicara berikutnya dan tidak bicara lagi sampai sesi tanya jawab. Teks dalam kotak kutipan (`>`) adalah kalimat
> yang diucapkan; tidak perlu hafal kata per kata, yang penting poin dan angkanya. Angka sudah dicek terhadap
> `results/evaluation_summary.md`, `docs/LAPORAN.md`, dan kode di `main`.

---

## 1. Urutan pembicara

| Urutan | Pembicara | Slide | Isi blok | Durasi |
|---|---|---|---|---|
| 1 | **Amar** | 1–5 | Pembukaan, agenda, ringkasan, masalah bisnis, lima perusahaan | 4 mnt |
| 2 | **Jovi** | 6–9 | Heterogenitas, arsitektur global, siklus agen, A2A & MCP | 3¾ mnt |
| 3 | **Iko** | 10–14 | Tiga alur sistem, peta model AI, prediksi ETA | 4 mnt |
| 4 | **Adit** | 15–19 | MIP dermaga, rute truk, NLP dokumen, risiko Bea Cukai, negosiasi | 5¼ mnt |
| 5 | **Syakirah** | 20–22 | Objektif global J, schema mapping, **demo live** | 9½ mnt |
| 6 | **Amel** | 23–28 | Evaluasi, pelajaran, testing, keterbatasan, kesimpulan, buka tanya jawab | 4½ mnt |

**Laptop & clicker:** Syakirah memegang laptop demo dan menyiapkannya selama blok Adit. Clicker berpindah tangan di
setiap serah-terima; pembicara berikutnya sebaiknya sudah berdiri di dekat pembicara sekarang.

---

## 2. Skrip per blok

### Blok 1 · Amar · slide 1–5 · 4 menit

**Slide 1 · Judul** · 0:45
> "Selamat pagi/siang, Bapak/Ibu dosen dan teman-teman. Kami Kelompok 1, dengan studi kasus nomor 10:
> *International Port, Shipping and Customs Ecosystem*. Judul proyek kami **Agentic Port, Cargo & Customs Ecosystem**.
>
> Singkatnya, kami membangun prototipe ekosistem multi-agen yang menghubungkan lima organisasi pelabuhan: pelayaran,
> terminal, logistik darat, importir, dan Bea Cukai. Masing-masing punya server, database, format data, dan aturan
> sendiri. Kami ingin menunjukkan bahwa ketika agen-agen ini berunding dan mengejar tujuan bersama, biaya dan
> keterlambatan turun, tanpa pernah melanggar aturan bahwa rilis barang impor harus diputuskan manusia."

**Slide 2 · Alur presentasi** · 0:15
> "Presentasi kami terdiri dari tujuh bagian: masalah bisnis, arsitektur, alur sistem, model AI, demo langsung,
> evaluasi, dan penutup. Totalnya sekitar tiga puluh menit."

**Slide 3 · Tiga hal yang kami buktikan** · 0:45
> "Ada tiga hal yang ingin kami buktikan.
> **Pertama**, heterogen sungguhan: lima perusahaan ditambah satu Global Control Center, enam server terpisah,
> database sendiri-sendiri, dan lima format API yang berbeda.
> **Kedua**, kerja sama menang: skor objektif global J rata-rata **21% lebih baik** dibanding jadwal statis pada
> skenario gangguan, dan **28,1% lebih baik** dibanding tiap perusahaan mengoptimasi dirinya sendiri.
> **Ketiga**, aman dan patuh: **nol** rilis barang tanpa persetujuan petugas di seluruh 27 run evaluasi.
> AI Bea Cukai hanya merekomendasikan, petugaslah yang memutuskan."

**Slide 4 · Hari kacau di Pelabuhan Nusa Raya** · 1:15
> "Bayangkan satu hari di Pelabuhan Nusa Raya, pelabuhan fiktif kami. Ada empat masalah sekaligus.
> Kapal **V001 terlambat sekitar 4 jam** karena badai, padahal dermaga B1 sudah dialokasikan untuknya dan kapal V002
> dijadwalkan berikutnya.
> **Dokumen V002 belum lengkap**: pengiriman SHP-003 kurang Persetujuan Impor dan sertifikat asal AIFTA, sehingga
> kapalnya berstatus pending.
> Ada **deklarasi berisiko tinggi**: SHP-006 dideklarasikan hanya **29%** dari nilai referensinya, indikasi
> undervaluation.
> Dan **armada truk terbatas**, padahal kontainer harus tiba di gudang importir sebelum batas waktu produksi.
>
> Tujuannya: mengurangi waktu kontainer menumpuk, biaya keterlambatan, dan bentrok fasilitas, **tanpa mengabaikan
> regulasi**. Kami juga menguji gangguan tambahan: crane rusak, tol banjir, truk ditarik, dan nota intelijen Bea Cukai."

**Slide 5 · Lima perusahaan, lima tujuan** · 1:00
> "Ini kelima perusahaannya, plus Control Center. Perhatikan bahwa **tujuan lokal mereka saling bertabrakan**.
> **OceanLine**, perusahaan pelayaran, ingin kapalnya tidak menunggu dan tidak telat berangkat; AI-nya Gradient
> Boosting untuk prediksi jam tiba.
> **SmartPort**, terminal, ingin dermaga optimal dan biaya crane minim, memakai Mixed-Integer Programming.
> **GlobalCargo**, perusahaan truk, ingin truk efisien dan janji waktu terpenuhi, memakai VRPTW dan Dijkstra.
> **ImportExport**, importir, ingin barang tiba sebelum batas produksi, memakai NLP dokumen.
> **Customs**, Bea Cukai, ingin patuh tanpa menghambat arus barang, memakai Isolation Forest dengan petugas manusia.
> **Global Control Center** memperhatikan kinerja seluruh ekosistem lewat skor J.
> Setiap perusahaan kami modelkan sebagai E_i: pengguna, modul, data lokal, agen, protokol, dan governance."

> **→ serahkan ke Jovi:** "Lalu bagaimana lima sistem yang tujuannya bertabrakan ini bisa saling bicara?
> Jovi akan menjelaskan arsitekturnya."

---

### Blok 2 · Jovi · slide 6–9 · 3¾ menit

**Slide 6 · Heterogen di lebih dari lima dimensi** · 0:45
> "Terima kasih, Amar. Kami sengaja membuat sistemnya berbeda-beda, seperti di dunia nyata di mana tiap perusahaan
> punya sistem warisan. Model datanya ada yang dokumen JSON, ada yang relasional, Customs pakai audit hash-chain.
> Penamaannya camelCase, snake_case, PascalCase, bahkan bahasa Indonesia. Format API-nya JSON, envelope
> `{Status, Data}`, dan **XML**. Format waktunya lima macam: UTC, WIB, Unix epoch, dd/mm/yyyy, dan ISO +07:00.
> Kebijakan keputusannya juga beda-beda, dan untuk Customs, AI hanya boleh merekomendasikan."

**Slide 7 · Arsitektur global** · 1:15
> "Arsitekturnya terdiri dari **enam server FastAPI** dan **enam dashboard Streamlit**. Lima server perusahaan di port
> 8001 sampai 8005, masing-masing dengan database SQLite sendiri. Di tengah ada **Global Agentic Control Center** di
> port 8000.
> Yang penting: **Control Center tidak pernah membaca database perusahaan.** Ia hanya menjadi message bus untuk pesan
> antar-agen, registry agen, mediator saat negosiasi buntu, dan pencatat jejak keputusan serta KPI. Gangguan dari
> lingkungan, seperti cuaca, crane, jalan, truk, dan intelijen, masuk sebagai event ke agen yang relevan.
> Setiap dashboard dipakai oleh **satu peran** sesuai tugasnya, misalnya Ecosystem Admin di Control Center dan
> Customs Officer di Bea Cukai."
>
> *(Catatan: slide masih menulis "login per role". Sistemnya sekarang satu peran per dashboard, jadi ucapkan seperti di atas.)*

**Slide 8 · Siklus kerja setiap agen** · 0:45
> "Ada **13 agen perusahaan dan 1 koordinator global**, semuanya mengikuti siklus yang sama.
> **Perceive**: menerima pesan atau event, misalnya kabar cuaca. **Reason**: memakai model ML, optimasi, atau aturan,
> misalnya MIP menghitung opsi jadwal dermaga. **Decide**: keputusan dicatat di audit lokal dan dikirim ke Control
> Center sebagai jejak keputusan. **Act**: mengirim pesan ke agen lain atau mengubah data lokal.
> Audit lokalnya memakai hash-chain: setiap entri menyimpan hash entri sebelumnya, jadi perubahan diam-diam bisa
> terdeteksi."

**Slide 9 · Komunikasi A2A dan MCP** · 1:00
> "Agen berkomunikasi dengan pesan bergaya **A2A**. Ini contohnya: SmartPort mengirim `PROPOSE` ke OceanLine dalam
> percakapan negosiasi dermaga, ronde 1 dari maksimal 3. Setiap pesan punya tipe, seperti INFORM, REQUEST, CFP,
> PROPOSE, COUNTER_PROPOSE, ACCEPT, CONFIRM, sampai MEDIATION_REQUEST.
> Setiap server juga mempublikasikan **Agent Card** berisi nama, alamat, dan kemampuan agennya.
> Untuk akses data, kami memakai gaya **MCP**: Customs boleh memanggil tool `get_manifest` milik OceanLine, sedangkan
> GlobalCargo yang memanggil tool yang sama **ditolak dengan 403** oleh governance.
> Kami tegaskan: ini kontrak JSON yang terinspirasi A2A dan MCP, bukan implementasi spesifikasi penuh."

> **→ serahkan ke Iko:** "Sekarang mari lihat bagaimana pesan-pesan ini mengalir dalam satu hari operasi.
> Iko akan menjelaskannya."

---

### Blok 3 · Iko · slide 10–14 · 4 menit

**Slide 10 · Alur 1, hari normal** · 0:45
> "Terima kasih, Jovi. Ini alur hari normal. Semua pesan lewat message bus Control Center secara berurutan dan
> tercatat. Dimulai dari awal hari, OceanLine memprediksi jam tiba dan mengirim manifest, SmartPort menyusun jadwal
> dermaga dengan MIP dan mengabarkan kapan kontainer siap, ImportExport mengajukan deklarasi dan memberi tahu bahwa
> V002 masih pending, lalu meminta penawaran truk ke GlobalCargo. Di Bea Cukai, AI menilai risiko dan **petugas
> memutuskan**; setelah rilis, truk dijadwalkan."

**Slide 11 · Alur 2, V001 terlambat 4 jam** · 0:45
> "Ketika badai datang pukul 01:00, agen OceanLine memprediksi V001 terlambat **4,1 jam** dan mengirim peringatan.
> SmartPort langsung menghitung ulang dengan MIP dan menemukan tiga opsi, menawarkan opsi A, dibalas OceanLine dengan
> opsi C, dan di ronde kedua sepakat di opsi C. Setelah itu kabar kontainer siap diperbarui dan GlobalCargo
> menjadwal ulang truk. **Semua ini terjadi tanpa perintah manusia**: agen mendeteksi gangguan sendiri, berunding,
> lalu menyesuaikan rencana."

**Slide 12 · Alur 3, keputusan Bea Cukai** · 1:00
> "Untuk Bea Cukai, prinsipnya jelas: **AI hanya merekomendasikan.**
> ImportExport menyusun deklarasi dari dokumen, AI Customs menghitung skor risiko dengan Isolation Forest dan aturan
> kebijakan P1 sampai P9, lalu merekomendasikan jalur **hijau, kuning, atau merah** beserta alasannya. **Petugas** yang
> memutuskan: setujui, tahan, atau tolak. Setelah rilis, SmartPort dan GlobalCargo menjadwal ulang.
> Hasilnya **nol rilis tanpa persetujuan petugas** di 27 run. Hanya peran **Customs Officer** yang boleh memutuskan,
> peran lain ditolak dengan HTTP 403, dan setiap keputusan tercatat di audit hash-chain. Untuk evaluasi otomatis
> kami memakai petugas simulasi, tapi keputusannya ditandai sebagai keputusan manusia tersimulasi."
>
> *(Catatan: slide masih menulis "Customs Officer / Supervisor". Peran Supervisor sudah dihapus; ucapkan "hanya Customs Officer".)*

**Slide 13 · Kecerdasan di setiap perusahaan** · 0:30
> "Di balik alur tadi ada **3 model ML**, **3 algoritma optimasi**, dan **3 mekanisme negosiasi**, ditambah rule
> engine di setiap perusahaan. Saya mulai dari yang memicu semuanya: prediksi jam tiba kapal."

**Slide 14 · Prediksi keterlambatan ETA** · 1:00
> "OceanLine memakai **Gradient Boosting** dengan 800 pohon, dilatih pada 6.000 data pelayaran sintetis. Rata-rata
> galatnya **0,246 jam**, sekitar 15 menit, dengan R² **0,977** pada data uji. Fitur terpenting adalah **gelombang**,
> lalu angin, jarak tersisa, dan arus.
> Pada skenario badai, dengan jarak 126 mil laut, angin 35 knot, dan gelombang 3,6 meter, model memprediksi
> keterlambatan **4,1 jam**, dengan rentang 3,2 sampai 4,2 jam. Jadi ETA V001 bergeser dari 08:00 menjadi 12:00."

> **→ serahkan ke Adit:** "Prediksi ini yang memicu terminal, truk, importir, dan Bea Cukai bereaksi.
> Adit akan menjelaskan model AI di masing-masing perusahaan itu."

---

### Blok 4 · Adit · slide 15–19 · 5¼ menit

**Slide 15 · Alokasi dermaga dengan MIP** · 1:00
> "Terima kasih, Iko. Mulai dari SmartPort, yang memakai **Mixed-Integer Programming** dengan slot 30 menit dan
> horizon 48 jam, diselesaikan dengan SciPy (HiGHS). Kendalanya: tiap kapal tepat satu slot mulai, satu dermaga hanya
> untuk satu kapal per slot, ukuran kapal harus muat di dermaga, dan kapal yang sudah sandar tidak dipindah.
> Ukurannya sekitar **960 variabel** dan **339 kendala**, dan selesai dalam **±0,2 detik**.
> Biayanya: kapal menunggu Rp12 juta per jam, atau Rp6 juta kalau diberi tahu minimal 6 jam sebelumnya, telat
> berangkat Rp10 juta per jam, plus biaya crane. Mode kerja sama memakai biaya seluruh ekosistem, mode lokal hanya
> biaya SmartPort, dan mode tanpa reaksi hanya antre biasa."

**Slide 16 · Rute dan jadwal truk** · 1:00
> "Setelah jadwal dermaga berubah, truk menyesuaikan. GlobalCargo memakai **Dijkstra** untuk rute dan **VRPTW
> multi-trip** dengan local search untuk jadwal truk. Satu kontainer adalah satu pekerjaan, dengan jam siap dari bongkar
> dan rilis Bea Cukai, serta batas waktu dari gudang importir.
> Contohnya, saat banjir menutup tol Bekasi–Cikarang, Dijkstra memindahkan rute ke arteri Kalimalang, dari **84 menjadi
> 156 menit**. Dalam mode kerja sama, kontainer diurutkan berdasarkan prioritas importir, jadi yang dendanya paling
> besar didahulukan. Truk ekspres dari subkon hanya ditawarkan kalau simulasi menunjukkan memang lebih cepat."

**Slide 17 · Document intelligence** · 1:00
> "Di ImportExport, AI membaca dokumen perdagangan seperti invoice, packing list, B/L, sertifikat asal, dan izin impor,
> termasuk yang ada derau hasil scan.
> Jenis dokumen diklasifikasi dengan **TF-IDF dan Logistic Regression**, akurasinya **97,8%** pada 180 dokumen uji.
> Isinya diekstraksi, misalnya kode HS, nilai, berat, dan nomor B/L, lalu dicek dengan **aturan R1 sampai R7**.
> Contohnya, SHP-003 dinyatakan **belum lengkap** karena kurang Persetujuan Impor dan sertifikat asal, sehingga SmartPort
> diberi tahu dan V002 berstatus pending. SHP-005 lengkap, dengan selisih berat 0,8% yang masih dalam toleransi."

**Slide 18 · Skor risiko yang bisa dijelaskan** · 1:00
> "Dokumen yang lengkap lalu dinilai risikonya oleh Bea Cukai dengan **Isolation Forest**, model deteksi anomali,
> digabung aturan kebijakan P1 sampai P9. Hasilnya bukan hanya skor, tapi **rekomendasi jalur beserta alasannya**.
> ROC-AUC-nya **0,927**, recall untuk jalur kuning dan merah **89,7%**, dan precision jalur merah **98,4%**.
> Contohnya, SHP-006 direkomendasikan **merah** karena nilainya hanya 29% dari referensi, sedangkan SHP-002 hijau karena
> tidak ada aturan yang terpicu. Fiturnya antara lain rasio nilai terhadap referensi HS, risiko negara asal, skor
> importir, dan konsistensi dokumen."

**Slide 19 · Negosiasi dermaga dan mediasi** · 1:15
> "Terakhir, bagaimana SmartPort dan OceanLine sepakat. Mereka bernegosiasi dengan **alternating offers**, maksimal
> 3 ronde. Di ronde 1 SmartPort menawarkan opsi A, yang paling menguntungkan bagi terminal. OceanLine menghitung
> kerugiannya: 37,7 juta untuk A, hanya 15 juta untuk C, jadi ia membalas dengan **opsi C**, yaitu menambah satu mobile
> crane. Di ronde 2 batas konsesi SmartPort turun, C masih di atas batas ruginya, jadi **disepakati**.
> Menariknya, opsi C juga **terbaik untuk seluruh ekosistem**: skor 209,6 dibanding 217,0.
> Kalau buntu, seperti di skenario S8, SmartPort meminta mediasi. Control Center meminta nilai utilitas kedua pihak
> secara privat dan memilih opsi dengan **Nash bargaining**, dan hasilnya tetap opsi C. Untuk truk, ImportExport dan
> GlobalCargo memakai **Contract Net**: minta penawaran, menawarkan, menerima."

> **→ serahkan ke Syakirah:** "Agar semua keputusan ini bisa dibandingkan dan dilihat langsung, Syakirah akan
> menjelaskan ukuran bersamanya, lalu memandu demo."

---

### Blok 5 · Syakirah · slide 20–22 · 9½ menit (termasuk demo)

**Slide 20 · Objektif global J** · 0:45
> "Terima kasih, Adit. Ukuran bersamanya adalah **J**, makin kecil makin baik. J menggabungkan empat hal: **biaya**
> dengan bobot 0,4, **waktu** tunggu kapal dan kontainer menumpuk dengan bobot 0,3, **risiko** dengan bobot 0,2, dan
> dikurangi **kualitas**, yaitu rasio kontainer tepat waktu, dengan bobot 0,1. Pembaginya adalah nilai kondisi normal,
> jadi tiap suku bernilai sekitar 1. Utilitas tiap perusahaan tetap dihitung, dan setiap kesepakatan harus tetap di
> atas batas minimum masing-masing perusahaan."

**Slide 21 · Schema mapping** · 0:45
> "Agar J bisa dihitung dari lima format yang berbeda, kami memakai `schema_mapping.py`: satu adapter per perusahaan
> yang menerjemahkan format asli ke satu model kanonik, yaitu waktu dalam jam sejak awal simulasi, nama snake_case, dan
> uang dalam juta rupiah. Contohnya, `predictedEtaUtc` dari OceanLine menjadi `eta_h = 12.0`, dan status `RILIS` dalam
> XML ImportExport menjadi `customs_status = RELEASED`. Dengan begitu Control Center bisa membandingkan semuanya tanpa
> membuka database mereka. Cukup teorinya; sekarang kita lihat langsung."

**Slide 22 · Demo live** · 8:00 → lihat **bagian 3**. Seluruh demo dibawakan Syakirah.

> **→ serahkan ke Amel:** "Itu hasil untuk satu skenario. Bagaimana di seluruh 27 run? Amel akan menjelaskan
> evaluasinya dan menutup presentasi kami."

---

### Blok 6 · Amel · slide 23–28 · 4½ menit

**Slide 23 · 27 run evaluasi** · 0:30
> "Terima kasih, Syakirah. Untuk evaluasi, kami menjalankan **9 skenario dikali 3 strategi, total 27 run**, sebagai
> simulasi multi-agen sungguhan lewat HTTP. Skenarionya dari kondisi normal, badai, dokumen susulan, crane rusak, banjir,
> truk ditarik, nota intelijen, gabungan semuanya, sampai negosiasi alot. Tiga strateginya: **jadwal tetap**, **tiap
> perusahaan atur sendiri**, dan **kerja sama ekosistem**."

**Slide 24 · Collaborative selalu terbaik atau seri** · 0:45
> "Hasilnya: kerja sama **selalu terbaik atau seri** di semua skenario. Dibanding jadwal tetap, rata-rata **21% lebih
> baik** pada skenario gangguan. Dibanding tiap perusahaan atur sendiri, **28,1% lebih baik** di sembilan skenario.
> Dan **nol pelanggaran kepatuhan** di 27 run."

**Slide 25 · Apa yang kami pelajari** · 1:00
> "Ada empat pelajaran.
> **Optimasi lokal saja tidak cukup**: bahkan di kondisi normal, keputusan egois SmartPort dan GlobalCargo menimbulkan
> denda importir **Rp75,7 juta**.
> **Jadwal statis rapuh**: di S6, saat Bea Cukai menahan barang, urutan truk yang beku membuat denda **Rp281,5 juta**;
> dengan kerja sama, jadwal diatur ulang dan dendanya **nol**.
> **Mediasi menjaga kualitas**: di S8 negosiasi buntu 3 ronde, dan Control Center tetap memilih opsi C.
> Dan kami jujur soal **trade-off**: di S7, persentase tepat waktu kerja sama 67,4%, sedikit di bawah atur sendiri
> 71,7%, tapi denda tertimbangnya **enam kali lebih kecil**: 85,4 dibanding 504,3 juta."

**Slide 26 · Pengujian dan tata kelola** · 0:45
> "Semua ini kami uji secara otomatis. Ada **18 test, semuanya lulus**: 12 unit test algoritma tanpa server, seperti MIP
> tidak tumpang tindih, Dijkstra memutar rute, dan akurasi NLP, serta 6 test integrasi lintas server, termasuk
> governance 403/401, mediasi S8, keputusan manusia di Bea Cukai, dan proteksi endpoint Control Center.
> Tata kelola AI-nya mengikuti **NIST AI RMF**: Govern lewat `governance.json` dan peran, Map lewat batasan AI di setiap
> perusahaan, Measure lewat metrik model dan KPI, dan Manage lewat human-in-the-loop dan audit hash-chain."

**Slide 27 · Keterbatasan dan pengembangan** · 0:45
> "Kami juga jujur tentang apa yang belum dibuktikan. Datanya **sintetis**, jadi KPI menggambarkan perilaku sistem, bukan
> kinerja pelabuhan nyata. Simulasinya berbasis rencana, bukan eksekusi fisik detik demi detik. A2A dan MCP hanya
> sebagian konsepnya. Dan API key-nya statis untuk demo; produksi butuh OAuth2 atau mTLS.
> Ke depan, kami ingin memakai LLM untuk penjelasan keputusan dan membaca dokumen tak terstruktur, reinforcement
> learning untuk strategi negosiasi, optimasi terintegrasi dermaga–lapangan–truk, serta data AIS nyata."

**Slide 28 · Kesimpulan** · 0:45
> "Sebagai kesimpulan, ada tiga hal.
> **Satu**, agen dari perusahaan yang sangat berbeda bisa berkoordinasi tanpa membuka database masing-masing.
> **Dua**, kerja sama lewat negosiasi dan objektif global lebih baik: 21% dibanding jadwal tetap, 28% dibanding optimasi
> lokal.
> **Tiga**, otonomi tiap perusahaan tetap terjaga, dan keputusan kepabeanan tetap di tangan manusia.
> Semua perusahaan di sini fiktif dan datanya sintetis. Terima kasih. Kami persilakan Bapak/Ibu untuk bertanya."

---

## 3. Skrip demo (slide 22) · Syakirah · 8 menit

**Persiapan:** 30 menit sebelum tampil, Syakirah menjalankan `python run_all.py --open` dari folder proyek di branch
`main`, menunggu 12 proses menyala, login di keenam dashboard, menjalankan S1 sekali sebagai pemanasan, lalu menyusun
6 tab browser berurutan 8500–8505. Zoom browser 110–125%. Siapkan `docs/screenshots/` sebagai cadangan.

| # | Lakukan di layar | Ucapkan | Waktu |
|---|---|---|---|
| 1 | Buka ImportExport (8504) → tab **Untuk Teknisi** → data mentah XML. Lalu GlobalCargo (8503) sekilas. | "Setiap perusahaan punya UI dan format data sendiri. Ini ImportExport: API-nya XML berbahasa Indonesia. Bandingkan dengan GlobalCargo yang memakai envelope Status-Data dan waktu epoch." | 0:45 |
| 2 | Control Center (8500) → tab **Jalankan Skenario** → pilih **S1 – Cuaca buruk**, strategi **Kerja sama ekosistem**, jeda **0,4 dtk**, proxy petugas **ON** → **▶️ Reset & jalankan skenario**. Nyalakan perbarui otomatis di panel kiri. | "Kita suntikkan gangguan: badai membuat kapal V001 telat 4 jam. Kita pilih cara kerja sama." | 0:30 |
| 3 | Tab **Percakapan Agen**, biarkan diagram bergerak. | "Lihat pesan yang mengalir: OceanLine memberi peringatan, SmartPort menawarkan, OceanLine menawar balik, lalu SmartPort mengonfirmasi, dan truk dijadwal ulang. Tidak ada yang menyuruh mereka berunding; mereka bereaksi sendiri terhadap ETA yang baru." | 1:30 |
| 4 | Tab **Tawar-menawar**. | "Ini negosiasi tadi: opsi A ditawarkan, dibalas opsi C dengan crane tambahan, dan SmartPort setuju di ronde 2." | 0:45 |
| 5 | Tab **Jejak Keputusan AI** → buka satu keputusan SmartPort. | "Setiap keputusan bisa ditelusuri: apa yang dilihat agen, bagaimana ia menimbang biaya tiap opsi, dan apa yang diputuskan." | 0:45 |
| 6 | SmartPort (8502) → tab **Jadwal Berubah Apa?**, lalu GlobalCargo (8503) → tab **Jadwal Truk**, lalu OceanLine (8501) → tab **Kapan Tiba?**. | "Di dashboard masing-masing perusahaan perubahannya juga terlihat: jadwal dermaga sebelum dan sesudah, V001 mendapat crane tambahan dan tidak telat berangkat, truk otomatis dijadwal ulang, dan di OceanLine ini prediksi jam tiba yang memicu semuanya." | 1:15 |
| 7 | Control Center → **Jalankan Skenario** → matikan **proxy petugas** → jalankan **S0**. Buka Customs (8505) → tab **Antrian Petugas**, atau web app `http://127.0.0.1:8005/ui/`. Tahan **SHP-006** (isi alasan), setujui **SHP-002**. | "Sekarang tanpa petugas simulasi, deklarasi menunggu keputusan manusia. SHP-006 direkomendasikan merah karena nilainya hanya 29% dari referensi. Kalau ditahan tanpa alasan, sistem meminta alasannya. Saya setujui SHP-002 yang hijau, dan keputusan ini langsung memicu rilis dan penjadwalan ulang truk." | 2:00 |
| 8 | Control Center → tab **Hasil & Evaluasi**. | "Inilah hasilnya untuk satu skenario." Lalu serahkan ke Amel. | 0:30 |

**Kalau demo macet:** jelaskan dari screenshot di `docs/screenshots/` sambil menekan **Reset & jalankan skenario**
sekali lagi. Kalau tetap macet, langsung serahkan ke Amel untuk slide 23.

**Kalau waktu tinggal 15 menit:** demo cukup langkah 2, 3, 4, dan 7; slide 13, 20, dan 21 cukup dua kalimat; slide
23–25 cukup slide 24.

---

## 4. Tanya jawab

Setelah slide 28, semua anggota boleh menjawab sesuai bidang dashboard yang dipegang. Amel sebagai penutup
mempersilakan pertanyaan dan menunjuk siapa yang menjawab.

| Topik pertanyaan | Menjawab | Pegangan |
|---|---|---|
| Prediksi ETA, AIS, data kapal | Amel | MAE 0,246 jam, R² 0,977, fitur gelombang terpenting |
| MIP, dermaga, negosiasi, mediasi | Jovi | 960 variabel, 339 kendala, 0,2 detik; opsi C juga terbaik global |
| Rute, VRPTW, truk ekspres | Amar | Dijkstra 84 → 156 menit, urutan berdasarkan prioritas importir |
| NLP dokumen, schema mapping | Adit | Akurasi 97,8%, aturan R1–R7 |
| Bea Cukai, risiko, human-in-the-loop, governance | Iko | ROC-AUC 0,927, hanya Customs Officer, nol rilis tanpa petugas |
| Arsitektur, A2A/MCP, objektif J, evaluasi umum | Syakirah | Control Center tidak membaca database perusahaan; 21% dan 28,1% |

**Pertanyaan yang kemungkinan muncul:**
- *"Datanya sintetis, jadi angkanya berarti apa?"* → angka menunjukkan perilaku sistem dibanding strategi lain pada
  kondisi yang sama, bukan kinerja pelabuhan nyata; seed 42 jadi bisa direproduksi.
- *"Apakah ini benar-benar A2A/MCP?"* → kontrak JSON yang mengadopsi konsep intinya: Agent Card, pesan bertipe,
  percakapan, dan tools/call JSON-RPC; bukan spesifikasi penuh.
- *"Kalau 0 rilis tanpa petugas, bukankah di evaluasi ada petugas simulasi?"* → ya, untuk evaluasi otomatis dipakai
  petugas simulasi yang ditandai `is_simulated_human = 1`; di demo tadi petugas sungguhan yang memutuskan, dan server
  menolak keputusan dari peran selain Customs Officer.
- *"Kenapa strategi lokal lebih buruk bahkan di kondisi normal?"* → karena prioritas importir tidak dibagikan, sehingga
  truk dijadwalkan tanpa tahu kontainer mana yang paling mahal kalau terlambat.

---

## 5. Hal di slide yang sebaiknya diperbaiki sebelum tampil

| Slide | Tertulis | Seharusnya (sesuai sistem di `main`) |
|---|---|---|
| 7 | "Streamlit 8500–8505, login per role" | "login satu peran per dashboard" |
| 12 | "Role selain Customs Officer / Supervisor ditolak (HTTP 403)" | "Role selain Customs Officer ditolak (HTTP 403)" |
| 22 | Nama tab lama (Komunikasi Agen, Negosiasi, Decision Trace, KPI & Evaluasi) | Nama tab baru: Percakapan Agen, Tawar-menawar, Jejak Keputusan AI, Hasil & Evaluasi |
