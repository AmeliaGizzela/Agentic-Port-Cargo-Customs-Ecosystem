"""Dashboard ImportExport Corp (port 8504) - role tunggal: Trade Officer. API native perusahaan ini berformat XML.

Tampilan mengikuti standar bersama (docs/STANDAR_UI.md, komponen di dashboards/ui_common.py):
satu tab menjawab satu pertanyaan, ringkasan dulu lalu detail, istilah teknis diterjemahkan,
detail teknis (agen, XML mentah, audit) dikumpulkan di tab terakhir "Untuk Teknisi".
"""
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402
import plotly.express as px  # noqa: E402
import requests  # noqa: E402
import streamlit as st  # noqa: E402

from common import schema_mapping as sm  # noqa: E402
from common.config import api_url, dash_url  # noqa: E402
from dashboards import ui_common as ui  # noqa: E402

EID = "importexport"
HUMAN_ROLE = "Trade Officer"   # peran tunggal dashboard ini; server menolak aksi petugas dari peran lain
MAX_DOC_CHARS = 200_000
esc, md = ui.esc, ui.md

ui.setup(EID)
user = ui.login(EID)
if not user:
    ui.page_header(EID, "Dashboard impor barang",
                   "Masuk lewat panel kiri untuk mulai. Ini login simulasi, cukup klik <b>Masuk</b>.")
    st.stop()
refresh = ui.auto_refresh_toggle("rf_ie")

# ------------------------------------------------------------------ terjemahan status (kode sistem -> bahasa sehari-hari)
# (label, nada warna)
DOK = {"COMPLETE": ("Lengkap", "green"), "INCOMPLETE": ("Belum lengkap", "yellow")}
PABEAN = {"BELUM_DIAJUKAN": ("Belum diajukan", "gray"), "DIAJUKAN": ("Diajukan, menunggu Bea Cukai", "blue"),
          "DALAM_PEMERIKSAAN": ("Sedang diperiksa Bea Cukai", "blue"), "RILIS": ("Boleh keluar (rilis)", "green"),
          "DITAHAN": ("Ditahan Bea Cukai", "red"), "DITOLAK": ("Ditolak Bea Cukai", "red")}
ANGKUT = {"BELUM_DIKONTRAK": ("Belum ada truk", "gray"), "CFP_DIKIRIM": ("Mencari truk (minta penawaran)", "blue"),
          "PENAWARAN_DITOLAK": ("Penawaran truk ditolak", "red"), "DIKONTRAK": ("Truk sudah dipesan", "blue"),
          "ON_TIME": ("Truk dijadwalkan, tepat waktu", "green"), "AT_RISK": ("Berisiko telat", "yellow"),
          "LATE": ("Telat", "red"), "TERKIRIM": ("Sudah tiba di gudang", "green"),
          "MENUNGGU_DOKUMEN": ("Jadwal truk sementara: dokumen/PIB belum diajukan", "yellow"),
          "WAITING_RELEASE": ("Menunggu rilis Bea Cukai", "yellow")}
JALUR = {"GREEN": ("HIJAU", "green"), "YELLOW": ("KUNING", "yellow"), "RED": ("MERAH", "red")}
JENIS_DOK = {"INVOICE": "Invoice (tagihan)", "PACKING_LIST": "Packing list (daftar isi kemasan)",
             "BILL_OF_LADING": "Bill of Lading (surat muatan kapal)", "CERT_ORIGIN": "Surat keterangan asal barang",
             "IMPORT_PERMIT": "Izin impor", "ARRIVAL_NOTICE": "Pemberitahuan kedatangan kapal"}
ALUR = ["Dokumen diterima", "Dicek AI", "Diajukan ke Bea Cukai", "Rilis Bea Cukai", "Truk ke gudang"]


def label(table_: dict, code) -> tuple[str, str]:
    return table_.get(code or "", (str(code or "-").replace("_", " ").title(), "gray"))


def jenis(code) -> str:
    return JENIS_DOK.get(code or "", str(code or "-").replace("_", " ").title())


def tgl(s) -> str:
    """'20/11/2026 19:48' -> '20/11 19:48' (tahun sama untuk semua data simulasi)."""
    s = str(s or "").strip()
    if not s or s in ("None", "-"):
        return "-"
    parts = s.split(" ")
    if len(parts) == 2 and parts[0].count("/") == 2:
        return f"{parts[0].rsplit('/', 1)[0]} {parts[1]}"
    return s


def rp(jt) -> str:
    return f"Rp{num(jt):,.1f} jt".replace(",", "X").replace(".", ",").replace("X", ".")


def koma(x) -> str:
    return f"{num(x):g}".replace(".", ",")


# ------------------------------------------------------------------ akses API (XML) yang tidak pernah melempar exception
def call(method: str, path: str, params: dict | None = None, text: str | None = None, role: str | None = None,
         quiet: bool = False) -> str | None:
    """Panggil API ImportExport. Mengembalikan teks respons, atau None (dengan pesan yang jelas) bila gagal."""
    headers = ui.headers(EID, role)
    data = None
    if text is not None:
        headers["Content-Type"] = "text/plain; charset=utf-8"
        data = text.encode("utf-8", errors="replace")
    try:
        r = requests.request(method, f"{api_url(EID)}{path}", params=params, data=data, headers=headers,
                             timeout=20 if method == "GET" else 60)
    except requests.RequestException as exc:
        if not quiet:
            ui.banner("bad", "Server ImportExport (port 8004) tidak dapat dihubungi.",
                      f"{esc(exc.__class__.__name__)}. Jalankan <code>python run_all.py</code>, lalu muat ulang.")
        return None
    if r.status_code >= 400:
        if not quiet:
            try:
                detail = r.json().get("detail", r.text)
            except ValueError:
                detail = r.text
            st.error(f"{method} {path} ditolak ({r.status_code}): {str(detail)[:300]}")
        return None
    return r.text


def parse(raw: str | None, label_: str = "") -> tuple[dict, list[dict]]:
    """XML -> (atribut root, daftar baris). XML kosong / rusak menghasilkan daftar kosong, bukan crash."""
    if not raw or not raw.strip():
        return {}, []
    try:
        return sm.xml_rows(raw)
    except ET.ParseError as exc:
        st.warning(f"Respons {label_ or 'server'} bukan XML yang valid ({exc}).")
        return {}, []


def xml(path: str, params: dict | None = None, quiet: bool = False) -> tuple[dict, list[dict]]:
    return parse(call("GET", path, params=params, quiet=quiet), path)


def jval(value, default):
    """Elemen XML yang berisi JSON (list/dict). Elemen kosong atau rusak -> default."""
    if value in (None, ""):
        return default
    try:
        out = json.loads(value)
    except (TypeError, ValueError):
        return default
    return out if isinstance(out, type(default)) else default


def num(value, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def rerun_fragment() -> None:
    """Segarkan fragment setelah aksi tombol; jatuh ke rerun penuh bila tidak sedang dalam fragment rerun."""
    try:
        st.rerun(scope="fragment")
    except st.errors.StreamlitAPIException:
        st.rerun()


def table(rows: list[dict], columns: dict[str, str] | None = None, empty: str = "Belum ada data.") -> None:
    if not rows:
        st.caption(empty)
        return
    df = pd.DataFrame(rows)
    if columns:
        df = df[[c for c in columns if c in df.columns]].rename(columns=columns)
    st.dataframe(df, hide_index=True, width="stretch")


def kosong(apa: str) -> None:
    ui.empty(f"<b>{apa}</b><br>Data muncul setelah ada kejadian di simulasi:<br>"
             f"1. Buka <a href='{dash_url('control_center')}' target='_blank'>Control Center</a> lalu masuk.<br>"
             "2. Pilih tab <b>Jalankan Skenario</b>, pilih skenario (mis. <b>S0 – Kondisi normal</b>).<br>"
             "3. Klik <b>Reset &amp; jalankan skenario</b>, lalu kembali ke halaman ini.")


# ------------------------------------------------------------------ logika tampilan pengiriman
def tahap(s: dict) -> int:
    """Indeks tahap alur impor (ALUR) yang sedang berjalan; len(ALUR) = semua selesai."""
    if s.get("status_angkutan") == "TERKIRIM":
        return len(ALUR)
    if s.get("status_pabean") == "RILIS":
        return 4
    if s.get("status_pabean") in ("DIAJUKAN", "DALAM_PEMERIKSAAN", "DITAHAN", "DITOLAK"):
        return 3
    if s.get("status_dokumen") == "COMPLETE":
        return 2
    return 1


def nada_pengiriman(s: dict) -> str:
    if s.get("status_pabean") in ("DITAHAN", "DITOLAK") or num(s.get("terlambat_jam")) > 0 or s.get("status_angkutan") in (
            "PENAWARAN_DITOLAK", "LATE"):
        return "red"
    if s.get("status_dokumen") != "COMPLETE" or s.get("status_angkutan") == "AT_RISK":
        return "yellow"
    return "green"


def kartu_pengiriman(s: dict) -> str:
    t = nada_pengiriman(s)
    dok, dok_t = label(DOK, s.get("status_dokumen"))
    pab, pab_t = label(PABEAN, s.get("status_pabean"))
    ang, ang_t = label(ANGKUT, s.get("status_angkutan"))
    skor = num(s.get("skor_kesiapan"))
    idx = tahap(s)
    jalur = s.get("jalur")
    jalur_html = (" " + ui.badge(f"JALUR {label(JALUR, jalur)[0]}", label(JALUR, jalur)[1])) if jalur in JALUR else ""
    telat = num(s.get("terlambat_jam"))
    tiba = f"{tgl(s.get('eta_gudang_terakhir'))}<small>batas pesanan {tgl(s.get('batas_waktu'))}</small>"
    judul_badge = {"red": ("BUTUH TINDAKAN", "red"), "yellow": ("PERLU PERHATIAN", "yellow"),
                   "green": ("LANCAR", "green")}[t]
    prog = ui.progress(f"Tahap: <b>{ALUR[min(idx, len(ALUR) - 1)] if idx < len(ALUR) else 'Selesai'}</b>",
                       f"dokumen {skor:.0%} siap", idx / len(ALUR) * 100 if idx else skor * 20, "blue")
    return ui.row_card(
        f"{esc(s.get('id_pengiriman'))} — kapal {esc(s.get('kapal_id'))} · {esc(s.get('jumlah_kontainer'))} kontainer",
        [("Dokumen", f"{ui.dot(dok_t)}{dok}", True),
         ("Bea Cukai", f"{ui.dot(pab_t)}{pab}{jalur_html}"),
         ("Angkutan truk", f"{ui.dot(ang_t)}{ang}" + (" · " + ui.badge("EXPRESS", "violet") if s.get("ekspres") == "1"
                                                         else "")),
         ("Perkiraan tiba di gudang", tiba + (f"<small style='color:#e5484d'>telat {koma(telat)} jam</small>"
                                               if telat > 0 else ""))],
        t=t, badge_html=ui.badge(*judul_badge), right_html=prog)


# ------------------------------------------------------------------------------------------------ header & tab
_, kpi_rows = xml("/api/xml/kpi", quiet=True)
k0 = {kk: num(v) for kk, v in kpi_rows[0].items()} if kpi_rows else {}
waiting_hdr = int(k0.get("menunggu_persetujuan_ekspres", 0))
attrs_hdr, _ = xml("/api/xml/shared/status-pengiriman", quiet=True)
ui.page_header(EID, "Pantau dokumen, Bea Cukai, dan truk untuk barang impor",
               "AI membaca dokumen dagang, mengecek kelengkapannya, mengajukan pemberitahuan impor ke Bea Cukai, dan "
               "memesan truk. Persetujuan biaya besar tetap oleh petugas.",
               page="Dashboard impor",
               chips=[f"🕒 Waktu simulasi {esc(attrs_hdr.get('waktu_simulasi', '-'))}",
                      f"✋ {waiting_hdr} menunggu persetujuan" if waiting_hdr else "✋ Tidak ada yang menunggu",
                      f"👤 {esc(user['role'])}"])

tabs = st.tabs(["Hari Ini", "Dokumen Sudah Lengkap?", "Cek Dokumen dengan AI", "Persetujuan & Truk", "Untuk Teknisi"])


# ------------------------------------------------------------------------------------------------ 1. Hari Ini
@st.fragment(run_every=refresh)
def overview():
    ui.hint("Kondisi semua pengiriman barang impor hari ini: dokumennya lengkap atau belum, sudah boleh keluar dari "
            "Bea Cukai atau belum, dan apakah truk akan tiba di gudang sebelum batas waktu pesanan.",
            "garis warna di kiri kartu: <b style='color:#1f9d63'>hijau</b> lancar · <b style='color:#b7791f'>kuning</b> "
            "perlu perhatian (dokumen kurang / berisiko telat) · <b style='color:#e5484d'>merah</b> butuh tindakan "
            "(ditahan, telat, atau tidak dapat truk). Bilah biru = tahap alur impor.")
    _, rows = xml("/api/xml/kpi")
    if not rows:
        return
    k = {kk: num(v) for kk, v in rows[0].items()}
    total, lengkap = int(k.get("jumlah_pengiriman", 0)), int(k.get("dokumen_lengkap", 0))
    rilis, tahan = int(k.get("dirilis_pabean", 0)), int(k.get("ditahan_pabean", 0))
    denda = k.get("denda_produksi_juta", 0.0)
    waiting = int(k.get("menunggu_persetujuan_ekspres", 0))
    ui.summary_cards([
        ("Dokumen lengkap", f"{lengkap} dari {total}", "green" if lengkap == total and total else "yellow", "✓",
         "pengiriman dengan dokumen wajib lengkap"),
        ("Boleh keluar dari Bea Cukai", f"{rilis} Pengiriman", "blue", "≡",
         f"{tahan} ditahan" if tahan else "tidak ada yang ditahan"),
        ("Denda produksi", rp(denda), "red" if denda else "green", "Rp",
         "denda bila barang telat sampai pabrik")])

    attrs, ship = xml("/api/xml/shared/status-pengiriman")
    kurang = [s for s in ship if s.get("status_dokumen") != "COMPLETE"]
    merah = [s for s in ship if nada_pengiriman(s) == "red"]
    teks = (f"<b>{lengkap}</b> dari {total} pengiriman dokumennya lengkap dan <b>{rilis}</b> sudah boleh keluar dari "
            "Bea Cukai.")
    if kurang:
        teks += " Dokumen belum lengkap: " + ", ".join(f"<b>{esc(s.get('id_pengiriman'))}</b>" for s in kurang) + "."
    if merah:
        teks += " Butuh tindakan: " + ", ".join(f"<b>{esc(s.get('id_pengiriman'))}</b>" for s in merah) + "."
    if waiting:
        teks += (f" <b>{waiting} usulan truk express</b> menunggu persetujuan kamu di tab "
                 "<b>Persetujuan &amp; Truk</b>.")
    if not kurang and not merah and not waiting:
        teks += " Semua pengiriman berjalan lancar."
    ui.insight(teks, "Ringkasan AI hari ini")

    ui.kpis([("Pemberitahuan impor diajukan", int(k.get("deklarasi_diajukan", 0)), "ke Bea Cukai (PIB)",
              "PIB = Pemberitahuan Impor Barang, deklarasi resmi ke Bea Cukai.", ""),
             ("Total jam terlambat", f"{koma(k.get('total_jam_terlambat', 0))} jam", "dari batas waktu pesanan",
              "Jumlah keterlambatan barang tiba di gudang dibanding batas waktu pesanan pembelian.",
              "red" if k.get("total_jam_terlambat") else ""),
             ("Biaya truk", rp(k.get("biaya_trucking_juta", 0)), "angkutan pelabuhan → gudang",
              "Biaya kontrak angkutan dengan GlobalCargo.", ""),
             ("Untung/rugi bersih", rp(k.get("utilitas_U", 0)), "pendapatan − biaya − denda",
              "Nilai bisnis ImportExport di simulasi (utilitas U_IE, juta rupiah). Makin tinggi makin baik.", "")])

    ui.section("Pengiriman kami", f"{len(ship)} pengiriman · yang butuh tindakan di atas")
    if not ship:
        kosong("Belum ada data pengiriman.")
        return
    order = {"red": 0, "yellow": 1, "green": 2}
    ui.rows([kartu_pengiriman(s) for s in sorted(ship, key=lambda s: order[nada_pengiriman(s)])])
    with st.expander("Lihat semua pengiriman dalam tabel"):
        table([{**s, "status_dokumen": label(DOK, s.get("status_dokumen"))[0],
                "status_pabean": label(PABEAN, s.get("status_pabean"))[0],
                "status_angkutan": label(ANGKUT, s.get("status_angkutan"))[0],
                "jalur": label(JALUR, s.get("jalur"))[0] if s.get("jalur") else "-",
                "ekspres": "ya" if s.get("ekspres") == "1" else "tidak"} for s in ship],
              {"id_pengiriman": "Pengiriman", "kapal_id": "Kapal", "jumlah_kontainer": "Kontainer",
               "status_dokumen": "Dokumen", "skor_kesiapan": "Kesiapan dokumen (0–1)", "status_pabean": "Bea Cukai",
               "jalur": "Jalur Bea Cukai", "waktu_rilis": "Waktu rilis", "status_angkutan": "Angkutan",
               "eta_gudang_terakhir": "Perkiraan tiba gudang", "batas_waktu": "Batas waktu pesanan",
               "terlambat_jam": "Telat (jam)", "ekspres": "Express"})
    st.caption(f"Waktu simulasi {attrs.get('waktu_simulasi', '-')}. Sistem ERP ImportExport memakai nama kolom "
               "berbahasa Indonesia & API XML; perusahaan lain menerjemahkannya (schema mapping).")


with tabs[0]:
    overview()


# ------------------------------------------------------------------- 2. Dokumen sudah lengkap?
@st.fragment(run_every=refresh)
def readiness():
    ui.hint("Sebelum barang boleh keluar pelabuhan, dokumen dagangnya harus lengkap dan isinya saling cocok. "
            "AI membaca tiap dokumen, lalu 7 aturan (R1–R7) mengecek kelengkapan dan kecocokannya.",
            "pilih pengiriman untuk melihat tahap alurnya, aturan mana yang lolos (✓) atau gagal (✗), dokumen apa "
            "yang masih kurang, dan hasil bacaan AI untuk tiap dokumen.")
    _, reqs = xml("/api/xml/permintaan-dokumen", quiet=True)
    for q in [q for q in reqs if q.get("status") == "BARU"]:
        docs = jval(q.get("dokumen"), [])
        daftar = "; ".join(f"<b>{ui.esc(jenis(d.get('document', '')) if isinstance(d, dict) else d)}</b>"
                           f"{(' – ' + ui.esc(d.get('reason', ''))) if isinstance(d, dict) and d.get('reason') else ''}"
                           for d in docs) or "-"
        saran = jval(q.get("cara_menyelesaikan"), [])
        ui.banner("warn", f"Bea Cukai meminta dokumen untuk {ui.esc(q.get('id_pengiriman'))}"
                          f" ({ui.esc(q.get('nomor_aju') or '-')})",
                  f"Yang diminta: {daftar}." + (f" Saran: {ui.esc('; '.join(saran))}." if saran else "")
                  + " Lengkapi dokumennya; status &amp; jalur deklarasi tidak berubah karena permintaan ini.")
    _, ready = xml("/api/xml/kesiapan")
    if not ready:
        kosong("Data kesiapan dokumen belum tersedia.")
        return
    _, ships = xml("/api/xml/pengiriman", quiet=True)
    by_ship = {s.get("id_pengiriman"): s for s in ships}

    cards = []
    for r in ready:
        sid = r.get("id_pengiriman")
        st_, t = label(DOK, r.get("status"))
        kurang = [jenis(x) for x in jval(r.get("kurang"), [])]
        skor = num(r.get("skor"))
        cards.append(ui.row_card(
            esc(sid), [("Dokumen wajib", esc(", ".join(jenis(x) for x in jval(r.get("wajib"), [])) or "-")),
                       ("Masih kurang", esc(", ".join(kurang)) if kurang else f"{ui.dot('ok')}tidak ada", bool(kurang)),
                       ("Masalah", f"{len(jval(r.get('isu'), []))} isu · {len(jval(r.get('peringatan'), []))} peringatan")],
            t=t, badge_html=ui.badge(st_.upper(), t),
            right_html=ui.progress("Kesiapan dokumen", f"{skor:.0%}", skor * 100, "green" if skor >= 1 else "yellow")))
    ui.rows(cards)

    ui.section("Detail satu pengiriman")
    ids = [r.get("id_pengiriman") for r in ready]
    sid = st.selectbox("Pilih pengiriman", ids, key="ie_ready_pick")
    r = next((x for x in ready if x.get("id_pengiriman") == sid), ready[0])
    sid = r.get("id_pengiriman")
    ship = by_ship.get(sid, {})
    if ship:
        pab = label(PABEAN, ship.get("status_pabean"))[0]
        md(ui.stepper([("Dokumen diterima", "", f"{len(jval(r.get('tersedia'), []))} dokumen"),
                       ("Dicek AI", "", f"kesiapan {num(r.get('skor')):.0%}"),
                       ("Diajukan ke Bea Cukai", "", esc(ship.get("nomor_aju") or "belum")),
                       ("Rilis Bea Cukai", "", esc(pab)),
                       ("Truk ke gudang", "", esc(label(ANGKUT, ship.get("status_angkutan"))[0]))], tahap(ship)))

    issues, warns = jval(r.get("isu"), []), jval(r.get("peringatan"), [])
    c1, c2 = st.columns([1, 1])
    with c1:
        ok_mark, bad_mark = "<b style='color:#1f9d63'>✓</b>", "<b style='color:#e5484d'>✗</b>"
        rules = "".join(
            f"<div style='padding:7px 0;border-top:1px solid var(--ds-line);font-size:14.5px'>"
            f"{ok_mark if chk.get('passed') else bad_mark} {esc(chk.get('rule', ''))}</div>"
            for chk in jval(r.get("aturan"), []))
        md(ui.panel("Hasil pengecekan aturan", rules or "<span class='ds-hint'>Belum ada hasil.</span>",
                    "rule engine R1–R7"))
    with c2:
        for i in issues:
            ui.banner("bad", "Masalah yang menghalangi", esc(i))
        for w in warns:
            ui.banner("warn", "Peringatan", esc(w))
        for f in jval(r.get("tidak_dikenali"), []):
            ui.banner("warn", "Dokumen tidak dikenali AI", f"{esc(f)} (diabaikan saat mengecek kelengkapan)")
        if not issues:
            ui.banner("ok", "Tidak ada masalah yang menghalangi", "Dokumen bisa dipakai untuk pemberitahuan impor.")

    if r.get("status") == "COMPLETE" and ship and not ship.get("nomor_aju"):
        ui.banner("info", f"Dokumen {esc(sid)} lengkap tetapi pemberitahuan impor (PIB) belum diajukan.",
                  "Pengajuan otomatis sedang mati atau message bus belum tersedia. Petugas bisa mengajukan manual.")
        if st.button(f"📨 Ajukan PIB {sid} ke Bea Cukai", key=f"ie_pib_{sid}", type="primary",
                     disabled=user["role"] != HUMAN_ROLE, help=f"Hanya {HUMAN_ROLE}"):
            if call("POST", "/api/xml/pemberitahuan-impor/ajukan", {"id_pengiriman": sid, "petugas": user["name"]},
                    role=user["role"]):
                st.toast(f"PIB {sid} diajukan")
                rerun_fragment()

    ui.section(f"Dokumen {esc(sid)} dan hasil bacaan AI")
    _, docs = xml("/api/xml/dokumen", {"id_pengiriman": sid})
    if not docs:
        ui.empty("Belum ada dokumen untuk pengiriman ini.")
        return
    dcards = []
    for d in docs:
        p = num(d.get("keyakinan"))
        fields = jval(d.get("hasil_ekstraksi"), {})
        isi = ", ".join(f"{esc(kk)}: {esc(vv)}" for kk, vv in list(fields.items())[:4]) if fields else "-"
        t = "green" if p >= 0.8 else ("yellow" if p >= 0.5 else "red")
        dcards.append(ui.row_card(
            f"{esc(d.get('id_dokumen'))} — {esc(jenis(d.get('jenis_prediksi')))}",
            [("Jenis menurut AI", esc(jenis(d.get("jenis_prediksi"))), True), ("Data yang terbaca", isi),
             ("Diterima", esc(tgl(d.get("diterima_pada"))))],
            t=t, right_html=ui.progress("Keyakinan AI", f"{p:.0%}", p * 100, t)))
    ui.rows(dcards)
    with st.expander("Lihat isi asli dokumen"):
        did = st.selectbox("Pilih dokumen", [d.get("id_dokumen") for d in docs], key=f"ie_doc_{sid}")
        _, isi = xml("/api/xml/dokumen/teks", {"id_dokumen": did}, quiet=True)
        if isi:
            st.code(isi[0].get("teks") or "(dokumen kosong)", language="text")
        else:
            st.caption("Isi dokumen tidak tersedia.")
    with st.expander("Tabel dokumen (data mentah)"):
        table(docs, {"id_dokumen": "Dokumen", "jenis_prediksi": "Jenis (prediksi AI)", "keyakinan": "Keyakinan (0–1)",
                     "hasil_ekstraksi": "Hasil ekstraksi", "diterima_pada": "Diterima"})


with tabs[1]:
    readiness()

# ------------------------------------------------------------------------------ 3. Cek dokumen dengan AI
with tabs[2]:
    ui.hint("Coba sendiri cara AI membaca dokumen dagang: tempel teks dokumen (atau unggah berkas .txt), lalu AI "
            "menebak jenis dokumennya dan mengambil data penting seperti nomor invoice, kode HS, jumlah, dan nilai.",
            "bilah keyakinan = seberapa yakin AI dengan tebakannya. Di bawah 50% dokumen dianggap tidak dikenali. "
            "Hasil coba-coba ini tidak disimpan.")
    sample = ("COMMERCIAL INVOICE\nInvoice No: INV-0451-001\nSeller / Exporter: Shenzhen Microtech Co., Ltd\n"
              "Buyer / Consignee: PT ImportExport Corp\nHS Code: 8542.31\nQuantity: 120,000 pcs\n"
              "Total Amount: USD 480,000.00\nCountry of Origin: China")
    c1, c2 = st.columns([1.3, 1])
    with c1:
        text = st.text_area("Teks dokumen", sample, height=220, key="ie_text")
        up = st.file_uploader("Atau unggah berkas teks (opsional)", type=["txt"], key="ie_upload")
        if up is not None:
            text = up.getvalue().decode("utf-8", errors="replace")
            st.caption(f"Memakai isi berkas **{up.name}** ({len(text):,} karakter). Hapus berkas untuk memakai kotak teks.")
        go_btn = st.button("🔎 Baca dengan AI", type="primary")
    with c2:
        if go_btn:
            if not text.strip():
                st.warning("Teks dokumen masih kosong.")
            elif len(text) > MAX_DOC_CHARS:
                st.warning(f"Teks terlalu panjang ({len(text):,} karakter, maks {MAX_DOC_CHARS:,}).")
            else:
                res = call("POST", "/api/xml/dokumen/analisis", text=text)
                _, rows = parse(res, "analisis")
                if rows:
                    st.session_state["ie_last_analysis"] = (res, rows[0])
        last = st.session_state.get("ie_last_analysis")
        if not last:
            ui.empty("Hasil bacaan AI akan muncul di sini setelah kamu klik <b>Baca dengan AI</b>.")
        else:
            res, r = last
            p = num(r.get("keyakinan"))
            if r.get("dikenali") == "0":
                md(ui.ai_box(f"<b>Jenis dokumen tidak dikenali.</b> Keyakinan AI hanya {p:.0%} (batas "
                             f"{num(r.get('ambang_keyakinan'), 0.5):.0%}). Dokumen seperti ini tidak dihitung sebagai "
                             "dokumen wajib.", "Hasil bacaan AI"))
            else:
                md(ui.ai_box(f"AI menilai ini <b>{esc(jenis(r.get('jenis_prediksi')))}</b>.", "Hasil bacaan AI"))
            md(ui.meters([("Keyakinan AI", f"{p:.0%}", p * 100,
                           "green" if p >= 0.8 else ("yellow" if p >= 0.5 else "red"))]))
            fields = jval(r.get("hasil_ekstraksi"), {})
            if fields:
                md(ui.panel("Data yang berhasil diambil", "".join(
                    f"<div style='display:flex;justify-content:space-between;gap:12px;padding:7px 0;"
                    f"border-top:1px solid var(--ds-line);font-size:14.5px'><span style='color:#6b7280'>{esc(kk)}</span>"
                    f"<b style='text-align:right'>{esc(vv)}</b></div>" for kk, vv in fields.items()), "ekstraksi regex"))
            else:
                st.caption("Tidak ada data yang dapat diambil dari teks ini.")
            kand = jval(r.get("kandidat"), [])
            if kand:
                with st.expander("Tebakan lain dari AI"):
                    table([{"Jenis": jenis(kk.get("jenis")), "Peluang": f"{num(kk.get('p')):.1%}"} for kk in kand])
            with st.expander("Respons XML mentah"):
                st.code(res, language="xml")

    with st.expander("Seberapa akurat AI pembaca dokumen ini?"):
        _, mrows = xml("/api/xml/model", quiet=True)
        if mrows:
            m = mrows[0]
            ui.kpis([("Tebakan benar", f"{num(m.get('accuracy')):.1%}", "pada dokumen uji",
                      "Akurasi: persentase dokumen uji yang jenisnya ditebak benar.", ""),
                     ("Dokumen latih", m.get("n_train", "-"), "dokumen sintetis", "", ""),
                     ("Dokumen uji", m.get("n_test", "-"), "termasuk potongan & derau scan (OCR)", "", "")])
            labels, cm = jval(m.get("labels"), []), jval(m.get("confusion_matrix"), [])
            if labels and cm:
                names = [jenis(x) for x in labels]
                fig = px.imshow(cm, x=names, y=names, text_auto=True, color_continuous_scale="Blues",
                                labels=dict(x="Tebakan AI", y="Jenis sebenarnya"),
                                title="Tebakan AI vs jenis sebenarnya (diagonal = benar)")
                fig.update_layout(height=420, margin=dict(l=10, r=10, t=50, b=10), paper_bgcolor="rgba(0,0,0,0)")
                st.plotly_chart(fig, width="stretch")
            rep = {kk: v for kk, v in jval(m.get("report"), {}).items() if isinstance(v, dict)}
            if rep:
                st.caption("Rincian per jenis dokumen (precision = ketepatan tebakan, recall = berapa yang tertangkap).")
                st.dataframe(pd.DataFrame(rep).T.round(3), width="stretch")
            st.caption(f"Model: {m.get('model', '-')}.")
        else:
            st.caption("Metrik model belum tersedia.")


# ------------------------------------------------------------------- 4. Persetujuan & truk
@st.fragment(run_every=refresh)
def contracts():
    attrs, props = xml("/api/xml/ekspres/persetujuan")
    batas = attrs.get("batas_otonomi_agen_juta", "50")
    ui.hint(f"Kalau barang berisiko telat sampai pabrik, AI bisa mengusulkan truk <b>express</b> (lebih mahal, lebih "
            f"cepat). AI boleh menyetujui sendiri biaya tambahan sampai Rp{esc(batas)} jt per pengiriman; di atas itu "
            f"<b>kamu sebagai {HUMAN_ROLE}</b> yang memutuskan. Di sini juga ada kontrak truk dan pemberitahuan impor.",
            "bandingkan biaya tambahan dengan denda yang bisa dihindari. Kalau denda yang dihindari lebih besar, "
            "biasanya express layak disetujui.")
    waiting = [p for p in props if p.get("status") == "MENUNGGU"]
    ui.section("Menunggu keputusan kamu", f"{len(waiting)} usulan")
    if not waiting:
        ui.banner("ok", "Tidak ada usulan yang menunggu keputusan.", "Usulan baru muncul di sini secara otomatis.")
    for p in waiting:
        rid, sid = p.get("id_permintaan"), p.get("id_pengiriman")
        biaya, manfaat = num(p.get("biaya_tambahan_juta")), num(p.get("manfaat_juta"))
        layak = manfaat > biaya
        with st.container(border=True):
            md(f"<div class='ds-rtitle' style='margin-bottom:8px'>Truk express untuk {esc(sid)}"
               f"{ui.badge('MENUNGGU KEPUTUSAN', 'yellow')}</div>")
            ui.kpis([("Biaya tambahan", rp(biaya), "surcharge express", "", ""),
                     ("Denda yang dihindari", rp(manfaat), "kalau express dipakai", "", "green" if layak else ""),
                     ("Telat sebelum", f"{koma(p.get('telat_sebelum_jam'))} jam", "tanpa express", "", "red"),
                     ("Telat sesudah", f"{koma(p.get('telat_sesudah_jam'))} jam", "dengan express", "", "")])
            md(ui.ai_box(
                (f"Denda yang dihindari ({rp(manfaat)}) lebih besar dari biaya tambahan ({rp(biaya)}), jadi agen "
                 "menyarankan <b>setujui</b>." if layak else
                 f"Biaya tambahan ({rp(biaya)}) tidak lebih kecil dari denda yang dihindari ({rp(manfaat)}); "
                 "pertimbangkan dengan hati-hati.") + f" Biaya di atas Rp{esc(batas)} jt wajib diputuskan manusia.",
                "Rekomendasi AI, bukan keputusan"))
            note = st.text_input("Catatan keputusan (opsional)", key=f"ie_note_{rid}_{sid}",
                                 placeholder="mis. jalur produksi tidak boleh berhenti")
            c1, c2, _ = st.columns([1, 1, 3])
            for col, lbl, verdict, kind in ((c1, "✅ Setujui", "SETUJU", "primary"), (c2, "⛔ Tolak", "TOLAK", "secondary")):
                if col.button(lbl, key=f"ie_{verdict}_{rid}_{sid}", type=kind, width="stretch",
                              disabled=user["role"] != HUMAN_ROLE, help=f"Hanya {HUMAN_ROLE}"):
                    if call("POST", "/api/xml/ekspres/keputusan",
                            {"id_permintaan": rid, "id_pengiriman": sid, "keputusan": verdict, "petugas": user["name"],
                             "catatan": note}, role=user["role"]):
                        st.toast(f"Keputusan {verdict} untuk {sid} tercatat")
                        rerun_fragment()
    decided = [p for p in props if p.get("status") != "MENUNGGU"]
    if decided:
        with st.expander(f"Riwayat keputusan express ({len(decided)})"):
            table(decided, {"id_pengiriman": "Pengiriman", "id_permintaan": "Permintaan",
                            "biaya_tambahan_juta": "Biaya tambahan (jt)", "manfaat_juta": "Denda dihindari (jt)",
                            "status": "Keputusan", "diputuskan_oleh": "Oleh", "diputuskan_pada": "Pada",
                            "catatan": "Catatan"})

    _, ships = xml("/api/xml/pengiriman", quiet=True)
    stuck = [s.get("id_pengiriman") for s in ships if s.get("status_angkutan") == "PENAWARAN_DITOLAK"]
    if stuck:
        ui.section("Pengiriman tanpa truk")
        ui.banner("bad", f"{len(stuck)} pengiriman belum dapat truk: {esc(', '.join(stuck))}",
                  "Penawaran truk di atas batas harga kebijakan atau tidak ada yang menawar. Minta penawaran ulang ke "
                  "GlobalCargo.")
        for sid in stuck:
            if st.button(f"🔁 Minta penawaran ulang {sid}", key=f"ie_retender_{sid}", disabled=user["role"] != HUMAN_ROLE,
                         help=f"Hanya {HUMAN_ROLE}. Kirim permintaan penawaran (CFP) truk baru ke GlobalCargo."):
                if call("POST", "/api/xml/kontrak/tender-ulang", {"id_pengiriman": sid, "petugas": user["name"]},
                        role=user["role"]):
                    st.toast(f"Permintaan penawaran ulang untuk {sid} dikirim")
                    rerun_fragment()

    ui.section("Kontrak truk dengan GlobalCargo", "hasil lelang penawaran (Contract Net)")
    _, kt = xml("/api/xml/kontrak")
    if kt:
        ui.rows([ui.row_card(
            f"{esc(c.get('id_kontrak'))} — {esc(c.get('id_pengiriman'))}",
            [("Penyedia", esc(c.get("penyedia")), True), ("Jenis", esc(str(c.get("jenis") or "-").title())),
             ("Tarif per trip", rp(c.get("tarif_per_trip"))), ("Biaya tambahan", rp(c.get("biaya_tambahan_total"))),
             ("Dibuat", esc(tgl(c.get("dibuat_pada"))))],
            t="violet" if str(c.get("jenis") or "").upper().startswith("EKSPRES") else "blue",
            badge_html=ui.badge(esc(str(c.get("status") or "-").upper()), "blue")) for c in kt])
        with st.expander("Tabel kontrak (data mentah)"):
            table(kt, {"id_kontrak": "Kontrak", "id_pengiriman": "Pengiriman", "jenis": "Jenis", "penyedia": "Penyedia",
                       "tarif_per_trip": "Tarif/trip (jt)", "biaya_tambahan_total": "Biaya tambahan total (jt)",
                       "status": "Status", "id_permintaan": "Permintaan (CFP)", "dibuat_pada": "Dibuat"})
    else:
        ui.empty("Belum ada kontrak truk.")

    ui.section("Pemberitahuan impor (PIB) ke Bea Cukai")
    _, pib = xml("/api/xml/pemberitahuan-impor")
    table(pib, {"nomor_aju": "Nomor aju", "id_pengiriman": "Pengiriman", "dikirim_pada": "Dikirim", "status": "Status",
                "catatan": "Catatan"}, "Belum ada PIB yang diajukan.")


with tabs[3]:
    contracts()

# ------------------------------------------------------------------------------------------------ 5. Untuk Teknisi
with tabs[4]:
    ui.hint("Cara kerja sistem di balik layar: agen AI dan pesan antarperusahaan, data mentah API berformat XML, "
            "serta aturan akses dan catatan audit.", "pilih bagian yang ingin dilihat. Orang awam boleh melewati tab ini.")
    bagian = st.segmented_control("Pilih bagian", ["Agen AI & pesan", "Data mentah API (XML)", "Aturan akses & audit"],
                                  default="Agen AI & pesan", key="ie_tech_section") or "Agen AI & pesan"
    if bagian == "Agen AI & pesan":
        st.caption("Agen = program AI kecil yang bekerja otomatis (membaca dokumen, mengajukan PIB, memesan truk). "
                   "Di bawah ini pesan yang mereka kirim/terima dari perusahaan lain (format A2A).")
        ui.agents_panel(EID)
        ui.messages_panel(EID)
    elif bagian == "Data mentah API (XML)":
        st.caption("Format asli data ImportExport: XML dengan nama kolom berbahasa Indonesia.")
        ui.explorer(EID, {"Pesanan pembelian": ("/api/xml/pesanan", "xml"), "Pengiriman": ("/api/xml/pengiriman", "xml"),
                          "Dokumen & hasil ekstraksi": ("/api/xml/dokumen", "xml"),
                          "Kesiapan dokumen": ("/api/xml/kesiapan", "xml"), "Kontrak angkutan": ("/api/xml/kontrak", "xml"),
                          "Pemberitahuan impor (PIB)": ("/api/xml/pemberitahuan-impor", "xml"),
                          "Persetujuan express": ("/api/xml/ekspres/persetujuan", "xml"),
                          "Status pengiriman (shared)": ("/api/xml/shared/status-pengiriman", "xml"),
                          "KPI (shared)": ("/api/xml/kpi", "xml")})
        st.markdown("**Hasil schema mapping (XML → model kanonik ekosistem)**")
        raw = call("GET", "/api/xml/shared/status-pengiriman", quiet=True)
        if raw:
            try:
                table(sm.importexport_status(raw))
            except (ET.ParseError, KeyError, ValueError, TypeError) as exc:
                st.warning(f"Schema mapping gagal: {exc}")
    else:
        st.caption("Siapa boleh mengakses data apa (governance), dan catatan semua kejadian yang tidak bisa diubah "
                   "diam-diam (audit hash-chain).")
        ui.governance_panel(EID)
        st.divider()
        ui.audit_panel(EID)
