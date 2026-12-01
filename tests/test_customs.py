"""Test khusus Customs Authority (human-in-the-loop).

Bagian unit berjalan tanpa server. Bagian integrasi butuh ekosistem yang SEDANG BERJALAN
(python run_all.py --no-dash) dan otomatis di-skip bila Control Center tidak aktif.
"""
import time

import pytest
import requests

from common.config import API_KEYS, api_url
from enterprises.customs.agents import OFFICER_ROLE, OfficerDesk

CC = api_url("control_center")
CC_H = {"X-API-Key": API_KEYS["control_center"]}
CU = api_url("customs")
CU_H = {"X-API-Key": API_KEYS["customs"]}
DECIDE = f"{CU}/customs/api/officer/decisions"


def _up() -> bool:
    try:
        return requests.get(f"{CC}/health", timeout=2).status_code == 200
    except Exception:
        return False


live = pytest.mark.skipif(not _up(), reason="server belum berjalan (python run_all.py --no-dash)")


# ------------------------------------------------------------------ unit (tanpa server)
def test_followed_ai_rule():
    assert OfficerDesk.followed_ai("APPROVE", "GREEN", "GREEN")
    assert not OfficerDesk.followed_ai("APPROVE", "GREEN", "RED")      # petugas menurunkan jalur -> override
    assert OfficerDesk.followed_ai("HOLD", "RED", "RED")               # AI menilai MERAH, petugas menahan
    assert not OfficerDesk.followed_ai("REJECT", "GREEN", "GREEN")     # AI HIJAU tapi ditolak -> override


def test_validate_requires_notes_and_red_confirmation():
    desk = OfficerDesk.__new__(OfficerDesk)
    green, red = {"recommended_lane": "GREEN"}, {"recommended_lane": "RED"}
    desk.validate(green, "APPROVE", "GREEN", "", False)                # HIJAU tanpa catatan boleh
    for dec in ("HOLD", "REJECT"):
        with pytest.raises(ValueError):
            desk.validate(green, dec, "GREEN", "  ", False)
    with pytest.raises(ValueError):
        desk.validate(red, "APPROVE", "RED", "sudah diperiksa", False)  # tanpa konfirmasi
    with pytest.raises(ValueError):
        desk.validate(red, "APPROVE", "RED", "", True)                  # tanpa catatan
    with pytest.raises(ValueError):
        desk.validate(green, "APPROVE", "RED", "", True)                # jalur final dinaikkan ke MERAH
    desk.validate(red, "APPROVE", "RED", "pemeriksaan fisik selesai", True)
    with pytest.raises(ValueError):
        desk.validate(green, "RELEASE", "GREEN", "x", False)            # keputusan tidak dikenal


# ------------------------------------------------------------------ integrasi
def _run_s0(auto_officer: bool) -> dict:
    r = requests.post(f"{CC}/scenario/run", json={"scenario_id": "S0_normal", "strategy": "collaborative",
                                                  "auto_officer": auto_officer, "bus_delay_s": 0}, headers=CC_H, timeout=30)
    assert r.status_code == 200, r.text
    for _ in range(300):
        st = requests.get(f"{CC}/scenario/status", timeout=30).json()["run"]
        if st["status"] in ("DONE", "FAILED"):
            assert st["status"] == "DONE", st.get("error")
            return st
        time.sleep(1)
    raise TimeoutError


def _queue() -> dict:
    q = requests.get(f"{CU}/customs/api/review-queue", headers=CU_H, timeout=10).json()["queue"]
    return {d["shipment_ref"]: d for d in q}


def _kpi() -> dict:
    return requests.get(f"{CU}/customs/api/shared/kpi", headers=CU_H, timeout=10).json()["local_kpi"]


def _post(body: dict, role: str | None = OFFICER_ROLE):
    h = dict(CU_H)
    if role is not None:
        h["X-User-Role"] = role
    return requests.post(DECIDE, json=body, headers=h, timeout=30)


def _idle():
    requests.post(f"{CC}/sim/wait-idle?timeout=60", headers=CC_H, timeout=90)


@live
def test_customs_hitl_end_to_end():
    _run_s0(auto_officer=False)
    q = _queue()
    assert {"SHP-002", "SHP-006"} <= set(q)
    assert q["SHP-006"]["recommended_lane"] == "RED" and q["SHP-002"]["recommended_lane"] == "GREEN"
    assert _kpi()["released"] == 0

    # penjelasan AI memuat aturan yang terpicu + nilai % referensi + kalimat alasan
    e = q["SHP-006"]["explanation"]
    assert e["rule_ids"] == ["P3", "P4"] and all(r.startswith(("P3 ", "P4 ")) for r in e["rules_fired"])
    assert e["value_pct_of_reference"] < 35 and "P3" in e["summary"] and "MERAH" in e["summary"]
    assert q["SHP-002"]["explanation"]["rule_ids"] == [] and "HIJAU" in q["SHP-002"]["explanation"]["summary"]
    assert q["SHP-006"]["target_h"] == 8.0 and q["SHP-002"]["target_h"] == 0.5

    # role selain Customs Officer -> 403 (termasuk tanpa role)
    for role in ("Risk Analyst", "Supervisor", "Trade Officer", "", None):
        r = _post({"declaration_no": q["SHP-002"]["declaration_no"], "decision": "APPROVE"}, role=role)
        assert r.status_code == 403, (role, r.text)
    r = requests.post(f"{CU}/customs/api/officer/request-documents", json={"declaration_no": q["SHP-002"]["declaration_no"]},
                      headers={**CU_H, "X-User-Role": "Risk Analyst"}, timeout=10)
    assert r.status_code == 403

    # Tahan / Tolak wajib alasan; Setujui MERAH wajib catatan + konfirmasi
    for dec in ("HOLD", "REJECT"):
        assert _post({"declaration_no": q["SHP-006"]["declaration_no"], "decision": dec, "notes": " "}).status_code == 422
    assert _post({"declaration_no": q["SHP-006"]["declaration_no"], "decision": "APPROVE",
                  "notes": "diperiksa"}).status_code == 422
    assert _queue()["SHP-006"]["status"] == "AWAITING_OFFICER"              # penolakan tidak mengubah status

    # alur HITL demo: Tahan SHP-006 (MERAH), Setujui SHP-002 (HIJAU)
    batches0 = requests.get(f"{api_url('globalcargo')}/gc/v2/TripPlan", headers=CC_H, timeout=10).json()["Data"]
    r = _post({"declaration_no": q["SHP-006"]["declaration_no"], "decision": "HOLD", "officer": "pytest",
               "notes": "Nilai 29% dari referensi, tahan untuk pemeriksaan fisik"})
    assert r.status_code == 200 and r.json()["status"] == "HOLD" and r.json()["followed_ai"] is True
    r = _post({"declaration_no": q["SHP-002"]["declaration_no"], "decision": "APPROVE", "officer": "pytest"})
    assert r.status_code == 200 and r.json()["status"] == "RELEASED" and r.json()["followed_ai"] is True
    _idle()

    sp = requests.get(f"{api_url('smartport')}/api/yard/container-batches", headers={"X-API-Key": API_KEYS["smartport"]},
                      timeout=10).json()
    rows = next(v for v in sp.values() if isinstance(v, list))
    status = {b["shipment_id"]: b["customs_status"] for b in rows}
    assert status["SHP-006"] == "HOLD" and status["SHP-002"] == "RELEASED"
    trips = requests.get(f"{api_url('globalcargo')}/gc/v2/TripPlan", headers=CC_H, timeout=10).json()["Data"]
    assert trips["PlanVersion"] > batches0["PlanVersion"]                    # truk dijadwal ulang
    assert "SHP-006" not in {t["ShipmentRef"] for t in trips["Trips"]}

    # keputusan tercatat di audit hash-chain berdampingan dengan rekomendasi AI
    audit = requests.get(f"{CU}/audit?limit=50", headers=CU_H, timeout=10).json()
    assert audit["chain"]["valid"]
    held = next(x for x in audit["entries"] if x["action"] == "OFFICER_HOLD")["detail"]
    assert held["ai_lane"] == "RED" and held["followed_ai"] == "MENGIKUTI AI" and held["notes"]
    log = requests.get(DECIDE, headers=CU_H, timeout=10).json()["decisions"]
    assert all(x["ai_recommendation"] and x["followed_ai"] is not None for x in log)
    ok = requests.get(f"{CU}/customs/api/officer/kpi", headers=CU_H, timeout=10).json()
    assert ok["decisions"] == 2 and ok["followed_ai_share"] == 1.0

    assert _kpi()["released_without_human_approval"] == 0


@live
def test_document_request_only_with_human_officer():
    # SHP-005: konsistensi dokumen 0,85 -> verification_agent meminta invoice/packing list ke ImportExport
    _run_s0(auto_officer=False)
    _idle()
    reqs = requests.get(f"{CU}/customs/api/document-requests", headers=CU_H, timeout=10).json()["requests"]
    assert [r["shipment_ref"] for r in reqs] == ["SHP-005"]
    msgs = requests.get(f"{CC}/a2a/messages?limit=1000", headers=CC_H, timeout=10).json()["messages"]
    doc = [m for m in msgs if m["task"] == "document_request"]
    assert len(doc) == 1 and doc[0]["message_type"] == "REQUEST" and doc[0]["status"] == "DELIVERED"
    assert doc[0]["receiver"] == "importexport.document_agent"
    assert "anomaly" not in str(doc[0]["payload"]) and "rule" not in str(doc[0]["payload"])   # data minimization
    # mode evaluasi (proxy petugas) -> tidak ada pesan tambahan, hasil 27 run tidak berubah
    _run_s0(auto_officer=True)
    _idle()
    assert requests.get(f"{CU}/customs/api/document-requests", headers=CU_H, timeout=10).json()["requests"] == []
    k = _kpi()
    assert k["released"] == k["declarations"] and k["released_without_human_approval"] == 0
