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

# ============================================================================ design system bersama
# Satu gaya untuk semua dashboard, diturunkan dari web app petugas Customs (enterprises/customs/web/style.css).
# Panduan pemakaian: docs/STANDAR_UI.md. Warna tema dasar ada di .streamlit/config.toml.
TONES = {  # nama nada -> (warna utama, latar lembut)
    "red": ("#e5484d", "#fdecec"), "yellow": ("#b7791f", "#fdf3e2"), "green": ("#1f9d63", "#e7f6ee"),
    "blue": ("#2563eb", "#e8effd"), "violet": ("#7c3aed", "#f1ebfd"), "gray": ("#4b5058", "#f1f2f4"),
    "orange": ("#ea7a2e", "#fdeee2"),
}
TONE_ALIAS = {"ok": "green", "warn": "yellow", "bad": "red", "info": "blue", "ai": "violet", "": "gray",
              "GREEN": "green", "YELLOW": "yellow", "RED": "red", "HIJAU": "green", "KUNING": "yellow", "MERAH": "red"}
STRIPE = {"red": "#e5484d", "yellow": "#e8a33d", "green": "#1f9d63", "blue": "#2563eb", "violet": "#7c3aed",
          "gray": "#c3c7cd", "orange": "#ea7a2e"}


def tone(t: str | None) -> str:
    t = t or ""
    return t if t in TONES else TONE_ALIAS.get(t, "gray")


DS_CSS = """<style>
:root {--ds-bg:#eef0f2; --ds-panel:#fff; --ds-ink:#111418; --ds-muted:#6b7280; --ds-line:#e6e8eb; --ds-soft:#f6f7f8;
  --ds-red:#e5484d; --ds-yellow:#e8a33d; --ds-green:#1f9d63; --ds-blue:#2563eb; --ds-violet:#7c3aed; --ds-r:14px;}
html, body, .stApp, .stMarkdown, button, input, textarea, select {
  font-family:"Inter","Segoe UI",system-ui,-apple-system,Roboto,Helvetica,Arial,sans-serif !important;}
/* ruang kerja: latar abu-abu, panel putih membulat (seperti web app Customs) */
.stApp {background:var(--ds-bg);}
[data-testid="stHeader"] {background:transparent;}
[data-testid="stAppDeployButton"] {display:none;}
[data-testid="stMain"] .block-container {background:var(--ds-panel); border-radius:18px; max-width:1320px;
  margin:14px auto 24px; padding:0 2rem 3rem; box-shadow:0 1px 2px rgba(0,0,0,.03);}
[data-testid="stSidebar"] > div:first-child {background:linear-gradient(180deg,#000 0%,#0b0b0c 70%,#1b1c1f 100%);}
[data-testid="stSidebar"] a {color:#d5d6d9 !important;}
[data-testid="stSidebar"] [data-testid^="stBaseButton-primary"], [data-testid="stSidebar"] button[kind^="primary"] {
  background:#fff !important; border-color:#fff !important; color:#000 !important; font-weight:700; width:100%;}
[data-testid="stSidebar"] [data-testid^="stBaseButton-primary"] p, [data-testid="stSidebar"] button[kind^="primary"] p {color:#000 !important;}
/* tab = chip (Semua / MERAH / ...) di web app Customs */
/* Streamlit >= 1.5x memakai react-aria (role="tab"); selektor data-baseweb dipertahankan untuk versi lama */
.stTabs [role="tablist"], .stTabs [data-baseweb="tab-list"] {gap:8px; border-bottom:0; flex-wrap:wrap; margin-bottom:6px;}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {display:none;}
.stTabs [role="tab"], .stTabs [data-baseweb="tab"] {border:1px solid #d9dce0; border-radius:10px; padding:8px 16px;
  background:#fff; height:auto;}
.stTabs [role="tab"] p, .stTabs [data-baseweb="tab"] p {font-size:15px; color:#3a3f47;}
.stTabs [aria-selected="true"] {border:1.5px solid #111;}
.stTabs [aria-selected="true"] p {color:#111; font-weight:600;}
/* elemen bawaan Streamlit */
div[data-testid="stMetric"] {border:1px solid var(--ds-line); border-radius:12px; padding:14px 16px; background:#fff;}
div[data-testid="stMetric"] label p {font-size:14px; color:var(--ds-muted);}
div[data-testid="stMetricValue"] {font-size:26px; font-weight:700;}
[data-testid="stExpander"] details {border:1px solid var(--ds-line); border-radius:var(--ds-r); background:#fff;}
[data-testid="stExpander"] summary p {font-weight:600;}
[data-testid="stVerticalBlockBorderWrapper"] {border-radius:var(--ds-r);}
[data-testid="stDataFrame"] {border:1px solid var(--ds-line); border-radius:12px; overflow:hidden;}
[data-testid="stMain"] button[kind="primary"], [data-testid="stMain"] [data-testid="stBaseButton-primary"],
[data-testid="stMain"] [data-testid="stBaseButton-primaryFormSubmit"] {background:#111; border-color:#111; color:#fff; font-weight:600;}
[data-testid="stMain"] [data-testid="stBaseButton-secondary"] {font-weight:600;}
[data-testid="stAlert"] {border-radius:12px;}
.pill {display:inline-block; padding:2px 9px; border-radius:6px; font-size:12.5px; margin-right:4px;
  background:var(--ds-soft); border:1px solid var(--ds-line);}

/* ---- komponen ds-* (dipanggil lewat fungsi di ui_common) ---- */
.ds-crumbs {display:flex; align-items:center; gap:10px; margin:0 -2rem 22px; padding:18px 2rem; min-height:62px;
  border-bottom:1px solid var(--ds-line); font-size:15.5px; flex-wrap:wrap;}
.ds-crumbs b {font-weight:600;} .ds-crumbs .sep {color:#b6bac0;} .ds-crumbs .cur {color:var(--ds-muted);}
.ds-crumbs .right {margin-left:auto; display:flex; gap:8px; flex-wrap:wrap; align-items:center;}
.ds-chip {display:inline-flex; align-items:center; gap:6px; border:1px solid var(--ds-line); background:var(--ds-soft);
  border-radius:999px; padding:4px 11px; font-size:13px; color:#3a3f47; white-space:nowrap;}
.ds-h1 {font-size:26px; font-weight:700; margin:0 0 4px; letter-spacing:-.01em; line-height:1.25;}
.ds-sub {color:var(--ds-muted); margin:0 0 18px; line-height:1.55; font-size:15.5px;}
.ds-hint {color:#4b5058; margin:2px 0 16px; line-height:1.55; font-size:15px;}
.ds-hint .how {display:block; color:var(--ds-muted); font-size:13.5px; margin-top:3px;}
.ds-section {display:flex; align-items:center; gap:10px; margin:22px 0 12px;}
.ds-section h3 {font-size:19px; font-weight:700; margin:0; padding:0;}
.ds-section .right {margin-left:auto; color:var(--ds-muted); font-size:13.5px;}
.ds-sum {display:grid; grid-template-columns:repeat(auto-fit,minmax(230px,1fr)); gap:14px; margin-bottom:20px;}
.ds-scard {position:relative; overflow:hidden; border:1px solid var(--ds-line); border-radius:var(--ds-r); padding:20px 22px;
  background:linear-gradient(110deg,#fff 55%,var(--tint) 100%); min-height:104px;}
.ds-scard .t {color:#3a3f47; font-size:15px;} .ds-scard .v {font-size:28px; font-weight:600; margin-top:4px; letter-spacing:-.01em;}
.ds-scard .s {color:var(--ds-muted); font-size:13px; margin-top:2px;}
.ds-scard .doc {position:absolute; right:18px; top:16px; width:62px; height:74px; border-radius:10px; background:var(--c); opacity:.88;}
.ds-scard .doc:before {content:""; position:absolute; right:0; top:0; width:22px; height:22px; border-radius:0 10px 0 10px; background:rgba(0,0,0,.18);}
.ds-scard .doc i {position:absolute; left:12px; bottom:14px; font-style:normal; color:#fff; font-weight:900; font-size:20px;}
.ds-insight {display:flex; gap:14px; align-items:flex-start; border:1px solid #ddd5fb; background:linear-gradient(110deg,#faf8ff,#f1ebfd);
  border-radius:var(--ds-r); padding:16px 20px; margin-bottom:20px; line-height:1.55; font-size:15.5px;}
.ds-insight .ic {width:34px; height:34px; border-radius:10px; background:var(--ds-violet); color:#fff; display:grid; place-items:center; flex:none; font-size:16px;}
.ds-lbl {font-size:12.5px; font-weight:800; letter-spacing:.06em; color:var(--ds-violet); text-transform:uppercase;}
.ds-ai {border-left:4px solid var(--ds-violet); background:#f1ebfd; border-radius:0 10px 10px 0; padding:12px 14px;
  line-height:1.55; margin:0 0 12px; font-size:15px;}
.ds-kpis {display:grid; grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); gap:12px; margin-bottom:20px;}
.ds-kpi {border:1px solid var(--ds-line); border-radius:12px; padding:14px 16px; background:#fff;}
.ds-kpi .k {font-size:14px; color:var(--ds-muted); display:flex; gap:6px; align-items:center;}
.ds-kpi .v {font-size:26px; font-weight:700; margin-top:2px; line-height:1.25;}
.ds-kpi .s {font-size:12.5px; color:var(--ds-muted);}
.ds-kpi.red .v {color:var(--ds-red);} .ds-kpi.green .v {color:var(--ds-green);} .ds-kpi.yellow .v {color:#b7791f;}
.ds-tip {display:inline-grid; place-items:center; width:17px; height:17px; border-radius:50%; background:#dfe2e6; color:#333;
  font-size:11px; font-weight:800; cursor:help;}
.ds-badge {display:inline-block; border-radius:6px; padding:2px 9px; font-size:12.5px; font-weight:800; letter-spacing:.02em;
  color:var(--c); background:var(--bg); white-space:nowrap; vertical-align:2px;}
.ds-tag {display:inline-block; background:var(--ds-soft); border:1px solid var(--ds-line); border-radius:6px; padding:0 7px;
  margin:0 4px 2px 0; font-size:13px; font-weight:700; color:#3a3f47;}
.ds-dot {display:inline-block; width:9px; height:9px; border-radius:50%; margin-right:7px; vertical-align:1px; background:var(--c);}
.ds-rows {display:flex; flex-direction:column; gap:14px; margin-bottom:16px;}
.ds-rcard {border:1px solid var(--ds-line); border-radius:var(--ds-r); background:#fff; position:relative; overflow:hidden;}
.ds-rcard:before {content:""; position:absolute; left:0; top:0; bottom:0; width:6px; background:var(--lane);}
.ds-rtop {display:grid; grid-template-columns:1fr minmax(220px,40%); gap:20px; align-items:center; padding:16px 22px 14px 28px;
  border-bottom:1px solid var(--ds-line);}
.ds-rtop.solo {grid-template-columns:1fr;}
.ds-rtitle {font-size:17px; font-weight:600; line-height:1.35;} .ds-rtitle .ds-badge {margin-left:8px;}
.ds-rbody {display:grid; grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); gap:16px; padding:13px 22px 15px 28px;}
.ds-kv .k {font-size:14px; color:#3a3f47; margin-bottom:3px;}
.ds-kv .v {font-size:15px; color:#5b616b;} .ds-kv .v.strong {color:#111; font-weight:600;}
.ds-kv .v small {display:block; font-size:12.5px; color:var(--ds-muted);}
.ds-prog .lab {display:flex; justify-content:space-between; font-size:13.5px; color:var(--ds-muted); margin-bottom:6px; gap:8px;}
.ds-track {height:9px; border-radius:999px; background:#e3e5e8; overflow:hidden;}
.ds-track span {display:block; height:100%; border-radius:999px;}
.ds-stepper {display:grid; gap:0; margin:14px 0 22px;}
.ds-step {position:relative; text-align:center; padding:0 6px;}
.ds-step:before {content:""; position:absolute; top:20px; left:-50%; width:100%; height:2px; background:#e1e3e6; z-index:0;}
.ds-step:first-child:before {display:none;} .ds-step.done:before, .ds-step.cur:before {background:#111;}
.ds-step .pill2 {position:relative; z-index:1; display:inline-flex; align-items:center; gap:8px; background:#fff; border:1px solid #d8dbdf;
  border-radius:12px; padding:8px 13px; font-size:13.5px; color:#444;}
.ds-step .num {width:22px; height:22px; border-radius:50%; background:#eceef0; display:grid; place-items:center; font-size:12px; font-weight:700;}
.ds-step.done .pill2 {border:1.5px solid #111; color:#111; font-weight:600;} .ds-step.done .num {background:#111; color:#fff;}
.ds-step.cur .pill2 {border:1.5px solid var(--ds-blue); color:var(--ds-blue); font-weight:600;}
.ds-step.cur .num {background:var(--ds-blue); color:#fff;}
.ds-step .when {font-size:12.5px; color:var(--ds-muted); margin-top:6px;}
.ds-step .det {font-size:12.5px; color:#5b616b; margin-top:2px; line-height:1.35;}
.ds-panel {border:1px solid var(--ds-line); border-radius:var(--ds-r); padding:18px 20px; background:#fff; margin-bottom:16px;}
.ds-panel .ph {display:flex; align-items:center; gap:10px; margin-bottom:12px;}
.ds-panel .ph h4 {font-size:17px; font-weight:700; margin:0; padding:0;}
.ds-panel .ph .src {margin-left:auto; font-size:12.5px; color:var(--ds-muted);}
.ds-banner {display:flex; gap:14px; align-items:center; border-radius:var(--ds-r); padding:14px 18px; margin:0 0 16px;
  background:var(--bg); border:1px solid color-mix(in srgb, var(--c) 30%, transparent); line-height:1.5;}
.ds-banner .ic {width:34px; height:34px; border-radius:10px; display:grid; place-items:center; font-weight:800; color:#fff;
  background:var(--c); flex:none;}
.ds-banner b {font-size:16px;} .ds-banner span {color:#4b5058; font-size:14.5px;}
.ds-empty {border:1px dashed #c9cdd3; border-radius:var(--ds-r); padding:20px 22px; color:#4b5058; line-height:1.7; font-size:15px;}
.ds-empty a {color:var(--ds-blue);}
.ds-meters {display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:14px; margin:6px 0 12px;}
.ds-meter {background:var(--ds-soft); border-radius:12px; padding:12px 14px;}
.ds-meter .k {font-size:13.5px; color:var(--ds-muted);} .ds-meter .v {font-size:24px; font-weight:700; margin:2px 0 8px;}
/* sidebar */
.ds-brand {display:flex; align-items:center; gap:10px; font-weight:800; letter-spacing:.02em; font-size:17px; color:#fff;
  padding:2px 2px 14px;}
.ds-brand .logo {width:30px; height:30px; border-radius:50%; display:grid; place-items:center; background:#fff; color:#000; font-size:15px;}
.ds-me {display:flex; align-items:center; gap:10px; background:#1d1e22; border-radius:12px; padding:10px 12px; margin:4px 0 8px;}
.ds-me .av {width:36px; height:36px; border-radius:50%; background:#fff; color:#000; display:grid; place-items:center;
  font-weight:800; font-size:13px; flex:none;}
.ds-me b {color:#fff; font-size:15px;} .ds-me small {display:block; color:#8a8d93; font-size:13px;}
.ds-side-lbl {color:#8a8d93; font-size:13.5px; margin:14px 2px 4px;}
@media (max-width:900px) {
  [data-testid="stMain"] .block-container {padding:0 1rem 2rem; margin:8px;}
  .ds-crumbs {margin:0 -1rem 18px; padding:14px 1rem;}
  .ds-rtop {grid-template-columns:1fr;} .ds-stepper {grid-template-columns:1fr !important; gap:10px;}
  .ds-step:before {display:none;}
}
</style>"""


def esc(x) -> str:
    """Escape teks data sebelum dimasukkan ke HTML komponen."""
    import html as _html
    return _html.escape(str(x)) if x is not None else "-"


def md(s: str) -> None:
    st.markdown(s, unsafe_allow_html=True)


def setup(eid: str) -> dict:
    m = META[eid]
    st.set_page_config(page_title=f"{m['short']} Dashboard", page_icon=m["icon"], layout="wide")
    md(DS_CSS)
    return m


def page_header(eid: str, title: str, subtitle: str = "", page: str = "", chips: list[str] | tuple = ()) -> None:
    """Breadcrumb + judul + subjudul (pola web app Customs). chips = teks pendek di kanan atas (waktu, mode, role)."""
    m = META[eid]
    right = "".join(f"<span class='ds-chip'>{c}</span>" for c in chips)
    cur = f"<span class='sep'>›</span><span class='cur'>{esc(page)}</span>" if page else ""
    md(f"<div class='ds-crumbs'><b>{m['icon']} {esc(m['name'])}</b>{cur}<span class='right'>{right}</span></div>"
       f"<div class='ds-h1'>{title}</div>" + (f"<p class='ds-sub'>{subtitle}</p>" if subtitle else ""))


def header(eid: str, user: dict | None = None, title: str | None = None, subtitle: str | None = None) -> None:
    """Header standar. Dashboard lama memanggil header(eid, user); judul & subjudul diambil dari config bila kosong."""
    m = META[eid]
    chips = [f"👤 {esc(user['role'])}"] if user else []
    page_header(eid, title or esc(m["name"]),
                subtitle if subtitle is not None else esc(m.get("tagline", "Message bus A2A · decision trace · KPI ekosistem")),
                chips=chips)


def hint(purpose: str, how: str = "") -> None:
    """Penjelasan 'halaman ini untuk apa' + 'cara baca' di bawah judul tab. Teks boleh berisi HTML sederhana."""
    md(f"<div class='ds-hint'>{purpose}" + (f"<span class='how'><b>Cara baca:</b> {how}</span>" if how else "") + "</div>")


def section(title: str, right: str = "") -> None:
    md(f"<div class='ds-section'><h3>{title}</h3>" + (f"<span class='right'>{right}</span>" if right else "") + "</div>")


def summary_cards(items: list[tuple]) -> None:
    """items = [(label, nilai, nada, simbol, keterangan?)] - kartu ringkasan besar di atas halaman."""
    out = []
    for it in items:
        label, value, t, glyph = it[:4]
        sub = it[4] if len(it) > 4 else ""
        c, bg = TONES[tone(t)]
        out.append(f"<div class='ds-scard' style='--tint:{bg};--c:{STRIPE[tone(t)]}'><div class='t'>{esc(label)}</div>"
                   f"<div class='v'>{value}</div>" + (f"<div class='s'>{sub}</div>" if sub else "")
                   + f"<div class='doc'><i>{glyph}</i></div></div>")
    md(f"<div class='ds-sum'>{''.join(out)}</div>")


def insight(text: str, label: str = "Ringkasan AI") -> None:
    md(f"<div class='ds-insight'><div class='ic'>✦</div><div><div class='ds-lbl'>{esc(label)}</div>{text}</div></div>")


def ai_box(text: str, label: str = "Rekomendasi AI, bukan keputusan") -> str:
    """Kotak ungu: saran AI. Mengembalikan HTML (gabungkan dengan md())."""
    return f"<div class='ds-ai'><div class='ds-lbl'>{esc(label)}</div>{text}</div>"


def kpis(items: list[tuple]) -> None:
    """items = [(label, nilai, keterangan, tooltip, nada)] - nada: '' | red | green | yellow (atau ok/warn/bad)."""
    cells = []
    for lbl, val, sub, tip, t in items:
        tipb = f"<span class='ds-tip' title='{esc(tip)}'>i</span>" if tip else ""
        cls = tone(t) if t else ""
        cells.append(f"<div class='ds-kpi {cls}'><div class='k'>{esc(lbl)} {tipb}</div><div class='v'>{esc(val)}</div>"
                     f"<div class='s'>{esc(sub)}</div></div>")
    md(f"<div class='ds-kpis'>{''.join(cells)}</div>")


def badge(text: str, t: str = "gray") -> str:
    c, bg = TONES[tone(t)]
    return f"<span class='ds-badge' style='--c:{c};--bg:{bg}'>{text}</span>"


def tag(text: str) -> str:
    return f"<span class='ds-tag'>{text}</span>"


def dot(t: str = "blue") -> str:
    return f"<span class='ds-dot' style='--c:{STRIPE[tone(t)]}'></span>"


def progress(left: str, right: str, pct: float, t: str = "blue") -> str:
    pct = max(0.0, min(100.0, pct))
    return (f"<div class='ds-prog'><div class='lab'><span>{left}</span><span>{right}</span></div>"
            f"<div class='ds-track'><span style='width:{pct:.1f}%;background:{STRIPE[tone(t)]}'></span></div></div>")


def row_card(title: str, fields: list[tuple], t: str = "gray", badge_html: str = "", right_html: str = "") -> str:
    """Kartu baris (pola antrian Customs): garis warna kiri, judul + badge, area kanan (mis. progress), lalu kolom k/v.
    fields = [(label, nilai_html, tebal?)]. Mengembalikan HTML; bungkus beberapa kartu dengan rows()."""
    kv = "".join(f"<div class='ds-kv'><div class='k'>{esc(f[0])}</div>"
                 f"<div class='v{' strong' if len(f) > 2 and f[2] else ''}'>{f[1]}</div></div>" for f in fields)
    top_cls = "ds-rtop" if right_html else "ds-rtop solo"
    return (f"<div class='ds-rcard' style='--lane:{STRIPE[tone(t)]}'><div class='{top_cls}'>"
            f"<div class='ds-rtitle'>{title}{badge_html}</div>{right_html}</div><div class='ds-rbody'>{kv}</div></div>")


def rows(cards: list[str]) -> None:
    md(f"<div class='ds-rows'>{''.join(cards)}</div>")


def stepper(steps: list[tuple], current: int) -> str:
    """steps = [(judul, waktu?, detail?)]; current = indeks tahap yang sedang berjalan (len(steps) = semua selesai)."""
    out = []
    for i, s in enumerate(steps):
        title, when, det = (list(s) + ["", ""])[:3]
        cls = "done" if i < current else ("cur" if i == current else "")
        num = "✓" if i < current else str(i + 1)
        out.append(f"<div class='ds-step {cls}'><div class='pill2'><span class='num'>{num}</span>{title}</div>"
                   + (f"<div class='when'>{when}</div>" if when else "") + (f"<div class='det'>{det}</div>" if det else "")
                   + "</div>")
    return f"<div class='ds-stepper' style='grid-template-columns:repeat({len(steps)},1fr)'>{''.join(out)}</div>"


def panel(title: str, body_html: str, src: str = "") -> str:
    return (f"<div class='ds-panel'><div class='ph'><h4>{title}</h4>"
            + (f"<span class='src'>{src}</span>" if src else "") + f"</div>{body_html}</div>")


def banner(t: str, title: str, detail: str = "") -> None:
    """Pesan status penting: nada ok/warn/bad (atau green/yellow/red/blue)."""
    tt = tone(t)
    c, bg = TONES[tt]
    ic = {"green": "✓", "blue": "i", "violet": "✦"}.get(tt, "!")
    md(f"<div class='ds-banner' style='--c:{STRIPE[tt]};--bg:{bg}'><div class='ic'>{ic}</div><div><b>{title}</b>"
       + (f"<br><span>{detail}</span>" if detail else "") + "</div></div>")


def empty(html_text: str) -> None:
    md(f"<div class='ds-empty'>{html_text}</div>")


def meters(items: list[tuple]) -> str:
    """items = [(label, nilai, persen 0-100, nada)] - meter kecil seperti 'Skor anomali' di Customs."""
    return "<div class='ds-meters'>" + "".join(
        f"<div class='ds-meter'><div class='k'>{esc(k)}</div><div class='v'>{v}</div>"
        f"<div class='ds-track'><span style='width:{max(0, min(100, p)):.0f}%;background:{STRIPE[tone(t)]}'></span></div></div>"
        for k, v, p, t in items) + "</div>"


def login(eid: str) -> dict | None:
    """Login & role simulasi (U_i). Tidak ada kredensial nyata.

    Tiap dashboard memakai satu role (lihat `roles` di common/config.py); dropdown peran hanya muncul bila role > 1.
    """
    m = META[eid]
    roles = m.get("roles") or ["Viewer"]
    key = f"user_{eid}"
    with st.sidebar:
        md(f"<div class='ds-brand'><span class='logo'>{m['icon']}</span>{esc(m['short']).upper()}</div>")
        if key not in st.session_state:
            with st.form(f"login_{eid}"):
                st.caption("Login simulasi (data & pengguna fiktif)")
                name = st.text_input("Nama pengguna", value=f"demo.{eid}")
                if len(roles) == 1:
                    role = roles[0]
                    st.text_input("Peran", value=role, disabled=True)
                else:
                    role = st.selectbox("Peran", roles)
                if st.form_submit_button("Masuk", type="primary"):
                    st.session_state[key] = {"name": name, "role": role}
                    st.rerun()
            return None
        user = st.session_state[key]
        if user.get("role") not in roles:  # sesi lama dengan role yang sudah dihapus
            user["role"] = roles[0]
        initials = "".join(p[0] for p in str(user["name"]).replace(".", " ").split()[:2]).upper() or "U"
        md(f"<div class='ds-me'><span class='av'>{esc(initials)}</span><div><b>{esc(user['name'])}</b>"
           f"<small>{esc(user['role'])}</small></div></div>")
        if st.button("Keluar", key=f"logout_{eid}"):
            del st.session_state[key]
            st.rerun()
        md("<div class='ds-side-lbl'>Tautan</div>")
        st.markdown(f"[🔗 Server API]({api_url(eid)}) · [Swagger]({api_url(eid)}/docs)  \n"
                    f"[🌐 Control Center]({dash_url('control_center')})")
        md("<div class='ds-side-lbl'>Pengaturan</div>")
        return user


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
          height: int = 330, now_h: float | None = None):
    d = df.copy()
    d["_start"] = h2dt(d[start])
    d["_end"] = h2dt(d[end])
    fig = px.timeline(d, x_start="_start", x_end="_end", y=y, color=color, text=text, title=title,
                      hover_data=[c for c in d.columns if not c.startswith("_")])
    fig.update_yaxes(autorange="reversed")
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
