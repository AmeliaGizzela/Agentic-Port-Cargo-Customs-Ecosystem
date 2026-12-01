# 🎤 Skrip Presentasi — Agentic Port, Cargo & Customs Ecosystem

**Kelompok 1 · Case Study 10** · berdasarkan `Presentasi_Agentic_Port_Ecosystem.pptx` (28 slide)
Durasi target **±35 menit** (23 menit slide + 12½ menit demo), lalu tanya jawab.

> **Cara pakai:** presentasi terdiri dari dua putaran.
> **Putaran slide:** setiap orang tampil **satu kali** dengan **satu blok slide berurutan**, lalu menyerahkan ke
> pembicara berikutnya.
> **Putaran demo (slide 22):** setiap orang mendemokan **agen dan dashboard miliknya sendiri**, satu kali, mengikuti
> urutan kejadian di skenario.
> Teks dalam kotak kutipan (`>`) adalah kalimat yang diucapkan. Kalimatnya sengaja dibuat seperti orang bercerita,
> bukan membaca laporan: istilah teknis selalu dijelaskan dulu dengan bahasa sehari-hari, baru disebut namanya.
> Tidak perlu hafal kata per kata. Angka sudah dicek terhadap `results/evaluation_summary.md`, `docs/LAPORAN.md`, dan
> kode di `main`.

---

## 1. Urutan pembicara

**Putaran slide**

| Urutan | Pembicara | Slide | Isi blok | Durasi |
|---|---|---|---|---|
| 1 | **Amar** | 1–5 | Pembukaan, agenda, ringkasan, masalah bisnis, lima perusahaan | 4 mnt |
| 2 | **Jovi** | 6–9 | Sistem yang berbeda-beda, arsitektur, cara kerja agen, cara agen berkirim pesan | 3¾ mnt |
| 3 | **Iko** | 10–14 | Tiga alur cerita, peta AI, prediksi jam tiba kapal | 4 mnt |
| 4 | **Adit** | 15–19 | AI dermaga, truk, dokumen, Bea Cukai, dan tawar-menawar | 5¼ mnt |
| 5 | **Syakirah** | 20–21 | Nilai rapor pelabuhan (J), penerjemah data, lalu membuka demo | 1½ mnt |
| — | **Semua** | 22 | **Demo: tiap orang menunjukkan fitur agennya sendiri** (bagian 3) | 12½ mnt |
| 6 | **Amel** | 23–28 | Hasil uji, pelajaran, pengujian, keterbatasan, kesimpulan, buka tanya jawab | 4½ mnt |

**Putaran demo** (urutan mengikuti alur kejadian, bukan urutan slide)

| Urutan | Pembicara | Agen & dashboard | Durasi |
|---|---|---|---|
| 1 | **Syakirah** | 🌐 Control Center (8500): menjalankan kejadian, percakapan agen, papan skor, jejak keputusan | 2 mnt |
| 2 | **Amel** | 🚢 OceanLine (8501): prediksi jam tiba, simulasi cuaca, peta kapal, ambil alih tawar-menawar | 2 mnt |
| 3 | **Jovi** | ⚓ SmartPort (8502): tawar-menawar, jadwal sebelum/sesudah, simulasi jadwal, kontainer siap | 2 mnt |
| 4 | **Amar** | 🚚 GlobalCargo (8503): jadwal truk, rute tercepat, peringatan dini telat, armada & kontrak | 2 mnt |
| 5 | **Adit** | 📦 ImportExport (8504): cek kelengkapan, AI pembaca dokumen, persetujuan & truk, data XML | 2 mnt |
| 6 | **Iko** | 🛃 Customs (8505): antrian petugas, keputusan beralasan, cek silang & "apa yang mengubah jalur", riwayat | 2½ mnt |

**Laptop & clicker:** satu laptop demo, disiapkan Syakirah selama blok Adit. Saat demo, setiap orang mengambil alih
mouse untuk dashboard-nya sendiri; orang berikutnya sudah berdiri di samping laptop. Clicker slide berpindah tangan di
setiap serah-terima.

---

## 2. Skrip per blok

### Blok 1 · Amar · slide 1–5 · 4 menit

**Slide 1 · Judul** · 0:45
> "Selamat pagi, Bapak/Ibu dan teman-teman. Kami dari Kelompok 1, dan kami mengambil studi kasus nomor 10, tentang
> pelabuhan, pelayaran, dan Bea Cukai.
>
> Coba bayangkan sebuah pelabuhan. Di sana ada perusahaan kapal, pengelola dermaga, perusahaan truk, perusahaan yang
> mengimpor barang, dan Bea Cukai. Masing-masing punya sistem komputer sendiri dan kepentingan sendiri. Kalau ada satu
> masalah, misalnya kapal telat, efeknya merembet ke semua pihak.
>
> Nah, kami membuat **simulasi** di mana setiap perusahaan punya **asisten AI** sendiri, yang kami sebut **agen**. Agen-agen
> ini bisa saling berkabar, saling tawar-menawar, dan menyesuaikan rencana tanpa harus disuruh. Yang ingin kami tunjukkan:
> kalau mereka mau bekerja sama, biaya dan keterlambatan bisa ditekan, dan keputusan penting tetap di tangan manusia."

**Slide 2 · Alur presentasi** · 0:15
> "Urutannya begini: kami ceritakan dulu masalahnya, lalu bagaimana sistemnya dibangun, AI apa saja yang dipakai, lalu
> kami tunjukkan langsung di demo, dan terakhir hasil pengujiannya. Kira-kira tiga puluh menit."

**Slide 3 · Tiga hal yang kami buktikan** · 0:45
> "Kalau harus diringkas, ada tiga hal yang kami buktikan.
> **Pertama**, sistemnya benar-benar terpisah, seperti di dunia nyata: enam server, database sendiri-sendiri, dan format
> data yang berbeda-beda.
> **Kedua**, bekerja sama itu lebih baik. Dibanding rencana yang kaku, hasil keseluruhan pelabuhan rata-rata **21% lebih
> baik**. Dibanding tiap perusahaan memikirkan dirinya sendiri, **28% lebih baik**.
> **Ketiga**, tetap aman. Dari 27 kali percobaan, **tidak ada satu pun** barang impor yang keluar tanpa persetujuan
> petugas Bea Cukai. AI-nya hanya memberi saran."

**Slide 4 · Hari kacau di Pelabuhan Nusa Raya** · 1:15
> "Supaya kebayang, ini contoh satu hari yang kacau di pelabuhan rekaan kami, Pelabuhan Nusa Raya.
> Pertama, ada **badai**, jadi kapal V001 telat sekitar 4 jam. Masalahnya, dermaganya sudah dipesan, dan kapal lain
> sudah antre di belakangnya.
> Kedua, ada **dokumen yang belum lengkap**. Barang kiriman SHP-003 belum punya izin impor dan surat keterangan asal
> barang, jadi kapalnya belum bisa diproses.
> Ketiga, ada **barang yang mencurigakan**. Kiriman SHP-006 dilaporkan nilainya cuma 29% dari harga wajar. Biasanya ini
> tanda ada yang ingin bayar pajak impor lebih murah.
> Keempat, **truknya terbatas**, padahal barangnya harus sampai di pabrik sebelum jam produksi.
> Jadi tujuannya: barang tidak kelamaan menumpuk di pelabuhan, biaya telat ditekan, dan tidak ada rebutan dermaga, tapi
> tetap **patuh aturan**. Selain itu kami juga menguji kejadian lain: crane rusak, jalan tol banjir, truk ditarik untuk
> diperiksa, dan peringatan dari intelijen Bea Cukai."

**Slide 5 · Lima perusahaan, lima tujuan** · 1:00
> "Ini lima perusahaannya, ditambah satu pusat koordinasi. Yang menarik, **keinginan mereka sering bertabrakan**.
> **OceanLine**, perusahaan kapal, ingin kapalnya tidak menunggu lama. AI-nya memperkirakan kapan kapal tiba.
> **SmartPort**, pengelola dermaga, ingin dermaganya terpakai efisien dan tidak banyak bayar lembur crane. AI-nya
> menghitung jadwal sandar terbaik.
> **GlobalCargo**, perusahaan truk, ingin truknya efisien dan janji antar terpenuhi. AI-nya mencari rute dan jadwal truk.
> **ImportExport**, pemilik barang, ingin barangnya sampai sebelum pabrik butuh. AI-nya membaca dokumen.
> **Bea Cukai** ingin semua patuh aturan tanpa menghambat barang. AI-nya menilai mana kiriman yang berisiko, tapi yang
> memutuskan tetap petugas.
> Di atas mereka ada **Control Center**, yang mengawasi kondisi pelabuhan secara keseluruhan."

> **→ serahkan ke Jovi:** "Nah, kalau lima perusahaan ini sistemnya beda-beda dan keinginannya bertabrakan, bagaimana
> caranya mereka bisa saling ngobrol? Jovi akan menjelaskan."

---

### Blok 2 · Jovi · slide 6–9 · 3¾ menit

**Slide 6 · Sistemnya beda-beda** · 0:45
> "Terima kasih, Amar. Di dunia nyata, setiap perusahaan punya sistem sendiri yang dibangun bertahun-tahun, dan jarang
> ada yang sama. Kami sengaja meniru itu.
> Contohnya cara mencatat waktu. Perusahaan kapal mencatat jam dalam waktu internasional, dermaga pakai WIB, perusahaan
> truk pakai angka hitungan detik, importir pakai format tanggal Indonesia. Bentuk datanya juga beda: ada yang JSON, ada
> yang XML berbahasa Indonesia. Aturan mainnya pun beda, misalnya di Bea Cukai AI tidak boleh memutuskan apa pun, hanya
> memberi saran.
> Jadi ini seperti lima orang yang bicara lima bahasa berbeda, tapi harus bekerja sama."

**Slide 7 · Arsitektur** · 1:15
> "Bentuk sistemnya seperti ini. Setiap perusahaan punya **server sendiri** dan **database sendiri**, jadi datanya tidak
> dicampur. Setiap perusahaan juga punya **dashboard** sendiri, layar yang dipakai karyawannya.
> Di tengah ada **Control Center**. Bayangkan ini seperti **kantor pos sekaligus menara pengawas**. Semua pesan antar
> perusahaan lewat sini supaya tercatat. Tapi yang penting: **Control Center tidak boleh mengintip database** perusahaan
> mana pun. Ia hanya tahu isi pesan yang memang dikirim.
> Kejadian dari luar, seperti cuaca buruk atau crane rusak, kami kirim sebagai kabar ke agen yang bersangkutan.
> Setiap dashboard dipakai satu peran, misalnya admin di Control Center dan petugas di Bea Cukai."
>
> *(Catatan: slide masih menulis "login per role". Ucapkan seperti di atas.)*

**Slide 8 · Cara kerja setiap agen** · 0:45
> "Lalu bagaimana agen bekerja? Semua agen, ada 14, mengikuti empat langkah yang sama, mirip cara orang bekerja.
> **Melihat**: menerima kabar, misalnya 'ada badai'. **Menimbang**: berpikir pakai model AI atau hitungan, misalnya
> 'kalau badai, kapal telat berapa jam?'. **Memutuskan**: memilih tindakan, dan keputusan itu dicatat. **Bertindak**:
> mengirim kabar ke agen lain atau mengubah jadwalnya sendiri.
> Catatan keputusannya disusun berantai, seperti segel. Kalau ada yang diam-diam mengubah catatan lama, rantainya putus
> dan ketahuan."

**Slide 9 · Cara agen berkirim pesan** · 1:00
> "Agen-agen ini berkirim pesan dengan format yang sama, seperti surat resmi yang punya kop dan jenis surat. Di contoh
> ini, SmartPort mengirim **tawaran** ke OceanLine: 'ini ronde pertama, saya tawarkan opsi A'. Jenis pesannya
> bermacam-macam: memberi kabar, meminta sesuatu, menawarkan, menawar balik, menerima, sampai minta ditengahi.
> Setiap agen juga punya semacam **kartu nama digital** yang berisi siapa dia dan apa yang bisa dia kerjakan.
> Lalu soal akses data. Bea Cukai boleh meminta daftar muatan kapal dari OceanLine. Tapi kalau perusahaan truk mencoba
> meminta data yang sama, **ditolak**, karena tidak berhak.
> Cara berkirim pesan ini kami ambil dari dua standar yang sedang dikembangkan untuk agen AI, yaitu A2A dan MCP. Kami
> memakai idenya, bukan seluruh standarnya."

> **→ serahkan ke Iko:** "Sekarang kita lihat bagaimana pesan-pesan ini mengalir dalam satu hari. Iko akan menceritakan."

---

### Blok 3 · Iko · slide 10–14 · 4 menit

**Slide 10 · Hari normal** · 0:45
> "Terima kasih, Jovi. Ini yang terjadi di hari biasa, tanpa masalah. Pagi hari, OceanLine memberi tahu kapan kapalnya
> tiba dan apa muatannya. SmartPort menyusun jadwal dermaga dan mengabari kapan kontainer siap diambil. Importir
> mengajukan dokumen ke Bea Cukai dan memesan truk. Bea Cukai menilai risikonya, **petugas** memutuskan, lalu truk
> menjemput barang. Semua pesan ini tercatat berurutan di Control Center."

**Slide 11 · Saat kapal telat** · 0:45
> "Sekarang kalau ada badai. Jam satu pagi, agen OceanLine menerima kabar cuaca dan menghitung: 'kapal V001 bakal telat
> sekitar empat jam'. Ia langsung memberi tahu SmartPort. SmartPort menghitung ulang jadwal dermaga dan menemukan tiga
> pilihan. SmartPort menawarkan pilihan A, OceanLine minta pilihan C, dan di ronde kedua mereka sepakat di C. Setelah itu
> perusahaan truk ikut menyesuaikan jadwalnya.
> Yang perlu digarisbawahi: **tidak ada manusia yang menyuruh** mereka melakukan ini. Agen-agennya sadar sendiri ada
> masalah, berunding, lalu menyesuaikan."

**Slide 12 · Keputusan Bea Cukai** · 1:00
> "Untuk Bea Cukai, aturannya tegas: **AI hanya boleh memberi saran**.
> Alurnya: importir mengirim dokumen. AI Bea Cukai menilai seberapa mencurigakan kiriman itu, lalu memberi saran jalur:
> **hijau** artinya langsung boleh keluar, **kuning** artinya dokumennya diperiksa, **merah** artinya barangnya dibongkar
> dan diperiksa fisik. AI juga menjelaskan alasannya.
> Tapi yang menekan tombol setuju, tahan, atau tolak adalah **petugas**. Sistemnya bahkan menolak kalau yang mencoba
> memutuskan bukan petugas. Hasilnya, dari 27 percobaan, tidak ada satu pun barang keluar tanpa persetujuan petugas.
> Semua keputusan juga tercatat, jadi bisa diaudit."
>
> *(Catatan: slide masih menulis "Customs Officer / Supervisor". Peran Supervisor sudah dihapus; cukup sebut "petugas".)*

**Slide 13 · Peta AI di setiap perusahaan** · 0:30
> "Di balik cerita tadi, setiap perusahaan punya kecerdasannya sendiri. Ada yang **memprediksi**, ada yang **mencari
> jadwal terbaik**, dan ada yang **bernegosiasi**. Saya mulai dari yang memicu semuanya: memprediksi kapan kapal tiba."

**Slide 14 · Prediksi jam tiba kapal** · 1:00
> "Agen OceanLine belajar dari 6.000 catatan perjalanan kapal: kalau gelombangnya sekian, anginnya sekian, biasanya kapal
> telat berapa jam. Teknik yang dipakai namanya Gradient Boosting, intinya gabungan ratusan pohon keputusan kecil yang
> saling melengkapi.
> Seberapa akurat? Rata-rata tebakannya **meleset sekitar 15 menit**. Faktor yang paling berpengaruh ternyata
> **gelombang**, baru angin.
> Untuk badai tadi, gelombang 3,6 meter dan angin 35 knot, agen memprediksi kapal telat **sekitar 4 jam**. Jadi yang
> tadinya tiba jam 8 pagi, kemungkinan baru tiba jam 12 siang."

> **→ serahkan ke Adit:** "Kabar telat ini yang membuat dermaga, truk, importir, dan Bea Cukai ikut bereaksi. Adit akan
> menjelaskan bagaimana AI di masing-masing perusahaan itu bekerja."

---

### Blok 4 · Adit · slide 15–19 · 5¼ menit

**Slide 15 · Menyusun jadwal dermaga** · 1:00
> "Terima kasih, Iko. Kita mulai dari dermaga. Menyusun jadwal dermaga itu seperti **main puzzle**: ada beberapa kapal,
> beberapa dermaga, dan jamnya tidak boleh bentrok. Kapal besar juga tidak muat di dermaga kecil.
> SmartPort memakai teknik matematika bernama **Mixed-Integer Programming**. Komputer mencoba semua kemungkinan susunan,
> lalu memilih yang paling murah. Biayanya dihitung dari kapal yang menunggu, kapal yang telat berangkat, dan lembur crane.
> Ada sekitar 960 kombinasi kapal, dermaga, dan jam yang dipertimbangkan, dan jawabannya keluar dalam **0,2 detik**."

**Slide 16 · Rute dan jadwal truk** · 1:00
> "Setelah jadwal dermaga berubah, truk ikut menyesuaikan. Di GlobalCargo ada dua pekerjaan. Pertama, **mencari jalan
> tercepat**, seperti Google Maps. Contohnya, waktu tol Bekasi–Cikarang banjir, agen langsung memindahkan rute lewat
> Kalimalang, dari 84 menit menjadi 156 menit.
> Kedua, **membagi tugas truk**: truk mana menjemput kontainer mana dan jam berapa, supaya semua barang sampai sebelum
> batas waktu pabrik. Kalau perusahaan mau bekerja sama, kontainer yang paling mahal kalau telat didahulukan."

**Slide 17 · Membaca dokumen** · 1:00
> "Di ImportExport, AI-nya bertugas **membaca dokumen** seperti invoice, daftar isi kemasan, dan surat keterangan asal,
> termasuk hasil scan yang agak kotor. AI menebak ini dokumen apa, lalu mengambil data penting seperti kode barang,
> nilai, dan berat. Tebakan jenis dokumennya benar **97,8%**.
> Setelah itu ada tujuh aturan pengecekan. Misalnya, jumlah barang di invoice harus sama dengan di daftar kemasan.
> Dari situ ketahuan SHP-003 belum lengkap karena kurang izin impor dan surat asal barang, jadi dermaga diberi tahu supaya
> kapalnya ditunda dulu."

**Slide 18 · Menilai risiko di Bea Cukai** · 1:00
> "Dokumen yang lengkap lalu dinilai Bea Cukai. AI-nya belajar dari 3.000 laporan impor lama untuk mengenali mana yang
> **tidak biasa**, ditambah sembilan aturan kebijakan. Hasilnya bukan cuma skor, tapi **saran jalur beserta alasannya**.
> Seberapa bagus? Dari kiriman yang memang bermasalah, sekitar **9 dari 10** berhasil ditandai. Dan kalau AI bilang
> merah, **98%** memang bermasalah.
> Contohnya SHP-006: disarankan merah karena nilainya cuma 29% dari harga wajar. Sedangkan SHP-002 hijau, karena tidak
> ada yang mencurigakan."

**Slide 19 · Tawar-menawar dan penengah** · 1:15
> "Terakhir, bagaimana dermaga dan perusahaan kapal bisa sepakat. Caranya mirip **tawar-menawar di pasar**, maksimal tiga
> ronde. SmartPort menawarkan pilihan A, yang paling untung buat dermaga. Tapi bagi OceanLine, pilihan A bikin rugi
> 37,7 juta karena kapalnya lama menunggu. Jadi OceanLine menawar balik minta pilihan C, yaitu menambah satu crane supaya
> bongkar muatnya lebih cepat; ruginya cuma 15 juta. Di ronde kedua SmartPort mau mengalah, karena biaya crane-nya masih
> dalam batas. Sepakat di C.
> Menariknya, pilihan C ternyata juga **paling baik untuk seluruh pelabuhan**, bukan cuma untuk OceanLine.
> Kalau tawar-menawarnya buntu, Control Center turun tangan sebagai **penengah**. Ia menanyakan untung-rugi kedua pihak
> secara rahasia, lalu memilih yang paling adil. Hasilnya tetap pilihan C."

> **→ serahkan ke Syakirah:** "Lalu bagaimana kita tahu semua keputusan ini memang membuat pelabuhan lebih baik? Syakirah
> akan menjelaskan cara kami mengukurnya, lalu membuka demo."

---

### Blok 5 · Syakirah · slide 20–21 · 1½ menit, lalu demo

**Slide 20 · Nilai rapor pelabuhan (J)** · 0:45
> "Terima kasih, Adit. Supaya bisa dibandingkan, kami butuh **satu angka** yang menggambarkan kondisi seluruh pelabuhan,
> semacam **nilai rapor pelabuhan**. Kami namakan **J**.
> J dihitung dari empat hal: berapa **biaya** yang keluar, berapa lama kapal dan kontainer **menunggu**, seberapa besar
> **risikonya**, dan berapa banyak barang yang **sampai tepat waktu**. Biaya kami beri bobot paling besar.
> Bedanya dengan rapor sekolah, **makin kecil J, makin baik**, karena yang diukur adalah kerugian. Di hari normal, nilai J
> sekitar 0,58. Kalau ada gangguan, J naik; tugas agen adalah menahan supaya J tidak naik terlalu tinggi.
> Tapi kami juga tetap menghitung untung-rugi setiap perusahaan. Jadi tidak boleh ada kesepakatan yang bagus untuk
> pelabuhan tapi merugikan satu perusahaan melewati batasnya."

**Slide 21 · Penerjemah data** · 0:45
> "Masalahnya, untuk menghitung J kita perlu data dari lima perusahaan yang 'bahasanya' beda-beda tadi. Jadi kami membuat
> **penerjemah**: satu untuk setiap perusahaan. Penerjemah ini mengubah semua data ke satu format yang sama: jam dihitung
> dari awal simulasi, dan uang dalam juta rupiah.
> Contohnya, jam tiba dari OceanLine yang ditulis dalam waktu internasional, diubah menjadi 'jam ke-12'. Status 'RILIS' dari
> data XML importir, diubah menjadi 'sudah dirilis'. Dengan begitu Control Center bisa membandingkan semuanya tanpa
> membuka database mereka.
> Cukup teorinya, sekarang kita lihat langsung. Setiap agen akan didemokan oleh anggota yang membuatnya."

**Slide 22 · Demo** · 9:00 → lihat **bagian 3**. Syakirah membuka demo dari Control Center, lalu bergiliran ke Amel,
Jovi, Amar, Adit, dan Iko. Iko menutup demo dan menyerahkan ke Amel untuk slide 23.

---

### Blok 6 · Amel · slide 23–28 · 4½ menit

**Slide 23 · Bagaimana kami menguji** · 0:30
> "Terima kasih, Iko. Tadi kita melihat satu kejadian. Untuk membuktikan secara adil, kami mengulang simulasi **27 kali**:
> 9 jenis kejadian, mulai dari hari normal, badai, crane rusak, banjir, sampai semuanya terjadi sekaligus. Setiap kejadian
> dijalankan dengan tiga cara kerja: **rencana kaku** yang tidak berubah walau ada masalah, **masing-masing mengurus
> dirinya sendiri**, dan **bekerja sama**."

**Slide 24 · Bekerja sama selalu paling baik atau sama baik** · 0:45
> "Hasilnya, cara bekerja sama **tidak pernah kalah** di semua kejadian. Dibanding rencana kaku, nilai rapor pelabuhannya
> rata-rata **21% lebih baik** saat ada gangguan. Dibanding masing-masing mengurus dirinya sendiri, **28% lebih baik**.
> Dan di 27 percobaan itu, **tidak ada satu pun pelanggaran aturan**."

**Slide 25 · Apa yang kami pelajari** · 1:00
> "Ada empat hal yang kami pelajari.
> **Satu**, mengurus diri sendiri saja tidak cukup. Bahkan di hari normal, kalau dermaga dan perusahaan truk hanya
> memikirkan untungnya sendiri, importir kena denda **75,7 juta** karena barangnya telat.
> **Dua**, rencana kaku itu rapuh. Waktu Bea Cukai menahan satu kiriman, jadwal truk yang tidak bisa berubah membuat
> denda **281,5 juta**. Kalau bekerja sama, jadwalnya diatur ulang dan **dendanya nol**.
> **Tiga**, penengah itu penting. Waktu tawar-menawar buntu tiga ronde, Control Center tetap bisa memilih jalan keluar
> yang baik.
> **Empat**, kami jujur soal kekurangannya. Di hari paling kacau, persentase barang tepat waktu dengan cara bekerja sama
> sedikit lebih rendah, **67% dibanding 72%**. Tapi total dendanya **enam kali lebih kecil**, karena yang didahulukan
> adalah barang yang paling mahal kalau telat."

**Slide 26 · Pengujian dan aturan main AI** · 0:45
> "Semua ini kami uji secara otomatis dengan **104 tes**, dan semuanya lulus. Sebagian besar menguji bagian-bagian kecil,
> misalnya jadwal dermaga tidak boleh bentrok, rute harus bisa dialihkan saat banjir, dan AI pembaca dokumen tidak boleh
> rusak walau diberi teks acak. Sisanya menjalankan seluruh sistem sekaligus: memastikan pihak yang tidak berhak ditolak,
> tawar-menawar berjalan, dan Bea Cukai tidak bisa merilis barang tanpa petugas.
> Untuk aturan main AI-nya, kami mengikuti panduan dari lembaga standar Amerika, NIST: ada aturan akses tertulis di
> setiap perusahaan, batasan apa yang boleh dilakukan AI, ukuran kinerja yang jelas, dan manusia tetap memegang
> keputusan penting."
>
> *(Catatan: slide 26 masih menulis "18 passed". Angka terbaru di `main`: **104 passed** (82 tanpa server + 22 dengan server), dicek 02/12/2026.)*

**Slide 27 · Keterbatasan dan rencana ke depan** · 0:45
> "Tentu prototipe ini masih punya keterbatasan. Datanya **buatan**, bukan data pelabuhan sungguhan, jadi angkanya
> menunjukkan bagaimana sistem berperilaku, bukan kinerja pelabuhan nyata. Simulasinya juga masih berupa rencana, belum
> menggerakkan crane atau truk sungguhan. Dan sistem keamanannya masih versi demo.
> Ke depan, kami ingin menambahkan AI yang bisa menjelaskan keputusannya dengan bahasa sehari-hari, agen yang belajar
> tawar-menawar dari pengalaman, dan memakai data posisi kapal yang asli."

**Slide 28 · Kesimpulan** · 0:45
> "Jadi, kesimpulannya ada tiga.
> **Satu**, perusahaan yang sistemnya sangat berbeda tetap bisa bekerja sama lewat agen, tanpa harus membuka database
> masing-masing.
> **Dua**, kalau agen-agennya mau berunding dan memikirkan kepentingan bersama, hasilnya lebih baik: **21%** dibanding
> rencana kaku, dan **28%** dibanding mengurus diri sendiri.
> **Tiga**, setiap perusahaan tetap bebas mengatur dirinya, dan keputusan Bea Cukai tetap di tangan manusia.
> Terima kasih. Kami persilakan kalau ada pertanyaan."

---

## 3. Demo (slide 22) · 12½ menit · tiap orang menunjukkan fitur agennya sendiri

**Langkah klik, isian, hasil yang muncul, dan kalimat penjelasan setiap fitur ada di `docs/PANDUAN_DEMO.md` bagian 3.**
Ringkasannya:

| # | Pembicara | Fitur yang ditunjukkan (tab) | Durasi |
|---|---|---|---|
| 1 | **Syakirah** · Control Center | Menjalankan kejadian S1 (Jalankan Skenario) · percakapan antar-agen (Percakapan Agen) · papan skor pelabuhan (Ringkasan Ekosistem) · alasan setiap keputusan (Jejak Keputusan AI) | 2:00 |
| 2 | **Amel** · OceanLine | Prediksi jam tiba + alasannya (Kapan Tiba?) · simulasi cuaca · peta kapal jalan/satelit (Di Mana Kapalnya?) · karyawan mengambil alih tawar-menawar (Jadwal Sandar) | 2:00 |
| 3 | **Jovi** · SmartPort | Tawar-menawar dari sisi dermaga · jadwal sebelum/sesudah (Jadwal Berubah Apa?) · simulasi jadwal (Coba Atur Ulang) · kontainer siap diambil | 2:00 |
| 4 | **Amar** · GlobalCargo | Jadwal truk yang menyesuaikan sendiri · rute tercepat (Rute Jalan) · peringatan dini peluang telat (Risiko Telat (AI)) · armada & kontrak | 2:00 |
| 5 | **Adit** · ImportExport | Cek kelengkapan dokumen SHP-003 · AI pembaca dokumen (Cek Dokumen dengan AI) · persetujuan truk ekspres & kontrak (Persetujuan & Truk) · data XML (Untuk Teknisi) | 2:00 |
| 6 | **Iko** · Customs | Antrian petugas + penjelasan AI · keputusan wajib beralasan (SHP-006 ditahan, SHP-002 disetujui) · cek silang 3 sumber & "apa yang mengubah jalur" (web app `/ui/`) · riwayat keputusan | 2:30 |

**Persiapan:** ikuti bagian 2 di `docs/PANDUAN_DEMO.md`, termasuk Amel menyalakan sakelar "Saya yang memutuskan" di
OceanLine sebelum demo dan mematikannya lagi setelah presentasi.

**Kalau demo macet:** pemilik agen yang sedang tampil menjelaskan dari screenshot dashboard-nya di `docs/screenshots/`,
sementara Syakirah menekan **Reset & jalankan skenario** sekali lagi. Kalau tetap macet, lanjut ke orang berikutnya.

**Kalau waktu tinggal 15–20 menit:** setiap pembicara demo cukup menunjukkan **fitur 1 dan 2** saja (±1 menit per
orang); slide 13, 20, dan 21 cukup dua kalimat; slide 23–25 cukup slide 24.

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
| 22 | Demo dibawakan satu orang dengan nama tab lama (Komunikasi Agen, Negosiasi, Decision Trace, KPI & Evaluasi) | Demo bergiliran 6 pemilik agen (bagian 3) dengan nama tab baru di tiap dashboard |
| 26 | "18 passed" · Unit 12 · Integrasi 6 | "104 passed" · 82 tanpa server · 22 dengan server |
