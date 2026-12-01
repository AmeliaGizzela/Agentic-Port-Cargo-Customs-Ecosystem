"""Analisis lanjutan Customs yang menghubungkan data perusahaan lain (semua read-only / rekomendasi saja).

A. cross_check      : cek silang 3 sumber - deklarasi (ImportExport -> Customs), dokumen asli hasil NLP ImportExport
                      (resource `dokumen`, hanya untuk Customs), dan manifest kapal OceanLine (BC 1.1).
B. counterfactual   : "apa yang membuat jalur turun" - perubahan minimal yang membuat rekomendasi AI berubah.
E. eta_deadline     : tenggat keputusan dari ETA kapal di manifest OceanLine (kontainer selesai bongkar).
F. override_learning: belajar dari koreksi petugas -> usulan ambang aturan; hanya diterapkan bila petugas menyetujui.

Tidak ada fungsi di sini yang mengubah status deklarasi; keputusan tetap di OfficerDesk (petugas).
"""
from __future__ import annotations

import json
import xml.etree.ElementTree as ET

from enterprises.customs.risk_model import DEFAULT_THRESHOLDS

LANE_RANK = {"GREEN": 0, "YELLOW": 1, "RED": 2}
LANE_ID = {"GREEN": "HIJAU", "YELLOW": "KUNING", "RED": "MERAH"}
DOC_LABEL = {"INVOICE": "Invoice", "PACKING_LIST": "Packing list", "BILL_OF_LADING": "B/L",
             "CERT_ORIGIN": "Surat keterangan asal (COO)", "IMPORT_PERMIT": "Izin impor", "INSURANCE": "Asuransi"}
DISCHARGE_AFTER_ETA_H = 2.0  # sama dengan asumsi OfficerDesk._release_h (bongkar selesai ±2 jam setelah tiba)


# ----------------------------------------------------------------------------- A. cek silang dokumen
def parse_ie_documents(xml_text: str) -> dict:
    """XML ImportExport (/api/xml/dokumen) -> {jenis_dokumen: {fields..., _file, _confidence}}."""
    out = {}
    for el in ET.fromstring(xml_text):
        row = {c.tag: c.text for c in el}
        try:
            fields = json.loads(row.get("hasil_ekstraksi") or "{}")
        except ValueError:
            fields = {}
        fields["_file"] = row.get("nama_file")
        fields["_confidence"] = float(row.get("keyakinan") or 0)
        out[row.get("jenis_prediksi") or "LAINNYA"] = fields
    return out


def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def _row(field: str, declared, sources: list[tuple[str, object]], status: str, note: str) -> dict:
    return {"field": field, "declared": declared, "sources": [{"source": s, "value": v} for s, v in sources],
            "status": status, "note": note}


def cross_check(d: dict, docs: dict, manifest: dict | None, restricted: bool) -> dict:
    """Bandingkan per field. status: ok | warn | fail | missing."""
    inv, pl, bl = docs.get("INVOICE", {}), docs.get("PACKING_LIST", {}), docs.get("BILL_OF_LADING", {})
    coo, permit = docs.get("CERT_ORIGIN", {}), docs.get("IMPORT_PERMIT", {})
    rows = []

    # nilai pabean vs invoice
    v_inv = _num(inv.get("total_value_usd"))
    if v_inv is None:
        rows.append(_row("Nilai pabean (USD)", d["customs_value_usd"], [], "missing", "Invoice tidak ditemukan / tanpa nilai"))
    else:
        diff = abs(v_inv - float(d["customs_value_usd"])) / max(v_inv, 1)
        rows.append(_row("Nilai pabean (USD)", d["customs_value_usd"], [("Invoice (ImportExport)", v_inv)],
                         "ok" if diff <= 0.01 else "fail",
                         "Sama dengan invoice" if diff <= 0.01 else f"Beda {diff:.0%} dari invoice"))

    # HS code
    hs_src = [(f"{DOC_LABEL.get(k, k)} (ImportExport)", f.get("hs_code")) for k, f in docs.items() if f.get("hs_code")]
    if manifest and manifest.get("hs_code"):
        hs_src.append(("Manifest (OceanLine)", manifest["hs_code"]))
    bad = [s for s, v in hs_src if v != d["hs_code"]]
    rows.append(_row("Kode HS", d["hs_code"], hs_src, "missing" if not hs_src else ("fail" if bad else "ok"),
                     "Semua sumber sama" if hs_src and not bad else (f"Berbeda di: {', '.join(bad)}" if bad else "Tidak ada sumber")))

    # negara asal
    org_src = [(f"{DOC_LABEL.get(k, k)} (ImportExport)", f.get("origin")) for k, f in docs.items() if f.get("origin")]
    bad = [s for s, v in org_src if (v or "").strip().lower() != str(d["origin_country"]).lower()]
    rows.append(_row("Negara asal", d["origin_country"], org_src, "missing" if not org_src else ("fail" if bad else "ok"),
                     "Semua sumber sama" if org_src and not bad else (f"Berbeda di: {', '.join(bad)}" if bad else "Tidak ada sumber")))

    # berat kotor: PL, B/L, manifest (toleransi 2% = peringatan, >5% = tidak cocok; sama dengan rule engine ImportExport)
    w_src = [("Packing list (ImportExport)", _num(pl.get("gross_weight_kg"))),
             ("B/L (ImportExport)", _num(bl.get("gross_weight_kg")))]
    if manifest:
        w_src.append(("Manifest (OceanLine)", _num(manifest.get("gross_weight_kg"))))
    w_src = [(s, v) for s, v in w_src if v is not None]
    dw = float(d["gross_weight_kg"])
    worst = max((abs(v - dw) / max(dw, 1) for _, v in w_src), default=None)
    if worst is None:
        rows.append(_row("Berat kotor (kg)", dw, [], "missing", "Tidak ada sumber berat"))
    else:
        st = "ok" if worst <= 0.005 else ("warn" if worst <= 0.05 else "fail")
        rows.append(_row("Berat kotor (kg)", dw, w_src, st,
                         "Semua sumber sama" if st == "ok" else f"Selisih terbesar {worst:.1%} dari deklarasi"))

    # jumlah kontainer
    c_src = [("Packing list (ImportExport)", _num(pl.get("containers"))), ("B/L (ImportExport)", _num(bl.get("containers")))]
    if manifest:
        c_src.append(("Manifest (OceanLine)", _num(manifest.get("containers"))))
    c_src = [(s, int(v)) for s, v in c_src if v is not None]
    bad = [s for s, v in c_src if v != int(d["containers"])]
    rows.append(_row("Jumlah kontainer", int(d["containers"]), c_src, "missing" if not c_src else ("fail" if bad else "ok"),
                     "Semua sumber sama" if c_src and not bad else (f"Berbeda di: {', '.join(bad)}" if bad else "Tidak ada sumber")))

    # consignee
    cs = [(f"{DOC_LABEL.get(k, k)} (ImportExport)", f.get("consignee")) for k, f in docs.items() if f.get("consignee")]
    if manifest and manifest.get("consignee"):
        cs.append(("Manifest (OceanLine)", manifest["consignee"]))
    bad = [s for s, v in cs if (v or "").strip() != d["importer"]]
    rows.append(_row("Importir / consignee", d["importer"], cs, "missing" if not cs else ("fail" if bad else "ok"),
                     "Semua sumber sama" if cs and not bad else (f"Berbeda di: {', '.join(bad)}" if bad else "Tidak ada sumber")))

    # nomor B/L
    b_src = [("B/L (ImportExport)", bl.get("bl_no"))] if bl.get("bl_no") else []
    if manifest:
        b_src.append(("Manifest (OceanLine)", manifest.get("bl_no")))
    bad = [s for s, v in b_src if v != d["bl_no"]]
    rows.append(_row("Nomor B/L", d["bl_no"], b_src, "missing" if not b_src else ("fail" if bad else "ok"),
                     "Cocok" if b_src and not bad else (f"Berbeda di: {', '.join(bad)}" if bad else "Tidak ada sumber")))

    # izin impor (lartas)
    if restricted:
        ok = bool(permit.get("permit_no"))
        rows.append(_row("Izin impor (lartas)", d.get("permit_no") or ("ada" if d.get("has_permit") else "tidak ada"),
                         [("Izin impor (ImportExport)", permit.get("permit_no"))] if permit else [],
                         "ok" if ok else "missing", "Izin impor terlampir" if ok else "Komoditas lartas tanpa izin impor"))

    # COO untuk klaim FTA
    if d.get("fta_scheme"):
        ok = bool(coo)
        rows.append(_row(f"COO skema {d['fta_scheme']}", d["fta_scheme"],
                         [("COO (ImportExport)", coo.get("scheme"))] if coo else [], "ok" if ok else "missing",
                         "COO terlampir" if ok else "Klaim tarif preferensi tanpa COO"))

    counts = {k: sum(r["status"] == k for r in rows) for k in ("ok", "warn", "fail", "missing")}
    if counts["fail"] or counts["missing"]:
        summary = (f"{counts['fail']} field tidak cocok dan {counts['missing']} data kurang dari {len(rows)} pemeriksaan "
                   "lintas ImportExport dan OceanLine.")
    elif counts["warn"]:
        summary = f"Semua cocok, {counts['warn']} selisih kecil masih dalam toleransi (perlu dicatat)."
    else:
        summary = f"Semua {len(rows)} field cocok di deklarasi, dokumen ImportExport, dan manifest OceanLine."
    return {"rows": rows, "counts": counts, "summary": summary,
            "documents": {k: {"file": v.get("_file"), "confidence": v.get("_confidence")} for k, v in docs.items()},
            "manifest_found": manifest is not None}


# ----------------------------------------------------------------------------- B. counterfactual
def _usd(x: float) -> str:
    return f"USD {x:,.0f}".replace(",", ".")


def counterfactual(model, d: dict, importer_score: float, intel_hit: bool, manifest_ok: bool,
                   thresholds: dict | None = None) -> dict:
    """Perubahan minimal yang mengubah rekomendasi (jalur turun) atau menghapus aturan yang terpicu.
    Memakai model & aturan yang sama (deterministik), tidak mengubah apa pun."""
    base = {**d, "importer_score": importer_score, "has_permit": bool(d["has_permit"])}

    def run(x, intel=intel_hit, man=manifest_ok):
        a = model.assess(x, intel_hit=intel, manifest_ok=man, thresholds=thresholds)
        return a["recommended_lane"], {h.split(" ", 1)[0] for h in a["rule_hits"] if h[:1] == "P"}

    now, rules_now = run(base)
    cands = []
    restricted = int(model.ref[d["hs_code"]]["restricted"]) == 1
    ref_value = float(model.ref[d["hs_code"]]["ref_unit_value_usd_per_kg"]) * float(d["gross_weight_kg"])
    if restricted and not base["has_permit"]:
        cands.append(("permit", "Lampirkan izin impor (lartas)", {**base, "has_permit": True}, intel_hit, manifest_ok,
                      True, "IMPORT_PERMIT"))
    if float(base.get("doc_consistency") or 1) < 1.0:
        cands.append(("consistency", "Kirim invoice & packing list yang konsisten satu sama lain",
                      {**base, "doc_consistency": 1.0}, intel_hit, manifest_ok, True, "INVOICE + PACKING_LIST"))
    if not manifest_ok:
        cands.append(("manifest", "Samakan deklarasi dengan manifest kapal (B/L, kontainer, berat)", base, intel_hit,
                      True, True, None))
    # nilai pabean: nilai terkecil (kelipatan 1% harga referensi) untuk tiap jalur yang lebih rendah
    cur = float(d["customs_value_usd"])
    reached = set()
    for pct in range(int(cur / max(ref_value, 1) * 100) + 1, 151):
        val = ref_value * pct / 100
        if val <= cur:
            continue
        lane, _ = run({**base, "customs_value_usd": val})
        if LANE_RANK[lane] < LANE_RANK[now] and lane not in reached:
            reached.add(lane)
            cands.append((f"value_{lane}", f"Nilai pabean dikoreksi ke ≥ {_usd(val)} ({pct}% harga referensi)",
                          {**base, "customs_value_usd": val}, intel_hit, manifest_ok, False, None))
            if lane == "GREEN":
                break
    if intel_hit:
        cands.append(("intel", "Nota intelijen dicabut oleh unit intelijen (bukan wewenang importir)", base, False,
                      manifest_ok, False, None))

    out = []
    for key, text, x, intel, man, importer_can_fix, doc in cands:
        lane, rules = run(x, intel, man)
        removed = sorted(rules_now - rules)
        if LANE_RANK[lane] < LANE_RANK[now] or removed:
            out.append({"key": key, "change": text, "new_lane": lane, "removes_rules": removed,
                        "lane_changes": LANE_RANK[lane] < LANE_RANK[now], "importer_can_fix": importer_can_fix,
                        "document": doc, "remaining_rules": sorted(rules)})
    fixable = [c for c in cands if c[5]]
    combo_lane = None
    if len(fixable) > 1:
        x, man = dict(base), manifest_ok
        for c in fixable:
            x.update({k: v for k, v in c[2].items() if k in ("has_permit", "doc_consistency")})
            man = man or c[4]
        combo_lane = run(x, intel_hit, man)[0]
    lowering = [o for o in out if o["lane_changes"]]
    if lowering:
        best = min(lowering, key=lambda o: LANE_RANK[o["new_lane"]])
        txt = best["change"][0].lower() + best["change"][1:]
        sentence = f"Saat ini {LANE_ID[now]}. Jika {txt}, AI akan merekomendasikan {LANE_ID[best['new_lane']]}."
    elif now == "GREEN":
        sentence = "Sudah jalur HIJAU; tidak ada perubahan yang diperlukan."
    elif out:
        o = out[0]
        sentence = (f"Saat ini {LANE_ID[now]}. {o['change']} akan menghapus aturan {', '.join(o['removes_rules'])}, "
                    f"tetapi jalur tetap {LANE_ID[o['new_lane']]} karena aturan {', '.join(o['remaining_rules']) or '-'} "
                    "masih terpicu.")
    else:
        sentence = (f"Tidak ada satu perubahan yang menurunkan jalur {LANE_ID[now]}; pola deklarasi tetap tidak biasa "
                    "dibanding histori sehingga tetap perlu diteliti petugas.")
    return {"current_lane": now, "current_rules": sorted(rules_now), "options": out,
            "combined_fixable_lane": combo_lane, "summary": sentence}


# ----------------------------------------------------------------------------- E. tenggat dari ETA kapal
def _durasi(h: float) -> str:
    """Jam desimal -> teks Indonesia, mis. 1.5 -> '1 jam 30 menit'."""
    m = round(abs(h) * 60)
    j, r = divmod(m, 60)
    return f"{j} jam {r} menit" if j and r else f"{j} jam" if j else f"{r} menit"


def eta_deadline(manifest: dict | None, now_h: float, eta_h: float | None) -> dict | None:
    if not manifest or eta_h is None:
        return None
    discharge = eta_h + DISCHARGE_AFTER_ETA_H
    slack = round(discharge - now_h, 2)
    vid = manifest["vessel_id"]
    if slack < 0:
        state, text = "late", f"Kontainer sudah selesai dibongkar {_durasi(slack)} lalu dan menunggu keputusan di yard."
    elif slack < 1 / 60:
        state, text = "soon", f"Kapal {vid} selesai bongkar sekarang; putuskan segera agar kontainer tidak menumpuk."
    elif slack <= 2:
        state, text = "soon", f"Kapal {vid} selesai bongkar dalam {_durasi(slack)}; putuskan sebelum itu."
    else:
        state, text = "ok", f"Kapal {vid} selesai bongkar dalam {_durasi(slack)}."
    return {"vessel_id": manifest["vessel_id"], "eta_h": round(eta_h, 2), "discharge_h": round(discharge, 2),
            "slack_h": slack, "state": state, "text": text, "source": "Manifest BC 1.1 dari OceanLine"}


# ----------------------------------------------------------------------------- F. belajar dari koreksi petugas
THRESHOLD_RULES = {
    "P3": ("P3_value", "Nilai pabean < {v:.0%} referensi → MERAH", -0.05, 0.20),
    "P4": ("P4_pct", "Anomali persentil ≥ {v:.0%} (+ risiko) → MERAH", 0.01, 0.995),
    "P5": ("P5_pct", "Anomali persentil ≥ {v:.0%} → KUNING", 0.03, 0.97),
    "P6": ("P6_value", "Nilai pabean < {v:.0%} referensi → KUNING", -0.05, 0.30),
    "P7": ("P7_consistency", "Konsistensi dokumen < {v:.2f} → KUNING", -0.05, 0.70),
}
MIN_DECISIONS = 2


def override_learning(decisions: list[dict], thresholds: dict | None = None) -> dict:
    """decisions: baris officer_decisions (dengan ai_rules JSON). Hanya keputusan Setujui yang dianalisis."""
    th = {**DEFAULT_THRESHOLDS, **(thresholds or {})}
    stats: dict[str, dict] = {}
    for x in decisions:
        if x.get("decision") != "APPROVE" or not x.get("ai_lane") or not x.get("ai_rules"):
            continue
        try:
            rules = json.loads(x["ai_rules"])
        except ValueError:
            continue
        lowered = LANE_RANK.get(x["final_lane"], 0) < LANE_RANK.get(x["ai_lane"], 0)
        raised = LANE_RANK.get(x["final_lane"], 0) > LANE_RANK.get(x["ai_lane"], 0)
        for r in rules:
            s = stats.setdefault(r, {"rule": r, "decisions": 0, "followed": 0, "lowered": 0, "raised": 0,
                                     "real_human": 0, "examples": []})
            s["decisions"] += 1
            s["followed"] += int(not lowered and not raised)
            s["lowered"] += int(lowered)
            s["raised"] += int(raised)
            s["real_human"] += int(not x.get("is_simulated_human"))
            if len(s["examples"]) < 3:
                s["examples"].append(x["declaration_no"])
    suggestions = []
    for r, s in sorted(stats.items()):
        n = s["decisions"]
        s["override_rate"] = round((s["lowered"] + s["raised"]) / n, 2) if n else 0
        if r not in THRESHOLD_RULES or n < MIN_DECISIONS:
            continue
        key, text, step, limit = THRESHOLD_RULES[r]
        cur = th[key]
        if s["lowered"] / n >= 0.6:  # petugas sering menurunkan jalur -> aturan terlalu ketat
            new = round(min(cur + step, limit) if step > 0 else max(cur + step, limit), 3)
            if new != cur:
                suggestions.append({
                    "rule": r, "threshold_key": key, "current": cur, "proposed": new,
                    "current_text": text.format(v=cur), "proposed_text": text.format(v=new),
                    "evidence": f"{s['lowered']} dari {n} keputusan Setujui pada aturan {r} diturunkan jalurnya oleh "
                                f"petugas ({', '.join(s['examples'])}).",
                    "confidence": "rendah (data sedikit)" if n < 5 else ("sedang" if n < 15 else "tinggi"),
                    "effect": "Lebih sedikit deklarasi yang ditandai oleh aturan ini; petugas tetap memutuskan."})
    return {"rules": list(stats.values()), "suggestions": suggestions, "thresholds": th,
            "defaults": DEFAULT_THRESHOLDS, "min_decisions": MIN_DECISIONS,
            "note": "Usulan hanya berlaku setelah disetujui Customs Officer; reset simulasi mengembalikan ambang default."}
