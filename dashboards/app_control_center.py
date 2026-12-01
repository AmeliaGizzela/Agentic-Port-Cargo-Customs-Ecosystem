"""Global Agentic Control Center dashboard (port 8500)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402
import plotly.express as px  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
import requests  # noqa: E402
import streamlit as st  # noqa: E402

from dashboards import ui_common as ui  # noqa: E402
from common import schema_mapping as sm  # noqa: E402
from common.config import ENTERPRISES, RESULTS_DIR, api_url, dash_url  # noqa: E402
from control_center.scenarios import SCENARIOS  # noqa: E402

EID = "control_center"
CC = api_url(EID)
ui.setup(EID)
ui.sidebar(EID)
ui.header(EID)
refresh = ui.auto_refresh_toggle("rf_cc", default=False)
LABEL = ui.STRATEGY_LABEL
LANES = ["environment"] + list(ENTERPRISES) + ["control_center"]
COLORS = {e: m["color"] for e, m in ENTERPRISES.items()} | {"environment": "#7F8C8D", "control_center": "#5B2C6F"}


def cc_get(path):
    try:
        return requests.get(f"{CC}{path}", headers=ui.headers(EID), timeout=30).json()
    except Exception as exc:
        st.error(f"Control Center API tidak tersedia: {exc}")
        return None


def cc_post(path, body=None):
    try:
        r = requests.post(f"{CC}{path}", json=body or {}, headers=ui.headers(EID), timeout=120)
        if r.status_code >= 400:
            try:
                st.error(r.json().get("detail", r.text)[:500])
            except Exception:
                st.error(r.text[:500])
            return None
        return r.json()
    except Exception as exc:
        st.error(str(exc))
        return None


tabs = st.tabs(["⚖️ Local vs Global", "🎬 Jalankan Skenario", "🌐 Ekosistem", "💬 Komunikasi Agen", "🤝 Negosiasi",
                "🧠 Decision Trace", "📈 Evaluasi Semua Skenario", "🛠️ Teknis"])


# ---------------------------------------------------------- local vs global
STRATS = ["static", "local", "collaborative"]
STRATEGY_DESC = {
    "static": "Rencana awal dibekukan; gangguan ditangani urut kedatangan (FCFS). Hanya sebagai pembanding.",
    "local": "Setiap perusahaan memakai AI-nya sendiri untuk memaksimalkan utilitasnya (U_i). Tidak ada negosiasi "
             "dan tidak berbagi prioritas.",
    "collaborative": "Agen berbagi informasi lewat pesan A2A, bernegosiasi, dan dimediasi Control Center untuk "
                     "meminimalkan objektif ekosistem J.",
}
# fokus AI lokal tiap perusahaan + satu indikator kunci (dibaca dari local_kpi snapshot KPI)
COMPANIES = {
    "oceanline": ("Minimalkan biaya tunggu & telat berangkat armada sendiri", "Telat berangkat (jam)",
                  lambda k: (k.get("oceanline") or {}).get("lateDepartureHours"), "{:.1f}"),
    "smartport": ("Maksimalkan utilitas terminal (crane, kontrak, stabilitas jadwal)", "Rata-rata kapal menunggu (jam)",
                  lambda k: (k.get("smartport") or {}).get("avg_wait_h"), "{:.2f}"),
    "globalcargo": ("Minimalkan biaya truk & lembur, layani urut kedatangan", "Kontainer tepat waktu",
                    lambda k: (k.get("globalcargo") or {}).get("OnTimeRate"), "{:.0%}"),
    "importexport": ("Minimalkan denda keterlambatan produksi", "Denda produksi (juta Rp)",
                     lambda k: (k.get("importexport") or {}).get("denda_produksi_juta"), "{:.1f}"),
    "customs": ("Kepatuhan regulasi (tidak ikut dinegosiasikan)", "Rilis tanpa persetujuan petugas",
                lambda k: (k.get("customs") or {}).get("released_without_human_approval"), "{:.0f}"),
}
# (key KPI, label, format, lebih kecil lebih baik? None = netral)
KPI_ROWS = [
    ("J_global_objective", "Objektif global J (biaya, waktu, risiko, layanan)", "{:.3f}", True),
    ("C_total_cost_jt", "Total biaya ekosistem (juta Rp)", "{:.1f}", True),
    ("avg_vessel_wait_h", "Rata-rata kapal menunggu dermaga (jam)", "{:.2f}", True),
    ("late_departures", "Kapal telat berangkat", "{:.0f}", True),
    ("avg_container_dwell_h", "Rata-rata kontainer tertahan di pelabuhan (jam)", "{:.2f}", True),
    ("Q_on_time_rate", "Kontainer tiba tepat waktu di gudang", "{:.0%}", False),
    ("importer_penalty_jt", "Denda produksi importir (juta Rp)", "{:.1f}", True),
    ("negotiations", "Negosiasi antar-agen", "{:.0f}", None),
    ("compliance_violations", "Pelanggaran kepabeanan", "{:.0f}", True),
]


fmt, verdict = ui.fmt, ui.verdict


def plan_frame(plan) -> pd.DataFrame:
    df = pd.DataFrame(plan or [])
    if df.empty:
        return df
    if "status" not in df:
        df["status"] = "SCHEDULED"
    df["status"] = df["status"].fillna("SCHEDULED")
    return df.rename(columns={"vessel_id": "Kapal", "berth_id": "Dermaga", "status": "Status"})


@st.fragment(run_every=2)
def compare_progress():
    c = (cc_get("/scenario/compare") or {}).get("compare") or {}
    if c.get("status") != "RUNNING":
        st.rerun()  # selesai -> render ulang seluruh halaman untuk menampilkan hasil
    done = len(c.get("results", {}))
    run = (cc_get("/scenario/status") or {}).get("run") or {}
    st.progress(min(done / 3, 1.0), text=f"Menjalankan {LABEL.get(c.get('current'), '-')} ({min(done + 1, 3)}/3) · "
                                         f"langkah: {run.get('step', '-')}")


def render_compare(c: dict) -> None:
    res = c.get("results", {})
    if c.get("status") == "FAILED":
        st.error(f"Perbandingan gagal: {c.get('error')}")
    if not all(res.get(s, {}).get("status") == "DONE" for s in STRATS):
        return
    A = {s: res[s]["after"] for s in STRATS}
    U = {s: res[s].get("utilities") or {} for s in STRATS}
    K = {s: res[s].get("local_kpi") or {} for s in STRATS}
    jl, jg, js = (A[s]["J_global_objective"] for s in ("local", "collaborative", "static"))
    st.markdown(f"#### Hasil: {SCENARIOS.get(c['scenario'], {}).get('title', c['scenario'])}")
    st.caption(f"{c['compare_id']} · selesai {c.get('finished_at', '-')} · run terakhir perbandingan adalah "
               f"{LABEL['collaborative']}, jadi dashboard tiap perusahaan menampilkan hasil Global sampai skenario "
               f"lain dijalankan")

    # 1) kesimpulan otomatis
    deltas = {e: (U["collaborative"].get(e) or 0) - (U["local"].get(e) or 0) for e in ENTERPRISES if e != "customs"}
    give = [f"{ENTERPRISES[e]['short']} ({d:+.1f} jt)" for e, d in deltas.items() if d < -0.05]
    gain = [f"{ENTERPRISES[e]['short']} ({d:+.1f} jt)" for e, d in deltas.items() if d > 0.05]
    pct = (jl - jg) / jl * 100 if jl else 0.0
    word = "lebih baik" if pct > 0.05 else ("lebih buruk" if pct < -0.05 else "sama")
    text = (f"**{LABEL['collaborative']}** menghasilkan objektif ekosistem J = **{jg:.3f}**, {abs(pct):.0f}% {word} "
            f"dibanding **{LABEL['local']}** (J = {jl:.3f}). Baseline tanpa adaptasi: J = {js:.3f}.")
    if give:
        text += (f" Untuk itu {', '.join(give)} melepas sebagian utilitas lokalnya"
                 + (f", sementara {', '.join(gain)} diuntungkan." if gain else ".")
                 + " Artinya: *optimal bagi masing-masing perusahaan belum tentu optimal bagi ekosistem.*")
    elif gain:
        text += f" Tidak ada perusahaan yang dirugikan; {', '.join(gain)} diuntungkan."
    (st.success if pct > 0.05 else st.info)(text)

    m = st.columns(3)
    for col, s in zip(m, STRATS):
        j = A[s]["J_global_objective"]
        col.metric(f"J · {LABEL[s]}", f"{j:.3f}", delta=None if s == "local" else f"{j - jl:+.3f} vs Local",
                   delta_color="inverse", help="Objektif global J: makin kecil makin baik")

    # 2) KPI ekosistem berdampingan
    st.markdown("##### Kinerja ekosistem")
    st.dataframe(pd.DataFrame([{"Indikator": label, **{LABEL[s]: fmt(A[s].get(key), f) for s in STRATS},
                                "Global vs Local": verdict(A["local"].get(key), A["collaborative"].get(key), lower)}
                               for key, label, f, lower in KPI_ROWS]), hide_index=True, width="stretch",
                 height=(len(KPI_ROWS) + 1) * 35 + 3)

    # 3) sudut pandang tiap perusahaan
    st.markdown("##### Kecerdasan tiap perusahaan vs kecerdasan ekosistem")
    st.caption("U_i = Revenue − Cost − RiskPenalty: utilitas yang dikejar AI masing-masing perusahaan. Negatif = "
               "perusahaan mengalah saat beralih dari Local ke Global; positif = diuntungkan.")
    dd = pd.DataFrame([{"Perusahaan": ENTERPRISES[e]["short"], "ΔU (juta Rp)": round(d, 2),
                        "Arah": "diuntungkan" if d >= 0 else "mengalah"} for e, d in deltas.items()])
    fig = px.bar(dd, x="ΔU (juta Rp)", y="Perusahaan", orientation="h", color="Arah", text="ΔU (juta Rp)",
                 height=260, title="Perubahan utilitas lokal (Global − Local)",
                 category_orders={"Arah": ["diuntungkan", "mengalah"]},
                 color_discrete_map={"diuntungkan": ui.STRATEGY_COLOR["collaborative"],
                                     "mengalah": ui.STRATEGY_COLOR["local"]})
    fig.add_vline(x=0, line_color="#888")
    fig.update_traces(textposition="auto", cliponaxis=False)
    fig.update_layout(margin=dict(l=10, r=40, t=60, b=10), legend_title_text="",
                      legend=dict(orientation="h", x=0, y=1.02, yanchor="bottom"), title_y=0.97)
    st.plotly_chart(fig, width="stretch")
    st.dataframe(pd.DataFrame([{
        "Perusahaan": f"{ENTERPRISES[e]['icon']} {ENTERPRISES[e]['short']}", "Fokus AI lokal": focus,
        "U_i Local (jt)": fmt(U["local"].get(e), "{:.1f}"), "U_i Global (jt)": fmt(U["collaborative"].get(e), "{:.1f}"),
        "Indikator kunci": kname, "Local → Global": f"{fmt(get(K['local']), f)} → {fmt(get(K['collaborative']), f)}"}
        for e, (focus, kname, get, f) in COMPANIES.items()]), hide_index=True, width="stretch")
    st.caption("Customs adalah regulator: aturan kepabeanan tidak ikut dioptimasi atau dinegosiasikan, sehingga "
               "utilitasnya tidak dipakai dalam trade-off.")

    # 4) jadwal sandar Local vs Global
    st.markdown("##### Jadwal sandar yang dihasilkan")
    plans = {s: plan_frame(res[s].get("berth_plan")) for s in ("local", "collaborative")}
    spans = [x for s in plans if not plans[s].empty for x in (plans[s]["start_h"].min(), plans[s]["end_h"].max())]
    x_range = [ui.h2dt([min(spans) - 0.5])[0], ui.h2dt([max(spans) + 0.5])[0]] if spans else None
    for s in ("local", "collaborative"):
        if plans[s].empty:
            st.info("Tidak ada data rencana sandar.")
            continue
        fig = ui.gantt(plans[s], "start_h", "end_h", "Dermaga", "Kapal", text="Kapal", title=LABEL[s], height=240,
                       y_order=ui.BERTH_ORDER, color_map=ui.VESSEL_COLORS, pattern="Status")
        fig.update_layout(showlegend=False)
        if x_range:
            fig.update_xaxes(range=x_range)
        st.plotly_chart(fig, width="stretch")
    diff = []
    if not plans["local"].empty and not plans["collaborative"].empty:
        a, b = plans["local"].set_index("Kapal"), plans["collaborative"].set_index("Kapal")
        for v in b.index.intersection(a.index):
            if a.at[v, "Dermaga"] != b.at[v, "Dermaga"] or abs(a.at[v, "start_h"] - b.at[v, "start_h"]) > 1e-6:
                diff.append(f"{v} {a.at[v, 'Dermaga']} {ui.clock(a.at[v, 'start_h'])} → "
                            f"{b.at[v, 'Dermaga']} {ui.clock(b.at[v, 'start_h'])}")
    st.caption("Arsir = dokumen kapal belum lengkap (Pending). "
               + (f"Perbedaan Local → Global: {'; '.join(diff)}." if diff else
                  "Jadwal sandar sama; perbedaan ada pada truk, dokumen, atau biaya."))


with tabs[0]:
    st.markdown("Sistem ini memperlihatkan perbedaan **kecerdasan masing-masing perusahaan** (local enterprise "
                "intelligence) dan **kecerdasan kolaboratif ekosistem** (global ecosystem intelligence) pada "
                "skenario yang sama.")
    for col, s in zip(st.columns(3), STRATS):
        with col.container(border=True):
            st.markdown(f"**{LABEL[s]}**")
            st.caption(STRATEGY_DESC[s])
    cmp = (cc_get("/scenario/compare") or {}).get("compare")
    running = bool(cmp and cmp.get("status") == "RUNNING")
    c1, c2 = st.columns([3, 1], vertical_alignment="bottom")
    sid_cmp = c1.selectbox("Skenario yang dibandingkan", list(SCENARIOS), index=list(SCENARIOS).index("S1_vessel_delay"),
                           format_func=lambda s: SCENARIOS[s]["title"], key="cmp_sid")
    if c2.button("▶️ Bandingkan 3 strategi", type="primary", disabled=running, width="stretch"):
        if cc_post("/scenario/compare", {"scenario_id": sid_cmp, "bus_delay_s": 0.0}):
            st.rerun()
    st.caption(f"{SCENARIOS[sid_cmp]['description']} Skenario dijalankan tiga kali berurutan (±1 menit). Mode "
               "evaluasi: proxy petugas Bea Cukai tersimulasi aktif agar ketiga strategi setara; keputusannya "
               "tercatat sebagai keputusan manusia tersimulasi, bukan AI.")
    if running:
        compare_progress()
    elif cmp:
        render_compare(cmp)
    else:
        st.info("Belum ada perbandingan. Pilih skenario lalu klik **Bandingkan 3 strategi**.")


# ---------------------------------------------------------------- ekosistem
@st.fragment(run_every=refresh)
def ecosystem():
    cfg = cc_get("/sim/config") or {}
    run = (cc_get("/scenario/status") or {}).get("run") or {}
    st.markdown(f"<span class='pill'>strategi <b>{cfg.get('strategy')}</b></span>"
                f"<span class='pill'>adaptive <b>{cfg.get('adaptive')}</b></span>"
                f"<span class='pill'>auto_officer <b>{cfg.get('auto_officer')}</b></span>"
                f"<span class='pill'>waktu simulasi <b>{ui.clock(cfg.get('sim_time_h'))}</b></span>"
                f"<span class='pill'>skenario <b>{run.get('scenario', '-')}</b> ({run.get('status', '-')})</span>",
                unsafe_allow_html=True)
    k = cc_get("/kpi")
    if not k:
        return
    e = k["ecosystem"]
    c = st.columns(5)
    c[0].metric("Objektif global J ↓", e["J_global_objective"])
    c[1].metric("C · biaya ekosistem", f"{e['C_total_cost_jt']:.0f} jt", help="juta Rupiah")
    c[2].metric("T · tunggu kapal + dwelling", f"{e['T_time_h']} j")
    c[3].metric("R · risiko", e["R_risk"])
    c[4].metric("Q · tepat waktu", f"{e['Q_on_time_rate']:.0%}")
    c = st.columns(6)
    c[0].metric("Rata tunggu kapal", f"{e['avg_vessel_wait_h']} j")
    c[1].metric("Dwelling kontainer", f"{e['avg_container_dwell_h']} j")
    c[2].metric("Negosiasi (ronde)", f"{e['negotiations']} ({e['negotiation_rounds']})")
    c[3].metric("Menunggu petugas BC", e["awaiting_officer"])
    c[4].metric("Kontrak express", int(e["express_contracts"] or 0))
    c[5].metric("Pelanggaran kepatuhan", e["compliance_violations"])
    if e.get("awaiting_officer"):
        st.warning(f"✋ {e['awaiting_officer']} deklarasi menunggu keputusan petugas Bea Cukai → buka "
                   f"[dashboard Customs]({dash_url('customs')}) (AI tidak dapat menyetujui).")
    reg = cc_get("/registry")
    if reg:
        cols = st.columns(len(ENTERPRISES))
        for col, item in zip(cols, [r for r in reg["registry"] if r["enterprise"] in ENTERPRISES]):
            with col.container(border=True):
                up = item["health"] == "UP"
                st.markdown(f"**{item['icon']} {item['name']}**  \n{'🟢 UP' if up else '🔴 ' + item['health']}")
                if up:
                    for a in item["status"]["agents"]:
                        st.caption(f"`{a['address'].split('.')[1]}` · {a['state']} · {a['handled']} pesan")
                st.markdown(f"[API]({item['api']}) · [Dashboard]({item['dashboard']})")
    u = k["local_utilities"]
    st.plotly_chart(px.bar(pd.DataFrame([{"Perusahaan": a, "U_i (juta Rp)": b} for a, b in u.items()
                                         if b is not None and a != "customs"]),
                           x="Perusahaan", y="U_i (juta Rp)", color="Perusahaan", height=260,
                           color_discrete_map=COLORS, title="Utilitas lokal U_i = Revenue − Cost − RiskPenalty"),
                    width="stretch")
    st.caption("Customs (regulator) tidak ditampilkan: aturan kepabeanan tidak dioptimasi untuk keuntungan.")
    if k["berth_plan"]:
        df = plan_frame(k["berth_plan"])
        st.plotly_chart(ui.gantt(df, "start_h", "end_h", "Dermaga", "Kapal", text="Kapal",
                                 title="Rencana sandar aktif (arsir = dokumen pending)", height=280,
                                 now_h=cfg.get("sim_time_h"), y_order=ui.BERTH_ORDER, color_map=ui.VESSEL_COLORS,
                                 pattern="Status"), width="stretch")
        st.markdown("**Output agen** (format contoh output studi kasus)")
        st.dataframe(pd.DataFrame(ui.case_output_rows(k["berth_plan"])), hide_index=True, width="stretch")


with tabs[2]:
    ecosystem()

# ------------------------------------------------------------------ skenario
with tabs[1]:
    st.caption("Jalankan satu skenario dengan satu strategi untuk mengikuti alur agen secara rinci: komunikasi, "
               "negosiasi, decision trace, dan keputusan petugas Bea Cukai (human-in-the-loop).")
    sc = cc_get("/scenarios")
    if sc:
        c1, c2 = st.columns([2, 1])
        with c1:
            sid = st.selectbox("Skenario", list(sc["scenarios"]), format_func=lambda s: sc["scenarios"][s]["title"])
            st.caption(sc["scenarios"][sid]["description"])
            for ev in sc["scenarios"][sid]["events"]:
                st.markdown(f"- ⏱️ {ui.clock(ev['at'])} · `{ev['type']}` → `{ev['target']}` — {ev['payload'].get('description', ev['payload'].get('note', ''))}")
        with c2:
            strategy = st.radio("Strategi", list(sc["strategies"]), index=2, format_func=LABEL.get)
            st.caption(sc["strategies"][strategy])
            auto = st.toggle("Proxy petugas Bea Cukai tersimulasi (mode evaluasi)", value=False,
                             help="Default mati: deklarasi menunggu keputusan petugas di dashboard Customs (AI tidak "
                                  "menyetujui). Aktifkan hanya untuk evaluasi otomatis; keputusan dicatat sebagai "
                                  "keputusan manusia tersimulasi.")
            delay = st.slider("Jeda antar pesan (detik, agar alur terlihat)", 0.0, 1.5, 0.4, 0.1)
        if st.button("▶️ Reset & jalankan skenario", type="primary"):
            r = cc_post("/scenario/run", {"scenario_id": sid, "strategy": strategy, "auto_officer": auto,
                                          "bus_delay_s": delay})
            if r:
                st.success(f"Skenario berjalan: {r['run_id']}. Buka tab 💬 Komunikasi Agen (aktifkan auto-refresh)."
                           + ("" if auto else f" Keputusan Bea Cukai menunggu petugas di [dashboard Customs]"
                                              f"({dash_url('customs')})."))

    @st.fragment(run_every=2)
    def run_status():
        s = cc_get("/scenario/status")
        if s and s.get("run"):
            r = s["run"]
            st.info(f"**{r['run_id']}** · {r['scenario']} · {LABEL.get(r['strategy'], r['strategy'])} · status **{r['status']}** · langkah: "
                    f"{r.get('step')} · antrean bus {s['pending']} · waktu simulasi {ui.clock(s['sim_time_h'])}")
            if r.get("status") == "DONE":
                b, a = r["baseline"], r["after"]
                keys = ["J_global_objective", "C_total_cost_jt", "avg_vessel_wait_h", "avg_container_dwell_h",
                        "Q_on_time_rate", "importer_penalty_jt", "late_departures", "negotiations", "berth_plan_versions",
                        "truck_plan_versions", "compliance_violations"]
                st.dataframe(pd.DataFrame([{"KPI": k_, "Setelah baseline (normal)": b.get(k_),
                                            "Setelah gangguan + adaptasi": a.get(k_)} for k_ in keys]),
                             hide_index=True, width="stretch")
            if r.get("error"):
                st.error(r["error"])

    run_status()
    st.divider()
    st.markdown("#### Injeksi perubahan lingkungan manual (tanpa reset)")
    c = st.columns(4)
    if c[0].button("🔄 Reset ekosistem"):
        cc_post("/sim/reset")
        st.toast("Semua perusahaan di-reset")
    if c[1].button("🌅 Mulai hari (start_of_day)"):
        cc_post("/sim/config", {"strategy": "collaborative", "adaptive": True})
        cc_post("/sim/start-day")
    events = {ev["type"]: ev for s in SCENARIOS.values() for ev in s["events"]}
    pick = c[2].selectbox("Event", list(events), label_visibility="collapsed")
    if c[3].button("⚡ Injeksi event"):
        ev = events[pick]
        cc_post("/env/inject", {"event_type": ev["type"], "target": ev["target"], "payload": ev["payload"], "at": ev["at"]})
        st.toast(f"Event {pick} dikirim ke {ev['target']}")
    evs = cc_get("/env/events")
    if evs and evs["events"]:
        st.dataframe(pd.DataFrame([{"#": e["id"], "Waktu sim": ui.clock(e["sim_time_h"]), "Event": e["event_type"],
                                    "Agen penerima": e["target"], "Deskripsi": e["payload"].get("description", e["payload"].get("note", ""))}
                                   for e in evs["events"]]), hide_index=True, width="stretch")

# ------------------------------------------------------------- komunikasi
with tabs[3]:
    @st.fragment(run_every=refresh)
    def comm():
        d = cc_get("/a2a/messages?limit=400")
        if not d or not d["messages"]:
            st.info("Belum ada pesan. Jalankan skenario.")
            return
        msgs = d["messages"]
        st.caption(f"{len(msgs)} pesan · antrean {d['pending']}")
        df = pd.DataFrame([{"#": m["id"], "sim": m["sim_time_h"], "Tipe": m["message_type"],
                            "Dari": m["sender"].split(".")[0], "Ke": m["receiver"].split(".")[0],
                            "Pengirim": m["sender"], "Penerima": m["receiver"], "Task": m["task"],
                            "Status": m["status"], "Konversasi": m["conversation_id"]} for m in msgs])
        # diagram sekuens: tiap pesan = panah dari lane pengirim ke lane penerima
        fig = go.Figure()
        y = {lane: i for i, lane in enumerate(LANES)}
        tail = df.tail(80)
        for _, r in tail.iterrows():
            fig.add_annotation(x=r["#"], y=y.get(r["Ke"], 0), ax=r["#"], ay=y.get(r["Dari"], 0), xref="x", yref="y",
                               axref="x", ayref="y", showarrow=True, arrowhead=2, arrowsize=1, arrowwidth=1.5,
                               arrowcolor=COLORS.get(r["Dari"], "#888"))
        fig.add_trace(go.Scatter(x=tail["#"], y=[y.get(v, 0) for v in tail["Dari"]], mode="markers",
                                 marker=dict(size=6, color=[COLORS.get(v, "#888") for v in tail["Dari"]]),
                                 text=[f"{a} → {b}<br>{t} ({mt})" for a, b, t, mt in
                                       zip(tail["Pengirim"], tail["Penerima"], tail["Task"], tail["Tipe"])],
                                 hoverinfo="text", showlegend=False))
        fig.update_yaxes(tickvals=list(y.values()), ticktext=list(y.keys()))
        fig.update_layout(height=380, margin=dict(l=10, r=10, t=30, b=10), title="Diagram sekuens 80 pesan terakhir",
                          xaxis_title="nomor pesan")
        st.plotly_chart(fig, width="stretch")
        c1, c2 = st.columns([3, 2])
        with c1:
            types = st.multiselect("Filter tipe", sorted(df["Tipe"].unique()), key="ftype")
            show = df[df["Tipe"].isin(types)] if types else df
            st.dataframe(show.iloc[::-1].drop(columns=["Dari", "Ke"]), hide_index=True, width="stretch", height=360)
        with c2:
            mat = pd.crosstab(df["Dari"], df["Ke"]).reindex(index=LANES, columns=LANES, fill_value=0)
            mat = mat.loc[(mat.sum(axis=1) > 0), (mat.sum(axis=0) > 0)]
            fig2 = px.imshow(mat, text_auto=True, color_continuous_scale="Purples", aspect="auto",
                             labels=dict(x="Penerima", y="Pengirim", color="Pesan"),
                             title="Matriks aliran pesan antar-perusahaan")
            fig2.update_layout(height=360, margin=dict(l=5, r=5, t=40, b=5))
            st.plotly_chart(fig2, width="stretch")
        pick = st.selectbox("Payload pesan", df["#"].iloc[::-1])
        st.json(next(m for m in msgs if m["id"] == pick), expanded=False)

    comm()

# --------------------------------------------------------------- negosiasi
with tabs[4]:
    conv = cc_get("/a2a/conversations")
    if conv and conv["conversations"]:
        st.markdown("**Percakapan A2A (multi-pesan)**")
        st.dataframe(pd.DataFrame(conv["conversations"]), hide_index=True, width="stretch")
    neg = ui.get("smartport", "/api/negotiations", as_eid=EID, quiet=True)
    if neg and neg["negotiations"]:
        st.markdown("#### Negosiasi jadwal sandar SmartPort ↔ OceanLine (alternating offers + mediasi)")
        for n in neg["negotiations"][::-1]:
            with st.expander(f"{n['neg_id']} · pemicu {n['trigger']} · {n['status']} · {n['round']} ronde · "
                             f"opsi disepakati {n['agreed_option']}", expanded=True):
                st.markdown(" → ".join(f"**R{x['round']}** `{x['by']}` {x['action']} **{x['option']}**" for x in n["log"]))
                st.dataframe(pd.DataFrame([{"Opsi": o["option_id"], "Keterangan": o.get("label", ""),
                                            "U_SP (jt)": o["sp_utility"], "Objektif global": o["objective"],
                                            "Rata tunggu": o["metrics"]["avg_wait_h"],
                                            "Jendela kapal mitra": "; ".join(f"{v['vessel_id']} {v['berth_id']} "
                                                                             f"{ui.clock(v['start_h'])}" for v in o["ol_view"])}
                                           for o in n["options"]]), hide_index=True, width="stretch")
    tr = cc_get("/trace?limit=1000")
    if tr:
        rows = [t for t in tr["trace"] if t["action"] in ("NEGOTIATE", "QUOTE", "QUOTE_EXPRESS", "EVALUATE_EXPRESS",
                                                          "REQUEST_EXPRESS", "ACCEPT_TRUCKING", "MEDIATE",
                                                          "REQUEST_MEDIATION", "CONTRACT_EXPRESS")]
        if rows:
            st.markdown("#### Langkah negosiasi (Contract Net & express trucking, alternating offers dermaga)")
            for t in rows:
                with st.expander(f"{ui.clock(t['sim_time_h'])} · {t['agent']} · {t['action']} → {t['decision']}"):
                    for r in t["reasoning"]:
                        st.markdown(f"- {r}")

# ------------------------------------------------------------------ trace
with tabs[5]:
    @st.fragment(run_every=refresh)
    def trace():
        tr = cc_get("/trace?limit=1500")
        if not tr or not tr["trace"]:
            st.info("Belum ada keputusan.")
            return
        df = pd.DataFrame(tr["trace"])
        c1, c2, c3 = st.columns(3)
        ents = c1.multiselect("Perusahaan", sorted(df["enterprise"].unique()))
        acts = c2.multiselect("Aksi", sorted(df["action"].unique()))
        human = c3.toggle("Hanya yang butuh manusia ✋")
        sel = df
        if ents:
            sel = sel[sel["enterprise"].isin(ents)]
        if acts:
            sel = sel[sel["action"].isin(acts)]
        if human:
            sel = sel[sel["human_required"] == 1]
        fig = px.scatter(sel, x="id", y="enterprise", color="action", hover_data=["agent", "decision"], height=300,
                         title="Timeline keputusan agen (perceive → reason → decide → act)")
        st.plotly_chart(fig, width="stretch")
        for _, t in sel.iloc[::-1].head(60).iterrows():
            flag = " ✋" if t["human_required"] else ""
            with st.expander(f"#{t['id']} · {ui.clock(t['sim_time_h'])} · {t['agent']} · {t['action']}{flag} → {t['decision']}"):
                st.markdown(f"**Persepsi:** {t['perception']}")
                st.markdown("**Penalaran:**\n" + "\n".join(f"- {r}" for r in (t["reasoning"] or [])))
                if t["alternatives"]:
                    st.markdown(f"**Alternatif:** {t['alternatives']}")
                if t["kpi"]:
                    st.json(t["kpi"], expanded=False)
                st.caption(f"strategi {t['strategy']} · konversasi {t['conversation_id'] or '-'}")

    trace()

# --------------------------------------------------------------------- KPI
with tabs[6]:
    hist = cc_get("/kpi/history")
    if hist and hist["history"]:
        st.markdown("#### Snapshot KPI run terakhir")
        rows = [{"label": h["label"], "strategi": h["strategy"], "skenario": h["scenario"], **h["kpi"]["ecosystem"]}
                for h in hist["history"]]
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    st.markdown("#### Evaluasi Baseline vs Local vs Global pada semua skenario")
    st.caption("Dihasilkan offline oleh `python -m simulation.run_evaluation`. Untuk satu skenario secara langsung, "
               "pakai tab ⚖️ Local vs Global.")
    ev = cc_get("/evaluation")
    if ev and ev["rows"]:
        df = pd.DataFrame(ev["rows"])
        for col in df.columns:
            if col not in ("scenario", "strategy"):
                df[col] = pd.to_numeric(df[col], errors="coerce")
        metric = st.selectbox("KPI", ["J_global_objective", "C_total_cost_jt", "avg_vessel_wait_h", "avg_container_dwell_h",
                                      "Q_on_time_rate", "importer_penalty_jt", "late_container_hours", "T_time_h"])
        df["strategi"] = df["strategy"].map(LABEL)
        fig = px.bar(df, x="scenario", y=metric, color="strategi", barmode="group", height=380,
                     category_orders={"strategi": [LABEL[s] for s in STRATS]},
                     color_discrete_map={LABEL[s]: c for s, c in ui.STRATEGY_COLOR.items()})
        st.plotly_chart(fig, width="stretch")
        piv = df.pivot_table(index="scenario", columns="strategy", values="J_global_objective")
        if {"static", "collaborative"} <= set(piv.columns):
            piv["perbaikan vs static (%)"] = ((piv["static"] - piv["collaborative"]) / piv["static"] * 100).round(1)
        if {"local", "collaborative"} <= set(piv.columns):
            piv["perbaikan vs local (%)"] = ((piv["local"] - piv["collaborative"]) / piv["local"] * 100).round(1)
        st.markdown("**Objektif global J per skenario** (persentase positif = Global Ecosystem Intelligence lebih baik)")
        st.dataframe(piv.round(4), width="stretch")
        with st.expander("Tabel lengkap"):
            st.dataframe(df, hide_index=True, width="stretch")
    else:
        st.info("Belum ada hasil evaluasi. Jalankan: `python -m simulation.run_evaluation`")
    for p in sorted(RESULTS_DIR.glob("chart_*.png")):
        st.image(str(p), caption=p.name)

# --------------------------------------------------------- data kanonik
def canonical_view():
    s = cc_get("/ecosystem/state")
    if s:
        if s["errors"]:
            st.warning(s["errors"])
        st.caption("Control Center hanya membaca endpoint 'shared' sesuai izin governance, lalu memetakan ke model kanonik.")
        for key, title in [("fleet_eta", "OceanLine → ETA kapal"), ("berth_plan", "SmartPort → rencana sandar"),
                           ("deliveries", "GlobalCargo → status pengiriman"), ("shipments", "ImportExport (XML) → shipment"),
                           ("declarations", "Customs → status deklarasi")]:
            st.markdown(f"**{title}**")
            st.dataframe(pd.DataFrame(s.get(key, [])), hide_index=True, width="stretch")
    m = cc_get("/schema-mapping")
    if m:
        st.markdown("#### Pemetaan field native → kanonik")
        for eid, fm in m["field_map"].items():
            with st.expander(f"{ENTERPRISES[eid]['icon']} {eid} — {fm['format']}"):
                st.dataframe(pd.DataFrame(fm["fields"].items(), columns=["Field native", "Field kanonik"]),
                             hide_index=True, width="stretch")
        st.markdown("**Contoh satu waktu (08:00 WIB) dalam 5 format native**")
        st.json(m["time_example"])

# ------------------------------------------------------------- arsitektur
def architecture_view():
    st.graphviz_chart("""
digraph G { rankdir=LR; node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=10];
 env [label="Environment\\n(cuaca, crane, jalan,\\ntruk, intelijen)", fillcolor="#D5D8DC"];
 cc [label="Global Agentic Control Center :8000\\nmessage bus A2A · registry · mediator\\ndecision trace · KPI · skenario", fillcolor="#D7BDE2"];
 ol [label="OceanLine :8001\\nDocStore JSON · UTC\\neta_agent (GBR) · negotiation · manifest", fillcolor="#AED6F1"];
 sp [label="SmartPort :8002\\nSQL relasional · WIB\\nberth MIP · yard · ops monitor", fillcolor="#A3E4D7"];
 gc [label="GlobalCargo :8003\\nSQL PascalCase · epoch\\nVRPTW · route (Dijkstra) · commercial", fillcolor="#F9E79F"];
 ie [label="ImportExport :8004\\nSQL Indonesia · XML\\ndocument NLP · procurement", fillcolor="#F5B7B1"];
 cu [label="Customs :8005\\nSQL + hash audit · ISO\\nrisk (IsolationForest) · verification\\n+ petugas manusia", fillcolor="#D5DBDB"];
 env -> cc [label="ENV_EVENT"];
 cc -> ol [dir=both]; cc -> sp [dir=both]; cc -> gc [dir=both]; cc -> ie [dir=both]; cc -> cu [dir=both];
 ol -> sp [style=dashed, label="ETA_UPDATE / negosiasi"]; sp -> gc [style=dashed, label="availability"];
 ie -> cu [style=dashed, label="PIB"]; cu -> sp [style=dashed, label="release"]; ie -> gc [style=dashed, label="CFP"];
 cu -> ol [style=dotted, label="MCP get_manifest"];
}""")
    st.caption("Garis putus-putus = pesan A2A logis (fisik melalui message bus). Titik-titik = akses tools gaya MCP.")
    st.markdown("#### Model enterprise $E_i = (U_i, M_i, D_i, A_i, P_i, G_i)$")
    reg = cc_get("/registry")
    if reg:
        rows = []
        for item in reg["registry"]:
            if item["enterprise"] not in ENTERPRISES:
                continue
            m = ENTERPRISES[item["enterprise"]]
            card = item.get("card", {})
            rows.append({"E_i": m["name"], "U_i (peran)": ", ".join(m["roles"]),
                         "M_i (modul)": m["tagline"], "D_i (data)": m["platform"].split("·")[0],
                         "A_i (agen)": ", ".join(a["address"].split(".")[1] for a in card.get("agents", [])),
                         "P_i (protokol/API)": m["platform"].split("·")[1] if "·" in m["platform"] else "",
                         "G_i (governance)": f"{item['api']}/governance"})
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
        pick = st.selectbox("Agent Card (/.well-known/agent-card.json)", [r["enterprise"] for r in reg["registry"]
                                                                           if r.get("card")])
        st.json(next(r["card"] for r in reg["registry"] if r["enterprise"] == pick), expanded=False)


with tabs[7]:
    st.caption("Detail teknis untuk penguji: model data kanonik & schema mapping, arsitektur, dan registry agen.")
    part = st.segmented_control("Bagian", ["Data Kanonik & Schema Mapping", "Arsitektur & Registry"],
                                default="Data Kanonik & Schema Mapping", key="tech_cc", label_visibility="collapsed")
    if part == "Arsitektur & Registry":
        architecture_view()
    else:
        canonical_view()
