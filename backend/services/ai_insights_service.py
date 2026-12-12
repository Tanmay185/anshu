"""Data-driven AI Insights & Inventory Health Scoring service."""

from typing import Any, Dict, List
from data.seed_data import CATEGORIES
from ml_models.demand_forecaster import run_category_forecast


def compute_inventory_health_score(inventory: List[Dict[str, Any]], sensors: List[Dict[str, Any]]) -> float:
    if not inventory:
        return 100.0
    healthy = sum(1 for it in inventory if it["status"] == "Healthy")
    low = sum(1 for it in inventory if it["status"] == "Low Stock")
    critical = sum(1 for it in inventory if it["status"] == "Critical")
    total = len(inventory)

    stock_score = ((healthy * 1.0 + low * 0.55 + critical * 0.15) / total) * 100.0

    online_sensors = sum(1 for s in sensors if s["connectivity"] == "Online")
    sensor_score = (online_sensors / max(1, len(sensors))) * 100.0

    combined = 0.8 * stock_score + 0.2 * sensor_score
    return round(max(0.0, min(100.0, combined)), 1)


def generate_ai_insights(db: Dict[str, Any]) -> Dict[str, Any]:
    inventory: List[Dict[str, Any]] = db.get("inventory", [])
    sensors: List[Dict[str, Any]] = db.get("sensors", [])
    hubs: List[Dict[str, Any]] = db.get("hubs", [])
    history_map: Dict[str, List[Dict[str, Any]]] = db.get("consumption_history", {})

    forecasts = []
    for cat in CATEGORIES:
        cat_hist = history_map.get(cat, [])
        if cat_hist:
            forecasts.append(run_category_forecast(cat, cat_hist, inventory, horizon_days=30, history_window=30))

    insights: List[Dict[str, Any]] = []

    # Insight 1: Category with highest projected 15-day demand surge
    if forecasts:
        top_surge = max(forecasts, key=lambda f: f["trend_pct"])
        insights.append(
            {
                "id": "INS-SURGE",
                "type": "demand_trend",
                "severity": "Warning" if top_surge["trend_pct"] > 10 else "Info",
                "message": (
                    f"{top_surge['category']} are projected to experience a {top_surge['trend_pct']:+.1f}% "
                    f"demand shift over the next 15 days ({top_surge['forecast_15d']:,.0f} units forecast)."
                ),
                "metric": f"{top_surge['trend_pct']:+.1f}%",
            }
        )

    # Insight 2: Categories approaching or below minimum stock thresholds
    threshold_cats = []
    for cat in CATEGORIES:
        cat_items = [it for it in inventory if it["category"] == cat]
        at_risk = [it for it in cat_items if it["status"] in ("Low Stock", "Critical")]
        if at_risk:
            threshold_cats.append((cat, len(at_risk)))

    if threshold_cats:
        cat_count = len(threshold_cats)
        item_count = sum(c[1] for c in threshold_cats)
        top_cats = ", ".join(c[0] for c in sorted(threshold_cats, key=lambda x: -x[1])[:3])
        insights.append(
            {
                "id": "INS-THRESHOLD",
                "type": "threshold_risk",
                "severity": "Critical" if item_count >= 6 else "Warning",
                "message": (
                    f"{cat_count} inventory categories ({item_count} SKUs total) are below or approaching "
                    f"minimum stock thresholds, led by {top_cats}."
                ),
                "metric": f"{item_count} SKUs",
            }
        )

    # Insight 3: Replenishment requirements across network
    needing_replenish = [f for f in forecasts if f["recommended_replenishment"] > 0]
    if needing_replenish:
        total_rec = sum(f["recommended_replenishment"] for f in needing_replenish)
        urgent = min(
            needing_replenish,
            key=lambda f: f["projected_stockout_day"] if f["projected_stockout_day"] is not None else 999,
        )
        days_txt = (
            f"earliest stockout risk in {urgent['projected_stockout_day']} days ({urgent['category']})"
            if urgent["projected_stockout_day"] is not None
            else f"highest gap in {urgent['category']}"
        )
        insights.append(
            {
                "id": "INS-REPLENISH",
                "type": "replenishment",
                "severity": "Critical" if urgent["shortage_risk"] == "Critical" else "Warning",
                "message": (
                    f"Current inventory levels indicate a replenishment requirement of "
                    f"{total_rec:,.0f} total units across {len(needing_replenish)} categories; {days_txt}."
                ),
                "metric": f"+{total_rec:,.0f} units",
            }
        )

    # Insight 4: IoT environmental & sensor status
    env_breaches = [
        s
        for s in sensors
        if not (s["target_temp_range"][0] <= s["temperature_c"] <= s["target_temp_range"][1])
        or not (s["target_humidity_range"][0] <= s["humidity_pct"] <= s["target_humidity_range"][1])
    ]
    offline_sensors = [s for s in sensors if s["connectivity"] != "Online"]
    if env_breaches or offline_sensors:
        insights.append(
            {
                "id": "INS-IOT",
                "type": "iot_health",
                "severity": "Warning",
                "message": (
                    f"IoT telemetry flagged {len(env_breaches)} storage condition deviation(s) "
                    f"and {len(offline_sensors)} degraded/offline sensor node(s) requiring inspection."
                ),
                "metric": f"{len(env_breaches) + len(offline_sensors)} flags",
            }
        )

    # Insight 5: Weather / route delays on fictional hubs
    delayed_hubs = [h for h in hubs if h.get("replenishment_delay_hours", 0) > 0]
    if delayed_hubs:
        hub_names = ", ".join(h["code"] for h in delayed_hubs)
        max_delay = max(h["replenishment_delay_hours"] for h in delayed_hubs)
        insights.append(
            {
                "id": "INS-GIS",
                "type": "gis_corridor",
                "severity": "Info",
                "message": (
                    f"Simulated weather & corridor advisories affect {len(delayed_hubs)} demo hub(s) "
                    f"({hub_names}), adding up to {max_delay}h transit buffer."
                ),
                "metric": f"+{max_delay}h max",
            }
        )

    health_score = compute_inventory_health_score(inventory, sensors)
    return {
        "health_score": health_score,
        "insights": insights,
        "category_forecasts_summary": [
            {
                "category": f["category"],
                "current_stock": f["current_stock"],
                "forecast_7d": f["forecast_7d"],
                "forecast_15d": f["forecast_15d"],
                "forecast_30d": f["forecast_30d"],
                "shortage_risk": f["shortage_risk"],
                "recommended_replenishment": f["recommended_replenishment"],
                "accuracy_pct": f["accuracy_pct"],
            }
            for f in forecasts
        ],
    }
