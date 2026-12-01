"""Model ML GlobalCargo: prediksi risiko keterlambatan pengiriman per shipment (Gradient Boosting Classifier).

Mengapa perlu ML di atas VRPTW?
  Optimizer (Dijkstra + VRPTW) menghasilkan rencana DETERMINISTIK: waktu tempuh dianggap pasti dan kontainer
  berstatus ESTIMATED dianggap siap tepat pada perkiraan SmartPort. Di lapangan ada ketidakpastian
  (macet jam sibuk, antrean gate, release Bea Cukai molor) yang membuat rencana "tepat waktu" tetap bisa telat.
  Model ini belajar dari ribuan rencana VRPTW yang "dijalankan" di dunia stokastik, lalu memberi peluang
  keterlambatan P(telat) untuk setiap shipment pada rencana yang sedang aktif.

Data latih (sintetis, seed 42) dibuat oleh `generate_history()`:
  1. bangkitkan instance acak (jumlah shipment, kontainer, tujuan, ready time, deadline, armada, kongesti, banjir)
  2. rencanakan dengan Planner VRPTW yang sama dengan agen (vrp.Planner, mode collaborative)
  3. realisasikan rencana 5 kali dengan noise: waktu tempuh lognormal (lebih besar saat kongesti & jam sibuk),
     antrean gate eksponensial, dan pergeseran ready time untuk kontainer ESTIMATED
  4. label = 1 bila kontainer terakhir shipment tiba melewati deadline pada realisasi tersebut

Fitur (semuanya tersedia saat rencana dibuat, tanpa melihat masa depan): lihat FEATURES di bawah.
Model dibandingkan dengan baseline aturan "telat jika slack < 0" dan Logistic Regression.

Pemakaian:
  python -m enterprises.globalcargo.delay_model --generate   # tulis ulang data/globalcargo/delivery_history.csv
  python -m enterprises.globalcargo.delay_model --train      # latih ulang & cetak metrik
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import random
import sys
from collections import defaultdict
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, brier_score_loss, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from enterprises.globalcargo import vrp  # noqa: E402

FEATURES = ["slack_h", "containers", "route_min", "congestion_ratio", "max_trip_index", "trucks_assigned",
            "estimated_share", "peak_share", "night_share"]
FEATURE_LABELS = {
    "slack_h": "Sisa waktu ke deadline (jam)",
    "containers": "Jumlah kontainer",
    "route_min": "Waktu tempuh rute Dijkstra (menit)",
    "congestion_ratio": "Rasio kongesti (rute sekarang / rute normal)",
    "max_trip_index": "Urutan trip terdalam di satu truk",
    "trucks_assigned": "Jumlah truk yang melayani",
    "estimated_share": "Porsi kontainer belum release (ESTIMATED)",
    "peak_share": "Porsi trip di jam sibuk",
    "night_share": "Porsi trip malam (22-06)",
}
TARGET = "late"
RISK_HIGH = 0.6     # di atas ini agen mengirim peringatan dini (early warning)
RISK_MEDIUM = 0.3

WAREHOUSES = ["WH_SUNTER", "WH_BEKASI", "WH_CIKARANG", "WH_KARAWANG"]


def _is_peak(h: float) -> bool:
    x = h % 24
    return 7.0 <= x < 10.0 or 16.0 <= x < 19.0


def _is_night(h: float) -> bool:
    x = h % 24
    return x >= 22.0 or x < 6.0


def risk_level(p: float | None) -> str:
    if p is None:
        return "-"
    return "TINGGI" if p >= RISK_HIGH else ("SEDANG" if p >= RISK_MEDIUM else "RENDAH")


# --------------------------------------------------------------------------- fitur
def features_from_plan(trips: list[dict], jobs: dict[str, dict], route_min: dict[str, float],
                       free_min: dict[str, float]) -> dict[str, dict]:
    """Hitung fitur per shipment dari rencana trip.

    trips : [{job_id, truck_id, pickup_h, deliver_h, done_h}]
    jobs  : job_id -> {shipment, dest, deadline_h, ready_status}
    route_min / free_min : tujuan -> menit (graf saat ini / graf normal tanpa gangguan)
    """
    by_truck: dict[str, list[dict]] = defaultdict(list)
    for t in trips:
        by_truck[t["truck_id"]].append(t)
    index: dict[str, int] = {}
    for seq in by_truck.values():
        for i, t in enumerate(sorted(seq, key=lambda x: x["pickup_h"]), start=1):
            index[t["job_id"]] = i
    per_ship: dict[str, list[dict]] = defaultdict(list)
    for t in trips:
        if t["job_id"] in jobs:
            per_ship[jobs[t["job_id"]]["shipment"]].append(t)
    out = {}
    for sid, ts in per_ship.items():
        j0 = jobs[ts[0]["job_id"]]
        dest = j0["dest"]
        rm = float(route_min.get(dest, math.nan))
        fm = float(free_min.get(dest, rm)) or rm
        n = len(ts)
        out[sid] = {
            "slack_h": round(j0["deadline_h"] - max(t["deliver_h"] for t in ts), 3),
            "containers": n,
            "route_min": round(rm, 1) if math.isfinite(rm) else 999.0,
            "congestion_ratio": round(rm / fm, 3) if math.isfinite(rm) and fm else 3.0,
            "max_trip_index": max(index.get(t["job_id"], 1) for t in ts),
            "trucks_assigned": len({t["truck_id"] for t in ts}),
            "estimated_share": round(sum(jobs[t["job_id"]].get("ready_status") == "ESTIMATED" for t in ts) / n, 3),
            "peak_share": round(sum(_is_peak(t["pickup_h"]) for t in ts) / n, 3),
            "night_share": round(sum(_is_night(t["pickup_h"]) for t in ts) / n, 3),
        }
    return out


# ------------------------------------------------------------- data latih sintetis
def _load_graph_rows(data_dir: Path) -> tuple[list[dict], list[dict]]:
    with open(data_dir / "road_nodes.csv", encoding="utf-8") as fh:
        nodes = list(csv.DictReader(fh))
    with open(data_dir / "road_edges.csv", encoding="utf-8") as fh:
        edges = list(csv.DictReader(fh))
    return nodes, edges


def _realize(trips: list[dict], jobs: dict[str, dict], tt: dict, cong: float, rng: random.Random) -> dict[str, float]:
    """Jalankan rencana di 'dunia nyata' stokastik. Return: job_id -> waktu tiba aktual."""
    by_truck: dict[str, list[dict]] = defaultdict(list)
    for t in trips:
        by_truck[t["truck_id"]].append(t)
    actual: dict[str, float] = {}
    for seq in by_truck.values():
        seq = sorted(seq, key=lambda x: x["pickup_h"])
        free_at, at = None, None
        for t in seq:
            j = jobs[t["job_id"]]
            ready = j["ready_h"]
            if j["ready_status"] == "ESTIMATED":  # perkiraan release Bea Cukai bisa molor
                ready += max(-0.3, rng.gauss(0.4, 0.8))
            start = t["pickup_h"] if free_at is None else max(t["pickup_h"], free_at + (
                tt[at]["back_h"] * rng.lognormvariate(0.0, 0.12) if at else 0.0))
            pickup = max(start, ready)
            mu = 0.0 + 0.30 * (cong - 1.0) + (0.15 if _is_peak(pickup) else 0.0) - (0.05 if _is_night(pickup) else 0.0)
            sigma = 0.14 + 0.12 * (cong - 1.0)
            gate = rng.expovariate(1 / (0.25 if _is_peak(pickup) else 0.12))
            deliver = pickup + vrp.LOAD_H + gate + tt[j["dest"]]["to_h"] * rng.lognormvariate(mu, sigma)
            actual[t["job_id"]] = deliver
            free_at, at = deliver + vrp.UNLOAD_H * rng.uniform(0.8, 1.4), j["dest"]
    return actual


def generate_history(out_csv: Path, n_instances: int = 420, realizations: int = 5, seed: int = 42) -> int:
    rng = random.Random(seed)
    data_dir = out_csv.parent
    nodes, edges0 = _load_graph_rows(data_dir)
    free_G = vrp.build_graph(nodes, edges0)
    free_tt = vrp.travel_table(free_G, set(WAREHOUSES))
    rows = []
    for inst in range(n_instances):
        edges = [dict(e) for e in edges0]
        art, toll = rng.uniform(1.0, 1.8), rng.uniform(1.0, 1.3)
        flood = rng.random() < 0.15
        for e in edges:
            if e["RoadType"] == "arterial":
                e["CongestionFactor"] = art
            elif e["RoadType"] == "toll":
                e["CongestionFactor"] = toll
            if flood and {e["FromNode"], e["ToNode"]} == {"BEKASI_X", "CIKARANG_X"}:
                e["Status"] = "CLOSED"
        G = vrp.build_graph(nodes, edges)
        tt = vrp.travel_table(G, set(WAREHOUSES))
        jobs, t0 = [], rng.uniform(0.0, 14.0)
        for s in range(rng.randint(3, 7)):
            sid, dest, n = f"I{inst}-S{s}", rng.choice(WAREHOUSES), rng.randint(2, 8)
            start = t0 + rng.uniform(0.0, 8.0)
            est = rng.random() < 0.4
            deadline = start + 0.3 * n + tt[dest]["to_h"] + rng.uniform(1.5, 10.0)
            for i in range(n):
                jobs.append({"job_id": f"{sid}-{i + 1:02d}", "shipment": sid, "dest": dest,
                             "ready_h": round(start + 0.3 * i, 2), "deadline_h": round(deadline, 2),
                             "priority_weight": rng.choice([0.0, 2.0, 5.0]),
                             "ready_status": "ESTIMATED" if est else "CONFIRMED"})
        n_trucks = max(2, math.ceil(len(jobs) / rng.uniform(1.8, 3.5)))
        trucks = [{"truck_id": f"T{k:02d}", "type": "OWN", "available_from_h": t0, "start_node": "DEPOT",
                   "dedicated_shipment": None} for k in range(n_trucks)]
        planner = vrp.Planner(jobs, trucks, tt, "collaborative", t0)
        routes = planner.construct()
        routes = planner.improve(routes, max_evals=planner.evals + 300, time_budget_s=2.0)
        _, plan = planner.objective(routes)
        trips = list(plan.values())
        jmap = {j["job_id"]: j for j in jobs}
        route_min = {d: tt[d]["minutes"] for d in WAREHOUSES}
        free_min = {d: free_tt[d]["minutes"] for d in WAREHOUSES}
        feats = features_from_plan(trips, jmap, route_min, free_min)
        cong = sum(route_min[d] / free_min[d] for d in WAREHOUSES) / len(WAREHOUSES)
        for r in range(realizations):
            actual = _realize(trips, jmap, tt, cong, rng)
            for sid, f in feats.items():
                last = max(actual[j["job_id"]] for j in jobs if j["shipment"] == sid)
                dl = next(j["deadline_h"] for j in jobs if j["shipment"] == sid)
                rows.append({"instance": inst, "realization": r, "shipment": sid, **f,
                             "actual_late_h": round(max(0.0, last - dl), 3), TARGET: int(last > dl + 1e-6)})
    pd.DataFrame(rows).to_csv(out_csv, index=False)
    return len(rows)


# --------------------------------------------------------------------------- model
class DeliveryRiskModel:
    def __init__(self, model_dir: Path, data_csv: Path):
        self.model_path = Path(model_dir) / "delivery_risk_gbc.joblib"
        self.metrics_path = Path(model_dir) / "delivery_risk_metrics.json"
        self.data_csv = Path(data_csv)
        self.model: GradientBoostingClassifier | None = None
        self.metrics: dict = {}

    def load_or_train(self) -> "DeliveryRiskModel":
        try:
            if self.model_path.exists() and self.metrics_path.exists():
                self.model = joblib.load(self.model_path)
                self.metrics = json.loads(self.metrics_path.read_text(encoding="utf-8"))
                return self
        except Exception:  # file model rusak / beda versi scikit-learn -> latih ulang
            pass
        self.train()
        return self

    def train(self) -> dict:
        if not self.data_csv.exists():
            generate_history(self.data_csv)
        df = pd.read_csv(self.data_csv)
        # split per instance (bukan per baris) supaya realisasi dari rencana yang sama tidak bocor ke data uji
        inst = df["instance"].unique()
        tr_i, te_i = train_test_split(inst, test_size=0.2, random_state=42)
        tr, te = df[df["instance"].isin(tr_i)], df[df["instance"].isin(te_i)]
        Xtr, ytr, Xte, yte = tr[FEATURES], tr[TARGET], te[FEATURES], te[TARGET]
        gbc = GradientBoostingClassifier(n_estimators=300, max_depth=3, learning_rate=0.05, subsample=0.9,
                                         random_state=42).fit(Xtr, ytr)
        logreg = LogisticRegression(max_iter=2000).fit(Xtr, ytr)
        p = gbc.predict_proba(Xte)[:, 1]
        p_lr = logreg.predict_proba(Xte)[:, 1]
        rule = (Xte["slack_h"] < 0).astype(int)
        self.model = gbc
        self.metrics = {
            "model": "GradientBoostingClassifier(n=300, depth=3, lr=0.05)",
            "task": "Klasifikasi biner: apakah shipment terlambat (kontainer terakhir > deadline)",
            "n_train": int(len(Xtr)), "n_test": int(len(Xte)), "late_rate": round(float(df[TARGET].mean()), 3),
            "roc_auc": round(float(roc_auc_score(yte, p)), 3),
            "brier": round(float(brier_score_loss(yte, p)), 4),
            "accuracy": round(float(accuracy_score(yte, p >= 0.5)), 3),
            "precision_late": round(float(precision_score(yte, p >= 0.5, zero_division=0)), 3),
            "recall_late": round(float(recall_score(yte, p >= 0.5, zero_division=0)), 3),
            "baseline_logreg_roc_auc": round(float(roc_auc_score(yte, p_lr)), 3),
            "baseline_logreg_brier": round(float(brier_score_loss(yte, p_lr)), 4),
            "baseline_rule": "telat jika slack_h < 0 (rencana optimizer dianggap pasti)",
            "baseline_rule_accuracy": round(float(accuracy_score(yte, rule)), 3),
            "baseline_rule_recall_late": round(float(recall_score(yte, rule, zero_division=0)), 3),
            "features": FEATURES,
            "feature_importance": {f: round(float(v), 4) for f, v in zip(FEATURES, gbc.feature_importances_)},
            "thresholds": {"high": RISK_HIGH, "medium": RISK_MEDIUM},
        }
        self.model_path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(gbc, self.model_path)
        self.metrics_path.write_text(json.dumps(self.metrics, indent=2), encoding="utf-8")
        return self.metrics

    def predict(self, feats: dict) -> float:
        x = pd.DataFrame([[float(feats[f]) for f in FEATURES]], columns=FEATURES)
        return round(float(self.model.predict_proba(x)[0, 1]), 3)

    def predict_many(self, feats_by_ship: dict[str, dict]) -> dict[str, float]:
        if not feats_by_ship:
            return {}
        ids = list(feats_by_ship)
        x = pd.DataFrame([[float(feats_by_ship[s][f]) for f in FEATURES] for s in ids], columns=FEATURES)
        return {s: round(float(p), 3) for s, p in zip(ids, self.model.predict_proba(x)[:, 1])}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--generate", action="store_true", help="bangkitkan ulang data latih sintetis")
    ap.add_argument("--train", action="store_true", help="latih ulang model dan cetak metrik")
    args = ap.parse_args()
    from common.config import DATA_DIR, model_dir
    csv_path = DATA_DIR / "globalcargo" / "delivery_history.csv"
    if args.generate:
        print("baris data latih:", generate_history(csv_path))
    if args.train or args.generate:
        print(json.dumps(DeliveryRiskModel(model_dir("globalcargo"), csv_path).train(), indent=2))
