# Standar Tampilan Dashboard (seragam untuk 6 dashboard)

Acuan gaya: web app petugas Customs (`localhost:8005/ui`, karya Mas Iko).
Contoh Streamlit yang sudah memakai standar ini secara penuh: **OceanLine** (`dashboards/app_oceanline.py`).

## Apa yang sudah otomatis (tidak perlu dikerjakan)

Begitu dashboard memanggil `ui.setup(EID)` dan `ui.login(EID)`, hal berikut otomatis seragam:

- tema terang + sidebar hitam (`.streamlit/config.toml`)
- logo + kartu pengguna di sidebar
- panel putih membulat di atas latar abu-abu
- tab bergaya chip
- tombol hitam
- `st.metric`, expander, tabel, dan kontainer bergaris
- `ui.header(EID, user)`, yang sekarang tampil sebagai breadcrumb + judul + subjudul

Jadi **jangan menambah CSS sendiri** untuk warna, font, kartu, atau header.

## Yang harus dikerjakan tiap PIC: isi halamannya

### 6 aturan

1. **Satu tab menjawab satu pertanyaan.** Nama tab berupa pertanyaan/tugas, misalnya "Hari Ini", "Kapan Tiba?", "Antrian Petugas". Jangan pakai nama teknis seperti "Optimizer MIP".
2. **Di bawah judul tab selalu ada `ui.hint(...)`**: halaman ini untuk apa, dan cara membacanya.
3. **Ringkasan dulu, detail belakangan.** Urutannya:
   1. `ui.summary_cards` (2–4 angka terpenting)
   2. `ui.insight` (satu kalimat ringkasan AI)
   3. daftar kartu (`ui.row_card`)
   4. tabel mentah, taruh di `st.expander`
4. **Saran AI selalu di `ui.ai_box`**, dengan label "Rekomendasi, bukan keputusan" bila ada keputusan manusia.
5. **Proses bertahap ditampilkan dengan `ui.stepper`**, misalnya alur deklarasi atau alur negosiasi.
6. **Tanpa istilah teknis tanpa penjelasan.** "U_SP", "MIP", "TEU", "P10/P90" diterjemahkan atau diberi tooltip (`help=` atau kolom tooltip di `ui.kpis`). Label jangan sampai terpotong ("Rata-rata tunggu k...").

### Warna = arti (jangan dipakai untuk hiasan)

| Nada | Arti | Contoh |
|---|---|---|
| `green` / `ok` | aman, tepat waktu, selesai | kapal tepat waktu, rilis |
| `yellow` / `warn` | perlu perhatian | telat < 2 jam, jalur KUNING |
| `red` / `bad` | masalah, butuh tindakan | telat ≥ 2 jam, jalur MERAH |
| `blue` | info / sedang berjalan | tahap saat ini, tawaran |
| `violet` | AI | rekomendasi AI, ringkasan AI |

## Komponen (semua di `dashboards/ui_common.py`)

```python
from dashboards import ui_common as ui

ui.page_header(EID, "Judul halaman", "Subjudul satu kalimat", page="Nama bagian",
               chips=["🕒 Waktu simulasi 08:00 WIB", "👤 Port Planner"])
ui.hint("Halaman ini untuk ...", "warna merah = ..., bilah = ...")

ui.summary_cards([("Kapal menunggu", "3 Kapal", "orange", "!", "keterangan kecil"),
                  ("Dermaga terpakai", "38%", "blue", "≡")])
ui.insight("<b>2</b> kapal menunggu lebih dari 2 jam. ...", "Ringkasan AI hari ini")
ui.kpis([("Label", "nilai", "keterangan", "tooltip penjelasan", "red")])

ui.section("Kapal di dermaga", "urut dari yang paling lama")
ui.rows([ui.row_card("V001 — MV Ocean Pioneer",
                     [("Dermaga", "B1", True), ("Mulai", "12:30 WIB"), ("Status", ui.dot("ok") + "Terjadwal")],
                     t="ok", badge_html=ui.badge("TERJADWAL", "ok"),
                     right_html=ui.progress("Bongkar", "60%", 60, "blue"))])

ui.md(ui.stepper([("Diterima", "08:00", "dari OceanLine"), ("Dihitung MIP"), ("Disepakati")], current=1))
ui.md(ui.ai_box("AI menyarankan opsi C karena ... Keputusan tetap di tangan kamu."))
ui.md(ui.panel("Judul panel", "<p>isi HTML</p>", src="sumber data"))
ui.banner("ok", "Berhasil disimpan", "detail")
ui.empty("<b>Belum ada data.</b><br>Jalankan skenario S1 di Control Center.")
```

Teks dari data **wajib** di-escape dengan `ui.esc(...)` sebelum dimasukkan ke HTML.

> **Penting:** perubahan di `ui_common.py` atau `.streamlit/config.toml` baru terlihat setelah Streamlit
> di-restart (hentikan `run_all.py`, jalankan lagi). Perubahan di file `app_*.py` cukup refresh browser.

## Checklist sebelum minta di-merge

- [ ] Semua tab dibuka di browser, tidak ada error merah
- [ ] Tiap tab punya `ui.hint`
- [ ] Tidak ada label terpotong / istilah teknis tanpa penjelasan
- [ ] Angka penting ada di `summary_cards` / `kpis`, tabel mentah di expander
- [ ] Tidak ada CSS warna/font sendiri (pakai komponen)
- [ ] **Screenshot setiap tab** dilampirkan di PR / grup, plus 1 kalimat "apa yang berubah"
