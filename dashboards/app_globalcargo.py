"""Dashboard GlobalCargo Logistics (port 8503).

Role tunggal: Logistics Manager. Format native API GlobalCargo: envelope {Status, Data}, PascalCase, Unix epoch.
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
from common.config import api_url  # noqa: E402

EID = "globalcargo"
ROLE = "Logistics Manager"
ui.setup(EID)
user = ui.login(EID)
ui.header(EID, user)
if not user:
    st.info("Silakan masuk melalui panel kiri (login simulasi).")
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
    """Ubah semua kolom *Epoch menjadi jam yang mudah dibaca (data asli tetap ada di Data Explorer)."""
    d = df.copy()
    for c in d.columns:
        if c.endswith("Epoch"):
            d[c] = [ck(x) if x == x else "-" for x in d[c]]
    return d


def pct(x):
    return "-" if x is None else f"{x:.0%}"


RISK_ICON = {"TINGGI": "🔴 TINGGI", "SEDANG": "🟠 SEDANG", "RENDAH": "🟢 RENDAH"}
STATUS_ICON = {"ON_TIME": "🟢 ON_TIME", "AT_RISK": "🟠 AT_RISK", "LATE": "🔴 LATE", "WAITING_RELEASE": "⏸️ WAITING_RELEASE"}

health = None
try:
    health = requests.get(f"{api_url(EID)}/health", timeout=5).json()
except Exception:
    pass
if not health:
    st.error(f"Server API GlobalCargo belum berjalan di {api_url(EID)}. Jalankan `python run_all.py --open` "
             "lalu muat ulang halaman ini. Log server: `logs/api_globalcargo.log`.")
    st.stop()
if user.get("role") != ROLE:
    st.sidebar.caption(f"Peran tunggal dashboard ini: **{ROLE}**.")
NOW_H = float(health.get("sim_time_h", 0.0))

tabs = st.tabs(["📊 Ringkasan", "🚚 Jadwal Truk (VRPTW)", "🛣️ Jaringan Jalan", "🤖 Risiko Telat (ML)",
                "📑 Job & Kontrak", "🧠 Agen & Pesan", "🗂️ Data Explorer", "🔒 Audit & Governance"])


# --------------------------------------------------------------------------- 1. Ringkasan
@st.fragment(run_every=refresh)
def overview():
    k = call("/gc/v2/Shared/Kpi")
    if not k:
        return
    lk, ut = k["LocalKpi"], k["Utility"]
    st.caption(f"Strategi **{health.get('strategy')}** · adaptive **{health.get('adaptive')}** · "
               f"waktu simulasi **{ui.clock(NOW_H)}** · versi rencana **v{lk['PlanVersions']}**")
    c = st.columns(4)
    c[0].metric("Trip direncanakan", f"{lk['TripsPlanned']}/{lk['JobsTotal']}")
    c[1].metric("Tepat waktu (rencana)", pct(lk["OnTimeRate"]))
    c[2].metric("Kontainer-jam terlambat", lk["LateContainerHours"])
    c[3].metric("Rata dwelling di yard", "-" if lk["AvgDwellHours"] is None else f"{lk['AvgDwellHours']} j")
    c = st.columns(4)
    c[0].metric("Truk dipakai (trip subkon)", f"{lk['TrucksUsed']}/{lk['OwnFleet']} ({lk['SubconTrips']})")
    c[1].metric("Belum release Bea Cukai", f"{lk.get('AwaitingCustomsJobs', 0)} estimasi · {lk['WaitingRelease']} belum siap",
                help="Estimasi = ready time masih perkiraan SmartPort, rencananya tentatif. Belum siap = kontainer "
                     "HOLD atau belum ada data bongkar, sehingga belum bisa dijadwalkan.")
    c[2].metric("Shipment risiko tinggi (ML)", lk.get("HighRiskShipments", 0))
    c[3].metric("Utilitas U_GC", f"{ut['U']} jt", help=f"Pendapatan {ut['RevenueJt']} − biaya {ut['CostJt']} − "
                                                         f"penalti SLA {ut['RiskPenaltyJt']} (juta Rp)")
    ds = call("/gc/v2/Shared/DeliveryStatus")
    if not ds or not ds["Shipments"]:
        st.info("Belum ada shipment. Jalankan skenario dari Control Center.")
        return
    high = [s for s in ds["Shipments"] if s.get("RiskLevel") == "TINGGI"]
    if high:
        st.warning("⚠️ **Early warning (ML):** " + ", ".join(
            f"{s['ShipmentRef']} P(telat) {pct(s['LateRisk'])}" for s in high)
            + ". Optimizer menganggap waktu tempuh pasti, model ML memperhitungkan ketidakpastian di jalan.")
    st.dataframe(pd.DataFrame([{
        "Shipment": s["ShipmentRef"], "Pelanggan": s["Customer"], "Kontainer": s["Containers"],
        "Terjadwal": s["Scheduled"], "Basis rencana": "✅ release" if s.get("PlanBasis") == "CONFIRMED" else
        f"⏳ tentatif ({s.get('EstimatedContainers', 0)} est, {s.get('HoldContainers', 0)} hold)",
        "Pickup pertama": ck(s["FirstPickupEpoch"]), "Kirim terakhir": ck(s["LastDeliveryEpoch"]),
        "Deadline": ck(s["DeadlineEpoch"]), "Telat (rencana)": s["LateContainers"],
        "Express": "⚡" if s["Express"] else "", "Status rencana": STATUS_ICON.get(s["Status"], s["Status"]),
        "P(telat) ML": pct(s.get("LateRisk")), "Risiko ML": RISK_ICON.get(s.get("RiskLevel"), "-")}
        for s in ds["Shipments"]]), hide_index=True, width="stretch")
    st.caption("Status rencana = hasil optimizer (deterministik). P(telat) ML = peluang telat di lapangan "
               "(model Gradient Boosting). Format native: envelope {Status, Data}, PascalCase, Unix epoch.")


with tabs[0]:
    overview()

# --------------------------------------------------------------------------- 2. Jadwal truk
with tabs[1]:
    tp = call("/gc/v2/TripPlan")
    if tp and tp["Trips"]:
        df = pd.DataFrame(tp["Trips"])
        rows = []
        for _, r in df.iterrows():
            p, dl, dn = tu.from_epoch(r["PickupEpoch"]), tu.from_epoch(r["DeliveredEpoch"]), tu.from_epoch(r["DoneEpoch"])
            late = dl > tu.from_epoch(r["DeadlineEpoch"]) + 1e-6
            rows.append({"Truk": f"{r['TruckId']} ({r['TruckType']})", "Shipment": r["ShipmentRef"], "Job": r["JobId"],
                         "Tujuan": r["DestinationNode"], "start_h": p, "end_h": dl, "Pickup": ui.clock(p),
                         "Tiba": ui.clock(dl), "Selesai bongkar": ui.clock(dn),
                         "Deadline": ui.clock(tu.from_epoch(r["DeadlineEpoch"])), "Telat": "🔴" if late else ""})
        g = pd.DataFrame(rows)
        st.plotly_chart(ui.gantt(g, "start_h", "end_h", "Truk", "Shipment", now_h=NOW_H, height=440,
                                 title=f"Rencana trip v{tp['PlanVersion']} (pickup di terminal → tiba di gudang)"),
                        width="stretch")
        with st.expander(f"Daftar trip ({len(g)} kontainer)"):
            st.dataframe(g.drop(columns=["start_h", "end_h"]), hide_index=True, width="stretch", height=320)
        st.markdown("**Riwayat versi rencana (adaptive replanning)**")
        v = pd.DataFrame(tp["Versions"])
        if not v.empty:
            v["CreatedSimEpoch"] = [ck(x) for x in v["CreatedSimEpoch"]]
            v = v.rename(columns={"PlanVersion": "Versi", "CreatedSimEpoch": "Waktu sim", "TriggerName": "Pemicu",
                                  "Strategy": "Strategi", "Mode": "Mode", "Objective": "Objektif",
                                  "SolveMs": "Waktu solve (ms)", "TrucksUsed": "Truk", "LateContainers": "Telat",
                                  "Evaluations": "Evaluasi LS"})
            st.dataframe(v, hide_index=True, width="stretch")
    elif tp is not None:
        st.info("Belum ada rencana trip. Jalankan skenario dari Control Center (tab Skenario & Lingkungan).")
    with st.expander("Algoritma"):
        st.markdown("""- **Graf jalan + Dijkstra (networkx)** menghitung waktu tempuh Port→Gudang; berubah saat ruas ditutup / macet.
- **Multi-trip VRPTW (full-truckload)**: setiap kontainer = job dengan *ready time* (bongkar + release Bea Cukai) dan *deadline*.
- **Konstruksi greedy** (EDD berbobot prioritas untuk mode kolaboratif, FCFS untuk mode lokal) + **local search relocate**.
- Fungsi tujuan kolaboratif: Σ bobot prioritas importir × keterlambatan shipment + SLA + lembur + kongesti yard (dwelling).
- Fungsi tujuan lokal: hanya biaya GlobalCargo (SLA kecil, lembur, jumlah truk).
- Trip yang pickup-nya sudah lewat **dibekukan** saat replanning (truk sudah jalan tidak dipindah).
- Setelah rencana jadi, **model ML** menilai peluang telat tiap shipment (tab 🤖 Risiko Telat).""")

# --------------------------------------------------------------------------- 3. Jaringan jalan
with tabs[2]:
    rn = call("/gc/v2/RoadNetwork")
    if rn:
        nodes = {n["NodeId"]: n for n in rn["Nodes"]}
        names = list(nodes)
        c1, c2 = st.columns(2)
        a = c1.selectbox("Dari", names, index=names.index("PORT") if "PORT" in names else 0)
        b = c2.selectbox("Ke", names, index=names.index("WH_CIKARANG") if "WH_CIKARANG" in names else 0)
        r = call(f"/gc/v2/Route?From={a}&To={b}") if a != b else None
        path = r["Path"] if r else []
        on_path = {frozenset(x) for x in zip(path, path[1:])}
        fig = go.Figure()
        for e in rn["Edges"]:
            na, nb = nodes[e["FromNode"]], nodes[e["ToNode"]]
            closed = e["Status"] != "OPEN"
            hot = frozenset((e["FromNode"], e["ToNode"])) in on_path
            color = "#C0392B" if closed else ("#1E8449" if hot else ("#E67E22" if e["CongestionFactor"] > 1 else "#95A5A6"))
            fig.add_trace(go.Scatter(x=[na["Lon"], nb["Lon"]], y=[na["Lat"], nb["Lat"]], mode="lines",
                                     line=dict(color=color, width=6 if hot else (4 if closed else 2),
                                               dash="dot" if closed else "solid"),
                                     hoverinfo="text", showlegend=False,
                                     text=f"{e['FromNode']}–{e['ToNode']} ({e['RoadType']}): {e['Minutes']:.0f} mnt × "
                                          f"{e['CongestionFactor']} · {e['Status']}"))
        kinds = {"port": "#1F618D", "depot": "#7D3C98", "warehouse": "#B9770E"}
        fig.add_trace(go.Scatter(x=[n["Lon"] for n in nodes.values()], y=[n["Lat"] for n in nodes.values()],
                                 mode="markers+text", text=names, textposition="top center",
                                 marker=dict(size=11, color=[kinds.get(n["Kind"], "#95A5A6") for n in nodes.values()]),
                                 hovertext=[n["Name"] for n in nodes.values()], showlegend=False))
        fig.update_layout(height=480, margin=dict(l=0, r=0, t=10, b=0), xaxis_title="Lon", yaxis_title="Lat")
        st.plotly_chart(fig, width="stretch")
        if r:
            st.success(f"Dijkstra {a} → {b}: **{r['Minutes']:.0f} menit** via {' → '.join(r['Path'])}")
        st.caption("Hijau tebal = rute tercepat terpilih · merah putus-putus = ruas ditutup · oranye = kongesti.")
        st.markdown("**Rute tercepat dari PORT ke tiap gudang (dipakai optimizer)**")
        st.dataframe(pd.DataFrame([{
            "Tujuan": k, "Menit normal": v.get("NormalMinutes"), "Menit sekarang": v["Minutes"],
            "Selisih": (None if v["Minutes"] is None or v.get("NormalMinutes") is None
                        else f"{v['Minutes'] - v['NormalMinutes']:+.0f}"),
            "Jalur": " → ".join(v["Path"] or []) or "tidak terjangkau"} for k, v in rn["Routes"].items()]),
            hide_index=True, width="stretch")

# --------------------------------------------------------------------------- 4. Risiko telat (ML)
with tabs[3]:
    st.markdown("#### Prediksi risiko keterlambatan per shipment (Gradient Boosting Classifier)")
    st.caption("Optimizer VRPTW menghasilkan jadwal dengan waktu tempuh pasti. Model ini belajar dari ±10 ribu "
               "realisasi rencana di dunia yang tidak pasti (macet jam sibuk, antre gate, release Bea Cukai molor) "
               "dan memberi P(telat). Hasilnya peringatan dini, bukan pengganti optimizer.")
    rm = call("/gc/v2/RiskModel")
    if rm:
        m = rm["Metrics"]
        c = st.columns(5)
        c[0].metric("ROC-AUC", m["roc_auc"], help=f"Logistic Regression: {m['baseline_logreg_roc_auc']}")
        c[1].metric("Recall shipment telat", pct(m["recall_late"]),
                    delta=f"{(m['recall_late'] - m['baseline_rule_recall_late']) * 100:+.0f} poin vs aturan slack<0")
        c[2].metric("Akurasi", pct(m["accuracy"]), delta=f"{(m['accuracy'] - m['baseline_rule_accuracy']) * 100:+.0f} poin")
        c[3].metric("Brier score", m["brier"], help="Makin kecil makin baik (kalibrasi probabilitas)")
        c[4].metric("Data latih / uji", f"{m['n_train']} / {m['n_test']}")
        fi = pd.DataFrame(rm["Features"]).sort_values("Importance")
        fig = go.Figure(go.Bar(x=fi["Importance"], y=fi["Label"], orientation="h", marker_color="#B9770E"))
        fig.update_layout(height=320, margin=dict(l=10, r=10, t=30, b=10), title="Feature importance")
        st.plotly_chart(fig, width="stretch")
    cur = call("/gc/v2/Risk")
    if cur and cur["Shipments"]:
        st.markdown(f"**Risiko pada rencana aktif v{cur['PlanVersion']}**")
        st.dataframe(pd.DataFrame([{"Shipment": s["ShipmentRef"], "P(telat)": s["LateRisk"],
                                    "Level": RISK_ICON.get(s["RiskLevel"], s["RiskLevel"]), **s["Features"]}
                                   for s in cur["Shipments"]]),
                     hide_index=True, width="stretch",
                     column_config={"P(telat)": st.column_config.ProgressColumn(min_value=0, max_value=1, format="%.2f")})
    elif cur is not None:
        st.info("Belum ada rencana aktif untuk dinilai.")
    with st.form("whatif_risk"):
        st.markdown("**What-if:** ubah kondisi satu shipment lalu lihat P(telat)")
        c = st.columns(3)
        body = {"slack_h": c[0].slider("Sisa waktu ke deadline (jam)", -3.0, 8.0, 1.5, 0.25),
                "containers": c[0].number_input("Jumlah kontainer", 1, 40, 6),
                "route_min": c[0].number_input("Waktu tempuh rute (menit)", 10, 400, 84),
                "congestion_ratio": c[1].slider("Rasio kongesti", 1.0, 3.0, 1.0, 0.05),
                "max_trip_index": c[1].number_input("Urutan trip terdalam di satu truk", 1, 20, 2),
                "trucks_assigned": c[1].number_input("Jumlah truk yang melayani", 1, 40, 3),
                "estimated_share": c[2].slider("Porsi kontainer belum release", 0.0, 1.0, 0.0, 0.05),
                "peak_share": c[2].slider("Porsi trip jam sibuk", 0.0, 1.0, 0.3, 0.05),
                "night_share": c[2].slider("Porsi trip malam", 0.0, 1.0, 0.0, 0.05)}
        if st.form_submit_button("Prediksi", type="primary"):
            res = call("/gc/v2/Risk/WhatIf", body=body)
            if res:
                st.metric("P(telat)", pct(res["LateRisk"]), help=res["RiskLevel"])
                st.progress(res["LateRisk"], text=RISK_ICON.get(res["RiskLevel"], res["RiskLevel"]))

# --------------------------------------------------------------------------- 5. Job & kontrak
with tabs[4]:
    fl = call("/gc/v2/Fleet")
    ct = call("/gc/v2/Contracts")
    jb = call("/gc/v2/Jobs")
    if fl:
        st.markdown("**Armada**")
        st.dataframe(epoch_cols(pd.DataFrame(fl["Trucks"])), hide_index=True, width="stretch")
    if ct:
        st.markdown("**Kontrak (Contract Net Protocol)**")
        st.dataframe(epoch_cols(pd.DataFrame(ct["Contracts"])), hide_index=True, width="stretch")
        if ct["Quotes"]:
            st.markdown("**Penawaran (CFP → PROPOSE → ACCEPT/REJECT)**")
            q = pd.DataFrame(ct["Quotes"])
            st.dataframe(epoch_cols(q.drop(columns=["PayloadJson"])), hide_index=True, width="stretch")
            pick = st.selectbox("Lihat isi penawaran", q["QuoteId"].tolist(), key="gc_quote")
            st.json(q.set_index("QuoteId").loc[pick, "PayloadJson"], expanded=False)
    if jb:
        st.markdown("**Job transport (1 kontainer = 1 job)**")
        st.dataframe(epoch_cols(pd.DataFrame(jb["Jobs"])), hide_index=True, width="stretch", height=300)

# --------------------------------------------------------------------------- 6-8
with tabs[5]:
    ui.agents_panel(EID)
    st.markdown("#### Pesan A2A yang melibatkan GlobalCargo")
    ui.messages_panel(EID)

with tabs[6]:
    ui.explorer(EID, {"Fleet": ("/gc/v2/Fleet", "json"), "Jobs": ("/gc/v2/Jobs", "json"),
                      "TripPlan": ("/gc/v2/TripPlan", "json"), "RoadNetwork": ("/gc/v2/RoadNetwork", "json"),
                      "Contracts": ("/gc/v2/Contracts", "json"), "DeliveryStatus (shared)": ("/gc/v2/Shared/DeliveryStatus", "json"),
                      "Kpi (shared)": ("/gc/v2/Shared/Kpi", "json"), "Risk (ML)": ("/gc/v2/Risk", "json"),
                      "RiskModel (ML)": ("/gc/v2/RiskModel", "json"),
                      "Agent card (A2A)": ("/.well-known/agent-card.json", "json")})

with tabs[7]:
    ui.governance_panel(EID)
    st.divider()
    ui.audit_panel(EID)
