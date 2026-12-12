"""Controllers orchestrating SENTINEL business logic across modules."""

import csv
import io
from datetime import datetime, timedelta
import random
from typing import Any, Dict, List, Optional

from fastapi import HTTPException

from data.seed_data import CATEGORIES, DEMO_USERS, compute_status
from ml_models.demand_forecaster import run_category_forecast
from models.schemas import InventoryItemCreate, InventoryItemUpdate, LoginRequest
from services.ai_insights_service import (
    compute_inventory_health_score,
    generate_ai_insights,
)
from services.alert_engine import generate_alerts
from services.store import load_db, reset_db, save_db


def authenticate_user(payload: LoginRequest) -> Dict[str, Any]:
    for user in DEMO_USERS:
        if user["username"].lower() == payload.username.strip().lower() and user["password"] == payload.password:
            user_safe = {k: v for k, v in user.items() if k != "password"}
            return {
                "token": f"sentinel-demo-token-{user['id'].lower()}",
                "user": user_safe,
            }
    raise HTTPException(status_code=401, detail="Invalid demonstration credentials.")


def get_demo_accounts() -> List[Dict[str, Any]]:
    return [
        {
            "username": u["username"],
            "password": u["password"],
            "role": u["role"],
            "name": u["name"],
            "rank_title": u["rank_title"],
            "assigned_hub": u["assigned_hub"],
        }
        for u in DEMO_USERS
    ]


def get_dashboard_overview() -> Dict[str, Any]:
    db = load_db()
    inventory = db["inventory"]
    sensors = db["sensors"]
    history_map = db["consumption_history"]
    transactions = db["transactions"]

    alerts = generate_alerts(db)
    ai_data = generate_ai_insights(db)

    total_skus = len(inventory)
    total_units = round(sum(it["quantity"] for it in inventory), 1)
    healthy_count = sum(1 for it in inventory if it["status"] == "Healthy")
    low_count = sum(1 for it in inventory if it["status"] == "Low Stock")
    critical_items = sum(1 for it in inventory if it["status"] == "Critical")
    available_stock_pct = round((healthy_count / max(1, total_skus)) * 100.0, 1)

    critical_alerts_count = sum(1 for a in alerts if a["severity"] == "Critical" and not a["acknowledged"])
    total_active_alerts = sum(1 for a in alerts if not a["acknowledged"])

    predicted_demand_30d = round(
        sum(c["forecast_30d"] for c in ai_data["category_forecasts_summary"]), 1
    )

    # Category-wise inventory distribution (pie & bar)
    category_inventory = []
    for cat in CATEGORIES:
        items = [it for it in inventory if it["category"] == cat]
        qty = round(sum(it["quantity"] for it in items), 1)
        min_th = round(sum(it["min_threshold"] for it in items), 1)
        cap = round(sum(it["max_capacity"] for it in items), 1)
        healthy = sum(1 for it in items if it["status"] == "Healthy")
        low = sum(1 for it in items if it["status"] == "Low Stock")
        crit = sum(1 for it in items if it["status"] == "Critical")
        category_inventory.append(
            {
                "category": cat,
                "short_name": cat.replace(" Supplies", "").replace("General ", ""),
                "total_quantity": qty,
                "min_threshold": min_th,
                "max_capacity": cap,
                "sku_count": len(items),
                "healthy": healthy,
                "low_stock": low,
                "critical": crit,
            }
        )

    # Aggregate 90-day daily consumption into weekly/monthly trend points
    # Create 6 simulated monthly/biweekly buckets plus 14-day recent daily view
    num_days = len(next(iter(history_map.values())))
    monthly_consumption = []
    bucket_size = 15
    for start in range(0, num_days, bucket_size):
        end = min(num_days, start + bucket_size)
        label_date = history_map[CATEGORIES[0]][end - 1]["date"][5:]
        point: Dict[str, Any] = {"period": label_date}
        total_cons = 0.0
        total_sup = 0.0
        for cat in CATEGORIES:
            short = cat.replace(" Supplies", "").replace("General ", "")
            s_val = sum(d["consumption"] for d in history_map[cat][start:end])
            sup_val = sum(d["supply_received"] for d in history_map[cat][start:end])
            point[short] = round(s_val, 1)
            total_cons += s_val
            total_sup += sup_val
        point["total_consumption"] = round(total_cons, 1)
        point["total_supply"] = round(total_sup, 1)
        monthly_consumption.append(point)

    # Supply vs Demand comparison per category
    supply_demand_comparison = [
        {
            "category": c["category"].replace(" Supplies", "").replace("General ", ""),
            "current_stock": c["current_stock"],
            "predicted_demand_30d": c["forecast_30d"],
            "recommended_replenishment": c["recommended_replenishment"],
        }
        for c in ai_data["category_forecasts_summary"]
    ]

    return {
        "kpis": {
            "total_inventory_skus": total_skus,
            "total_inventory_units": total_units,
            "available_stock_pct": available_stock_pct,
            "healthy_items": healthy_count,
            "low_stock_items": low_count + critical_items,
            "critical_stock_items": critical_items,
            "critical_alerts": critical_alerts_count,
            "total_active_alerts": total_active_alerts,
            "predicted_demand_30d": predicted_demand_30d,
            "inventory_health_score": ai_data["health_score"],
        },
        "inventory_distribution": [
            {"name": c["category"], "value": c["sku_count"], "units": c["total_quantity"]}
            for c in category_inventory
        ],
        "category_inventory": category_inventory,
        "monthly_consumption": monthly_consumption,
        "supply_demand_comparison": supply_demand_comparison,
        "recent_alerts": alerts[:6],
        "activity_feed": transactions[:8],
        "ai_insights": ai_data["insights"],
    }


def list_inventory(
    search: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    hub_id: Optional[str] = None,
) -> Dict[str, Any]:
    db = load_db()
    items = db["inventory"]
    filtered = items

    if search:
        q = search.strip().lower()
        filtered = [
            it
            for it in filtered
            if q in it["name"].lower()
            or q in it["sku"].lower()
            or q in it["hub_name"].lower()
            or q in it["category"].lower()
        ]
    if category and category != "All":
        filtered = [it for it in filtered if it["category"] == category]
    if status and status != "All":
        filtered = [it for it in filtered if it["status"] == status]
    if hub_id and hub_id != "All":
        filtered = [it for it in filtered if it["hub_id"] == hub_id]

    return {
        "items": filtered,
        "total": len(filtered),
        "hubs": [{"id": h["id"], "name": h["name"], "code": h["code"]} for h in db["hubs"]],
        "categories": CATEGORIES,
    }


def create_inventory_item(payload: InventoryItemCreate, actor: str = "Logistics Administrator (Demo)") -> Dict[str, Any]:
    db = load_db()
    hub_map = {h["id"]: h["name"] for h in db["hubs"]}
    if payload.hub_id not in hub_map:
        raise HTTPException(status_code=400, detail="Invalid hub_id selected.")

    if any(it["sku"].lower() == payload.sku.strip().lower() for it in db["inventory"]):
        raise HTTPException(status_code=409, detail=f"SKU '{payload.sku}' already exists.")

    now_iso = datetime.now().isoformat()
    next_num = max([int(it["id"].split("-")[1]) for it in db["inventory"]], default=1000) + 1
    status = compute_status(payload.quantity, payload.min_threshold)
    days_of_supply = (
        round(payload.quantity / payload.daily_avg_consumption, 1)
        if payload.daily_avg_consumption > 0
        else 999.0
    )

    new_item = {
        "id": f"INV-{next_num}",
        "sku": payload.sku.strip().upper(),
        "name": payload.name.strip(),
        "category": payload.category,
        "hub_id": payload.hub_id,
        "hub_name": hub_map[payload.hub_id],
        "quantity": float(payload.quantity),
        "unit": payload.unit.strip(),
        "min_threshold": float(payload.min_threshold),
        "max_capacity": float(max(payload.max_capacity, payload.quantity)),
        "unit_cost_inr": float(payload.unit_cost_inr),
        "expiry_date": payload.expiry_date or None,
        "daily_avg_consumption": float(payload.daily_avg_consumption),
        "lead_time_days": int(payload.lead_time_days),
        "status": status,
        "days_of_supply": days_of_supply,
        "last_updated": now_iso,
    }
    db["inventory"].insert(0, new_item)

    txn_num = max([int(t["id"].split("-")[1]) for t in db["transactions"]], default=5000) + 1
    db["transactions"].insert(
        0,
        {
            "id": f"TXN-{txn_num}",
            "item_id": new_item["id"],
            "item_name": new_item["name"],
            "sku": new_item["sku"],
            "category": new_item["category"],
            "hub_name": new_item["hub_name"],
            "action": "CREATED",
            "quantity_delta": new_item["quantity"],
            "previous_qty": 0.0,
            "new_qty": new_item["quantity"],
            "performed_by": actor,
            "note": "Initial item induction into registry",
            "timestamp": now_iso,
        },
    )
    save_db(db)
    return new_item


def update_inventory_item(
    item_id: str,
    payload: InventoryItemUpdate,
    actor: str = "Logistics Administrator (Demo)",
) -> Dict[str, Any]:
    db = load_db()
    hub_map = {h["id"]: h["name"] for h in db["hubs"]}

    target = next((it for it in db["inventory"] if it["id"] == item_id), None)
    if not target:
        raise HTTPException(status_code=404, detail="Inventory item not found.")

    prev_qty = float(target["quantity"])
    updates = payload.model_dump(exclude_unset=True)
    note = updates.pop("note", None)

    if "hub_id" in updates:
        if updates["hub_id"] not in hub_map:
            raise HTTPException(status_code=400, detail="Invalid hub_id.")
        target["hub_id"] = updates["hub_id"]
        target["hub_name"] = hub_map[updates["hub_id"]]

    for field, val in updates.items():
        if val is not None:
            target[field] = val

    target["status"] = compute_status(float(target["quantity"]), float(target["min_threshold"]))
    target["days_of_supply"] = (
        round(float(target["quantity"]) / float(target["daily_avg_consumption"]), 1)
        if float(target["daily_avg_consumption"]) > 0
        else 999.0
    )
    now_iso = datetime.now().isoformat()
    target["last_updated"] = now_iso

    new_qty = float(target["quantity"])
    delta = round(new_qty - prev_qty, 2)
    action = "RESTOCK" if delta > 0 else "DISPATCH" if delta < 0 else "ADJUSTMENT"

    txn_num = max([int(t["id"].split("-")[1]) for t in db["transactions"]], default=5000) + 1
    db["transactions"].insert(
        0,
        {
            "id": f"TXN-{txn_num}",
            "item_id": target["id"],
            "item_name": target["name"],
            "sku": target["sku"],
            "category": target["category"],
            "hub_name": target["hub_name"],
            "action": action,
            "quantity_delta": delta,
            "previous_qty": prev_qty,
            "new_qty": new_qty,
            "performed_by": actor,
            "note": note or "Stock & threshold update",
            "timestamp": now_iso,
        },
    )

    save_db(db)
    return target


def delete_inventory_item(item_id: str, actor: str = "Logistics Administrator (Demo)") -> Dict[str, Any]:
    db = load_db()
    idx = next((i for i, it in enumerate(db["inventory"]) if it["id"] == item_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Inventory item not found.")

    removed = db["inventory"].pop(idx)
    now_iso = datetime.now().isoformat()
    txn_num = max([int(t["id"].split("-")[1]) for t in db["transactions"]], default=5000) + 1
    db["transactions"].insert(
        0,
        {
            "id": f"TXN-{txn_num}",
            "item_id": removed["id"],
            "item_name": removed["name"],
            "sku": removed["sku"],
            "category": removed["category"],
            "hub_name": removed["hub_name"],
            "action": "DELETED",
            "quantity_delta": -float(removed["quantity"]),
            "previous_qty": float(removed["quantity"]),
            "new_qty": 0.0,
            "performed_by": actor,
            "note": "Decommissioned / removed from demo registry",
            "timestamp": now_iso,
        },
    )
    save_db(db)
    return {"deleted": True, "id": item_id, "sku": removed["sku"]}


def list_transactions(limit: int = 40) -> List[Dict[str, Any]]:
    db = load_db()
    return db["transactions"][:limit]


def reset_demo_database() -> Dict[str, Any]:
    db = reset_db()
    return {"reset": True, "items": len(db["inventory"])}


def run_forecast(
    category: str,
    horizon_days: int = 30,
    history_days: int = 60,
    hub_id: Optional[str] = None,
) -> Dict[str, Any]:
    if category not in CATEGORIES:
        raise HTTPException(status_code=400, detail=f"Unknown category: {category}")
    db = load_db()
    hist = db["consumption_history"].get(category, [])
    if not hist:
        raise HTTPException(status_code=404, detail="No historical consumption data found.")
    return run_category_forecast(
        category=category,
        history=hist,
        inventory_items=db["inventory"],
        horizon_days=horizon_days,
        history_window=history_days,
        hub_id=hub_id if hub_id and hub_id != "ALL" else None,
    )


def get_gis_hubs() -> Dict[str, Any]:
    db = load_db()
    inventory = db["inventory"]
    sensors = db["sensors"]
    enriched = []
    for hub in db["hubs"]:
        h_items = [it for it in inventory if it["hub_id"] == hub["id"]]
        h_sensors = [s for s in sensors if s["hub_id"] == hub["id"]]
        total_qty = round(sum(it["quantity"] for it in h_items), 1)
        healthy = sum(1 for it in h_items if it["status"] == "Healthy")
        low = sum(1 for it in h_items if it["status"] == "Low Stock")
        crit = sum(1 for it in h_items if it["status"] == "Critical")
        cat_breakdown = []
        for cat in CATEGORIES:
            c_items = [it for it in h_items if it["category"] == cat]
            if c_items:
                cat_breakdown.append(
                    {
                        "category": cat,
                        "units": round(sum(it["quantity"] for it in c_items), 1),
                        "skus": len(c_items),
                        "critical": sum(1 for it in c_items if it["status"] == "Critical"),
                    }
                )
        enriched.append(
            {
                **hub,
                "inventory_summary": {
                    "total_skus": len(h_items),
                    "total_units": total_qty,
                    "healthy": healthy,
                    "low_stock": low,
                    "critical": crit,
                    "availability_pct": round((healthy / max(1, len(h_items))) * 100.0, 1),
                    "categories": cat_breakdown,
                },
                "sensors_online": sum(1 for s in h_sensors if s["connectivity"] == "Online"),
                "sensors_total": len(h_sensors),
            }
        )
    return {"hubs": enriched}


def get_iot_sensors(simulate_tick: bool = False) -> Dict[str, Any]:
    db = load_db()
    sensors = db["sensors"]
    now = datetime.now()

    if simulate_tick:
        for s in sensors:
            if s["connectivity"] == "Offline":
                # Keep offline node offline unless battery or link recovers occasionally
                continue
            s["temperature_c"] = round(s["temperature_c"] + random.uniform(-0.35, 0.35), 1)
            s["humidity_pct"] = round(max(15.0, min(92.0, s["humidity_pct"] + random.uniform(-1.1, 1.1))), 1)
            s["warehouse_stock_pct"] = round(
                max(5.0, min(99.0, s["warehouse_stock_pct"] + random.uniform(-0.4, 0.3))), 1
            )
            s["signal_dbm"] = int(max(-92, min(-42, s["signal_dbm"] + random.randint(-2, 2))))
            s["last_update"] = now.isoformat()
        save_db(db)

    enriched = []
    for s in sensors:
        t_min, t_max = s["target_temp_range"]
        h_min, h_max = s["target_humidity_range"]
        temp_ok = t_min <= s["temperature_c"] <= t_max
        hum_ok = h_min <= s["humidity_pct"] <= h_max
        if s["connectivity"] == "Offline":
            cond = "Disconnected"
        elif not temp_ok or not hum_ok:
            cond = "Alert"
        else:
            cond = "Optimal"
        enriched.append({**s, "storage_condition": cond, "temp_ok": temp_ok, "humidity_ok": hum_ok})

    # Build 12-point simulated live telemetry stream for charts
    stream = []
    avg_temp = sum(s["temperature_c"] for s in sensors) / max(1, len(sensors))
    avg_hum = sum(s["humidity_pct"] for s in sensors) / max(1, len(sensors))
    for i in range(12):
        ts = (now - timedelta(minutes=(11 - i) * 5)).strftime("%H:%M")
        jitter = ((i % 4) - 1.5) * 0.25
        stream.append(
            {
                "time": ts,
                "avg_temp": round(avg_temp + jitter, 1),
                "avg_humidity": round(avg_hum - jitter * 2.2, 1),
                "cold_chain_temp": round(sensors[1]["temperature_c"] + jitter * 0.6, 1),
            }
        )

    return {
        "sensors": enriched,
        "telemetry_stream": stream,
        "summary": {
            "total": len(enriched),
            "online": sum(1 for s in enriched if s["connectivity"] == "Online"),
            "degraded": sum(1 for s in enriched if s["connectivity"] == "Degraded"),
            "offline": sum(1 for s in enriched if s["connectivity"] == "Offline"),
            "condition_alerts": sum(1 for s in enriched if s["storage_condition"] == "Alert"),
        },
    }


def get_alerts(
    severity: Optional[str] = None,
    category: Optional[str] = None,
    acknowledged: Optional[bool] = None,
) -> Dict[str, Any]:
    db = load_db()
    alerts = generate_alerts(db)
    filtered = alerts
    if severity and severity != "All":
        filtered = [a for a in filtered if a["severity"] == severity]
    if category and category != "All":
        filtered = [a for a in filtered if a["category"] == category]
    if acknowledged is not None:
        filtered = [a for a in filtered if a["acknowledged"] == acknowledged]

    categories = sorted(list({a["category"] for a in alerts}))
    return {
        "alerts": filtered,
        "categories": categories,
        "counts": {
            "total": len(alerts),
            "unacknowledged": sum(1 for a in alerts if not a["acknowledged"]),
            "critical": sum(1 for a in alerts if a["severity"] == "Critical" and not a["acknowledged"]),
            "warning": sum(1 for a in alerts if a["severity"] == "Warning" and not a["acknowledged"]),
        },
    }


def acknowledge_alert(alert_id: str, actor: str = "Logistics Administrator (Demo)") -> Dict[str, Any]:
    db = load_db()
    alerts = generate_alerts(db)
    target = next((a for a in alerts if a["id"] == alert_id), None)
    if not target:
        raise HTTPException(status_code=404, detail="Alert ID not found.")
    now_iso = datetime.now().isoformat()
    db.setdefault("acknowledged_alerts", {})[alert_id] = {
        "acknowledged": True,
        "acknowledged_at": now_iso,
        "acknowledged_by": actor,
    }
    save_db(db)
    return {
        "id": alert_id,
        "acknowledged": True,
        "acknowledged_at": now_iso,
        "acknowledged_by": actor,
    }


def get_analytics() -> Dict[str, Any]:
    db = load_db()
    inventory = db["inventory"]
    history_map = db["consumption_history"]
    sensors = db["sensors"]

    category_performance = []
    accuracy_scores = []

    for cat in CATEGORIES:
        cat_items = [it for it in inventory if it["category"] == cat]
        hist = history_map.get(cat, [])
        fc = run_category_forecast(cat, hist, inventory, horizon_days=30, history_window=30)

        total_stock = sum(it["quantity"] for it in cat_items)
        avg_daily = sum(it["daily_avg_consumption"] for it in cat_items) or 1.0
        annualized_turnover = round((avg_daily * 365.0) / max(1.0, total_stock), 2)
        healthy_pct = round(
            (sum(1 for it in cat_items if it["status"] == "Healthy") / max(1, len(cat_items))) * 100.0,
            1,
        )
        total_value_inr = round(sum(it["quantity"] * it["unit_cost_inr"] for it in cat_items), 0)
        accuracy_scores.append(fc["accuracy_pct"])

        category_performance.append(
            {
                "category": cat,
                "short_name": cat.replace(" Supplies", "").replace("General ", ""),
                "total_stock": round(total_stock, 1),
                "forecast_30d": fc["forecast_30d"],
                "turnover_ratio": annualized_turnover,
                "stock_availability_pct": healthy_pct,
                "forecast_accuracy_pct": fc["accuracy_pct"],
                "mape_pct": fc["mape_pct"],
                "shortage_risk": fc["shortage_risk"],
                "valuation_inr": total_value_inr,
            }
        )

    # 30-day daily aggregate demand vs supply trend
    num_days = len(next(iter(history_map.values())))
    recent_start = max(0, num_days - 30)
    daily_trends = []
    for idx in range(recent_start, num_days):
        d_str = history_map[CATEGORIES[0]][idx]["date"][5:]
        cons = sum(history_map[c][idx]["consumption"] for c in CATEGORIES)
        sup = sum(history_map[c][idx]["supply_received"] for c in CATEGORIES)
        daily_trends.append(
            {
                "date": d_str,
                "demand": round(cons, 1),
                "supply": round(sup, 1),
                "net_balance": round(sup - cons, 1),
            }
        )

    overall_accuracy = round(sum(accuracy_scores) / max(1, len(accuracy_scores)), 1)
    overall_availability = round(
        (sum(1 for it in inventory if it["status"] == "Healthy") / max(1, len(inventory))) * 100.0,
        1,
    )
    avg_turnover = round(
        sum(c["turnover_ratio"] for c in category_performance) / max(1, len(category_performance)),
        2,
    )

    return {
        "summary_metrics": {
            "avg_forecast_accuracy_pct": overall_accuracy,
            "stock_availability_pct": overall_availability,
            "avg_inventory_turnover": avg_turnover,
            "health_score": compute_inventory_health_score(inventory, sensors),
        },
        "daily_trends": daily_trends,
        "category_performance": category_performance,
    }


def generate_report_payload(report_type: str) -> Dict[str, Any]:
    db = load_db()
    inventory = db["inventory"]
    sensors = db["sensors"]
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    columns: List[str] = []
    rows: List[Dict[str, Any]] = []
    title = ""

    if report_type == "inventory_summary":
        title = "SENTINEL Inventory Summary Report"
        columns = ["SKU", "Item Name", "Category", "Hub", "Quantity", "Unit", "Min Threshold", "Status", "Days of Supply", "Expiry"]
        for it in inventory:
            rows.append(
                {
                    "SKU": it["sku"],
                    "Item Name": it["name"],
                    "Category": it["category"],
                    "Hub": it["hub_name"],
                    "Quantity": it["quantity"],
                    "Unit": it["unit"],
                    "Min Threshold": it["min_threshold"],
                    "Status": it["status"],
                    "Days of Supply": it["days_of_supply"],
                    "Expiry": it["expiry_date"] or "N/A",
                }
            )
    elif report_type == "demand_forecasts":
        title = "SENTINEL AI Demand Forecast Report (Scikit-Learn Ensemble)"
        columns = [
            "Category",
            "Current Stock",
            "7-Day Forecast",
            "15-Day Forecast",
            "30-Day Forecast",
            "Trend (%)",
            "Model Accuracy (%)",
            "Shortage Risk",
            "Recommended Replenishment",
        ]
        for cat in CATEGORIES:
            fc = run_category_forecast(cat, db["consumption_history"][cat], inventory, 30, 30)
            rows.append(
                {
                    "Category": cat,
                    "Current Stock": fc["current_stock"],
                    "7-Day Forecast": fc["forecast_7d"],
                    "15-Day Forecast": fc["forecast_15d"],
                    "30-Day Forecast": fc["forecast_30d"],
                    "Trend (%)": fc["trend_pct"],
                    "Model Accuracy (%)": fc["accuracy_pct"],
                    "Shortage Risk": fc["shortage_risk"],
                    "Recommended Replenishment": fc["recommended_replenishment"],
                }
            )
    elif report_type == "stock_shortages":
        title = "SENTINEL Critical & Low Stock Shortage Report"
        columns = ["SKU", "Item Name", "Category", "Hub", "Current Qty", "Min Threshold", "Deficit", "Days Remaining", "Status"]
        for it in inventory:
            if it["status"] in ("Critical", "Low Stock"):
                rows.append(
                    {
                        "SKU": it["sku"],
                        "Item Name": it["name"],
                        "Category": it["category"],
                        "Hub": it["hub_name"],
                        "Current Qty": it["quantity"],
                        "Min Threshold": it["min_threshold"],
                        "Deficit": round(max(0.0, it["min_threshold"] * 1.4 - it["quantity"]), 1),
                        "Days Remaining": it["days_of_supply"],
                        "Status": it["status"],
                    }
                )
    elif report_type == "sensor_health":
        title = "SENTINEL IoT Warehouse Sensor Health Report"
        columns = ["Sensor ID", "Node Name", "Hub", "Zone", "Stock %", "Temp (°C)", "Humidity (%)", "Battery %", "Connectivity"]
        for s in sensors:
            rows.append(
                {
                    "Sensor ID": s["id"],
                    "Node Name": s["name"],
                    "Hub": s["hub_name"],
                    "Zone": s["zone"],
                    "Stock %": s["warehouse_stock_pct"],
                    "Temp (°C)": s["temperature_c"],
                    "Humidity (%)": s["humidity_pct"],
                    "Battery %": s["battery_pct"],
                    "Connectivity": s["connectivity"],
                }
            )
    elif report_type == "logistics_performance":
        title = "SENTINEL Network Logistics Performance Report"
        analytics = get_analytics()
        columns = [
            "Category",
            "Total Stock",
            "30-Day Forecast",
            "Turnover Ratio",
            "Availability (%)",
            "Forecast Accuracy (%)",
            "Shortage Risk",
            "Est. Value (INR)",
        ]
        for c in analytics["category_performance"]:
            rows.append(
                {
                    "Category": c["category"],
                    "Total Stock": c["total_stock"],
                    "30-Day Forecast": c["forecast_30d"],
                    "Turnover Ratio": c["turnover_ratio"],
                    "Availability (%)": c["stock_availability_pct"],
                    "Forecast Accuracy (%)": c["forecast_accuracy_pct"],
                    "Shortage Risk": c["shortage_risk"],
                    "Est. Value (INR)": c["valuation_inr"],
                }
            )
    else:
        raise HTTPException(status_code=400, detail="Unsupported report_type.")

    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=columns)
    writer.writeheader()
    writer.writerows(rows)

    return {
        "report_type": report_type,
        "title": title,
        "generated_at": now_str,
        "columns": columns,
        "rows": rows,
        "csv_content": buf.getvalue(),
    }
