"""Dashboard Customs Authority (port 8505) - role tunggal: Customs Officer.

Human-in-the-loop: AI (risk_agent + verification_agent) hanya MEREKOMENDASIKAN jalur dan menjelaskan alasannya;
petugas Bea Cukai yang memutuskan Setujui / Tahan / Tolak. Gaya tampilan mengikuti revisi OceanLine
(hero, petunjuk "cara baca", kartu, angka dengan tooltip ⓘ) dan dibuat besar agar terbaca di proyektor (zoom 110-125%).
"""
import html
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402
import requests  # noqa: E402
import streamlit as st  # noqa: E402

from dashboards import ui_common as ui  # noqa: E402
from common.config import api_url, dash_url  # noqa: E402

EID = "customs"
OFFICER_ROLE = "Customs Officer"
LANE = {"GREEN": "HIJAU", "YELLOW": "KUNING", "RED": "MERAH"}
LANE_ICON = {"GREEN": "🟢", "YELLOW": "🟡", "RED": "🔴"}
LANE_COLOR = {"GREEN": "#22A06B", "YELLOW": "#E8A33D", "RED": "#E5484D"}
LANE_MEANING = {"GREEN": "dokumen langsung diproses, tanpa pemeriksaan",
                "YELLOW": "petugas meneliti dokumen dulu", "RED": "barang diperiksa fisik"}
RISK_ORDER = {"RED": 0, "YELLOW": 1, "GREEN": 2}
STATUS = {"RECEIVED": "Diterima", "AWAITING_OFFICER": "Menunggu petugas", "HOLD_RECOMMENDED": "AI menyarankan tahan",
          "HOLD": "Ditahan", "RELEASED": "Dirilis (SPPB)", "REJECTED": "Ditolak"}
DECISION = {"APPROVE": "Setujui", "HOLD": "Tahan", "REJECT": "Tolak"}
ISTILAH = {
    "anomali": "Skor dari model Isolation Forest: makin tinggi, makin tidak biasa dibanding 3.000 deklarasi historis. "
               "Persentil 90% = lebih aneh dari 90% deklarasi historis.",
    "nilai": "Nilai pabean yang dilaporkan dibagi perkiraan harga wajar (harga referensi per kg untuk kode HS ini × "
             "berat). Jauh di bawah 100% bisa berarti nilai barang dilaporkan terlalu rendah (undervaluation).",
    "tunggu": "Lama deklarasi menunggu keputusan petugas (jam simulasi) dibanding target layanan jalurnya: "
              "HIJAU 0,5 jam · KUNING 3 jam · MERAH 8 jam (governance.json).",
    "ikut_ai": "Mengikuti AI = Setujui dengan jalur final sama dengan rekomendasi AI, atau Tahan/Tolak saat AI menilai "
               "MERAH. Selain itu dihitung override (petugas mengoreksi AI).",
    "tanpa_manusia": "Deklarasi yang dirilis tanpa keputusan Setujui dari petugas. Syarat governance: harus selalu 0.",
    "roc": "Kemampuan skor anomali membedakan deklarasi bermasalah vs normal. 0,5 = tebak-tebakan, 1,0 = sempurna.",
    "recall": "Dari semua deklarasi yang ternyata melanggar, berapa persen yang ditandai KUNING/MERAH oleh AI.",
    "precision": "Dari semua deklarasi yang ditandai KUNING/MERAH, berapa persen yang memang melanggar.",
    "red_precision": "Dari semua deklarasi yang ditandai MERAH, berapa persen yang memang melanggar.",
    "violation": "Persentase deklarasi historis (sintetis) yang terbukti melanggar.",
}

CSS = """
<style>
html, body, .stApp {font-size:17px;}
.block-container {max-width:1320px; padding-top:3rem; padding-bottom:4rem;}
[data-testid="stAppDeployButton"] {display:none;}
.stTabs [data-baseweb="tab-list"] {gap:4px; border-bottom:1px solid rgba(127,127,127,.18); flex-wrap:wrap;}
.stTabs [data-baseweb="tab"] {padding:10px 16px; border-radius:10px 10px 0 0;}
.stTabs [data-baseweb="tab"] p {font-size:16px; font-weight:600;}
.stTabs [aria-selected="true"] {background:rgba(122,74,0,.10);}
.cu-hero {background:linear-gradient(120deg,#3B2A10 0%,#7A4A00 55%,#B7791F 100%); color:#fff; border-radius:18px;
  padding:22px 28px; display:flex; justify-content:space-between; align-items:flex-end; gap:18px; flex-wrap:wrap;
  margin-bottom:8px; box-shadow:0 10px 30px rgba(59,42,16,.25);}
.cu-hero .eyebrow {font-size:13px; letter-spacing:.12em; text-transform:uppercase; opacity:.8; font-weight:600;}
.cu-hero h1 {color:#fff; font-size:30px; font-weight:800; margin:4px 0 6px; padding:0; line-height:1.15;}
.cu-hero p {margin:0; opacity:.9; font-size:16px; max-width:640px;}
.cu-chips {display:flex; gap:8px; flex-wrap:wrap;}
.cu-chip {background:rgba(255,255,255,.15); border:1px solid rgba(255,255,255,.28); border-radius:999px;
  padding:6px 12px; font-size:14px; font-weight:500; white-space:nowrap;}
.cu-hint {border-left:4px solid #B7791F; background:rgba(183,121,31,.08); border-radius:0 10px 10px 0;
  padding:10px 14px; margin:4px 0 16px; font-size:16px; line-height:1.55;}
.cu-hint .muted {opacity:.75; font-size:15px;}
.cu-banner {display:flex; gap:14px; align-items:center; border-radius:14px; padding:14px 18px; margin:0 0 14px; border:1px solid;}
.cu-banner .ic {width:38px; height:38px; border-radius:50%; display:flex; align-items:center; justify-content:center;
  font-size:18px; font-weight:800; color:#fff; flex:none;}
.cu-banner b {font-size:17px;} .cu-banner span {opacity:.85; font-size:15px;}
.cu-banner.ok {background:rgba(34,160,107,.10); border-color:rgba(34,160,107,.35);} .cu-banner.ok .ic {background:#22A06B;}
.cu-banner.warn {background:rgba(232,163,61,.10); border-color:rgba(232,163,61,.4);} .cu-banner.warn .ic {background:#E8A33D;}
.cu-banner.bad {background:rgba(229,72,77,.10); border-color:rgba(229,72,77,.4);} .cu-banner.bad .ic {background:#E5484D;}
.cu-kpis {display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:12px; margin-bottom:18px;}
.cu-kpi {background:rgba(127,127,127,.06); border:1px solid rgba(127,127,127,.16); border-radius:14px; padding:12px 16px;}
.cu-kpi .lbl {font-size:15px; opacity:.75; font-weight:500;}
.cu-kpi .val {font-size:30px; font-weight:800; margin-top:2px; line-height:1.2;}
.cu-kpi .sub {font-size:13px; opacity:.65; margin-top:2px;}
.cu-kpi.bad .val {color:#E5484D;} .cu-kpi.ok .val {color:#22A06B;} .cu-kpi.sm .val {font-size:18px; line-height:1.4;}
.cu-i {display:inline-block; width:18px; height:18px; line-height:18px; text-align:center; border-radius:50%;
  font-size:12px; font-weight:700; background:rgba(127,127,127,.18); cursor:help; margin-left:4px; vertical-align:1px;}
.cu-card-head {display:flex; justify-content:space-between; align-items:flex-start; gap:12px; flex-wrap:wrap;
  border-left:6px solid var(--accent); padding:2px 0 6px 14px; margin-bottom:6px;}
.cu-card-head .no {font-size:14px; font-weight:700; opacity:.65; letter-spacing:.03em;}
.cu-card-head .title {font-size:21px; font-weight:800; line-height:1.25; margin:2px 0;}
.cu-card-head .meta {font-size:15px; opacity:.8;}
.cu-badge {display:inline-block; border-radius:999px; padding:5px 13px; font-size:15px; font-weight:800;
  color:#fff; background:var(--accent); white-space:nowrap;}
.cu-status {display:inline-block; border-radius:999px; padding:3px 10px; font-size:13px; font-weight:700;
  background:rgba(127,127,127,.15); margin-left:6px;}
.cu-ai {border-left:4px solid #9B51E0; background:rgba(155,81,224,.08); border-radius:0 10px 10px 0;
  padding:10px 14px; margin:2px 0 10px; font-size:16px; line-height:1.55;}
.cu-ai .lbl {font-size:13px; font-weight:800; letter-spacing:.06em; color:#9B51E0; text-transform:uppercase;}
.cu-facts {display:flex; gap:8px; flex-wrap:wrap; margin:6px 0 8px;}
.cu-fact {background:rgba(127,127,127,.08); border:1px solid rgba(127,127,127,.18); border-radius:10px;
  padding:6px 10px; font-size:15px;} .cu-fact b {font-size:17px;}
.cu-rule {font-size:15px; padding:4px 0; border-top:1px solid rgba(127,127,127,.12);}
.cu-rule code {font-weight:800;}
.cu-wait {margin:4px 0 8px;} .cu-wait .t {display:flex; justify-content:space-between; gap:8px; flex-wrap:wrap; font-size:15px;}
.cu-bar {height:10px; background:rgba(127,127,127,.15); border-radius:999px; overflow:hidden; margin-top:4px;}
.cu-bar span {display:block; height:100%; border-radius:999px;}
.cu-doc {font-size:14px; background:rgba(47,128,237,.08); border:1px solid rgba(47,128,237,.3); border-radius:10px;
  padding:8px 12px; margin:6px 0;}
.cu-empty {border:1px dashed rgba(127,127,127,.35); border-radius:14px; padding:18px 20px; font-size:16px; line-height:1.7;}
.cu-explain {font-size:16px; line-height:1.6;} .cu-explain ul, .cu-explain ol {margin:4px 0 10px 20px;}
.stButton button, .stFormSubmitButton button {font-size:16px; font-weight:700; min-height:44px;}
</style>
"""

ui.setup(EID)
st.markdown(CSS, unsafe_allow_html=True)
user = ui.login(EID)
if not user:
    st.markdown("<div class='cu-hero'><div><div class='eyebrow'>Customs Authority · Bea Cukai</div>"
                "<h1>Meja petugas Bea Cukai</h1><p>Masuk lewat panel kiri. Ini login simulasi, cukup klik "
                "<b>Masuk</b>. Role <b>Customs Officer</b> yang memberi keputusan.</p></div></div>",
                unsafe_allow_html=True)
    st.stop()
refresh = ui.auto_refresh_toggle("rf_cu")
can_decide = user["role"] == OFFICER_ROLE


# ----------------------------------------------------------------------------- util
def esc(x) -> str:
    return html.escape(str(x)) if x is not None else "-"


def md(s: str) -> None:
    st.markdown(s, unsafe_allow_html=True)


def info_i(tip: str) -> str:
    return f"<span class='cu-i' title='{esc(tip)}'>ⓘ</span>"


def koma(x, nd: int = 1) -> str:
    return "-" if x is None else f"{x:,.{nd}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_jam(h) -> str:
    if h is None:
        return "-"
    menit = int(round(abs(h) * 60))
    j, m = divmod(menit, 60)
    if j and m:
        return f"{j} jam {m} menit"
    return f"{j} jam" if j else f"{m} menit"


def waktu(iso: str | None) -> str:
    """ISO-8601 +07:00 (format native Customs) -> 'dd/mm HH:MM WIB'."""
    if not iso:
        return "-"
    try:
        return f"{iso[8:10]}/{iso[5:7]} {iso[11:16]} WIB"
    except Exception:
        return str(iso)


def pct(x) -> str:
    return "-" if x is None else f"{x:.0%}"


def pct1(x) -> str:
    return "-" if x is None else f"{x:.1%}".replace(".", ",")


def api(method: str, path: str, body=None, role: str | None = None, quiet: bool = False):
    """Panggil API Customs; 4xx/5xx & server mati ditampilkan sebagai pesan jelas (sama seperti _cc_call di
    Control Center), tanpa traceback mentah."""
    try:
        r = requests.request(method, f"{api_url(EID)}{path}", json=body if method == "POST" else None,
                             headers=ui.headers(EID, role), timeout=30)
    except Exception:
        if not quiet:
            st.error(f"Server Customs tidak tersedia ({api_url(EID)}). Jalankan `python run_all.py`, lalu muat ulang.")
        return None
    if r.status_code >= 400:
        try:
            j = r.json()
            detail = j.get("detail", r.text) if isinstance(j, dict) else r.text
        except ValueError:
            detail = r.text
        if not quiet:
            st.error(f"Gagal memanggil customs {method} {path} → {r.status_code}: {str(detail)[:300]}")
        return None
    try:
        return r.json()
    except ValueError:
        if not quiet:
            st.error(f"Respons customs {path} bukan JSON: {r.text[:200]}")
        return None


def hint(tujuan: str, cara_baca: str) -> None:
    md(f"<div class='cu-hint'>{tujuan}<br><span class='muted'><b>Cara baca:</b> {cara_baca}</span></div>")


def banner(level: str, judul: str, detail: str = "") -> None:
    ic = {"ok": "✓", "warn": "!", "bad": "!"}[level]
    md(f"<div class='cu-banner {level}'><div class='ic'>{ic}</div><div><b>{judul}</b>"
       f"{'<br><span>' + detail + '</span>' if detail else ''}</div></div>")


def kpis(items: list[tuple]) -> None:
    """items = [(label, nilai, keterangan, tooltip, level)]"""
    cells = "".join(f"<div class='cu-kpi {lvl}'><div class='lbl'>{esc(lbl)}{info_i(tip)}</div>"
                    f"<div class='val'>{esc(val)}</div><div class='sub'>{esc(sub)}</div></div>"
                    for lbl, val, sub, tip, lvl in items)
    md(f"<div class='cu-kpis'>{cells}</div>")


def kosong(apa: str) -> None:
    md(f"<div class='cu-empty'><b>{apa}</b><br>Deklarasi masuk setelah ada skenario di simulasi:<br>"
       f"1. Buka <a href='{dash_url('control_center')}' target='_blank'>Control Center</a>, tab "
       f"<b>Skenario &amp; Lingkungan</b>.<br>2. Matikan <b>Keputusan Bea Cukai otomatis</b> agar petugas yang "
       f"memutuskan, pilih <b>S0 – Kondisi normal</b>, klik <b>Reset &amp; jalankan skenario</b>.<br>"
       f"3. Kembali ke halaman ini.</div>")


# ----------------------------------------------------------------------------- header + sidebar
cfg = api("GET", "/admin/config", quiet=True) or {}
with st.sidebar:
    st.markdown("**Mode petugas**")
    auto = st.toggle("Proxy petugas tersimulasi (auto_officer)", value=bool(cfg.get("auto_officer")),
                     disabled=not can_decide,
                     help="Hanya Customs Officer. Jika aktif, keputusan dicatat sebagai keputusan manusia TERSIMULASI "
                          "(untuk evaluasi KPI). AI tetap tidak pernah menyetujui sendiri.")
    if cfg and auto != bool(cfg.get("auto_officer")) and can_decide:
        if api("POST", "/admin/config", {"auto_officer": auto}) is not None:
            st.rerun()

mode = "Proxy tersimulasi" if cfg.get("auto_officer") else "Petugas manusia"
md(f"<div class='cu-hero'><div><div class='eyebrow'>Customs Authority · Meja petugas Bea Cukai</div>"
   f"<h1>AI merekomendasikan, petugas memutuskan</h1>"
   f"<p>Setiap deklarasi impor dinilai risikonya oleh AI. Rilis (SPPB), tahan, dan tolak hanya bisa dilakukan "
   f"petugas.</p></div>"
   f"<div class='cu-chips'><span class='cu-chip'>🕒 Waktu simulasi {ui.clock(cfg.get('sim_time_h'))} WIB</span>"
   f"<span class='cu-chip'>✋ Mode: {mode}</span><span class='cu-chip'>👤 {esc(user['role'])}</span></div></div>")

if not cfg and api("GET", "/health", quiet=True) is None:  # satu pesan jelas, bukan error berulang di tiap tab
    banner("bad", f"Server Customs (port 8005) tidak menjawab di {api_url(EID)}.",
           "Jalankan <code>python run_all.py</code> (atau cek <code>logs/api_customs.log</code>), lalu muat ulang "
           "halaman ini.")
    st.stop()

st.link_button("✨ Buka dashboard web petugas (baru)", f"{api_url(EID)}/ui/", type="primary",
               help="Versi web app dengan cek silang dokumen, tenggat kapal, counterfactual, dan belajar dari petugas. "
                    "Memakai API & agen yang sama.")

tabs = st.tabs(["✋ Antrian Petugas", "🗂️ Riwayat Keputusan", "📋 Deklarasi", "🧠 Model Risiko", "📜 Aturan Kebijakan",
                "🤖 Agen & Pesan", "🔎 Data Explorer", "🔒 Audit & Governance"])


# ----------------------------------------------------------------------------- 1. Antrian petugas
def wait_html(d: dict) -> str:
    w, t = d.get("wait_h"), d.get("target_h")
    if w is None or not t:
        return ""
    ratio = min(w / t, 1.0)
    over = w > t
    color = "#E5484D" if over else ("#E8A33D" if ratio >= 0.7 else "#22A06B")
    label = "melewati target" if over else "dalam target"
    return (f"<div class='cu-wait'><div class='t'><span>Menunggu <b>{fmt_jam(w)}</b> dari target "
            f"<b>{fmt_jam(t)}</b>{info_i(ISTILAH['tunggu'])}</span><span style='color:{color};font-weight:700'>"
            f"{label}</span></div><div class='cu-bar'><span style='width:{max(ratio, 0.02) * 100:.0f}%;"
            f"background:{color}'></span></div></div>")


def explanation_html(d: dict) -> str:
    e = d.get("explanation") or {}
    if not e:
        return "<div class='cu-ai'><span class='lbl'>Penjelasan AI</span><br>Belum ada penilaian risiko.</div>"
    facts = (f"<div class='cu-facts'>"
             f"<span class='cu-fact'>Skor anomali <b>{koma(e.get('anomaly_score'), 3)}</b> · persentil "
             f"<b>{pct(e.get('anomaly_percentile'))}</b>{info_i(ISTILAH['anomali'])}</span>"
             f"<span class='cu-fact'>Nilai barang <b>{koma(e.get('value_pct_of_reference'), 0)}%</b> dari harga "
             f"referensi{info_i(ISTILAH['nilai'])}</span></div>")
    rules = "".join(f"<div class='cu-rule'><code>{esc(r.split(' ', 1)[0])}</code> {esc(r.split(' ', 1)[1])}</div>"
                    for r in e.get("rules_fired", []))
    rules = rules or "<div class='cu-rule'>Tidak ada aturan risiko P1–P9 yang terpicu.</div>"
    return (f"<div class='cu-ai'><span class='lbl'>Penjelasan AI (rekomendasi, bukan keputusan)</span><br>"
            f"{esc(e.get('summary'))}{facts}{rules}</div>")


def decision_form(d: dict) -> None:
    no = d["declaration_no"]
    rec = d.get("recommended_lane") or "GREEN"
    lanes = ["GREEN", "YELLOW", "RED"]
    with st.form(f"f_{no}", border=False):
        lane = st.selectbox("Jalur final", lanes, index=lanes.index(rec), key=f"l_{no}",
                            format_func=lambda x: f"{LANE_ICON[x]} {LANE[x]} – {LANE_MEANING[x]}",
                            disabled=not can_decide)
        notes = st.text_area("Catatan / alasan petugas", key=f"n_{no}", height=80, disabled=not can_decide,
                             placeholder="Wajib untuk Tahan / Tolak, dan untuk Setujui jalur MERAH")
        confirm = st.checkbox("Saya sudah memeriksa fisik barang dan menyetujui rilis jalur MERAH" if rec == "RED"
                              else "Konfirmasi rilis MERAH (hanya bila jalur final diubah ke MERAH)", key=f"c_{no}",
                              disabled=not can_decide,
                              help="Konfirmasi tambahan, wajib bila deklarasi MERAH (rekomendasi AI atau jalur final).")
        b1, b2, b3 = st.columns(3)
        clicked = None
        if b1.form_submit_button("✅ Setujui", disabled=not can_decide, width="stretch", type="primary"):
            clicked = "APPROVE"
        if b2.form_submit_button("⏸️ Tahan", disabled=not can_decide, width="stretch"):
            clicked = "HOLD"
        if b3.form_submit_button("⛔ Tolak", disabled=not can_decide, width="stretch"):
            clicked = "REJECT"
    if not clicked:
        return
    red = "RED" in (lane, rec)
    if clicked in ("HOLD", "REJECT") and not notes.strip():
        st.warning(f"Isi alasan dulu sebelum memilih {DECISION[clicked]}.")
        return
    if clicked == "APPROVE" and red and (not notes.strip() or not confirm):
        st.warning("Menyetujui jalur MERAH butuh catatan hasil pemeriksaan **dan** centang konfirmasi.")
        return
    res = api("POST", "/customs/api/officer/decisions",
              {"declaration_no": no, "decision": clicked, "officer": user["name"], "final_lane": lane,
               "notes": notes, "confirm_red": bool(confirm and red)}, role=user["role"])
    if res:
        ikut = "mengikuti AI" if res.get("followed_ai") else "override AI"
        rel = f" · rilis {ui.clock(res.get('release_h'))}" if res.get("release_h") is not None else ""
        st.toast(f"{DECISION[clicked]} {d['shipment_ref']} ({ikut}){rel}", icon="✅")
        st.rerun()


def queue_card(d: dict) -> None:
    rec = d.get("recommended_lane") or "GREEN"
    accent = LANE_COLOR.get(rec, "#888")
    badge = "AI: TAHAN" if d["status"] == "HOLD_RECOMMENDED" else f"AI: {LANE[rec]}"
    with st.container(border=True):
        md(f"<div class='cu-card-head' style='--accent:{accent}'><div>"
           f"<div class='no'>{esc(d['declaration_no'])} · {esc(d['shipment_ref'])}"
           f"<span class='cu-status'>{esc(STATUS.get(d['status'], d['status']))}</span></div>"
           f"<div class='title'>{esc(d['importer'])}</div>"
           f"<div class='meta'>HS {esc(d['hs_code'])} {esc(d['description'])} · asal {esc(d['origin_country'])} · "
           f"USD {koma(d['customs_value_usd'], 0)} · {koma(d['gross_weight_kg'], 0)} kg · {d['containers']} kontainer · "
           f"kapal {esc(d['vessel_id'])}</div></div>"
           f"<span class='cu-badge'>{LANE_ICON.get(rec, '')} {badge}</span></div>")
        c1, c2 = st.columns([3, 2], gap="large")
        with c1:
            md(explanation_html(d) + wait_html(d))
            e = d.get("explanation") or {}
            if e.get("verification"):
                with st.expander("Verifikasi manifest kapal (verification_agent)"):
                    for v in e["verification"]:
                        st.markdown(f"- {v}")
            for r in d.get("document_requests") or []:
                docs = ", ".join(x["document"] for x in r["documents"])
                md(f"<div class='cu-doc'>📨 Dokumen diminta ke ImportExport: <b>{esc(docs)}</b> · oleh "
                   f"{esc(r['requested_by'])} · {waktu(r['requested_at'])}</div>")
            if can_decide and {"P1", "P7"} & set(e.get("rule_ids") or []):
                if st.button("📨 Minta dokumen ke ImportExport", key=f"req_{d['declaration_no']}"):
                    res = api("POST", "/customs/api/officer/request-documents",
                              {"declaration_no": d["declaration_no"], "officer": user["name"]}, role=user["role"])
                    if res:
                        st.toast(f"Permintaan dokumen terkirim ({res.get('message_id')})", icon="📨")
                        st.rerun()
        with c2:
            decision_form(d)


@st.fragment(run_every=refresh)
def queue():
    hint("Deklarasi yang menunggu keputusan Anda. AI sudah menilai risikonya dan menjelaskan alasannya; "
         "keputusan Setujui / Tahan / Tolak tetap di tangan petugas.",
         "kartu diurutkan dari risiko tertinggi (<b style='color:#E5484D'>MERAH</b> → "
         "<b style='color:#E8A33D'>KUNING</b> → <b style='color:#22A06B'>HIJAU</b>), lalu yang paling lama menunggu. "
         "Garis waktu di kartu = lama menunggu dibanding target jalurnya. Arahkan kursor ke ⓘ untuk arti angka.")
    k = api("GET", "/customs/api/shared/kpi")
    ok = api("GET", "/customs/api/officer/kpi", quiet=True) or {}
    q = api("GET", "/customs/api/review-queue")
    if not k or q is None:
        return
    lk = k["local_kpi"]
    viol = lk["released_without_human_approval"]
    kpis([("Deklarasi", lk["declarations"], "masuk hari ini", "Semua deklarasi impor yang diterima.", ""),
          ("Menunggu petugas", lk["awaiting_officer"], f"{ok.get('queue_over_target', 0)} melewati target",
           ISTILAH["tunggu"], "bad" if ok.get("queue_over_target") else ""),
          ("Dirilis (SPPB)", lk["released"], "sudah boleh keluar", "Deklarasi yang disetujui petugas.", ""),
          ("Ditahan", lk["on_hold"], "menunggu pemeriksaan", "Deklarasi berstatus HOLD.", ""),
          ("Mengikuti AI", pct(ok.get("followed_ai_share")), f"{ok.get('overrides', 0)} override",
           ISTILAH["ikut_ai"], ""),
          ("Rilis tanpa persetujuan manusia", viol, "wajib 0", ISTILAH["tanpa_manusia"], "bad" if viol else "ok")])
    if viol:
        banner("bad", f"{viol} deklarasi dirilis tanpa persetujuan petugas!", "Periksa log audit segera.")
    if not can_decide:
        banner("warn", f"Role {esc(user['role'])} hanya dapat melihat.", "Keputusan hanya oleh Customs Officer.")
    if q.get("auto_officer"):
        banner("warn", "Mode proxy petugas tersimulasi sedang aktif.",
               "Deklarasi baru langsung diputuskan proxy (dicatat sebagai manusia TERSIMULASI). Matikan di panel kiri "
               "agar Anda yang memutuskan.")
    items = sorted(q["queue"], key=lambda d: (0 if d["status"] == "HOLD_RECOMMENDED" else 1,
                                              RISK_ORDER.get(d.get("recommended_lane"), 3), -(d.get("wait_h") or 0)))
    if not items:
        banner("ok", "Tidak ada deklarasi yang menunggu keputusan.")
        if not lk["declarations"]:
            kosong("Belum ada deklarasi.")
        return
    for d in items:
        queue_card(d)


with tabs[0]:
    queue()


# ----------------------------------------------------------------------------- 2. Riwayat keputusan
with tabs[1]:
    hint("Semua keputusan petugas, berdampingan dengan rekomendasi AI saat itu.",
         "kolom <b>AI vs petugas</b> menunjukkan apakah petugas mengikuti atau mengoreksi (override) AI. "
         "<b>Tersimulasi</b> = proxy petugas untuk evaluasi KPI (auto_officer), bukan manusia sungguhan.")
    log = api("GET", "/customs/api/officer/decisions")
    if log is not None:
        ds = api("GET", "/customs/api/declarations", quiet=True) or {}
        ok = api("GET", "/customs/api/officer/kpi", quiet=True) or {}
        avg = ok.get("avg_wait_h_by_lane") or {}
        kpis([("Keputusan", ok.get("decisions", 0), "total", "Semua keputusan petugas (nyata + tersimulasi).", ""),
              ("Mengikuti AI", pct(ok.get("followed_ai_share")), "semua keputusan", ISTILAH["ikut_ai"], ""),
              ("Mengikuti AI (manusia nyata)", pct(ok.get("followed_ai_share_real_human")), "tanpa proxy",
               "Hanya keputusan petugas sungguhan.", ""),
              ("Diputuskan dalam target", pct(ok.get("decided_within_target_share")), "waktu tunggu ≤ target jalur",
               ISTILAH["tunggu"], ""),
              ("Rata-rata tunggu", " · ".join(f"{LANE[k]} {fmt_jam(v)}" for k, v in avg.items()) or "-",
               "per jalur rekomendasi AI", ISTILAH["tunggu"], "sm")])
        ref = {d["declaration_no"]: d for d in ds.get("declarations", [])}
        rows = []
        for x in log["decisions"]:
            f = x.get("followed_ai")
            rows.append({"Waktu": waktu(x["decided_at"]), "No. aju": x["declaration_no"],
                         "Shipment": ref.get(x["declaration_no"], {}).get("shipment_ref", "-"),
                         "Keputusan": DECISION.get(x["decision"], x["decision"]),
                         "Jalur final": LANE.get(x["final_lane"], x["final_lane"]),
                         "Rekomendasi AI": x.get("ai_recommendation") or "-",
                         "AI vs petugas": "-" if f is None else ("Mengikuti AI" if f else "Override AI"),
                         "Tunggu": fmt_jam(x.get("wait_h")),
                         "Petugas": x["officer"], "Jenis": "Tersimulasi" if x["is_simulated_human"] else "Manusia nyata",
                         "Catatan": x["notes"]})
        df = pd.DataFrame(rows)
        if df.empty:
            md("<div class='cu-empty'>Belum ada keputusan petugas.</div>")
        else:
            c = st.columns(4)
            f_lane = c[0].multiselect("Jalur final", list(LANE.values()), key="h_lane", placeholder="Semua")
            f_dec = c[1].multiselect("Keputusan", list(DECISION.values()), key="h_dec", placeholder="Semua")
            f_ai = c[2].multiselect("AI vs petugas", ["Mengikuti AI", "Override AI"], key="h_ai", placeholder="Semua")
            f_kind = c[3].multiselect("Jenis", ["Manusia nyata", "Tersimulasi"], key="h_kind", placeholder="Semua")
            for col, val in (("Jalur final", f_lane), ("Keputusan", f_dec), ("AI vs petugas", f_ai), ("Jenis", f_kind)):
                if val:
                    df = df[df[col].isin(val)]
            st.caption(f"{len(df)} dari {len(rows)} keputusan")
            st.dataframe(df, hide_index=True, width="stretch")


# ----------------------------------------------------------------------------- 3. Deklarasi
with tabs[2]:
    hint("Semua deklarasi impor beserta rekomendasi AI, jalur final dari petugas, dan status rilis.",
         "<b>Rekomendasi AI</b> bisa berbeda dari <b>Jalur final</b> bila petugas mengoreksi AI.")
    ds = api("GET", "/customs/api/declarations")
    if ds and ds["declarations"]:
        st.dataframe(pd.DataFrame([{
            "No. aju": d["declaration_no"], "Shipment": d["shipment_ref"], "Importir": d["importer"],
            "HS": d["hs_code"], "Asal": d["origin_country"], "Nilai USD": d["customs_value_usd"],
            "Nilai % referensi": (d.get("explanation") or {}).get("value_pct_of_reference"),
            "Rekomendasi AI": f"{LANE_ICON.get(d['recommended_lane'], '')} {LANE.get(d['recommended_lane'], '-')}",
            "Jalur final": f"{LANE_ICON.get(d['final_lane'], '')} {LANE.get(d['final_lane'], '-')}",
            "Status": STATUS.get(d["status"], d["status"]), "Diajukan": waktu(d["submitted_at"]), "Rilis": waktu(d["release_at"]),
            "Cocok manifest": "✅" if d["manifest_match"] else "❌"} for d in ds["declarations"]]),
            hide_index=True, width="stretch")
    elif ds is not None:
        kosong("Belum ada deklarasi.")


# ----------------------------------------------------------------------------- 4. Model risiko
with tabs[3]:
    hint("Bagaimana AI menilai risiko: model Isolation Forest mencari deklarasi yang 'tidak biasa', lalu aturan "
         "kebijakan P1–P9 menerjemahkannya menjadi jalur HIJAU / KUNING / MERAH.",
         "angka di bawah diukur pada 3.000 deklarasi historis sintetis. Arahkan kursor ke ⓘ untuk artinya.")
    m = api("GET", "/customs/api/risk-model")
    if m:
        kpis([("ROC-AUC skor anomali", koma(m["roc_auc_anomaly_score"], 3), "0,5 acak · 1,0 sempurna", ISTILAH["roc"], ""),
              ("Recall flag (K+M)", pct1(m["flag_recall"]), "pelanggaran yang tertangkap", ISTILAH["recall"], ""),
              ("Precision flag", pct1(m["flag_precision"]), "flag yang tepat", ISTILAH["precision"], ""),
              ("Precision jalur merah", pct1(m["red_precision"]), "MERAH yang tepat", ISTILAH["red_precision"], ""),
              ("Pelanggaran historis", pct1(m["violation_rate"]), "dasar perbandingan",
               ISTILAH["violation"], "")])
        share = m.get("lane_share") or {}
        st.caption(f"{m['model']} · {m['n_history']} deklarasi historis sintetis · distribusi jalur: "
                   + " · ".join(f"{LANE.get(k, k)} {v:.0%}" for k, v in share.items()))
    with st.expander("Penjelasan sederhana: cara AI menentukan jalur", expanded=False):
        md("<div class='cu-explain'><ol>"
           "<li><b>Bandingkan dengan sejarah.</b> Model membandingkan deklarasi dengan ribuan deklarasi lama: nilai per "
           "kg, risiko negara asal, rekam jejak importir, konsistensi dokumen, berat per kontainer, izin lartas.</li>"
           "<li><b>Skor anomali.</b> Makin aneh polanya, makin tinggi skornya (persentil 97% = lebih aneh dari 97% "
           "deklarasi lama).</li>"
           "<li><b>Aturan kebijakan.</b> Skor dan data deklarasi dicek ke aturan P1–P9 (lihat tab Aturan Kebijakan). "
           "Satu aturan MERAH saja sudah cukup untuk jalur MERAH.</li>"
           "<li><b>Rekomendasi ke petugas.</b> AI hanya mengusulkan jalur + alasannya. Petugas yang memutuskan.</li>"
           "</ol></div>")
    st.markdown("#### Coba sendiri (what-if)")
    st.caption("Ubah data deklarasi khayalan di bawah dan lihat rekomendasi AI berubah. Tidak menyimpan apa pun.")
    c1, c2, c3 = st.columns(3)
    body = {"hs_code": c1.selectbox("Kode HS", ["8517.13", "8542.31", "2915.12", "7208.51", "5208.52", "8483.40"]),
            "origin_country": c1.selectbox("Negara asal", ["China", "India", "Vietnam", "Japan", "South Korea", "UAE"]),
            "gross_weight_kg": c2.number_input("Berat kotor (kg)", 1000, 300000, 16000),
            "customs_value_usd": c2.number_input("Nilai pabean (USD)", 1000, 5_000_000, 210000),
            "containers": c3.number_input("Kontainer", 1, 20, 4), "has_permit": c3.checkbox("Ada izin impor", True),
            "doc_consistency": c3.slider("Konsistensi dokumen", 0.5, 1.0, 1.0,
                                         help="1,0 = semua dokumen saling cocok; < 0,90 memicu aturan P7."),
            "importer_score": 0.85}
    r = api("POST", "/customs/api/risk/what-if", body)
    if r:
        lane = r["recommended_lane"]
        f = r.get("features", {})
        lvl = {"GREEN": "ok", "YELLOW": "warn", "RED": "bad"}[lane]
        banner(lvl, f"Rekomendasi AI: {LANE_ICON[lane]} jalur {LANE[lane]} – {LANE_MEANING[lane]}",
               f"Skor anomali {r['anomaly_score']} (persentil {pct(r['anomaly_percentile'])}) · nilai barang "
               f"{koma(f.get('value_ratio', 0) * 100, 0)}% dari harga referensi.")
        md("<div class='cu-explain'><b>Aturan yang terpicu:</b><ul>"
           + "".join(f"<li>{esc(h)}</li>" for h in r["rule_hits"]) + "</ul></div>")
        with st.expander("Fitur yang dihitung model (teknis)"):
            st.json(f, expanded=False)


# ----------------------------------------------------------------------------- 5. Aturan kebijakan
with tabs[4]:
    hint("Aturan P1–P9 yang menerjemahkan skor AI menjadi jalur, dan nota intelijen yang sedang aktif.",
         "aturan MERAH dicek lebih dulu; bila tidak ada, aturan KUNING; bila tidak ada sama sekali → HIJAU.")
    pr = api("GET", "/customs/api/policy-rules")
    if pr:
        st.dataframe(pd.DataFrame([{"Aturan": x["id"], "Jalur": f"{LANE_ICON[x['lane']]} {LANE[x['lane']]}",
                                    "Isi aturan": x["rule"]} for x in pr["rules"]]), hide_index=True, width="stretch")
        lh = pr["lane_hours"]
        st.markdown("**Target waktu layanan per jalur:** " + " · ".join(
            f"{LANE_ICON[k]} {LANE[k]} {fmt_jam(v)}" for k, v in lh.items()) + f"  \n⚠️ {pr['note']}")
    intel = api("GET", "/customs/api/intel")
    if intel and intel["alerts"]:
        st.markdown("**Nota hasil intelijen aktif (rahasia, tidak dibagikan)**")
        st.dataframe(pd.DataFrame(intel["alerts"]), hide_index=True, width="stretch")


# ----------------------------------------------------------------------------- 6. Agen & pesan
with tabs[5]:
    hint("Agen AI Customs dan pesan A2A dengan perusahaan lain.",
         "<code>verification_agent</code> mengirim <b>REQUEST document_request</b> ke ImportExport bila dokumen "
         "deklarasi kurang; <code>risk_agent</code> mengirim <b>INFORM customs_release</b> setelah petugas memutuskan.")
    ui.agents_panel(EID)
    reqs = api("GET", "/customs/api/document-requests", quiet=True)
    if reqs and reqs["requests"]:
        st.markdown("#### Permintaan dokumen ke ImportExport")
        st.dataframe(pd.DataFrame([{"Waktu": waktu(x["requested_at"]), "No. aju": x["declaration_no"],
                                    "Shipment": x["shipment_ref"],
                                    "Dokumen": ", ".join(d["document"] for d in x["documents"]),
                                    "Alasan": "; ".join(d["reason"] for d in x["documents"]),
                                    "Oleh": x["requested_by"], "Pesan": x["message_id"]} for x in reqs["requests"]]),
                     hide_index=True, width="stretch")
    st.markdown("#### Pesan A2A yang melibatkan Customs")
    ui.messages_panel(EID)


# ----------------------------------------------------------------------------- 7. Data explorer
with tabs[6]:
    ui.explorer(EID, {"Deklarasi": ("/customs/api/declarations", "json"), "Antrian review": ("/customs/api/review-queue", "json"),
                      "Keputusan petugas": ("/customs/api/officer/decisions", "json"),
                      "KPI meja petugas": ("/customs/api/officer/kpi", "json"),
                      "Permintaan dokumen": ("/customs/api/document-requests", "json"),
                      "Manifest (BC 1.1)": ("/customs/api/manifests", "json"),
                      "Status deklarasi (shared)": ("/customs/api/shared/declaration-status", "json"),
                      "KPI (shared)": ("/customs/api/shared/kpi", "json"),
                      "Agent card (A2A)": ("/.well-known/agent-card.json", "json")})


# ----------------------------------------------------------------------------- 8. Audit & governance
with tabs[7]:
    hint("Aturan tata kelola Customs dan jejak audit yang tidak bisa diubah diam-diam (hash-chain).",
         "entri <code>OFFICER_*</code> memuat rekomendasi AI, keputusan petugas, dan apakah petugas mengikuti atau "
         "mengoreksi AI. Pilih nomor entri untuk melihat detailnya.")
    ui.governance_panel(EID)
    st.divider()
    ui.audit_panel(EID)
