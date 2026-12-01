"""Dashboard SmartPort Terminal (port 8502) - role tunggal: Port Planner.

Memakai design system bersama (docs/STANDAR_UI.md): satu tab menjawab satu pertanyaan, ringkasan dulu,
istilah teknis (MIP, U_SP, TEU, MITA) diterjemahkan, tabel mentah disimpan di expander / tab Untuk Teknisi.
Semua endpoint & payload sama seperti sebelumnya (refactor tampilan saja).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from dashboards import ui_common as ui  # noqa: E402
from common import timeutil as tu  # noqa: E402

EID = "smartport"
esc, md = ui.esc, ui.md

ISTILAH = {
    "usp": "Untung terminal = pendapatan jasa sandar & bongkar dikurangi biaya crane/lembur dan penalti (U_SP, juta Rp).",
    "util": "Persentase waktu dermaga terpakai untuk kapal dalam 24 jam. Makin tinggi = dermaga makin efisien.",
    "mip": "MIP (Mixed Integer Programming) = metode matematika untuk mencari jadwal sandar terbaik dari semua kemungkinan.",
    "teu": "TEU = satuan kontainer ukuran 20 kaki. Kapasitas lapangan penumpukan (yard) dihitung dalam TEU.",
    "mita": "MITA = importir jalur prioritas Bea Cukai; kontainernya langsung boleh keluar tanpa pemeriksaan.",
    "objective": "Nilai biaya total ekosistem menurut optimizer (makin kecil makin baik).",
}
STRATEGI = {"static": "Jadwal tetap", "local": "Atur sendiri", "collaborative": "Kerja sama ekosistem"}
PEMICU = {"eta_update": "perkiraan tiba kapal berubah", "crane_breakdown": "crane rusak",
          "document_status": "status dokumen kapal berubah", "deferred_trigger": "perubahan yang tertunda",
          "start_of_day": "penjadwalan awal hari", "initial": "penjadwalan awal hari"}
STATUS_SANDAR = {"SCHEDULED": ("Terjadwal", "ok"), "PENDING": ("Menunggu dokumen", "warn")}
STATUS_KONTAINER = {"CONFIRMED": ("Siap diambil", "ok"), "ESTIMATED": ("Perkiraan, tunggu Bea Cukai", "warn"),
                    "HOLD": ("Ditahan Bea Cukai", "bad")}
BEA_CUKAI = {"RELEASED": "Sudah dirilis", "RELEASED_MITA": "Dirilis (jalur prioritas MITA)", "HOLD": "Ditahan",
             "PENDING": "Belum diputuskan", "UNDER_REVIEW": "Sedang diperiksa"}
JALUR = {"GREEN": ("HIJAU", "ok"), "YELLOW": ("KUNING", "warn"), "RED": ("MERAH", "bad")}
DERMAGA = {"OPERATIONAL": ("Normal", "ok"), "EXTRA_GANG": ("Tambah regu lembur", "blue"),
           "DEGRADED": ("Crane terganggu", "bad")}

ui.setup(EID)
user = ui.login(EID)
if not user:
    ui.page_header(EID, "Dashboard terminal & dermaga",
                   "Masuk lewat panel kiri untuk mulai. Ini login simulasi, cukup klik <b>Masuk</b>.")
    st.stop()
refresh = ui.auto_refresh_toggle("rf_sp")


# ----------------------------------------------------------------------------- util
def koma(x, nd: int = 1) -> str:
    try:
        return f"{float(x):.{nd}f}".replace(".", ",")
    except (TypeError, ValueError):
        return "-"


def rp(jt) -> str:
    try:
        return f"Rp{float(jt):,.1f} jt".replace(",", "X").replace(".", ",").replace("X", ".")
    except (TypeError, ValueError):
        return "-"


def jam_lokal(s: str | None) -> str:
    """'2026-11-20 06:00' -> '06:00'."""
    return str(s)[-5:] if s else "-"


def lama(h) -> str:
    try:
        h = float(h)
    except (TypeError, ValueError):
        return "-"
    if h <= 0:
        return "tanpa menunggu"
    j, m = divmod(int(round(h * 60)), 60)
    return f"{j} jam {m} menit" if j and m else (f"{j} jam" if j else f"{m} menit")


def kosong(apa: str) -> None:
    ui.empty(f"<b>{apa}</b><br>Data muncul setelah simulasi berjalan: buka <b>Control Center</b> → "
             "<b>Skenario &amp; Lingkungan</b> → pilih skenario (mis. <b>S1 – Cuaca buruk</b>) → "
             "<b>Reset &amp; jalankan skenario</b>.")


def plan_df(rows):
    return pd.DataFrame([{"Kapal": r["vessel_id"], "Nama": r.get("vessel_name", ""), "Dermaga": r["berth_id"],
                          "start_h": tu.from_local(r["start_time"]), "end_h": tu.from_local(r["end_time"]),
                          "ETA": r.get("eta_current", ""), "Mulai": r["start_time"], "Selesai": r["end_time"],
                          "Tunggu (j)": r["wait_h"], "Status": r["status"]} for r in rows])


def kartu_sandar(r: dict) -> str:
    teks, t = STATUS_SANDAR.get(r["status"], (r["status"], "gray"))
    wait = float(r.get("wait_h") or 0)
    wt = "bad" if wait > 2 else ("warn" if wait > 0 else "ok")
    t_card = "bad" if wait > 2 else ("warn" if (t == "warn" or wait > 0) else "ok")
    return ui.row_card(
        f"{esc(r['vessel_id'])} — {esc(r.get('vessel_name', ''))}",
        [("Dermaga", f"Dermaga {esc(r['berth_id'])}", True),
         ("Jam sandar", f"{jam_lokal(r['start_time'])} – {jam_lokal(r['end_time'])} WIB"
                        f"<small>kapal tiba {jam_lokal(r.get('eta_current'))} WIB</small>"),
         ("Menunggu dermaga", f"{ui.dot(wt)}{lama(wait)}"),
         ("Muatan", f"{esc(r.get('containers', '-'))} kontainer<small>{esc(r.get('carrier', ''))}</small>")],
        t=t_card, badge_html=ui.badge(teks.upper(), t))


cfg = ui.get(EID, "/admin/config", quiet=True) or {}
ui.page_header(EID, "Atur dermaga, jadwal sandar, dan kontainer",
               "Optimizer menyusun jadwal sandar terbaik; kalau jadwal kapal mitra berubah, SmartPort menawar dulu "
               "dengan pelayaran sebelum jadwal diterbitkan.",
               page="Dashboard terminal",
               chips=[f"🕒 Waktu simulasi {ui.clock(cfg.get('sim_time_h'))} WIB",
                      f"🤝 Mode: {STRATEGI.get(cfg.get('strategy'), cfg.get('strategy', '-'))}",
                      f"👤 {esc(user['role'])}"])

tabs = st.tabs(["Hari Ini", "Jadwal Berubah Apa?", "Coba Atur Ulang", "Tawar-menawar", "Kontainer Siap Diambil?",
                "Untuk Teknisi"])


# ----------------------------------------------------------------------------- 1. Hari Ini
@st.fragment(run_every=refresh)
def overview():
    ui.hint("Kondisi dermaga hari ini: kapal mana sandar di mana, jam berapa, dan ada yang menunggu lama atau tidak.",
            "garis warna di kiri kartu: <b style='color:#1f9d63'>hijau</b> langsung sandar · "
            "<b style='color:#b7791f'>kuning</b> menunggu sebentar / dokumen belum lengkap · "
            "<b style='color:#e5484d'>merah</b> menunggu lebih dari 2 jam (kena penalti kontrak).")
    k = ui.get(EID, "/api/shared/kpi")
    if not k:
        ui.banner("bad", "Server SmartPort (port 8002) belum menyala.", "Jalankan <code>python run_all.py</code>, lalu muat ulang.")
        return
    lk, ut = k["localKpi"], k["utility"]
    if not lk:
        kosong("Belum ada rencana sandar.")
        return
    bp = ui.get(EID, "/api/berth-plan")
    rows = (bp or {}).get("rows") or []
    gt2 = lk.get("vessels_wait_gt_2h") or 0
    late = lk.get("late_departures") or 0
    util = lk.get("berth_utilization_24h") or 0

    ui.summary_cards([
        ("Kapal dijadwalkan", f"{len(rows)} Kapal", "blue", "≡", f"jadwal versi {lk.get('plan_versions', '-')}"),
        ("Rata-rata menunggu dermaga", lama(lk.get("avg_wait_h", 0)), "red" if gt2 else ("orange" if lk.get("avg_wait_h") else "green"),
         "!" if gt2 else "✓", f"paling lama {lama(lk.get('max_wait_h', 0))}"),
        ("Dermaga terpakai (24 jam)", f"{util:.0%}", "blue", "%", "makin tinggi makin efisien")])

    if gt2 or late:
        teks = (f"<b>{gt2}</b> kapal menunggu lebih dari 2 jam dan <b>{late}</b> kapal telat berangkat. "
                "Pertimbangkan tambah crane atau atur ulang jadwal di tab <b>Coba Atur Ulang</b>.")
    else:
        teks = "Semua kapal sandar tanpa menunggu lebih dari 2 jam dan tidak ada yang telat berangkat."
    if lk.get("negotiations"):
        teks += (f" Jadwal sudah <b>{lk.get('negotiations_agreed')}</b> dari {lk.get('negotiations')} kali disepakati "
                 "bersama pelayaran.")
    if lk.get("extra_gangs"):
        teks += f" Ada <b>{lk['extra_gangs']}</b> regu crane lembur tambahan hari ini."
    ui.insight(teks, "Ringkasan AI hari ini")

    ui.kpis([("Kapal menunggu > 2 jam", gt2, "kena penalti kontrak", "Kontrak pelayaran: menunggu lebih dari 2 jam = penalti.",
              "red" if gt2 else ""),
             ("Kapal telat berangkat", late, "dari jadwal berangkat", "Kapal meninggalkan dermaga lewat dari rencana.",
              "red" if late else ""),
             ("Untung terminal", rp(ut.get("U")), f"pendapatan {rp(ut.get('revenueJt'))}", ISTILAH["usp"], ""),
             ("Biaya crane & lembur", rp(lk.get("crane_cost_jt")), "hari ini", "Biaya operasional crane, termasuk lembur malam.", ""),
             ("Tawar-menawar disepakati", f"{lk.get('negotiations_agreed')}/{lk.get('negotiations')}",
              f"{lk.get('negotiation_rounds_total', 0)} ronde total", "Negosiasi jadwal dengan pelayaran (OceanLine).", "")])

    berths = (ui.get(EID, "/api/berths", quiet=True) or {}).get("berths") or []
    if berths:
        ui.section("Status dermaga", f"{len(berths)} dermaga")
        cards = []
        for b in berths:
            teks_b, tb = DERMAGA.get(b["status"], (b["status"], "gray"))
            if b.get("degradations"):
                teks_b, tb = "Crane terganggu", "bad"
            n_kapal = sum(1 for r in rows if r["berth_id"] == b["berth_id"])
            cards.append(ui.row_card(
                f"Dermaga {esc(b['berth_id'])}",
                [("Crane", f"{b['cranes']} unit · {koma(b['crane_rate'], 0)} kontainer/jam", True),
                 ("Ukuran", f"panjang {koma(b['length_m'], 0)} m<small>kedalaman maks {koma(b['max_draft_m'])} m</small>"),
                 ("Kapal hari ini", f"{n_kapal} kapal"), ("Kondisi", f"{ui.dot(tb)}{teks_b}")],
                t=tb, badge_html=ui.badge(teks_b.upper(), tb)))
        ui.rows(cards)

    if rows:
        ui.section(f"Jadwal sandar aktif (versi {bp['plan_version']})", "urut dari jam sandar")
        df = plan_df(rows)
        st.plotly_chart(ui.gantt(df, "start_h", "end_h", "Dermaga", "Kapal", text="Kapal",
                                 title="", now_h=cfg.get("sim_time_h")), width="stretch")
        st.caption("Tiap balok = satu kapal sandar di dermaga itu. Garis merah putus-putus = jam simulasi sekarang.")
        ui.rows([kartu_sandar(r) for r in sorted(rows, key=lambda r: r["start_time"])])
        with st.expander("Lihat jadwal dalam tabel"):
            st.dataframe(df.drop(columns=["start_h", "end_h"]), hide_index=True, width="stretch")
    else:
        kosong("Belum ada jadwal sandar.")


with tabs[0]:
    overview()

# ----------------------------------------------------------------------------- 2. Riwayat jadwal
with tabs[1]:
    ui.hint("Setiap kali ada kejadian (kapal telat, crane rusak, dokumen berubah), jadwal sandar dihitung ulang dan "
            "diberi nomor versi baru. Di sini kamu bisa melihat apa yang berubah dan kenapa.",
            "kartu teratas = versi terbaru. Pilih dua versi di bawah untuk membandingkan jadwalnya berdampingan.")
    h = ui.get(EID, "/api/berth-plan/history")
    if h and h["versions"]:
        metas = pd.DataFrame(h["versions"])
        cards = []
        last_v = int(metas["plan_version"].max())
        for v in sorted(h["versions"], key=lambda x: -int(x["plan_version"])):
            nego = v.get("solver") == "negotiated" or bool(v.get("negotiation_id"))
            t = "blue" if int(v["plan_version"]) == last_v else "gray"
            cards.append(ui.row_card(
                f"Versi {esc(v['plan_version'])} — dibuat {jam_lokal(v.get('created_sim'))} WIB",
                [("Pemicu", esc(PEMICU.get(v.get("trigger"), v.get("trigger") or "-")), True),
                 ("Cara disusun", "hasil tawar-menawar" if nego else f"optimizer ({esc(v.get('mode') or '-')})"),
                 ("Untung terminal", rp(v.get("sp_utility"))),
                 ("Catatan", esc(v.get("note") or "-"))],
                t=t, badge_html=ui.badge("BERLAKU", "blue") if t == "blue" else ui.badge("LAMA", "gray")))
        ui.rows(cards)

        ui.section("Bandingkan dua versi")
        vs = [int(x) for x in metas["plan_version"]]
        c1, c2 = st.columns(2)
        a = c1.selectbox("Bandingkan versi", vs, index=0, key="sp_cmp_a")
        b = c2.selectbox("dengan versi", vs, index=len(vs) - 1, key="sp_cmp_b")
        rows = pd.DataFrame(h["rows"])
        for col, ver in ((c1, a), (c2, b)):
            sub = rows[rows["plan_version"] == ver] if not rows.empty else rows
            df = pd.DataFrame([{"Kapal": r["vessel_id"], "Dermaga": r["berth_id"],
                                "start_h": tu.from_local(r["start_time"]), "end_h": tu.from_local(r["end_time"]),
                                "Status": r["status"]} for _, r in sub.iterrows()])
            if df.empty:  # ui.gantt butuh kolom start_h/end_h; versi tanpa baris jadwal akan crash
                col.info(f"Versi {ver} tidak memiliki jadwal sandar (kosong).")
                continue
            col.plotly_chart(ui.gantt(df, "start_h", "end_h", "Dermaga", "Kapal", text="Kapal", title=f"Versi {ver}",
                                      height=300), width="stretch")
        note = metas[metas["plan_version"] == b]["note"].iloc[0]
        st.caption(f"Catatan versi {b}: {note}")
        with st.expander("Detail teknis semua versi"):
            st.dataframe(metas[["plan_version", "created_sim", "trigger", "strategy", "mode", "solver", "objective",
                                "solve_ms", "sp_utility", "negotiation_id"]], hide_index=True, width="stretch")
    else:
        kosong("Belum ada riwayat jadwal.")

# ----------------------------------------------------------------------------- 3. What-if optimizer
with tabs[2]:
    ui.hint("Alat bantu Port Planner: coba geser jam tiba satu kapal, lalu lihat jadwal sandar terbaik yang disusun "
            "optimizer. <b>Hasilnya hanya simulasi</b>, tidak diterbitkan ke mitra.",
            "pilih cara menghitung, pilih kapal, geser jam tibanya, klik <b>Hitung jadwal</b>. "
            "Bandingkan rata-rata menunggu dan untung terminal dengan jadwal yang berlaku sekarang.")
    vc = ui.get(EID, "/api/vessel-calls")
    if vc:
        vdf = pd.DataFrame(vc["vessel_calls"])
        with st.container(border=True):
            c1, c2 = st.columns([1, 2])
            mode = c1.radio("Cara menghitung jadwal", ["global", "local", "static"], format_func={
                "global": "Terbaik untuk semua pihak", "local": "Terbaik untuk SmartPort saja",
                "static": "Siapa datang duluan dilayani duluan"}.get, key="sp_whatif_mode",
                help="Terbaik untuk semua pihak = memperhitungkan biaya tunggu kapal & telat berangkat pelayaran "
                     "(mode global). Siapa datang duluan = tanpa optimasi (FCFS).")
            names = dict(zip(vdf["vessel_id"], vdf.get("vessel_name", vdf["vessel_id"])))
            vid = c2.selectbox("Kapal yang jam tibanya diubah", vdf["vessel_id"], key="sp_whatif_vessel",
                               format_func=lambda x: f"{x} — {names.get(x, '')}")
            cur = tu.from_local(vdf[vdf["vessel_id"] == vid]["eta_current"].iloc[0])
            new_eta = c2.slider("Jam tiba baru (jam sejak 20/11 00:00)", 0.0, 30.0, float(cur), 0.5, key="sp_whatif_eta",
                                help=f"Jam tiba sekarang: {ui.clock(cur)} WIB")
            c2.caption(f"Jam tiba baru: **{ui.clock(new_eta)} WIB** (sekarang {ui.clock(cur)} WIB)")
            run = st.button("Hitung jadwal", type="primary", key="sp_whatif_run")
        if run:
            res = ui.post(EID, "/api/planner/what-if", {"mode": mode, "eta_overrides": {vid: new_eta}})
            if res and res["plan"]:
                m = res["metrics"]
                ui.banner("ok", "Jadwal ditemukan (simulasi, tidak diterbitkan).",
                          f"Status perhitungan: {esc(res['status'])} · selesai dalam {res.get('solve_ms', 0)} ms.")
                ui.kpis([("Rata-rata menunggu", lama(m["avg_wait_h"]), "per kapal", "", "red" if m["avg_wait_h"] > 2 else ""),
                         ("Kapal telat berangkat", m["late_departures"], "dari jadwal", "", "red" if m["late_departures"] else ""),
                         ("Untung terminal", rp(res["sp_utility"]["utility"]), "U_SP", ISTILAH["usp"], ""),
                         ("Waktu hitung", f"{res.get('solve_ms', 0)} ms", "optimizer", ISTILAH["mip"], "")])
                df = pd.DataFrame(res["plan"]).rename(columns={"vessel_id": "Kapal", "berth_id": "Dermaga"})
                st.plotly_chart(ui.gantt(df, "start_h", "end_h", "Dermaga", "Kapal", text="Kapal",
                                         title="Hasil simulasi jadwal sandar"), width="stretch")
                st.caption(f"Ukuran soal optimizer: {res.get('n_vars', '-')} variabel keputusan, "
                           f"{res.get('n_constraints', '-')} batasan.")
            elif res:  # solver jalan tetapi tidak ada jadwal layak (mis. kapal tidak muat di horizon 48 jam)
                ui.banner("warn", "Optimizer tidak menemukan jadwal sandar yang layak.",
                          f"Status perhitungan: {esc(res.get('status'))}. Coba jam tiba lain.")

# ----------------------------------------------------------------------------- 4. Negosiasi
STATUS_NEG = {"AGREED": ("Sepakat", "ok"), "OPEN": ("Sedang ditawar", "blue"), "MEDIATION": ("Ditengahi Control Center", "violet"),
              "COUNTERED": ("Menunggu balasan", "blue")}
AKSI = {"PROPOSE": "menawarkan", "COUNTER_PROPOSE": "minta ganti ke", "ACCEPT": "setuju", "CONFIRM": "mengonfirmasi",
        "REJECT": "menolak"}
PIHAK = {"smartport": "SmartPort", "oceanline": "OceanLine", "control_center": "Control Center"}


def tahap_neg(neg: dict) -> str:
    st_ = neg.get("status")
    cur = {"OPEN": 1, "COUNTERED": 2, "MEDIATION": 3, "AGREED": 4}.get(st_, 1)
    return ui.md(ui.stepper([
        ("Jadwal perlu diubah", "", PEMICU.get(neg.get("trigger"), neg.get("trigger") or "")),
        ("SmartPort menawarkan", f"ronde {neg.get('round')} dari {neg.get('max_rounds', 3)}", "opsi termurah bagi terminal"),
        ("Pelayaran menjawab", "", "terima / minta opsi lain"),
        ("Sepakat", "", f"opsi {neg['agreed_option']}" if neg.get("agreed_option") else ""),
    ], cur))


with tabs[3]:
    ui.hint("Kalau jadwal baru menggeser kapal milik pelayaran mitra (OceanLine), SmartPort tidak langsung menerbitkannya, "
            "tapi menawarkan beberapa pilihan jadwal dulu. Maksimal 3 ronde; kalau buntu, Control Center menengahi.",
            "tiap opsi menunjukkan untung terminal dan rata-rata waktu tunggu kapal. Opsi hijau = yang akhirnya disepakati.")
    n = ui.get(EID, "/api/negotiations")
    if n and n["negotiations"]:
        for neg in n["negotiations"][::-1]:
            teks_s, ts = STATUS_NEG.get(neg["status"], (neg["status"], "gray"))
            with st.container(border=True):
                md(f"<div class='ds-section' style='margin:2px 0 4px'><h3>Negosiasi {esc(neg['neg_id'])}</h3>"
                   f"{ui.badge(teks_s.upper(), ts)}<span class='right'>dibuka {jam_lokal(neg.get('created_sim'))} WIB"
                   f" · pemicu: {esc(PEMICU.get(neg.get('trigger'), neg.get('trigger') or '-'))}</span></div>")
                tahap_neg(neg)
                cards = []
                for o in neg["options"]:
                    agreed = o["option_id"] == neg.get("agreed_option")
                    m = o.get("metrics") or {}
                    jadwal = ", ".join(f"{p['vessel_id']}→{p['berth_id']} {tu.clock(p['start_h'])}" for p in o["plan"])
                    extra = o.get("label") or (f"tambah regu lembur di {o['extra_gang_berth']}" if o.get("extra_gang_berth") else "")
                    cards.append(ui.row_card(
                        f"Opsi {esc(o['option_id'])}" + (f" — {esc(extra)}" if extra else ""),
                        [("Untung terminal", rp(o["sp_utility"]), True),
                         ("Rata-rata kapal menunggu", lama(m.get("avg_wait_h"))),
                         ("Kapal telat berangkat", esc(m.get("late_departures", "-"))),
                         ("Jadwal", f"<small>{esc(jadwal)}</small>")],
                        t="ok" if agreed else "gray",
                        badge_html=ui.badge("DISEPAKATI", "ok") if agreed else ""))
                ui.rows(cards)
                langkah = " → ".join(f"<b>R{x['round']}</b> {esc(PIHAK.get(x['by'], x['by']))} "
                                     f"{esc(AKSI.get(x['action'], x['action']))} opsi {esc(x['option'])}" for x in neg["log"])
                md(f"<div class='ds-hint'><b>Jalannya tawar-menawar:</b> {langkah}</div>")
                with st.expander("Detail angka per opsi"):
                    st.dataframe(pd.DataFrame([{"Opsi": o["option_id"], "Keterangan": o.get("label", ""),
                                                "U_SP (jt)": o["sp_utility"], "Objektif global": o["objective"],
                                                "Rata tunggu (j)": o["metrics"]["avg_wait_h"],
                                                "Rencana": "; ".join(f"{p['vessel_id']}->{p['berth_id']} {tu.clock(p['start_h'])}"
                                                                    for p in o["plan"])} for o in neg["options"]]),
                                 hide_index=True, width="stretch")
                    st.caption(f"U_SP = untung terminal. Objektif global: {ISTILAH['objective']}")
    else:
        ui.empty("<b>Belum ada tawar-menawar.</b><br>Negosiasi muncul saat jadwal baru menggeser jam sandar kapal "
                 "pelayaran mitra, misalnya di skenario <b>S1 – Cuaca buruk</b> (kapal telat).")

# ----------------------------------------------------------------------------- 5. Yard & kontainer
with tabs[4]:
    ui.hint("Kapan kontainer impor sudah dibongkar dan boleh diambil truk. Kontainer hanya boleh keluar gerbang "
            "setelah <b>dirilis Bea Cukai</b>.",
            "<b style='color:#1f9d63'>hijau</b> siap diambil · <b style='color:#b7791f'>kuning</b> jam siap masih perkiraan "
            "(menunggu Bea Cukai) · <b style='color:#e5484d'>merah</b> ditahan Bea Cukai. Bilah = waktu bongkar → siap.")
    y = ui.get(EID, "/api/yard/container-batches")
    av = ui.get(EID, "/api/yard/availability")
    if av and av["availability"]:
        items = av["availability"]
        n_ok = sum(1 for a in items if a["status"] == "CONFIRMED")
        n_hold = sum(1 for a in items if a["status"] == "HOLD")
        ui.summary_cards([
            ("Kiriman siap diambil", f"{n_ok} Kiriman", "green", "✓", f"dari {len(items)} kiriman untuk truk GlobalCargo"),
            ("Menunggu Bea Cukai", f"{len(items) - n_ok - n_hold} Kiriman", "orange" if len(items) - n_ok - n_hold else "green",
             "…", "jam siap masih perkiraan"),
            ("Ditahan Bea Cukai", f"{n_hold} Kiriman", "red" if n_hold else "green", "✕" if n_hold else "✓",
             "tidak boleh keluar gerbang")])
        ui.section("Kontainer untuk truk", "urut dari yang paling cepat siap")

        def first_ready(a):
            r = [x for x in (a.get("ready_h") or []) if x is not None]
            return r[0] if r else 1e9

        cards = []
        for a in sorted(items, key=first_ready):
            teks_k, tk = STATUS_KONTAINER.get(a["status"], (a["status"], "gray"))
            lane = JALUR.get(a.get("lane") or "")
            ready = [x for x in (a.get("ready_h") or []) if x is not None]
            dis = a.get("discharge_h") or []
            siap = f"{ui.clock(ready[0])} – {ui.clock(ready[-1])} WIB" if ready else "belum bisa"
            prog = ""
            if dis:
                prog = ui.progress(f"Bongkar mulai {tu.clock(dis[0])}", f"siap {ui.clock(ready[-1]) if ready else '-'}",
                                   100 if a["status"] == "CONFIRMED" else (0 if a["status"] == "HOLD" else 50), tk)
            cards.append(ui.row_card(
                f"{esc(a['shipment_id'])} — {esc(a.get('consignee', ''))}",
                [("Kapal · dermaga", f"{esc(a['vessel_id'])} · Dermaga {esc(a['berth_id'])}"),
                 ("Kontainer", f"{a['containers']} kontainer"),
                 ("Siap diambil", siap, True),
                 ("Bea Cukai", f"{ui.dot(tk)}{esc(BEA_CUKAI.get(a.get('customs_status'), a.get('customs_status') or '-'))}"
                               + (f" {ui.badge(lane[0], lane[1])}" if lane else ""))],
                t=tk, badge_html=ui.badge(teks_k.upper(), tk), right_html=prog))
        ui.rows(cards)
        st.caption("Aturan (governance): kontainer hanya boleh keluar gerbang setelah status RELEASED dari Bea Cukai. "
                   + ISTILAH["mita"])
        with st.expander("Lihat ketersediaan dalam tabel"):
            st.dataframe(pd.DataFrame([{"Shipment": a["shipment_id"], "Kapal": a["vessel_id"], "Dermaga": a["berth_id"],
                                        "Kontainer": a["containers"], "Bongkar pertama": tu.clock(a["discharge_h"][0]),
                                        "Siap pertama": ui.clock(a["ready_h"][0]), "Siap terakhir": ui.clock(a["ready_h"][-1]),
                                        "Status": a["status"], "Bea Cukai": a["customs_status"], "Jalur": a["lane"]}
                                       for a in items]), hide_index=True, width="stretch")
    else:
        kosong("Belum ada data kontainer untuk truk.")

    if y:
        ui.section("Lapangan penumpukan (yard)", "kapasitas dalam TEU")
        blocks = y["yard_blocks"]
        md(ui.meters([(f"Blok {b['block_id']}", f"{b['used_teu'] / b['capacity_teu']:.0%}".replace(".", ","),
                       b["used_teu"] / b["capacity_teu"] * 100,
                       "bad" if b["used_teu"] / b["capacity_teu"] > 0.85 else ("warn" if b["used_teu"] / b["capacity_teu"] > 0.7 else "ok"))
                      for b in blocks]))
        st.caption("Persentase = bagian lapangan yang sudah terisi. " + ISTILAH["teu"] + " Di atas 85% = hampir penuh.")
        with st.expander("Detail batch kontainer & blok yard"):
            c1, c2 = st.columns([2, 1])
            c1.markdown("**Batch kontainer per shipment**")
            c1.dataframe(pd.DataFrame(y["container_batches"]), hide_index=True, width="stretch")
            c2.markdown("**Blok yard**")
            yb = pd.DataFrame(blocks)
            yb["okupansi"] = (yb["used_teu"] / yb["capacity_teu"]).map("{:.0%}".format)
            c2.dataframe(yb, hide_index=True, width="stretch")

# ----------------------------------------------------------------------------- 6. Untuk Teknisi
with tabs[5]:
    ui.hint("Cara kerja sistem di balik layar: agen AI, pesan antar perusahaan, data mentah API, aturan akses, "
            "dan rumus optimizer.", "pilih bagian yang ingin dilihat. Orang awam boleh melewati tab ini.")
    bagian = st.segmented_control("Pilih bagian", ["Agen AI & pesan", "Data mentah API", "Aturan akses & audit",
                                                   "Rumus optimizer (MIP)"], default="Agen AI & pesan",
                                  key="sp_tech_section") or "Agen AI & pesan"
    if bagian == "Agen AI & pesan":
        st.caption("Agen = program AI kecil yang bekerja otomatis (menyusun jadwal, mengurus yard, memantau operasi). "
                   "Di bawahnya pesan yang mereka kirim/terima dari perusahaan lain (format A2A).")
        ui.agents_panel(EID)
        ui.section("Pesan A2A yang melibatkan SmartPort")
        ui.messages_panel(EID)
    elif bagian == "Data mentah API":
        st.caption("Format asli data SmartPort: database relasional, nama kolom snake_case, waktu lokal WIB.")
        ui.explorer(EID, {"Dermaga": ("/api/berths", "json"), "Vessel calls": ("/api/vessel-calls", "json"),
                          "Rencana sandar": ("/api/berth-plan", "json"), "Shared berth plan": ("/api/shared/berth-plan", "json"),
                          "Batch kontainer": ("/api/yard/container-batches", "json"),
                          "KPI lokal": ("/api/shared/kpi", "json"), "Agent card (A2A)": ("/.well-known/agent-card.json", "json")})
    elif bagian == "Aturan akses & audit":
        st.caption("Siapa boleh mengakses data apa (governance), dan catatan semua kejadian yang tidak bisa diubah "
                   "diam-diam (audit hash-chain).")
        ui.governance_panel(EID)
        st.divider()
        ui.audit_panel(EID)
    else:
        st.caption(ISTILAH["mip"] + " Solver: SciPy HiGHS.")
        st.latex(r"\min \sum_{v,b,t} c_{vbt}\,x_{vbt}\quad \text{s.t.}\ \sum_{b,t}x_{vbt}=1\ \forall v,\ "
                 r"\sum_{v}\sum_{t'=t-p_{vbt'}+1}^{t}x_{vbt'}\le 1\ \forall b,t,\ x_{vbt}\in\{0,1\}")
        st.markdown("- $c_{vbt}$ global = biaya tunggu kapal + penalti telat berangkat + biaya crane (lembur malam) "
                    "+ biaya stabilitas rencana\n- $c_{vbt}$ lokal = penalti kontrak (tunggu > 2 jam) + biaya crane\n"
                    "- $p_{vbt}$ dihitung dari integrasi produktivitas crane (gangguan crane mengubah durasi)")
