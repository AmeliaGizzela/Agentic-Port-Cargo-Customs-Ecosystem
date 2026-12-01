"""Komponen UI bersama untuk dashboard Streamlit tiap perusahaan & Control Center."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402
import plotly.express as px  # noqa: E402
import requests  # noqa: E402
import streamlit as st  # noqa: E402

from common import schema_mapping as sm  # noqa: E402
from common import timeutil as tu  # noqa: E402
from common.config import API_KEYS, CONTROL_CENTER, ENTERPRISES, api_url, dash_url  # noqa: E402

META = dict(ENTERPRISES, control_center=CONTROL_CENTER)
NAV_ORDER = ["control_center"] + list(ENTERPRISES)

# Istilah strategi yang dipakai konsisten di semua dashboard (sesuai ketentuan tugas).
STRATEGY_LABEL = {"static": "Baseline tanpa adaptasi",
                  "local": "Local Enterprise Intelligence",
                  "collaborative": "Global Ecosystem Intelligence"}
STRATEGY_SHORT = {"static": "Baseline", "local": "Local", "collaborative": "Global"}
STRATEGY_COLOR = {"static": "#9AA5B1", "local": "#E3A33B", "collaborative": "#2E7D6B"}
# Warna kapal & urutan dermaga yang sama di semua grafik jadwal sandar.
VESSEL_COLORS = {"V001": "#1F77B4", "V002": "#D62728", "V003": "#2CA02C", "V004": "#9467BD", "V005": "#FF7F0E",
                 "V006": "#8C564B"}
BERTH_ORDER = ["B1", "B2", "B3"]


def setup(eid: str) -> dict:
    m = META[eid]
    st.set_page_config(page_title=f"{m['short']} Dashboard", page_icon=m["icon"], layout="wide")
    st.markdown(f"""<style>
    .eco-header {{background:{m['color']};color:#fff;padding:14px 22px;border-radius:10px;margin-bottom:10px}}
    .eco-header h2 {{margin:0;color:#fff}} .eco-header small {{opacity:.85}}
    div[data-testid="stMetric"] {{background:rgba(127,127,127,.06);border:1px solid rgba(127,127,127,.18);
        border-radius:10px;padding:8px 12px}}
    .pill {{display:inline-block;padding:2px 9px;border-radius:12px;font-size:12px;margin-right:4px;
        background:rgba(127,127,127,.15)}}
    </style>""", unsafe_allow_html=True)
    return m


def header(eid: str) -> None:
    m = META[eid]
    st.markdown(f"""<div class="eco-header"><h2>{m['icon']} {m['name']}</h2>
    <small>{m.get('tagline', 'Message bus A2A · decision trace · KPI ekosistem')} · Platform: {m.get('platform', 'FastAPI + SQLite')}</small>
    </div>""", unsafe_allow_html=True)


def sidebar(eid: str) -> None:
    """Sidebar bersama: navigasi ke 6 dashboard. Tanpa login/role karena tampilan sama untuk semua pengguna."""
    m = META[eid]
    with st.sidebar:
        st.markdown(f"### {m['icon']} {m['short']}")
        st.caption("Prototipe simulasi · perusahaan & data fiktif")
        st.markdown("**Dashboard ekosistem**")
        for k in NAV_ORDER:
            label = f"{META[k]['icon']} {META[k]['short']}"
            st.markdown(f"**▸ {label}** _(halaman ini)_" if k == eid else f"[{label}]({dash_url(k)})")
        st.divider()
        st.markdown(f"[🔗 Server API]({api_url(eid)}) · [Swagger]({api_url(eid)}/docs)")


def scenario_banner(eid: str) -> None:
    """Konteks skenario aktif (dari Control Center) agar user tahu kondisi apa yang sedang ditampilkan."""
    try:
        s = requests.get(f"{api_url('control_center')}/scenario/status", timeout=5).json()
    except Exception:
        st.caption("Control Center tidak tersedia; status skenario tidak diketahui.")
        return
    run = s.get("run") or {}
    if not run:
        st.info(f"Belum ada skenario. Jalankan dari [Control Center]({dash_url('control_center')}).")
        return
    from control_center.scenarios import SCENARIOS
    title = SCENARIOS.get(run.get("scenario"), {}).get("title", run.get("scenario"))
    strat = STRATEGY_LABEL.get(run.get("strategy"), run.get("strategy"))
    st.markdown(f"<span class='pill'>skenario aktif <b>{title}</b></span>"
                f"<span class='pill'>strategi <b>{strat}</b></span>"
                f"<span class='pill'>status <b>{run.get('status')}</b></span>"
                f"<span class='pill'>waktu simulasi <b>{clock(s.get('sim_time_h'))}</b></span>",
                unsafe_allow_html=True)


def headers(as_eid: str, role: str | None = None) -> dict:
    h = {"X-API-Key": API_KEYS[as_eid]}
    if role:
        h["X-User-Role"] = role
    return h


def get(eid: str, path: str, as_eid: str | None = None, xml: bool = False, quiet: bool = False):
    try:
        r = requests.get(f"{api_url(eid)}{path}", headers=headers(as_eid or eid), timeout=20)
        r.raise_for_status()
        return r.text if xml else r.json()
    except Exception as exc:
        if not quiet:
            st.error(f"Gagal memanggil {eid}{path}: {exc}")
        return None


def post(eid: str, path: str, body=None, as_eid: str | None = None, role: str | None = None, text: str | None = None):
    try:
        h = headers(as_eid or eid, role)
        if text is not None:
            h["Content-Type"] = "text/plain"
            r = requests.post(f"{api_url(eid)}{path}", data=text.encode("utf-8"), headers=h, timeout=60)
        else:
            r = requests.post(f"{api_url(eid)}{path}", json=body or {}, headers=h, timeout=60)
        if r.status_code >= 400:
            st.error(f"{r.status_code}: {r.text[:300]}")
            return None
        return r.text if r.headers.get("content-type", "").startswith("application/xml") else r.json()
    except Exception as exc:
        st.error(f"Gagal: {exc}")
        return None


def h2dt(series):
    return pd.to_datetime([tu.h2dt(x).replace(tzinfo=None) if x is not None and x == x else None for x in series])


def clock(h):
    return tu.clock(h) if h is not None and h == h else "-"


def agents_panel(eid: str) -> None:
    d = get(eid, "/agents/status", quiet=True)
    if not d:
        st.warning("Server API belum berjalan.")
        return
    cfg = d.get("config", {})
    st.markdown(f"<span class='pill'>strategi: <b>{cfg.get('strategy')}</b></span>"
                f"<span class='pill'>adaptive: <b>{cfg.get('adaptive')}</b></span>"
                f"<span class='pill'>waktu simulasi: <b>{clock(cfg.get('sim_time_h'))}</b></span>",
                unsafe_allow_html=True)
    rows = [{"Agen": a["address"], "Peran": a["role"], "State": a["state"], "Pesan diproses": a["handled"],
             "Pesan dikirim": a["sent"], "Aksi terakhir": a["last_action"], "Keputusan terakhir": a["last_decision"]}
            for a in d["agents"]]
    st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)
    with st.expander("Beliefs (state internal agen)"):
        for a in d["agents"]:
            st.markdown(f"**{a['address']}** — goal: _{a['goal'] or '-'}_")
            st.json(a["beliefs"], expanded=False)


def messages_panel(eid: str, limit: int = 200) -> None:
    try:
        r = requests.get(f"{api_url('control_center')}/a2a/messages?limit={limit}", headers=headers(eid), timeout=10)
        msgs = r.json()["messages"]
    except Exception as exc:
        st.warning(f"Control Center tidak tersedia: {exc}")
        return
    if not msgs:
        st.info("Belum ada pesan yang melibatkan perusahaan ini.")
        return
    df = pd.DataFrame([{"#": m["id"], "Waktu sim": clock(m["sim_time_h"]), "Tipe": m["message_type"],
                        "Pengirim": m["sender"], "Penerima": m["receiver"], "Task": m["task"],
                        "Status": m["status"], "Latensi (ms)": m["latency_ms"]} for m in msgs][::-1])
    st.dataframe(df, width="stretch", hide_index=True, height=320)
    pick = st.selectbox("Lihat payload pesan", [m["id"] for m in msgs][::-1], key=f"msgpick_{eid}")
    m = next(x for x in msgs if x["id"] == pick)
    st.json({k: m[k] for k in ("message_id", "conversation_id", "in_reply_to", "sender", "receiver", "message_type",
                               "task", "sim_time_h", "payload")}, expanded=False)


def audit_panel(eid: str) -> None:
    d = get(eid, "/audit?limit=300")
    if not d:
        return
    chain = d["chain"]
    (st.success if chain["valid"] else st.error)(
        f"Hash-chain audit {'VALID' if chain['valid'] else 'RUSAK'} · {chain['entries']} entri (tamper-evident)")
    rows = [{"Seq": e["seq"], "Sim": clock(e["sim_time_h"]), "Agen": e["agent"], "Aksi": e["action"],
             "Keputusan": (e["detail"] or {}).get("decision") if isinstance(e["detail"], dict) else str(e["detail"])[:80],
             "Butuh manusia": "✋" if e["human_required"] else "", "Hash": e["hash"]} for e in d["entries"]]
    st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True, height=360)
    pick = st.selectbox("Detail entri audit", [e["seq"] for e in d["entries"]], key=f"audit_{eid}")
    st.json(next(e for e in d["entries"] if e["seq"] == pick)["detail"], expanded=False)


def governance_panel(eid: str) -> None:
    g = get(eid, "/governance")
    if not g:
        return
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Kebijakan akses data (siapa boleh membaca apa)**")
        st.dataframe(pd.DataFrame([{"Resource": k, "Konsumen diizinkan": ", ".join(v) or "(hanya internal)"}
                                   for k, v in g["access"].items()]), hide_index=True, width="stretch")
    with c2:
        st.markdown("**Data minimization**")
        for x in g.get("data_minimization", []):
            st.markdown(f"- {x}")
        st.markdown("**Wajib persetujuan manusia**")
        for x in g.get("human_approval_required", []):
            st.markdown(f"- ✋ {x}")
        st.markdown("**Batasan AI**")
        for x in g.get("ai_limits", []):
            st.markdown(f"- ⚠️ {x}")
    st.markdown("**Decision policy**")
    st.json(g.get("decision_policy", {}), expanded=False)


def explorer(eid: str, endpoints: dict) -> None:
    """endpoints: label -> (path, kind) dengan kind 'json' | 'xml'."""
    label = st.selectbox("Endpoint native", list(endpoints), key=f"exp_{eid}")
    path, kind = endpoints[label]
    st.code(f"GET {api_url(eid)}{path}   (header X-API-Key)", language="http")
    raw = get(eid, path, xml=(kind == "xml"))
    if raw is None:
        return
    c1, c2 = st.columns([1, 1])
    with c1:
        st.markdown("**Respons native (format asli perusahaan)**")
        if kind == "xml":
            st.code(raw[:6000], language="xml")
        else:
            st.json(raw, expanded=False)
    with c2:
        st.markdown("**Tabel**")
        try:
            if kind == "xml":
                _, rows = sm.xml_rows(raw)
            else:
                data = raw.get("Data", raw) if isinstance(raw, dict) else raw
                rows = next((v for v in data.values() if isinstance(v, list)), [data]) if isinstance(data, dict) else data
            st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)
        except Exception as exc:
            st.caption(f"tidak dapat ditabelkan: {exc}")


def gantt(df: pd.DataFrame, start: str, end: str, y: str, color: str, text: str | None = None, title: str = "",
          height: int = 330, now_h: float | None = None, y_order: list | None = None, color_map: dict | None = None,
          pattern: str | None = None):
    d = df.copy()
    d["_start"] = h2dt(d[start])
    d["_end"] = h2dt(d[end])
    orders = {}
    if y_order:
        orders[y] = y_order
    if color_map:
        orders[color] = list(color_map)
    fig = px.timeline(d, x_start="_start", x_end="_end", y=y, color=color, text=text, title=title,
                      hover_data=[c for c in d.columns if not c.startswith("_")], category_orders=orders,
                      color_discrete_map=color_map or {}, pattern_shape=pattern,
                      pattern_shape_map={"PENDING": "/", "SCHEDULED": ""} if pattern else None)
    fig.update_yaxes(autorange="reversed")
    if pattern:  # legenda ringkas: "V002 (pending)" alih-alih "V002, PENDING"
        for tr in fig.data:
            tr.name = tr.name.replace(", SCHEDULED", "").replace(", PENDING", " (pending)")
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=40 if title else 10, b=10), legend_title_text="")
    if now_h is not None:
        x = tu.h2dt(now_h).replace(tzinfo=None)
        fig.add_shape(type="line", x0=x, x1=x, y0=0, y1=1, yref="paper", line=dict(color="red", dash="dot"))
        fig.add_annotation(x=x, y=1, yref="paper", text="sekarang", showarrow=False, font=dict(color="red"))
    return fig


def auto_refresh_toggle(key: str, default: bool = False) -> int | None:
    on = st.sidebar.toggle("🔄 Auto-refresh (3 dtk)", value=default, key=key)
    return 3 if on else None


def j(obj) -> str:
    return json.dumps(obj, indent=2, ensure_ascii=False, default=str)


# --------------------------------------------------------------------------- format & perbandingan
def fmt(v, f: str = "{:.2f}") -> str:
    try:
        return f.format(float(v))
    except (TypeError, ValueError):
        return "-"


def verdict(local, glob, lower_better) -> str:
    """Bandingkan nilai Global terhadap Local. lower_better=None -> netral (tanpa penilaian)."""
    if lower_better is None or local is None or glob is None:
        return ""
    local, glob = float(local), float(glob)
    if abs(local - glob) < 1e-9:
        return "= sama"
    return "✅ Global lebih baik" if (glob < local) == lower_better else "⚠️ Local lebih baik"


# Perilaku AI tiap perusahaan pada kedua strategi (sesuai implementasi agen) + indikator dari local_kpi.
# (key local_kpi, label, format, lebih kecil lebih baik? None = netral)
LOCAL_VS_GLOBAL = {
    "oceanline": {
        "local": "Menerima jendela sandar dari terminal apa adanya; tidak ada negosiasi.",
        "global": "Membagikan prediksi ETA dan menegosiasikan opsi sandar (COUNTER_PROPOSE) dengan SmartPort.",
        "kpi": [("totalWaitingHours", "Total jam tunggu kapal", "{:.1f}", True),
                ("lateDepartureHours", "Telat berangkat (jam)", "{:.1f}", True),
                ("waitingCostJt", "Biaya tunggu (juta Rp)", "{:.1f}", True)]},
    "smartport": {
        "local": "MIP dengan fungsi tujuan SmartPort saja: penalti kontrak tunggu > 2 jam + biaya crane.",
        "global": "MIP dengan objektif ekosistem (tunggu & telat kapal, crane, stabilitas jadwal) + negosiasi "
                  "alternating offers dengan OceanLine.",
        "kpi": [("avg_wait_h", "Rata-rata kapal menunggu (jam)", "{:.2f}", True),
                ("late_departures", "Kapal telat berangkat", "{:.0f}", True),
                ("crane_cost_jt", "Biaya crane (juta Rp)", "{:.1f}", True),
                ("extra_gangs", "Gang crane tambahan", "{:.0f}", None)]},
    "globalcargo": {
        "local": "VRPTW yang hanya meminimalkan biaya GlobalCargo (SLA, lembur, jumlah truk).",
        "global": "VRPTW berbobot prioritas importir + biaya kongesti yard; menerima kontrak express (Contract Net).",
        "kpi": [("OnTimeRate", "Kontainer tepat waktu", "{:.0%}", False),
                ("LateContainerHours", "Kontainer-jam terlambat", "{:.1f}", True),
                ("AvgDwellHours", "Rata-rata dwelling kontainer (jam)", "{:.2f}", True),
                ("TrucksUsed", "Truk dipakai", "{:.0f}", None)]},
    "importexport": {
        "local": "Prioritas & denda produksi tidak dibagikan ke trucker; tidak ada negosiasi truk express.",
        "global": "Membagikan prioritas pengiriman ke GlobalCargo dan menegosiasikan truk express bila terancam telat.",
        "kpi": [("denda_produksi_juta", "Denda produksi (juta Rp)", "{:.1f}", True),
                ("total_jam_terlambat", "Total jam terlambat", "{:.1f}", True),
                ("biaya_ekspres_juta", "Biaya truk express (juta Rp)", "{:.1f}", None)]},
    "customs": {
        "local": "Aturan kepabeanan dan keputusan petugas berlaku sama.",
        "global": "Tidak ada yang dinegosiasikan; Customs hanya membagikan status rilis agar truk dijadwalkan ulang.",
        "kpi": [("released", "Deklarasi dirilis", "{:.0f}", None),
                ("released_without_human_approval", "Rilis tanpa persetujuan petugas", "{:.0f}", True),
                ("lane_red", "Deklarasi jalur merah", "{:.0f}", None)]},
}


def latest_compare() -> dict | None:
    try:
        return requests.get(f"{api_url('control_center')}/scenario/compare", timeout=10).json().get("compare")
    except Exception:
        return None


def local_vs_global_panel(eid: str) -> None:
    """Sudut pandang satu perusahaan: keputusan AI lokal vs hasil kolaborasi ekosistem (perbandingan terakhir)."""
    cfg = LOCAL_VS_GLOBAL[eid]
    short = META[eid]["short"]
    for col, s, key in zip(st.columns(2), ("local", "collaborative"), ("local", "global")):
        with col.container(border=True):
            st.markdown(f"**{STRATEGY_LABEL[s]}**")
            st.caption(cfg[key])
    c = latest_compare()
    if not c or c.get("status") != "DONE":
        st.info(f"Belum ada perbandingan. Jalankan dari [Control Center]({dash_url('control_center')}) → tab "
                "**⚖️ Local vs Global**.")
        return
    from control_center.scenarios import SCENARIOS
    res = c["results"]
    loc, glob = res["local"], res["collaborative"]
    kl, kg = (loc.get("local_kpi") or {}).get(eid) or {}, (glob.get("local_kpi") or {}).get(eid) or {}
    ul, ug = (loc.get("utilities") or {}).get(eid), (glob.get("utilities") or {}).get(eid)
    jl, jg = loc["after"]["J_global_objective"], glob["after"]["J_global_objective"]
    st.markdown(f"**Perbandingan terakhir: {SCENARIOS.get(c['scenario'], {}).get('title', c['scenario'])}** "
                f"({c.get('finished_at', '-')})")
    rows = []
    if eid != "customs":
        rows.append({"Indikator": f"Utilitas lokal U_{short} (juta Rp)", "Local": fmt(ul, "{:.1f}"),
                     "Global": fmt(ug, "{:.1f}"), "Global vs Local": verdict(ul, ug, False)})
    rows += [{"Indikator": label, "Local": fmt(kl.get(key), f), "Global": fmt(kg.get(key), f),
              "Global vs Local": verdict(kl.get(key), kg.get(key), lower)} for key, label, f, lower in cfg["kpi"]]
    rows.append({"Indikator": "Objektif ekosistem J (makin kecil makin baik)", "Local": fmt(jl, "{:.3f}"),
                 "Global": fmt(jg, "{:.3f}"), "Global vs Local": verdict(jl, jg, True)})
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    if eid == "customs":
        st.success("Customs tidak ikut trade-off: kedua strategi memakai aturan yang sama dan setiap rilis tetap "
                   "melalui keputusan petugas.")
    elif ul is not None and ug is not None:
        d = ug - ul
        if d < -0.05:
            st.warning(f"Pada mode Global, {short} **melepas {abs(d):.1f} juta Rp** utilitas lokalnya, tetapi objektif "
                       f"ekosistem membaik dari J = {jl:.3f} menjadi {jg:.3f}. Inilah beda local optimum dan "
                       f"global optimum.")
        else:
            st.success(f"Pada mode Global, {short} **diuntungkan {d:+.1f} juta Rp** dan objektif ekosistem berubah "
                       f"dari J = {jl:.3f} menjadi {jg:.3f}.")
    st.caption(f"Sumber: perbandingan 3 strategi di [Control Center]({dash_url('control_center')}).")


# --------------------------------------------------------------------------- tabel output studi kasus
def case_output_rows(plan: list[dict]) -> list[dict]:
    """Format 'Kapal | Rekomendasi agen | Status' seperti contoh output Case Study 10."""
    rows = []
    for p in sorted(plan, key=lambda r: r["vessel_id"]):
        status = (p.get("status") or "SCHEDULED").upper()
        slot = f"Dermaga {p['berth_id']}, {clock(p['start_h'])}"
        if status == "PENDING":
            rec, label = f"Penjadwalan ulang & review dokumen (slot sementara {slot})", "Pending"
        else:
            rec, label = slot, "Scheduled"
        rows.append({"Kapal": p["vessel_id"], "Rekomendasi agen": rec, "Status": label})
    return rows


# --------------------------------------------------------------------------- tab teknis
def technical_tab(eid: str, endpoints: dict, extra=None) -> None:
    """Satu tab untuk detail teknis (agen & pesan A2A, data API native, governance & audit)."""
    st.caption("Detail teknis untuk penguji: status agen & pesan A2A, data API native, serta governance & audit.")
    part = st.segmented_control("Bagian", ["Agen & Pesan", "Data Explorer", "Audit & Governance"],
                                default="Agen & Pesan", key=f"tech_{eid}", label_visibility="collapsed")
    if part == "Data Explorer":
        explorer(eid, endpoints)
        if extra:
            extra()
    elif part == "Audit & Governance":
        governance_panel(eid)
        st.divider()
        audit_panel(eid)
    else:
        agents_panel(eid)
        st.markdown(f"#### Pesan A2A yang melibatkan {META[eid]['short']}")
        messages_panel(eid)
