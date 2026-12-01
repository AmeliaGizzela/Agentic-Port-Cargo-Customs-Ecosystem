"""Dashboard OceanLine Shipping (port 8501) - role tunggal: Fleet Operator.

Semua panggilan ke API OceanLine memakai kunci OceanLine sendiri (pemilik selalu boleh membaca datanya sendiri).
Kunci perusahaan lain hanya dipakai di tab Manifest untuk mendemonstrasikan kebijakan akses (governance).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402
import plotly.express as px  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
import requests  # noqa: E402
import streamlit as st  # noqa: E402

from dashboards import ui_common as ui  # noqa: E402
from common import timeutil as tu  # noqa: E402
from common.config import API_KEYS, api_url  # noqa: E402

EID = "oceanline"
ROLE = "Fleet Operator"
PORT = {"lat": -6.10, "lon": 106.88, "name": "Pelabuhan Nusa Raya"}
COLOR = {"Armada OceanLine": "#0B5394", "Pelayaran lain (simulasi)": "#F39C12", "Pelabuhan": "#C0392B",
         "Kapal nyata (AIS)": "#7F8C8D"}

# Satu role per dashboard (CATATAN_PROJEK 3.1). Baris ini bisa dihapus setelah common/config.py diubah (Tahap 1).
ui.META[EID]["roles"] = [ROLE]
ui.setup(EID)
user = ui.login(EID)
ui.header(EID, user)
if not user:
    st.info("Silakan masuk melalui panel kiri (login simulasi).")
    st.stop()
refresh = ui.auto_refresh_toggle("rf_ol")


# ----------------------------------------------------------------------------- util tampilan
def wib(utc_z: str | None) -> str:
    """'2026-11-20T01:00:00Z' -> '08:00 WIB' (atau 'D+1 06:30 WIB') supaya mudah dibaca."""
    if not utc_z:
        return "-"
    try:
        return f"{tu.clock(tu.from_utc_z(utc_z))} WIB"
    except Exception:
        return str(utc_z)


def delay_label(h: float | None) -> str:
    if h is None:
        return "-"
    if h <= 0:
        return "✅ Sesuai jadwal"
    return f"⚠️ Terlambat {h:g} jam" if h < 2 else f"🔴 Terlambat {h:g} jam"


def fleet_rows(vessels: list[dict]) -> list[dict]:
    rows = []
    for x in vessels:
        bw = x.get("berthWindow") or {}
        d = x.get("delayHours")
        rows.append({"Kapal": x["vesselId"], "Nama": x["name"], "Operator": x["operator"],
                     "Armada": "OceanLine" if x["ownFleet"] else "Pelayaran lain",
                     "ETA jadwal": wib(x["voyage"]["scheduledEtaUtc"]), "ETA terkini": wib(x["currentEtaUtc"]),
                     "Keterlambatan": delay_label(d), "Dermaga": bw.get("berthId") or "belum ada",
                     "Mulai sandar": wib(bw.get("startUtc")), "Status sandar": bw.get("status") or "-",
                     "Kontainer impor": x["cargo"]["importContainers"]})
    return rows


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


tabs = st.tabs(["📊 Ringkasan", "🗺️ Pelacakan Kapal", "🤖 Prediksi ETA (ML)", "🤝 Negosiasi Sandar", "📄 Manifest",
                "🧠 Agen & Pesan", "🗂️ Data Explorer", "🔒 Audit & Governance"])


# ----------------------------------------------------------------------------- 0. Ringkasan
@st.fragment(run_every=refresh)
def overview():
    k = ui.get(EID, "/api/v1/shared/kpi")
    v = ui.get(EID, "/api/v1/vessels")
    cfg = ui.get(EID, "/admin/config", quiet=True) or {}
    if not k or not v:
        st.warning("Server API OceanLine (port 8001) belum merespons. Jalankan `python run_all.py` lalu muat ulang.")
        return
    lk, ut = k["localKpi"], k["utility"]
    st.markdown(f"<span class='pill'>waktu simulasi: <b>{ui.clock(cfg.get('sim_time_h'))} WIB</b></span>"
                f"<span class='pill'>strategi: <b>{cfg.get('strategy', '-')}</b></span>"
                f"<span class='pill'>negosiasi disepakati: <b>{lk['negotiationsAgreed']}/{lk['negotiations']}</b></span>",
                unsafe_allow_html=True)
    c = st.columns(6)
    c[0].metric("Kapal armada sendiri", lk["vesselsTracked"], help="Kapal milik OceanLine yang dipantau agen ETA")
    c[1].metric("Kapal terlambat", lk["vesselsDelayed"], help="Kapal dengan prediksi delay ≥ 0,5 jam (ambang kebijakan)")
    c[2].metric("Total jam tunggu", f"{lk['totalWaitingHours']} j", help="Jam menunggu dermaga dari jendela sandar aktif")
    c[3].metric("Telat berangkat", f"{lk['lateDepartureHours']} j", help="Selesai bongkar melewati jadwal berangkat")
    c[4].metric("Biaya tunggu", f"Rp{lk['waitingCostJt']} jt")
    c[5].metric("Utilitas U_OL", f"{ut['U']} jt", help="U = -(biaya tunggu + penalti telat berangkat); 0 = ideal")
    st.markdown("##### Armada & jendela sandar")
    st.dataframe(pd.DataFrame(fleet_rows(v["vessels"])), hide_index=True, width="stretch")
    own = [x for x in v["vessels"] if x["ownFleet"]]
    if own:
        df = pd.DataFrame([{"Kapal": x["vesselId"], "Delay (jam)": x.get("delayHours") or 0.0} for x in own])
        fig = px.bar(df, x="Kapal", y="Delay (jam)", height=220, title="Keterlambatan ETA per kapal (jam)",
                     color_discrete_sequence=[COLOR["Armada OceanLine"]])
        fig.update_layout(margin=dict(l=10, r=10, t=40, b=10), yaxis_rangemode="tozero")
        st.plotly_chart(fig, width="stretch")
    st.caption("Waktu ditampilkan dalam WIB agar mudah dibaca; format native API OceanLine adalah camelCase + UTC "
               "(lihat tab Data Explorer). Belum ada jendela sandar? Jalankan skenario dari Control Center.")


with tabs[0]:
    overview()

# ----------------------------------------------------------------------------- 1. Pelacakan kapal
with tabs[1]:
    v = ui.get(EID, "/api/v1/vessels")
    if v:
        c1, c2, c3 = st.columns([1.2, 1, 2.5])
        map_view = c1.radio("Tampilan peta", ["Peta jalan", "Satelit"], horizontal=True, key="ol_map_view")
        show_ais = c2.toggle("Kapal nyata (AIS)", value=True, key="ol_ais",
                             help="Posisi AIS real-time dari AISStream.io di Laut Jawa (konteks lingkungan, bukan armada simulasi).")
        ais = ui.get(EID, "/api/v1/ais/live", quiet=True) if show_ais else None
        if show_ais and ais is None:
            c3.warning("Endpoint AIS tidak merespons; peta tetap menampilkan armada simulasi.")
        elif ais:
            if ais["status"] == "connected":
                c3.success(f"AIS nyata aktif: {ais['count']} kapal, {ais['messages']} pesan sejak "
                           f"{ais.get('connectedSinceUtc') or '-'} (sumber: {ais['source']})")
            elif ais["status"] == "disabled":
                c3.info("Umpan AIS nonaktif (tidak ada `AISSTREAM_API_KEY`). Peta tetap menampilkan armada simulasi. "
                        "Kunci gratis: https://aisstream.io, isi di file `.env`, lalu restart server.")
            elif ais["status"] == "connecting":
                c3.info("Menghubungkan ke AISStream.io... (handshake bisa 20-30 detik)")
            else:
                c3.warning(f"Umpan AIS: {ais['status']} - {ais.get('lastError') or ''}")

        sim = pd.DataFrame([{"Kapal": x["vesselId"], "Nama": x["name"], "lat": x["livePosition"]["lat"],
                             "lon": x["livePosition"]["lon"], "ETA": wib(x["currentEtaUtc"]),
                             "Kecepatan (kn)": x["voyage"]["plannedSpeedKn"],
                             "Jenis": "Armada OceanLine" if x["ownFleet"] else "Pelayaran lain (simulasi)"}
                            for x in v["vessels"]])
        port = pd.DataFrame([{"Kapal": "PORT", "Nama": PORT["name"], "lat": PORT["lat"], "lon": PORT["lon"],
                              "ETA": "", "Kecepatan (kn)": None, "Jenis": "Pelabuhan"}])
        frames = [sim, port]
        ais_vessels = (ais or {}).get("vessels") or []
        if ais_vessels:
            frames.append(pd.DataFrame([{"Kapal": a["shipName"], "Nama": f"MMSI {a['mmsi']}", "lat": a["lat"],
                                         "lon": a["lon"], "ETA": a["timeUtc"][:19], "Kecepatan (kn)": a["speedKn"],
                                         "Jenis": "Kapal nyata (AIS)"} for a in ais_vessels]))
        allpts = pd.concat(frames, ignore_index=True)

        try:
            fig = px.scatter_map(allpts, lat="lat", lon="lon", color="Jenis", hover_name="Nama", text="Kapal",
                                 hover_data={"Kapal": True, "ETA": True, "Kecepatan (kn)": True, "lat": False,
                                             "lon": False, "Jenis": False},
                                 zoom=5.2, center={"lat": -4.6, "lon": 107.2}, map_style="open-street-map",
                                 color_discrete_map=COLOR)
            if map_view == "Satelit":
                fig.update_layout(map_style="white-bg", map_layers=[{
                    "below": "traces", "sourcetype": "raster",
                    "source": ["https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"],
                    "sourceattribution": "Esri, Maxar, Earthstar Geographics, and the GIS User Community"}])
            fig.update_traces(marker=dict(size=13), mode="markers+text", textposition="top center",
                              textfont=dict(size=11, color="#ffffff" if map_view == "Satelit" else "#1d2330"))
            fig.update_traces(selector=dict(name="Kapal nyata (AIS)"), marker=dict(size=6, opacity=0.6),
                              mode="markers")
            # garis sisa rute armada sendiri menuju pelabuhan
            for x in v["vessels"]:
                if x["ownFleet"]:
                    fig.add_trace(go.Scattermap(lat=[x["livePosition"]["lat"], PORT["lat"]],
                                                lon=[x["livePosition"]["lon"], PORT["lon"]], mode="lines",
                                                line=dict(width=1, color=COLOR["Armada OceanLine"]), opacity=0.5,
                                                hoverinfo="skip", showlegend=False))
        except AttributeError:  # plotly < 5.24 belum punya scatter_map: pakai peta sederhana
            st.caption("Peta jalan/satelit butuh plotly ≥ 5.24 (`pip install -U plotly`); menampilkan peta sederhana.")
            fig = px.scatter_geo(allpts, lat="lat", lon="lon", color="Jenis", text="Kapal", hover_name="Nama",
                                 hover_data=["ETA", "Kecepatan (kn)"], projection="mercator", color_discrete_map=COLOR)
            fig.update_geos(fitbounds="locations", showcountries=True, showland=True, landcolor="#e9ecef",
                            showocean=True, oceancolor="#d6eaf8")
            fig.update_traces(marker=dict(size=12), textposition="top center")
        fig.update_layout(height=520, margin=dict(l=0, r=0, t=10, b=0), uirevision="oceanline-map",
                          legend=dict(orientation="h", x=0, y=1.01, yanchor="bottom", title_text=""))
        st.plotly_chart(fig, width="stretch")
        st.caption(f"Posisi armada simulasi diproyeksikan dari ETA & kecepatan rencana pada waktu simulasi "
                   f"{wib(v['simTimeUtc'])}. Garis biru = sisa rute armada OceanLine ke pelabuhan. "
                   f"Titik abu-abu = kapal nyata (AIS), hanya konteks lingkungan.")
        st.markdown("##### Posisi & ETA armada simulasi")
        st.dataframe(sim.drop(columns=["lat", "lon"]).assign(Lintang=sim["lat"], Bujur=sim["lon"]),
                     hide_index=True, width="stretch")
        if ais_vessels:
            with st.expander(f"Daftar kapal AIS nyata ({len(ais_vessels)})"):
                st.dataframe(pd.DataFrame(ais_vessels)[["mmsi", "shipName", "lat", "lon", "speedKn", "courseDeg",
                                                        "navStatus", "timeUtc"]], width="stretch", hide_index=True)

# ----------------------------------------------------------------------------- 2. Prediksi ETA (ML)
with tabs[2]:
    m = ui.get(EID, "/api/v1/model")
    if m:
        c = st.columns(4)
        c[0].metric("MAE model", f"{m['mae_h']} jam", help="Rata-rata selisih absolut prediksi delay vs aktual (data uji)")
        c[1].metric("R²", m["r2"], help="1,0 = sempurna")
        c[2].metric("MAE baseline jadwal", f"{m['baseline_schedule_mae_h']} jam",
                    help="Kalau hanya percaya jadwal (delay = 0)")
        c[3].metric("MAE regresi linear", f"{m['linear_regression_mae_h']} jam", help="Pembanding model sederhana")
        st.caption(f"{m['model']} · data latih {m['n_train']} voyage historis sintetis, uji {m['n_test']}")
        with st.expander("Fitur yang paling memengaruhi prediksi (feature importance)"):
            fi = pd.DataFrame(m["feature_importance"].items(), columns=["Fitur", "Importance"]).sort_values("Importance")
            st.plotly_chart(px.bar(fi, x="Importance", y="Fitur", orientation="h", height=280,
                                   color_discrete_sequence=[COLOR["Armada OceanLine"]]), width="stretch")

    st.markdown("#### Prediksi aktif per kapal")
    preds = ui.get(EID, "/api/v1/etaPredictions", quiet=True)
    if preds and preds["predictions"]:
        pdf = pd.DataFrame([{"Kapal": p["vesselId"], "Delay prediksi (j)": p["rawDelayHours"],
                             "Delay diterapkan (j)": p["appliedDelayHours"], "P10 (j)": p["p10"], "P90 (j)": p["p90"],
                             "ETA jadwal": wib(p["scheduledEtaUtc"]), "ETA prediksi": wib(p["predictedEtaUtc"]),
                             "Alasan": p["reason"]} for p in preds["predictions"]])
        c1, c2 = st.columns([1.3, 1])
        c1.dataframe(pdf, hide_index=True, width="stretch")
        fig = go.Figure(go.Bar(x=pdf["Kapal"], y=pdf["Delay prediksi (j)"], name="Delay prediksi",
                               marker_color=COLOR["Armada OceanLine"],
                               error_y=dict(type="data", symmetric=False,
                                            array=(pdf["P90 (j)"] - pdf["Delay prediksi (j)"]).clip(lower=0),
                                            arrayminus=(pdf["Delay prediksi (j)"] - pdf["P10 (j)"]).clip(lower=0))))
        fig.update_layout(height=300, margin=dict(l=10, r=10, t=30, b=10), title="Delay prediksi & interval P10-P90",
                          yaxis_title="jam", yaxis_rangemode="tozero")
        c2.plotly_chart(fig, width="stretch")
        st.caption("Delay < 0,5 jam dianggap sesuai jadwal (ambang kebijakan `eta_change_threshold_h`), "
                   "delay lain dibulatkan ke slot 30 menit.")
    else:
        st.info("Belum ada prediksi. Jalankan skenario (mis. S1 cuaca buruk) dari Control Center.")

    st.markdown("#### What-if: simulasikan kondisi pelayaran")
    st.caption("Geser parameter lalu klik **Hitung prediksi** untuk melihat perkiraan keterlambatan dari model.")
    with st.form("ol_whatif"):
        c1, c2, c3 = st.columns(3)
        body = {"distanceNm": c1.slider("Jarak tersisa (nm)", 20, 600, 126),
                "plannedSpeedKn": c1.slider("Kecepatan rencana (kn)", 10.0, 22.0, 18.0),
                "windKn": c2.slider("Angin (kn)", 0, 60, 35), "waveM": c2.slider("Gelombang (m)", 0.2, 7.0, 3.6),
                "currentKn": c3.slider("Arus (kn, + membantu)", -2.0, 2.0, -0.8),
                "congestionIdx": c3.slider("Indeks kongesti", 0.0, 1.0, 0.3),
                "vesselTeu": c3.select_slider("Kapasitas kapal (TEU)", [2500, 4500, 6500, 8500, 12000], 6500)}
        submitted = st.form_submit_button("Hitung prediksi", type="primary")
    if submitted or "ol_whatif_last" not in st.session_state:
        r = ui.post(EID, "/api/v1/eta/predict", body)
        if r:
            st.session_state["ol_whatif_last"] = r
    r = st.session_state.get("ol_whatif_last")
    if r:
        p = r["prediction"]
        c1, c2, c3 = st.columns(3)
        c1.metric("Prediksi keterlambatan", f"{p['delayHours']:.2f} jam")
        c2.metric("Skenario optimis (P10)", f"{p['p10']:.2f} jam")
        c3.metric("Skenario pesimis (P90)", f"{p['p90']:.2f} jam")
        fig = go.Figure()
        fig.add_trace(go.Bar(x=[max(p["p90"] - p["p10"], 0.01)], base=[p["p10"]], y=["Interval P10-P90"],
                             orientation="h", marker_color="#AED6F1", name="P10-P90", hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=[p["delayHours"]], y=["Interval P10-P90"], mode="markers+text",
                                 marker=dict(size=16, color=COLOR["Armada OceanLine"]), text=[f"{p['delayHours']:.2f} j"],
                                 textposition="top center", name="Prediksi"))
        fig.update_layout(height=170, margin=dict(l=10, r=10, t=10, b=10), xaxis_title="keterlambatan (jam)",
                          showlegend=False, xaxis_rangemode="tozero")
        st.plotly_chart(fig, width="stretch")
        st.caption(f"Input: {ui.j(r['input'])}".replace("\n", " "))

# ----------------------------------------------------------------------------- 3. Negosiasi sandar
with tabs[3]:
    n = ui.get(EID, "/api/v1/negotiations")
    st.caption("Alur: SmartPort mengirim PROPOSE opsi jadwal → OceanLine menilai tiap opsi dengan utilitas lokal U_OL "
               "→ balas ACCEPT atau COUNTER_PROPOSE (maks. 3 ronde) → SmartPort CONFIRM. Buntu → mediasi Control Center.")
    if n and n["negotiations"]:
        summary = pd.DataFrame([{"Negosiasi": g["negId"], "Pemicu": g.get("trigger") or "-", "Ronde": len(g["rounds"]),
                                 "Status": g["status"], "Opsi disepakati": g.get("agreedOption") or "-"}
                                for g in n["negotiations"]])
        st.dataframe(summary, hide_index=True, width="stretch")
        for neg in n["negotiations"][::-1]:
            with st.expander(f"{neg['negId']} · status **{neg['status']}** · opsi disepakati "
                             f"{neg.get('agreedOption') or '-'}", expanded=True):
                if not neg["rounds"]:
                    st.info("Belum ada ronde tawar-menawar.")
                    continue
                rows = []
                for r in neg["rounds"]:
                    row = {"Ronde": r["round"], "Tawaran terminal": r["offer"], "Aspirasi OceanLine (jt)": r["aspiration"],
                           "U_OL tawaran (jt)": r["utilities"].get(r["offer"])}
                    row.update({f"U_OL opsi {k} (jt)": u for k, u in r["utilities"].items()})
                    rows.append(row)
                rdf = pd.DataFrame(rows)
                c1, c2 = st.columns([1.4, 1])
                c1.dataframe(rdf, hide_index=True, width="stretch")
                last = neg["rounds"][-1]
                opts = list(last["utilities"])
                agreed = neg.get("agreedOption")
                colors = ["#27AE60" if o == agreed else (COLOR["Armada OceanLine"] if o == last["offer"] else "#AAB7B8")
                          for o in opts]
                labels = [("✅ disepakati" if o == agreed else "tawaran terminal" if o == last["offer"] else "") for o in opts]
                fig = go.Figure(go.Bar(x=[f"Opsi {o}" for o in opts], y=[last["utilities"][o] for o in opts],
                                       marker_color=colors, text=labels, textposition="outside", name="U_OL"))
                fig.add_hline(y=last["aspiration"], line_dash="dot", line_color="#C0392B",
                              annotation_text=f"aspirasi ronde {last['round']}: {last['aspiration']} jt",
                              annotation_position="top left")
                fig.update_layout(height=280, margin=dict(l=10, r=10, t=40, b=10), yaxis_title="U_OL (jt Rp)",
                                  title=f"Nilai tiap opsi bagi OceanLine (ronde {last['round']}/{len(neg['rounds'])})",
                                  showlegend=False)
                c2.plotly_chart(fig, width="stretch")
                c2.caption("Hijau = opsi disepakati · biru = tawaran terminal · garis merah = aspirasi "
                           "(tawaran diterima bila nilainya ≥ aspirasi; makin banyak ronde, aspirasi makin longgar).")
        st.caption("Fungsi utilitas internal tidak dibagikan ke terminal; hanya ACCEPT / COUNTER_PROPOSE yang dikirim.")
    else:
        st.info("Belum ada negosiasi. Jalankan skenario S1 (cuaca buruk) atau S8 (negosiasi alot) dari Control Center.")
    bw = ui.get(EID, "/api/v1/berthWindows", quiet=True)
    st.markdown("#### Jendela sandar yang diterima dari SmartPort")
    if bw and bw["berthWindows"]:
        st.dataframe(pd.DataFrame([{"Kapal": w["vesselId"], "Dermaga": w["berthId"], "Mulai": wib(w["startUtc"]),
                                    "Selesai": wib(w["endUtc"]), "Status": w.get("status") or "-",
                                    "Versi rencana": w.get("planVersion"),
                                    "Diterima pada": ui.clock(w.get("receivedAtSimH"))} for w in bw["berthWindows"]]),
                     hide_index=True, width="stretch")
    else:
        st.info("Belum ada jendela sandar. Jalankan skenario dari Control Center.")

# ----------------------------------------------------------------------------- 4. Manifest
with tabs[4]:
    mf = ui.get(EID, "/api/v1/manifests")
    if mf:
        vessels = sorted({x["vesselId"] for x in mf["manifests"]})
        pick = st.selectbox("Filter kapal", ["Semua"] + vessels, key="ol_mf_vessel")
        items = [x for x in mf["manifests"] if pick == "Semua" or x["vesselId"] == pick]
        st.dataframe(pd.DataFrame([{"Kapal": x["vesselId"], "No. B/L": x["blNo"], "Konsinyi": x["consignee"],
                                    "Ref. pengiriman": x["shipmentRef"], "HS code": x["hsCode"],
                                    "Deskripsi kargo": x["cargoDescription"], "Kontainer": x["containers"],
                                    "Berat kotor (kg)": x["grossWeightKg"], "Pelabuhan muat": x["portOfLoading"]}
                                   for x in items]), hide_index=True, width="stretch")
        st.caption("Manifest kargo (BC 1.1) adalah data sensitif: hanya OceanLine sendiri dan Customs Authority "
                   "yang boleh membaca (lihat `governance.json`).")
    st.markdown("#### Uji kebijakan akses manifest")
    st.caption("Klik untuk memanggil API OceanLine memakai kunci perusahaan lain. Yang diharapkan: Customs ✅ boleh, "
               "GlobalCargo ❌ ditolak (403). Penolakan tercatat di tab Audit sebagai ACCESS_DENIED / TOOL_DENIED.")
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
        rdf = pd.DataFrame(results)
        ok = all((r["Diharapkan"] == "boleh") == r["Hasil"].startswith("✅") for r in results)
        (st.success if ok else st.error)("Kebijakan akses berjalan sesuai governance." if ok
                                         else "Ada hasil yang tidak sesuai governance, periksa governance.json.")
        st.dataframe(rdf, hide_index=True, width="stretch")

# ----------------------------------------------------------------------------- 5-7. Agen, explorer, audit
with tabs[5]:
    ui.agents_panel(EID)
    st.markdown("#### Pesan A2A yang melibatkan OceanLine")
    ui.messages_panel(EID)

with tabs[6]:
    ui.explorer(EID, {"Kapal (vessels)": ("/api/v1/vessels", "json"),
                      "Shared fleet ETA (dibagikan ke mitra)": ("/api/v1/shared/fleetEta", "json"),
                      "Prediksi ETA": ("/api/v1/etaPredictions", "json"),
                      "Negosiasi": ("/api/v1/negotiations", "json"),
                      "Jendela sandar": ("/api/v1/berthWindows", "json"),
                      "Manifest": ("/api/v1/manifests", "json"),
                      "Kapal nyata (AIS)": ("/api/v1/ais/live", "json"),
                      "KPI lokal": ("/api/v1/shared/kpi", "json"),
                      "Agent card (A2A)": ("/.well-known/agent-card.json", "json")})

with tabs[7]:
    ui.governance_panel(EID)
    st.divider()
    ui.audit_panel(EID)
