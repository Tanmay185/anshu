import json
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8000"


def req(method: str, path: str, body=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Content-Type": "application/json"} if body is not None else {}
    r = urllib.request.Request(f"{BASE}{path}", data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(r, timeout=15) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8"))


def run_tests() -> None:
    s, _ = req("GET", "/api/health")
    assert s == 200
    s, _ = req("GET", "/api/auth/demo-users")
    assert s == 200
    s, _ = req("POST", "/api/auth/login", {"username": "admin@sentinel.demo", "password": "sentinel-admin"})
    assert s == 200
    s, _ = req("POST", "/api/auth/login", {"username": "admin@sentinel.demo", "password": "wrong"})
    assert s == 401

    s, ov = req("GET", "/api/dashboard/overview")
    assert s == 200
    assert ov["kpis"]["total_inventory_skus"] >= 30

    s, created = req(
        "POST",
        "/api/inventory",
        {
            "sku": "TEST-999",
            "name": "Test Field Kit",
            "category": "Food Supplies",
            "hub_id": "HUB-ALPHA",
            "quantity": 120,
            "unit": "cases",
            "min_threshold": 200,
            "max_capacity": 500,
            "unit_cost_inr": 1000,
            "daily_avg_consumption": 10,
            "lead_time_days": 4,
        },
    )
    assert s == 201
    assert created["status"] == "Critical"
    item_id = created["id"]

    s, updated = req("PUT", f"/api/inventory/{item_id}", {"quantity": 400})
    assert s == 200
    assert updated["status"] == "Healthy"

    s, _ = req("DELETE", f"/api/inventory/{item_id}")
    assert s == 200

    for cat in ["Food Supplies", "Medical Supplies", "Clothing", "Fuel", "General Equipment"]:
        s, fc = req("POST", "/api/forecasting/predict", {"category": cat, "horizon_days": 30, "history_days": 60})
        assert s == 200
        assert len(fc["forecast"]) == 30

    s, gis = req("GET", "/api/gis/hubs")
    assert s == 200 and len(gis["hubs"]) == 6

    s, _ = req("GET", "/api/iot/sensors")
    assert s == 200
    s, _ = req("POST", "/api/iot/tick", {})
    assert s == 200

    s, al = req("GET", "/api/alerts")
    assert s == 200 and len(al["alerts"]) > 0
    aid = al["alerts"][0]["id"]
    s, _ = req("POST", f"/api/alerts/{aid}/acknowledge", {})
    assert s == 200

    s, _ = req("GET", "/api/analytics")
    assert s == 200

    for rt in ["inventory_summary", "demand_forecasts", "stock_shortages", "sensor_health", "logistics_performance"]:
        s, rep = req("GET", f"/api/reports/generate?report_type={rt}")
        assert s == 200 and len(rep["csv_content"]) > 20

    s, _ = req("POST", "/api/inventory/reset-demo", {})
    assert s == 200
    print("ALL_LIVE_HTTP_TESTS_PASSED")


if __name__ == "__main__":
    run_tests()
