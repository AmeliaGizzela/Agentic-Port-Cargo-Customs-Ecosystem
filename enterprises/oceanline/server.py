"""OceanLine Shipping - server API (port 8001).

Model data: document store JSON (koleksi vessels, etaPredictions, manifests, negotiations, berthWindows).
Format API native: camelCase, waktu UTC 'Z', satuan knot & nautical mile.
"""
from __future__ import annotations

import json

from fastapi import Depends, Header, HTTPException
from pydantic import BaseModel, Field

from common import timeutil as tu
from common.agent_base import EnterpriseContext
from common.config import DATA_DIR, KEY_TO_ID, enterprise_db_path, model_dir
from common.db import Database
from common.enterprise_base import create_enterprise_app, make_guard, register_tool
from enterprises.oceanline.ais_feed import AisFeed
from enterprises.oceanline.agents import (DocStore, EtaAgent, ManifestAgent, NegotiationAgent, current_eta_h,
                                          ol_utility, own_vessels, position_now)
from enterprises.oceanline.eta_model import EtaModel

EID = "oceanline"
db = Database(enterprise_db_path(EID))
ctx = EnterpriseContext(EID, db, audit_table="auditEvents")
store = DocStore(db)
eta_model = EtaModel(model_dir(EID), DATA_DIR / "oceanline" / "voyage_history.csv").load_or_train()
ais_feed = AisFeed().start()   # umpan AIS nyata (opsional; aktif bila AISSTREAM_API_KEY diset)


def reset() -> None:
    db.drop_all()
    global store
    store.__init__(db)
    for v in json.loads((DATA_DIR / "oceanline" / "fleet.json").read_text(encoding="utf-8")):
        store.put("vessels", v["vesselId"], v)
    for i, m in enumerate(json.loads((DATA_DIR / "oceanline" / "manifests.json").read_text(encoding="utf-8"))):
        store.put("manifests", f"{m['vesselId']}-{m['blNo']}", m)


if not store.find("vessels"):
    reset()

agents = [EtaAgent(ctx, store, eta_model), NegotiationAgent(ctx, store), ManifestAgent(ctx, store)]
app = create_enterprise_app(ctx, agents, reset,
                            description="OceanLine Shipping - Vessel tracking, ETA prediction (ML), cargo manifest. "
                                        "Format native: camelCase + UTC.")


def _vessel_view(v: dict) -> dict:
    eta = current_eta_h(store, v)
    lat, lon = position_now(v, eta, ctx.now())
    out = dict(v)
    out["currentEtaUtc"] = tu.to_utc_z(eta)
    out["delayHours"] = round(eta - tu.from_utc_z(v["voyage"]["scheduledEtaUtc"]), 2)
    out["livePosition"] = {"lat": lat, "lon": lon, "simTimeUtc": tu.to_utc_z(ctx.now())}
    bw = store.get("berthWindows", v["vesselId"])
    out["berthWindow"] = bw
    return out


@app.get("/api/v1/vessels", tags=["native"])
def list_vessels(consumer: str = Depends(make_guard(ctx, "vessels"))):
    return {"vessels": [_vessel_view(v) for v in store.find("vessels")], "simTimeUtc": tu.to_utc_z(ctx.now())}


@app.get("/api/v1/vessels/{vessel_id}", tags=["native"])
def get_vessel(vessel_id: str, consumer: str = Depends(make_guard(ctx, "vessels"))):
    v = store.get("vessels", vessel_id)
    if not v:
        raise HTTPException(404, "vessel not found")
    return _vessel_view(v)


@app.get("/api/v1/ais/live", tags=["native"])
def ais_live(consumer: str = Depends(make_guard(ctx, "ais"))):
    """Posisi kapal nyata di sekitar pelabuhan dari AISStream.io (layer lingkungan; bukan armada simulasi)."""
    out = ais_feed.snapshot()
    out["simTimeUtc"] = tu.to_utc_z(ctx.now())
    return out


@app.get("/api/v1/etaPredictions", tags=["native"])
def eta_predictions(consumer: str = Depends(make_guard(ctx, "eta_predictions"))):
    return {"predictions": store.find("etaPredictions")}


class EtaWhatIf(BaseModel):
    """Input what-if prediksi ETA. Batas nilai mengikuti rentang data latih; di luar itu -> 422."""
    distanceNm: float = Field(126, ge=0, le=2000)
    plannedSpeedKn: float = Field(18, gt=0, le=30)
    windKn: float = Field(35, ge=0, le=100)
    waveM: float = Field(3.8, ge=0, le=12)
    currentKn: float = Field(-0.8, ge=-5, le=5)
    congestionIdx: float = Field(0.3, ge=0, le=1)
    vesselTeu: int = Field(6500, ge=500, le=25000)


@app.post("/api/v1/eta/predict", tags=["native"])
def predict(body: EtaWhatIf, consumer: str = Depends(make_guard(ctx, "model"))):
    return {"input": body.model_dump(), "prediction": eta_model.predict(body.model_dump())}


@app.get("/api/v1/model", tags=["native"])
def model_info(consumer: str = Depends(make_guard(ctx, "model"))):
    return eta_model.metrics


@app.get("/api/v1/manifests", tags=["native"])
def manifests(vesselId: str | None = None, consumer: str = Depends(make_guard(ctx, "manifests"))):
    items = store.find("manifests")
    return {"manifests": [m for m in items if vesselId in (None, m["vesselId"])]}


@app.get("/api/v1/negotiations", tags=["native"])
def negotiations(consumer: str = Depends(make_guard(ctx, "negotiations"))):
    return {"negotiations": store.find("negotiations")}


def _owner_only(x_api_key: str | None) -> None:
    if KEY_TO_ID.get(x_api_key or "") != EID:
        raise HTTPException(403, "Hanya karyawan OceanLine (kunci OceanLine) yang boleh mengambil keputusan negosiasi")


def _neg_agent() -> NegotiationAgent:
    return next(a for a in agents if isinstance(a, NegotiationAgent))


class NegotiationMode(BaseModel):
    manual: bool = Field(..., description="true = karyawan OceanLine memutuskan tiap tawaran; false = agen AI otomatis")


@app.get("/api/v1/negotiationMode", tags=["native"])
def get_negotiation_mode(consumer: str = Depends(make_guard(ctx, "negotiations"))):
    return {"manual": _neg_agent().manual,
            "timeoutS": float(ctx.governance["decision_policy"].get("human_decision_timeout_s", 120))}


@app.post("/api/v1/negotiationMode", tags=["native"])
def set_negotiation_mode(body: NegotiationMode, x_api_key: str | None = Header(default=None)):
    _owner_only(x_api_key)
    agent = _neg_agent()
    resolved = []
    with ctx.lock:
        agent.manual = body.manual
        if not body.manual:  # kembali otomatis: tawaran yang masih menunggu langsung diputuskan agen AI
            for neg_id in agent.waiting_human():
                if agent.ai_take_over(neg_id, "Mode otomatis dinyalakan kembali oleh karyawan"):
                    resolved.append(neg_id)
    ctx.audit("gateway", "NEGOTIATION_MODE", {"manual": body.manual, "resolved_by_ai": resolved},
              human_required=body.manual)
    return {"manual": body.manual, "resolvedByAi": resolved}


class NegotiationDecision(BaseModel):
    action: str = Field(..., description="ACCEPT (terima tawaran terminal) atau COUNTER_PROPOSE (tawar balik)")
    optionId: str | None = Field(None, description="Opsi yang diminta saat COUNTER_PROPOSE")
    note: str = Field("", max_length=300, description="Catatan/alasan karyawan (dikirim ke terminal)")


@app.post("/api/v1/negotiations/{neg_id}/decision", tags=["native"])
def decide_negotiation(neg_id: str, body: NegotiationDecision, x_api_key: str | None = Header(default=None)):
    """Keputusan karyawan OceanLine atas tawaran jadwal sandar yang menunggu (human-in-the-loop)."""
    _owner_only(x_api_key)
    with ctx.lock:
        try:
            return _neg_agent().human_decide(neg_id, body.action, body.optionId, body.note.strip())
        except ValueError as exc:
            raise HTTPException(409, str(exc))


@app.get("/api/v1/berthWindows", tags=["native"])
def berth_windows(consumer: str = Depends(make_guard(ctx, "berth_windows"))):
    return {"berthWindows": store.find("berthWindows")}


@app.get("/api/v1/shared/fleetEta", tags=["shared"])
def shared_fleet_eta(consumer: str = Depends(make_guard(ctx, "fleet_eta"))):
    out = []
    for v in own_vessels(store):
        pred = store.get("etaPredictions", v["vesselId"]) or {}
        out.append({"vesselId": v["vesselId"], "name": v["name"],
                    "scheduledEtaUtc": v["voyage"]["scheduledEtaUtc"],
                    "predictedEtaUtc": tu.to_utc_z(current_eta_h(store, v)),
                    "delayHours": pred.get("appliedDelayHours", 0.0), "p10": pred.get("p10"), "p90": pred.get("p90")})
    return {"fleetEta": out, "simTimeUtc": tu.to_utc_z(ctx.now())}


@app.get("/api/v1/shared/kpi", tags=["shared"])
def shared_kpi(consumer: str = Depends(make_guard(ctx, "kpi"))):
    windows = store.find("berthWindows")
    opts = [{"vessel_id": w["vesselId"], "start_h": tu.from_utc_z(w["startUtc"]), "end_h": tu.from_utc_z(w["endUtc"])}
            for w in windows]
    u = ol_utility(store, opts, 0.0, ctx.governance["decision_policy"])
    preds = store.find("etaPredictions")
    negs = store.find("negotiations")
    return {"enterprise": EID, "localKpi": {
        "vesselsTracked": len(own_vessels(store)),
        "vesselsDelayed": sum(1 for p in preds if p["appliedDelayHours"] > 0),
        "totalWaitingHours": round(sum(r["wait_h"] for r in u["breakdown"]), 2),
        "lateDepartureHours": round(sum(r["late_departure_h"] for r in u["breakdown"]), 2),
        "waitingCostJt": u["cost_jt"], "negotiations": len(negs),
        "negotiationsAgreed": sum(1 for n in negs if n["status"] in ("AGREED", "ACCEPTED_BY_OL"))},
        "utility": {"revenueJt": 0.0, "costJt": u["cost_jt"], "riskPenaltyJt": 0.0, "U": u["utility"]}}


register_tool(ctx, "get_vessel_eta", "ETA terkini satu kapal (UTC)", {"type": "object", "properties": {
    "vessel_id": {"type": "string"}}, "required": ["vessel_id"]},
    lambda vessel_id: {"vesselId": vessel_id, "etaUtc": tu.to_utc_z(current_eta_h(store, store.get("vessels", vessel_id)))})
register_tool(ctx, "get_manifest", "Manifest kargo (BC 1.1) satu kapal", {"type": "object", "properties": {
    "vessel_id": {"type": "string"}}, "required": ["vessel_id"]},
    lambda vessel_id: {"manifest": [m for m in store.find("manifests") if m["vesselId"] == vessel_id]})
register_tool(ctx, "predict_eta", "Prediksi delay ETA (what-if)", {"type": "object", "properties": {
    f: {"type": "number"} for f in EtaWhatIf.model_fields}}, lambda **kw: eta_model.predict(kw))
