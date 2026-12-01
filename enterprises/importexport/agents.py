"""AI Agents ImportExport Corp (A_4) + repositori (skema berbahasa Indonesia).

- document_agent    : Document NLP (klasifikasi + ekstraksi) + rule engine kesiapan -> deklarasi impor ke Customs
- procurement_agent : kontrak trucking (Contract Net), evaluasi rencana pengiriman vs batas waktu PO,
                      negosiasi express berbasis utilitas (denda produksi vs surcharge)

Ketahanan: setiap handler memvalidasi payload. Pesan yang cacat ditolak dengan alasan yang jelas (audit
PESAN_DITOLAK) dan ID pengiriman yang tidak dikenal dilewati, sehingga satu pesan buruk tidak menggagalkan agen.
"""
from __future__ import annotations

import csv
import json
import math
import uuid
from pathlib import Path

from common import timeutil as tu
from common.agent_base import Agent
from common.config import DATA_DIR
from enterprises.importexport.doc_nlp import DEFAULT_MIN_CONFIDENCE, DocClassifier, check_readiness, extract_fields

SCHEMA_VERSION = 2  # naikkan bila struktur tabel berubah -> server me-reset database lama secara otomatis
HUMAN_ROLE = "Trade Officer"  # satu-satunya peran yang boleh memutuskan hal "wajib persetujuan manusia"
MAX_NUMBER = 1e6  # batas wajar angka di payload (jam simulasi, juta rupiah, jumlah kontainer)

SCHEMA = """
CREATE TABLE IF NOT EXISTS pesanan_pembelian(nomor_po TEXT PRIMARY KEY, pemasok TEXT, negara_asal TEXT, kode_hs TEXT,
  uraian_barang TEXT, jumlah INTEGER, satuan TEXT, nilai_usd REAL, gudang_tujuan TEXT, batas_waktu TEXT,
  denda_per_jam_juta REAL, klaim_fta TEXT, wajib_izin_impor INTEGER);
CREATE TABLE IF NOT EXISTS pengiriman(id_pengiriman TEXT PRIMARY KEY, nomor_po TEXT, nomor_bl TEXT, kapal_id TEXT,
  nama_kapal TEXT, jumlah_kontainer INTEGER, berat_kotor_kg REAL, eta_kapal TEXT, status_dokumen TEXT,
  skor_kesiapan REAL, isu_dokumen TEXT, nomor_aju TEXT, status_pabean TEXT, jalur TEXT, waktu_rilis TEXT,
  status_angkutan TEXT, eta_gudang_terakhir TEXT, terlambat_jam REAL DEFAULT 0, ekspres INTEGER DEFAULT 0,
  permintaan_ekspres INTEGER DEFAULT 0, siap_angkut_mulai TEXT, status_kontainer TEXT);
CREATE TABLE IF NOT EXISTS dokumen(id_dokumen TEXT PRIMARY KEY, id_pengiriman TEXT, nama_file TEXT, jenis_prediksi TEXT,
  keyakinan REAL, teks TEXT, hasil_ekstraksi TEXT, diterima_pada TEXT);
CREATE TABLE IF NOT EXISTS pemberitahuan_impor(nomor_aju TEXT PRIMARY KEY, id_pengiriman TEXT, dikirim_pada TEXT,
  status TEXT, catatan TEXT, payload TEXT);
CREATE TABLE IF NOT EXISTS kontrak_angkutan(id_kontrak TEXT PRIMARY KEY, id_permintaan TEXT, id_pengiriman TEXT,
  penyedia TEXT, jenis TEXT, tarif_per_trip REAL, biaya_tambahan_total REAL, status TEXT, dibuat_pada TEXT);
CREATE TABLE IF NOT EXISTS permintaan_penawaran(id_permintaan TEXT PRIMARY KEY, jenis TEXT, daftar_pengiriman TEXT,
  status TEXT, dibuat_pada TEXT, ditutup_pada TEXT);
CREATE TABLE IF NOT EXISTS persetujuan_ekspres(id_permintaan TEXT, id_pengiriman TEXT, biaya_tambahan_juta REAL,
  manfaat_juta REAL, telat_sebelum_jam REAL, telat_sesudah_jam REAL, status TEXT, diajukan_pada TEXT,
  diputuskan_oleh TEXT, diputuskan_pada TEXT, catatan TEXT, id_percakapan TEXT, id_pesan TEXT, penyedia_agen TEXT,
  PRIMARY KEY(id_permintaan, id_pengiriman));
CREATE TABLE IF NOT EXISTS permintaan_dokumen(id INTEGER PRIMARY KEY AUTOINCREMENT, nomor_aju TEXT, id_pengiriman TEXT,
  dokumen TEXT, catatan TEXT, cara_menyelesaikan TEXT, diterima_pada TEXT, id_pesan TEXT, status TEXT);
"""

_CUSTOMS_STATUS = {"RELEASED": "RILIS", "HOLD": "DITAHAN", "INSPECTION": "DITAHAN", "REJECTED": "DITAHAN"}


class PayloadError(ValueError):
    """Isi pesan A2A tidak sesuai kontrak (field wajib hilang, tipe salah, ID tidak dikenal)."""


def need(payload, *keys: str) -> dict:
    if not isinstance(payload, dict):
        raise PayloadError("payload harus berupa objek JSON")
    missing = [k for k in keys if payload.get(k) is None]
    if missing:
        raise PayloadError(f"field wajib tidak ada: {', '.join(missing)}")
    return payload


def as_list(value, name: str) -> list:
    if not isinstance(value, list):
        raise PayloadError(f"field '{name}' harus berupa daftar")
    return [x for x in value if isinstance(x, dict)]


def as_float(value, name: str, default: float | None = None) -> float | None:
    if value is None:
        return default
    try:
        out = float(value)
    except (TypeError, ValueError):
        raise PayloadError(f"field '{name}' harus angka, bukan {value!r}") from None
    # NaN / tak hingga / nilai raksasa (mis. 1e9 jam) akan menjatuhkan konversi tanggal & pembulatan
    if not math.isfinite(out) or abs(out) > MAX_NUMBER:
        raise PayloadError(f"field '{name}' di luar rentang wajar: {value!r}")
    return out


def as_count(value, name: str, default: int) -> int:
    """Bilangan cacah >= 1 (jumlah kontainer); kosong -> default."""
    out = as_float(value, name)
    return max(1, int(out)) if out else max(1, int(default or 1))


class IERepo:
    def __init__(self, db):
        self.db = db
        db.script(SCHEMA)

    def seed(self, clf: DocClassifier, min_confidence: float = DEFAULT_MIN_CONFIDENCE) -> None:
        d = DATA_DIR / "importexport"
        with open(d / "purchase_orders.csv", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                self.db.execute("INSERT INTO pesanan_pembelian VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", (
                    r["nomor_po"], r["pemasok"], r["negara_asal"], r["kode_hs"], r["uraian_barang"], int(r["jumlah"]),
                    r["satuan"], float(r["nilai_usd"]), r["gudang_tujuan"], r["batas_waktu"],
                    float(r["denda_per_jam_juta"]), r["klaim_fta"], int(r["wajib_izin_impor"])))
        with open(d / "shipments.csv", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                self.db.execute("INSERT INTO pengiriman(id_pengiriman,nomor_po,nomor_bl,kapal_id,jumlah_kontainer,"
                                "berat_kotor_kg,status_dokumen,status_pabean,status_angkutan) VALUES (?,?,?,?,?,?,?,?,?)",
                                (r["id_pengiriman"], r["nomor_po"], r["nomor_bl"], r["kapal_id"],
                                 int(r["jumlah_kontainer"]), float(r["berat_kotor_kg"]), "BELUM_DIPERIKSA",
                                 "BELUM_DIAJUKAN", "BELUM_DIKONTRAK"))
        for f in sorted((d / "documents").glob("*.txt")):
            self.ingest(f, clf, "awal hari", min_confidence)

    def ingest(self, path: Path, clf: DocClassifier, when: str, min_confidence: float = DEFAULT_MIN_CONFIDENCE) -> dict:
        text = path.read_text(encoding="utf-8", errors="replace")
        c = clf.classify(text, min_confidence)
        fields = extract_fields(text)
        sid = path.stem.split("_")[0]
        did = path.stem
        self.db.execute("INSERT OR REPLACE INTO dokumen VALUES (?,?,?,?,?,?,?,?)",
                        (did, sid, path.name, c["jenis"], c["keyakinan"], text, json.dumps(fields), when))
        return {"id_dokumen": did, "nama_file": path.name, "jenis": c["jenis"], "keyakinan": c["keyakinan"],
                "fields": fields}

    def shipment(self, sid) -> dict | None:
        if not isinstance(sid, str) or not sid:
            return None
        return self.db.one("SELECT * FROM pengiriman WHERE id_pengiriman=?", (sid,))

    def shipments(self) -> list[dict]:
        return self.db.query("SELECT * FROM pengiriman ORDER BY id_pengiriman")

    def po(self, nomor_po: str | None) -> dict | None:
        return self.db.one("SELECT * FROM pesanan_pembelian WHERE nomor_po=?", (nomor_po,)) if nomor_po else None

    def docs(self, sid: str) -> list[dict]:
        rows = self.db.query("SELECT * FROM dokumen WHERE id_pengiriman=? ORDER BY id_dokumen", (sid,))
        return [{"jenis": r["jenis_prediksi"], "fields": json.loads(r["hasil_ekstraksi"] or "{}"),
                 "keyakinan": r["keyakinan"], "nama_file": r["nama_file"]} for r in rows]

    def readiness(self, s: dict) -> dict:
        return check_readiness(self.po(s["nomor_po"]), s, self.docs(s["id_pengiriman"]), s["nama_kapal"])

    # ---------------------------------------------------------- Contract Net (CFP yang kita kirim)
    def open_request(self, rid: str, jenis: str, shipment_ids: list[str], when: str) -> None:
        self.db.execute("INSERT OR REPLACE INTO permintaan_penawaran VALUES (?,?,?,?,?,?)",
                        (rid, jenis, json.dumps(shipment_ids), "TERBUKA", when, None))

    def request(self, rid, jenis: str) -> dict | None:
        if not isinstance(rid, str):
            return None
        r = self.db.one("SELECT * FROM permintaan_penawaran WHERE id_permintaan=? AND jenis=?", (rid, jenis))
        if r:
            r["pengiriman"] = json.loads(r["daftar_pengiriman"] or "[]")
        return r

    def close_request(self, rid: str, status: str, when: str | None) -> None:
        self.db.execute("UPDATE permintaan_penawaran SET status=?, ditutup_pada=? WHERE id_permintaan=?",
                        (status, when, rid))

    def pending_approvals(self) -> list[dict]:
        return self.db.query("SELECT * FROM persetujuan_ekspres ORDER BY diajukan_pada, id_pengiriman")


class IEAgent(Agent):
    """Agen dasar ImportExport: pesan yang melanggar kontrak data ditolak rapi, bukan menjadi error."""

    def __init__(self, ctx, repo: IERepo):
        self.repo = repo
        super().__init__(ctx)

    @property
    def policy(self) -> dict:
        return self.ctx.governance.get("decision_policy", {})

    def now_id(self) -> str:
        return tu.to_id(self.ctx.now())

    def handle(self, msg: dict) -> dict:
        try:
            return super().handle(msg)
        except PayloadError as exc:
            self.ctx.audit(self.name, "PESAN_DITOLAK", {
                "decision": f"Pesan {msg.get('task')}/{msg.get('message_type')} dari {msg.get('sender')} ditolak: {exc}",
                "message_id": msg.get("message_id"), "task": msg.get("task"), "sender": msg.get("sender")})
            return {"rejected": True, "reason": str(exc)}

    def note_unknown(self, task: str, unknown: list) -> None:
        """Catat item yang dilewati (ID pengiriman tidak dikenal / isi item cacat). Item lain tetap diproses."""
        if unknown:
            self.ctx.audit(self.name, "DATA_DILEWATI", {
                "decision": f"{task}: item tidak dikenal / cacat dilewati: {unknown}", "unknown": unknown})


class DocumentAgent(IEAgent):
    name = "document_agent"
    role = "Document Intelligence Agent (NLP + Rule Engine)"
    description = "Mengklasifikasi & mengekstrak dokumen, memeriksa kelengkapan, mengajukan deklarasi impor (PIB)."
    skills = [{"id": "doc_classification", "name": "Klasifikasi dokumen", "description": "TF-IDF + Logistic Regression",
               "tags": ["nlp", "ml"]},
              {"id": "readiness_rules", "name": "Rule engine kesiapan", "description": "R1-R7 kelengkapan & konsistensi",
               "tags": ["rules", "compliance"]}]

    def __init__(self, ctx, repo: IERepo, clf: DocClassifier):
        self.clf = clf
        super().__init__(ctx, repo)

    def evaluate(self, sid: str) -> dict:
        s = self.repo.shipment(sid)
        if s is None:
            raise PayloadError(f"pengiriman '{sid}' tidak dikenal")
        res = self.repo.readiness(s)
        self.repo.db.execute("UPDATE pengiriman SET status_dokumen=?, skor_kesiapan=?, isu_dokumen=? WHERE id_pengiriman=?",
                             (res["status"], res["score"], json.dumps(res["issues"] + res["warnings"]), sid))
        return res

    def on_arrival_notice(self, msg: dict) -> dict:
        p = need(msg.get("payload"), "vessels")
        self.goal = "Dokumen lengkap & deklarasi diajukan sebelum kapal tiba"
        touched_vessels, new_shipments, unknown = [], [], []
        for v in as_list(p["vessels"], "vessels"):
            try:  # kapal yang datanya cacat dilewati; kapal lain dalam notice yang sama tetap diproses
                vid = need(v, "vessel_id")["vessel_id"]
                eta = as_float(v.get("eta_h"), "eta_h")
                bls = as_list(v.get("bl") or [], "bl")
            except PayloadError as exc:
                unknown.append(f"kapal {v.get('vessel_id')!r}: {exc}")
                continue
            known = 0
            for bl in bls:
                sid = bl.get("shipment_ref")
                if self.repo.shipment(sid) is None:
                    unknown.append(sid)
                    continue
                self.repo.db.execute("UPDATE pengiriman SET kapal_id=?, nama_kapal=COALESCE(?, nama_kapal), "
                                     "eta_kapal=COALESCE(?, eta_kapal) WHERE id_pengiriman=?",
                                     (vid, v.get("name"), tu.to_id(eta) if eta is not None else None, sid))
                known += 1
                if sid not in new_shipments:
                    new_shipments.append(sid)
            if known and vid not in touched_vessels:
                touched_vessels.append(vid)
        self.note_unknown("arrival_notice", unknown)
        if not new_shipments:
            return {"checked": 0, "unknown": unknown}
        results = {sid: self.evaluate(sid) for sid in new_shipments}
        reasoning = []
        for sid, r in results.items():
            reasoning.append(f"{sid}: {r['status']} (skor {r['score']:.2f}); dokumen {r['present']}"
                             + (f"; isu: {r['issues']}" if r["issues"] else "") + (f"; peringatan: {r['warnings']}" if r["warnings"] else ""))
        self.decide("CHECK_DOCUMENTS", f"Arrival notice {len(touched_vessels)} kapal", reasoning,
                    f"{sum(r['status'] == 'COMPLETE' for r in results.values())}/{len(results)} shipment siap deklarasi")
        for sid, r in results.items():
            if r["status"] == "COMPLETE":
                self.submit_declaration(sid, r)
        self.send_doc_status(touched_vessels)
        self.ctx.agents["procurement_agent"].request_trucking(new_shipments)
        return {"checked": len(results), "unknown": unknown}

    def send_doc_status(self, vessel_ids: list[str]) -> None:
        out = []
        for vid in dict.fromkeys(v for v in vessel_ids if v):
            for r in self.repo.db.query("SELECT id_pengiriman FROM pengiriman WHERE kapal_id=? AND "
                                        "status_dokumen='BELUM_DIPERIKSA'", (vid,)):
                self.evaluate(r["id_pengiriman"])  # jangan melaporkan INCOMPLETE hanya karena belum diperiksa
            rows = self.repo.db.query("SELECT id_pengiriman, status_dokumen FROM pengiriman WHERE kapal_id=? "
                                      "ORDER BY id_pengiriman", (vid,))
            if not rows:
                continue
            st = "COMPLETE" if all(r["status_dokumen"] == "COMPLETE" for r in rows) else "INCOMPLETE"
            out.append({"vessel_id": vid, "status": st,
                        "shipments": [{"shipment_id": r["id_pengiriman"], "status": r["status_dokumen"]} for r in rows]})
        if out:
            self.send("smartport.berth_planning_agent", "INFORM", "document_status", {"vessels": out})

    def submit_declaration(self, sid: str, readiness: dict, manual_by: str | None = None) -> str | None:
        """Ajukan PIB ke Customs. Otomatis hanya bila kebijakan auto_submit_declaration aktif;
        bila tidak, pengajuan dilakukan Trade Officer lewat dashboard (manual_by)."""
        s = self.repo.shipment(sid)
        if s is None or s["nomor_aju"]:
            return None
        if manual_by is None and not self.policy.get("auto_submit_declaration", True):
            self.decide("HOLD_DECLARATION", f"Dokumen {sid} lengkap",
                        ["Kebijakan auto_submit_declaration = false"],
                        f"PIB {sid} menunggu diajukan oleh {HUMAN_ROLE}", human_required=True, share=False)
            return None
        po = self.repo.po(s["nomor_po"])
        if po is None:
            return None
        docs = {d["jenis"]: d["fields"] for d in self.repo.docs(sid)}
        aju = f"AJU-{sid}-{uuid.uuid4().hex[:4].upper()}"
        payload = {"declaration_no": aju, "shipment_ref": sid, "importer": "PT ImportExport Corp",
                   "importer_id": "NPWP-01.234.567.8-901.000", "hs_code": po["kode_hs"],
                   "description": po["uraian_barang"], "origin_country": po["negara_asal"], "quantity": po["jumlah"],
                   "unit": po["satuan"], "gross_weight_kg": s["berat_kotor_kg"], "customs_value_usd": po["nilai_usd"],
                   "containers": s["jumlah_kontainer"], "vessel_id": s["kapal_id"], "bl_no": s["nomor_bl"],
                   "has_permit": "IMPORT_PERMIT" in docs, "permit_no": docs.get("IMPORT_PERMIT", {}).get("permit_no"),
                   "fta_scheme": po["klaim_fta"] or None, "doc_consistency": readiness["consistency"],
                   "submitted_h": self.ctx.now()}
        note = f"Diajukan manual oleh {manual_by}" if manual_by else ""
        self.repo.db.execute("INSERT INTO pemberitahuan_impor VALUES (?,?,?,?,?,?)",
                             (aju, sid, self.now_id(), "TERKIRIM", note, json.dumps(payload)))
        self.repo.db.execute("UPDATE pengiriman SET nomor_aju=?, status_pabean='DIAJUKAN' WHERE id_pengiriman=?", (aju, sid))
        res = self.send("customs.risk_agent", "REQUEST", "customs_declaration", payload, reply_required=True)
        if not res.get("accepted"):  # bus tidak tersedia: batalkan agar bisa diajukan ulang, jangan pura-pura terkirim
            self.repo.db.execute("DELETE FROM pemberitahuan_impor WHERE nomor_aju=?", (aju,))
            self.repo.db.execute("UPDATE pengiriman SET nomor_aju=NULL, status_pabean='BELUM_DIAJUKAN' "
                                 "WHERE id_pengiriman=?", (sid,))
            self.ctx.audit(self.name, "DEKLARASI_GAGAL_DIKIRIM", {
                "decision": f"PIB {sid} belum terkirim (message bus tidak tersedia)", "error": res.get("error")})
            return None
        if manual_by:
            self.ctx.audit(self.name, "SUBMIT_DECLARATION_MANUAL", {
                "decision": f"PIB {aju} untuk {sid} diajukan oleh {manual_by}", "declaration_no": aju},
                human_required=True)
        return aju

    def submit_manual(self, sid: str, officer: str, role: str) -> dict:
        """Pengajuan PIB oleh manusia (dipakai saat auto_submit_declaration = false)."""
        if role != HUMAN_ROLE:
            raise PermissionError(f"Hanya role {HUMAN_ROLE} yang boleh mengajukan PIB")
        s = self.repo.shipment(sid)
        if s is None:
            raise KeyError(sid)
        if s["nomor_aju"]:
            raise ValueError(f"{sid} sudah diajukan ({s['nomor_aju']})")
        r = self.evaluate(sid)
        if r["status"] != "COMPLETE":
            raise ValueError(f"Dokumen {sid} belum lengkap: {'; '.join(r['issues'])}")
        aju = self.submit_declaration(sid, r, manual_by=officer or HUMAN_ROLE)
        if not aju:
            raise RuntimeError("PIB gagal dikirim (message bus Control Center tidak tersedia)")
        return {"nomor_aju": aju, "id_pengiriman": sid, "status": "TERKIRIM"}

    def on_documents_received(self, msg: dict) -> dict:
        p = need(msg.get("payload"), "shipment_id")
        sid = p["shipment_id"]
        if self.repo.shipment(sid) is None:
            raise PayloadError(f"pengiriman '{sid}' tidak dikenal")
        files = sorted((DATA_DIR / "importexport" / "documents_pending").glob(f"{sid}_*.txt"))
        min_conf = float(self.policy.get("min_doc_confidence", DEFAULT_MIN_CONFIDENCE))
        got = [self.repo.ingest(f, self.clf, self.now_id(), min_conf) for f in files]
        r = self.evaluate(sid)
        self.decide("CHECK_DOCUMENTS", f"Dokumen susulan dari pemasok untuk {sid}: {[g['id_dokumen'] for g in got] or 'tidak ada berkas baru'}",
                    [f"{g['nama_file']}: klasifikasi {g['jenis']} (p={g['keyakinan']}), ekstraksi {list(g['fields'])}"
                     for g in got] +
                    [f"Hasil rule engine: {r['status']} skor {r['score']}, isu {r['issues'] or '-'}"],
                    "Ajukan deklarasi & perbarui status dokumen kapal" if r["status"] == "COMPLETE" else "Masih kurang")
        if r["status"] == "COMPLETE":
            self.submit_declaration(sid, r)
        self.send_doc_status([self.repo.shipment(sid)["kapal_id"]])
        return {"status": r["status"], "ingested": len(got)}

    def _own_declaration(self, s: dict, declaration_no, task: str) -> dict | None:
        """Pastikan pesan Customs merujuk PIB aktif pengiriman ini; kembalikan baris pengiriman terbaru, atau None.

        - nomor sama / tidak disebut -> lanjut.
        - kita tidak punya nomor aju tetapi Customs menyebut AJU milik pengiriman ini -> PIB itu sebenarnya sampai
          (konfirmasi kirim kita hilang / timeout lalu dibatalkan): pulihkan, jangan sampai diajukan dua kali.
        - nomor berbeda -> pesan basi dari pengajuan lain; diabaikan."""
        sid, aju = s["id_pengiriman"], s["nomor_aju"]
        if not declaration_no or declaration_no == aju:
            return s
        if aju is None and isinstance(declaration_no, str) and declaration_no.startswith(f"AJU-{sid}-"):
            self.repo.db.execute("INSERT OR IGNORE INTO pemberitahuan_impor VALUES (?,?,?,?,?,?)", (
                declaration_no, sid, self.now_id(), "TERKIRIM", "Dipulihkan dari tanggapan Bea Cukai", "{}"))
            self.repo.db.execute("UPDATE pengiriman SET nomor_aju=?, status_pabean='DIAJUKAN' WHERE id_pengiriman=?",
                                 (declaration_no, sid))
            self.ctx.audit(self.name, "DEKLARASI_DIPULIHKAN", {
                "decision": f"PIB {declaration_no} ternyata diterima Bea Cukai; dicatat ulang", "task": task})
            return self.repo.shipment(sid)
        self.note_unknown(task, [f"{sid}: nomor aju {declaration_no!r} bukan PIB aktif ({aju})"])
        return None

    def on_document_request(self, msg: dict) -> dict:
        """Bea Cukai (verification_agent) meminta dokumen yang kurang. Dicatat dan ditampilkan ke petugas ImportExport;
        dokumen tidak dibuat/diubah otomatis (governance: agen tidak memalsukan dokumen)."""
        p = need(msg.get("payload"), "shipment_ref")
        s = self.repo.shipment(p["shipment_ref"])
        if s is None:
            self.note_unknown("document_request", [p["shipment_ref"]])
            return {"ignored": True, "reason": "pengiriman tidak dikenal"}
        docs = as_list(p.get("requested_documents") or [], "requested_documents")
        self.repo.db.execute(
            "INSERT INTO permintaan_dokumen(nomor_aju,id_pengiriman,dokumen,catatan,cara_menyelesaikan,diterima_pada,"
            "id_pesan,status) VALUES (?,?,?,?,?,?,?,?)",
            (p.get("declaration_no"), p["shipment_ref"], json.dumps(docs, ensure_ascii=False), p.get("note", ""),
             json.dumps(p.get("how_to_resolve") or [], ensure_ascii=False), tu.to_id(self.ctx.now()),
             msg.get("message_id"), "BARU"))
        self.beliefs["permintaan_dokumen"] = self.repo.db.scalar(
            "SELECT COUNT(*) FROM permintaan_dokumen WHERE status='BARU'")
        self.decide("DOCUMENT_REQUEST", f"Bea Cukai meminta dokumen untuk {p['shipment_ref']} ({p.get('declaration_no')})",
                    [f"{d.get('document')}: {d.get('reason')}" for d in docs if isinstance(d, dict)]
                    + [f"Saran: {x}" for x in (p.get("how_to_resolve") or [])],
                    "Dicatat; petugas ImportExport perlu melengkapi dokumen (agen tidak membuat dokumen sendiri)",
                    human_required=True, conversation_id=msg.get("conversation_id"))
        return {"recorded": p["shipment_ref"], "documents": len(docs)}

    def on_declaration_received(self, msg: dict) -> dict:
        p = need(msg.get("payload"), "shipment_ref")
        s = self.repo.shipment(p["shipment_ref"])
        if s is None:
            self.note_unknown("declaration_received", [p["shipment_ref"]])
            return {"ignored": True, "reason": "pengiriman tidak dikenal"}
        s = self._own_declaration(s, p.get("declaration_no"), "declaration_received")
        if s is None:
            return {"ignored": True, "reason": "nomor aju bukan PIB aktif"}
        # hanya maju dari DIAJUKAN: tanda terima yang datang terlambat tidak boleh menimpa status RILIS / DITAHAN
        self.repo.db.execute("UPDATE pengiriman SET status_pabean='DALAM_PEMERIKSAAN' WHERE id_pengiriman=? "
                             "AND status_pabean='DIAJUKAN'", (s["id_pengiriman"],))
        self.repo.db.execute("UPDATE pemberitahuan_impor SET status='DITERIMA_BEA_CUKAI' WHERE nomor_aju=? "
                             "AND status='TERKIRIM'", (p.get("declaration_no") or s["nomor_aju"],))
        return {"status": "DALAM_PEMERIKSAAN"}

    def on_customs_release(self, msg: dict) -> dict:
        p = need(msg.get("payload"), "shipment_ref", "status")
        s = self.repo.shipment(p["shipment_ref"])
        if s is None:
            self.note_unknown("customs_release", [p["shipment_ref"]])
            return {"ignored": True, "reason": "pengiriman tidak dikenal"}
        status = _CUSTOMS_STATUS.get(p["status"])
        if status is None:
            raise PayloadError(f"status Bea Cukai '{p['status']}' tidak dikenal")
        rel = as_float(p.get("release_h"), "release_h")
        s = self._own_declaration(s, p.get("declaration_no"), "customs_release")
        if s is None:
            return {"ignored": True, "reason": "nomor aju bukan PIB aktif"}
        sid = s["id_pengiriman"]
        self.repo.db.execute("UPDATE pengiriman SET status_pabean=?, jalur=?, waktu_rilis=? WHERE id_pengiriman=?",
                             (status, p.get("lane"), tu.to_id(rel) if rel is not None and status == "RILIS" else None, sid))
        self.repo.db.execute("UPDATE pemberitahuan_impor SET status=?, catatan=? WHERE nomor_aju=?",
                             (status, p.get("note") or "", p.get("declaration_no") or s["nomor_aju"]))
        self.decide("UPDATE_CUSTOMS_STATUS", f"Bea Cukai: {sid} {p['status']} (jalur {p.get('lane')})",
                    [p.get("note") or ""], f"Status pabean {status}", share=False)
        return {"status": status}


class ProcurementAgent(IEAgent):
    name = "procurement_agent"
    role = "Procurement & Negotiation Agent"
    description = "Kontrak trucking, memantau ETA pengiriman vs batas waktu PO, negosiasi express berbasis utilitas."
    skills = [{"id": "trucking_contract", "name": "Kontrak trucking", "description": "Contract Net (initiator)",
               "tags": ["negotiation"]},
              {"id": "deadline_risk", "name": "Risiko keterlambatan PO", "description": "Utility-based express decision",
               "tags": ["decision"]}]

    PROVIDER = "globalcargo.commercial_agent"

    def request_trucking(self, shipment_ids: list[str]) -> None:
        items = []
        for sid in shipment_ids:
            s = self.repo.shipment(sid)
            if s is None or s["status_angkutan"] != "BELUM_DIKONTRAK":
                continue
            po = self.repo.po(s["nomor_po"])
            if po is None:
                continue
            share = self.ctx.strategy != "local"  # strategi lokal: informasi prioritas tidak dibagikan
            items.append({"shipment_id": sid, "containers": s["jumlah_kontainer"], "destination": po["gudang_tujuan"],
                          "deadline_h": tu.from_id(po["batas_waktu"]),
                          "priority_weight": po["denda_per_jam_juta"] if share else 0.0})
        if not items:
            return
        ids = [i["shipment_id"] for i in items]
        rid = f"REQ-{uuid.uuid4().hex[:6].upper()}"
        self.repo.open_request(rid, "STANDAR", ids, self.now_id())
        for sid in ids:
            self.repo.db.execute("UPDATE pengiriman SET status_angkutan='CFP_DIKIRIM' WHERE id_pengiriman=?", (sid,))
        res = self.send(self.PROVIDER, "CFP", "trucking_request", {"request_id": rid, "shipments": items},
                        reply_required=True)
        if not res.get("accepted"):  # CFP tidak terkirim: kembalikan status agar dicoba lagi pada arrival notice berikutnya
            for sid in ids:
                self.repo.db.execute("UPDATE pengiriman SET status_angkutan='BELUM_DIKONTRAK' WHERE id_pengiriman=?", (sid,))
            self.repo.close_request(rid, "GAGAL_KIRIM", self.now_id())
            self.ctx.audit(self.name, "CFP_GAGAL_DIKIRIM", {
                "decision": f"CFP trucking {ids} belum terkirim (message bus tidak tersedia)", "error": res.get("error")})

    def _open_request_or_ignore(self, rid, jenis: str, task: str) -> dict | None:
        req = self.repo.request(rid, jenis)
        if req is None or req["status"] != "TERBUKA":
            self.ctx.audit(self.name, "PESAN_DITOLAK", {
                "decision": f"{task}: request_id {rid!r} bukan CFP {jenis} yang sedang terbuka "
                            f"({'tidak dikenal' if req is None else 'status ' + req['status']})", "request_id": rid})
            return None
        return req

    def on_trucking_request(self, msg: dict) -> dict:
        mt = msg.get("message_type")
        if mt == "REFUSE":
            p = need(msg.get("payload"), "request_id")
            req = self._open_request_or_ignore(p["request_id"], "STANDAR", "trucking_request")
            if req is None:
                return {"ignored": True}
            for sid in req["pengiriman"]:
                self.repo.db.execute("UPDATE pengiriman SET status_angkutan='PENAWARAN_DITOLAK' WHERE id_pengiriman=? "
                                     "AND status_angkutan='CFP_DIKIRIM'", (sid,))
            self.repo.close_request(req["id_permintaan"], "DITOLAK_PENYEDIA", self.now_id())
            self.decide("ACCEPT_TRUCKING", "GlobalCargo menolak CFP trucking", [str(p.get("reason", ""))],
                        f"Tidak ada kontrak untuk {req['pengiriman']}; perlu tindak lanjut {HUMAN_ROLE}",
                        human_required=True, conversation_id=msg.get("conversation_id"))
            return {"accepted": 0}
        if mt != "PROPOSE":
            return {}
        p = need(msg.get("payload"), "request_id", "offers")
        req = self._open_request_or_ignore(p["request_id"], "STANDAR", "trucking_request")
        if req is None:
            return {"ignored": True, "reason": "request_id tidak dikenal / sudah ditutup"}
        max_price = float(self.policy.get("max_standard_trip_price_jt", 4.0))
        offers = {}
        for o in as_list(p["offers"], "offers"):
            try:
                price = as_float(o.get("price_per_trip_jt"), "price_per_trip_jt")
            except PayloadError:
                continue  # penawaran tanpa harga yang sah dianggap tidak ditawarkan
            if o.get("shipment_id") in req["pengiriman"] and price is not None and price >= 0:
                offers[o["shipment_id"]] = {**o, "price_per_trip_jt": price}
        acc = [o for o in offers.values() if o["price_per_trip_jt"] <= max_price]
        acc_ids = [o["shipment_id"] for o in acc]
        for o in acc:
            self.repo.db.execute("INSERT OR REPLACE INTO kontrak_angkutan VALUES (?,?,?,?,?,?,?,?,?)", (
                f"KA-{o['shipment_id']}", req["id_permintaan"], o["shipment_id"], "GlobalCargo Logistics", "STANDAR",
                o["price_per_trip_jt"], 0.0, "AKTIF", self.now_id()))
            self.repo.db.execute("UPDATE pengiriman SET status_angkutan='DIKONTRAK' WHERE id_pengiriman=?",
                                 (o["shipment_id"],))
        declined = [sid for sid in req["pengiriman"] if sid not in acc_ids]
        for sid in declined:  # terlalu mahal / tidak ditawarkan: jangan dibiarkan menggantung di CFP_DIKIRIM
            self.repo.db.execute("UPDATE pengiriman SET status_angkutan='PENAWARAN_DITOLAK' WHERE id_pengiriman=? "
                                 "AND status_angkutan='CFP_DIKIRIM'", (sid,))
        self.repo.close_request(req["id_permintaan"], "DITERIMA" if acc else "DITOLAK", self.now_id())
        self.decide("ACCEPT_TRUCKING", "Penawaran trucking GlobalCargo",
                    [f"{o['shipment_id']}: Rp{o['price_per_trip_jt']} jt/trip x {o.get('containers', '?')}"
                     for o in offers.values()] +
                    [f"Batas harga kebijakan: Rp{max_price} jt/trip"] +
                    ([f"Tanpa kontrak (di atas batas harga / tidak ditawarkan): {declined}"] if declined else []),
                    f"ACCEPT {len(acc)}/{len(req['pengiriman'])} penawaran", human_required=bool(declined),
                    conversation_id=msg.get("conversation_id"))
        if acc:
            res = self.reply(msg, "ACCEPT", {"request_id": req["id_permintaan"], "accepted": acc_ids})
            if not res.get("accepted"):
                # GlobalCargo tidak pernah menerima ACCEPT: batalkan kontrak lokal & buka lagi CFP-nya, supaya
                # catatan kita tidak mengklaim komitmen yang tidak diketahui mitra
                self.repo.db.execute("DELETE FROM kontrak_angkutan WHERE id_permintaan=? AND jenis='STANDAR'",
                                     (req["id_permintaan"],))
                for sid in req["pengiriman"]:
                    self.repo.db.execute("UPDATE pengiriman SET status_angkutan='CFP_DIKIRIM' WHERE id_pengiriman=? "
                                         "AND status_angkutan IN ('DIKONTRAK','PENAWARAN_DITOLAK')", (sid,))
                self.repo.close_request(req["id_permintaan"], "TERBUKA", None)
                self.ctx.audit(self.name, "BALASAN_GAGAL_DIKIRIM", {
                    "decision": f"ACCEPT trucking {acc_ids} tidak terkirim; kontrak dibatalkan, CFP dibuka lagi",
                    "error": res.get("error")}, human_required=True)
                return {"accepted": 0, "declined": [], "error": "balasan tidak terkirim"}
        else:
            self.reply(msg, "REJECT", {"request_id": req["id_permintaan"],
                                       "reason": f"harga di atas batas Rp{max_price} jt/trip"})
        return {"accepted": len(acc), "declined": declined}

    def retender(self, sid: str, officer: str, role: str) -> dict:
        """Tindak lanjut MANUSIA untuk pengiriman tanpa kontrak (PENAWARAN_DITOLAK): kirim CFP trucking baru."""
        if role != HUMAN_ROLE:
            raise PermissionError(f"Hanya role {HUMAN_ROLE} yang boleh meminta penawaran ulang")
        s = self.repo.shipment(sid)
        if s is None:
            raise KeyError(sid)
        if s["status_angkutan"] != "PENAWARAN_DITOLAK":
            raise ValueError(f"{sid} tidak sedang menunggu tindak lanjut (status angkutan {s['status_angkutan']})")
        self.repo.db.execute("UPDATE pengiriman SET status_angkutan='BELUM_DIKONTRAK' WHERE id_pengiriman=?", (sid,))
        self.request_trucking([sid])
        if self.repo.shipment(sid)["status_angkutan"] != "CFP_DIKIRIM":
            self.repo.db.execute("UPDATE pengiriman SET status_angkutan='PENAWARAN_DITOLAK' WHERE id_pengiriman=?", (sid,))
            raise RuntimeError("CFP gagal dikirim (message bus Control Center tidak tersedia)")
        self.ctx.audit("trade_officer", "RETENDER_TRUCKING", {
            "decision": f"CFP trucking ulang untuk {sid} oleh {officer or HUMAN_ROLE}", "shipment_id": sid},
            human_required=True)
        return {"id_pengiriman": sid, "status_angkutan": "CFP_DIKIRIM"}

    def on_container_status(self, msg: dict) -> dict:
        p = need(msg.get("payload"), "batches")
        unknown, updated = [], 0
        for b in as_list(p["batches"], "batches"):
            sid = b.get("shipment_id")
            if self.repo.shipment(sid) is None:
                unknown.append(sid)
                continue
            try:
                ready = as_float(b.get("ready_from_h"), "ready_from_h")
            except PayloadError as exc:
                unknown.append(f"{sid}: {exc}")
                continue
            self.repo.db.execute("UPDATE pengiriman SET siap_angkut_mulai=?, status_kontainer=COALESCE(?, status_kontainer) "
                                 "WHERE id_pengiriman=?", (tu.to_id(ready) if ready is not None else None,
                                                           b.get("status"), sid))
            updated += 1
        self.note_unknown("container_status", unknown)
        return {"updated": updated}

    def on_delivery_plan(self, msg: dict) -> dict:
        p = need(msg.get("payload"), "shipments")
        at_risk, unknown = [], []
        for s in as_list(p["shipments"], "shipments"):
            sid = s.get("shipment_id")
            row = self.repo.shipment(sid)
            if row is None:
                unknown.append(sid)
                continue
            try:
                late_h = max(0.0, as_float(s.get("late_h"), "late_h", 0.0))
                last = as_float(s.get("last_delivery_h"), "last_delivery_h")
                as_float(s.get("deadline_h"), "deadline_h")
                containers = as_count(s.get("containers"), "containers", row["jumlah_kontainer"])
                late_containers = as_count(s.get("late_containers"), "late_containers", containers)
            except PayloadError as exc:
                unknown.append(f"{sid}: {exc}")
                continue
            plan_status = s.get("status")
            # Jadwal truk dari GlobalCargo masih sementara bila PIB belum diajukan (dokumen belum lengkap):
            # kontainer tidak bisa keluar tanpa rilis Bea Cukai, jadi jangan dicatat "tepat waktu".
            if row["status_pabean"] == "BELUM_DIAJUKAN" and plan_status in ("ON_TIME", "AT_RISK"):
                plan_status = "MENUNGGU_DOKUMEN"
            self.repo.db.execute("UPDATE pengiriman SET status_angkutan=COALESCE(?, status_angkutan), eta_gudang_terakhir=?, "
                                 "terlambat_jam=? WHERE id_pengiriman=?",
                                 (plan_status, tu.to_id(last) if last is not None else None, late_h, sid))
            row = self.repo.shipment(sid)
            if late_h > 0 and row["status_pabean"] == "RILIS" and not row["ekspres"] and not row["permintaan_ekspres"]:
                at_risk.append(({**s, "late_h": late_h, "containers": containers, "late_containers": late_containers}, row))
        self.note_unknown("delivery_plan", unknown)
        if not at_risk:
            return {"at_risk": 0}
        if self.ctx.strategy != "collaborative" or not self.ctx.adaptive:
            self.decide("ASSESS_DELIVERY", "Rencana pengiriman menunjukkan keterlambatan",
                        [f"{s['shipment_id']}: telat {s['late_h']} j" for s, _ in at_risk],
                        f"Tidak ada negosiasi express (strategi {self.ctx.strategy})", share=False)
            return {"at_risk": len(at_risk)}
        ratio = max(float(self.policy.get("express_requires_benefit_ratio", 1.2)), 1e-6)
        items, reasoning = [], []
        for s, row in at_risk:
            po = self.repo.po(row["nomor_po"])
            if po is None:
                continue
            containers = s["containers"]
            penalty = po["denda_per_jam_juta"] * s["late_h"]
            max_sur = round(penalty / containers / ratio, 2)
            items.append({"shipment_id": s["shipment_id"], "containers": containers,
                          "late_containers": s["late_containers"], "late_h": s["late_h"],
                          "deadline_h": as_float(s.get("deadline_h"), "deadline_h", tu.from_id(po["batas_waktu"])),
                          "max_surcharge_per_container_jt": max_sur})
            reasoning.append(f"{s['shipment_id']}: telat {s['late_h']} j x denda Rp{po['denda_per_jam_juta']} jt/j = "
                             f"Rp{penalty:.1f} jt -> bersedia surcharge s.d. Rp{max_sur} jt/kontainer")
        if not items:
            return {"at_risk": len(at_risk)}
        ids = [i["shipment_id"] for i in items]
        rid = f"EXP-{uuid.uuid4().hex[:6].upper()}"
        self.repo.open_request(rid, "EKSPRES", ids, self.now_id())
        for sid in ids:
            self.repo.db.execute("UPDATE pengiriman SET permintaan_ekspres=1 WHERE id_pengiriman=?", (sid,))
        self.decide("REQUEST_EXPRESS", "Risiko denda produksi akibat keterlambatan", reasoning,
                    f"CFP express ke GlobalCargo untuk {ids}")
        res = self.send(self.PROVIDER, "CFP", "express_request", {"request_id": rid, "shipments": items},
                        reply_required=True)
        if not res.get("accepted"):
            for sid in ids:
                self.repo.db.execute("UPDATE pengiriman SET permintaan_ekspres=0 WHERE id_pengiriman=?", (sid,))
            self.repo.close_request(rid, "GAGAL_KIRIM", self.now_id())
            return {"at_risk": len(at_risk)}
        return {"cfp": rid}

    def _activate_express(self, rid: str, sid: str, cost: float) -> None:
        self.repo.db.execute("UPDATE pengiriman SET ekspres=1 WHERE id_pengiriman=?", (sid,))
        self.repo.db.execute("INSERT OR REPLACE INTO kontrak_angkutan VALUES (?,?,?,?,?,?,?,?,?)", (
            f"KX-{sid}", rid, sid, "GlobalCargo Logistics", "EKSPRES", 0.0, cost, "AKTIF", self.now_id()))

    def _deactivate_express(self, sid: str) -> None:
        self.repo.db.execute("UPDATE pengiriman SET ekspres=0 WHERE id_pengiriman=?", (sid,))
        self.repo.db.execute("DELETE FROM kontrak_angkutan WHERE id_kontrak=?", (f"KX-{sid}",))

    def on_express_request(self, msg: dict) -> dict:
        mt = msg.get("message_type")
        if mt == "REFUSE":
            p = need(msg.get("payload"), "request_id")
            req = self._open_request_or_ignore(p["request_id"], "EKSPRES", "express_request")
            if req is None:
                return {"ignored": True}
            self.repo.close_request(req["id_permintaan"], "DITOLAK_PENYEDIA", self.now_id())
            self.decide("EVALUATE_EXPRESS", "GlobalCargo menolak CFP express", [str(p.get("reason", ""))],
                        "Terima risiko keterlambatan; informasikan produksi", share=True,
                        conversation_id=msg.get("conversation_id"))
            return {}
        if mt != "PROPOSE":
            return {}
        p = need(msg.get("payload"), "request_id", "proposals")
        req = self._open_request_or_ignore(p["request_id"], "EKSPRES", "express_request")
        if req is None:
            return {"ignored": True, "reason": "request_id tidak dikenal / sudah ditutup"}
        rid = req["id_permintaan"]
        ratio = float(self.policy.get("express_requires_benefit_ratio", 1.2))
        limit = float(self.policy.get("express_human_approval_above_jt", 50.0))
        accepted, pending, reasoning = [], [], []
        for pr in as_list(p["proposals"], "proposals"):
            sid = pr.get("shipment_id")
            row = self.repo.shipment(sid)
            po = self.repo.po(row["nomor_po"]) if row else None
            if sid not in req["pengiriman"] or po is None or sid in accepted or sid in pending:
                continue
            try:
                before = as_float(pr.get("late_h_before"), "late_h_before", 0.0)
                after = as_float(pr.get("late_h_after"), "late_h_after", 0.0)
                cost = as_float(need(pr, "surcharge_total_jt")["surcharge_total_jt"], "surcharge_total_jt")
            except PayloadError as exc:  # proposal cacat = tidak ditawarkan; proposal lain tetap dinilai
                reasoning.append(f"{sid}: proposal diabaikan ({exc})")
                continue
            benefit = po["denda_per_jam_juta"] * (before - after)
            ok = cost >= 0 and benefit >= ratio * cost
            needs_human = ok and cost > limit
            verdict = "REJECT" if not ok else ("MENUNGGU PERSETUJUAN " + HUMAN_ROLE if needs_human else "ACCEPT")
            reasoning.append(f"{sid}: manfaat (denda dihindari) Rp{benefit:.1f} jt vs surcharge Rp{cost} jt -> {verdict}"
                             + (f" (di atas batas otonomi agen Rp{limit} jt)" if needs_human else ""))
            if needs_human:  # governance: agen TIDAK boleh menyetujui sendiri biaya express di atas batas
                pending.append(sid)
                self.repo.db.execute("INSERT OR REPLACE INTO persetujuan_ekspres VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (
                    rid, sid, cost, round(benefit, 2), before, after, "MENUNGGU", self.now_id(), None, None, "",
                    msg.get("conversation_id"), msg.get("message_id"), msg.get("sender") or self.PROVIDER))
            elif ok:
                accepted.append(sid)
                self._activate_express(rid, sid, cost)
        if pending:
            outcome = f"ACCEPT {accepted}; " if accepted else ""
            outcome += f"{pending} menunggu persetujuan {HUMAN_ROLE}"
            self.repo.close_request(rid, "MENUNGGU_PERSETUJUAN", None)
        else:
            outcome = f"ACCEPT express {accepted}" if accepted else "REJECT semua proposal"
            self.repo.close_request(rid, "DITERIMA" if accepted else "DITOLAK", self.now_id())
        self.decide("EVALUATE_EXPRESS", "Proposal express GlobalCargo", reasoning, outcome,
                    human_required=bool(pending), conversation_id=msg.get("conversation_id"))
        if accepted:
            res = self.reply(msg, "ACCEPT", {"request_id": rid, "accepted": accepted})
            if not res.get("accepted"):  # ACCEPT tidak sampai: batalkan seluruh evaluasi, proposal bisa diproses ulang
                for sid in accepted:
                    self._deactivate_express(sid)
                self.repo.db.execute("DELETE FROM persetujuan_ekspres WHERE id_permintaan=?", (rid,))
                self.repo.close_request(rid, "TERBUKA", None)
                self.ctx.audit(self.name, "BALASAN_GAGAL_DIKIRIM", {
                    "decision": f"ACCEPT express {accepted} tidak terkirim; kontrak express dibatalkan, CFP dibuka lagi",
                    "error": res.get("error")}, human_required=True)
                return {"accepted": [], "awaiting_human": [], "error": "balasan tidak terkirim"}
        elif not pending:
            self.reply(msg, "REJECT", {"request_id": rid, "reason": "biaya > manfaat"})
        return {"accepted": accepted, "awaiting_human": pending}

    def decide_express(self, rid: str, sid: str, approve: bool, officer: str, role: str, notes: str = "") -> dict:
        """Keputusan MANUSIA atas proposal express di atas batas otonomi agen (human-in-the-loop)."""
        if role != HUMAN_ROLE:
            raise PermissionError(f"Hanya role {HUMAN_ROLE} yang boleh memutuskan biaya express")
        row = self.repo.db.one("SELECT * FROM persetujuan_ekspres WHERE id_permintaan=? AND id_pengiriman=?", (rid, sid))
        if row is None:
            raise KeyError(f"{rid}/{sid}")
        if row["status"] != "MENUNGGU":
            raise ValueError(f"Proposal {rid}/{sid} sudah diputuskan ({row['status']})")
        officer = officer or HUMAN_ROLE
        status = "DISETUJUI" if approve else "DITOLAK"
        common = dict(conversation_id=row["id_percakapan"], in_reply_to=row["id_pesan"])
        if approve:
            # kondisi bisa berubah sejak proposal dibuat: jangan memobilisasi truk subkon untuk pengiriman yang
            # sekarang ditahan Bea Cukai atau sudah tidak terlambat. Proposal seperti itu hanya bisa ditolak.
            s = self.repo.shipment(sid)
            if s is None or s["status_pabean"] != "RILIS":
                raise ValueError(f"{sid} sekarang berstatus pabean {s['status_pabean'] if s else '-'} (bukan RILIS); "
                                 "express tidak bisa disetujui. Tolak proposal ini.")
            if not (s["terlambat_jam"] or 0) > 0:
                raise ValueError(f"{sid} sudah tidak terlambat menurut rencana truk terbaru; express tidak diperlukan. "
                                 "Tolak proposal ini.")
            self._activate_express(rid, sid, row["biaya_tambahan_juta"])
            res = self.send(row["penyedia_agen"], "ACCEPT", "express_request", {"request_id": rid, "accepted": [sid]},
                            **common)
            if not res.get("accepted"):  # GlobalCargo tidak tahu: batalkan, biarkan proposal tetap MENUNGGU untuk dicoba lagi
                self._deactivate_express(sid)
                raise RuntimeError("Keputusan belum tersimpan: ACCEPT gagal dikirim (message bus Control Center tidak "
                                   "tersedia). Coba lagi.")
        self.repo.db.execute("UPDATE persetujuan_ekspres SET status=?, diputuskan_oleh=?, diputuskan_pada=?, catatan=? "
                             "WHERE id_permintaan=? AND id_pengiriman=?", (status, officer, self.now_id(), notes, rid, sid))
        left = self.repo.db.scalar("SELECT COUNT(*) FROM persetujuan_ekspres WHERE id_permintaan=? AND status='MENUNGGU'",
                                   (rid,))
        any_contract = self.repo.db.scalar("SELECT COUNT(*) FROM kontrak_angkutan WHERE id_permintaan=? AND jenis='EKSPRES'",
                                           (rid,))
        if not left:
            self.repo.close_request(rid, "DITERIMA" if any_contract else "DITOLAK", self.now_id())
        if not approve and not left and not any_contract:
            self.send(row["penyedia_agen"], "REJECT", "express_request",
                      {"request_id": rid, "reason": f"ditolak {HUMAN_ROLE}"}, **common)
        decision = f"{'SETUJU' if approve else 'TOLAK'} express {sid} (surcharge Rp{row['biaya_tambahan_juta']} jt)"
        self.ctx.audit("trade_officer", f"EXPRESS_{status}", {
            "decision": decision, "request_id": rid, "shipment_id": sid, "officer": officer, "notes": notes},
            human_required=True)
        self.ctx.bus.report_decision({
            "enterprise": self.ctx.eid, "agent": f"{self.ctx.eid}.trade_officer (HUMAN)", "action": f"EXPRESS_{status}",
            "perception": f"Rekomendasi agen: manfaat Rp{row['manfaat_juta']} jt vs surcharge Rp{row['biaya_tambahan_juta']} jt",
            "reasoning": [notes or "-"], "decision": f"{decision} oleh {officer}", "alternatives": [], "kpi": {},
            "human_required": True, "strategy": self.ctx.strategy, "sim_time_h": self.ctx.now(),
            "conversation_id": row["id_percakapan"]})
        return {"id_permintaan": rid, "id_pengiriman": sid, "status": status}
