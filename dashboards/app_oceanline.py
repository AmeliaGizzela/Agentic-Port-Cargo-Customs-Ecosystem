"""Dashboard OceanLine Shipping (port 8501) - role tunggal: Fleet Operator.

Didesain supaya mudah dimengerti orang awam (lihat docs/REDESAIN_OCEANLINE.md):
satu tab menjawab satu pertanyaan, istilah teknis diterjemahkan, detail teknis disembunyikan.
Tampilan memakai komponen HTML + CSS sendiri (kartu kapal, status, tahap perjalanan, rentang waktu, chat negosiasi).

Semua panggilan ke API OceanLine memakai kunci OceanLine sendiri (pemilik selalu boleh membaca datanya sendiri).
Kunci perusahaan lain hanya dipakai di tab Untuk Teknisi > Manifest untuk mendemonstrasikan kebijakan akses.
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402
import plotly.express as px  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
import requests  # noqa: E402
import streamlit as st  # noqa: E402

from dashboards import ui_common as ui  # noqa: E402
from common import timeutil as tu  # noqa: E402
from common.config import API_KEYS, api_url, dash_url  # noqa: E402

EID = "oceanline"
ROLE = "Fleet Operator"
PORT = {"lat": -6.10, "lon": 106.88, "name": "Pelabuhan Nusa Raya"}
COLOR = {"Kapal OceanLine": "#2F80ED", "Kapal perusahaan lain": "#F2994A", "Pelabuhan": "#EB5757",
         "Kapal sungguhan (AIS)": "#9AA5B1"}
STATUS_COLOR = {"ok": "#1f9d63", "warn": "#e8a33d", "bad": "#e5484d"}   # = ui_common.STRIPE green/yellow/red
KN_TO_KMH = 1.852

ISTILAH = {
    "eta": "Perkiraan tiba (ETA = Estimated Time of Arrival).",
    "mae": "Rata-rata selisih antara perkiraan AI dan kenyataan pada data uji (MAE = Mean Absolute Error).",
    "r2": "Seberapa cocok model dengan data, 100% = sempurna (R²).",
    "rentang": "Paling cepat (P10) sampai paling lambat (P90): 8 dari 10 kali hasil sebenarnya ada di rentang ini.",
    "aspirasi": "Batas kerugian yang masih mau diterima OceanLine. Tiap ronde batas ini makin longgar supaya cepat sepakat.",
    "kongesti": "Kepadatan pelabuhan: 0 = sepi, 1 = sangat padat.",
    "teu": "TEU = satuan kontainer ukuran 20 kaki.",
}
STRATEGI = {"static": "Jadwal tetap", "local": "Atur sendiri", "collaborative": "Kerja sama dengan pelabuhan"}
FITUR = {"distanceNm": "Jarak ke pelabuhan", "plannedSpeedKn": "Kecepatan rencana", "windKn": "Angin",
         "waveM": "Gelombang", "currentKn": "Arus laut", "congestionIdx": "Kepadatan pelabuhan",
         "vesselTeu": "Ukuran kapal"}
TAHAP = ["Berlayar", "Menunggu dermaga", "Sandar & bongkar", "Selesai"]

# Gaya dasar (warna, kartu, header, sidebar, tab) dari design system bersama di ui_common (docs/STANDAR_UI.md).
# Di sini hanya elemen khas OceanLine: rentang prediksi, chat negosiasi, kartu opsi jadwal, kotak keputusan.
CSS = """
<style>
.ol-pred {border:1px solid var(--ds-line); border-radius:var(--ds-r); background:#fff; position:relative; overflow:hidden;
  padding:16px 22px 16px 28px; margin-bottom:12px; display:grid; grid-template-columns:170px 190px 1fr; gap:20px; align-items:center;}
.ol-pred:before {content:""; position:absolute; left:0; top:0; bottom:0; width:6px; background:var(--accent);}
@media (max-width:900px) {.ol-pred {grid-template-columns:1fr;}}
.ol-pred .name {font-size:17px; font-weight:600; margin-bottom:6px;}
.ol-pred .time {font-size:30px; font-weight:700; line-height:1;}
.ol-pred .time small {display:block; font-size:12.5px; font-weight:400; color:var(--ds-muted); margin-top:6px;}
.ol-range {position:relative; height:10px; background:#e3e5e8; border-radius:999px; margin:8px 0 6px;}
.ol-range .ontime {position:absolute; left:0; top:0; bottom:0; background:#cfeedd; border-radius:999px 0 0 999px;}
.ol-range .band {position:absolute; top:0; bottom:0; background:color-mix(in srgb, var(--accent) 45%, transparent); border-radius:999px;}
.ol-range .mark {position:absolute; top:-4px; width:18px; height:18px; margin-left:-9px; border-radius:50%;
  background:var(--accent); border:3px solid #fff; box-shadow:0 1px 4px rgba(0,0,0,.3);}
.ol-range-lbl {display:flex; justify-content:space-between; font-size:12.5px; color:var(--ds-muted);}
.ol-why {font-size:14px; margin-top:8px; color:#4b5058;}
.ol-chat {display:flex; flex-direction:column; gap:10px; margin:6px 0 12px;}
.ol-msg {display:flex; gap:10px; align-items:flex-end; max-width:86%;}
.ol-msg .av {width:34px; height:34px; border-radius:50%; display:grid; place-items:center; font-size:16px; flex:none; background:#eceef0;}
.ol-msg .bub {border-radius:14px; padding:10px 14px; font-size:14.5px; line-height:1.5; background:var(--ds-soft); border:1px solid var(--ds-line);}
.ol-msg .who {font-size:12.5px; font-weight:700; color:var(--ds-muted); margin-bottom:2px;}
.ol-msg.right {align-self:flex-end; flex-direction:row-reverse;}
.ol-msg.right .bub {background:#e8effd; border-color:#c9d8fb;} .ol-msg.right .av {background:#d6e3fc;}
.ol-msg.mid {align-self:center;} .ol-msg.mid .bub {background:#f1ebfd; border-color:#ddd5fb;}
.ol-deal {display:inline-flex; gap:8px; align-items:center; background:#e7f6ee; color:#1f9d63; border:1px solid #bfe6d1;
  border-radius:999px; padding:6px 14px; font-weight:700; font-size:14px; align-self:center;}
.ol-neg-head {display:flex; justify-content:space-between; align-items:center; gap:10px; flex-wrap:wrap; margin-bottom:2px;}
.ol-neg-head b {font-size:17px;} .ol-neg-head span {font-size:13.5px; color:var(--ds-muted);}
.ol-cards {display:grid; grid-template-columns:repeat(auto-fill,minmax(240px,1fr)); gap:14px; margin-bottom:14px;}
.ol-card {border:1px solid var(--ds-line); border-radius:var(--ds-r); background:#fff; padding:16px 18px 12px 24px;
  position:relative; overflow:hidden;}
.ol-card:before {content:""; position:absolute; left:0; top:0; bottom:0; width:6px; background:var(--accent);}
.ol-card .top {display:flex; justify-content:space-between; align-items:center; gap:8px; flex-wrap:wrap;}
.ol-card .name {font-size:17px; font-weight:600;}
.ol-opt-note {font-size:13.5px; margin:6px 0 2px; color:#4b5058;}
.ol-cost {margin:8px 0 6px;} .ol-cost span {display:block; font-size:13px; color:var(--ds-muted);}
.ol-cost b {display:block; font-size:24px; font-weight:700; color:var(--accent);}
.ol-vrow {border-top:1px solid var(--ds-line); padding:8px 0;}
.ol-vrow .vn {font-size:14px; font-weight:600;} .ol-vrow .vt {font-size:13.5px; color:var(--ds-muted); margin:1px 0 4px;}
.ol-inbox {border:1px solid #c9d8fb; background:#f5f8ff; border-radius:var(--ds-r); padding:16px 20px; margin:6px 0 14px;
  font-size:15px; line-height:1.6;}
.ol-inbox-head {font-size:17px; font-weight:700; margin-bottom:4px;}
.ol-berths {display:grid; grid-template-columns:repeat(auto-fill,minmax(230px,1fr)); gap:12px; margin-bottom:8px;}
.ol-berth {border:1px solid var(--ds-line); background:#fff; border-radius:12px; padding:12px 16px;}
.ol-berth .b {font-size:12.5px; font-weight:700; color:var(--ds-muted); letter-spacing:.04em;}
.ol-berth .t {font-size:21px; font-weight:700; margin:2px 0;} .ol-berth .s {font-size:13.5px; color:var(--ds-muted);}
.ol-explain {font-size:15px; line-height:1.6;} .ol-explain ul, .ol-explain ol {margin:4px 0 10px 20px;}
.ol-explain .muted {color:var(--ds-muted); font-size:13px;}
</style>
"""

ui.setup(EID)
st.markdown(CSS, unsafe_allow_html=True)
user = ui.login(EID)
if not user:
    ui.page_header(EID, "Dashboard armada kapal",
                   "Masuk lewat panel kiri untuk mulai. Ini login simulasi, cukup klik <b>Masuk</b>.")
    st.stop()
refresh = ui.auto_refresh_toggle("rf_ol")

# ----------------------------------------------------------------------------- util
esc, md = ui.esc, ui.md


def wib(utc_z: str | None) -> str:
    if not utc_z:
        return "-"
    try:
        return f"{tu.clock(tu.from_utc_z(utc_z))} WIB"
    except Exception:
        return str(utc_z)


def jam(utc_z: str | None) -> str:
    """Jam saja tanpa 'WIB' (untuk angka besar)."""
    return wib(utc_z).replace(" WIB", "")


def hours(utc_z: str | None) -> float | None:
    try:
        return tu.from_utc_z(utc_z) if utc_z else None
    except Exception:
        return None


def fmt_jam(h: float | None) -> str:
    if h is None:
        return "-"
    menit = int(round(abs(h) * 60))
    j, m = divmod(menit, 60)
    if j and m:
        return f"{j} jam {m} menit"
    return f"{j} jam" if j else f"{m} menit"


def status_telat(h: float | None) -> tuple[str, str]:
    if h is None or h < 0.5:
        return "Tepat waktu", "ok"
    return (f"Telat {fmt_jam(h)}", "warn") if h < 2 else (f"Telat {fmt_jam(h)}", "bad")


def kecepatan(kn: float | None) -> str:
    return "-" if kn is None else f"{kn:g} knot (±{kn * KN_TO_KMH:.0f} km/jam)"


def rp(jt: float | None) -> str:
    return "-" if jt is None else f"Rp{jt:,.1f} jt".replace(",", "X").replace(".", ",").replace("X", ".")


def koma(x: float) -> str:
    return f"{x:g}".replace(".", ",")


def tahap_kapal(v: dict, now_h: float | None) -> int:
    eta = hours(v.get("currentEtaUtc"))
    bw = v.get("berthWindow") or {}
    start, end = hours(bw.get("startUtc")), hours(bw.get("endUtc"))
    if now_h is None or eta is None or now_h < eta:
        return 0
    if end is not None and now_h >= end:
        return 3
    if start is not None and now_h >= start:
        return 2
    return 1


def alasan_telat(weather: dict | None, features: dict | None) -> str:
    w = dict(features or {}) | dict(weather or {})
    sebab = []
    if (w.get("waveM") or 0) >= 2.5:
        sebab.append(f"gelombang tinggi {koma(w['waveM'])} m")
    if (w.get("windKn") or 0) >= 25:
        sebab.append(f"angin kencang {koma(w['windKn'])} knot")
    if (w.get("currentKn") or 0) <= -0.5:
        sebab.append("arus laut berlawanan arah")
    if (w.get("congestionIdx") or 0) >= 0.6:
        sebab.append("pelabuhan sedang padat")
    return ("Karena " + ", ".join(sebab) + ".") if sebab else "Cuaca dan laut normal."


# ----------------------------------------------------------------------------- komponen
hint, banner, kpis = ui.hint, ui.banner, ui.kpis   # komponen bersama (docs/STANDAR_UI.md)


def card_kapal(v: dict, now_h: float | None) -> str:
    """Kartu baris kapal: pola yang sama dengan antrian petugas Customs."""
    teks, lvl = status_telat(v.get("delayHours"))
    bw = v.get("berthWindow") or {}
    dermaga = (f"Dermaga {esc(bw['berthId'])}<small>{jam(bw.get('startUtc'))} – {jam(bw.get('endUtc'))} WIB</small>"
               if bw.get("berthId") else "Belum dijadwalkan")
    sched = jam(v["voyage"]["scheduledEtaUtc"])
    tiba = wib(v.get("currentEtaUtc"))
    tiba_sub = f"<small>jadwal awal {sched} WIB</small>" if lvl != "ok" else ""
    idx = tahap_kapal(v, now_h)
    prog = ui.progress(f"Tahap: <b>{TAHAP[idx]}</b>", f"{idx + 1} dari {len(TAHAP)}", (idx + 1) / len(TAHAP) * 100, "blue")
    return ui.row_card(f"{esc(v['vesselId'])} — {esc(v['name'])}",
                       [("Perkiraan tiba", f"{tiba}{tiba_sub}", True), ("Sandar", dermaga),
                        ("Muatan impor", f"{v['cargo']['importContainers']} kontainer"),
                        ("Status", f"{ui.dot(lvl)}{teks}")],
                       t=lvl, badge_html=ui.badge(teks.upper() if lvl == "ok" else "TERLAMBAT", lvl), right_html=prog)


def kosong(apa: str, skenario: str = "S1 – Cuaca buruk") -> None:
    ui.empty(f"<b>{apa}</b><br>Data muncul setelah ada kejadian di simulasi:<br>"
             f"1. Buka <a href='{dash_url('control_center')}' target='_blank'>Control Center</a> lalu masuk.<br>"
             f"2. Pilih tab <b>Jalankan Skenario</b>, pilih skenario <b>{skenario}</b>.<br>"
             f"3. Klik <b>Reset &amp; jalankan skenario</b>, lalu kembali ke halaman ini.")


def plot_style(fig: go.Figure, height: int) -> go.Figure:
    fig.update_layout(height=height, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family="Inter, sans-serif", size=13), margin=dict(l=10, r=10, t=40, b=10))
    fig.update_xaxes(gridcolor="rgba(127,127,127,.15)", zeroline=False)
    fig.update_yaxes(gridcolor="rgba(127,127,127,.15)", zeroline=False)
    return fig


def call(target_eid: str, as_eid: str, method: str = "GET", path: str = "", body: dict | None = None):
    """Panggilan mentah (tanpa st.error) untuk uji kebijakan akses: kembalikan (status_code, teks singkat)."""
    try:
        h = {"X-API-Key": API_KEYS[as_eid]}
        if method == "GET":
            r = requests.get(f"{api_url(target_eid)}{path}", headers=h, timeout=10)
        else:
            r = requests.post(f"{api_url(target_eid)}{path}", json=body or {}, headers=h, timeout=10)
        return r.status_code, r.text[:200]
    except Exception as exc:
        return None, str(exc)


# ----------------------------------------------------------------------------- header
cfg = ui.get(EID, "/admin/config", quiet=True) or {}
ui.page_header(EID, "Pantau kapal, jam tiba, dan jadwal sandar",
               "AI memperkirakan keterlambatan kapal dan menawar jadwal dermaga dengan pelabuhan; "
               "keputusan bisa diambil alih karyawan OceanLine.",
               page="Dashboard armada",
               chips=[f"🕒 Waktu simulasi {ui.clock(cfg.get('sim_time_h'))} WIB",
                      f"🤝 Mode: {STRATEGI.get(cfg.get('strategy'), cfg.get('strategy', '-'))}",
                      f"👤 {esc(user['role'])}"])

tabs = st.tabs(["Hari Ini", "Di Mana Kapalnya?", "Kapan Tiba?", "Jadwal Sandar", "Untuk Teknisi"])


# ----------------------------------------------------------------------------- 1. Hari Ini
@st.fragment(run_every=refresh)
def hari_ini():
    hint("Kondisi semua kapal OceanLine hari ini dalam sekali lihat: ada yang telat atau tidak, kapan tiba, "
         "dan di dermaga mana kapal akan sandar.",
         "garis warna di kiri kartu: <b style='color:#1f9d63'>hijau</b> tepat waktu · "
         "<b style='color:#b7791f'>kuning</b> telat kurang dari 2 jam · <b style='color:#e5484d'>merah</b> telat 2 jam "
         "atau lebih. Bilah biru = tahap perjalanan kapal (berlayar → menunggu dermaga → sandar → selesai).")
    k = ui.get(EID, "/api/v1/shared/kpi")
    v = ui.get(EID, "/api/v1/vessels")
    if not k or not v:
        banner("bad", "Server OceanLine (port 8001) belum menyala.", "Jalankan <code>python run_all.py</code>, lalu muat ulang.")
        return
    lk = k["localKpi"]
    now_h = hours(v.get("simTimeUtc"))
    own = [x for x in v["vessels"] if x["ownFleet"]]
    others = [x for x in v["vessels"] if not x["ownFleet"]]
    late = [x for x in own if status_telat(x.get("delayHours"))[1] != "ok"]

    ui.summary_cards([
        ("Kapal dipantau", f"{lk['vesselsTracked']} Kapal", "blue", "≡", "armada OceanLine"),
        ("Kapal terlambat", f"{lk['vesselsDelayed']} Kapal", "orange" if lk["vesselsDelayed"] else "green",
         "!" if lk["vesselsDelayed"] else "✓", "telat 30 menit atau lebih"),
        ("Biaya akibat menunggu", rp(lk["waitingCostJt"]), "red" if lk["waitingCostJt"] else "green", "Rp",
         "bahan bakar & sewa kapal selama menunggu dermaga")])

    waiting = sum(1 for g in (ui.get(EID, "/api/v1/negotiations", quiet=True) or {}).get("negotiations", [])
                  if g.get("status") == "WAITING_HUMAN")
    if not late:
        teks = f"Semua <b>{len(own)}</b> kapal OceanLine tepat waktu. Tidak ada jadwal sandar yang perlu diubah."
    else:
        nama = ", ".join(f"<b>{esc(x['vesselId'])}</b> telat {fmt_jam(x['delayHours'])}" for x in late)
        tindak = ("Jadwal sandar sudah disepakati ulang dengan pelabuhan."
                  if lk["negotiationsAgreed"] else "Jadwal dermaga sedang diatur ulang dengan SmartPort.")
        teks = f"<b>{len(late)}</b> dari {len(own)} kapal terlambat ({nama}). {tindak}"
    if waiting:
        teks += f" <b>{waiting} tawaran jadwal</b> menunggu keputusan kamu di tab <b>Jadwal Sandar</b>."
    ui.insight(teks, "Ringkasan AI hari ini")

    kpis([("Waktu tunggu dermaga", f"{koma(lk['totalWaitingHours'])} jam", "total semua kapal",
           "Jumlah waktu semua kapal menunggu dermaga kosong.", ""),
          ("Telat berangkat", f"{koma(lk['lateDepartureHours'])} jam", "dari jadwal berangkat",
           "Total keterlambatan kapal meninggalkan pelabuhan (bisa kena denda pelanggan).",
           "red" if lk["lateDepartureHours"] else ""),
          ("Tawar-menawar jadwal", lk["negotiations"], f"{lk['negotiationsAgreed']} sudah sepakat",
           "Negosiasi jadwal sandar dengan SmartPort.", ""),
          ("Menunggu keputusan kamu", waiting, "tawaran jadwal", "Hanya ada bila mode 'Saya yang memutuskan' menyala.",
           "yellow" if waiting else "")])

    ui.section("Kapal kami", f"{len(own)} kapal · urut dari yang paling telat")
    ui.rows([card_kapal(x, now_h) for x in sorted(own, key=lambda x: -(x.get("delayHours") or 0))])

    with st.expander("Lihat semua kapal dalam tabel"):
        st.dataframe(pd.DataFrame([{
            "Kapal": x["vesselId"], "Nama": x["name"], "Perusahaan": x["operator"],
            "Milik": "OceanLine" if x["ownFleet"] else "Perusahaan lain",
            "Jadwal tiba": wib(x["voyage"]["scheduledEtaUtc"]), "Perkiraan tiba": wib(x["currentEtaUtc"]),
            "Status": status_telat(x.get("delayHours"))[0],
            "Dermaga": (x.get("berthWindow") or {}).get("berthId") or "belum ada",
            "Mulai sandar": wib((x.get("berthWindow") or {}).get("startUtc")),
            "Kontainer impor": x["cargo"]["importContainers"]} for x in v["vessels"]]),
            hide_index=True, width="stretch")
    if others:
        with st.expander(f"Kapal perusahaan pelayaran lain ({len(others)}) yang juga antre di pelabuhan"):
            st.caption("Bukan milik OceanLine, tapi memakai dermaga yang sama, jadi ikut memengaruhi jadwal kita.")
            st.dataframe(pd.DataFrame([{"Kapal": x["vesselId"], "Nama": x["name"], "Perusahaan": x["operator"],
                                        "Perkiraan tiba": wib(x["currentEtaUtc"]),
                                        "Status": status_telat(x.get("delayHours"))[0]} for x in others]),
                         hide_index=True, width="stretch")


with tabs[0]:
    hari_ini()

# ----------------------------------------------------------------------------- 2. Di Mana Kapalnya?
with tabs[1]:
    hint("Posisi kapal di peta dan sisa perjalanannya menuju pelabuhan.",
         "<b style='color:#2F80ED'>biru</b> kapal OceanLine · <b style='color:#F2994A'>oranye</b> kapal perusahaan lain · "
         "<b style='color:#EB5757'>merah</b> pelabuhan · <b style='color:#9AA5B1'>abu-abu</b> kapal sungguhan dari data "
         "satelit (AIS), hanya gambaran lalu lintas laut. Garis = sisa perjalanan. Arahkan kursor ke titik untuk detail.")
    v = ui.get(EID, "/api/v1/vessels")
    if v:
        c1, c2, c3 = st.columns([1.2, 1, 2.5])
        map_view = c1.segmented_control("Tampilan peta", ["Peta jalan", "Satelit"], default="Peta jalan",
                                        key="ol_map_view") or "Peta jalan"
        show_ais = c2.toggle("Kapal sungguhan (AIS)", value=True, key="ol_ais",
                             help="Posisi kapal sungguhan di Laut Jawa dari AISStream.io. Bukan bagian simulasi.")
        ais = ui.get(EID, "/api/v1/ais/live", quiet=True) if show_ais else None
        if show_ais and ais is None:
            c3.caption("Data kapal sungguhan tidak tersedia. Peta tetap menampilkan kapal simulasi.")
        elif ais:
            msg = {"connected": f"🟢 Kapal sungguhan: {ais.get('count', 0)} kapal terlihat (sumber {ais.get('source')}).",
                   "disabled": "⚪ Kapal sungguhan tidak aktif (butuh kunci gratis aisstream.io di file .env).",
                   "connecting": "🟡 Menghubungkan ke data kapal sungguhan (20–30 detik)..."}
            c3.caption(msg.get(ais["status"], f"🔴 Data kapal sungguhan bermasalah: {ais.get('lastError') or ais['status']}"))

        sim = pd.DataFrame([{"Kapal": x["vesselId"], "Nama": x["name"], "lat": x["livePosition"]["lat"],
                             "lon": x["livePosition"]["lon"], "Perkiraan tiba": wib(x["currentEtaUtc"]),
                             "Kecepatan": kecepatan(x["voyage"]["plannedSpeedKn"]),
                             "Status": status_telat(x.get("delayHours"))[0],
                             "Jenis": "Kapal OceanLine" if x["ownFleet"] else "Kapal perusahaan lain"}
                            for x in v["vessels"]])
        port = pd.DataFrame([{"Kapal": "PELABUHAN", "Nama": PORT["name"], "lat": PORT["lat"], "lon": PORT["lon"],
                              "Perkiraan tiba": "", "Kecepatan": "", "Status": "", "Jenis": "Pelabuhan"}])
        frames = [sim, port]
        ais_vessels = (ais or {}).get("vessels") or []
        if ais_vessels:
            frames.append(pd.DataFrame([{"Kapal": a["shipName"], "Nama": a["shipName"] or f"MMSI {a['mmsi']}",
                                         "lat": a["lat"], "lon": a["lon"], "Perkiraan tiba": "",
                                         "Kecepatan": kecepatan(a.get("speedKn")), "Status": "",
                                         "Jenis": "Kapal sungguhan (AIS)"} for a in ais_vessels]))
        allpts = pd.concat(frames, ignore_index=True)
        hover = {"Kapal": False, "Perkiraan tiba": True, "Kecepatan": True, "Status": True,
                 "lat": False, "lon": False, "Jenis": True}
        try:
            fig = px.scatter_map(allpts, lat="lat", lon="lon", color="Jenis", hover_name="Nama", text="Kapal",
                                 hover_data=hover, zoom=5.2, center={"lat": -4.6, "lon": 107.2},
                                 map_style="carto-positron", color_discrete_map=COLOR)
            if map_view == "Satelit":
                fig.update_layout(map_style="white-bg", map_layers=[{
                    "below": "traces", "sourcetype": "raster",
                    "source": ["https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"],
                    "sourceattribution": "Esri, Maxar, Earthstar Geographics, and the GIS User Community"}])
            fig.update_traces(marker=dict(size=14), mode="markers+text", textposition="top center",
                              textfont=dict(size=12, color="#ffffff" if map_view == "Satelit" else "#1d2330"))
            fig.update_traces(selector=dict(name="Kapal sungguhan (AIS)"), marker=dict(size=6, opacity=0.55),
                              mode="markers")
            for x in v["vessels"]:
                if x["ownFleet"]:
                    fig.add_trace(go.Scattermap(lat=[x["livePosition"]["lat"], PORT["lat"]],
                                                lon=[x["livePosition"]["lon"], PORT["lon"]], mode="lines",
                                                line=dict(width=2, color=COLOR["Kapal OceanLine"]), opacity=0.6,
                                                hoverinfo="skip", showlegend=False))
        except AttributeError:  # plotly < 5.24 belum punya scatter_map
            st.caption("Peta jalan/satelit butuh plotly ≥ 5.24 (`pip install -U plotly`); menampilkan peta sederhana.")
            fig = px.scatter_geo(allpts, lat="lat", lon="lon", color="Jenis", text="Kapal", hover_name="Nama",
                                 hover_data=["Perkiraan tiba", "Kecepatan"], projection="mercator",
                                 color_discrete_map=COLOR)
            fig.update_geos(fitbounds="locations", showcountries=True, showland=True, landcolor="#e9ecef",
                            showocean=True, oceancolor="#d6eaf8")
        fig.update_layout(height=560, margin=dict(l=0, r=0, t=0, b=0), uirevision="oceanline-map",
                          paper_bgcolor="rgba(0,0,0,0)", font=dict(family="Inter, sans-serif"),
                          legend=dict(orientation="h", x=0.01, y=0.99, yanchor="top", title_text="",
                                      bgcolor="rgba(255,255,255,.85)", font=dict(color="#1d2330")))
        st.plotly_chart(fig, width="stretch")
        st.caption(f"Posisi kapal simulasi dihitung dari perkiraan tiba dan kecepatan rencana pada {wib(v['simTimeUtc'])}.")
        with st.expander("Daftar posisi kapal"):
            st.dataframe(sim.drop(columns=["lat", "lon"]).assign(Lintang=sim["lat"].round(3),
                                                                 Bujur=sim["lon"].round(3)),
                         hide_index=True, width="stretch")
            if ais_vessels:
                st.markdown(f"**Kapal sungguhan (AIS): {len(ais_vessels)}**")
                st.dataframe(pd.DataFrame(ais_vessels)[["mmsi", "shipName", "lat", "lon", "speedKn", "courseDeg",
                                                        "navStatus", "timeUtc"]], width="stretch", hide_index=True)

# ----------------------------------------------------------------------------- 3. Kapan Tiba?
with tabs[2]:
    hint("AI memperkirakan jam tiba tiap kapal dari cuaca, gelombang, arus laut, dan kepadatan pelabuhan. "
         "Kalau kapal diperkirakan telat, OceanLine langsung memberi tahu pelabuhan supaya jadwal dermaga diatur ulang.",
         "bulatan = perkiraan AI · pita berwarna = rentang paling cepat sampai paling lambat · "
         "area hijau = masih dianggap tepat waktu (telat kurang dari 30 menit).")
    preds = ui.get(EID, "/api/v1/etaPredictions", quiet=True)
    if preds and preds["predictions"]:
        scale = max(1.0, max(max(p["p90"], p["rawDelayHours"], 0) for p in preds["predictions"])) * 1.1
        rows = []
        for p in preds["predictions"]:
            teks, lvl = status_telat(p["appliedDelayHours"])
            sched_h = hours(p["scheduledEtaUtc"])
            lo, hi, mid = (max(p[k], 0) for k in ("p10", "p90", "rawDelayHours"))
            pct = lambda x: min(100.0, x / scale * 100)  # noqa: E731
            rentang = (f"<span>paling cepat {ui.clock(sched_h + lo)}</span><span>paling lambat {ui.clock(sched_h + hi)}</span>"
                       if sched_h is not None else "")
            rows.append(
                f"<div class='ol-pred' style='--accent:{STATUS_COLOR[lvl]}'>"
                f"<div><div class='name'>{esc(p['vesselId'])}</div>{ui.badge(teks, lvl)}</div>"
                f"<div class='time'>{jam(p['predictedEtaUtc'])}<small>WIB · jadwal awal "
                f"{jam(p['scheduledEtaUtc'])}</small></div>"
                f"<div title='{esc(ISTILAH['rentang'])}'><div class='ol-range'>"
                f"<div class='ontime' style='width:{pct(0.5):.1f}%'></div>"
                f"<div class='band' style='left:{pct(lo):.1f}%;width:{max(pct(hi) - pct(lo), 1):.1f}%'></div>"
                f"<div class='mark' style='left:{pct(mid):.1f}%'></div></div>"
                f"<div class='ol-range-lbl'>{rentang}</div>"
                f"<div class='ol-why'>💬 {alasan_telat(p.get('weather'), p.get('features'))}</div></div></div>")
        md("".join(rows))
    else:
        kosong("Belum ada perkiraan tiba.")

    ui.section("Coba sendiri: bagaimana kalau cuacanya begini?")
    st.caption("Geser kondisi laut lalu klik **Hitung**. AI akan memperkirakan berapa lama kapal akan telat.")
    with st.form("ol_whatif", border=True):
        c1, c2, c3 = st.columns(3)
        wave = c1.slider("Gelombang (meter)", 0.2, 7.0, 3.6,
                         help="Tenang < 1 m · sedang 1–2,5 m · tinggi 2,5–4 m · badai > 4 m")
        wind = c2.slider("Angin (knot)", 0, 60, 35, help="1 knot ≈ 1,85 km/jam. Di atas 25 knot = angin kencang.")
        dist = c3.slider("Jarak ke pelabuhan (mil laut)", 20, 600, 126, help="1 mil laut ≈ 1,85 km")
        with st.expander("Pengaturan lanjutan"):
            d1, d2, d3, d4 = st.columns(4)
            speed = d1.slider("Kecepatan rencana (knot)", 10.0, 22.0, 18.0)
            current = d2.slider("Arus laut (knot)", -2.0, 2.0, -0.8, help="Positif = searah (membantu), negatif = melawan")
            cong = d3.slider("Kepadatan pelabuhan", 0.0, 1.0, 0.3, help=ISTILAH["kongesti"])
            teu = d4.select_slider("Ukuran kapal (TEU)", [2500, 4500, 6500, 8500, 12000], 6500, help=ISTILAH["teu"])
        submitted = st.form_submit_button("Hitung", type="primary")
    body = {"distanceNm": dist, "plannedSpeedKn": speed, "windKn": wind, "waveM": wave, "currentKn": current,
            "congestionIdx": cong, "vesselTeu": teu}
    if submitted or "ol_whatif_last" not in st.session_state:
        r = ui.post(EID, "/api/v1/eta/predict", body)
        if r:
            st.session_state["ol_whatif_last"] = r
    r = st.session_state.get("ol_whatif_last")
    if r:
        p = r["prediction"]
        d = max(p["delayHours"], 0)
        _, lvl = status_telat(d)
        judul = "Kapal diperkirakan tepat waktu" if lvl == "ok" else f"Kapal diperkirakan telat {fmt_jam(d)}"
        banner(lvl, judul, f"Paling cepat {fmt_jam(max(p['p10'], 0))}, paling lambat {fmt_jam(max(p['p90'], 0))}. "
                           f"{alasan_telat(r.get('input'), None)}")

    with st.expander("Seberapa akurat AI ini?"):
        m = ui.get(EID, "/api/v1/model", quiet=True)
        if m:
            kpis([("Rata-rata meleset (AI)", fmt_jam(m["mae_h"]), "pada data uji", ISTILAH["mae"], ""),
                  ("Kalau hanya percaya jadwal", fmt_jam(m["baseline_schedule_mae_h"]), "tanpa AI", "", ""),
                  ("Tingkat kecocokan model", f"{m['r2'] * 100:.1f}%", "100% = sempurna", ISTILAH["r2"], "")])
            fi = pd.DataFrame([(FITUR.get(f, f), v) for f, v in m["feature_importance"].items()],
                              columns=["Faktor", "Pengaruh"]).sort_values("Pengaruh")
            fig = px.bar(fi, x="Pengaruh", y="Faktor", orientation="h", color_discrete_sequence=["#2563eb"],
                         title="Faktor yang paling memengaruhi keterlambatan")
            fig.update_layout(xaxis_tickformat=".0%", yaxis_title="", xaxis_title="")
            st.plotly_chart(plot_style(fig, 300), width="stretch")
            st.caption(f"Model: {m['model']} · dilatih dengan {m['n_train']} perjalanan (data sintetis), diuji dengan "
                       f"{m['n_test']} perjalanan lain. Pembanding regresi linear: meleset "
                       f"{fmt_jam(m['linear_regression_mae_h'])}.")

# ----------------------------------------------------------------------------- 4. Jadwal Sandar
def penjelasan_negosiasi() -> None:
    with st.expander("Apa yang sebenarnya ditawar-menawarkan? (di balik layar)", expanded=False):
        md("""<div class='ol-explain'>
<p><b>Siapa yang tawar-menawar?</b> <b>OceanLine</b> (kita, pemilik kapal) dengan <b>SmartPort</b> (pengelola terminal
dan dermaga pelabuhan). Dermaga terbatas, jadi kalau satu kapal telat, urutan sandar semua kapal ikut bergeser.</p>
<p><b>Apa yang ditawar?</b> <b>Jadwal sandar</b>: kapal mana sandar di dermaga mana, jam berapa, dan apakah terminal
menambah crane. Tiap pilihan jadwal disebut <b>opsi</b> (A, B, C...).</p>
<p><b>Kenapa harus ditawar?</b> Kepentingan kedua pihak berbeda:</p>
<ul>
<li><b>OceanLine</b> ingin kapal cepat sandar dan berangkat tepat waktu. Tiap jam kapal menunggu di laut = biaya bahan bakar
dan sewa kapal; telat berangkat = denda ke pelanggan.</li>
<li><b>SmartPort</b> ingin biaya terminal rendah: menghindari lembur dan crane tambahan, dan memakai dermaga seefisien mungkin.</li>
</ul>
<p><b>Langkah yang terjadi otomatis:</b></p>
<ol>
<li>AI OceanLine memperkirakan kapal akan telat, lalu mengirim <b>perkiraan tiba baru</b> ke SmartPort.</li>
<li>SmartPort menghitung ulang jadwal dermaga dengan optimasi (MIP) dan menyiapkan beberapa opsi.</li>
<li>SmartPort <b>menawarkan</b> opsi yang paling murah bagi terminal.</li>
<li>OceanLine menghitung <b>kerugian</b> tiap opsi (waktu tunggu + denda telat berangkat). Angka ini <b>rahasia</b>,
tidak dikirim ke SmartPort.</li>
<li>OceanLine <b>menerima</b> kalau kerugiannya masih di bawah batas, atau <b>tawar balik</b> minta opsi lain.</li>
<li>Maksimal 3 ronde. Tiap ronde kedua pihak makin mau mengalah. Kalau buntu, <b>Control Center</b> menengahi dan memilih
opsi yang paling adil.</li>
<li>Setelah sepakat, SmartPort menerbitkan jadwal dermaga baru, lalu perusahaan truk ikut menjadwal ulang penjemputan kontainer.</li>
</ol>
<p class='muted'>Teknis: pesan bertipe PROPOSE → ACCEPT / COUNTER_PROPOSE → CONFIRM (gaya A2A) lewat message bus Control
Center. Konsesi linear berbasis waktu; mediasi memakai Nash bargaining.</p>
</div>""")


def kartu_opsi(o: dict, offer: str, rec: dict, vessel_names: dict) -> str:
    tags = []
    if o["optionId"] == offer:
        tags.append(ui.badge("TAWARAN TERMINAL", "blue"))
    if o["optionId"] == rec["option"]:
        tags.append(ui.badge("REKOMENDASI AI", "violet"))
    rows = []
    by_vessel = {b["vessel_id"]: b for b in o["breakdown"]}
    # kapal yang bermasalah (menunggu / telat berangkat) ditampilkan paling atas
    vs = sorted((vv for vv in o["vessels"] if vv["vessel_id"] in by_vessel),
                key=lambda vv: -(by_vessel[vv["vessel_id"]]["cost_jt"]))
    for vv in vs:
        b = by_vessel[vv["vessel_id"]]
        chips = []
        if b["wait_h"] > 0:
            chips.append(ui.badge(f"menunggu {fmt_jam(b['wait_h'])}", "warn"))
        if b["late_departure_h"] > 0:
            chips.append(ui.badge(f"telat berangkat {fmt_jam(b['late_departure_h'])}", "bad"))
        if not chips:
            chips.append(ui.badge("lancar", "ok"))
        rows.append(f"<div class='ol-vrow'><div class='vn'>{esc(vv['vessel_id'])} · "
                    f"{esc(vessel_names.get(vv['vessel_id'], ''))}</div>"
                    f"<div class='vt'>Dermaga {esc(vv['berth_id'])} · {ui.clock(vv['start_h'])} – {ui.clock(vv['end_h'])}</div>"
                    f"<div>{' '.join(chips)}</div></div>")
    note = f"<div class='ol-opt-note'>➕ {esc(o['note'])}</div>" if o.get("note") else ""
    lvl = "ok" if o["costJt"] <= 0.01 else ("warn" if o["costJt"] < 30 else "bad")
    return (f"<div class='ol-card' style='--accent:{STATUS_COLOR[lvl]}'>"
            f"<div class='top'><span class='name' style='margin:0'>Opsi {esc(o['optionId'])}</span>"
            f"<span>{' '.join(tags)}</span></div>{note}"
            f"<div class='ol-cost'><span>Kerugian OceanLine</span><b>{rp(o['costJt'])}</b></div>{''.join(rows)}</div>")


def keputusan_karyawan(neg: dict, vessel_names: dict) -> None:
    pend = neg["pending"]
    offer, rec = pend["offer"], pend["recommendation"]
    md(f"<div class='ol-inbox'><div class='ol-inbox-head'>📨 Tawaran masuk dari SmartPort · ronde {pend['round']} dari "
       f"{pend['maxRounds']}</div>SmartPort menawarkan <b>opsi {esc(offer)}</b>. Sebagai karyawan OceanLine, kamu yang "
       f"memutuskan: terima tawaran ini, atau tawar balik minta opsi lain. Batas kerugian yang masih wajar di ronde ini: "
       f"<b>{rp(-pend['aspiration'])}</b>.</div>")
    md(f"<div class='ol-cards'>{''.join(kartu_opsi(o, offer, rec, vessel_names) for o in pend['options'])}</div>")
    act = "terima" if rec["action"] == "ACCEPT" else "tawar balik minta"
    sisa = pend.get("deadlineEpoch", 0) - time.time()
    batas = (f" Kalau tidak diputuskan dalam <b>±{max(0, int(sisa))} detik</b>, agen AI akan mengambil alih sesuai "
             "saran ini." if pend.get("deadlineEpoch") else "")
    md(ui.ai_box(f"<b>AI menyarankan: {act} opsi {esc(rec['option'])}.</b> {esc(rec['reason'])} "
                 f"Keputusan tetap di tangan kamu.{batas}"))
    note = st.text_input("Pesan untuk SmartPort (opsional)", key=f"note_{neg['negId']}_{pend['round']}",
                         placeholder="mis. Kapal kami membawa kontainer prioritas untuk pabrik")
    others = [o["optionId"] for o in pend["options"] if o["optionId"] != offer]
    cols = st.columns(1 + len(others))
    choice = None
    if cols[0].button(f"✅ Terima opsi {offer}", type="primary", key=f"acc_{neg['negId']}_{pend['round']}",
                      width="stretch"):
        choice = ("ACCEPT", offer)
    for c, oid in zip(cols[1:], others):
        if c.button(f"↩️ Tawar balik: minta opsi {oid}", key=f"cnt_{neg['negId']}_{pend['round']}_{oid}", width="stretch"):
            choice = ("COUNTER_PROPOSE", oid)
    if choice:
        r = ui.post(EID, f"/api/v1/negotiations/{neg['negId']}/decision",
                    {"action": choice[0], "optionId": choice[1], "note": note})
        if r:
            st.session_state["ol_last_decision"] = (f"Keputusan terkirim: {'terima' if choice[0] == 'ACCEPT' else 'tawar balik'}"
                                                    f" opsi {choice[1]}.")
            st.rerun()


def cerita(neg: dict) -> str:
    rounds, agreed = neg["rounds"], neg.get("agreedOption")
    msgs = []

    def bubble(side, av, who, text):
        msgs.append(f"<div class='ol-msg {side}'><div class='av'>{av}</div><div class='bub'>"
                    f"<div class='who'>{who}</div>{text}</div></div>")

    for i, r in enumerate(rounds):
        u, offer = r["utilities"], r["offer"]
        last = i == len(rounds) - 1
        bubble("left", "⚓", f"SmartPort · ronde {r['round']}", f"Kami tawarkan jadwal <b>opsi {offer}</b>.")
        resp = r.get("response")
        who = {"HUMAN": "OceanLine · keputusan kamu 👤",
               "AI_TIMEOUT": "OceanLine · agen AI 🤖 (kamu tidak memutuskan tepat waktu)"}.get(
            r.get("decidedBy"), "OceanLine · agen AI 🤖")
        if resp:
            opt = resp["option"]
            extra = f"<br><i>“{esc(resp['note'])}”</i>" if resp.get("note") else ""
            if resp["action"] == "ACCEPT":
                bubble("right", "🚢", who, f"Setuju opsi {opt}. Kerugian kami {rp(-u.get(opt, 0))}.{extra}")
            else:
                bubble("right", "🚢", who, f"Opsi {offer} membuat kami rugi <b>{rp(-u[offer])}</b>, terlalu besar. "
                                           f"Kami minta <b>opsi {opt}</b> (rugi {rp(-u[opt])}).{extra}")
        elif last and neg.get("status") == "WAITING_HUMAN":
            bubble("right", "🚢", "OceanLine", "<i>Menunggu keputusan kamu...</i>")
        else:  # data lama sebelum ada field 'response'
            best = max(u, key=u.get)
            if (last and neg["status"] in ("AGREED", "ACCEPTED_BY_OL") and agreed in (None, offer)) or offer == best:
                bubble("right", "🚢", who, f"Setuju opsi {offer}. Kerugian kami {rp(-u.get(offer, 0))}.")
            else:
                lain = [o for o in u if o != offer and u[o] > u[offer]]
                counter = max(lain, key=u.get) if lain else best
                bubble("right", "🚢", who, f"Opsi {offer} membuat kami rugi <b>{rp(-u[offer])}</b>, terlalu besar. "
                                           f"Kami minta <b>opsi {counter}</b> (rugi {rp(-u[counter])}).")
    if neg["status"] == "COUNTERED":
        bubble("left", "⚓", "SmartPort", "<i>Sedang mempertimbangkan tawaran balik kita...</i>")
    if agreed:
        last_resp = (rounds[-1].get("response") or {}) if rounds else {}
        if len(rounds) >= 3 and neg["status"] == "AGREED" and last_resp.get("option") != agreed:
            bubble("mid", "🌐", "Control Center", "Tawar-menawar sampai batas 3 ronde. Saya menengahi dan memilih jadwal "
                                                  "yang paling adil untuk kedua pihak.")
        elif rounds and agreed != rounds[-1]["offer"]:
            bubble("left", "⚓", f"SmartPort · ronde {rounds[-1]['round'] + 1}", f"Baik, kami setuju <b>opsi {agreed}</b>.")
        msgs.append(f"<div class='ol-deal'>✓ Disepakati: jadwal opsi {esc(agreed)}</div>")
    return f"<div class='ol-chat'>{''.join(msgs)}</div>"


def tahap_negosiasi(neg: dict) -> str:
    """Stepper proses negosiasi (pola yang sama dengan alur deklarasi di Customs)."""
    rounds = neg.get("rounds") or []
    last = rounds[-1] if rounds else {}
    oleh = {"HUMAN": "diputuskan kamu", "AI": "diputuskan agen AI",
            "AI_TIMEOUT": "AI ambil alih (waktu habis)"}.get(last.get("decidedBy"), "")
    cur = {"OPEN": 1, "WAITING_HUMAN": 2, "COUNTERED": 3, "ACCEPTED_BY_OL": 3, "AGREED": 5}.get(neg.get("status"), 1)
    pol_max = (neg.get("pending") or {}).get("maxRounds", 3)
    ronde = f"ronde {last.get('round')} dari {pol_max}" if last else ""
    return ui.stepper([
        ("Kapal telat", "", "perkiraan tiba berubah"),
        ("SmartPort menawarkan", ronde, f"opsi {last['offer']}" if last else ""),
        ("Keputusan OceanLine", "", "menunggu kamu" if cur == 2 else oleh),
        ("Balasan SmartPort", "", "terima / tawar lagi"),
        ("Jadwal baru terbit", "", f"opsi {neg['agreedOption']}" if neg.get("agreedOption") else ""),
    ], cur)


@st.fragment(run_every=refresh)
def jadwal_sandar():
    hint("Kalau kapal telat, jadwal dermaga harus diatur ulang bersama terminal SmartPort. Di sini kamu bisa melihat "
         "tawar-menawarnya, atau <b>mengambil alih sebagai karyawan OceanLine</b> dan memutuskan sendiri tiap tawaran.",
         "makin kecil kerugian, makin baik untuk OceanLine. Kerugian = biaya kapal menunggu + denda telat berangkat.")
    penjelasan_negosiasi()

    mode = ui.get(EID, "/api/v1/negotiationMode", quiet=True) or {}
    manual = bool(mode.get("manual"))
    with st.container(border=True):
        c1, c2 = st.columns([3, 1.2])
        c1.markdown("**👤 Peran kamu: karyawan bagian jadwal kapal OceanLine**  \n"
                    + ("Mode **manual**: setiap tawaran SmartPort menunggu keputusanmu. AI hanya memberi saran."
                       if manual else "Mode **otomatis**: agen AI memutuskan sendiri. Nyalakan sakelar untuk mengambil alih."))
        new = c2.toggle("Saya yang memutuskan", value=manual, key="ol_manual_toggle")
        if new != manual:
            if ui.post(EID, "/api/v1/negotiationMode", {"manual": new}) is not None:
                st.rerun()
        if manual:
            st.caption(f"Untuk memancing tawaran baru: buka [Control Center]({dash_url('control_center')}) → "
                       "Jalankan Skenario → pilih **S1 – Cuaca buruk** → Reset & jalankan. Lalu nyalakan "
                       "**Auto-refresh** di panel kiri supaya tawaran muncul sendiri.")
    if st.session_state.get("ol_last_decision"):
        banner("ok", st.session_state.pop("ol_last_decision"),
               "Balasan SmartPort muncul di cerita tawar-menawar di bawah. Kalau belum terlihat, nyalakan Auto-refresh di panel kiri.")

    v = ui.get(EID, "/api/v1/vessels", quiet=True) or {"vessels": []}
    names = {x["vesselId"]: x["name"] for x in v["vessels"]}
    n = ui.get(EID, "/api/v1/negotiations")
    negs = (n or {}).get("negotiations") or []
    waiting = [g for g in negs if g.get("status") == "WAITING_HUMAN" and g.get("pending")]
    for g in waiting:
        keputusan_karyawan(g, names)

    bw = ui.get(EID, "/api/v1/berthWindows", quiet=True)
    ui.section("Jadwal sandar terkini")
    if bw and bw["berthWindows"]:
        st_label = {"SCHEDULED": "Terjadwal", "PENDING": "Menunggu dokumen"}
        md("<div class='ol-berths'>" + "".join(
            f"<div class='ol-berth'><div class='b'>{esc(w['vesselId'])} · DERMAGA {esc(w['berthId'])}</div>"
            f"<div class='t'>{jam(w['startUtc'])} – {jam(w['endUtc'])}</div>"
            f"<div class='s'>{st_label.get(w.get('status'), w.get('status') or '-')} · jadwal versi "
            f"{esc(w.get('planVersion'))}</div></div>" for w in bw["berthWindows"]) + "</div>")
    else:
        kosong("Belum ada jadwal sandar.", "S0 – Kondisi normal")

    ui.section("Cerita tawar-menawar", "terbaru di atas")
    if not negs:
        kosong("Belum ada tawar-menawar jadwal.")
        return
    status_txt = {"AGREED": "Sepakat", "ACCEPTED_BY_OL": "OceanLine setuju, menunggu konfirmasi", "COUNTERED":
                  "Menunggu balasan SmartPort", "OPEN": "Baru dimulai", "WAITING_HUMAN": "Menunggu keputusan kamu"}
    pemicu_txt = {"eta_update": "perkiraan tiba kapal berubah (kapal telat)", "crane_breakdown": "crane di dermaga rusak",
                  "start_of_day": "penjadwalan awal hari"}
    for neg in negs[::-1]:
        rounds, agreed = neg["rounds"], neg.get("agreedOption")
        with st.container(border=True):
            md(f"<div class='ol-neg-head'><b>Negosiasi {esc(neg['negId'])}</b>"
               f"<span>Pemicu: {pemicu_txt.get(neg.get('trigger'), esc(neg.get('trigger') or '-'))} · "
               f"{status_txt.get(neg['status'], esc(neg['status']))}</span></div>")
            md(tahap_negosiasi(neg))
            if not rounds:
                st.caption("Belum ada tawaran.")
                continue
            c1, c2 = st.columns([1.25, 1])
            with c1:
                md(cerita(neg))
            with c2:
                last = rounds[-1]
                opts = list(last["utilities"])
                colors = ["#1f9d63" if o == agreed else ("#2563eb" if o == last["offer"] else "#c3c7cd") for o in opts]
                fig = go.Figure(go.Bar(x=[f"Opsi {o}" for o in opts], y=[-last["utilities"][o] for o in opts],
                                       marker_color=colors, text=[rp(-last["utilities"][o]) for o in opts],
                                       textposition="outside", cliponaxis=False))
                fig.add_hline(y=-last["aspiration"], line_dash="dot", line_color="#e5484d",
                              annotation_text="batas yang masih diterima", annotation_position="top left")
                fig.update_layout(title="Kerugian OceanLine per opsi", yaxis_title="juta Rp", showlegend=False,
                                  yaxis_rangemode="tozero")
                st.plotly_chart(plot_style(fig, 300), width="stretch", key=f"negfig_{neg['negId']}")
                st.caption("Hijau = disepakati · biru = tawaran terminal · garis merah = batas kerugian yang masih "
                           "diterima (makin longgar tiap ronde).", help=ISTILAH["aspirasi"])
            with st.expander("Detail angka per ronde"):
                st.dataframe(pd.DataFrame([{"Ronde": r["round"], "Tawaran terminal": f"Opsi {r['offer']}",
                                            "Diputuskan oleh": {"HUMAN": "Karyawan", "AI": "Agen AI", "AI_TIMEOUT": "Agen AI (waktu habis)"}.get(
                                                r.get("decidedBy"), "-"),
                                            "Batas diterima": rp(-r["aspiration"]),
                                            **{f"Rugi opsi {k_}": rp(-x) for k_, x in r["utilities"].items()}}
                                           for r in rounds]), hide_index=True, width="stretch")


with tabs[3]:
    jadwal_sandar()

# ----------------------------------------------------------------------------- 5. Untuk Teknisi
with tabs[4]:
    hint("Cara kerja sistem di balik layar: data muatan, agen AI, data mentah API, dan aturan akses.",
         "pilih bagian yang ingin dilihat. Orang awam boleh melewati tab ini.")
    bagian = st.segmented_control("Pilih bagian", ["Daftar muatan (manifest)", "Agen AI & pesan", "Data mentah API",
                                                   "Aturan akses & audit"], default="Daftar muatan (manifest)",
                                  key="ol_tech_section") or "Daftar muatan (manifest)"

    if bagian == "Daftar muatan (manifest)":
        st.caption("Daftar isi kapal. Data rahasia: hanya OceanLine dan Bea Cukai yang boleh melihatnya.")
        mf = ui.get(EID, "/api/v1/manifests")
        if mf:
            vessels = sorted({x["vesselId"] for x in mf["manifests"]})
            pick = st.selectbox("Pilih kapal", ["Semua"] + vessels, key="ol_mf_vessel")
            items = [x for x in mf["manifests"] if pick == "Semua" or x["vesselId"] == pick]
            st.dataframe(pd.DataFrame([{"Kapal": x["vesselId"], "No. B/L": x["blNo"], "Penerima barang": x["consignee"],
                                        "Ref. pengiriman": x["shipmentRef"], "Kode HS": x["hsCode"],
                                        "Isi muatan": x["cargoDescription"], "Kontainer": x["containers"],
                                        "Berat kotor (kg)": x["grossWeightKg"], "Pelabuhan muat": x["portOfLoading"]}
                                       for x in items]), hide_index=True, width="stretch")
        st.markdown("**Buktikan aturan aksesnya:** tombol ini mencoba membaca manifest memakai kunci perusahaan lain. "
                    "Yang diharapkan: Bea Cukai boleh, GlobalCargo ditolak.")
        if st.button("Jalankan uji akses", key="ol_access_test"):
            mcp_body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                        "params": {"name": "get_manifest", "arguments": {"vessel_id": "V001"}}}
            results = []
            for who, expect in (("customs", "boleh"), ("globalcargo", "ditolak")):
                code, txt = call(EID, who, "GET", "/api/v1/manifests")
                results.append({"Pemanggil": who, "Jalur": "REST GET /api/v1/manifests", "HTTP": code,
                                "Hasil": "✅ boleh" if code == 200 else ("❌ ditolak" if code == 403 else f"? {txt}"),
                                "Diharapkan": expect})
                code, txt = call(EID, who, "POST", "/mcp", mcp_body)
                denied = '"error"' in txt
                results.append({"Pemanggil": who, "Jalur": "MCP tools/call get_manifest", "HTTP": code,
                                "Hasil": "❌ ditolak" if denied else ("✅ boleh" if code == 200 else f"? {txt}"),
                                "Diharapkan": expect})
            ok = all((r["Diharapkan"] == "boleh") == r["Hasil"].startswith("✅") for r in results)
            banner("ok" if ok else "bad", "Aturan akses berjalan sesuai kebijakan." if ok
                   else "Ada hasil yang tidak sesuai, periksa governance.json.")
            st.dataframe(pd.DataFrame(results), hide_index=True, width="stretch")

    elif bagian == "Agen AI & pesan":
        st.caption("Agen = program AI kecil yang bekerja otomatis (memperkirakan tiba, tawar-menawar, berbagi manifest). "
                   "Di bawah ini pesan yang mereka kirim/terima dari perusahaan lain (format A2A).")
        ui.agents_panel(EID)
        ui.messages_panel(EID)

    elif bagian == "Data mentah API":
        st.caption("Format asli data OceanLine: JSON dengan nama camelCase dan waktu UTC. "
                   "Dashboard menerjemahkannya ke WIB dan bahasa sehari-hari.")
        ui.explorer(EID, {"Kapal (vessels)": ("/api/v1/vessels", "json"),
                          "ETA yang dibagikan ke mitra": ("/api/v1/shared/fleetEta", "json"),
                          "Prediksi ETA": ("/api/v1/etaPredictions", "json"),
                          "Negosiasi": ("/api/v1/negotiations", "json"),
                          "Jendela sandar": ("/api/v1/berthWindows", "json"),
                          "Manifest": ("/api/v1/manifests", "json"),
                          "Kapal sungguhan (AIS)": ("/api/v1/ais/live", "json"),
                          "KPI lokal": ("/api/v1/shared/kpi", "json"),
                          "Agent card (A2A)": ("/.well-known/agent-card.json", "json")})

    else:
        st.caption("Siapa boleh mengakses data apa (governance), dan catatan semua kejadian yang tidak bisa diubah "
                   "diam-diam (audit hash-chain).")
        ui.governance_panel(EID)
        st.divider()
        ui.audit_panel(EID)
