"""Integration test ImportExport Corp <-> Control Center (orkestrator) & mitra, terhadap ekosistem yang SEDANG BERJALAN.

Jalankan `python run_all.py --no-dash` di terminal lain, lalu: python -m pytest tests/test_integration_importexport.py -v
Otomatis di-skip bila Control Center tidak aktif. PERHATIAN: test ini me-reset state simulasi (jangan dijalankan saat demo).
"""
import time
import xml.etree.ElementTree as ET

import pytest
import requests

from common import schema_mapping as sm
from common.config import API_KEYS, api_url

CC, IE = api_url("control_center"), api_url("importexport")
KEY = {eid: {"X-API-Key": k} for eid, k in API_KEYS.items()}
TRADE_OFFICER = {**KEY["importexport"], "X-User-Role": "Trade Officer"}
CC_H = KEY["control_center"]  # endpoint kendali Control Center memakai API key (wajib setelah revisi/control-center)


def _up() -> bool:
    try:
        return requests.get(f"{CC}/health", timeout=2).status_code == 200 and \
            requests.get(f"{IE}/health", timeout=2).status_code == 200
    except Exception:
        return False


pytestmark = pytest.mark.skipif(not _up(), reason="server belum berjalan (python run_all.py --no-dash)")


def run(scenario: str, strategy: str = "collaborative", auto_officer: bool = True, policy_overrides: dict | None = None) -> dict:
    r = requests.post(f"{CC}/scenario/run", json={"scenario_id": scenario, "strategy": strategy, "auto_officer": auto_officer,
                                                  "bus_delay_s": 0, "policy_overrides": policy_overrides}, headers=CC_H, timeout=30)
    assert r.status_code == 200, r.text
    for _ in range(300):
        st = requests.get(f"{CC}/scenario/status", headers=CC_H, timeout=30).json()["run"]
        if st["status"] in ("DONE", "FAILED"):
            assert st["status"] == "DONE", st.get("error")
            return st
        time.sleep(1)
    raise TimeoutError(scenario)


def wait_idle() -> None:
    assert requests.post(f"{CC}/sim/wait-idle", headers=CC_H, timeout=200).json()["idle"]


def ie_rows(path: str, params: dict | None = None, headers: dict | None = None) -> list[dict]:
    r = requests.get(f"{IE}{path}", params=params, headers=headers or KEY["importexport"], timeout=30)
    assert r.status_code == 200, f"{path}: {r.status_code} {r.text[:200]}"
    assert r.headers["content-type"].startswith("application/xml")
    return [{c.tag: c.text for c in el} for el in ET.fromstring(r.text)]


def shipments() -> dict[str, dict]:
    return {s["id_pengiriman"]: s for s in ie_rows("/api/xml/pengiriman")}


def bus_messages(enterprise: str | None = "importexport") -> list[dict]:
    q = f"&enterprise={enterprise}" if enterprise else ""
    return requests.get(f"{CC}/a2a/messages?limit=1000{q}", headers=KEY["control_center"], timeout=30).json()["messages"]


def no_agent_errors() -> None:
    audit = requests.get(f"{IE}/audit?limit=500", headers=KEY["importexport"], timeout=30).json()
    assert audit["chain"]["valid"]
    assert [e["detail"] for e in audit["entries"] if e["action"] == "ERROR"] == []


# ------------------------------------------------------------------ orkestrator mengenali & mengakses ImportExport
def test_control_center_discovers_importexport_agents():
    reg = {r["enterprise"]: r for r in requests.get(f"{CC}/registry", headers=CC_H, timeout=30).json()["registry"]}
    item = reg["importexport"]
    assert item["health"] == "UP"
    assert {a["address"] for a in item["card"]["agents"]} == {"importexport.document_agent", "importexport.procurement_agent"}
    assert "application/xml" in item["card"]["defaultOutputModes"]
    assert len(item["status"]["agents"]) == 2


def test_governance_returns_403_401_not_500():
    requests.post(f"{CC}/sim/reset", headers=CC_H, timeout=120)
    assert requests.get(f"{IE}/api/xml/pesanan", headers=KEY["globalcargo"]).status_code == 403
    assert requests.get(f"{IE}/api/xml/pesanan").status_code == 401
    assert requests.get(f"{IE}/api/xml/shared/status-pengiriman", headers=KEY["oceanline"]).status_code == 403
    for consumer in ("control_center", "globalcargo", "smartport"):
        assert requests.get(f"{IE}/api/xml/shared/status-pengiriman", headers=KEY[consumer]).status_code == 200
    # isi dokumen: hanya pemilik & Customs (data minimization), Control Center tidak
    q = {"id_dokumen": "SHP-001_INVOICE"}
    assert "Invoice No" in ie_rows("/api/xml/dokumen/teks", q, KEY["customs"])[0]["teks"]
    assert requests.get(f"{IE}/api/xml/dokumen/teks", params=q, headers=KEY["control_center"]).status_code == 403
    assert requests.get(f"{IE}/api/xml/dokumen/teks", params={"id_dokumen": "TIDAK-ADA"},
                        headers=KEY["importexport"]).status_code == 404
    # aksi petugas hanya untuk ImportExport sendiri, bahkan Control Center ditolak
    assert requests.get(f"{IE}/api/xml/ekspres/persetujuan", headers=KEY["control_center"]).status_code == 403
    audit = requests.get(f"{IE}/audit", headers=KEY["control_center"])
    assert audit.status_code == 200 and audit.json()["chain"]["valid"]
    assert any(e["action"] == "ACCESS_DENIED" for e in audit.json()["entries"])


def test_control_center_calls_importexport_mcp_tool():
    requests.post(f"{CC}/sim/reset", headers=CC_H, timeout=120)
    body = {"jsonrpc": "2.0", "id": 7, "method": "tools/call",
            "params": {"name": "get_document_readiness", "arguments": {"shipment_id": "SHP-003"}}}
    ok = requests.post(f"{IE}/mcp", json=body, headers=KEY["control_center"], timeout=30).json()
    assert ok["result"]["structuredContent"]["readiness"] == [{"shipment_id": "SHP-003", "status": "INCOMPLETE", "score": 0.833}]
    body["params"]["arguments"] = {"argumen_asing": 1}                       # argumen tak dikenal tidak membuat 500
    assert len(requests.post(f"{IE}/mcp", json=body, headers=KEY["smartport"], timeout=30).json()
               ["result"]["structuredContent"]["readiness"]) == 6
    assert "error" in requests.post(f"{IE}/mcp", json=body, headers=KEY["globalcargo"], timeout=30).json()


# ---------------------------------------------------------------------------- alur skenario lewat orkestrator
def test_normal_day_flow_and_control_center_views():
    st = run("S0_normal")
    ship = shipments()
    assert {k for k, s in ship.items() if s["status_dokumen"] == "COMPLETE"} == {"SHP-001", "SHP-002", "SHP-004", "SHP-005", "SHP-006"}
    assert all(ship[k]["status_pabean"] == "RILIS" for k in ship if k != "SHP-003")
    # Contract Net ImportExport <-> GlobalCargo: kontrak muncul di kedua pihak
    assert {k["id_pengiriman"] for k in ie_rows("/api/xml/kontrak")} == set(ship)
    gc = sm.globalcargo_unwrap(requests.get(f"{api_url('globalcargo')}/gc/v2/Contracts", headers=KEY["globalcargo"], timeout=30).json())
    gc_contracts = gc["Contracts"] if isinstance(gc, dict) else gc
    assert set(ship) <= {c["ShipmentRef"] for c in gc_contracts}
    # PIB mengikuti keputusan Bea Cukai (bukan berhenti di TERKIRIM)
    assert {p["status"] for p in ie_rows("/api/xml/pemberitahuan-impor")} == {"RILIS"}
    msgs = bus_messages()
    assert msgs and all(m["status"] == "DELIVERED" for m in msgs)
    tasks = [(m["sender"].split(".")[0], m["message_type"], m["task"]) for m in msgs]
    for expected in [("oceanline", "INFORM", "arrival_notice"), ("importexport", "REQUEST", "customs_declaration"),
                     ("importexport", "INFORM", "document_status"), ("importexport", "CFP", "trucking_request"),
                     ("globalcargo", "PROPOSE", "trucking_request"), ("importexport", "ACCEPT", "trucking_request"),
                     ("customs", "INFORM", "customs_release"), ("globalcargo", "INFORM", "delivery_plan")]:
        assert expected in tasks, expected
    # Control Center: KPI & pandangan kanonik hasil schema mapping XML
    kpi = requests.get(f"{CC}/kpi", headers=CC_H, timeout=60).json()
    assert "importexport" not in kpi["errors"] and kpi["local_utilities"]["importexport"] == st["utilities"]["importexport"]
    assert kpi["local_kpi"]["importexport"]["jumlah_pengiriman"] == 6 and kpi["ecosystem"]["docs_complete"] == 5
    eco = requests.get(f"{CC}/ecosystem/state", headers=CC_H, timeout=60).json()
    assert "importexport" not in eco["errors"] and len(eco["shipments"]) == 6
    assert {s["shipment_id"]: s["customs_status"] for s in eco["shipments"]}["SHP-003"] == "NOT_SUBMITTED"
    trace = requests.get(f"{CC}/trace?enterprise=importexport&limit=500", headers=CC_H, timeout=30).json()["trace"]
    assert {"CHECK_DOCUMENTS", "ACCEPT_TRUCKING"} <= {t["action"] for t in trace}
    no_agent_errors()


def test_orchestrator_event_completes_documents_of_shp003():
    run("S2_documents")
    s = shipments()["SHP-003"]
    assert s["status_dokumen"] == "COMPLETE" and s["status_pabean"] == "RILIS" and s["nomor_aju"]
    events = [m for m in bus_messages() if m["task"] == "documents_received"]
    assert len(events) == 1 and events[0]["sender"] == "environment.simulator" and events[0]["status"] == "DELIVERED"
    decl = requests.get(f"{api_url('customs')}/customs/api/shared/declaration-status", headers=KEY["control_center"],
                        timeout=30).json()["declarations"]
    assert s["nomor_aju"] in {d.get("declaration_no") for d in decl}
    eco = requests.get(f"{CC}/ecosystem/state", headers=CC_H, timeout=60).json()
    assert {x["shipment_id"]: x["doc_status"] for x in eco["shipments"]}["SHP-003"] == "COMPLETE"
    assert all(m["status"] == "DELIVERED" for m in bus_messages(None))
    no_agent_errors()


def test_manual_event_injection_and_bad_messages_do_not_break_the_agents():
    requests.post(f"{CC}/sim/reset", headers=CC_H, timeout=120)
    requests.post(f"{CC}/sim/start-day", headers=CC_H, timeout=30)
    wait_idle()
    assert shipments()["SHP-003"]["status_dokumen"] == "INCOMPLETE"
    # pesan cacat / ID tak dikenal dari bus: ditolak rapi oleh agen, bukan FAILED
    for payload in ({"shipment_id": "SHP-999"}, {}):
        requests.post(f"{CC}/env/inject", headers=CC_H, json={"event_type": "documents_received", "target": "importexport.document_agent",
                                                "payload": payload, "at": 6.0}, timeout=30)
    requests.post(f"{CC}/a2a/send", headers=KEY["control_center"], timeout=30, json={
        "sender": "environment.simulator", "receiver": "importexport.procurement_agent", "message_type": "PROPOSE",
        "task": "express_request", "payload": {"request_id": "EXP-PALSU", "proposals": [
            {"shipment_id": "SHP-001", "late_h_before": 9, "late_h_after": 0, "surcharge_total_jt": 1}]}})
    # event yang benar dari Control Center tetap diproses
    requests.post(f"{CC}/env/inject", headers=CC_H, json={"event_type": "documents_received", "target": "importexport.document_agent",
                                            "payload": {"shipment_id": "SHP-003"}, "at": 7.0}, timeout=30)
    wait_idle()
    ship = shipments()
    assert ship["SHP-003"]["status_dokumen"] == "COMPLETE" and ship["SHP-001"]["ekspres"] == "0"
    assert not [k for k in ie_rows("/api/xml/kontrak") if k["jenis"] == "EKSPRES"]
    assert all(m["status"] == "DELIVERED" for m in bus_messages())
    no_agent_errors()
    requests.post(f"{CC}/sim/reset", headers=CC_H, timeout=120)


def test_express_above_agent_limit_needs_trade_officer_decision():
    # batas otonomi diturunkan ke 2 jt lewat override kebijakan Control Center -> proposal S7 (3-6 jt) butuh manusia
    st = run("S7_combined", policy_overrides={"importexport": {"express_human_approval_above_jt": 2}})
    assert st["after"]["express_contracts"] == 0
    waiting = [p for p in ie_rows("/api/xml/ekspres/persetujuan") if p["status"] == "MENUNGGU"]
    assert waiting and all(shipments()[p["id_pengiriman"]]["ekspres"] == "0" for p in waiting)
    p = waiting[0]
    q = {"id_permintaan": p["id_permintaan"], "id_pengiriman": p["id_pengiriman"], "keputusan": "SETUJU", "petugas": "pytest"}
    url = f"{IE}/api/xml/ekspres/keputusan"
    assert requests.post(url, params=q, headers=KEY["importexport"]).status_code == 403                      # tanpa role
    assert requests.post(url, params=q, headers={**KEY["importexport"], "X-User-Role": "Viewer"}).status_code == 403
    assert requests.post(url, params=q, headers={**KEY["control_center"], "X-User-Role": "Trade Officer"}).status_code == 403
    assert requests.post(url, params={**q, "keputusan": "ENTAH"}, headers=TRADE_OFFICER).status_code == 422
    assert requests.post(url, params=q, headers=TRADE_OFFICER).status_code == 200
    assert requests.post(url, params=q, headers=TRADE_OFFICER).status_code == 409                           # sudah diputuskan
    for other in waiting[1:]:
        assert requests.post(url, params={**q, "id_pengiriman": other["id_pengiriman"], "keputusan": "TOLAK"},
                             headers=TRADE_OFFICER).status_code == 200
    wait_idle()
    assert shipments()[p["id_pengiriman"]]["ekspres"] == "1"
    assert [k["id_pengiriman"] for k in ie_rows("/api/xml/kontrak") if k["jenis"] == "EKSPRES"] == [p["id_pengiriman"]]
    accept = [m for m in bus_messages() if m["task"] == "express_request" and m["message_type"] == "ACCEPT"]
    assert len(accept) == 1 and accept[0]["payload"]["accepted"] == [p["id_pengiriman"]] and accept[0]["status"] == "DELIVERED"
    trace = requests.get(f"{CC}/trace?enterprise=importexport&limit=500", headers=CC_H, timeout=30).json()["trace"]
    assert any(t["action"] == "EXPRESS_DISETUJUI" and t["human_required"] for t in trace)
    assert all(m["status"] == "DELIVERED" for m in bus_messages(None))
    no_agent_errors()


def test_trucking_above_price_limit_is_declined_and_can_be_retendered():
    # batas harga 3,2 jt/trip: Cikarang (3,0) dikontrak, Karawang (3,6) ditolak dan menunggu tindak lanjut manusia
    run("S0_normal", policy_overrides={"importexport": {"max_standard_trip_price_jt": 3.2}})
    status = {k: s["status_angkutan"] for k, s in shipments().items()}
    assert [k for k, v in status.items() if v == "PENAWARAN_DITOLAK"] == ["SHP-002", "SHP-003", "SHP-005"]
    assert {k["id_pengiriman"] for k in ie_rows("/api/xml/kontrak")} == {"SHP-001", "SHP-004", "SHP-006"}
    url = f"{IE}/api/xml/kontrak/tender-ulang"
    assert requests.post(url, params={"id_pengiriman": "SHP-002"}, headers=KEY["importexport"]).status_code == 403
    assert requests.post(url, params={"id_pengiriman": "SHP-001"}, headers=TRADE_OFFICER).status_code == 409
    assert requests.post(url, params={"id_pengiriman": "SHP-404"}, headers=TRADE_OFFICER).status_code == 404
    assert requests.post(url, params={"id_pengiriman": "SHP-002", "petugas": "pytest"}, headers=TRADE_OFFICER).status_code == 200
    wait_idle()
    cfps = [m for m in bus_messages() if m["task"] == "trucking_request" and m["message_type"] == "CFP"]
    assert len(cfps) == 2 and [s["shipment_id"] for s in cfps[-1]["payload"]["shipments"]] == ["SHP-002"]
    # batas harga belum diubah, jadi penawaran 3,6 jt tetap ditolak dengan REJECT (bukan ACCEPT kosong)
    assert shipments()["SHP-002"]["status_angkutan"] == "PENAWARAN_DITOLAK"
    assert [m["message_type"] for m in bus_messages() if m["task"] == "trucking_request"
            and m["sender"].startswith("importexport")][-1] == "REJECT"
    assert all(m["status"] == "DELIVERED" for m in bus_messages(None))
    no_agent_errors()


# ------------------------------------------------------------------------------------- analisis dokumen (API)
def test_document_analysis_handles_broken_input():
    url, h = f"{IE}/api/xml/dokumen/analisis", {**KEY["importexport"], "Content-Type": "text/plain"}

    def analyse(data: bytes) -> dict:
        r = requests.post(url, data=data, headers=h, timeout=60)
        assert r.status_code == 200, r.text
        return {c.tag: c.text for c in ET.fromstring(r.text)[0]}

    good = analyse(b"COMMERCIAL INVOICE\nInvoice No: INV-0451-001\nHS Code: 8542.31\nTotal Amount: USD 480,000.00")
    assert good["jenis_prediksi"] == "INVOICE" and good["dikenali"] == "1" and "8542.31" in good["hasil_ekstraksi"]
    assert analyse(b"asdkjh qwe 123 !!! ###")["jenis_prediksi"] == "TIDAK_DIKENALI"
    assert analyse(b"Quantity: , pcs\nGross Weight: , kg")["hasil_ekstraksi"] == "{}"
    analyse(b"\xff\xfe\x00 bukan utf-8 \x80\x81")                    # byte rusak & karakter kontrol: tetap XML valid
    analyse("Invoice \x01\x0c <tag> & ]]> \x1f".encode())
    assert requests.post(url, data=b"", headers=h).status_code == 422
    assert requests.post(url, data=b"   \n ", headers=h).status_code == 422
    assert requests.post(url, data=b"x" * 300_000, headers=h).status_code == 413
    assert requests.post(url, data=b"teks", headers={**KEY["globalcargo"], "Content-Type": "text/plain"}).status_code == 403
