"""Test sinkronisasi API gelombang 1 (Des 2026) - perbaikan yang tidak mengubah KPI.

Offline:
- SmartPort: balasan REJECT dari OceanLine langsung ke mediasi; tipe / opsi yang tidak dikenal diabaikan (tidak crash).
- GlobalCargo: REJECT penawaran trucking standar menutup quote (tidak menggantung PROPOSED).
Live (butuh ekosistem berjalan):
- /scenario/status wajib kunci admin; /governance publik tanpa decision_policy.
- Setelah S1: rencana sandar ke OceanLine tanpa biaya crane, ketersediaan ke GlobalCargo tanpa jalur pabean,
  customs_release dikirim oleh customs.officer_desk dengan status asli.
"""
import tempfile
import time
from pathlib import Path

import pytest
import requests

from common.config import API_KEYS, ENTERPRISES, api_url

CC = api_url("control_center")
CC_H = {"X-API-Key": API_KEYS["control_center"]}


class _FakeBus:
    def __init__(self):
        self.sent = []

    def send(self, msg):
        self.sent.append(msg)
        return {"accepted": True}

    def report_decision(self, rec):
        pass


def _ctx(eid):
    from common.agent_base import EnterpriseContext
    from common.db import Database
    db = Database(Path(tempfile.mkdtemp()) / f"{eid}.db")
    ctx = EnterpriseContext(eid, db)
    ctx.bus = _FakeBus()
    return ctx, db


def _smartport_with_open_negotiation():
    from enterprises.smartport.agents import BerthPlanningAgent
    from enterprises.smartport.repo import SmartPortRepo
    ctx, db = _ctx("smartport")
    repo = SmartPortRepo(db)
    agent = BerthPlanningAgent(ctx, repo)
    neg = {"neg_id": "NEG-T", "conversation_id": "c1", "counterpart": "oceanline.negotiation_agent",
           "trigger": "eta_update", "status": "OPEN", "round": 1, "max_rounds": 3,
           "options": [{"option_id": "A", "sp_utility": 100.0, "objective": 1.0, "ol_view": [], "plan": []},
                       {"option_id": "B", "sp_utility": 80.0, "objective": 1.2, "ol_view": [], "plan": []}],
           "offers": ["A"], "log": [{"round": 1, "by": "smartport", "action": "PROPOSE", "option": "A"}]}
    repo.save_negotiation(neg)
    return ctx, repo, agent


def _msg(mt, payload):
    return {"sender": "oceanline.negotiation_agent", "receiver": "smartport.berth_planning_agent", "message_type": mt,
            "task": "berth_negotiation", "message_id": "m2", "conversation_id": "c1", "payload": payload}


def test_smartport_reject_goes_to_mediation():
    ctx, repo, agent = _smartport_with_open_negotiation()
    out = agent.handle(_msg("REJECT", {"neg_id": "NEG-T", "reason": "semua opsi terlalu mahal"}))
    assert out == {"mediation": True}
    assert repo.get_negotiation("NEG-T")["status"] == "MEDIATION"
    req = ctx.bus.sent[-1]
    assert req["message_type"] == "MEDIATION_REQUEST" and req["receiver"] == "control_center.coordinator_agent"


@pytest.mark.parametrize("mt,payload", [("COUNTER_PROPOSE", {"option_id": "Z"}), ("INFORM", {"option_id": "A"}),
                                        ("COUNTER_PROPOSE", {})])
def test_smartport_unknown_reply_is_ignored_not_crash(mt, payload):
    ctx, repo, agent = _smartport_with_open_negotiation()
    out = agent.handle(_msg(mt, {"neg_id": "NEG-T", **payload}))
    assert "ignored" in out
    assert repo.get_negotiation("NEG-T")["status"] == "OPEN" and not ctx.bus.sent


def test_globalcargo_reject_closes_standard_quote():
    from enterprises.globalcargo.agents import CommercialAgent, GlobalCargoRepo
    ctx, db = _ctx("globalcargo")
    repo = GlobalCargoRepo(db)
    agent = CommercialAgent(ctx, repo)
    agent._save_quote("REQ-T", "PT ImportExport Corp", "STANDARD", {"offers": [], "request": {"shipments": []}},
                      "PROPOSED")
    out = agent.handle({"sender": "importexport.procurement_agent", "receiver": "globalcargo.commercial_agent",
                        "message_type": "REJECT", "task": "trucking_request", "message_id": "m3",
                        "conversation_id": None, "payload": {"request_id": "REQ-T", "reason": "harga di atas batas"}})
    assert out == {"rejected": "REQ-T"}
    assert db.scalar("SELECT Status FROM Quote WHERE RequestId='REQ-T'") == "REJECTED"


# ----------------------------------------------------------------------------------------------- live
def _up() -> bool:
    try:
        return requests.get(f"{CC}/health", timeout=2).status_code == 200
    except Exception:
        return False


live = pytest.mark.skipif(not _up(), reason="server belum berjalan (python run_all.py --no-dash)")


@live
def test_scenario_status_and_governance_policy_not_public():
    assert requests.get(f"{CC}/scenario/status", timeout=10).status_code == 401
    assert requests.get(f"{CC}/scenario/status", headers=CC_H, timeout=10).status_code == 200
    for eid in ENTERPRISES:
        pub = requests.get(f"{api_url(eid)}/governance", timeout=10).json()
        assert "decision_policy" not in pub and "access" in pub, eid
        other = "globalcargo" if eid != "globalcargo" else "smartport"
        assert "decision_policy" not in requests.get(f"{api_url(eid)}/governance",
                                                     headers={"X-API-Key": API_KEYS[other]}, timeout=10).json()
        for key in (API_KEYS[eid], API_KEYS["control_center"]):
            assert "decision_policy" in requests.get(f"{api_url(eid)}/governance",
                                                     headers={"X-API-Key": key}, timeout=10).json(), eid


@live
def test_s1_messages_do_not_leak_internal_fields():
    r = requests.post(f"{CC}/scenario/run", json={"scenario_id": "S1_vessel_delay", "strategy": "collaborative",
                                                  "auto_officer": True, "bus_delay_s": 0}, headers=CC_H, timeout=30)
    assert r.status_code == 200, r.text
    run_id = r.json()["run_id"]
    for _ in range(300):
        st = requests.get(f"{CC}/scenario/status", headers=CC_H, timeout=30).json()["run"]
        if st["status"] in ("DONE", "FAILED"):
            break
        time.sleep(1)
    assert st["status"] == "DONE", st.get("error")
    assert st["after"]["J_global_objective"] == pytest.approx(0.6314, abs=1e-4)   # KPI tidak berubah
    msgs = requests.get(f"{CC}/a2a/messages", params={"run_id": run_id, "limit": 2000}, headers=CC_H,
                        timeout=30).json()["messages"]
    plans = [m for m in msgs if m["task"] == "berth_plan"]
    assert plans and all(set(a) <= {"vessel_id", "berth_id", "start_h", "end_h", "wait_h", "status"}
                         for m in plans for a in m["payload"]["assignments"])
    avail = [m for m in msgs if m["task"] == "container_availability"]
    assert avail and all("lane" not in b for m in avail for b in m["payload"]["batches"])
    rel = [m for m in msgs if m["task"] == "customs_release"]
    assert rel and all(m["sender"] == "customs.officer_desk" for m in rel)
    assert all(m["payload"]["status"] in ("RELEASED", "HOLD", "REJECTED") for m in rel)


@live
def test_partner_rest_and_mcp_availability_without_lane():
    gc = {"X-API-Key": API_KEYS["globalcargo"]}
    rows = requests.get(f"{api_url('smartport')}/api/yard/availability", headers=gc, timeout=10).json()["availability"]
    assert rows and all("lane" not in r for r in rows)
    body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
            "params": {"name": "get_container_availability", "arguments": {}}}
    out = requests.post(f"{api_url('smartport')}/mcp", json=body, headers=gc, timeout=10).json()
    assert all("lane" not in r for r in out["result"]["structuredContent"]["availability"])
    own = requests.get(f"{api_url('smartport')}/api/yard/availability",
                       headers={"X-API-Key": API_KEYS["smartport"]}, timeout=10).json()["availability"]
    assert all("lane" in r for r in own)   # terminal sendiri tetap melihat jalur
