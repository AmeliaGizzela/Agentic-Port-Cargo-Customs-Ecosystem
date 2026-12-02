"""Global Agentic Control Center dashboard (port 8500) - role tunggal: Ecosystem Admin.

Tampilan memakai design system bersama (dashboards/ui_common.py, docs/STANDAR_UI.md):
satu tab menjawab satu pertanyaan, ringkasan dulu lalu detail, tabel mentah di dalam expander.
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
from common.config import CONTROL_CENTER, ENTERPRISES, RESULTS_DIR, api_url, dash_url  # noqa: E402
from control_center.scenarios import SCENARIOS  # noqa: E402

EID = "control_center"
CC = api_url(EID)
esc, md = ui.esc, ui.md
ui.setup(EID)
user = ui.login(EID)
if not user:
    ui.page_header(EID, "Pusat kendali ekosistem pelabuhan",
                   "Masuk lewat panel kiri untuk mulai. Ini login simulasi sebagai <b>Ecosystem Admin</b>, "
                   "cukup klik <b>Masuk</b>.")
    st.stop()
refresh = ui.auto_refresh_toggle("rf_cc", default=False)
LANES = ["environment"] + list(ENTERPRISES) + ["control_center"]
COLORS = {e: m["color"] for e, m in ENTERPRISES.items()} | {"environment": "#7F8C8D", "control_center": "#5B2C6F"}

STRATEGI = {"static": "Jadwal tetap (tanpa adaptasi)", "local": "Tiap perusahaan atur sendiri",
            "collaborative": "Kerja sama ekosistem"}
STRATEGI_SINGKAT = {"static": "Jadwal tetap", "local": "Atur sendiri", "collaborative": "Kerja sama"}
KPI_NAMA = {
    "J_global_objective": "Skor objektif global J (makin kecil makin baik)",
    "C_total_cost_jt": "Biaya total ekosistem (juta Rp)",
    "T_time_h": "Total waktu tunggu (jam)",
    "avg_vessel_wait_h": "Rata-rata kapal menunggu dermaga (jam)",
    "avg_container_dwell_h": "Rata-rata kontainer tertahan di pelabuhan (jam)",
    "Q_on_time_rate": "Pengiriman tepat waktu (proporsi)",
    "importer_penalty_jt": "Denda yang ditanggung importir (juta Rp)",
    "late_container_hours": "Total jam keterlambatan kontainer",
    "late_departures": "Kapal telat berangkat",
    "negotiations": "Jumlah tawar-menawar jadwal",
    "berth_plan_versions": "Berapa kali jadwal dermaga diperbarui",
    "truck_plan_versions": "Berapa kali jadwal truk diperbarui",
    "compliance_violations": "Pelanggaran kepatuhan",
}
TIP = {
    "J": "Satu angka gabungan: J = 0,4·biaya + 0,3·waktu + 0,2·risiko − 0,1·ketepatan waktu (dinormalisasi). "
         "Makin kecil makin baik untuk seluruh ekosistem.",
    "dwell": "Dwelling = lama kontainer tertahan di pelabuhan sejak dibongkar sampai diangkut truk.",
    "adaptive": "Adaptif = agen boleh mengubah rencana saat terjadi gangguan.",
    "a2a": "A2A (agent-to-agent) = format pesan antar agen AI milik perusahaan berbeda.",
}


def koma(x, nd: int = 2) -> str:
    if x is None:
        return "-"
    try:
        return f"{float(x):,.{nd}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    except (TypeError, ValueError):
        return str(x)


def persen(x) -> str:
    try:
        return f"{float(x):.0%}"
    except (TypeError, ValueError):
        return "-"


def _cc_call(method: str, path: str, body=None, timeout: float = 30):
    """Panggil API Control Center; status 4xx/5xx & respons non-JSON ditampilkan sebagai pesan yang jelas."""
    try:
        r = requests.request(method, f"{CC}{path}", json=body if method == "POST" else None,
                             headers=ui.headers(EID), timeout=timeout)
    except Exception as exc:
        st.error(f"Control Center API tidak tersedia ({CC}): {exc}")
        return None
    if r.status_code >= 400:
        try:
            body_json = r.json()
            detail = body_json.get("detail", r.text) if isinstance(body_json, dict) else r.text
        except ValueError:
            detail = r.text
        st.error(f"Gagal memanggil control_center {method} {path} → {r.status_code}: {str(detail)[:300]}")
        return None
    try:
        return r.json()
    except ValueError:
        st.error(f"Respons control_center {path} bukan JSON: {r.text[:200]}")
        return None


def cc_get(path):
    return _cc_call("GET", path)


def cc_post(path, body=None):
    return _cc_call("POST", path, body or {}, timeout=120)


def kosong(apa: str) -> None:
    ui.empty(f"<b>{apa}</b><br>Buka tab <b>Jalankan Skenario</b>, pilih skenario (mis. <b>S1 – Cuaca buruk</b>), "
             "lalu klik <b>Reset &amp; jalankan skenario</b>.")


# ----------------------------------------------------------------------------- header
_cfg0 = cc_get("/sim/config") or {}
ui.page_header(EID, "Pusat kendali ekosistem pelabuhan",
               "Memantau 5 perusahaan (pelayaran, terminal, truk, importir, Bea Cukai) yang agen AI-nya saling "
               "berkirim pesan, menjalankan skenario gangguan, dan membandingkan hasil tiap strategi.",
               page="Control Center",
               chips=[f"🕒 Waktu simulasi {ui.clock(_cfg0.get('sim_time_h'))} WIB",
                      f"🤝 Strategi: {STRATEGI_SINGKAT.get(_cfg0.get('strategy'), _cfg0.get('strategy') or '-')}",
                      f"👤 {esc(user['role'])}"])

tabs = st.tabs(["Ringkasan Ekosistem", "Jalankan Skenario", "Percakapan Agen", "Tawar-menawar", "Jejak Keputusan AI",
                "Hasil & Evaluasi", "Data Bersama", "Arsitektur"])


# ----------------------------------------------------------------------------- 1. ringkasan ekosistem
@st.fragment(run_every=refresh)
def ecosystem():
    ui.hint("Kesehatan seluruh ekosistem dalam sekali lihat: berapa biaya totalnya, seberapa tepat waktu pengiriman, "
            "dan apakah semua server perusahaan menyala.",
            "angka utama di atas · J = skor gabungan (makin kecil makin baik) · kartu perusahaan "
            "<b style='color:#1f9d63'>hijau</b> = server menyala, <b style='color:#e5484d'>merah</b> = mati. "
            "Arahkan kursor ke ⓘ untuk arti angka.")
    cfg = cc_get("/sim/config") or {}
    run = (cc_get("/scenario/status") or {}).get("run") or {}
    k = cc_get("/kpi")
    if not k:
        ui.banner("bad", "Server Control Center (port 8000) belum menyala.",
                  "Jalankan <code>python run_all.py</code>, lalu muat ulang halaman ini.")
        return
    e = k["ecosystem"]
    q = e.get("Q_on_time_rate") or 0
    ui.summary_cards([
        ("Skor objektif global J", koma(e.get("J_global_objective"), 4), "violet", "J",
         "gabungan biaya, waktu, risiko, ketepatan · makin kecil makin baik"),
        ("Biaya total ekosistem", f"Rp{koma(e.get('C_total_cost_jt'), 0)} jt", "blue", "Rp",
         "semua perusahaan dijumlahkan"),
        ("Pengiriman tepat waktu", persen(q), "green" if q >= 0.9 else ("yellow" if q >= 0.7 else "red"),
         "✓" if q >= 0.9 else "!", "kontainer sampai ke pabrik sesuai jadwal"),
    ])

    reg = cc_get("/registry")
    items = [r for r in (reg or {}).get("registry", []) if r["enterprise"] in ENTERPRISES]
    down = [r for r in items if r["health"] != "UP"]
    status_run = {"RUNNING": "sedang berjalan", "DONE": "selesai", "FAILED": "gagal"}.get(run.get("status"),
                                                                                       run.get("status") or "")
    teks = (f"Skenario <b>{esc(run['scenario'])}</b> {status_run}. " if run.get("scenario")
            else "Belum ada skenario yang dijalankan. ")
    teks += (f"<b>{len(items) - len(down)}</b> dari {len(items)} perusahaan aktif"
             + (f" (mati: {', '.join(esc(r['name']) for r in down)})" if down else "") + ". ")
    teks += f"<b>{e.get('negotiations') or 0}</b> tawar-menawar jadwal dermaga"
    if e.get("awaiting_officer"):
        teks += f", <b>{e['awaiting_officer']}</b> deklarasi menunggu petugas Bea Cukai"
    ui.insight(teks + ".", "Ringkasan AI hari ini")

    if e.get("awaiting_officer"):
        ui.banner("warn", f"{e['awaiting_officer']} deklarasi impor menunggu keputusan petugas Bea Cukai",
                  f"AI tidak boleh merilis sendiri. Buka <a href='{dash_url('customs')}' target='_blank'>dashboard "
                  "Customs</a> untuk memutuskan.")

    ui.kpis([
        ("Total waktu tunggu", f"{koma(e.get('T_time_h'))} jam", "kapal menunggu + kontainer tertahan",
         "Komponen T pada skor J.", ""),
        ("Skor risiko", koma(e.get("R_risk")), "komponen R pada skor J", "Risiko kepatuhan & keterlambatan.",
         "red" if (e.get("R_risk") or 0) > 1 else ""),
        ("Rata-rata kapal menunggu", f"{koma(e.get('avg_vessel_wait_h'))} jam", "sebelum dapat dermaga", "", ""),
        ("Kontainer tertahan", f"{koma(e.get('avg_container_dwell_h'))} jam", "rata-rata di pelabuhan", TIP["dwell"], ""),
        ("Tawar-menawar jadwal", f"{e.get('negotiations') or 0}", f"{e.get('negotiation_rounds') or 0} ronde total",
         "Negosiasi jadwal sandar SmartPort ↔ OceanLine.", ""),
        ("Menunggu petugas BC", e.get("awaiting_officer") or 0, "deklarasi impor", "", "yellow" if e.get("awaiting_officer") else ""),
        ("Kontrak truk express", int(e.get("express_contracts") or 0), "dipesan importir", "", ""),
        ("Pelanggaran kepatuhan", e.get("compliance_violations") or 0, "harus 0", "",
         "red" if e.get("compliance_violations") else "green"),
    ])

    ui.section("Status perusahaan", f"mode: {esc(STRATEGI.get(cfg.get('strategy'), cfg.get('strategy') or '-'))} · "
                                    f"adaptif {'ya' if cfg.get('adaptive') else 'tidak'} · proxy petugas BC "
                                    f"{'aktif' if cfg.get('auto_officer') else 'mati'}")
    if items:
        cards = []
        for item in items:
            up = item["health"] == "UP"
            agents = (item.get("status") or {}).get("agents", []) if up else []
            agen = ", ".join(f"{esc(a['address'].split('.')[1])} <small>{esc(a['state'])} · {a['handled']} pesan</small>"
                             for a in agents) or "-"
            total = sum(a.get("handled", 0) for a in agents)
            cards.append(ui.row_card(
                f"{item['icon']} {esc(item['name'])}",
                [("Status server", f"{ui.dot('ok' if up else 'bad')}{'Menyala' if up else esc(item['health'])}", True),
                 ("Agen AI", agen), ("Pesan diproses", f"{total} pesan"),
                 ("Tautan", f"<a href='{esc(item['api'])}' target='_blank'>API</a> · "
                            f"<a href='{esc(item['dashboard'])}' target='_blank'>Dashboard</a>")],
                t="ok" if up else "bad", badge_html=ui.badge("UP" if up else "DOWN", "ok" if up else "bad")))
        ui.rows(cards)
    else:
        ui.empty("<b>Registry perusahaan tidak bisa dibaca.</b><br>Pastikan semua server menyala (run_all.py).")

    ui.section("Untung-rugi tiap perusahaan")
    u = k["local_utilities"]
    fig = px.bar(pd.DataFrame([{"Perusahaan": a, "Utilitas (juta Rp)": b} for a, b in u.items() if b is not None]),
                 x="Perusahaan", y="Utilitas (juta Rp)", color="Perusahaan", height=280, color_discrete_map=COLORS)
    fig.update_layout(showlegend=False, margin=dict(l=10, r=10, t=10, b=10), paper_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig, width="stretch")
    st.caption("Utilitas = pendapatan − biaya − penalti risiko, dihitung sendiri oleh tiap perusahaan (angka lokal).")
    if k["berth_plan"]:
        ui.section("Jadwal dermaga yang berlaku", "garis merah = waktu simulasi sekarang")
        df = pd.DataFrame(k["berth_plan"]).rename(columns={"vessel_id": "Kapal", "berth_id": "Dermaga"})
        st.plotly_chart(ui.gantt(df, "start_h", "end_h", "Dermaga", "Kapal", text="Kapal",
                                 height=260, now_h=cfg.get("sim_time_h")), width="stretch")


with tabs[0]:
    ecosystem()

# ----------------------------------------------------------------------------- 2. jalankan skenario
with tabs[1]:
    ui.hint("Jalankan satu skenario gangguan (cuaca buruk, crane rusak, jalan macet, dll.) dari awal, lalu lihat "
            "bagaimana agen AI kelima perusahaan bereaksi dan seberapa besar dampaknya.",
            "pilih skenario & strategi → klik <b>Reset &amp; jalankan</b> → pantau langkah di bawah → bandingkan "
            "angka sebelum dan sesudah gangguan.")
    sc = cc_get("/scenarios")
    if sc:
        c1, c2 = st.columns([2, 1])
        with c1:
            with st.container(border=True):
                sid = st.selectbox("Skenario", list(sc["scenarios"]),
                                   format_func=lambda s: sc["scenarios"][s]["title"])
                st.caption(sc["scenarios"][sid]["description"])
                ev_rows = "".join(
                    f"<div class='ds-kv' style='padding:6px 0;border-top:1px solid var(--ds-line)'>"
                    f"<div class='k'>⏱️ {ui.clock(ev['at'])} WIB · {ui.tag(esc(ev['type']))} → {esc(ev['target'])}</div>"
                    f"<div class='v'>{esc(ev['payload'].get('description', ev['payload'].get('note', '')))}</div></div>"
                    for ev in sc["scenarios"][sid]["events"])
                md(f"<div style='margin-top:6px'><b>Kejadian dalam skenario ini</b>{ev_rows}</div>")
        with c2:
            with st.container(border=True):
                strategy = st.radio("Strategi", list(sc["strategies"]), index=2,
                                    format_func=lambda s: STRATEGI.get(s, s))
                st.caption(sc["strategies"][strategy])
                auto = st.toggle("Proxy petugas Bea Cukai tersimulasi", value=True,
                                 help="Matikan untuk mendemokan human-in-the-loop: deklarasi menunggu keputusan "
                                      "di dashboard Customs.")
                delay = st.slider("Jeda antar pesan (detik, agar alur terlihat)", 0.0, 1.5, 0.4, 0.1)
        if st.button("▶️ Reset & jalankan skenario", type="primary"):
            r = cc_post("/scenario/run", {"scenario_id": sid, "strategy": strategy, "auto_officer": auto,
                                          "bus_delay_s": delay})
            if r:
                st.success(f"Skenario berjalan: {r['run_id']}. Buka tab Percakapan Agen (nyalakan auto-refresh).")

    @st.fragment(run_every=2)
    def run_status():
        s = cc_get("/scenario/status")
        r = (s or {}).get("run") or {}
        status = r.get("status")
        cur = {"RUNNING": 2, "DONE": 4, "FAILED": 2}.get(status, 0)
        md(ui.stepper([("Pilih skenario", "", "dan strategi"),
                       ("Reset & jalankan", "", esc(r.get("run_id", ""))),
                       ("Agen bekerja", "", f"langkah: {esc(r.get('step', ''))}" if status == "RUNNING" else ""),
                       ("Bandingkan hasil", "", "sebelum vs sesudah")], cur))
        if not r:
            return
        tone = {"DONE": "ok", "FAILED": "bad"}.get(status, "info")
        ui.banner(tone, f"{esc(r['run_id'])} · {esc(r['scenario'])} · {esc(STRATEGI_SINGKAT.get(r['strategy'], r['strategy']))} · "
                        f"status {esc(status)}",
                  f"Langkah: {esc(r.get('step'))} · pesan di antrean {s['pending']} · waktu simulasi "
                  f"{ui.clock(s['sim_time_h'])} WIB")
        if status == "DONE":
            b, a = r["baseline"], r["after"]
            jb, ja = b.get("J_global_objective"), a.get("J_global_objective")
            ui.kpis([("Skor J kondisi normal", koma(jb, 4), "sebelum gangguan", TIP["J"], ""),
                     ("Skor J setelah gangguan", koma(ja, 4), "dengan adaptasi agen", TIP["J"],
                      "red" if (ja or 0) > (jb or 0) else "green"),
                     ("Biaya normal", f"Rp{koma(b.get('C_total_cost_jt'), 0)} jt", "", "", ""),
                     ("Biaya setelah gangguan", f"Rp{koma(a.get('C_total_cost_jt'), 0)} jt", "", "", "")])
            keys = ["J_global_objective", "C_total_cost_jt", "avg_vessel_wait_h", "avg_container_dwell_h",
                    "Q_on_time_rate", "importer_penalty_jt", "late_departures", "negotiations", "berth_plan_versions",
                    "truck_plan_versions", "compliance_violations"]
            st.dataframe(pd.DataFrame([{"Ukuran": KPI_NAMA.get(k_, k_), "Kondisi normal": b.get(k_),
                                        "Setelah gangguan + adaptasi": a.get(k_)} for k_ in keys]),
                         hide_index=True, width="stretch")
        if r.get("error"):
            ui.banner("bad", "Skenario gagal", esc(r["error"]))

    run_status()

    ui.section("Ubah kondisi secara manual (tanpa reset)")
    ui.hint("Untuk demo bebas: kirim satu kejadian ke ekosistem yang sedang berjalan, tanpa menghapus data.",
            "<b>Reset</b> mengosongkan data semua perusahaan · <b>Mulai hari</b> mengirim jadwal awal hari ke "
            "OceanLine · <b>Injeksi</b> mengirim kejadian terpilih.")
    c = st.columns(4)
    if c[0].button("🔄 Reset ekosistem"):
        res = cc_post("/sim/reset")
        if res is not None:
            failed = [e for e, v in res.items() if isinstance(v, dict) and v.get("error")]
            if failed:
                st.warning(f"Reset gagal untuk: {', '.join(failed)} (cek server & logs/)")
            else:
                st.toast("Semua perusahaan di-reset")
    if c[1].button("🌅 Mulai hari (start_of_day)"):
        if cc_post("/sim/config", {"strategy": "collaborative", "adaptive": True}) is not None \
                and cc_post("/sim/start-day") is not None:
            st.toast("Hari operasi dimulai (start_of_day dikirim ke OceanLine)")
    events = {ev["type"]: ev for s in SCENARIOS.values() for ev in s["events"]}
    pick = c[2].selectbox("Event", list(events), label_visibility="collapsed")
    if c[3].button("⚡ Injeksi event"):
        ev = events[pick]
        if cc_post("/env/inject", {"event_type": ev["type"], "target": ev["target"], "payload": ev["payload"],
                                   "at": ev["at"]}) is not None:
            st.toast(f"Event {pick} dikirim ke {ev['target']}")
    evs = cc_get("/env/events")
    if evs and evs["events"]:
        with st.expander(f"Riwayat kejadian lingkungan ({len(evs['events'])})"):
            st.dataframe(pd.DataFrame([{"#": e["id"], "Waktu sim": ui.clock(e["sim_time_h"]), "Kejadian": e["event_type"],
                                        "Agen penerima": e["target"],
                                        "Keterangan": e["payload"].get("description", e["payload"].get("note", ""))}
                                       for e in evs["events"]]), hide_index=True, width="stretch")

# ----------------------------------------------------------------------------- 3. percakapan agen
with tabs[2]:
    @st.fragment(run_every=refresh)
    def comm():
        ui.hint("Semua pesan yang dikirim agen AI antar-perusahaan lewat Control Center (format A2A). Di sini terlihat "
                "siapa bicara dengan siapa, dan tentang apa.",
                "tiap panah = satu pesan dari perusahaan pengirim ke penerima (warna = pengirim) · matriks = jumlah "
                "pesan antar pasangan perusahaan · detail lengkap ada di tabel di bawah.")
        d = cc_get("/a2a/messages?limit=400")
        if not d or not d["messages"]:
            kosong("Belum ada pesan antar agen.")
            return
        msgs = d["messages"]
        df = pd.DataFrame([{"#": m["id"], "sim": m["sim_time_h"], "Tipe": m["message_type"],
                            "Dari": m["sender"].split(".")[0], "Ke": m["receiver"].split(".")[0],
                            "Pengirim": m["sender"], "Penerima": m["receiver"], "Task": m["task"],
                            "Status": m["status"], "Konversasi": m["conversation_id"]} for m in msgs])
        ui.kpis([("Pesan tercatat", len(msgs), "400 terakhir", TIP["a2a"], ""),
                 ("Antrean pesan", d["pending"], "belum diproses", "", "yellow" if d["pending"] else ""),
                 ("Jenis pesan", df["Tipe"].nunique(), "PROPOSE, INFORM, REQUEST, ...", "", ""),
                 ("Percakapan", df["Konversasi"].nunique(), "rangkaian pesan berbalas", "", "")])
        ui.section("Siapa mengirim ke siapa", "80 pesan terakhir")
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
        fig.update_layout(height=380, margin=dict(l=10, r=10, t=10, b=10), xaxis_title="nomor pesan",
                          paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, width="stretch")
        c1, c2 = st.columns([3, 2])
        with c1:
            with st.expander("Daftar pesan lengkap", expanded=False):
                types = st.multiselect("Filter tipe", sorted(df["Tipe"].unique()), key="ftype")
                show = df[df["Tipe"].isin(types)] if types else df
                st.dataframe(show.iloc[::-1].drop(columns=["Dari", "Ke"]), hide_index=True, width="stretch",
                             height=360)
            with st.expander("Isi lengkap satu pesan (payload)"):
                pick = st.selectbox("Nomor pesan", df["#"].iloc[::-1], key="cc_msg_pick")
                st.json(next(m for m in msgs if m["id"] == pick), expanded=False)
        with c2:
            mat = pd.crosstab(df["Dari"], df["Ke"]).reindex(index=LANES, columns=LANES, fill_value=0)
            mat = mat.loc[(mat.sum(axis=1) > 0), (mat.sum(axis=0) > 0)]
            fig2 = px.imshow(mat, text_auto=True, color_continuous_scale="Purples", aspect="auto",
                             labels=dict(x="Penerima", y="Pengirim", color="Pesan"),
                             title="Jumlah pesan antar-perusahaan")
            fig2.update_layout(height=360, margin=dict(l=5, r=5, t=40, b=5), paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig2, width="stretch")

    comm()

# ----------------------------------------------------------------------------- 4. tawar-menawar
with tabs[3]:
    ui.hint("Tawar-menawar jadwal sandar antara terminal <b>SmartPort</b> dan pelayaran <b>OceanLine</b>. Terminal "
            "menawarkan opsi jadwal; pelayaran menerima atau minta opsi lain. Kalau buntu setelah 3 ronde, Control "
            "Center menengahi dan memilih opsi yang paling adil (metode Nash bargaining).",
            "tahapan di tiap kartu = urutan tawaran per ronde · tabel = biaya tiap opsi menurut SmartPort dan skor "
            "gabungan ekosistem (makin kecil makin baik).")
    neg = None
    # Data negosiasi dibaca langsung dari SmartPort sebagai konsumen 'control_center'
    # (diizinkan oleh enterprises/smartport/governance.json: access.negotiations = ["control_center"]).
    try:
        r_neg = requests.get(f"{api_url('smartport')}/api/negotiations", headers=ui.headers(EID), timeout=20)
        if r_neg.status_code in (401, 403):
            st.warning(f"SmartPort menolak akses Control Center ke /api/negotiations ({r_neg.status_code}). "
                       "Periksa `access.negotiations` di enterprises/smartport/governance.json.")
        elif r_neg.status_code >= 400:
            st.error(f"Gagal memanggil smartport/api/negotiations → {r_neg.status_code}: {r_neg.text[:200]}")
        else:
            neg = r_neg.json()
    except Exception as exc:
        st.warning(f"Server SmartPort tidak tersedia: {exc}")
    if neg is not None and not neg.get("negotiations"):
        ui.empty("<b>Belum ada tawar-menawar jadwal sandar.</b><br>Jalankan skenario S1, S3, atau S8 dengan "
                 "strategi <b>Kerja sama ekosistem</b> di tab Jalankan Skenario.")
    if neg and neg.get("negotiations"):
        ui.section("Negosiasi jadwal sandar SmartPort ↔ OceanLine", "terbaru di atas")
        status_tone = {"AGREED": "ok", "MEDIATED": "violet", "OPEN": "info"}
        for n in neg["negotiations"][::-1]:
            with st.container(border=True):
                md(f"<div class='ds-rtitle'>{esc(n['neg_id'])}"
                   f"{ui.badge(esc(n['status']), status_tone.get(n['status'], 'gray'))}</div>"
                   f"<div class='ds-hint' style='margin:4px 0 0'>Pemicu: {esc(n['trigger'])} · {n['round']} ronde · "
                   f"opsi disepakati <b>{esc(n['agreed_option'] or '-')}</b></div>")
                log = n.get("log") or []
                if log:
                    done = len(log) if n.get("agreed_option") else len(log) - 1
                    md(ui.stepper([(f"R{x['round']} · {esc(x['by'])}", "", f"{esc(x['action'])} opsi {esc(x['option'])}")
                                   for x in log], done))
                st.dataframe(pd.DataFrame([{"Opsi": o["option_id"], "Keterangan": o.get("label", ""),
                                            "Utilitas SmartPort (juta Rp)": o["sp_utility"],
                                            "Skor gabungan ekosistem": o["objective"],
                                            "Rata-rata kapal menunggu (jam)": o["metrics"]["avg_wait_h"],
                                            "Jadwal kapal mitra": "; ".join(f"{v['vessel_id']} {v['berth_id']} "
                                                                            f"{ui.clock(v['start_h'])}"
                                                                            for v in o["ol_view"])}
                                           for o in n["options"]]), hide_index=True, width="stretch")
    tr = cc_get("/trace?limit=1000")
    if tr:
        rows = [t for t in tr["trace"] if t["action"] in ("NEGOTIATE", "QUOTE", "QUOTE_EXPRESS", "EVALUATE_EXPRESS",
                                                          "REQUEST_EXPRESS", "ACCEPT_TRUCKING", "MEDIATE",
                                                          "REQUEST_MEDIATION", "CONTRACT_EXPRESS")]
        if rows:
            ui.section("Langkah tawar-menawar lain", "truk express (lelang Contract Net), mediasi, dermaga")
            for t in rows:
                with st.expander(f"{ui.clock(t['sim_time_h'])} · {t['agent']} · {t['action']} → {t['decision']}"):
                    for r in t["reasoning"]:
                        st.markdown(f"- {r}")
    conv = cc_get("/a2a/conversations")
    if conv and conv["conversations"]:
        with st.expander(f"Daftar percakapan A2A ({len(conv['conversations'])})"):
            st.dataframe(pd.DataFrame(conv["conversations"]), hide_index=True, width="stretch")

# ----------------------------------------------------------------------------- 5. jejak keputusan AI
with tabs[4]:
    @st.fragment(run_every=refresh)
    def trace():
        ui.hint("Setiap keputusan agen AI dicatat: apa yang dilihat, bagaimana menalar, dan apa yang diputuskan. "
                "Ini bukti bahwa AI bisa dijelaskan dan diaudit.",
                "titik = satu keputusan (warna = jenis aksi) · klik baris di bawah untuk melihat alasannya · "
                "✋ = keputusan yang wajib disetujui manusia.")
        tr = cc_get("/trace?limit=1500")
        if not tr or not tr["trace"]:
            kosong("Belum ada keputusan agen.")
            return
        df = pd.DataFrame(tr["trace"])
        ui.kpis([("Keputusan tercatat", len(df), "semua agen", "", ""),
                 ("Butuh persetujuan manusia", int((df["human_required"] == 1).sum()), "ditandai ✋", "", ""),
                 ("Perusahaan terlibat", df["enterprise"].nunique(), "", "", ""),
                 ("Jenis aksi", df["action"].nunique(), "", "", "")])
        c1, c2, c3 = st.columns(3)
        ents = c1.multiselect("Perusahaan", sorted(df["enterprise"].unique()), key="cc_tr_ent")
        acts = c2.multiselect("Aksi", sorted(df["action"].unique()), key="cc_tr_act")
        human = c3.toggle("Hanya yang butuh manusia ✋", key="cc_tr_human")
        sel = df
        if ents:
            sel = sel[sel["enterprise"].isin(ents)]
        if acts:
            sel = sel[sel["action"].isin(acts)]
        if human:
            sel = sel[sel["human_required"] == 1]
        fig = px.scatter(sel, x="id", y="enterprise", color="action", hover_data=["agent", "decision"], height=300)
        fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), paper_bgcolor="rgba(0,0,0,0)",
                          xaxis_title="urutan keputusan", yaxis_title="")
        st.plotly_chart(fig, width="stretch")
        ui.section("60 keputusan terbaru", "lihat → nalar → putuskan → bertindak")
        for _, t in sel.iloc[::-1].head(60).iterrows():
            flag = " ✋" if t["human_required"] else ""
            with st.expander(f"#{t['id']} · {ui.clock(t['sim_time_h'])} · {t['agent']} · {t['action']}{flag} → {t['decision']}"):
                st.markdown(f"**Yang dilihat agen:** {t['perception']}")
                st.markdown("**Penalaran:**\n" + "\n".join(f"- {r}" for r in (t["reasoning"] or [])))
                if t["alternatives"]:
                    st.markdown(f"**Pilihan lain yang dipertimbangkan:** {t['alternatives']}")
                if t["kpi"]:
                    st.json(t["kpi"], expanded=False)
                st.caption(f"strategi {t['strategy']} · percakapan {t['conversation_id'] or '-'}")

    trace()

# ----------------------------------------------------------------------------- 6. hasil & evaluasi
with tabs[5]:
    ui.hint("Membandingkan tiga strategi pada semua skenario: jadwal tetap, tiap perusahaan atur sendiri, dan kerja "
            "sama ekosistem. Inilah bukti utama apakah kolaborasi agen AI memang lebih baik.",
            "pilih ukuran di bawah · batang abu-abu = jadwal tetap, oranye = atur sendiri, hijau = kerja sama · untuk "
            "skor J dan biaya, makin pendek makin baik.")
    ev = cc_get("/evaluation")
    if ev and ev["rows"]:
        df = pd.DataFrame(ev["rows"])
        for col in df.columns:
            if col not in ("scenario", "strategy"):
                df[col] = pd.to_numeric(df[col], errors="coerce")
        piv = df.pivot_table(index="scenario", columns="strategy", values="J_global_objective")
        if {"static", "collaborative"} <= set(piv.columns):
            piv["perbaikan vs static (%)"] = ((piv["static"] - piv["collaborative"]) / piv["static"] * 100).round(1)
        if {"local", "collaborative"} <= set(piv.columns):
            piv["perbaikan vs local (%)"] = ((piv["local"] - piv["collaborative"]) / piv["local"] * 100).round(1)
        if "perbaikan vs static (%)" in piv.columns:
            better = int((piv["perbaikan vs static (%)"] > 0).sum())
            avg = piv["perbaikan vs static (%)"].mean()
            ui.insight(f"Strategi <b>kerja sama ekosistem</b> lebih baik dari jadwal tetap di <b>{better}</b> dari "
                       f"{len(piv)} skenario, dengan skor J rata-rata <b>{koma(avg, 1)}%</b> lebih kecil.",
                       "Kesimpulan evaluasi")
        metric = st.selectbox("Ukuran yang dibandingkan",
                              ["J_global_objective", "C_total_cost_jt", "avg_vessel_wait_h", "avg_container_dwell_h",
                               "Q_on_time_rate", "importer_penalty_jt", "late_container_hours", "T_time_h"],
                              format_func=lambda k_: KPI_NAMA.get(k_, k_))
        fig = px.bar(df, x="scenario", y=metric, color="strategy", barmode="group", height=380,
                     color_discrete_map={"static": "#9AA5B1", "local": "#E3A33B", "collaborative": "#2E7D6B"},
                     labels={metric: KPI_NAMA.get(metric, metric), "scenario": "Skenario", "strategy": "Strategi"})
        fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, width="stretch")
        ui.section("Skor J per skenario", "kolom perbaikan positif = kerja sama lebih baik")
        st.dataframe(piv.round(4), width="stretch")
        with st.expander("Tabel evaluasi lengkap"):
            st.dataframe(df, hide_index=True, width="stretch")
    else:
        ui.empty("<b>Belum ada hasil evaluasi.</b><br>Jalankan di terminal: <code>python -m simulation.run_evaluation</code>")
    hist = cc_get("/kpi/history")
    if hist and hist["history"]:
        with st.expander(f"Catatan KPI tiap run ({len(hist['history'])})"):
            rows = [{"label": h["label"], "strategi": h["strategy"], "skenario": h["scenario"], **h["kpi"]["ecosystem"]}
                    for h in hist["history"]]
            st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    charts = sorted(RESULTS_DIR.glob("chart_*.png"))
    if charts:
        with st.expander(f"Grafik hasil evaluasi ({len(charts)})"):
            for p in charts:
                st.image(str(p), caption=p.name)

# ----------------------------------------------------------------------------- 7. data bersama
with tabs[6]:
    ui.hint("Tiap perusahaan menyimpan data dengan format berbeda (JSON, SQL, XML, waktu UTC/WIB/epoch). Control "
            "Center hanya membaca data yang memang dibagikan, lalu menerjemahkannya ke satu format bersama (kanonik).",
            "angka = jumlah baris data dari tiap perusahaan · buka tiap bagian untuk melihat isinya · tabel pemetaan "
            "menunjukkan nama kolom asli → nama kolom bersama.")
    s = cc_get("/ecosystem/state")
    sources = [("fleet_eta", "OceanLine → ETA kapal"), ("berth_plan", "SmartPort → rencana sandar"),
               ("deliveries", "GlobalCargo → status pengiriman"), ("shipments", "ImportExport (XML) → shipment"),
               ("declarations", "Customs → status deklarasi")]
    if s:
        if s["errors"]:
            ui.banner("warn", "Sebagian data tidak bisa dibaca", esc(s["errors"]))
        ui.kpis([(title.split(" → ")[1].capitalize(), len(s.get(key, []) or []), title.split(" → ")[0], "", "")
                 for key, title in sources])
        for key, title in sources:
            with st.expander(title):
                st.dataframe(pd.DataFrame(s.get(key, [])), hide_index=True, width="stretch")
    m = cc_get("/schema-mapping")
    if m:
        ui.section("Pemetaan nama kolom asli → format bersama")
        for eid, fm in m["field_map"].items():
            with st.expander(f"{ENTERPRISES[eid]['icon']} {eid} — {fm['format']}"):
                st.dataframe(pd.DataFrame(fm["fields"].items(), columns=["Kolom asli", "Kolom bersama (kanonik)"]),
                             hide_index=True, width="stretch")
        ui.section("Contoh: jam 08:00 WIB dalam 5 format berbeda")
        st.json(m["time_example"])

# ----------------------------------------------------------------------------- 8. arsitektur
with tabs[7]:
    ui.hint("Gambaran sistem: lima perusahaan, masing-masing dengan server, database, dan agen AI sendiri, "
            "terhubung lewat Control Center.",
            "kotak = server perusahaan · garis putus-putus = pesan antar agen (A2A, fisiknya lewat Control Center) · "
            "garis titik-titik = akses alat gaya MCP.")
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
    ui.section("Model tiap perusahaan: E = (peran, modul, data, agen, protokol, governance)")
    reg = cc_get("/registry")
    if reg:
        rows = []
        for item in reg["registry"]:
            if item["enterprise"] not in ENTERPRISES:
                continue
            m = ENTERPRISES[item["enterprise"]]
            card = item.get("card", {})
            rows.append({"Perusahaan (E_i)": m["name"], "Peran pengguna (U_i)": ", ".join(m.get("roles", [])) or "-",
                         "Modul (M_i)": m["tagline"], "Data (D_i)": m["platform"].split("·")[0],
                         "Agen AI (A_i)": ", ".join(a["address"].split(".")[1] for a in card.get("agents", [])),
                         "Protokol/API (P_i)": m["platform"].split("·")[1] if "·" in m["platform"] else "",
                         "Governance (G_i)": f"{item['api']}/governance"})
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
        st.caption(f"Satu role per dashboard (U_i). Control Center: {', '.join(CONTROL_CENTER['roles'])}.")
        cards = {r["enterprise"]: r["card"] for r in reg["registry"] if r.get("card")}
        if cards:
            with st.expander("Agent Card (/.well-known/agent-card.json)"):
                pick = st.selectbox("Perusahaan", list(cards))
                st.json(cards[pick], expanded=False)
        else:
            st.warning("Tidak ada Agent Card yang dapat dibaca (server perusahaan belum berjalan).")
