"""Dashboard GlobalCargo Logistics (port 8503) - role tunggal: Logistics Manager.

Memakai design system bersama (docs/STANDAR_UI.md): satu tab menjawab satu pertanyaan, ringkasan dulu,
detail teknis di tab "Untuk Teknisi". Format native API GlobalCargo: envelope {Status, Data}, PascalCase, Unix epoch.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
import requests  # noqa: E402
import streamlit as st  # noqa: E402

from dashboards import ui_common as ui  # noqa: E402
from common import timeutil as tu  # noqa: E402
from common.config import api_url, dash_url  # noqa: E402

EID = "globalcargo"
ROLE = "Logistics Manager"
esc, md = ui.esc, ui.md

STRATEGI = {"static": "Jadwal tetap", "local": "Atur sendiri", "collaborative": "Kerja sama dengan pelabuhan"}
# status rencana optimizer -> (teks awam, nada)
STATUS = {"ON_TIME": ("Tepat waktu", "ok"), "AT_RISK": ("Mepet batas waktu", "warn"), "LATE": ("Terlambat", "bad"),
          "WAITING_RELEASE": ("Menunggu rilis Bea Cukai", "gray")}
RISK = {"TINGGI": ("Tinggi", "bad"), "SEDANG": ("Sedang", "warn"), "RENDAH": ("Rendah", "ok")}
# status kesiapan kontainer di pelabuhan; selain CONFIRMED tidak boleh tampak pasti
READY = {"CONFIRMED": ("Siap dijemput", "ok"), "ESTIMATED": ("Jam siap masih perkiraan", "warn"),
         "HOLD": ("Ditahan (belum boleh keluar)", "bad")}
READY_UNKNOWN = ("Belum pasti (belum ada data bongkar)", "gray")
NODE = {"PORT": "Pelabuhan", "DEPOT": "Pool truk"}

ui.setup(EID)
user = ui.login(EID)
if not user:
    ui.page_header(EID, "Dashboard jadwal truk & pengiriman",
                   "Masuk lewat panel kiri untuk mulai. Ini login simulasi, cukup klik <b>Masuk</b>.")
    st.stop()
refresh = ui.auto_refresh_toggle("rf_gc")


# --------------------------------------------------------------------------- helper API
def call(path: str, body: dict | None = None, show_error: bool = True):
    """Panggil API GlobalCargo dan buka envelope {Status, Data}.

    Return Data bila Status == "OK". Selain itu (server mati, HTTP 4xx/5xx, Status NOT_FOUND/NO_ROUTE,
    Data kosong) dashboard tidak crash: pesan ditampilkan singkat lalu return None.
    """
    url = f"{api_url(EID)}{path}"
    try:
        r = (requests.post(url, json=body, headers=ui.headers(EID), timeout=30) if body is not None
             else requests.get(url, headers=ui.headers(EID), timeout=30))
        d = r.json()
    except requests.exceptions.ConnectionError:
        if show_error:
            st.error(f"Server GlobalCargo ({api_url(EID)}) tidak dapat dihubungi.")
        return None
    except Exception as exc:  # timeout / respons bukan JSON
        if show_error:
            st.error(f"Gagal memanggil {path}: {exc}")
        return None
    if not isinstance(d, dict):
        d = {}
    if d.get("Status") != "OK":
        msg = d.get("Message") or d.get("detail") or r.text[:200]
        if show_error:
            (st.warning if r.status_code < 400 else st.error)(f"{path}: {d.get('Status', r.status_code)} · {msg}")
        return None
    return d.get("Data")


def ck(epoch):
    """Epoch -> label jam simulasi ('08:00' / 'D+1 06:30')."""
    return ui.clock(tu.from_epoch(epoch)) if epoch else "-"


def epoch_cols(df: pd.DataFrame) -> pd.DataFrame:
    """Ubah semua kolom *Epoch menjadi jam yang mudah dibaca (data asli tetap ada di Untuk Teknisi)."""
    d = df.copy()
    for c in d.columns:
        if c.endswith("Epoch"):
            d[c] = [ck(x) if x == x else "-" for x in d[c]]
    return d


def pct(x):
    return "-" if x is None else f"{x:.0%}"


def koma(x) -> str:
    return "-" if x is None else f"{x:g}".replace(".", ",")


def node(n: str | None) -> str:
    if not n:
        return "-"
    return NODE.get(n, n.replace("WH_", "Gudang ").replace("_", " ").title())


def basis(s: dict) -> tuple[str, str]:
    """Dasar rencana satu shipment. Pasti hanya bila SEMUA kontainer sudah CONFIRMED (bukan hanya 'tidak est/hold')."""
    n, conf = s.get("Containers") or 0, s.get("ConfirmedContainers")
    est, hold = s.get("EstimatedContainers") or 0, s.get("HoldContainers") or 0
    if conf is not None and n and conf >= n:
        return "Pasti (semua kontainer sudah dirilis)", "ok"
    if hold:
        return f"Belum pasti: {hold} kontainer ditahan", "bad"
    unknown = max(0, n - (conf or 0) - est - hold)
    parts = ([f"{est} jam siap perkiraan"] if est else []) + ([f"{unknown} belum ada data"] if unknown else [])
    return "Belum pasti: " + (", ".join(parts) or "menunggu data pelabuhan"), "warn" if est else "gray"


def kosong(apa: str) -> None:
    ui.empty(f"<b>{apa}</b><br>Data muncul setelah ada kejadian di simulasi:<br>"
             f"1. Buka <a href='{dash_url('control_center')}' target='_blank'>Control Center</a> lalu masuk.<br>"
             f"2. Pilih tab <b>Skenario &amp; Lingkungan</b>, pilih skenario (mis. <b>S1</b>).<br>"
             f"3. Klik <b>Reset &amp; jalankan skenario</b>, lalu kembali ke halaman ini.")


health = None
try:
    health = requests.get(f"{api_url(EID)}/health", timeout=5).json()
except Exception:
    pass
if not health:
    ui.page_header(EID, "Dashboard jadwal truk & pengiriman")
    ui.banner("bad", f"Server GlobalCargo ({api_url(EID)}) belum menyala.",
              "Jalankan <code>python run_all.py</code> lalu muat ulang halaman ini. "
              "Log server: <code>logs/api_globalcargo.log</code>.")
    st.stop()
NOW_H = float(health.get("sim_time_h", 0.0))

ui.page_header(EID, "Jadwal truk & pengiriman kontainer ke gudang pelanggan",
               "AI menyusun jadwal truk dari pelabuhan ke gudang, menghitung rute tercepat, dan memperingatkan "
               "pengiriman yang berisiko telat.",
               page="Dashboard logistik",
               chips=[f"🕒 Waktu simulasi {ui.clock(NOW_H)} WIB",
                      f"🤝 Mode: {STRATEGI.get(health.get('strategy'), health.get('strategy') or '-')}",
                      f"👤 {esc(user['role'])}"])

tabs = st.tabs(["Hari Ini", "Jadwal Truk", "Rute Jalan", "Risiko Telat (AI)", "Truk, Kontainer & Kontrak",
                "Untuk Teknisi"])


# --------------------------------------------------------------------------- 1. Hari Ini
def kartu_shipment(s: dict) -> str:
    teks, lvl = STATUS.get(s["Status"], (s["Status"], "gray"))
    btxt, blvl = basis(s)
    pasti = blvl == "ok"
    if not pasti and lvl == "ok":  # rencana tepat waktu tapi belum pasti -> jangan tampak hijau
        lvl = "gray" if blvl == "gray" else "warn"
    badge = ui.badge(teks.upper() if pasti or s["Status"] != "ON_TIME" else "TEPAT WAKTU (SEMENTARA)", lvl)
    if s.get("Express"):
        badge += " " + ui.badge("⚡ EXPRESS", "violet")
    risk = s.get("LateRisk")
    rtxt, rlvl = RISK.get(s.get("RiskLevel"), ("-", "gray"))
    prog = ui.progress(f"Peluang telat menurut AI: <b>{rtxt}</b>", pct(risk), (risk or 0) * 100, rlvl)
    return ui.row_card(
        f"{esc(s['ShipmentRef'])} — {esc(s['Customer'])}",
        [("Kontainer dijadwalkan", f"{s['Scheduled']} dari {s['Containers']}", True),
         ("Jemput pertama → kirim terakhir", f"{ck(s['FirstPickupEpoch'])} → {ck(s['LastDeliveryEpoch'])}"),
         ("Batas waktu pelanggan", ck(s["DeadlineEpoch"])
          + (f"<small>{s['LateContainers']} kontainer telat</small>" if s.get("LateContainers") else "")),
         ("Dasar rencana", f"{ui.dot(blvl)}{esc(btxt)}")],
        t=lvl, badge_html=badge, right_html=prog)


@st.fragment(run_every=refresh)
def hari_ini():
    ui.hint("Kondisi semua pengiriman kontainer hari ini: apakah truk sampai di gudang pelanggan sebelum batas waktu, "
            "dan mana yang perlu diwaspadai.",
            "garis warna di kiri kartu = status jadwal (<b style='color:#1f9d63'>hijau</b> tepat waktu · "
            "<b style='color:#b7791f'>kuning</b> mepet/jam siap masih perkiraan · <b style='color:#e5484d'>merah</b> "
            "terlambat · <b style='color:#4b5058'>abu-abu</b> belum pasti). Bilah di kanan = peluang telat menurut AI.")
    k = call("/gc/v2/Shared/Kpi")
    if not k:
        return
    lk, ut = k["LocalKpi"], k["Utility"]
    ds = call("/gc/v2/Shared/DeliveryStatus") or {"Shipments": []}
    ships = ds["Shipments"]
    high = [s for s in ships if s.get("RiskLevel") == "TINGGI"]
    late = [s for s in ships if s["Status"] == "LATE"]

    ontime = lk["OnTimeRate"]
    ui.summary_cards([
        ("Pengiriman tepat waktu", pct(ontime), "green" if (ontime or 0) >= 0.95 else "orange", "✓",
         f"{lk['TripsPlanned']} dari {lk['JobsTotal']} kontainer sudah dijadwalkan"),
        ("Kontainer terlambat", f"{koma(lk['LateContainerHours'])} jam", "red" if lk["LateContainerHours"] else "green",
         "!" if lk["LateContainerHours"] else "✓", "total jam telat semua kontainer"),
        ("Berisiko telat (AI)", f"{lk.get('HighRiskShipments', 0)} Pengiriman",
         "orange" if lk.get("HighRiskShipments") else "green", "AI", "peluang telat tinggi di jalan")])

    if not ships:
        ui.insight("Belum ada pengiriman yang dijadwalkan hari ini.", "Ringkasan AI hari ini")
    else:
        teks = (f"<b>{len(ships)}</b> pengiriman dijadwalkan dengan <b>{lk['TrucksUsed']}</b> truk"
                + (f" (+{lk['SubconTrips']} trip truk sewaan)" if lk["SubconTrips"] else "") + ". ")
        teks += (f"<b>{len(late)}</b> terlambat menurut jadwal. " if late else "Semua masuk batas waktu menurut jadwal. ")
        if high:
            teks += ("AI memperingatkan " + ", ".join(f"<b>{esc(s['ShipmentRef'])}</b> ({pct(s['LateRisk'])})" for s in high)
                     + " berisiko telat karena macet, antre gate, atau rilis Bea Cukai molor.")
        if lk.get("AwaitingCustomsJobs") or lk["WaitingRelease"]:
            teks += (f" {lk.get('AwaitingCustomsJobs', 0)} kontainer jam siapnya masih perkiraan dan "
                     f"{lk['WaitingRelease']} belum bisa dijadwalkan, jadi jadwalnya masih sementara.")
        ui.insight(teks, "Ringkasan AI hari ini")

    ui.kpis([("Truk dipakai", f"{lk['TrucksUsed']} dari {lk['OwnFleet']}",
              f"{lk['SubconTrips']} trip truk sewaan", "Truk milik sendiri yang terpakai; trip sewaan = subkontraktor.", ""),
             ("Jam siap masih perkiraan", lk.get("AwaitingCustomsJobs", 0), "kontainer, jadwal sementara",
              "Jam siap kontainer masih perkiraan SmartPort / menunggu rilis Bea Cukai.",
              "yellow" if lk.get("AwaitingCustomsJobs") else ""),
             ("Belum bisa dijadwalkan", lk["WaitingRelease"], "kontainer ditahan / belum ada data",
              "Kontainer HOLD atau belum ada data bongkar.", "red" if lk["WaitingRelease"] else ""),
             ("Lama kontainer di pelabuhan", "-" if lk["AvgDwellHours"] is None else f"{koma(lk['AvgDwellHours'])} jam",
              "rata-rata sejak dibongkar", "Dwelling time: makin lama, makin padat lapangan penumpukan.", ""),
             ("Keuntungan hari ini", f"Rp{koma(ut['U'])} jt", f"versi jadwal ke-{lk['PlanVersions']}",
              f"Pendapatan Rp{koma(ut['RevenueJt'])} jt − biaya Rp{koma(ut['CostJt'])} jt − denda telat "
              f"Rp{koma(ut['RiskPenaltyJt'])} jt.", "green" if ut["U"] > 0 else "red")])

    if not ships:
        kosong("Belum ada pengiriman.")
        return
    order = {"LATE": 0, "AT_RISK": 1, "WAITING_RELEASE": 2, "ON_TIME": 3}
    ui.section("Pengiriman ke pelanggan", f"{len(ships)} pengiriman · urut dari yang paling bermasalah")
    ui.rows([kartu_shipment(s) for s in sorted(ships, key=lambda s: (order.get(s["Status"], 9), -(s.get("LateRisk") or 0)))])
    with st.expander("Lihat semua pengiriman dalam tabel"):
        st.dataframe(pd.DataFrame([{
            "Pengiriman": s["ShipmentRef"], "Pelanggan": s["Customer"], "Kontainer": s["Containers"],
            "Dijadwalkan": s["Scheduled"], "Dasar rencana": basis(s)[0],
            "Jemput pertama": ck(s["FirstPickupEpoch"]), "Kirim terakhir": ck(s["LastDeliveryEpoch"]),
            "Batas waktu": ck(s["DeadlineEpoch"]), "Kontainer telat": s["LateContainers"],
            "Express": "⚡" if s["Express"] else "", "Status jadwal": STATUS.get(s["Status"], (s["Status"],))[0],
            "Peluang telat (AI)": pct(s.get("LateRisk")), "Risiko AI": RISK.get(s.get("RiskLevel"), ("-",))[0]}
            for s in ships]), hide_index=True, width="stretch")
        st.caption("Status jadwal = hasil penyusun jadwal (menganggap waktu tempuh pasti). Peluang telat = perkiraan "
                   "model AI yang memperhitungkan ketidakpastian di jalan.")


with tabs[0]:
    hari_ini()

# --------------------------------------------------------------------------- 2. Jadwal truk
with tabs[1]:
    ui.hint("Truk mana menjemput kontainer apa, jam berapa, dan sampai di gudang pelanggan kapan. Jadwal disusun ulang "
            "otomatis kalau kapal telat, jalan ditutup, atau Bea Cukai menahan kontainer.",
            "satu baris = satu truk · satu balok = satu perjalanan (jemput di pelabuhan → tiba di gudang), warna = "
            "pengiriman · garis merah putus-putus = waktu sekarang.")
    md(ui.stepper([("Kapal bongkar", "", "SmartPort"), ("Rilis Bea Cukai", "", "kontainer boleh keluar"),
                   ("Jadwal truk disusun", "", "AI GlobalCargo"), ("Truk menjemput", "", "di pelabuhan"),
                   ("Tiba di gudang", "", "sebelum batas waktu")], 2))
    tp = call("/gc/v2/TripPlan")
    if tp and tp["Trips"]:
        df = pd.DataFrame(tp["Trips"])
        rows = []
        for _, r in df.iterrows():
            p, dl, dn = tu.from_epoch(r["PickupEpoch"]), tu.from_epoch(r["DeliveredEpoch"]), tu.from_epoch(r["DoneEpoch"])
            late = dl > tu.from_epoch(r["DeadlineEpoch"]) + 1e-6
            rows.append({"Truk": f"{r['TruckId']} ({r['TruckType']})", "Pengiriman": r["ShipmentRef"], "Job": r["JobId"],
                         "Tujuan": node(r["DestinationNode"]), "start_h": p, "end_h": dl, "Jemput": ui.clock(p),
                         "Tiba": ui.clock(dl), "Selesai bongkar": ui.clock(dn),
                         "Batas waktu": ui.clock(tu.from_epoch(r["DeadlineEpoch"])), "Telat": "🔴 telat" if late else ""})
        g = pd.DataFrame(rows)
        n_late = int((g["Telat"] != "").sum())
        ui.kpis([("Perjalanan truk", len(g), "1 perjalanan = 1 kontainer", "", ""),
                 ("Truk dipakai", g["Truk"].nunique(), "truk", "", ""),
                 ("Sampai setelah batas waktu", n_late, "kontainer", "", "red" if n_late else "green"),
                 ("Versi jadwal", f"ke-{tp['PlanVersion']}", "disusun ulang tiap ada kejadian", "", "")])
        st.plotly_chart(ui.gantt(g, "start_h", "end_h", "Truk", "Pengiriman", now_h=NOW_H, height=440,
                                 title=f"Jadwal truk versi {tp['PlanVersion']} (jemput di pelabuhan → tiba di gudang)"),
                        width="stretch")
        with st.expander(f"Daftar perjalanan ({len(g)} kontainer)"):
            st.dataframe(g.drop(columns=["start_h", "end_h"]), hide_index=True, width="stretch", height=320)
        with st.expander("Riwayat penyusunan ulang jadwal"):
            st.caption("Setiap kejadian (kapal telat, jalan ditutup, kontainer ditahan) memicu jadwal versi baru. "
                       "Perjalanan yang truknya sudah berangkat tidak dipindah.")
            v = pd.DataFrame(tp["Versions"])
            if not v.empty:
                v["CreatedSimEpoch"] = [ck(x) for x in v["CreatedSimEpoch"]]
                v = v.rename(columns={"PlanVersion": "Versi", "CreatedSimEpoch": "Waktu simulasi", "TriggerName": "Pemicu",
                                      "Strategy": "Strategi", "Mode": "Mode", "Objective": "Skor biaya (makin kecil makin baik)",
                                      "SolveMs": "Lama menghitung (ms)", "TrucksUsed": "Truk", "LateContainers": "Kontainer telat",
                                      "Evaluations": "Jumlah percobaan"})
                st.dataframe(v, hide_index=True, width="stretch")
    elif tp is not None:
        kosong("Belum ada jadwal truk.")
    with st.expander("Bagaimana AI menyusun jadwal ini?"):
        md("""<div class='ds-hint'>
<ol>
<li><b>Peta jalan</b>: waktu tempuh pelabuhan → gudang dihitung dengan rute tercepat (algoritma Dijkstra). Kalau ruas
ditutup atau macet, rutenya ikut berubah.</li>
<li><b>Satu kontainer = satu pekerjaan</b> dengan jam paling cepat bisa dijemput (setelah bongkar + rilis Bea Cukai)
dan batas waktu tiba di gudang pelanggan.</li>
<li><b>Susun awal</b>: pekerjaan dengan batas waktu terdekat (dan pelanggan prioritas) didahulukan; mode "atur
sendiri" memakai urutan datang.</li>
<li><b>Perbaiki</b>: AI mencoba memindah pekerjaan antar truk (local search) selama hasilnya lebih baik.</li>
<li><b>Yang dihitung</b>: keterlambatan × prioritas pelanggan, denda kontrak, lembur sopir, dan kepadatan pelabuhan.</li>
<li>Setelah jadwal jadi, <b>model AI</b> menilai peluang telat tiap pengiriman (tab Risiko Telat).</li>
</ol>
<span class='how'>Istilah teknis: multi-trip VRPTW full-truckload, konstruksi greedy EDD + local search relocate.</span>
</div>""")

# --------------------------------------------------------------------------- 3. Rute jalan
with tabs[2]:
    ui.hint("Peta jalan dari pelabuhan ke gudang pelanggan. Pilih titik asal dan tujuan untuk melihat rute tercepat "
            "saat ini, termasuk jalan yang ditutup atau macet.",
            "<b style='color:#1f9d63'>hijau tebal</b> = rute tercepat terpilih · <b style='color:#e5484d'>merah "
            "putus-putus</b> = jalan ditutup · <b style='color:#ea7a2e'>oranye</b> = macet · abu-abu = lancar. "
            "Arahkan kursor ke garis untuk detail.")
    rn = call("/gc/v2/RoadNetwork")
    if rn:
        nodes = {n["NodeId"]: n for n in rn["Nodes"]}
        names = list(nodes)
        c1, c2 = st.columns(2)
        a = c1.selectbox("Dari", names, index=names.index("PORT") if "PORT" in names else 0, format_func=node)
        b = c2.selectbox("Ke", names, index=names.index("WH_CIKARANG") if "WH_CIKARANG" in names else 0, format_func=node)
        r = call(f"/gc/v2/Route?From={a}&To={b}") if a != b else None
        path = r["Path"] if r else []
        on_path = {frozenset(x) for x in zip(path, path[1:])}
        closed_n = sum(1 for e in rn["Edges"] if e["Status"] != "OPEN")
        jam_n = sum(1 for e in rn["Edges"] if e["Status"] == "OPEN" and e["CongestionFactor"] > 1)
        if r:
            ui.banner("ok", f"Rute tercepat {node(a)} → {node(b)}: {koma(round(r['Minutes']))} menit",
                      "Lewat " + " → ".join(node(x) for x in r["Path"])
                      + (f". Saat ini {closed_n} ruas ditutup dan {jam_n} ruas macet." if closed_n or jam_n else "."))
        elif a == b:
            ui.banner("info", "Titik asal dan tujuan sama.", "Pilih tujuan lain untuk melihat rute.")
        fig = go.Figure()
        for e in rn["Edges"]:
            na, nb = nodes[e["FromNode"]], nodes[e["ToNode"]]
            closed = e["Status"] != "OPEN"
            hot = frozenset((e["FromNode"], e["ToNode"])) in on_path
            color = "#e5484d" if closed else ("#1f9d63" if hot else ("#ea7a2e" if e["CongestionFactor"] > 1 else "#c3c7cd"))
            fig.add_trace(go.Scatter(x=[na["Lon"], nb["Lon"]], y=[na["Lat"], nb["Lat"]], mode="lines",
                                     line=dict(color=color, width=6 if hot else (4 if closed else 2),
                                               dash="dot" if closed else "solid"),
                                     hoverinfo="text", showlegend=False,
                                     text=f"{node(e['FromNode'])}–{node(e['ToNode'])} ({e['RoadType']}): "
                                          f"{e['Minutes']:.0f} menit × kepadatan {e['CongestionFactor']} · "
                                          f"{'DITUTUP' if closed else 'buka'}"))
        kinds = {"port": "#2563eb", "depot": "#7c3aed", "warehouse": "#b7791f"}
        fig.add_trace(go.Scatter(x=[n["Lon"] for n in nodes.values()], y=[n["Lat"] for n in nodes.values()],
                                 mode="markers+text", text=[node(x) for x in names], textposition="top center",
                                 marker=dict(size=12, color=[kinds.get(n["Kind"], "#c3c7cd") for n in nodes.values()]),
                                 hovertext=[n["Name"] for n in nodes.values()], showlegend=False))
        fig.update_layout(height=480, margin=dict(l=0, r=0, t=10, b=0), xaxis_title="Bujur", yaxis_title="Lintang",
                          paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        fig.update_xaxes(gridcolor="rgba(127,127,127,.15)", zeroline=False)
        fig.update_yaxes(gridcolor="rgba(127,127,127,.15)", zeroline=False)
        st.plotly_chart(fig, width="stretch")
        st.caption("Titik: biru = pelabuhan · ungu = pool truk · coklat = gudang pelanggan.")
        ui.section("Waktu tempuh pelabuhan → tiap gudang", "dipakai saat menyusun jadwal truk")
        st.dataframe(pd.DataFrame([{
            "Tujuan": node(k), "Menit (jalan normal)": v.get("NormalMinutes"), "Menit (sekarang)": v["Minutes"],
            "Selisih": (None if v["Minutes"] is None or v.get("NormalMinutes") is None
                        else f"{v['Minutes'] - v['NormalMinutes']:+.0f} menit"),
            "Lewat": " → ".join(node(x) for x in (v["Path"] or [])) or "tidak bisa dicapai"}
            for k, v in rn["Routes"].items()]), hide_index=True, width="stretch")

# --------------------------------------------------------------------------- 4. Risiko telat (AI)
with tabs[3]:
    ui.hint("Jadwal truk disusun seolah-olah waktu tempuh pasti. Di lapangan ada macet jam sibuk, antre gate, dan rilis "
            "Bea Cukai yang molor. Model AI ini belajar dari ±10 ribu perjalanan untuk memperkirakan peluang tiap "
            "pengiriman terlambat, sebagai peringatan dini.",
            "bilah = peluang telat (makin panjang makin berisiko) · <b style='color:#e5484d'>merah</b> tinggi · "
            "<b style='color:#b7791f'>kuning</b> sedang · <b style='color:#1f9d63'>hijau</b> rendah.")
    cur = call("/gc/v2/Risk")
    if cur and cur["Shipments"]:
        sh = sorted(cur["Shipments"], key=lambda s: -s["LateRisk"])
        high = [s for s in sh if s["RiskLevel"] == "TINGGI"]
        if high:
            md(ui.ai_box("<b>Waspadai " + ", ".join(f"{esc(s['ShipmentRef'])} ({pct(s['LateRisk'])})" for s in high)
                         + ".</b> Pertimbangkan menambah truk, menjemput lebih awal, atau meminta layanan express. "
                         "Jadwal tidak diubah otomatis; keputusan tetap di tangan Logistics Manager.",
                         "Rekomendasi AI, bukan keputusan"))
        else:
            md(ui.ai_box("Tidak ada pengiriman dengan peluang telat tinggi pada jadwal saat ini.",
                         "Rekomendasi AI, bukan keputusan"))
        cards = []
        for s in sh:
            rtxt, rlvl = RISK.get(s["RiskLevel"], (s["RiskLevel"], "gray"))
            f = s["Features"]
            alasan = []
            if f.get("slack_h", 9) < 1:
                alasan.append(f"sisa waktu ke batas hanya {koma(round(f['slack_h'], 1))} jam")
            if f.get("peak_share", 0) >= 0.4:
                alasan.append(f"{f['peak_share']:.0%} perjalanan di jam sibuk")
            if f.get("estimated_share", 0) > 0:
                alasan.append(f"{f['estimated_share']:.0%} kontainer belum dirilis")
            if f.get("congestion_ratio", 1) > 1.1:
                alasan.append("jalan sedang macet")
            if f.get("max_trip_index", 1) >= 3:
                alasan.append(f"satu truk menanggung {f['max_trip_index']} perjalanan berurutan")
            cards.append(ui.row_card(
                f"{esc(s['ShipmentRef'])}",
                [("Sisa waktu ke batas", f"{koma(round(f.get('slack_h', 0), 1))} jam", True),
                 ("Kontainer · truk", f"{f.get('containers', '-')} kontainer · {f.get('trucks_assigned', '-')} truk"),
                 ("Waktu tempuh rute", f"{koma(round(f.get('route_min', 0)))} menit"),
                 ("Kenapa?", esc(", ".join(alasan) or "kondisi normal"))],
                t=rlvl, badge_html=ui.badge(f"RISIKO {rtxt.upper()}", rlvl),
                right_html=ui.progress("Peluang telat", pct(s["LateRisk"]), s["LateRisk"] * 100, rlvl)))
        ui.section(f"Risiko tiap pengiriman pada jadwal versi {cur['PlanVersion']}", "urut dari yang paling berisiko")
        ui.rows(cards)
        with st.expander("Lihat angka masukan model per pengiriman"):
            st.dataframe(pd.DataFrame([{"Pengiriman": s["ShipmentRef"], "Peluang telat": s["LateRisk"],
                                        "Risiko": RISK.get(s["RiskLevel"], (s["RiskLevel"],))[0], **s["Features"]}
                                       for s in sh]),
                         hide_index=True, width="stretch",
                         column_config={"Peluang telat": st.column_config.ProgressColumn(min_value=0, max_value=1,
                                                                                         format="%.2f")})
    elif cur is not None:
        kosong("Belum ada jadwal aktif untuk dinilai.")

    ui.section("Coba sendiri: bagaimana kalau kondisinya begini?")
    st.caption("Ubah kondisi satu pengiriman lalu klik **Hitung**. AI memperkirakan peluang telatnya.")
    with st.form("whatif_risk", border=True):
        c = st.columns(3)
        body = {"slack_h": c[0].slider("Sisa waktu ke batas (jam)", -3.0, 8.0, 1.5, 0.25,
                                       help="Selisih jadwal tiba dengan batas waktu pelanggan. Negatif = sudah telat."),
                "containers": c[0].number_input("Jumlah kontainer", 1, 40, 6),
                "route_min": c[0].number_input("Waktu tempuh rute (menit)", 10, 400, 84),
                "congestion_ratio": c[1].slider("Kemacetan jalan", 1.0, 3.0, 1.0, 0.05,
                                                help="1 = lancar, 2 = waktu tempuh dua kali lipat."),
                "max_trip_index": c[1].number_input("Perjalanan berurutan terbanyak di satu truk", 1, 20, 2,
                                                    help="Makin banyak, makin besar efek domino kalau satu perjalanan molor."),
                "trucks_assigned": c[1].number_input("Jumlah truk yang melayani", 1, 40, 3),
                "estimated_share": c[2].slider("Porsi kontainer belum dirilis Bea Cukai", 0.0, 1.0, 0.0, 0.05),
                "peak_share": c[2].slider("Porsi perjalanan di jam sibuk", 0.0, 1.0, 0.3, 0.05),
                "night_share": c[2].slider("Porsi perjalanan malam hari", 0.0, 1.0, 0.0, 0.05)}
        submitted = st.form_submit_button("Hitung", type="primary")
    if submitted:
        res = call("/gc/v2/Risk/WhatIf", body=body)
        if res:
            st.session_state["gc_whatif_last"] = res
    res = st.session_state.get("gc_whatif_last")
    if res:
        rtxt, rlvl = RISK.get(res["RiskLevel"], (res["RiskLevel"], "gray"))
        ui.banner(rlvl, f"Peluang telat: {pct(res['LateRisk'])} (risiko {rtxt.lower()})",
                  "Perkiraan model AI untuk kondisi di atas. Coba tambah truk atau sisa waktu untuk melihat pengaruhnya.")

    with st.expander("Seberapa akurat AI ini?"):
        rm = call("/gc/v2/RiskModel")
        if rm:
            m = rm["Metrics"]
            ui.kpis([("Ketepatan membedakan telat/tidak", koma(m["roc_auc"]), "1 = sempurna, 0,5 = tebak-tebakan",
                      f"ROC-AUC. Pembanding regresi logistik: {koma(m['baseline_logreg_roc_auc'])}.", ""),
                     ("Pengiriman telat yang tertangkap", pct(m["recall_late"]),
                      f"aturan sederhana: {pct(m['baseline_rule_recall_late'])}", "Recall kelas telat.", "green"),
                     ("Tebakan benar", pct(m["accuracy"]), f"aturan sederhana: {pct(m['baseline_rule_accuracy'])}",
                      "Akurasi.", ""),
                     ("Kalibrasi peluang", koma(m["brier"]), "makin kecil makin baik", "Brier score.", ""),
                     ("Data latih / uji", f"{m['n_train']} / {m['n_test']}", "perjalanan (data sintetis)", "", "")])
            fi = pd.DataFrame(rm["Features"]).sort_values("Importance")
            fig = go.Figure(go.Bar(x=fi["Importance"], y=fi["Label"], orientation="h", marker_color="#7c3aed"))
            fig.update_layout(height=320, margin=dict(l=10, r=10, t=40, b=10),
                              title="Faktor yang paling memengaruhi keterlambatan", paper_bgcolor="rgba(0,0,0,0)",
                              plot_bgcolor="rgba(0,0,0,0)", xaxis_tickformat=".0%")
            st.plotly_chart(fig, width="stretch")
            st.caption("Model: Gradient Boosting Classifier. Aturan sederhana = 'telat kalau sisa waktu < 0'.")

# --------------------------------------------------------------------------- 5. Truk, kontainer & kontrak
with tabs[4]:
    ui.hint("Armada truk, kesiapan tiap kontainer di pelabuhan, dan kontrak dengan pelanggan.",
            "kontainer <b style='color:#1f9d63'>siap dijemput</b> sudah dirilis · <b style='color:#b7791f'>perkiraan</b> "
            "jam siapnya belum pasti · <b style='color:#e5484d'>ditahan</b> belum boleh keluar · "
            "<b style='color:#4b5058'>belum pasti</b> belum ada data bongkar.")
    fl = call("/gc/v2/Fleet")
    jb = call("/gc/v2/Jobs")
    ct = call("/gc/v2/Contracts")
    if jb:
        jobs = jb["Jobs"]
        cnt: dict[str, int] = {}
        for j in jobs:
            cnt[j.get("ReadyStatus")] = cnt.get(j.get("ReadyStatus"), 0) + 1
        unknown = sum(v for s, v in cnt.items() if s not in READY)
        ui.summary_cards([("Siap dijemput", f"{cnt.get('CONFIRMED', 0)} Kontainer", "green", "✓", "sudah dirilis"),
                          ("Jam siap masih perkiraan", f"{cnt.get('ESTIMATED', 0)} Kontainer", "orange", "~",
                           "jadwal truknya sementara"),
                          ("Ditahan / belum pasti", f"{cnt.get('HOLD', 0) + unknown} Kontainer",
                           "red" if cnt.get("HOLD") else "gray", "!",
                           f"{cnt.get('HOLD', 0)} ditahan · {unknown} belum ada data")])
    if fl:
        ui.section("Armada truk", f"{len(fl['Trucks'])} truk")
        st_txt = {"AVAILABLE": ("Siap jalan", "ok"), "BUSY": ("Sedang jalan", "info"), "BREAKDOWN": ("Rusak", "bad"),
                  "UNAVAILABLE": ("Tidak tersedia", "bad")}
        ui.rows([ui.row_card(
            f"{esc(t['TruckId'])} — {esc(t.get('PlateNo') or '')}",
            [("Sopir", esc(t.get("DriverName") or "-")), ("Jenis", "Milik sendiri" if t["Type"] == "OWN" else "Sewaan"),
             ("Pangkalan", esc(node(t.get("HomeNode")))), ("Biaya per perjalanan", f"Rp{koma(t.get('CostPerTrip'))} jt"),
             ("Khusus untuk", esc(t.get("DedicatedShipment") or "semua pengiriman"))],
            t=st_txt.get(t["Status"], (t["Status"], "gray"))[1],
            badge_html=ui.badge(st_txt.get(t["Status"], (t["Status"], "gray"))[0].upper(),
                                st_txt.get(t["Status"], (t["Status"], "gray"))[1]))
            for t in fl["Trucks"]])
    if jb:
        with st.expander(f"Kesiapan tiap kontainer ({len(jb['Jobs'])} kontainer, 1 kontainer = 1 pekerjaan truk)"):
            d = epoch_cols(pd.DataFrame(jb["Jobs"]))
            d.insert(0, "Kesiapan", [READY.get(j.get("ReadyStatus"), READY_UNKNOWN)[0] for j in jb["Jobs"]])
            st.dataframe(d, hide_index=True, width="stretch", height=320)
    if ct:
        ui.section("Kontrak dengan pelanggan")
        st.dataframe(epoch_cols(pd.DataFrame(ct["Contracts"])).rename(columns={
            "ContractId": "Kontrak", "Customer": "Pelanggan", "ShipmentRef": "Pengiriman", "DestinationNode": "Tujuan",
            "DeadlineEpoch": "Batas waktu", "Containers": "Kontainer", "Type": "Jenis",
            "PricePerTrip": "Harga per perjalanan (jt)", "Surcharge": "Biaya tambahan (jt)",
            "PenaltyRate": "Tarif denda telat (jt)", "Status": "Status"}), hide_index=True, width="stretch")
        if ct["Quotes"]:
            with st.expander("Penawaran harga ke pelanggan (permintaan → penawaran → terima/tolak)"):
                st.caption("Pelanggan meminta penawaran (CFP), GlobalCargo mengirim harga (PROPOSE), pelanggan menerima "
                           "atau menolak. Protokol: Contract Net.")
                q = pd.DataFrame(ct["Quotes"])
                st.dataframe(epoch_cols(q.drop(columns=["PayloadJson"])), hide_index=True, width="stretch")
                pick = st.selectbox("Lihat isi penawaran", q["QuoteId"].tolist(), key="gc_quote")
                st.json(q.set_index("QuoteId").loc[pick, "PayloadJson"], expanded=False)

# --------------------------------------------------------------------------- 6. Untuk teknisi
with tabs[5]:
    ui.hint("Cara kerja sistem di balik layar: agen AI dan pesan antar perusahaan, data mentah API, serta aturan akses "
            "dan audit.", "pilih bagian yang ingin dilihat. Orang awam boleh melewati tab ini.")
    bagian = st.segmented_control("Pilih bagian", ["Agen AI & pesan", "Data mentah API", "Aturan akses & audit"],
                                  default="Agen AI & pesan", key="gc_tech_section") or "Agen AI & pesan"
    if bagian == "Agen AI & pesan":
        st.caption("Agen = program AI kecil yang bekerja otomatis (menyusun jadwal, menghitung rute, menawar kontrak). "
                   "Di bawah ini pesan yang mereka kirim/terima dari perusahaan lain (format A2A).")
        ui.agents_panel(EID)
        ui.messages_panel(EID)
    elif bagian == "Data mentah API":
        st.caption("Format asli data GlobalCargo: envelope {Status, Data}, nama PascalCase, waktu Unix epoch. "
                   "Dashboard menerjemahkannya ke jam WIB dan bahasa sehari-hari.")
        ui.explorer(EID, {"Fleet": ("/gc/v2/Fleet", "json"), "Jobs": ("/gc/v2/Jobs", "json"),
                          "TripPlan": ("/gc/v2/TripPlan", "json"), "RoadNetwork": ("/gc/v2/RoadNetwork", "json"),
                          "Contracts": ("/gc/v2/Contracts", "json"),
                          "DeliveryStatus (shared)": ("/gc/v2/Shared/DeliveryStatus", "json"),
                          "Kpi (shared)": ("/gc/v2/Shared/Kpi", "json"), "Risk (ML)": ("/gc/v2/Risk", "json"),
                          "RiskModel (ML)": ("/gc/v2/RiskModel", "json"),
                          "Agent card (A2A)": ("/.well-known/agent-card.json", "json")})
    else:
        st.caption("Siapa boleh mengakses data apa (governance), dan catatan semua kejadian yang tidak bisa diubah "
                   "diam-diam (audit hash-chain).")
        ui.governance_panel(EID)
        st.divider()
        ui.audit_panel(EID)
