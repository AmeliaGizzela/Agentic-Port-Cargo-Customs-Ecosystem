"""Unit test ImportExport Corp (tanpa server): Document NLP, rule engine, dan kedua agen dengan message bus tiruan.

Jalankan: python -m pytest tests/test_importexport.py -q
"""
import json
from types import SimpleNamespace

import pytest

from common.agent_base import EnterpriseContext
from common.config import DATA_DIR
from common.db import Database
from data import master_data as M
from enterprises.importexport import agents as A
from enterprises.importexport.doc_nlp import DOC_TYPES, UNKNOWN, DocClassifier, check_readiness, extract_fields

TRAIN_CSV = DATA_DIR / "importexport" / "doc_training.csv"
IE_SHIPMENTS = [s for s in M.SHIPMENTS if s["consignee"] == "PT ImportExport Corp"]


class FakeBus:
    """Pengganti BusClient: mencatat pesan & decision trace, bisa disimulasikan mati."""

    def __init__(self):
        self.sent, self.trace, self.up = [], [], True

    def send(self, message: dict) -> dict:
        if not self.up:
            return {"accepted": False, "error": "bus mati"}
        m = dict(message, message_id=f"OUT-{len(self.sent) + 1:03d}")
        self.sent.append(m)
        return {"accepted": True, "message_id": m["message_id"]}

    def report_decision(self, record: dict) -> None:
        self.trace.append(record)

    def of(self, task: str, mtype: str | None = None) -> list[dict]:
        return [m for m in self.sent if m["task"] == task and mtype in (None, m["message_type"])]


@pytest.fixture(scope="module")
def clf(tmp_path_factory):
    return DocClassifier(tmp_path_factory.mktemp("ie_model"), TRAIN_CSV).load_or_train()


@pytest.fixture
def ie(tmp_path, clf):
    db = Database(tmp_path / "importexport.db")
    ctx = EnterpriseContext("importexport", db, audit_table="log_audit")
    ctx.bus = FakeBus()
    repo = A.IERepo(db)
    repo.seed(clf)
    doc, proc = A.DocumentAgent(ctx, repo, clf), A.ProcurementAgent(ctx, repo)
    ctx.agents = {doc.name: doc, proc.name: proc}
    yield SimpleNamespace(ctx=ctx, repo=repo, doc=doc, proc=proc, bus=ctx.bus, db=db)
    db.conn.close()


_n = iter(range(1, 10_000))


def msg(task: str, payload, mtype: str = "INFORM", sender: str = "mitra.agen") -> dict:
    return {"message_id": f"IN-{next(_n):04d}", "conversation_id": "CONV-TEST", "sender": sender,
            "receiver": "importexport.x", "message_type": mtype, "task": task, "payload": payload, "sim_time_h": 0.0}


def arrival_notice() -> dict:
    vessels = {}
    for s in IE_SHIPMENTS:
        v = next(x for x in M.VESSELS if x["vessel_id"] == s["vessel_id"])
        vessels.setdefault(v["vessel_id"], {"vessel_id": v["vessel_id"], "name": v["name"], "eta_h": v["eta_h"], "bl": []})
        vessels[v["vessel_id"]]["bl"].append({"bl_no": s["bl_no"], "shipment_ref": s["shipment_id"],
                                              "containers": s["containers"]})
    return msg("arrival_notice", {"vessels": list(vessels.values())}, sender="oceanline.manifest_agent")


def start_day(ie) -> None:
    assert ie.doc.handle(arrival_notice())["checked"] == len(IE_SHIPMENTS)


def release(ie, sid: str, status: str = "RELEASED", lane: str = "GREEN", release_h: float | None = 0.5) -> dict:
    return ie.doc.handle(msg("customs_release", {"shipment_ref": sid, "status": status, "lane": lane,
                                                 "release_h": release_h if status == "RELEASED" else None,
                                                 "note": "Keputusan petugas uji"}, sender="customs.risk_agent"))


def errors(ie) -> list:
    return [e for e in ie.ctx.get_audit(500) if e["action"] == "ERROR"]


# ------------------------------------------------------------------------------------------ Document NLP
@pytest.mark.parametrize("text", ["", None, "   \n\t ", "Quantity: , pcs\nGross Weight: , kg", "Total Amount: USD ,.00",
                                  "Number of Containers: \nPackages:  x", "\x00\x01\x0c <tag> & ]]>", "asdkjh qwe 123 !!!"])
def test_extract_fields_never_raises_on_broken_text(text):
    out = extract_fields(text)
    assert isinstance(out, dict)
    assert "quantity" not in out and "gross_weight_kg" not in out  # nilai yang tidak bisa diurai dilewati


def test_extract_fields_stays_on_one_line_and_handles_crlf():
    out = extract_fields("Consignee:\nNotify Party: PIHAK LAIN\nB/L No: OL123")
    assert "consignee" not in out and out["bl_no"] == "OL123"       # nilai kosong tidak mengambil baris berikutnya
    out = extract_fields("Vessel: MV Ocean Pioneer\r\nGross Weight: 64,000 kg\r\nQuantity: 120,000 pcs\r\n")
    assert out == {"vessel": "MV Ocean Pioneer", "gross_weight_kg": 64000, "quantity": 120000}


def test_synthetic_documents_are_classified_as_their_type(clf):
    for sub in ("documents", "documents_pending"):
        for f in sorted((DATA_DIR / "importexport" / sub).glob("*.txt")):
            c = clf.classify(f.read_text(encoding="utf-8"))
            assert c["dikenali"] and c["jenis"] == f.stem.split("_", 1)[1], f.name


def test_empty_or_random_text_is_not_recognized(clf):
    assert clf.classify("") == {"jenis": UNKNOWN, "keyakinan": 0.0, "dikenali": False, "kandidat": []}
    c = clf.classify("asdkjh qwe 123 !!! ###")
    assert c["jenis"] == UNKNOWN and not c["dikenali"] and len(c["kandidat"]) == 3
    assert clf.predict("")[0] in DOC_TYPES  # prediksi mentah tetap tidak melempar exception


def test_classifier_retrains_when_saved_model_is_corrupt(tmp_path):
    c = DocClassifier(tmp_path, TRAIN_CSV)
    c.train()
    c.path.write_bytes(b"bukan berkas joblib")
    again = DocClassifier(tmp_path, TRAIN_CSV).load_or_train()
    assert again.metrics["accuracy"] > 0.9 and again.classify("COMMERCIAL INVOICE\nInvoice No: INV-1")["jenis"] == "INVOICE"


def test_readiness_ignores_unrecognized_docs_and_survives_missing_po():
    po = {"kode_hs": "8542.31", "nilai_usd": 1000, "klaim_fta": "", "wajib_izin_impor": 0}
    good = {"hs_code": "8542.31", "total_value_usd": 1000.0, "quantity": 5, "consignee": "PT ImportExport Corp"}
    docs = [{"jenis": "INVOICE", "fields": good}, {"jenis": "PACKING_LIST", "fields": {"quantity": 5}},
            {"jenis": UNKNOWN, "fields": {}, "nama_file": "acak.txt"}]
    res = check_readiness(po, {}, docs, None)
    assert res["status"] == "INCOMPLETE" and res["missing"] == ["BILL_OF_LADING"] and res["unrecognized"] == ["acak.txt"]
    res = check_readiness(po, {}, docs + [{"jenis": "BILL_OF_LADING", "fields": {}}], None)
    assert res["status"] == "COMPLETE" and res["score"] == 1.0
    res = check_readiness(None, {}, docs, None)
    assert res["status"] == "INCOMPLETE" and "PO" in res["issues"][0]
    many = check_readiness({**po, "kode_hs": "0000.00"}, {}, [{"jenis": "INVOICE", "fields": {**good, "consignee": "PT Lain",
                                                                                               "total_value_usd": 1.0}}], None)
    assert 0.0 <= many["consistency"] <= 1.0


# ------------------------------------------------------------------------------- document_agent (alur normal)
def test_arrival_notice_checks_documents_declares_and_requests_trucking(ie):
    start_day(ie)
    st = {s["id_pengiriman"]: s for s in ie.repo.shipments()}
    assert {k for k, s in st.items() if s["status_dokumen"] == "COMPLETE"} == {"SHP-001", "SHP-002", "SHP-004", "SHP-005", "SHP-006"}
    assert st["SHP-003"]["status_dokumen"] == "INCOMPLETE" and st["SHP-003"]["nomor_aju"] is None
    decl = ie.bus.of("customs_declaration", "REQUEST")
    assert len(decl) == 5 and all(m["receiver"] == "customs.risk_agent" for m in decl)
    assert all(st[m["payload"]["shipment_ref"]]["nomor_aju"] == m["payload"]["declaration_no"] for m in decl)
    status = ie.bus.of("document_status")[0]
    assert status["receiver"] == "smartport.berth_planning_agent"
    assert {v["vessel_id"]: v["status"] for v in status["payload"]["vessels"]} == {
        "V001": "COMPLETE", "V002": "INCOMPLETE", "V003": "COMPLETE", "V005": "COMPLETE"}
    cfp = ie.bus.of("trucking_request", "CFP")
    assert len(cfp) == 1 and len(cfp[0]["payload"]["shipments"]) == 6
    assert all(s["status_angkutan"] == "CFP_DIKIRIM" for s in st.values())
    # arrival notice ulang (mis. ETA berubah) tidak menggandakan deklarasi maupun CFP
    ie.doc.handle(arrival_notice())
    assert len(ie.bus.of("customs_declaration")) == 5 and len(ie.bus.of("trucking_request", "CFP")) == 1
    assert not errors(ie) and ie.ctx.verify_audit_chain()["valid"]


def test_late_documents_complete_the_shipment_and_trigger_declaration(ie):
    start_day(ie)
    res = ie.doc.handle(msg("documents_received", {"shipment_id": "SHP-003"}, "ENV_EVENT", "environment.simulator"))
    assert res == {"status": "COMPLETE", "ingested": 2}
    s = ie.repo.shipment("SHP-003")
    assert s["status_dokumen"] == "COMPLETE" and s["status_pabean"] == "DIAJUKAN" and s["nomor_aju"]
    assert len(ie.bus.of("customs_declaration")) == 6
    last = ie.bus.of("document_status")[-1]["payload"]["vessels"]
    assert last == [{"vessel_id": "V002", "status": "COMPLETE", "shipments": [{"shipment_id": "SHP-003", "status": "COMPLETE"}]}]


def test_customs_status_progression_and_pib_status(ie):
    start_day(ie)
    aju = ie.repo.shipment("SHP-001")["nomor_aju"]
    pib = lambda: ie.db.one("SELECT * FROM pemberitahuan_impor WHERE nomor_aju=?", (aju,))  # noqa: E731
    assert pib()["status"] == "TERKIRIM"
    ack = msg("declaration_received", {"declaration_no": aju, "shipment_ref": "SHP-001", "status": "UNDER_REVIEW"})
    ie.doc.handle(ack)
    assert ie.repo.shipment("SHP-001")["status_pabean"] == "DALAM_PEMERIKSAAN" and pib()["status"] == "DITERIMA_BEA_CUKAI"
    release(ie, "SHP-001", lane="YELLOW", release_h=3.0)
    s = ie.repo.shipment("SHP-001")
    assert (s["status_pabean"], s["jalur"], s["waktu_rilis"]) == ("RILIS", "YELLOW", "20/11/2026 03:00")
    assert pib()["status"] == "RILIS" and "petugas" in pib()["catatan"]
    ie.doc.handle(ack)  # tanda terima yang datang terlambat tidak boleh menimpa RILIS
    assert ie.repo.shipment("SHP-001")["status_pabean"] == "RILIS" and pib()["status"] == "RILIS"
    release(ie, "SHP-001", status="HOLD", lane="RED")
    s = ie.repo.shipment("SHP-001")
    assert (s["status_pabean"], s["waktu_rilis"]) == ("DITAHAN", None) and pib()["status"] == "DITAHAN"


def test_declaration_is_not_marked_sent_when_bus_is_down(ie):
    ie.bus.up = False
    ie.doc.handle(arrival_notice())
    assert all(s["nomor_aju"] is None and s["status_pabean"] == "BELUM_DIAJUKAN" and s["status_angkutan"] == "BELUM_DIKONTRAK"
               for s in ie.repo.shipments())
    assert ie.db.scalar("SELECT COUNT(*) FROM pemberitahuan_impor") == 0
    ie.bus.up = True  # bus pulih: arrival notice berikutnya mengirim ulang semuanya
    ie.doc.handle(arrival_notice())
    assert len(ie.bus.of("customs_declaration")) == 5 and len(ie.bus.of("trucking_request", "CFP")) == 1


def test_manual_declaration_when_auto_submit_is_disabled(ie):
    ie.ctx.governance["decision_policy"]["auto_submit_declaration"] = False
    start_day(ie)
    assert not ie.bus.of("customs_declaration") and ie.repo.shipment("SHP-001")["nomor_aju"] is None
    with pytest.raises(PermissionError):
        ie.doc.submit_manual("SHP-001", "budi", "Viewer")
    with pytest.raises(ValueError):
        ie.doc.submit_manual("SHP-003", "adit", A.HUMAN_ROLE)      # dokumen belum lengkap
    with pytest.raises(KeyError):
        ie.doc.submit_manual("SHP-404", "adit", A.HUMAN_ROLE)
    out = ie.doc.submit_manual("SHP-001", "adit", A.HUMAN_ROLE)
    assert out["nomor_aju"] == ie.repo.shipment("SHP-001")["nomor_aju"] and len(ie.bus.of("customs_declaration")) == 1
    with pytest.raises(ValueError):
        ie.doc.submit_manual("SHP-001", "adit", A.HUMAN_ROLE)      # tidak boleh dobel


# ----------------------------------------------------------------------------------- pesan cacat / tak terduga
BAD_MESSAGES = [
    ("doc", "documents_received", "ENV_EVENT", {"shipment_id": "SHP-999"}),
    ("doc", "documents_received", "ENV_EVENT", {}),
    ("doc", "documents_received", "ENV_EVENT", None),
    ("doc", "arrival_notice", "INFORM", {}),
    ("doc", "arrival_notice", "INFORM", {"vessels": "V001"}),
    ("doc", "arrival_notice", "INFORM", {"vessels": [{"name": "tanpa id"}]}),
    ("doc", "arrival_notice", "INFORM", {"vessels": [{"vessel_id": "V009", "eta_h": "besok", "bl": []}]}),
    ("doc", "arrival_notice", "INFORM", {"vessels": [{"vessel_id": "V009", "eta_h": 5, "bl": [{"shipment_ref": "SHP-404"}, None]}]}),
    ("doc", "customs_release", "INFORM", {"shipment_ref": "SHP-404", "status": "RELEASED", "release_h": 3}),
    ("doc", "customs_release", "INFORM", {"shipment_ref": "SHP-001"}),
    ("doc", "customs_release", "INFORM", {"shipment_ref": "SHP-001", "status": "ENTAH"}),
    ("doc", "customs_release", "INFORM", {"shipment_ref": "SHP-001", "status": "RELEASED", "release_h": "nanti"}),
    ("doc", "declaration_received", "INFORM", {}),
    ("doc", "declaration_received", "INFORM", {"shipment_ref": ["SHP-001"]}),
    ("proc", "trucking_request", "PROPOSE", {}),
    ("proc", "trucking_request", "PROPOSE", {"request_id": "REQ-X", "offers": [{"shipment_id": "SHP-001", "price_per_trip_jt": 1.0}]}),
    ("proc", "trucking_request", "REFUSE", {"request_id": "REQ-X"}),
    ("proc", "delivery_plan", "INFORM", {}),
    ("proc", "delivery_plan", "INFORM", {"shipments": [{"shipment_id": "SHP-404", "status": "LATE", "late_h": 3}, "x"]}),
    ("proc", "delivery_plan", "INFORM", {"shipments": [{"shipment_id": "SHP-001", "late_h": "banyak"}]}),
    ("proc", "container_status", "INFORM", {"batches": [{"shipment_id": "SHP-001"}, {"shipment_id": "SHP-404"}, {}]}),
    ("proc", "container_status", "INFORM", {"batches": None}),
    ("proc", "express_request", "PROPOSE", {"request_id": "EXP-X", "proposals": [
        {"shipment_id": "SHP-001", "late_h_before": 5, "late_h_after": 0, "surcharge_total_jt": 1}]}),
    ("proc", "express_request", "REFUSE", {}),
    ("proc", "tugas_tak_dikenal", "INFORM", {"x": 1}),
    # angka ekstrem / bukan angka yang dulu lolos validasi lalu menjatuhkan konversi tanggal atau int()
    ("doc", "arrival_notice", "INFORM", {"vessels": [{"vessel_id": "V001", "eta_h": 1e9, "bl": [{"shipment_ref": "SHP-001"}]}]}),
    ("doc", "arrival_notice", "INFORM", {"vessels": [{"vessel_id": "V001", "eta_h": float("inf"), "bl": []}]}),
    ("doc", "customs_release", "INFORM", {"shipment_ref": "SHP-001", "status": "RELEASED", "release_h": 1e12}),
    ("doc", "customs_release", "INFORM", {"shipment_ref": "SHP-001", "status": "RELEASED", "release_h": 1,
                                         "declaration_no": "AJU-SHP-001-BASI"}),
    ("proc", "delivery_plan", "INFORM", {"shipments": [{"shipment_id": "SHP-001", "late_h": 2, "containers": "enam"}]}),
    ("proc", "delivery_plan", "INFORM", {"shipments": [{"shipment_id": "SHP-001", "late_h": 2, "last_delivery_h": 1e9}]}),
    ("proc", "container_status", "INFORM", {"batches": [{"shipment_id": "SHP-001", "ready_from_h": -1e15}]}),
]


@pytest.mark.parametrize("who,task,mtype,payload", BAD_MESSAGES)
def test_malformed_or_unsolicited_messages_never_crash_or_change_contracts(ie, who, task, mtype, payload):
    start_day(ie)
    before = (ie.db.query("SELECT * FROM kontrak_angkutan"), len(ie.bus.sent),
              [(s["id_pengiriman"], s["status_pabean"], s["ekspres"]) for s in ie.repo.shipments()])
    res = getattr(ie, who).handle(msg(task, payload, mtype))        # tidak boleh melempar exception
    assert isinstance(res, dict)
    after = (ie.db.query("SELECT * FROM kontrak_angkutan"), len(ie.bus.sent),
             [(s["id_pengiriman"], s["status_pabean"], s["ekspres"]) for s in ie.repo.shipments()])
    assert after == before                                          # tidak ada kontrak / pesan / status yang berubah
    assert ie.ctx.verify_audit_chain()["valid"]


def test_one_bad_item_does_not_block_the_valid_items_in_the_same_message(ie):
    notice = arrival_notice()
    notice["payload"]["vessels"] = [{"name": "tanpa id"}, {"vessel_id": "V404", "eta_h": "besok"}, None] + \
        notice["payload"]["vessels"] + [{"vessel_id": "V009", "eta_h": 1, "bl": [{"shipment_ref": "SHP-404"}]}]
    res = ie.doc.handle(notice)
    assert res["checked"] == 6 and len(res["unknown"]) == 3         # 2 kapal cacat + 1 pengiriman tak dikenal
    assert len(ie.bus.of("customs_declaration")) == 5
    ie.proc.handle(trucking_offer(ie, M.TRIP_PRICE_JT))
    plan = late_plan("SHP-001")
    plan["payload"]["shipments"] += [{"shipment_id": "SHP-002", "late_h": "banyak"}, {"shipment_id": "SHP-404", "late_h": 1}]
    assert ie.proc.handle(plan) == {"at_risk": 0}
    assert ie.repo.shipment("SHP-001")["terlambat_jam"] == 3.0 and ie.repo.shipment("SHP-002")["terlambat_jam"] == 0
    assert not errors(ie)


# --------------------------------------------------------------------------- procurement_agent: Contract Net
def trucking_offer(ie, prices: dict[str, float]) -> dict:
    cfp = ie.bus.of("trucking_request", "CFP")[-1]
    offers = [{"shipment_id": s["shipment_id"], "containers": s["containers"], "destination": s["destination"],
               "price_per_trip_jt": prices[s["destination"]]} for s in cfp["payload"]["shipments"]]
    return msg("trucking_request", {"request_id": cfp["payload"]["request_id"], "offers": offers}, "PROPOSE",
               "globalcargo.commercial_agent")


def test_trucking_offers_within_price_limit_are_contracted(ie):
    start_day(ie)
    offer = trucking_offer(ie, M.TRIP_PRICE_JT)
    assert ie.proc.handle(offer) == {"accepted": 6, "declined": []}
    reply = ie.bus.of("trucking_request", "ACCEPT")[0]
    assert reply["receiver"] == "globalcargo.commercial_agent" and reply["in_reply_to"] == offer["message_id"]
    assert sorted(reply["payload"]["accepted"]) == sorted(s["shipment_id"] for s in IE_SHIPMENTS)
    assert ie.db.scalar("SELECT COUNT(*) FROM kontrak_angkutan WHERE jenis='STANDAR'") == 6
    assert all(s["status_angkutan"] == "DIKONTRAK" for s in ie.repo.shipments())
    # penawaran yang sama dikirim ulang (duplikat) diabaikan: CFP sudah ditutup
    assert ie.proc.handle(offer).get("ignored") and len(ie.bus.of("trucking_request", "ACCEPT")) == 1


def test_trucking_offers_above_price_limit_are_declined_not_left_hanging(ie):
    start_day(ie)
    res = ie.proc.handle(trucking_offer(ie, {"WH_CIKARANG": 3.0, "WH_KARAWANG": 9.9}))
    assert res["accepted"] == 3 and sorted(res["declined"]) == ["SHP-002", "SHP-003", "SHP-005"]
    st = {s["id_pengiriman"]: s["status_angkutan"] for s in ie.repo.shipments()}
    assert st["SHP-001"] == "DIKONTRAK" and st["SHP-002"] == "PENAWARAN_DITOLAK"
    assert sorted(ie.bus.of("trucking_request", "ACCEPT")[0]["payload"]["accepted"]) == ["SHP-001", "SHP-004", "SHP-006"]


def test_all_trucking_offers_too_expensive_sends_reject(ie):
    start_day(ie)
    assert ie.proc.handle(trucking_offer(ie, {"WH_CIKARANG": 9.0, "WH_KARAWANG": 9.9}))["accepted"] == 0
    assert not ie.bus.of("trucking_request", "ACCEPT") and len(ie.bus.of("trucking_request", "REJECT")) == 1
    assert ie.db.scalar("SELECT COUNT(*) FROM kontrak_angkutan") == 0


# ------------------------------------------------------------------- procurement_agent: express + human-in-the-loop
def late_plan(sid: str = "SHP-001", late_h: float = 3.0) -> dict:
    s = next(x for x in IE_SHIPMENTS if x["shipment_id"] == sid)
    return msg("delivery_plan", {"plan_version": 2, "shipments": [{
        "shipment_id": sid, "status": "LATE", "last_delivery_h": s["deadline_h"] + late_h, "late_h": late_h,
        "containers": s["containers"], "late_containers": 2, "deadline_h": s["deadline_h"]}]},
        sender="globalcargo.fleet_planning_agent")


def express_cfp(ie, sid: str = "SHP-001") -> dict:
    start_day(ie)
    ie.proc.handle(trucking_offer(ie, M.TRIP_PRICE_JT))
    release(ie, sid)
    assert "cfp" in ie.proc.handle(late_plan(sid))
    return ie.bus.of("express_request", "CFP")[-1]


def proposal(cfp: dict, cost: float, before: float = 3.0, after: float = 0.0) -> dict:
    sid = cfp["payload"]["shipments"][0]["shipment_id"]
    return msg("express_request", {"request_id": cfp["payload"]["request_id"], "proposals": [{
        "shipment_id": sid, "subcon_trucks": 1, "surcharge_per_container_jt": cost / 8, "surcharge_total_jt": cost,
        "late_h_before": before, "late_h_after": after}]}, "PROPOSE", "globalcargo.commercial_agent")


def test_late_delivery_triggers_express_cfp_only_when_collaborative_and_released(ie):
    start_day(ie)
    ie.proc.handle(trucking_offer(ie, M.TRIP_PRICE_JT))
    assert ie.proc.handle(late_plan()) == {"at_risk": 0}            # belum rilis Bea Cukai -> belum dinegosiasikan
    s = ie.repo.shipment("SHP-001")
    assert (s["status_angkutan"], s["terlambat_jam"], s["eta_gudang_terakhir"]) == ("LATE", 3.0, "20/11/2026 23:00")
    release(ie, "SHP-001")
    ie.ctx.config["strategy"] = "local"
    assert ie.proc.handle(late_plan()) == {"at_risk": 1} and not ie.bus.of("express_request")
    ie.ctx.config["strategy"] = "collaborative"
    assert "cfp" in ie.proc.handle(late_plan())
    item = ie.bus.of("express_request", "CFP")[0]["payload"]["shipments"][0]
    assert item["max_surcharge_per_container_jt"] == round(25 * 3.0 / 8 / 1.2, 2)   # denda 25 jt/j, 8 kontainer, rasio 1,2
    assert ie.proc.handle(late_plan()) == {"at_risk": 0}            # tidak mengirim CFP kedua untuk shipment yang sama


def test_express_within_agent_limit_is_accepted_automatically(ie):
    cfp = express_cfp(ie)
    res = ie.proc.handle(proposal(cfp, cost=10.0))                  # manfaat 75 jt >= 1,2 x 10 jt, di bawah batas 50 jt
    assert res == {"accepted": ["SHP-001"], "awaiting_human": []}
    assert ie.repo.shipment("SHP-001")["ekspres"] == 1 and len(ie.bus.of("express_request", "ACCEPT")) == 1
    assert ie.db.one("SELECT * FROM kontrak_angkutan WHERE id_kontrak='KX-SHP-001'")["biaya_tambahan_total"] == 10.0


def test_broken_express_proposal_is_skipped_but_valid_one_is_still_evaluated(ie):
    cfp = express_cfp(ie)
    good = proposal(cfp, cost=10.0)
    good["payload"]["proposals"] = [{"shipment_id": "SHP-001", "surcharge_total_jt": "mahal"}, {"shipment_id": "SHP-001"},
                                    {"shipment_id": "SHP-404", "surcharge_total_jt": 1}] + good["payload"]["proposals"]
    assert ie.proc.handle(good) == {"accepted": ["SHP-001"], "awaiting_human": []}
    assert len(ie.bus.of("express_request", "ACCEPT")) == 1 and not errors(ie)


def test_express_without_enough_benefit_is_rejected(ie):
    cfp = express_cfp(ie)
    assert ie.proc.handle(proposal(cfp, cost=70.0))["accepted"] == []   # manfaat 75 jt < 1,2 x 70 jt
    assert ie.repo.shipment("SHP-001")["ekspres"] == 0 and len(ie.bus.of("express_request", "REJECT")) == 1


def test_express_above_agent_limit_waits_for_trade_officer(ie):
    cfp = express_cfp(ie)
    rid = cfp["payload"]["request_id"]
    res = ie.proc.handle(proposal(cfp, cost=60.0))                  # menguntungkan (75 >= 72) tetapi > batas otonomi 50 jt
    assert res == {"accepted": [], "awaiting_human": ["SHP-001"]}
    assert ie.repo.shipment("SHP-001")["ekspres"] == 0              # AI tidak menyetujui sendiri
    assert not ie.bus.of("express_request", "ACCEPT") and not ie.bus.of("express_request", "REJECT")
    assert [(p["id_pengiriman"], p["status"]) for p in ie.repo.pending_approvals()] == [("SHP-001", "MENUNGGU")]
    assert ie.proc.last_decision["human_required"] is True
    with pytest.raises(PermissionError):
        ie.proc.decide_express(rid, "SHP-001", True, "budi", "Procurement Manager")
    with pytest.raises(KeyError):
        ie.proc.decide_express(rid, "SHP-404", True, "adit", A.HUMAN_ROLE)
    assert ie.repo.shipment("SHP-001")["ekspres"] == 0
    out = ie.proc.decide_express(rid, "SHP-001", True, "adit", A.HUMAN_ROLE, "produksi kritis")
    assert out["status"] == "DISETUJUI" and ie.repo.shipment("SHP-001")["ekspres"] == 1
    accept = ie.bus.of("express_request", "ACCEPT")[0]
    assert accept["receiver"] == "globalcargo.commercial_agent" and accept["payload"] == {"request_id": rid, "accepted": ["SHP-001"]}
    assert ie.bus.trace[-1]["agent"].endswith("(HUMAN)") and ie.bus.trace[-1]["human_required"]
    with pytest.raises(ValueError):
        ie.proc.decide_express(rid, "SHP-001", False, "adit", A.HUMAN_ROLE)   # keputusan tidak bisa diubah diam-diam
    assert not errors(ie) and ie.ctx.verify_audit_chain()["valid"]


def test_trade_officer_can_reject_express(ie):
    cfp = express_cfp(ie)
    rid = cfp["payload"]["request_id"]
    ie.proc.handle(proposal(cfp, cost=60.0))
    assert ie.proc.decide_express(rid, "SHP-001", False, "adit", A.HUMAN_ROLE)["status"] == "DITOLAK"
    assert ie.repo.shipment("SHP-001")["ekspres"] == 0 and not ie.bus.of("express_request", "ACCEPT")
    assert ie.bus.of("express_request", "REJECT")[0]["payload"]["request_id"] == rid
    assert ie.repo.request(rid, "EKSPRES")["status"] == "DITOLAK"


def test_express_approval_is_not_recorded_when_accept_cannot_be_sent(ie):
    cfp = express_cfp(ie)
    rid = cfp["payload"]["request_id"]
    ie.proc.handle(proposal(cfp, cost=60.0))
    ie.bus.up = False
    with pytest.raises(RuntimeError):
        ie.proc.decide_express(rid, "SHP-001", True, "adit", A.HUMAN_ROLE)
    assert ie.repo.shipment("SHP-001")["ekspres"] == 0 and ie.repo.pending_approvals()[0]["status"] == "MENUNGGU"
    assert ie.db.scalar("SELECT COUNT(*) FROM kontrak_angkutan WHERE jenis='EKSPRES'") == 0
    ie.bus.up = True                                                # bus pulih: keputusan yang sama bisa diulang
    assert ie.proc.decide_express(rid, "SHP-001", True, "adit", A.HUMAN_ROLE)["status"] == "DISETUJUI"
    assert len(ie.bus.of("express_request", "ACCEPT")) == 1 and ie.repo.shipment("SHP-001")["ekspres"] == 1


def test_express_approval_is_revalidated_against_current_shipment_state(ie):
    cfp = express_cfp(ie)
    rid = cfp["payload"]["request_id"]
    ie.proc.handle(proposal(cfp, cost=60.0))
    release(ie, "SHP-001", status="HOLD", lane="RED")               # sesudah proposal dibuat, Bea Cukai menahan barang
    with pytest.raises(ValueError, match="bukan RILIS"):
        ie.proc.decide_express(rid, "SHP-001", True, "adit", A.HUMAN_ROLE)
    release(ie, "SHP-001")
    ie.proc.handle(late_plan("SHP-001", late_h=0.0))                # rencana truk baru: sudah tidak terlambat
    with pytest.raises(ValueError, match="tidak terlambat"):
        ie.proc.decide_express(rid, "SHP-001", True, "adit", A.HUMAN_ROLE)
    assert ie.repo.shipment("SHP-001")["ekspres"] == 0 and not ie.bus.of("express_request", "ACCEPT")
    assert ie.proc.decide_express(rid, "SHP-001", False, "adit", A.HUMAN_ROLE)["status"] == "DITOLAK"


def test_trucking_contract_is_rolled_back_when_accept_cannot_be_sent(ie):
    start_day(ie)
    offer = trucking_offer(ie, M.TRIP_PRICE_JT)
    ie.bus.up = False
    assert ie.proc.handle(offer)["accepted"] == 0
    assert ie.db.scalar("SELECT COUNT(*) FROM kontrak_angkutan") == 0
    assert all(s["status_angkutan"] == "CFP_DIKIRIM" for s in ie.repo.shipments())
    ie.bus.up = True                                                # penawaran yang sama dikirim ulang -> diproses normal
    assert ie.proc.handle(offer)["accepted"] == 6 and len(ie.bus.of("trucking_request", "ACCEPT")) == 1


def test_trade_officer_can_retender_shipments_without_contract(ie):
    start_day(ie)
    ie.proc.handle(trucking_offer(ie, {"WH_CIKARANG": 3.0, "WH_KARAWANG": 9.9}))
    with pytest.raises(PermissionError):
        ie.proc.retender("SHP-002", "budi", "Viewer")
    with pytest.raises(ValueError):
        ie.proc.retender("SHP-001", "adit", A.HUMAN_ROLE)           # sudah dikontrak
    with pytest.raises(KeyError):
        ie.proc.retender("SHP-404", "adit", A.HUMAN_ROLE)
    assert ie.proc.retender("SHP-002", "adit", A.HUMAN_ROLE)["status_angkutan"] == "CFP_DIKIRIM"
    cfp = ie.bus.of("trucking_request", "CFP")[-1]
    assert [s["shipment_id"] for s in cfp["payload"]["shipments"]] == ["SHP-002"]
    assert ie.proc.handle(trucking_offer(ie, M.TRIP_PRICE_JT)) == {"accepted": 1, "declined": []}
    assert ie.repo.shipment("SHP-002")["status_angkutan"] == "DIKONTRAK"
    ie.bus.up = False                                               # bus mati: status dikembalikan, bukan menggantung
    with pytest.raises(RuntimeError):
        ie.proc.retender("SHP-003", "adit", A.HUMAN_ROLE)
    assert ie.repo.shipment("SHP-003")["status_angkutan"] == "PENAWARAN_DITOLAK"


def test_declaration_is_recovered_when_customs_answers_a_submission_we_thought_failed(ie):
    ie.bus.up = False
    ie.doc.handle(arrival_notice())                                 # kita mengira PIB gagal terkirim (mis. timeout)
    ie.bus.up = True
    assert ie.repo.shipment("SHP-001")["nomor_aju"] is None
    ie.doc.handle(msg("declaration_received", {"declaration_no": "AJU-SHP-001-AB12", "shipment_ref": "SHP-001"}))
    s = ie.repo.shipment("SHP-001")
    assert (s["nomor_aju"], s["status_pabean"]) == ("AJU-SHP-001-AB12", "DALAM_PEMERIKSAAN")
    ie.doc.handle(arrival_notice())                                 # tidak mengajukan SHP-001 untuk kedua kalinya
    assert "SHP-001" not in [m["payload"]["shipment_ref"] for m in ie.bus.of("customs_declaration")]
    stale = msg("customs_release", {"shipment_ref": "SHP-001", "status": "RELEASED", "release_h": 2.0,
                                    "declaration_no": "AJU-SHP-001-LAMA"})
    assert ie.doc.handle(stale).get("ignored") and ie.repo.shipment("SHP-001")["status_pabean"] == "DALAM_PEMERIKSAAN"
    ok = msg("customs_release", {"shipment_ref": "SHP-001", "status": "RELEASED", "release_h": 2.0, "lane": "GREEN",
                                 "declaration_no": "AJU-SHP-001-AB12"})
    assert ie.doc.handle(ok) == {"status": "RILIS"}


def test_seed_honours_the_configured_confidence_threshold(tmp_path, clf):
    db = Database(tmp_path / "ketat.db")
    repo = A.IERepo(db)
    repo.seed(clf, min_confidence=1.01)                             # ambang mustahil -> semua dokumen tidak dikenali
    assert {r["jenis_prediksi"] for r in db.query("SELECT jenis_prediksi FROM dokumen")} == {UNKNOWN}
    assert repo.readiness(repo.shipment("SHP-001"))["status"] == "INCOMPLETE"
    db.conn.close()


def test_governance_file_declares_the_policies_the_agents_read():
    gov = json.loads((DATA_DIR.parent / "enterprises" / "importexport" / "governance.json").read_text(encoding="utf-8"))
    for key in ("max_standard_trip_price_jt", "express_requires_benefit_ratio", "express_human_approval_above_jt",
                "min_doc_confidence", "auto_submit_declaration"):
        assert key in gov["decision_policy"], key
    assert gov["access"]["tindakan_petugas"] == [] and gov["access"]["dokumen"] == ["customs"]
