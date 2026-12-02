"""Test perbaikan integrasi (riset aliran data, Des 2026).

1. ETA baru OceanLine ikut dikirim ke Bea Cukai (manifest tidak basi).
2. Pengiriman yang PIB-nya belum diajukan tidak dihitung "tepat waktu" oleh ImportExport.
3. Endpoint Control Center yang memuat data internal perusahaan wajib kunci admin;
   status agen / konfigurasi perusahaan hanya untuk pemilik atau Control Center.
4. Mode "Saya yang memutuskan" OceanLine punya batas waktu: AI mengambil alih bila karyawan tidak memutuskan.
(5. Handler permintaan dokumen ImportExport diuji di tests/test_customs.py.)

Test 1-3 butuh ekosistem yang sedang berjalan (di-skip bila tidak); test 4 berjalan offline.
"""
import json
import tempfile
import time
from pathlib import Path

import pytest
import requests

from common.config import API_KEYS, DATA_DIR, ENTERPRISES, api_url

CC = api_url("control_center")
CC_H = {"X-API-Key": API_KEYS["control_center"]}


def _up() -> bool:
    try:
        return requests.get(f"{CC}/health", timeout=2).status_code == 200
    except Exception:
        return False


live = pytest.mark.skipif(not _up(), reason="server belum berjalan (python run_all.py --no-dash)")


def _run_s1():
    r = requests.post(f"{CC}/scenario/run", json={"scenario_id": "S1_vessel_delay", "strategy": "collaborative",
                                                  "auto_officer": True, "bus_delay_s": 0}, headers=CC_H, timeout=30)
    assert r.status_code == 200, r.text
    for _ in range(300):
        st = requests.get(f"{CC}/scenario/status", headers=CC_H, timeout=30).json()["run"]
        if st["status"] in ("DONE", "FAILED"):
            assert st["status"] == "DONE", st.get("error")
            return st
        time.sleep(1)
    raise TimeoutError


@live
def test_s1_eta_to_customs_and_no_on_time_without_declaration():
    st = _run_s1()
    # angka evaluasi tidak berubah oleh perbaikan ini
    assert st["after"]["J_global_objective"] == pytest.approx(0.6314, abs=1e-4)
    # (1) manifest di Bea Cukai memakai ETA terbaru V001 (12:00 WIB), bukan jadwal awal 08:00
    mf = requests.get(f"{api_url('customs')}/customs/api/manifests",
                      headers={"X-API-Key": API_KEYS["customs"]}, timeout=10).json()["manifests"]
    v001 = {m["vessel_eta"] for m in mf if m["vessel_id"] == "V001"}
    assert v001 == {"2026-11-20T12:00:00+07:00"}, v001
    # (2) SHP-003 (dokumen belum lengkap, PIB belum diajukan) tidak boleh berstatus tepat waktu
    xml = requests.get(f"{api_url('importexport')}/api/xml/pengiriman",
                       headers={"X-API-Key": API_KEYS["importexport"]}, timeout=10).text
    block = xml.split("SHP-003", 1)[1].split("</Pengiriman>", 1)[0]
    assert "BELUM_DIAJUKAN" in block and "MENUNGGU_DOKUMEN" in block and "ON_TIME" not in block


@live
def test_control_center_internal_endpoints_need_admin_key():
    gc = {"X-API-Key": API_KEYS["globalcargo"]}
    for path in ("/kpi", "/kpi/history", "/ecosystem/state", "/scenario/runs", "/env/events", "/registry",
                 "/bus/status", "/evaluation", "/scenario/status"):
        assert requests.get(f"{CC}{path}", timeout=60).status_code == 401, path
        assert requests.get(f"{CC}{path}", headers=gc, timeout=60).status_code == 403, path
        assert requests.get(f"{CC}{path}", headers=CC_H, timeout=60).status_code == 200, path
    # info umum tetap terbuka (dipakai skrip evaluasi & health check)
    for path in ("/health", "/scenarios", "/schema-mapping"):
        assert requests.get(f"{CC}{path}", timeout=30).status_code == 200, path


@live
def test_enterprise_agent_status_owner_or_cc_only():
    for eid in ENTERPRISES:
        for path in ("/agents/status", "/admin/config"):
            assert requests.get(f"{api_url(eid)}{path}", timeout=10).status_code == 403, (eid, path)
            assert requests.get(f"{api_url(eid)}{path}", headers=CC_H, timeout=10).status_code == 200, (eid, path)
            own = {"X-API-Key": API_KEYS[eid]}
            assert requests.get(f"{api_url(eid)}{path}", headers=own, timeout=10).status_code == 200, (eid, path)
    other = {"X-API-Key": API_KEYS["globalcargo"]}
    assert requests.get(f"{api_url('oceanline')}/agents/status", headers=other, timeout=10).status_code == 403


# ------------------------------------------------------------------ (4) offline: batas waktu keputusan karyawan
class _FakeBus:
    def __init__(self):
        self.sent = []

    def send(self, msg):
        self.sent.append(msg)
        return {"ok": True}

    def report_decision(self, rec):
        pass


def _agent(timeout_s: float):
    from common.agent_base import EnterpriseContext
    from common.db import Database
    from enterprises.oceanline.agents import DocStore, NegotiationAgent

    db = Database(Path(tempfile.mkdtemp()) / "ol.db")
    ctx = EnterpriseContext("oceanline", db, audit_table="auditEvents")
    ctx.bus = _FakeBus()
    ctx.governance["decision_policy"]["human_decision_timeout_s"] = timeout_s
    store = DocStore(db)
    for v in json.loads((DATA_DIR / "oceanline" / "fleet.json").read_text(encoding="utf-8")):
        store.put("vessels", v["vesselId"], v)
    agent = NegotiationAgent(ctx, store)
    agent.manual = True
    return ctx, store, agent


def _propose(store):
    from common import timeutil as tu
    eta = tu.from_utc_z(store.get("vessels", "V001")["voyage"]["scheduledEtaUtc"])
    opts = [{"option_id": "A", "vessels": [{"vessel_id": "V001", "berth_id": "B1", "start_h": eta + 6, "end_h": eta + 11}]},
            {"option_id": "C", "vessels": [{"vessel_id": "V001", "berth_id": "B1", "start_h": eta + .5, "end_h": eta + 4}]}]
    return {"sender": "smartport.berth_planning_agent", "receiver": "oceanline.negotiation_agent",
            "message_type": "PROPOSE", "task": "berth_negotiation", "message_id": "m1", "conversation_id": "c1",
            "payload": {"neg_id": "NEG-T", "round": 1, "max_rounds": 3, "offer": "A", "trigger": "eta_update",
                        "rejected_by_terminal": [], "options": opts}}


def test_manual_mode_times_out_to_ai_recommendation():
    ctx, store, agent = _agent(timeout_s=0.3)
    agent.handle(_propose(store))
    assert agent.waiting_human() == ["NEG-T"] and agent.status()["state"] == "waiting_human"
    assert not ctx.bus.sent, "mode manual tidak boleh langsung membalas"
    rec = store.get("negotiations", "NEG-T")["pending"]["recommendation"]
    for _ in range(50):
        if ctx.bus.sent:
            break
        time.sleep(0.1)
    reply = ctx.bus.sent[-1]
    assert reply["message_type"] == rec["action"] and reply["payload"]["option_id"] == rec["option"]
    assert reply["payload"]["decided_by"] == "AI_TIMEOUT"
    neg = store.get("negotiations", "NEG-T")
    assert "pending" not in neg and neg["rounds"][-1]["decidedBy"] == "AI_TIMEOUT"
    assert agent.waiting_human() == [] and agent.status()["state"] != "waiting_human"
    assert ctx.verify_audit_chain()["valid"]


def test_human_decision_before_timeout_wins():
    ctx, store, agent = _agent(timeout_s=0.5)
    agent.handle(_propose(store))
    with ctx.lock:
        agent.human_decide("NEG-T", "COUNTER_PROPOSE", "C", "kontainer prioritas")
    time.sleep(0.8)   # timer habis setelah keputusan manusia -> tidak boleh mengirim balasan kedua
    assert len(ctx.bus.sent) == 1 and ctx.bus.sent[0]["payload"]["decided_by"] == "HUMAN"
