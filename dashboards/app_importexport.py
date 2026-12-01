"""Dashboard ImportExport Corp (port 8504). API native perusahaan ini berformat XML."""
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
from common.config import api_url  # noqa: E402
from dashboards import ui_common as ui  # noqa: E402

EID = "importexport"
HUMAN_ROLE = "Trade Officer"   # peran tunggal dashboard ini; server menolak aksi petugas dari peran lain
MAX_DOC_CHARS = 200_000
ui.setup(EID)
user = ui.login(EID)
ui.header(EID, user)
if not user:
    st.info("Silakan masuk melalui panel kiri (login simulasi).")
    st.stop()
refresh = ui.auto_refresh_toggle("rf_ie")

tabs = st.tabs(["📊 Ringkasan", "📑 Pengiriman & Kesiapan Dokumen", "🔎 Analisis Dokumen (NLP)", "🧠 Model NLP",
                "🤝 Kontrak, PIB & Persetujuan", "🤖 Agen & Pesan", "🗂️ Data Explorer (XML)", "🔒 Audit & Governance"])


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
            st.error(f"Server ImportExport ({api_url(EID)}) tidak dapat dihubungi: {exc.__class__.__name__}. "
                     "Pastikan `python run_all.py` sedang berjalan.")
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


def parse(raw: str | None, label: str = "") -> tuple[dict, list[dict]]:
    """XML -> (atribut root, daftar baris). XML kosong / rusak menghasilkan daftar kosong, bukan crash."""
    if not raw or not raw.strip():
        return {}, []
    try:
        return sm.xml_rows(raw)
    except ET.ParseError as exc:
        st.warning(f"Respons {label or 'server'} bukan XML yang valid ({exc}).")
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
        st.info(empty)
        return
    df = pd.DataFrame(rows)
    if columns:
        df = df[[c for c in columns if c in df.columns]].rename(columns=columns)
    st.dataframe(df, hide_index=True, width="stretch")


# ------------------------------------------------------------------------------------------------ Ringkasan
@st.fragment(run_every=refresh)
def overview():
    _, rows = xml("/api/xml/kpi")
    if not rows:
        return
    k = {kk: num(v) for kk, v in rows[0].items()}
    c = st.columns(6)
    c[0].metric("Dokumen lengkap", f"{int(k.get('dokumen_lengkap', 0))}/{int(k.get('jumlah_pengiriman', 0))}")
    c[1].metric("Deklarasi diajukan", int(k.get("deklarasi_diajukan", 0)))
    c[2].metric("Dirilis Bea Cukai", int(k.get("dirilis_pabean", 0)),
                delta=f"{int(k.get('ditahan_pabean', 0))} ditahan" if k.get("ditahan_pabean") else None, delta_color="inverse")
    c[3].metric("Total jam terlambat", f"{k.get('total_jam_terlambat', 0.0):g}")
    c[4].metric("Denda produksi", f"Rp{k.get('denda_produksi_juta', 0.0):g} jt")
    c[5].metric("Utilitas U_IE", f"{k.get('utilitas_U', 0.0):g} jt")
    waiting = int(k.get("menunggu_persetujuan_ekspres", 0))
    if waiting:
        st.warning(f"✋ {waiting} proposal express menunggu persetujuan {HUMAN_ROLE} "
                   "(tab **🤝 Kontrak, PIB & Persetujuan**).")
    attrs, ship = xml("/api/xml/shared/status-pengiriman")
    table(ship, {"id_pengiriman": "Pengiriman", "kapal_id": "Kapal", "jumlah_kontainer": "Kontainer",
                 "status_dokumen": "Dokumen", "skor_kesiapan": "Skor", "status_pabean": "Pabean", "jalur": "Jalur",
                 "waktu_rilis": "Rilis", "status_angkutan": "Angkutan", "eta_gudang_terakhir": "ETA gudang",
                 "batas_waktu": "Batas waktu PO", "terlambat_jam": "Telat (jam)", "ekspres": "Ekspres"})
    st.caption(f"Waktu simulasi {attrs.get('waktu_simulasi', '-')} · Sistem ERP ImportExport memakai skema berbahasa "
               "Indonesia & API XML; mitra melakukan schema mapping.")


with tabs[0]:
    overview()


# ------------------------------------------------------------------- Pengiriman & kesiapan dokumen
@st.fragment(run_every=refresh)
def readiness():
    _, ready = xml("/api/xml/kesiapan")
    if not ready:
        st.info("Data kesiapan dokumen belum tersedia.")
        return
    st.dataframe(pd.DataFrame([{"Pengiriman": r.get("id_pengiriman"), "Status": r.get("status"), "Skor": num(r.get("skor")),
                                "Wajib": ", ".join(jval(r.get("wajib"), [])),
                                "Kurang": ", ".join(jval(r.get("kurang"), [])) or "-"} for r in ready]),
                 hide_index=True, width="stretch")
    ids = [r.get("id_pengiriman") for r in ready]
    sid = st.selectbox("Detail rule engine untuk", ids, key="ie_ready_pick")
    r = next((x for x in ready if x.get("id_pengiriman") == sid), ready[0])
    sid = r.get("id_pengiriman")
    issues, warns = jval(r.get("isu"), []), jval(r.get("peringatan"), [])
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Hasil aturan R1–R7**")
        for chk in jval(r.get("aturan"), []):
            st.markdown(f"{'✅' if chk.get('passed') else '❌'} {chk.get('rule', '')}")
    with c2:
        for i in issues:
            st.error(i)
        for w in warns:
            st.warning(w)
        for f in jval(r.get("tidak_dikenali"), []):
            st.warning(f"Dokumen tidak dikenali model (diabaikan rule engine): {f}")
        if not issues:
            st.success("Tidak ada isu blocking")
    _, ships = xml("/api/xml/pengiriman", quiet=True)
    ship = next((s for s in ships if s.get("id_pengiriman") == sid), {})
    if r.get("status") == "COMPLETE" and ship and not ship.get("nomor_aju"):
        st.info(f"Dokumen {sid} lengkap tetapi PIB belum diajukan (kebijakan auto-submit mati atau bus belum tersedia).")
        if st.button(f"📨 Ajukan PIB {sid} ke Bea Cukai", key=f"ie_pib_{sid}", disabled=user["role"] != HUMAN_ROLE,
                     help=f"Hanya {HUMAN_ROLE}"):
            if call("POST", "/api/xml/pemberitahuan-impor/ajukan", {"id_pengiriman": sid, "petugas": user["name"]},
                    role=user["role"]):
                st.toast(f"PIB {sid} diajukan")
                rerun_fragment()
    st.markdown(f"**Dokumen {sid} & hasil ekstraksi NLP**")
    _, docs = xml("/api/xml/dokumen", {"id_pengiriman": sid})
    table(docs, {"id_dokumen": "Dokumen", "jenis_prediksi": "Jenis (prediksi)", "keyakinan": "Keyakinan",
                 "hasil_ekstraksi": "Hasil ekstraksi", "diterima_pada": "Diterima"}, "Belum ada dokumen untuk pengiriman ini.")
    if docs:
        did = st.selectbox("Lihat isi dokumen", [d.get("id_dokumen") for d in docs], key=f"ie_doc_{sid}")
        _, isi = xml("/api/xml/dokumen/teks", {"id_dokumen": did}, quiet=True)
        if isi:
            st.code(isi[0].get("teks") or "(dokumen kosong)", language="text")
        else:
            st.caption("Isi dokumen tidak tersedia.")


with tabs[1]:
    readiness()

# ------------------------------------------------------------------------------ Analisis dokumen (NLP)
with tabs[2]:
    st.markdown("Tempel teks dokumen perdagangan (atau unggah berkas `.txt`) untuk diklasifikasi "
                "(TF-IDF + Logistic Regression) & diekstrak (regex). Hasil analisis tidak disimpan.")
    sample = ("COMMERCIAL INVOICE\nInvoice No: INV-0451-001\nSeller / Exporter: Shenzhen Microtech Co., Ltd\n"
              "Buyer / Consignee: PT ImportExport Corp\nHS Code: 8542.31\nQuantity: 120,000 pcs\n"
              "Total Amount: USD 480,000.00\nCountry of Origin: China")
    up = st.file_uploader("Unggah berkas teks (opsional)", type=["txt"], key="ie_upload")
    text = st.text_area("Teks dokumen", sample, height=200, key="ie_text")
    if up is not None:
        text = up.getvalue().decode("utf-8", errors="replace")
        st.caption(f"Memakai isi berkas **{up.name}** ({len(text):,} karakter). Hapus berkas untuk memakai kotak teks.")
    if st.button("🔎 Analisis", type="primary"):
        if not text.strip():
            st.warning("Teks dokumen masih kosong.")
        elif len(text) > MAX_DOC_CHARS:
            st.warning(f"Teks terlalu panjang ({len(text):,} karakter, maks {MAX_DOC_CHARS:,}).")
        else:
            res = call("POST", "/api/xml/dokumen/analisis", text=text)
            _, rows = parse(res, "analisis")
            if rows:
                r = rows[0]
                p = num(r.get("keyakinan"))
                if r.get("dikenali") == "0":
                    st.warning(f"Jenis dokumen **tidak dikenali**: keyakinan model hanya {p:.1%} "
                               f"(ambang {num(r.get('ambang_keyakinan'), 0.5):.0%}). Dokumen seperti ini tidak dihitung "
                               "sebagai dokumen wajib oleh rule engine.")
                else:
                    st.success(f"Jenis dokumen: **{r.get('jenis_prediksi')}** (keyakinan {p:.1%})")
                c1, c2 = st.columns(2)
                with c1:
                    st.markdown("**Kandidat teratas**")
                    table([{"Jenis": k.get("jenis"), "Probabilitas": f"{num(k.get('p')):.1%}"}
                           for k in jval(r.get("kandidat"), [])], empty="-")
                with c2:
                    st.markdown("**Hasil ekstraksi field**")
                    fields = jval(r.get("hasil_ekstraksi"), {})
                    if fields:
                        st.json(fields)
                    else:
                        st.caption("Tidak ada field yang dapat diekstrak dari teks ini.")
                with st.expander("Respons XML mentah"):
                    st.code(res, language="xml")

# --------------------------------------------------------------------------------------- Model NLP
with tabs[3]:
    _, rows = xml("/api/xml/model")
    if rows:
        m = rows[0]
        st.metric("Akurasi uji", f"{num(m.get('accuracy')):.1%}")
        st.caption(f"{m.get('model', '-')} · latih {m.get('n_train', '-')} · uji {m.get('n_test', '-')} dokumen sintetis "
                   "(termasuk fragmen & derau OCR)")
        labels, cm = jval(m.get("labels"), []), jval(m.get("confusion_matrix"), [])
        if labels and cm:
            fig = px.imshow(cm, x=labels, y=labels, text_auto=True, color_continuous_scale="Blues",
                            labels=dict(x="Prediksi", y="Aktual"), title="Confusion matrix")
            st.plotly_chart(fig, width="stretch")
        rep = {k: v for k, v in jval(m.get("report"), {}).items() if isinstance(v, dict)}
        if rep:
            st.dataframe(pd.DataFrame(rep).T.round(3), width="stretch")
    else:
        st.info("Metrik model belum tersedia.")


# ------------------------------------------------------------------- Kontrak, PIB & persetujuan manusia
@st.fragment(run_every=refresh)
def contracts():
    attrs, props = xml("/api/xml/ekspres/persetujuan")
    waiting = [p for p in props if p.get("status") == "MENUNGGU"]
    st.markdown(f"#### ✋ Persetujuan express oleh {HUMAN_ROLE}")
    st.caption(f"Agen hanya boleh menyetujui sendiri surcharge express sampai Rp{attrs.get('batas_otonomi_agen_juta', '50')} jt "
               "per pengiriman. Di atas itu agen merekomendasikan, manusia yang memutuskan.")
    if not waiting:
        st.success("Tidak ada proposal yang menunggu keputusan.")
    for p in waiting:
        rid, sid = p.get("id_permintaan"), p.get("id_pengiriman")
        with st.container(border=True):
            c1, c2, c3 = st.columns([3, 1, 1])
            c1.markdown(f"**{sid}** · permintaan `{rid}` · surcharge **Rp{num(p.get('biaya_tambahan_juta')):g} jt** vs denda "
                        f"dihindari **Rp{num(p.get('manfaat_juta')):g} jt** · keterlambatan "
                        f"{num(p.get('telat_sebelum_jam')):g} j → {num(p.get('telat_sesudah_jam')):g} j")
            note = c1.text_input("Catatan", key=f"ie_note_{rid}_{sid}", label_visibility="collapsed",
                                 placeholder="Catatan keputusan (opsional)")
            for col, label, verdict in ((c2, "✅ Setujui", "SETUJU"), (c3, "⛔ Tolak", "TOLAK")):
                if col.button(label, key=f"ie_{verdict}_{rid}_{sid}", disabled=user["role"] != HUMAN_ROLE,
                              help=f"Hanya {HUMAN_ROLE}"):
                    if call("POST", "/api/xml/ekspres/keputusan",
                            {"id_permintaan": rid, "id_pengiriman": sid, "keputusan": verdict, "petugas": user["name"],
                             "catatan": note}, role=user["role"]):
                        st.toast(f"Keputusan {verdict} untuk {sid} tercatat")
                        rerun_fragment()
    decided = [p for p in props if p.get("status") != "MENUNGGU"]
    if decided:
        with st.expander(f"Riwayat keputusan ({len(decided)})"):
            table(decided, {"id_pengiriman": "Pengiriman", "id_permintaan": "Permintaan", "biaya_tambahan_juta": "Surcharge (jt)",
                            "manfaat_juta": "Manfaat (jt)", "status": "Keputusan", "diputuskan_oleh": "Oleh",
                            "diputuskan_pada": "Pada", "catatan": "Catatan"})
    st.markdown("#### Kontrak angkutan (Contract Net dengan GlobalCargo)")
    _, kt = xml("/api/xml/kontrak")
    table(kt, {"id_kontrak": "Kontrak", "id_pengiriman": "Pengiriman", "jenis": "Jenis", "penyedia": "Penyedia",
               "tarif_per_trip": "Tarif/trip (jt)", "biaya_tambahan_total": "Surcharge total (jt)", "status": "Status",
               "id_permintaan": "Permintaan (CFP)", "dibuat_pada": "Dibuat"}, "Belum ada kontrak.")
    _, ships = xml("/api/xml/pengiriman", quiet=True)
    stuck = [s.get("id_pengiriman") for s in ships if s.get("status_angkutan") == "PENAWARAN_DITOLAK"]
    if stuck:
        st.warning(f"Tanpa kontrak angkutan (penawaran di atas batas harga kebijakan / tidak ditawarkan): {', '.join(stuck)}. "
                   f"Perlu tindak lanjut {HUMAN_ROLE}.")
        for sid in stuck:
            if st.button(f"🔁 Minta penawaran ulang {sid}", key=f"ie_retender_{sid}", disabled=user["role"] != HUMAN_ROLE,
                         help=f"Hanya {HUMAN_ROLE}. Kirim CFP trucking baru ke GlobalCargo."):
                if call("POST", "/api/xml/kontrak/tender-ulang", {"id_pengiriman": sid, "petugas": user["name"]},
                        role=user["role"]):
                    st.toast(f"CFP trucking ulang untuk {sid} dikirim")
                    rerun_fragment()
    st.markdown("#### Pemberitahuan Impor (PIB) yang diajukan ke Customs")
    _, pib = xml("/api/xml/pemberitahuan-impor")
    table(pib, {"nomor_aju": "Nomor aju", "id_pengiriman": "Pengiriman", "dikirim_pada": "Dikirim", "status": "Status",
                "catatan": "Catatan"}, "Belum ada PIB yang diajukan.")


with tabs[4]:
    contracts()

with tabs[5]:
    ui.agents_panel(EID)
    st.markdown("#### Pesan A2A yang melibatkan ImportExport")
    ui.messages_panel(EID)

with tabs[6]:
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

with tabs[7]:
    ui.governance_panel(EID)
    st.divider()
    ui.audit_panel(EID)
