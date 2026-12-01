"""Unit test khusus GlobalCargo (tanpa server): Dijkstra, fitur & model ML risiko telat."""
import csv

import pytest

from common.config import DATA_DIR


def _graph():
    from enterprises.globalcargo import vrp
    nodes = list(csv.DictReader(open(DATA_DIR / "globalcargo" / "road_nodes.csv", encoding="utf-8")))
    edges = list(csv.DictReader(open(DATA_DIR / "globalcargo" / "road_edges.csv", encoding="utf-8")))
    return vrp.build_graph(nodes, edges)


def test_shortest_unknown_node_returns_inf_not_crash():
    import math
    import networkx as nx
    from enterprises.globalcargo import vrp
    G = _graph()
    with pytest.raises(nx.NodeNotFound):  # server memvalidasi node dulu -> 404 NOT_FOUND
        vrp.shortest(G, "PORT", "XYZ")
    G.remove_edge("CIKARANG_X", "WH_CIKARANG")
    m, path = vrp.shortest(G, "PORT", "WH_CIKARANG")
    assert math.isinf(m) and path == []


def test_risk_features_from_plan():
    from enterprises.globalcargo.delay_model import FEATURES, features_from_plan
    jobs = {"A-01": {"shipment": "A", "dest": "WH_CIKARANG", "deadline_h": 12.0, "ready_status": "ESTIMATED"},
            "A-02": {"shipment": "A", "dest": "WH_CIKARANG", "deadline_h": 12.0, "ready_status": "CONFIRMED"}}
    trips = [{"job_id": "A-01", "truck_id": "T1", "pickup_h": 8.0, "deliver_h": 9.6, "done_h": 10.1},
             {"job_id": "A-02", "truck_id": "T1", "pickup_h": 11.5, "deliver_h": 13.0, "done_h": 13.5}]
    f = features_from_plan(trips, jobs, {"WH_CIKARANG": 156.0}, {"WH_CIKARANG": 84.0})["A"]
    assert set(FEATURES) <= set(f)
    assert f["slack_h"] == pytest.approx(-1.0) and f["max_trip_index"] == 2 and f["trucks_assigned"] == 1
    assert f["estimated_share"] == pytest.approx(0.5) and f["congestion_ratio"] == pytest.approx(156 / 84, abs=1e-3)


def test_risk_model_beats_rule_and_is_monotone_in_slack(tmp_path):
    from enterprises.globalcargo.delay_model import DeliveryRiskModel
    m = DeliveryRiskModel(tmp_path, DATA_DIR / "globalcargo" / "delivery_history.csv")
    met = m.train()
    assert met["roc_auc"] > 0.9
    assert met["recall_late"] > met["baseline_rule_recall_late"] + 0.3
    base = {"containers": 6, "route_min": 84, "congestion_ratio": 1.0, "max_trip_index": 2, "trucks_assigned": 3,
            "estimated_share": 0.0, "peak_share": 0.3, "night_share": 0.0}
    tight, loose = m.predict({**base, "slack_h": 0.2}), m.predict({**base, "slack_h": 5.0})
    assert tight > 0.6 > 0.1 > loose
