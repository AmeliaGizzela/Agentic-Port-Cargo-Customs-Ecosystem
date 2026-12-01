/* Customs web app (vanilla JS). Memakai API Customs yang sama dengan dashboard Streamlit; semua keputusan tetap
   lewat POST /customs/api/officer/decisions (role Customs Officer), jadi governance & audit tidak berubah. */
"use strict";

const LANE = { GREEN: "HIJAU", YELLOW: "KUNING", RED: "MERAH" };
const LANE_C = { GREEN: "var(--green)", YELLOW: "var(--yellow)", RED: "var(--red)" };
const LANE_MEAN = { GREEN: "langsung diproses", YELLOW: "penelitian dokumen", RED: "pemeriksaan fisik" };
const RISK = { RED: 0, YELLOW: 1, GREEN: 2 };
const STATUS = { AWAITING_OFFICER: "Menunggu petugas", HOLD_RECOMMENDED: "AI menyarankan tahan", HOLD: "Ditahan",
  RELEASED: "Dirilis (SPPB)", REJECTED: "Ditolak", RECEIVED: "Diterima" };
const STATUS_C = { AWAITING_OFFICER: "var(--blue)", HOLD_RECOMMENDED: "var(--red)", HOLD: "var(--yellow)",
  RELEASED: "var(--green)", REJECTED: "var(--red)", RECEIVED: "var(--muted)" };
const DEC = { APPROVE: "Setujui", HOLD: "Tahan", REJECT: "Tolak" };
const TIP = {
  anomaly: "Skor Isolation Forest: makin tinggi makin tidak biasa dibanding 3.000 deklarasi historis. Persentil 90% = lebih aneh dari 90% deklarasi.",
  value: "Nilai pabean dibagi harga wajar (harga referensi per kg kode HS × berat). Jauh di bawah 100% = indikasi nilai dilaporkan terlalu rendah.",
  wait: "Lama menunggu keputusan (jam simulasi) dibanding target jalur: HIJAU 0,5 j · KUNING 3 j · MERAH 8 j (governance.json).",
  eta: "Dari manifest kapal OceanLine: kontainer selesai dibongkar ±2 jam setelah kapal tiba. Setelah itu kontainer menumpuk di yard SmartPort bila belum ada keputusan.",
  follow: "Mengikuti AI = Setujui dengan jalur sama seperti rekomendasi, atau Tahan/Tolak saat AI menilai MERAH.",
  noHuman: "Deklarasi yang dirilis tanpa keputusan Setujui petugas. Syarat governance: selalu 0.",
};

const S = { cfg: null, user: null, timer: null, route: "", q: "" };
const $ = (s, el = document) => el.querySelector(s);
const esc = (x) => (x === null || x === undefined ? "-" : String(x).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])));
const fmtN = (x, d = 0) => (x === null || x === undefined ? "-" : Number(x).toLocaleString("id-ID", { maximumFractionDigits: d, minimumFractionDigits: d }));
const pct = (x, d = 0) => (x === null || x === undefined ? "-" : (x * 100).toLocaleString("id-ID", { maximumFractionDigits: d, minimumFractionDigits: d }) + "%");
const tip = (t) => `<span class="tip" title="${esc(t)}">i</span>`;
const jam = (h) => { if (h === null || h === undefined) return "-"; const m = Math.round(Math.abs(h) * 60); const j = Math.floor(m / 60), r = m % 60; return j && r ? `${j} j ${r} m` : j ? `${j} jam` : `${r} menit`; };
const waktu = (iso) => (iso ? `${iso.slice(8, 10)}/${iso.slice(5, 7)} ${iso.slice(11, 16)}` : "-");
const clockH = (h) => { if (h === null || h === undefined) return "-"; const t = new Date(Date.UTC(2026, 10, 20, 0, 0) + h * 3600e3); return `${String(t.getUTCHours()).padStart(2, "0")}:${String(t.getUTCMinutes()).padStart(2, "0")}`; };
const laneBadge = (l) => (l ? `<span class="lanebadge lb-${l}">${LANE[l]}</span>` : "");

function toast(msg, bad = false) {
  const t = $("#toast"); t.textContent = msg; t.className = "toast on" + (bad ? " bad" : "");
  clearTimeout(toast._t); toast._t = setTimeout(() => (t.className = "toast"), 3800);
}

async function api(method, path, body, withRole = false) {
  const h = { "X-API-Key": S.cfg.api_key };
  if (withRole) h["X-User-Role"] = S.cfg.role;
  if (body) h["Content-Type"] = "application/json";
  let r;
  try { r = await fetch(path, { method, headers: h, body: body ? JSON.stringify(body) : undefined }); }
  catch (e) { throw new Error("Server Customs (port 8005) tidak menjawab. Jalankan python run_all.py."); }
  let data = null; try { data = await r.json(); } catch (e) { /* bukan JSON */ }
  if (!r.ok) throw new Error(`${method} ${path} → ${r.status}: ${(data && (data.detail || JSON.stringify(data))) || r.statusText}`);
  return data;
}

function setCrumbs(parts, right = "") {
  $("#crumbs").innerHTML = parts.map((p, i) => (i < parts.length - 1 ? `<a href="${p[1]}"><b>${esc(p[0])}</b></a><span class="sep">›</span>` : `<span class="muted">${esc(p[0])}</span>`)).join("") + `<div class="right">${right}</div>`;
}
function errBox(e) { return `<div class="err">${esc(e.message || e)}</div>`; }
function every(ms, fn) { clearInterval(S.timer); S.timer = setInterval(fn, ms); }

/* ------------------------------------------------------------------ data umum */
async function loadCommon() {
  const [q, k, ok, cfg] = await Promise.all([
    api("GET", "/customs/api/review-queue"), api("GET", "/customs/api/shared/kpi"),
    api("GET", "/customs/api/officer/kpi"), api("GET", "/admin/config"),
  ]);
  $("#nav-q").textContent = q.queue.length;
  $("#auto-toggle").checked = !!cfg.auto_officer;
  $("#mode-text").textContent = cfg.auto_officer ? "Proxy tersimulasi (auto_officer)" : "Petugas manusia";
  const items = sortQueue(q.queue, "risk");
  const nb = $("#notif-body");
  if (!items.length) nb.innerHTML = "Tidak ada deklarasi yang menunggu keputusan.";
  else {
    const f = items[0];
    nb.innerHTML = `<b>${esc(f.shipment_ref)}</b> ${LANE[f.recommended_lane] || ""} butuh keputusan petugas` +
      (items.length > 1 ? `<br><span class="pill" onclick="location.hash='#/antrian'">${items.length - 1} item lain ›</span>` : "");
  }
  return { q, k: k.local_kpi, ok, cfg };
}

function sortQueue(list, mode) {
  return [...list].sort((a, b) => {
    if (mode === "eta") return ((a.eta_deadline || {}).slack_h ?? 1e9) - ((b.eta_deadline || {}).slack_h ?? 1e9);
    const ha = a.status === "HOLD_RECOMMENDED" ? 0 : 1, hb = b.status === "HOLD_RECOMMENDED" ? 0 : 1;
    return ha - hb || (RISK[a.recommended_lane] ?? 3) - (RISK[b.recommended_lane] ?? 3) || (b.wait_h || 0) - (a.wait_h || 0);
  });
}

/* ------------------------------------------------------------------ komponen */
function rowCard(d) {
  const e = d.explanation || {};
  const lane = d.recommended_lane;
  const eta = d.eta_deadline;
  let prog;
  if (eta && ["AWAITING_OFFICER", "HOLD_RECOMMENDED"].includes(d.status)) {
    const total = Math.max(eta.discharge_h, 0.5), left = Math.max(eta.slack_h, 0), used = Math.min(1, 1 - left / total);
    const col = eta.state === "late" ? "var(--red)" : eta.state === "soon" ? "var(--yellow)" : "var(--blue)";
    prog = `<div class="prog"><div class="lab"><span>Tenggat bongkar ${esc(eta.vessel_id)} ${clockH(eta.discharge_h)} ${tip(TIP.eta)}</span><span>${eta.slack_h < 0 ? "lewat " + jam(eta.slack_h) : "sisa " + jam(eta.slack_h)}</span></div>
      <div class="track"><span style="width:${Math.max(4, used * 100)}%;background:${col}"></span></div></div>`;
  } else {
    const w = d.wait_h || 0, t = d.target_h || 1, r = Math.min(1, w / t);
    prog = `<div class="prog"><div class="lab"><span>Menunggu ${jam(w)} / target ${jam(t)} ${tip(TIP.wait)}</span><span>${pct(r)}</span></div>
      <div class="track"><span style="width:${Math.max(4, r * 100)}%;background:${w > t ? "var(--red)" : "var(--blue)"}"></span></div></div>`;
  }
  const rules = (e.rule_ids || []).map((r) => `<span class="ruletag">${esc(r)}</span>`).join("") || `<span class="muted">tidak ada</span>`;
  return `<article class="rcard" style="--lane:${LANE_C[lane] || "#999"}" onclick="location.hash='#/deklarasi/${encodeURIComponent(d.declaration_no)}'">
    <div class="rtop"><div class="rtitle"><span class="no">${esc(d.declaration_no)}</span> — ${esc(d.description)} (${esc(d.origin_country)})${laneBadge(lane)}</div>
      ${prog}<svg class="chev" viewBox="0 0 24 24"><path d="m9 6 6 6-6 6"/></svg></div>
    <div class="rbody">
      <div class="kv"><div class="k">Aturan terpicu</div><div class="v">${rules}</div></div>
      <div class="kv"><div class="k">Importir · Shipment</div><div class="v">${esc(d.importer)} · ${esc(d.shipment_ref)}</div></div>
      <div class="kv"><div class="k">Nilai pabean</div><div class="v strong">USD ${fmtN(d.customs_value_usd)} <span class="muted">(${e.value_pct_of_reference != null ? fmtN(e.value_pct_of_reference) + "% ref" : "-"})</span></div></div>
      <div class="kv"><div class="k">Status</div><div class="v"><span class="dot" style="background:${STATUS_C[d.status]}"></span>${esc(STATUS[d.status] || d.status)}</div></div>
    </div></article>`;
}

/* ------------------------------------------------------------------ halaman: beranda */
async function pageHome() {
  setCrumbs([["Beranda", "#/"]], `<span>Diperbarui otomatis tiap 5 detik</span>`);
  const v = $("#view");
  try {
    const { q, k, ok } = await loadCommon();
    const all = (await api("GET", "/customs/api/declarations")).declarations;
    const items = sortQueue(q.queue, "risk");
    const red = items.filter((d) => d.recommended_lane === "RED");
    const soon = items.filter((d) => d.eta_deadline && d.eta_deadline.state !== "ok");
    const reqs = (await api("GET", "/customs/api/document-requests")).requests;
    const ins = [];
    if (!all.length) ins.push("Belum ada deklarasi. Jalankan skenario dari Control Center (matikan <b>Keputusan Bea Cukai otomatis</b> agar petugas yang memutuskan).");
    else {
      ins.push(`<b>${items.length}</b> deklarasi menunggu keputusan${red.length ? `, termasuk <b>${red.length} MERAH</b> (${red.map((d) => esc(d.shipment_ref)).join(", ")})` : ""}.`);
      if (soon.length) ins.push(`<b>${soon.length}</b> kontainer mendekati/lewat jam bongkar kapal (data ETA OceanLine).`);
      if (reqs.length) ins.push(`verification_agent sudah meminta dokumen ke ImportExport untuk <b>${[...new Set(reqs.map((r) => r.shipment_ref))].join(", ")}</b>.`);
      if (ok.followed_ai_share != null) ins.push(`Petugas mengikuti AI pada <b>${pct(ok.followed_ai_share)}</b> keputusan (${ok.overrides} override).`);
    }
    v.innerHTML = `<h1>Meja Petugas Bea Cukai</h1><p class="sub">AI merekomendasikan jalur dan menjelaskan alasannya; rilis, tahan, dan tolak hanya oleh petugas.</p>
      <div class="sum">
        <div class="scard" style="--tint:var(--blue-bg);--c:#7ea2f6" onclick="location.hash='#/antrian'"><div class="t">Menunggu petugas</div><div class="v">${k.awaiting_officer} Deklarasi</div><div class="doc"><i>≡</i></div></div>
        <div class="scard" style="--tint:var(--green-bg);--c:#6fd39d" onclick="location.hash='#/semua'"><div class="t">Dirilis (SPPB)</div><div class="v">${k.released} Deklarasi</div><div class="doc"><i>✓</i></div></div>
        <div class="scard" style="--tint:#fdeee4;--c:#f6a46b" onclick="location.hash='#/riwayat'"><div class="t">Ditahan / ditolak</div><div class="v">${k.on_hold + all.filter((d) => d.status === "REJECTED").length} Deklarasi</div><div class="doc"><i>✕</i></div></div>
      </div>
      <div class="insight"><div class="ic">✦</div><div><div class="lbl">Ringkasan AI hari ini</div>${ins.join(" ")}</div></div>
      <div class="kpis">
        <div class="kpi"><div class="k">Deklarasi ${tip("Semua deklarasi yang diterima hari ini.")}</div><div class="v">${k.declarations}</div><div class="s">jalur H/K/M ${k.lane_green}/${k.lane_yellow}/${k.lane_red} (final)</div></div>
        <div class="kpi ${ok.queue_over_target ? "bad" : ""}"><div class="k">Lewat target ${tip(TIP.wait)}</div><div class="v">${ok.queue_over_target ?? 0}</div><div class="s">dari ${ok.queue_size ?? 0} di antrian</div></div>
        <div class="kpi"><div class="k">Mengikuti AI ${tip(TIP.follow)}</div><div class="v">${pct(ok.followed_ai_share)}</div><div class="s">${ok.overrides ?? 0} override</div></div>
        <div class="kpi"><div class="k">Permintaan dokumen</div><div class="v">${ok.document_requests ?? 0}</div><div class="s">A2A REQUEST ke ImportExport</div></div>
        <div class="kpi ${k.released_without_human_approval ? "bad" : "good"}"><div class="k">Rilis tanpa petugas ${tip(TIP.noHuman)}</div><div class="v">${k.released_without_human_approval}</div><div class="s">wajib 0</div></div>
      </div>
      <div class="bar"><h2>Butuh keputusan sekarang</h2><a class="btn sm" href="#/antrian" style="margin-left:auto">Lihat semua antrian ›</a></div>
      <div class="rows">${items.slice(0, 3).map(rowCard).join("") || `<div class="empty">Tidak ada deklarasi yang menunggu keputusan.</div>`}</div>`;
  } catch (e) { v.innerHTML = errBox(e); }
}

/* ------------------------------------------------------------------ halaman: antrian / semua */
S.filter = "ALL"; S.sort = "risk";
async function pageList(kind) {
  const isQueue = kind === "antrian";
  setCrumbs([["Deklarasi", "#/antrian"], [isQueue ? "Antrian Petugas" : "Semua Deklarasi", ""]], `<span>Diperbarui otomatis tiap 5 detik</span>`);
  const v = $("#view");
  try {
    const { q } = await loadCommon();
    let list = isQueue ? q.queue : (await api("GET", "/customs/api/declarations")).declarations;
    const cnt = (l) => list.filter((d) => l === "ALL" || d.recommended_lane === l).length;
    const term = S.q.trim().toLowerCase();
    let shown = list.filter((d) => (S.filter === "ALL" || d.recommended_lane === S.filter) &&
      (!term || `${d.declaration_no} ${d.shipment_ref} ${d.description} ${d.importer}`.toLowerCase().includes(term)));
    shown = sortQueue(shown, S.sort);
    const chips = ["ALL", "RED", "YELLOW", "GREEN"].map((l) => `<button class="chip ${S.filter === l ? "on" : ""}" data-f="${l}">${l === "ALL" ? "Semua" : LANE[l]} <span class="n">(${cnt(l)})</span></button>`).join("");
    v.innerHTML = `<h1>${isQueue ? "Antrian Petugas" : "Semua Deklarasi"}</h1>
      <p class="sub">${isQueue ? "Diurutkan dari risiko tertinggi lalu paling lama menunggu, atau berdasarkan jam bongkar kapal (ETA dari OceanLine)." : "Semua deklarasi hari ini beserta rekomendasi AI dan statusnya."}</p>
      <div class="bar">${chips}
        <label class="search"><svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg><input id="lsearch" placeholder="Cari no. aju, shipment, barang..." value="${esc(S.q)}"></label>
        <select class="chip" id="lsort"><option value="risk" ${S.sort === "risk" ? "selected" : ""}>Urut: risiko</option><option value="eta" ${S.sort === "eta" ? "selected" : ""}>Urut: jam bongkar kapal</option></select>
      </div>
      <div class="rows">${shown.map(rowCard).join("") || `<div class="empty">${isQueue ? "Tidak ada deklarasi yang menunggu keputusan." : "Belum ada deklarasi."}<br><span class="muted">Jalankan skenario S0 dari Control Center dengan "Keputusan Bea Cukai otomatis" OFF.</span></div>`}</div>
      <p class="muted" style="margin-top:14px">Menampilkan ${shown.length} dari ${list.length}</p>`;
    v.querySelectorAll("[data-f]").forEach((b) => (b.onclick = () => { S.filter = b.dataset.f; pageList(kind); }));
    $("#lsort").onchange = (ev) => { S.sort = ev.target.value; pageList(kind); };
    const ls = $("#lsearch"); ls.oninput = () => { S.q = ls.value; clearTimeout(ls._t); ls._t = setTimeout(() => pageList(kind).then(() => { const n = $("#lsearch"); n.focus(); n.setSelectionRange(n.value.length, n.value.length); }), 250); };
  } catch (e) { v.innerHTML = errBox(e); }
}

function groupSources(src) {
  /* sumber dengan nilai sama digabung: "PT ImportExport Corp — B/L, Invoice, Manifest (OceanLine)" */
  const g = new Map();
  src.forEach((s) => { const k = typeof s.value === "number" ? fmtN(s.value) : String(s.value); if (!g.has(k)) g.set(k, []); g.get(k).push(s.source.replace(" (ImportExport)", "")); });
  return [...g.entries()].map(([v, ss]) => `<div class="srcv"><b>${esc(v)}</b> — ${esc(ss.join(", "))}</div>`).join("");
}

/* ------------------------------------------------------------------ halaman: detail deklarasi */
async function pageDetail(no, refresh = false) {
  clearInterval(S.timer);
  setCrumbs([["Deklarasi", "#/antrian"], ["Antrian Petugas", "#/antrian"], [no, ""]]);
  const v = $("#view");
  v.innerHTML = `<p class="muted">Memuat penjelasan AI, cek silang ImportExport & OceanLine…</p>`;
  let d;
  try { d = await api("GET", `/customs/api/declarations/${encodeURIComponent(no)}/insights${refresh ? "?refresh=true" : ""}`); loadCommon().catch(() => {}); }
  catch (e) { v.innerHTML = errBox(e); return; }
  const e = d.explanation || {}, lane = d.recommended_lane, open = ["AWAITING_OFFICER", "HOLD_RECOMMENDED", "HOLD"].includes(d.status);
  const tl = d.timeline || [];
  const cur = tl.findIndex((s) => !s.done);
  const steps = tl.map((s, i) => `<div class="step ${s.done ? "done" : i === cur ? "cur" : ""}"><span class="pill"><span class="num">${s.done ? "✓" : i + 1}</span>${esc(s.label)}</span>
      <div class="when">${s.at ? waktu(s.at) : "&nbsp;"}</div><div class="det">${esc(s.detail)}</div></div>`).join("");
  const cc = d.cross_check || {};
  const stIcon = { ok: "✓ Cocok", warn: "≈ Toleransi", fail: "✗ Tidak cocok", missing: "! Kurang" };
  const ccHtml = cc.error ? `<div class="err">${esc(cc.error)}</div>` : `
    <div class="ai" style="border-color:${cc.counts && (cc.counts.fail || cc.counts.missing) ? "var(--red)" : "var(--green)"};background:${cc.counts && (cc.counts.fail || cc.counts.missing) ? "var(--red-bg)" : "var(--green-bg)"}">${esc(cc.summary)}</div>
    <table class="t"><thead><tr><th>Field</th><th>Deklarasi</th><th>Sumber lain</th><th>Hasil</th></tr></thead><tbody>
    ${(cc.rows || []).map((r) => `<tr><td><b>${esc(r.field)}</b><div class="srcv">${esc(r.note)}</div></td><td>${typeof r.declared === "number" ? fmtN(r.declared) : esc(r.declared)}</td>
      <td>${groupSources(r.sources) || `<span class="muted">-</span>`}</td>
      <td><span class="st st-${r.status}">${stIcon[r.status]}</span></td></tr>`).join("")}</tbody></table>
    <p class="muted" style="font-size:13px;margin:10px 0 0">Dokumen dibaca dari ImportExport (hasil NLP: ${Object.keys(cc.documents || {}).map(esc).join(", ") || "-"}) · manifest ${cc.manifest_found ? "dari OceanLine" : "tidak ditemukan"} · dicek ${waktu(cc.checked_at)}</p>`;
  const cf = d.counterfactual || {};
  const cfHtml = `<div class="ai">${esc(cf.summary)}</div>` + (cf.options || []).map((o) => `<div class="cf"><div>${esc(o.change)}${o.importer_can_fix ? ` <span class="ruletag">importir bisa</span>` : ` <span class="ruletag">bukan wewenang importir</span>`}
      ${o.removes_rules && o.removes_rules.length ? `<div class="srcv">menghapus aturan ${o.removes_rules.map(esc).join(", ")}${o.lane_changes ? "" : "; jalur tetap karena " + (o.remaining_rules || []).map(esc).join(", ")}</div>` : ""}</div>
    <div class="arrow">${laneBadge(cf.current_lane)} → ${laneBadge(o.new_lane)}</div></div>`).join("") +
    (cf.combined_fixable_lane ? `<p class="muted" style="font-size:14px">Bila semua perbaikan dokumen dilakukan: ${laneBadge(cf.combined_fixable_lane)}</p>` : "");
  const eta = d.eta_deadline;
  const etaHtml = eta ? `<div class="eta ${eta.state}"><b>Kapal ${esc(eta.vessel_id)}</b> tiba ${clockH(eta.eta_h)} · selesai bongkar ±${clockH(eta.discharge_h)}<br>${esc(eta.text)}</div>
    <p class="muted" style="font-size:13px;margin:8px 0 0">${esc(eta.source)} ${tip(TIP.eta)}</p>` : `<div class="muted">Manifest kapal belum diterima dari OceanLine.</div>`;
  const reqs = (d.document_requests || []).map((r) => `<div class="rule">📨 <b>${esc(r.documents.map((x) => x.document).join(", "))}</b> · ${esc(r.requested_by)} · ${waktu(r.requested_at)}</div>`).join("");
  const canReq = (e.rule_ids || []).some((r) => r === "P1" || r === "P7");
  const pctile = e.anomaly_percentile || 0, vp = e.value_pct_of_reference;
  v.innerHTML = `<a class="back" href="#/antrian">↶ Kembali ke antrian</a>
    <article class="rcard" style="--lane:${LANE_C[lane] || "#999"};cursor:default">
      <div class="rtop"><div class="rtitle"><span class="no">${esc(d.declaration_no)}</span> — ${esc(d.description)} (${esc(d.origin_country)})${laneBadge(lane)}</div>
        <div class="prog"><div class="lab"><span>Menunggu ${jam(d.wait_h)} / target ${jam(d.target_h)} ${tip(TIP.wait)}</span><span>${pct(Math.min(1, (d.wait_h || 0) / (d.target_h || 1)))}</span></div>
        <div class="track"><span style="width:${Math.max(4, Math.min(1, (d.wait_h || 0) / (d.target_h || 1)) * 100)}%;background:var(--blue)"></span></div></div><span></span></div>
      <div class="rbody"><div class="kv"><div class="k">Importir</div><div class="v">${esc(d.importer)}</div></div>
        <div class="kv"><div class="k">HS · Kapal · B/L</div><div class="v">${esc(d.hs_code)} · ${esc(d.vessel_id)} · ${esc(d.bl_no)}</div></div>
        <div class="kv"><div class="k">Nilai · Berat · Kontainer</div><div class="v strong">USD ${fmtN(d.customs_value_usd)} · ${fmtN(d.gross_weight_kg)} kg · ${d.containers}</div></div>
        <div class="kv"><div class="k">Status</div><div class="v"><span class="dot" style="background:${STATUS_C[d.status]}"></span>${esc(STATUS[d.status] || d.status)}</div></div></div>
    </article>
    <div class="stepper">${steps}</div>
    <div class="grid2"><div>
      <div class="panel"><div class="ph"><h2>Penjelasan AI</h2><span class="src">risk_agent · Isolation Forest + aturan P1–P9</span></div>
        <div class="ai"><div class="lbl">Rekomendasi, bukan keputusan</div>${esc(e.summary)}</div>
        <div class="meters">
          <div class="meter"><div class="k">Skor anomali ${tip(TIP.anomaly)}</div><div class="v">${fmtN(e.anomaly_score, 3)} <span class="muted" style="font-size:15px">persentil ${pct(pctile)}</span></div>
            <div class="track"><span style="width:${Math.max(3, pctile * 100)}%;background:${pctile >= 0.97 ? "var(--red)" : pctile >= 0.85 ? "var(--yellow)" : "var(--green)"}"></span></div></div>
          <div class="meter"><div class="k">Nilai vs harga referensi ${tip(TIP.value)}</div><div class="v">${vp != null ? fmtN(vp) + "%" : "-"}</div>
            <div class="track"><span style="width:${Math.max(3, Math.min(100, vp || 0))}%;background:${vp < 35 ? "var(--red)" : vp < 60 ? "var(--yellow)" : "var(--green)"}"></span></div></div>
        </div>
        ${(e.rules_fired || []).map((r) => `<div class="rule"><b>${esc(r.split(" ")[0])}</b> ${esc(r.split(" ").slice(1).join(" "))}</div>`).join("") || `<div class="rule muted">Tidak ada aturan P1–P9 yang terpicu.</div>`}
        ${(e.verification || []).length ? `<div class="rule muted">Verifikasi manifest: ${e.verification.map(esc).join(" · ")}</div>` : ""}
      </div>
      <div class="panel"><div class="ph"><h2>Cek silang 3 sumber</h2><span class="src">verification_agent · ImportExport + OceanLine</span>
        <button class="btn sm" id="recheck">↻ Cek ulang</button></div>${ccHtml}</div>
    </div><div>
      <div class="panel"><div class="ph"><h2>Tenggat dari kapal</h2><span class="src">OceanLine · ETA</span></div>${etaHtml}</div>
      <div class="panel"><div class="ph"><h2>Apa yang mengubah jalur?</h2><span class="src">analisis counterfactual</span></div>${cfHtml}
        <div class="row" style="display:flex;gap:10px;align-items:center;margin-top:10px">
          ${canReq ? `<button class="btn" id="reqdoc">📨 Minta dokumen ke ImportExport</button>` : `<span class="muted" style="font-size:14px">Tidak ada dokumen yang terdeteksi kurang.</span>`}</div>
        ${reqs ? `<div style="margin-top:10px">${reqs}</div>` : ""}</div>
      ${open ? `<div class="decide"><h2 style="margin-bottom:10px">Keputusan petugas</h2>
        <label>Jalur final</label><select id="lane">${["GREEN", "YELLOW", "RED"].map((l) => `<option value="${l}" ${l === lane ? "selected" : ""}>${LANE[l]} – ${LANE_MEAN[l]}</option>`).join("")}</select>
        <label style="margin-top:10px">Catatan / alasan <span class="muted">(wajib untuk Tahan, Tolak, dan Setujui MERAH)</span></label><textarea id="notes" placeholder="mis. hasil pemeriksaan fisik, alasan menahan…"></textarea>
        <div class="confirm ${lane === "RED" ? "" : "hidden"}" id="redbox"><input type="checkbox" id="confirm"><span>Saya sudah memeriksa fisik barang dan menyetujui rilis jalur <b>MERAH</b>.</span></div>
        <div class="row"><button class="btn danger" data-d="REJECT">Tolak</button><span class="sp"></span><button class="btn" data-d="HOLD">Tahan</button><button class="btn dark" data-d="APPROVE">Setujui</button></div>
        <div id="dmsg"></div></div>` : `<div class="panel"><h2>Sudah diputuskan</h2><p class="muted">${esc(STATUS[d.status])}${d.release_at ? " · rilis " + waktu(d.release_at) : ""}. Lihat <a href="#/riwayat" style="color:var(--blue)">riwayat keputusan</a>.</p></div>`}
    </div></div>`;
  $("#recheck").onclick = () => pageDetail(no, true);
  const rq = $("#reqdoc");
  if (rq) rq.onclick = async () => {
    rq.disabled = true;
    try { const r = await api("POST", "/customs/api/officer/request-documents", { declaration_no: no, officer: S.user }, true); toast(`Permintaan dokumen terkirim ke ImportExport (${r.message_id})`); pageDetail(no); }
    catch (err) { toast(err.message, true); rq.disabled = false; }
  };
  if (!open) return;
  const laneSel = $("#lane"), redbox = $("#redbox");
  laneSel.onchange = () => redbox.classList.toggle("hidden", !(laneSel.value === "RED" || lane === "RED"));
  v.querySelectorAll("[data-d]").forEach((b) => (b.onclick = async () => {
    const dec = b.dataset.d, notes = $("#notes").value.trim(), fl = laneSel.value, red = fl === "RED" || lane === "RED";
    const msg = $("#dmsg");
    if ((dec === "HOLD" || dec === "REJECT") && !notes) { msg.innerHTML = `<div class="warnline">Isi alasan dulu sebelum memilih <b>${DEC[dec]}</b>.</div>`; $("#notes").focus(); return; }
    if (dec === "APPROVE" && red && (!notes || !$("#confirm").checked)) { msg.innerHTML = `<div class="warnline">Menyetujui jalur <b>MERAH</b> butuh catatan hasil pemeriksaan <b>dan</b> centang konfirmasi.</div>`; return; }
    v.querySelectorAll("[data-d]").forEach((x) => (x.disabled = true));
    try {
      const r = await api("POST", "/customs/api/officer/decisions", { declaration_no: no, decision: dec, officer: S.user, final_lane: fl, notes, confirm_red: !!(red && $("#confirm").checked) }, true);
      toast(`${DEC[dec]} ${d.shipment_ref} · ${r.followed_ai ? "mengikuti AI" : "override AI"}${r.release_h != null ? " · rilis " + clockH(r.release_h) : ""} → SmartPort & ImportExport diberi tahu`);
      pageDetail(no);
    } catch (err) { msg.innerHTML = errBox(err); v.querySelectorAll("[data-d]").forEach((x) => (x.disabled = false)); }
  }));
}

/* ------------------------------------------------------------------ halaman: riwayat */
S.hf = { lane: "", dec: "", ai: "", kind: "" };
async function pageHistory() {
  setCrumbs([["Deklarasi", "#/antrian"], ["Riwayat Keputusan", ""]]);
  const v = $("#view");
  try {
    await loadCommon();
    const [log, ds, ok] = await Promise.all([api("GET", "/customs/api/officer/decisions"), api("GET", "/customs/api/declarations"), api("GET", "/customs/api/officer/kpi")]);
    const ref = Object.fromEntries(ds.declarations.map((d) => [d.declaration_no, d]));
    const f = S.hf;
    const rows = log.decisions.filter((x) => (!f.lane || x.final_lane === f.lane) && (!f.dec || x.decision === f.dec) &&
      (!f.ai || (f.ai === "follow" ? x.followed_ai === 1 : x.followed_ai === 0)) && (!f.kind || (f.kind === "sim" ? x.is_simulated_human : !x.is_simulated_human)));
    const sel = (id, opts, val) => `<select class="chip" id="${id}">${opts.map(([k, t]) => `<option value="${k}" ${val === k ? "selected" : ""}>${t}</option>`).join("")}</select>`;
    v.innerHTML = `<h1>Riwayat Keputusan</h1><p class="sub">Setiap keputusan petugas berdampingan dengan rekomendasi AI saat itu (juga tercatat di audit hash-chain).</p>
      <div class="kpis">
        <div class="kpi"><div class="k">Keputusan</div><div class="v">${ok.decisions}</div><div class="s">nyata + tersimulasi</div></div>
        <div class="kpi"><div class="k">Mengikuti AI ${tip(TIP.follow)}</div><div class="v">${pct(ok.followed_ai_share)}</div><div class="s">${ok.overrides} override</div></div>
        <div class="kpi"><div class="k">Mengikuti AI (manusia nyata)</div><div class="v">${pct(ok.followed_ai_share_real_human)}</div><div class="s">tanpa proxy</div></div>
        <div class="kpi"><div class="k">Diputuskan dalam target ${tip(TIP.wait)}</div><div class="v">${pct(ok.decided_within_target_share)}</div><div class="s">waktu tunggu ≤ target</div></div>
      </div>
      <div class="bar">${sel("f-lane", [["", "Semua jalur"], ["GREEN", "HIJAU"], ["YELLOW", "KUNING"], ["RED", "MERAH"]], f.lane)}
        ${sel("f-dec", [["", "Semua keputusan"], ["APPROVE", "Setujui"], ["HOLD", "Tahan"], ["REJECT", "Tolak"]], f.dec)}
        ${sel("f-ai", [["", "AI vs petugas"], ["follow", "Mengikuti AI"], ["over", "Override AI"]], f.ai)}
        ${sel("f-kind", [["", "Semua petugas"], ["real", "Manusia nyata"], ["sim", "Tersimulasi"]], f.kind)}
        <span class="muted" style="margin-left:auto">${rows.length} dari ${log.decisions.length} keputusan</span></div>
      ${rows.length ? `<table class="t"><thead><tr><th>Waktu</th><th>Deklarasi</th><th>Keputusan</th><th>Jalur final</th><th>Rekomendasi AI</th><th>AI vs petugas</th><th>Tunggu</th><th>Petugas</th><th>Catatan</th></tr></thead><tbody>
      ${rows.map((x) => `<tr><td>${waktu(x.decided_at)}</td><td><a href="#/deklarasi/${encodeURIComponent(x.declaration_no)}"><b>${esc((ref[x.declaration_no] || {}).shipment_ref || x.declaration_no)}</b></a><div class="srcv">${esc(x.declaration_no)}</div></td>
        <td>${esc(DEC[x.decision] || x.decision)}</td><td>${laneBadge(x.final_lane)}</td><td>${esc(x.ai_recommendation || "-")}</td>
        <td>${x.followed_ai == null ? "-" : x.followed_ai ? `<span class="st st-ok">Mengikuti AI</span>` : `<span class="st st-warn">Override AI</span>`}</td>
        <td>${x.wait_h == null ? "-" : jam(x.wait_h)}</td><td>${esc(x.officer)}<div class="srcv">${x.is_simulated_human ? "tersimulasi" : "manusia nyata"}</div></td><td>${esc(x.notes || "-")}</td></tr>`).join("")}</tbody></table>`
      : `<div class="empty">Belum ada keputusan yang cocok dengan filter.</div>`}`;
    [["f-lane", "lane"], ["f-dec", "dec"], ["f-ai", "ai"], ["f-kind", "kind"]].forEach(([id, k]) => ($("#" + id).onchange = (ev) => { S.hf[k] = ev.target.value; pageHistory(); }));
  } catch (e) { v.innerHTML = errBox(e); }
}

/* ------------------------------------------------------------------ halaman: belajar dari petugas (F) */
async function pageLearn() {
  setCrumbs([["Kecerdasan", "#/belajar"], ["Belajar dari Petugas", ""]]);
  const v = $("#view");
  try {
    await loadCommon();
    const L = await api("GET", "/customs/api/policy-learning");
    const applied = Object.keys(L.applied || {});
    v.innerHTML = `<h1>Belajar dari Petugas</h1>
      <p class="sub">AI mempelajari kapan petugas mengoreksi rekomendasinya, lalu <b>mengusulkan</b> perubahan ambang aturan. Usulan baru berlaku bila Customs Officer menyetujui dengan alasan; semua tercatat di audit dan hilang saat simulasi di-reset.</p>
      ${applied.length ? `<div class="insight"><div class="ic">!</div><div><div class="lbl">Ambang aktif berbeda dari default</div>${applied.map((k) => `${esc(k)}: ${esc(L.defaults[k])} → <b>${esc(L.applied[k])}</b>`).join(" · ")}
        <div style="margin-top:8px"><button class="btn sm" id="reset">Kembalikan ke default</button></div></div></div>` : ""}
      <h3>Usulan</h3>
      ${L.suggestions.length ? L.suggestions.map((s) => `<div class="sug"><div class="ttl">Aturan ${esc(s.rule)} terlalu ketat menurut petugas</div>
        <div class="chg"><span class="from">${esc(s.current_text)}</span> → <b>${esc(s.proposed_text)}</b></div>
        <div class="muted" style="font-size:14.5px;line-height:1.5">${esc(s.evidence)} Keyakinan: ${esc(s.confidence)}. ${esc(s.effect)}</div>
        <div style="display:flex;gap:10px;margin-top:10px"><input class="field" id="n-${esc(s.rule)}" placeholder="Alasan menyetujui (wajib)"><button class="btn dark" data-apply="${esc(s.rule)}">Setujui usulan</button></div></div>`).join("")
        : `<div class="empty">Belum ada usulan. Usulan muncul bila petugas menurunkan jalur pada ≥ ${L.min_decisions} keputusan Setujui untuk aturan yang sama (≥ 60% dari keputusan itu).</div>`}
      <h3 style="margin-top:22px">Statistik per aturan</h3>
      ${L.rules.length ? `<table class="t"><thead><tr><th>Aturan</th><th>Keputusan Setujui</th><th>Mengikuti</th><th>Jalur diturunkan</th><th>Jalur dinaikkan</th><th>Tingkat override</th><th>Contoh</th></tr></thead><tbody>
        ${L.rules.map((r) => `<tr><td><b>${esc(r.rule)}</b></td><td>${r.decisions}</td><td>${r.followed}</td><td>${r.lowered}</td><td>${r.raised}</td><td>${pct(r.override_rate)}</td><td class="srcv">${esc(r.examples.join(", "))}</td></tr>`).join("")}</tbody></table>`
        : `<div class="empty">Belum ada keputusan Setujui dengan aturan terpicu.</div>`}
      <h3 style="margin-top:22px">Ambang yang berlaku</h3>
      <table class="t"><thead><tr><th>Kunci</th><th>Default</th><th>Aktif</th></tr></thead><tbody>${Object.keys(L.thresholds).map((k) => `<tr><td>${esc(k)}</td><td>${esc(L.defaults[k])}</td><td>${L.thresholds[k] !== L.defaults[k] ? `<b>${esc(L.thresholds[k])}</b>` : esc(L.thresholds[k])}</td></tr>`).join("")}</tbody></table>`;
    v.querySelectorAll("[data-apply]").forEach((b) => (b.onclick = async () => {
      const rule = b.dataset.apply, notes = $("#n-" + rule).value.trim();
      if (!notes) { toast("Isi alasan dulu sebelum menyetujui usulan.", true); return; }
      try { const r = await api("POST", "/customs/api/policy-learning/apply", { rule, officer: S.user, notes }, true);
        toast(`Ambang ${rule} diubah. ${r.requeued.length} deklarasi di antrian dinilai ulang.`); pageLearn(); }
      catch (err) { toast(err.message, true); }
    }));
    const rs = $("#reset");
    if (rs) rs.onclick = async () => { try { await api("POST", "/customs/api/policy-learning/reset", {}, true); toast("Ambang dikembalikan ke default."); pageLearn(); } catch (err) { toast(err.message, true); } };
  } catch (e) { v.innerHTML = errBox(e); }
}

/* ------------------------------------------------------------------ halaman: model risiko */
async function pageModel() {
  setCrumbs([["Kecerdasan", "#/belajar"], ["Model Risiko", ""]]);
  const v = $("#view");
  try {
    await loadCommon();
    const [m, pr] = await Promise.all([api("GET", "/customs/api/risk-model"), api("GET", "/customs/api/policy-rules")]);
    v.innerHTML = `<h1>Model Risiko</h1><p class="sub">Isolation Forest mencari deklarasi yang tidak biasa dibanding ${fmtN(m.n_history)} deklarasi historis sintetis; aturan P1–P9 menerjemahkannya menjadi jalur.</p>
      <div class="kpis">
        <div class="kpi"><div class="k">ROC-AUC ${tip("Kemampuan skor memisahkan deklarasi bermasalah vs normal. 0,5 = acak, 1 = sempurna.")}</div><div class="v">${fmtN(m.roc_auc_anomaly_score, 3)}</div></div>
        <div class="kpi"><div class="k">Recall flag ${tip("Dari semua pelanggaran, berapa persen ditandai KUNING/MERAH.")}</div><div class="v">${pct(m.flag_recall, 1)}</div></div>
        <div class="kpi"><div class="k">Precision flag ${tip("Dari semua yang ditandai KUNING/MERAH, berapa persen benar melanggar.")}</div><div class="v">${pct(m.flag_precision, 1)}</div></div>
        <div class="kpi"><div class="k">Precision MERAH ${tip("Dari semua yang ditandai MERAH, berapa persen benar melanggar.")}</div><div class="v">${pct(m.red_precision, 1)}</div></div>
        <div class="kpi"><div class="k">Pelanggaran historis</div><div class="v">${pct(m.violation_rate, 1)}</div></div>
      </div>
      <div class="grid2"><div class="panel"><div class="ph"><h2>Coba sendiri (what-if)</h2><span class="src">tidak menyimpan apa pun</span></div>
        <div class="meters">
          <label>Kode HS<select class="field" id="w-hs">${["8517.13", "8542.31", "2915.12", "7208.51", "5208.52", "8483.40"].map((x) => `<option>${x}</option>`).join("")}</select></label>
          <label>Negara asal<select class="field" id="w-or">${["China", "India", "Vietnam", "Japan", "South Korea", "UAE"].map((x) => `<option>${x}</option>`).join("")}</select></label>
          <label>Berat kotor (kg)<input class="field" id="w-kg" type="number" value="16000"></label>
          <label>Nilai pabean (USD)<input class="field" id="w-usd" type="number" value="210000"></label>
          <label>Kontainer<input class="field" id="w-ct" type="number" value="4"></label>
          <label>Konsistensi dokumen<input class="field" id="w-dc" type="number" step="0.05" min="0.5" max="1" value="1"></label>
        </div><label style="display:flex;gap:8px;align-items:center"><input type="checkbox" id="w-pm" checked> Ada izin impor</label>
        <button class="btn dark" id="w-go" style="margin-top:12px">Nilai risiko</button><div id="w-out" style="margin-top:14px"></div></div>
      <div class="panel"><div class="ph"><h2>Aturan P1–P9</h2></div>${pr.rules.map((r) => `<div class="rule"><b>${esc(r.id)}</b> ${laneBadge(r.lane)} ${esc(r.rule)}</div>`).join("")}
        <p class="muted" style="font-size:14px;margin-top:10px">${esc(pr.note)}</p></div></div>`;
    $("#w-go").onclick = async () => {
      const body = { hs_code: $("#w-hs").value, origin_country: $("#w-or").value, gross_weight_kg: +$("#w-kg").value, customs_value_usd: +$("#w-usd").value,
        containers: +$("#w-ct").value, has_permit: $("#w-pm").checked, doc_consistency: +$("#w-dc").value, importer_score: 0.85 };
      try { const r = await api("POST", "/customs/api/risk/what-if", body);
        $("#w-out").innerHTML = `<div class="ai"><div class="lbl">Rekomendasi AI</div>${laneBadge(r.recommended_lane)} ${LANE_MEAN[r.recommended_lane]} · skor ${fmtN(r.anomaly_score, 3)} (persentil ${pct(r.anomaly_percentile)}) · nilai ${fmtN(r.features.value_ratio * 100)}% referensi</div>` +
          r.rule_hits.map((h) => `<div class="rule">${esc(h)}</div>`).join("");
      } catch (err) { $("#w-out").innerHTML = errBox(err); }
    };
    $("#w-go").click();
  } catch (e) { v.innerHTML = errBox(e); }
}

/* ------------------------------------------------------------------ halaman: pesan A2A */
async function pageMessages() {
  setCrumbs([["Ekosistem", "#/pesan"], ["Agen & Pesan A2A", ""]], `<span>Diperbarui otomatis tiap 5 detik</span>`);
  const v = $("#view");
  try {
    await loadCommon();
    const [f, reqs, ag] = await Promise.all([api("GET", "/customs/api/a2a-feed?limit=300"), api("GET", "/customs/api/document-requests"), api("GET", "/agents/status")]);
    const msgs = f.messages.filter((m) => m.sender.startsWith("customs.") || m.receiver.startsWith("customs.")).reverse();
    v.innerHTML = `<h1>Agen &amp; Pesan A2A</h1><p class="sub">Dua agen AI Customs dan pesan mereka dengan perusahaan lain lewat message bus Control Center. Baris ungu = permintaan dokumen verification_agent ke ImportExport.</p>
      <div class="agents">${ag.agents.map((a) => `<div class="agent"><div class="nm">${esc(a.address)} <span class="st ${a.state === "idle" ? "st-ok" : ""}">${esc(a.state)}</span></div>
        <div class="rl">${esc(a.role)}</div><div class="nums"><span>Pesan diterima <b>${a.handled}</b></span><span>Pesan dikirim <b>${a.sent}</b></span><span>Aktif terakhir <b>${waktu(a.last_active)}</b></span></div>
        ${a.last_decision ? `<div class="srcv" style="margin-top:8px">Keputusan terakhir: ${esc(typeof a.last_decision === "object" ? (a.last_decision.action || JSON.stringify(a.last_decision)) : a.last_decision)}</div>` : ""}</div>`).join("")}</div>
      ${reqs.requests.length ? `<div class="panel"><div class="ph"><h2>Permintaan dokumen ke ImportExport</h2></div>
        <table class="t"><thead><tr><th>Waktu</th><th>Shipment</th><th>Dokumen</th><th>Cara menyelesaikan</th><th>Oleh</th><th>Pesan</th></tr></thead><tbody>
        ${reqs.requests.map((r) => `<tr><td>${waktu(r.requested_at)}</td><td><b>${esc(r.shipment_ref)}</b></td><td>${esc(r.documents.map((x) => x.document).join(", "))}<div class="srcv">${esc(r.documents.map((x) => x.reason).join("; "))}</div></td>
          <td class="srcv">${esc((r.resolution || []).join("; ") || "-")}</td><td>${esc(r.requested_by)}</td><td>${esc(r.message_id)}</td></tr>`).join("")}</tbody></table></div>` : ""}
      ${msgs.length ? `<table class="t"><thead><tr><th>#</th><th>Waktu sim</th><th>Tipe</th><th>Pengirim → Penerima</th><th>Task</th><th>Isi singkat</th><th>Status</th></tr></thead><tbody>
      ${msgs.map((m) => `<tr class="${m.task === "document_request" ? "msgreq" : ""}"><td>${m.id}</td><td>${clockH(m.sim_time_h)}</td><td><b>${esc(m.message_type)}</b></td>
        <td>${esc(m.sender)}<div class="srcv">→ ${esc(m.receiver)}</div></td><td>${esc(m.task)}</td>
        <td class="srcv">${esc(summarize(m))}</td><td><span class="st ${m.status === "DELIVERED" ? "st-ok" : "st-fail"}">${esc(m.status)}</span></td></tr>`).join("")}</tbody></table>`
      : `<div class="empty">Belum ada pesan yang melibatkan Customs.</div>`}`;
  } catch (e) { v.innerHTML = errBox(e); }
}
function summarize(m) {
  const p = m.payload || {};
  if (m.task === "document_request") return `${p.shipment_ref}: ${(p.requested_documents || []).map((x) => x.document).join(", ")}` + (p.how_to_resolve ? ` · ${p.how_to_resolve.join("; ")}` : "");
  if (m.task === "customs_release") return `${p.shipment_ref}: ${p.status}${p.lane ? " jalur " + p.lane : ""}`;
  if (m.task === "customs_declaration") return `${p.shipment_ref}: HS ${p.hs_code}, USD ${fmtN(p.customs_value_usd)}`;
  if (m.task === "cargo_manifest") return `manifest ${p.vessel_id}: ${(p.items || []).length} B/L`;
  return p.shipment_ref || p.vessel_id || "";
}

/* ------------------------------------------------------------------ halaman: audit */
async function pageAudit() {
  setCrumbs([["Ekosistem", "#/pesan"], ["Audit & Governance", ""]]);
  const v = $("#view");
  try {
    await loadCommon();
    const [a, g] = await Promise.all([api("GET", "/audit?limit=200"), api("GET", "/governance")]);
    v.innerHTML = `<h1>Audit & Governance</h1><p class="sub">Jejak audit hash-chain (tamper-evident). Entri OFFICER_* memuat rekomendasi AI dan apakah petugas mengikuti atau mengoreksinya.</p>
      <div class="${a.chain.valid ? "insight" : "err"}"><div class="ic">${a.chain.valid ? "✓" : "!"}</div><div><div class="lbl">Hash-chain ${a.chain.valid ? "valid" : "rusak"}</div>${a.chain.entries} entri tercatat.</div></div>
      <div class="grid2"><div><table class="t"><thead><tr><th>Seq</th><th>Agen</th><th>Aksi</th><th>Keputusan</th><th>Hash</th></tr></thead><tbody>
        ${a.entries.map((x) => `<tr><td>${x.seq}</td><td>${esc(x.agent)}${x.human_required ? " ✋" : ""}</td><td><b>${esc(x.action)}</b></td><td class="srcv">${esc((x.detail && x.detail.decision) || "")}</td><td class="srcv">${esc(x.hash)}</td></tr>`).join("")}</tbody></table></div>
      <div><div class="panel"><h3>Wajib persetujuan manusia</h3>${g.human_approval_required.map((x) => `<div class="rule">✋ ${esc(x)}</div>`).join("")}</div>
        <div class="panel"><h3>Batasan AI</h3>${g.ai_limits.map((x) => `<div class="rule">${esc(x)}</div>`).join("")}</div>
        <div class="panel"><h3>Data minimization</h3>${g.data_minimization.map((x) => `<div class="rule">${esc(x)}</div>`).join("")}</div></div></div>`;
  } catch (e) { v.innerHTML = errBox(e); }
}


/* ------------------------------------------------------------------ halaman: aturan kebijakan */
async function pageRules() {
  setCrumbs([["Kecerdasan", "#/model"], ["Aturan Kebijakan", ""]]);
  const v = $("#view");
  try {
    await loadCommon();
    const [pr, intel, pl] = await Promise.all([api("GET", "/customs/api/policy-rules"), api("GET", "/customs/api/intel"), api("GET", "/customs/api/policy-learning")]);
    const changed = Object.keys(pl.applied || {}).length;
    v.innerHTML = `<h1>Aturan Kebijakan</h1><p class="sub">Aturan P1–P9 yang menerjemahkan skor AI menjadi jalur. Aturan MERAH dicek lebih dulu; bila tidak ada, aturan KUNING; bila tidak ada sama sekali → HIJAU.</p>
      <table class="t"><thead><tr><th>Aturan</th><th>Jalur</th><th>Isi aturan</th></tr></thead><tbody>
      ${pr.rules.map((x) => `<tr><td><b>${esc(x.id)}</b></td><td>${laneBadge(x.lane)}</td><td>${esc(x.rule)}</td></tr>`).join("")}</tbody></table>
      <div class="grid2" style="margin-top:18px"><div class="panel"><h3>Target waktu layanan per jalur ${tip(TIP.wait)}</h3>
        ${Object.entries(pr.lane_hours).map(([k, h]) => `<div class="rule">${laneBadge(k)} ${jam(h)}</div>`).join("")}
        <div class="rule muted">${esc(pr.note)}</div></div>
      <div class="panel"><h3>Ambang yang sedang dipakai</h3><div class="rule">${changed ? `Ada ambang yang diubah petugas lewat <a href="#/belajar"><b>Belajar dari Petugas</b></a>.` : "Semua ambang masih default."}</div></div></div>
      <div class="panel"><h3>Nota hasil intelijen aktif <span class="muted">(rahasia, tidak dibagikan ke perusahaan lain)</span></h3>
        ${intel.alerts.length ? `<div class="tablewrap">${tableOf(intel.alerts)}</div>` : `<div class="empty">Tidak ada nota intelijen aktif.</div>`}</div>`;
  } catch (e) { v.innerHTML = errBox(e); }
}

/* ------------------------------------------------------------------ halaman: data explorer */
const EXPLORE = [
  ["Deklarasi", "/customs/api/declarations"], ["Antrian review", "/customs/api/review-queue"],
  ["Keputusan petugas", "/customs/api/officer/decisions"], ["KPI meja petugas", "/customs/api/officer/kpi"],
  ["Permintaan dokumen", "/customs/api/document-requests"], ["Manifest (BC 1.1)", "/customs/api/manifests"],
  ["Status deklarasi (shared)", "/customs/api/shared/declaration-status"], ["KPI (shared)", "/customs/api/shared/kpi"],
  ["Agent card (A2A)", "/.well-known/agent-card.json"],
];
function tableOf(rows) {
  if (!rows.length) return `<div class="empty">Kosong.</div>`;
  const cols = [...new Set(rows.flatMap((r) => Object.keys(r)))].slice(0, 14);
  const cell = (x) => (x !== null && typeof x === "object" ? JSON.stringify(x) : x);
  return `<table class="t"><thead><tr>${cols.map((c) => `<th>${esc(c)}</th>`).join("")}</tr></thead><tbody>
    ${rows.map((r) => `<tr>${cols.map((c) => `<td class="srcv">${esc(cell(r[c]))}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
}
function firstList(d) {
  if (Array.isArray(d)) return d;
  if (d && typeof d === "object") {
    for (const k of Object.keys(d)) if (Array.isArray(d[k]) && d[k].length && typeof d[k][0] === "object") return d[k];
    if (d.Data) return firstList(d.Data);
    if (Object.values(d).every((x) => x === null || typeof x !== "object")) return [d];
  }
  return null;
}
S.explore = 0;
async function pageData() {
  setCrumbs([["Ekosistem", "#/pesan"], ["Data Explorer", ""]]);
  const v = $("#view");
  try {
    await loadCommon();
    const [label, path] = EXPLORE[S.explore];
    const raw = await api("GET", path);
    const rows = firstList(raw);
    v.innerHTML = `<h1>Data Explorer</h1><p class="sub">Endpoint asli Customs (format data milik Customs sendiri). Perusahaan lain hanya membaca endpoint <i>shared</i> sesuai daftar akses governance.</p>
      <div class="explorer"><div class="list">${EXPLORE.map(([l], i) => `<button class="${i === S.explore ? "on" : ""}" onclick="S.explore=${i};pageData()">${esc(l)}</button>`).join("")}</div>
      <div><div class="call">GET ${esc(S.cfg.api_url || "")}${esc(path)} &nbsp;(header X-API-Key)</div>
        ${rows ? `<h3>Tabel · ${esc(label)} <span class="muted">(${rows.length} baris)</span></h3><div class="tablewrap">${tableOf(rows)}</div>` : ""}
        <details ${rows ? "" : "open"}><summary><b>Respons asli (JSON)</b></summary><pre>${esc(JSON.stringify(raw, null, 2))}</pre></details></div></div>`;
  } catch (e) { v.innerHTML = errBox(e); }
}

/* ------------------------------------------------------------------ koneksi Control Center */
// Di dalam iframe Streamlit (cadangan untuk Streamlit lama) navigasi tab utama diblokir sandbox -> buka tab baru.
const EMBEDDED = (() => { try { return window.top !== window.self; } catch (e) { return true; } })();
const LINK_TARGET = EMBEDDED ? "_blank" : "_self";
const RUN_ST = { RUNNING: ["var(--blue)", "berjalan"], DONE: ["var(--green)", "selesai"], ERROR: ["var(--red)", "gagal"] };
async function ecoBar() {
  const cc = (S.cfg.ecosystem || []).find((x) => x.id === "control_center");
  const go = cc ? `<a class="go" href="${esc(cc.url)}" target="${LINK_TARGET}" rel="noopener">← Kembali ke Control Center</a>` : "";
  let html;
  try {
    const e = await api("GET", "/customs/api/ecosystem-status");
    if (!e.control_center) html = `<span class="dot" style="background:var(--red)"></span>Control Center (port 8000) tidak menjawab · Customs tetap bisa dipakai sendiri`;
    else if (!e.run) html = `<span class="dot" style="background:var(--muted)"></span>Terhubung ke Control Center · belum ada skenario · waktu simulasi <b>${clockH(e.sim_time_h)}</b>`;
    else {
      const [c, t] = RUN_ST[e.run.status] || ["var(--muted)", e.run.status];
      html = `<span class="dot" style="background:${c}"></span>Skenario <b>${esc(e.run.scenario)}</b> · strategi ${esc(e.run.strategy)} · ${t}${e.run.status === "RUNNING" && e.run.step ? " (" + esc(e.run.step) + ")" : ""} · waktu simulasi <b>${clockH(e.sim_time_h)}</b>`;
    }
  } catch (err) { html = `<span class="dot" style="background:var(--red)"></span>${esc(err.message)}`; }
  $("#ecobar").innerHTML = html + go;
}
function ecoLinks() {
  const l = S.cfg.ecosystem || [];
  $("#eco-links").innerHTML = `<div class="grp">Perusahaan lain</div>` + l.map((x) => `<a class="${x.id === "control_center" ? "cc" : ""}" href="${esc(x.url)}" target="${LINK_TARGET}" rel="noopener">${esc(x.name)}<span class="ext">↗</span></a>`).join("");
}

/* ------------------------------------------------------------------ router */
function route() {
  const h = location.hash || "#/";
  const [, page, arg] = h.split("/");
  document.querySelectorAll("#nav a").forEach((a) => a.classList.toggle("on", a.dataset.r === (page || "home") || (page === "deklarasi" && a.dataset.r === "antrian")));
  clearInterval(S.timer);
  const map = { "": pageHome, antrian: () => pageList("antrian"), semua: () => pageList("semua"), riwayat: pageHistory,
    belajar: pageLearn, model: pageModel, aturan: pageRules, pesan: pageMessages, data: pageData, audit: pageAudit };
  if (page === "deklarasi" && arg) return pageDetail(decodeURIComponent(arg));
  const fn = map[page || ""] || pageHome;
  fn();
  if (["", "antrian", "semua", "pesan"].includes(page || "")) every(5000, () => { if (!document.activeElement || !["INPUT", "SELECT", "TEXTAREA"].includes(document.activeElement.tagName)) fn(); });
}

async function boot() {
  try { S.cfg = await (await fetch("/ui/config.json")).json(); }
  catch (e) { document.body.innerHTML = `<div class="err" style="margin:40px">Server Customs tidak menjawab.</div>`; return; }
  let saved = null; try { saved = localStorage.getItem("customs_user"); } catch (e) { /* storage diblokir */ }
  const start = () => { $("#me-name").textContent = S.user; $("#me-av").textContent = S.user.slice(0, 2).toUpperCase(); $("#login").classList.add("hidden"); route(); };
  if (saved) { S.user = saved; start(); } else $("#login").classList.remove("hidden");
  $("#login-form").onsubmit = (ev) => { ev.preventDefault(); S.user = $("#login-name").value.trim() || "demo.customs"; try { localStorage.setItem("customs_user", S.user); } catch (e) { /* */ } start(); };
  window.addEventListener("hashchange", route);
  ecoLinks(); ecoBar(); setInterval(ecoBar, 5000);
  $("#search").addEventListener("keydown", (ev) => { if (ev.key === "Enter") { S.q = ev.target.value; location.hash = "#/semua"; route(); } });
  $("#auto-toggle").onchange = async (ev) => {
    try { await api("POST", "/admin/config", { auto_officer: ev.target.checked }); toast(ev.target.checked ? "Proxy petugas tersimulasi AKTIF (untuk evaluasi KPI)." : "Petugas manusia yang memutuskan."); route(); }
    catch (err) { toast(err.message, true); ev.target.checked = !ev.target.checked; }
  };
}
boot();
