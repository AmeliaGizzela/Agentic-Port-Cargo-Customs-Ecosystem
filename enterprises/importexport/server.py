"""ImportExport Corp - server API (port 8004).

Model data: SQL dengan nama tabel/kolom berbahasa Indonesia; tanggal dd/mm/yyyy HH:MM.
Format API native: XML (sistem ERP lama) -> mitra harus melakukan schema mapping.
"""
from __future__ import annotations

import json
import os
import re
import xml.etree.ElementTree as ET

from fastapi import Depends, Header, HTTPException, Request
from fastapi.responses import Response

from common import timeutil as tu
from common.agent_base import EnterpriseContext
from common.config import DATA_DIR, enterprise_db_path, model_dir
from common.db import Database
from common.enterprise_base import create_enterprise_app, make_guard, register_tool
from enterprises.importexport.agents import HUMAN_ROLE, SCHEMA_VERSION, DocumentAgent, IERepo, ProcurementAgent
from enterprises.importexport.doc_nlp import DEFAULT_MIN_CONFIDENCE, DocClassifier, extract_fields

EID = "importexport"
MAX_DOC_BYTES = 200_000  # batas ukuran teks dokumen untuk analisis (cukup untuk dokumen perdagangan berhalaman-halaman)

# IMPORTEXPORT_DB_PATH dipakai test agar tidak menyentuh database server yang sedang berjalan.
db = Database(os.environ.get("IMPORTEXPORT_DB_PATH") or enterprise_db_path(EID))
ctx = EnterpriseContext(EID, db, audit_table="log_audit")
repo = IERepo(db)
clf = DocClassifier(model_dir(EID), DATA_DIR / "importexport" / "doc_training.csv").load_or_train()


def _min_confidence() -> float:
    """Ambang keyakinan klasifikasi dokumen dari kebijakan (governance.json -> decision_policy.min_doc_confidence)."""
    return float(ctx.governance.get("decision_policy", {}).get("min_doc_confidence", DEFAULT_MIN_CONFIDENCE))


def reset() -> None:
    """Kembalikan database ke data sintetis awal. Dikerjakan di bawah kunci database supaya dashboard yang sedang
    auto-refresh tidak pernah melihat tabel yang hilang / setengah terisi."""
    with db.lock:
        db.drop_all()
        repo.__init__(db)
        repo.seed(clf, _min_confidence())
        ctx.ensure_audit_table()  # drop_all() ikut menghapus log_audit; tanpa ini audit pertama gagal (500, bukan 403)
        db.execute(f"PRAGMA user_version={int(SCHEMA_VERSION)}")


if db.scalar("PRAGMA user_version") != SCHEMA_VERSION or not db.scalar("SELECT COUNT(*) FROM pesanan_pembelian"):
    reset()
ctx.audit("gateway", "STARTUP", {"decision": "Server ImportExport aktif", "schema_version": SCHEMA_VERSION,
                                 "pengiriman": db.scalar("SELECT COUNT(*) FROM pengiriman")})

document_agent, procurement_agent = DocumentAgent(ctx, repo, clf), ProcurementAgent(ctx, repo)
agents = [document_agent, procurement_agent]
app = create_enterprise_app(ctx, agents, reset,
                            description="ImportExport Corp - Purchase order, document NLP & readiness, trucking "
                                        "contracts. Format native: XML + skema bahasa Indonesia.")

# Karakter yang tidak sah di XML 1.0 (mis. karakter kontrol dari dokumen hasil OCR) diganti agar respons selalu bisa diparse.
_XML_ILLEGAL = re.compile("[^\x09\x0A\x0D\x20-퟿-�\U00010000-\U0010FFFF]")


def _xml_text(v) -> str:
    if v is None:
        return ""
    s = json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else str(v)
    return _XML_ILLEGAL.sub("�", s)


def to_xml(root_tag: str, item_tag: str, rows: list[dict], attrs: dict | None = None) -> Response:
    root = ET.Element(root_tag, attrib={k: _xml_text(v) for k, v in (attrs or {}).items()})
    for r in rows:
        el = ET.SubElement(root, item_tag)
        for k, v in r.items():
            ET.SubElement(el, k).text = _xml_text(v)
    ET.indent(root)
    # bytes UTF-8 + charset eksplisit: deklarasi XML dan header selalu konsisten di semua sistem operasi
    return Response(content=ET.tostring(root, encoding="utf-8", xml_declaration=True),
                    media_type="application/xml; charset=utf-8")


def _human_action(fn, *args) -> dict:
    """Jalankan aksi petugas di bawah kunci agen dan petakan kesalahan domain ke kode HTTP yang jelas."""
    try:
        with ctx.lock:
            return fn(*args)
    except PermissionError as exc:
        raise HTTPException(403, str(exc)) from None
    except KeyError as exc:
        raise HTTPException(404, f"Tidak ditemukan: {exc.args[0] if exc.args else exc}") from None
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from None
    except RuntimeError as exc:
        raise HTTPException(503, str(exc)) from None


@app.get("/api/xml/pesanan", tags=["native"])
def pesanan(consumer: str = Depends(make_guard(ctx, "pesanan"))):
    return to_xml("DaftarPesananPembelian", "Pesanan", db.query("SELECT * FROM pesanan_pembelian ORDER BY nomor_po"))


@app.get("/api/xml/pengiriman", tags=["native"])
def pengiriman(consumer: str = Depends(make_guard(ctx, "pengiriman"))):
    return to_xml("DaftarPengiriman", "Pengiriman", repo.shipments(), {"waktu_simulasi": tu.to_id(ctx.now())})


@app.get("/api/xml/dokumen", tags=["native"])
def dokumen(id_pengiriman: str | None = None, consumer: str = Depends(make_guard(ctx, "dokumen"))):
    rows = db.query("SELECT id_dokumen,id_pengiriman,nama_file,jenis_prediksi,keyakinan,hasil_ekstraksi,diterima_pada "
                    "FROM dokumen ORDER BY id_dokumen")
    rows = [r for r in rows if id_pengiriman in (None, r["id_pengiriman"])]
    return to_xml("DaftarDokumen", "Dokumen", rows)


@app.get("/api/xml/dokumen/teks", tags=["native"])
def dokumen_teks(id_dokumen: str, consumer: str = Depends(make_guard(ctx, "dokumen"))):
    """Isi lengkap satu dokumen. Resource 'dokumen': hanya pemilik & Customs (data minimization)."""
    r = db.one("SELECT * FROM dokumen WHERE id_dokumen=?", (id_dokumen,))
    if r is None:
        raise HTTPException(404, f"Dokumen '{id_dokumen}' tidak ditemukan")
    return to_xml("Dokumen", "Isi", [r])


@app.get("/api/xml/kesiapan", tags=["native"])
def kesiapan(consumer: str = Depends(make_guard(ctx, "pengiriman"))):
    rows = []
    for s in repo.shipments():
        res = repo.readiness(s)
        rows.append({"id_pengiriman": s["id_pengiriman"], "status": res["status"], "skor": res["score"],
                     "wajib": res["required"], "tersedia": res["present"], "kurang": res["missing"],
                     "isu": res["issues"], "peringatan": res["warnings"], "aturan": res["checks"],
                     "tidak_dikenali": res["unrecognized"]})
    return to_xml("KesiapanDokumen", "Pengiriman", rows)


def _body_text(raw: bytes, content_type: str | None) -> str:
    text = raw.decode("utf-8", errors="replace")  # byte rusak tidak boleh menjatuhkan server
    if (content_type or "").split(";")[0].strip().lower() == "application/json":
        try:  # klien JSON: terima string JSON atau {"teks": "..."}
            data = json.loads(text)
            if isinstance(data, dict):
                data = data.get("teks")
            if isinstance(data, str):
                return data
        except ValueError:
            pass
    return text


@app.post("/api/xml/dokumen/analisis", tags=["native"],
          openapi_extra={"requestBody": {"required": True, "content": {"text/plain": {"schema": {"type": "string"}}}}})
async def analisis(request: Request, consumer: str = Depends(make_guard(ctx, "analisis"))):
    """Klasifikasi + ekstraksi satu teks dokumen (body text/plain). Tidak menyimpan apa pun."""
    declared = request.headers.get("content-length", "")
    if declared.isdigit() and int(declared) > MAX_DOC_BYTES:
        raise HTTPException(413, f"Teks dokumen terlalu besar (maks {MAX_DOC_BYTES // 1000} KB)")
    raw = await request.body()
    if len(raw) > MAX_DOC_BYTES:
        raise HTTPException(413, f"Teks dokumen terlalu besar (maks {MAX_DOC_BYTES // 1000} KB)")
    teks = _body_text(raw, request.headers.get("content-type"))
    if not teks.strip():
        raise HTTPException(422, "Teks dokumen kosong. Tempel isi dokumen lalu coba lagi.")
    min_conf = _min_confidence()
    import anyio
    c = await anyio.to_thread.run_sync(clf.classify, teks, min_conf)
    return to_xml("HasilAnalisis", "Dokumen", [{
        "jenis_prediksi": c["jenis"], "keyakinan": c["keyakinan"], "dikenali": int(c["dikenali"]),
        "ambang_keyakinan": min_conf, "kandidat": c["kandidat"], "hasil_ekstraksi": extract_fields(teks),
        "jumlah_karakter": len(teks)}])


@app.get("/api/xml/model", tags=["native"])
def model(consumer: str = Depends(make_guard(ctx, "analisis"))):
    """Metrik model klasifikasi dokumen (dalam XML; confusion matrix & report sebagai JSON di dalam elemen)."""
    m = dict(clf.metrics)
    return to_xml("MetrikModel", "Model", [m], {"akurasi": m.get("accuracy")})


@app.get("/api/xml/permintaan-dokumen", tags=["native"])
def permintaan_dokumen(consumer: str = Depends(make_guard(ctx, "permintaan_dokumen"))):
    """Permintaan kelengkapan dokumen dari Bea Cukai (A2A REQUEST document_request)."""
    return to_xml("DaftarPermintaanDokumen", "Permintaan",
                  db.query("SELECT * FROM permintaan_dokumen ORDER BY id DESC"))


@app.get("/api/xml/kontrak", tags=["native"])
def kontrak(consumer: str = Depends(make_guard(ctx, "kontrak"))):
    return to_xml("DaftarKontrakAngkutan", "Kontrak", db.query("SELECT * FROM kontrak_angkutan ORDER BY id_kontrak"))


@app.post("/api/xml/kontrak/tender-ulang", tags=["human-in-the-loop"])
def kontrak_tender_ulang(id_pengiriman: str, petugas: str = "", x_user_role: str | None = Header(default=None),
                         consumer: str = Depends(make_guard(ctx, "tindakan_petugas"))):
    """Trade Officer meminta penawaran trucking ulang untuk pengiriman berstatus PENAWARAN_DITOLAK."""
    res = _human_action(procurement_agent.retender, id_pengiriman, petugas, x_user_role or "")
    return to_xml("HasilTenderUlang", "Pengiriman", [res])


@app.get("/api/xml/pemberitahuan-impor", tags=["native"])
def pib(consumer: str = Depends(make_guard(ctx, "pengiriman"))):
    return to_xml("DaftarPIB", "PIB", db.query("SELECT nomor_aju,id_pengiriman,dikirim_pada,status,catatan "
                                               "FROM pemberitahuan_impor ORDER BY dikirim_pada, nomor_aju"))


@app.post("/api/xml/pemberitahuan-impor/ajukan", tags=["human-in-the-loop"])
def pib_ajukan(id_pengiriman: str, petugas: str = "", x_user_role: str | None = Header(default=None),
               consumer: str = Depends(make_guard(ctx, "tindakan_petugas"))):
    """Pengajuan PIB oleh Trade Officer (dipakai bila kebijakan auto_submit_declaration = false)."""
    res = _human_action(document_agent.submit_manual, id_pengiriman, petugas, x_user_role or "")
    return to_xml("HasilPengajuan", "PIB", [res])


@app.get("/api/xml/ekspres/persetujuan", tags=["human-in-the-loop"])
def ekspres_persetujuan(consumer: str = Depends(make_guard(ctx, "tindakan_petugas"))):
    """Proposal express di atas batas otonomi agen yang menunggu / sudah diputuskan Trade Officer."""
    rows = [{k: r[k] for k in ("id_permintaan", "id_pengiriman", "biaya_tambahan_juta", "manfaat_juta",
                               "telat_sebelum_jam", "telat_sesudah_jam", "status", "diajukan_pada", "diputuskan_oleh",
                               "diputuskan_pada", "catatan")} for r in repo.pending_approvals()]
    limit = ctx.governance.get("decision_policy", {}).get("express_human_approval_above_jt", 50.0)
    return to_xml("PersetujuanEkspres", "Proposal", rows, {"batas_otonomi_agen_juta": limit, "peran_pemutus": HUMAN_ROLE})


@app.post("/api/xml/ekspres/keputusan", tags=["human-in-the-loop"])
def ekspres_keputusan(id_permintaan: str, id_pengiriman: str, keputusan: str, petugas: str = "", catatan: str = "",
                      x_user_role: str | None = Header(default=None),
                      consumer: str = Depends(make_guard(ctx, "tindakan_petugas"))):
    """Keputusan manusia (SETUJU / TOLAK) atas proposal express. Agen tidak pernah memanggil endpoint ini."""
    k = keputusan.strip().upper()
    if k not in ("SETUJU", "TOLAK"):
        raise HTTPException(422, "keputusan harus SETUJU atau TOLAK")
    res = _human_action(procurement_agent.decide_express, id_permintaan, id_pengiriman, k == "SETUJU", petugas,
                        x_user_role or "", catatan)
    return to_xml("HasilKeputusan", "Proposal", [res])


@app.get("/api/xml/shared/status-pengiriman", tags=["shared"])
def status_pengiriman(consumer: str = Depends(make_guard(ctx, "status_pengiriman"))):
    rows = db.query("SELECT p.id_pengiriman, p.kapal_id, p.jumlah_kontainer, p.status_dokumen, p.skor_kesiapan, "
                    "p.status_pabean, p.jalur, p.waktu_rilis, p.status_angkutan, p.eta_gudang_terakhir, p.terlambat_jam, "
                    "p.ekspres, o.batas_waktu FROM pengiriman p JOIN pesanan_pembelian o ON o.nomor_po=p.nomor_po "
                    "ORDER BY p.id_pengiriman")
    return to_xml("StatusPengiriman", "Pengiriman", rows, {"waktu_simulasi": tu.to_id(ctx.now())})


@app.get("/api/xml/kpi", tags=["shared"])
def kpi(consumer: str = Depends(make_guard(ctx, "kpi"))):
    rows = db.query("SELECT p.*, o.denda_per_jam_juta, o.batas_waktu FROM pengiriman p "
                    "JOIN pesanan_pembelian o ON o.nomor_po=p.nomor_po")
    containers = {r["id_pengiriman"]: r["jumlah_kontainer"] or 0 for r in rows}
    trucking = db.query("SELECT * FROM kontrak_angkutan")
    trip_cost = sum(float(k["tarif_per_trip"] or 0.0) * containers.get(k["id_pengiriman"], 0)
                    for k in trucking if k["jenis"] == "STANDAR")
    express_cost = sum(float(k["biaya_tambahan_total"] or 0.0) for k in trucking if k["jenis"] == "EKSPRES")
    penalty = sum(float(r["terlambat_jam"] or 0.0) * float(r["denda_per_jam_juta"] or 0.0) for r in rows)
    on_time = sum(1 for r in rows if r["status_angkutan"] in ("ON_TIME", "AT_RISK"))
    n = len(rows)
    vals = {"jumlah_pengiriman": n,
            "dokumen_lengkap": sum(r["status_dokumen"] == "COMPLETE" for r in rows),
            "rata_skor_kesiapan": round(sum(float(r["skor_kesiapan"] or 0.0) for r in rows) / n, 3) if n else 0.0,
            "deklarasi_diajukan": sum(1 for r in rows if r["nomor_aju"]),
            "dirilis_pabean": sum(r["status_pabean"] == "RILIS" for r in rows),
            "ditahan_pabean": sum(r["status_pabean"] in ("DITAHAN", "DITOLAK") for r in rows),
            "pengiriman_tepat_waktu": on_time,
            "total_jam_terlambat": round(sum(float(r["terlambat_jam"] or 0.0) for r in rows), 2),
            "denda_produksi_juta": round(penalty, 2), "biaya_trucking_juta": round(trip_cost, 2),
            "biaya_ekspres_juta": round(express_cost, 2), "kontrak_ekspres": sum(int(r["ekspres"] or 0) for r in rows),
            "menunggu_persetujuan_ekspres": db.scalar("SELECT COUNT(*) FROM persetujuan_ekspres WHERE status='MENUNGGU'"),
            "utilitas_U": round(-(trip_cost + express_cost + penalty), 2) + 0.0,  # + 0.0: hindari tampilan "-0.0"
            "pendapatan_juta": 0.0, "biaya_juta": round(trip_cost + express_cost, 2), "penalti_risiko_juta": round(penalty, 2)}
    return to_xml("KpiLokal", "Kpi", [vals], {"perusahaan": EID})


def _tool_readiness(shipment_id: str | None = None, **_ignored) -> dict:
    """Hanya status & skor (data minimization): isi dokumen dan daftar isu tidak pernah keluar lewat tool ini."""
    out = []
    for s in repo.shipments():
        if shipment_id not in (None, s["id_pengiriman"]):
            continue
        status, score = s["status_dokumen"], s["skor_kesiapan"]
        if status == "BELUM_DIPERIKSA":  # agen belum memeriksa (sebelum arrival notice): hitung langsung dari dokumen
            live = repo.readiness(s)
            status, score = live["status"], live["score"]
        out.append({"shipment_id": s["id_pengiriman"], "status": status, "score": score})
    return {"readiness": out}


register_tool(ctx, "get_document_readiness", "Status kesiapan dokumen per pengiriman",
              {"type": "object", "properties": {"shipment_id": {"type": "string"}}}, _tool_readiness)
