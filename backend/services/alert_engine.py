"""Dynamic predictive alert engine derived from live inventory, ML forecasts, IoT telemetry, and hub logistics."""

from datetime import datetime, timedelta
from typing import Any, Dict, List

from data.seed_data import CATEGORIES
from ml_models.demand_forecaster import detect_anomalies, run_category_forecast


def generate_alerts(db: Dict[str, Any]) -> List[Dict[str, Any]]:
    now = datetime.now()
    ack_map: Dict[str, Dict[str, Any]] = db.get("acknowledged_alerts", {})
    inventory: List[Dict[str, Any]] = db.get("inventory", [])
    sensors: List[Dict[str, Any]] = db.get("sensors", [])
    hubs: List[Dict[str, Any]] = db.get("hubs", [])
    history_map: Dict[str, List[Dict[str, Any]]] = db.get("consumption_history", {})

    alerts: List[Dict[str, Any]] = []

    def add_alert(
        alert_id: str,
        category: str,
        severity: str,
        title: str,
        description: str,
        recommended_action: str,
        source: str,
        hub_name: str,
        offset_minutes: int,
    ) -> None:
        ack_info = ack_map.get(alert_id, {})
        alerts.append(
            {
                "id": alert_id,
                "category": category,
                "severity": severity,
                "title": title,
                "description": description,
                "recommended_action": recommended_action,
                "source": source,
                "hub_name": hub_name,
                "timestamp": (now - timedelta(minutes=offset_minutes)).isoformat(),
                "acknowledged": bool(ack_info.get("acknowledged", False)),
                "acknowledged_at": ack_info.get("acknowledged_at"),
                "acknowledged_by": ack_info.get("acknowledged_by"),
            }
        )

    # 1. Low & Critical Inventory Alerts
    critical_and_low = [it for it in inventory if it["status"] in ("Critical", "Low Stock")]
    critical_and_low.sort(key=lambda x: (0 if x["status"] == "Critical" else 1, x["days_of_supply"]))

    for idx, item in enumerate(critical_and_low[:10]):
        sev = "Critical" if item["status"] == "Critical" else "Warning"
        deficit = max(1, round(item["min_threshold"] * 1.4 - item["quantity"], 1))
        add_alert(
            alert_id=f"ALT-INV-{item['sku']}",
            category="Low Inventory",
            severity=sev,
            title=f"{item['status']}: {item['name']}",
            description=(
                f"{item['hub_name']} holds {item['quantity']:,.0f} {item['unit']} "
                f"(below minimum threshold of {item['min_threshold']:,.0f} {item['unit']}; "
                f"~{item['days_of_supply']} days remaining)."
            ),
            recommended_action=f"Dispatch emergency replenishment of +{deficit:,.0f} {item['unit']} from nearest reserve depot.",
            source="Inventory Monitor",
            hub_name=item["hub_name"],
            offset_minutes=12 + idx * 17,
        )

    # 2. Predicted Stock Shortage Alerts (from Scikit-Learn Forecaster)
    for idx, cat in enumerate(CATEGORIES):
        cat_hist = history_map.get(cat, [])
        if not cat_hist:
            continue
        fc = run_category_forecast(cat, cat_hist, inventory, horizon_days=30, history_window=30)
        if fc["shortage_risk"] in ("Critical", "Elevated") or fc["projected_stockout_day"] is not None:
            stockout_txt = (
                f"projected stockout in {fc['projected_stockout_day']} days"
                if fc["projected_stockout_day"] is not None
                else "approaching safety buffer ceiling"
            )
            add_alert(
                alert_id=f"ALT-FC-{cat.upper().replace(' ', '-')}",
                category="Predicted Stock Shortage",
                severity="Critical" if fc["shortage_risk"] == "Critical" else "Warning",
                title=f"AI Forecast Shortage Risk: {cat}",
                description=(
                    f"ML ensemble predicts {fc['forecast_30d']:,.0f} units demand over 30 days "
                    f"vs {fc['current_stock']:,.0f} current stock ({stockout_txt})."
                ),
                recommended_action=(
                    f"Initiate replenishment order of +{fc['recommended_replenishment']:,.0f} units "
                    f"to cover 30-day demand + 18% safety buffer."
                ),
                source="AI Forecaster",
                hub_name="Multi-Sector Network",
                offset_minutes=8 + idx * 23,
            )

        # 3. Unexpected Consumption Anomalies
        anomalies = detect_anomalies(cat_hist, cat)
        if anomalies:
            latest = anomalies[-1]
            add_alert(
                alert_id=f"ALT-ANOM-{cat.upper().replace(' ', '-')}",
                category="Unexpected Consumption Change",
                severity="Warning" if latest["z_score"] < 3.0 else "Critical",
                title=f"Consumption {latest['direction']} Detected in {cat}",
                description=(
                    f"Recorded {latest['actual_consumption']:,.1f} units on {latest['date']} "
                    f"({latest['deviation_pct']:+.1f}% vs 14-day baseline of {latest['expected_baseline']:,.1f}, "
                    f"Z-score {latest['z_score']})."
                ),
                recommended_action="Audit recent dispatch logs and adjust weekly replenishment cadence.",
                source="AI Anomaly Detector",
                hub_name="Network-Wide Telemetry",
                offset_minutes=45 + idx * 19,
            )

    # 4 & 5. IoT Storage Condition & Sensor Disconnection Alerts
    for idx, sensor in enumerate(sensors):
        t_min, t_max = sensor["target_temp_range"]
        h_min, h_max = sensor["target_humidity_range"]
        temp = sensor["temperature_c"]
        hum = sensor["humidity_pct"]

        if temp < t_min or temp > t_max or hum < h_min or hum > h_max:
            issues = []
            if temp < t_min or temp > t_max:
                issues.append(f"Temp {temp}°C (target {t_min}–{t_max}°C)")
            if hum < h_min or hum > h_max:
                issues.append(f"Humidity {hum}% (target {h_min}–{h_max}%)")
            add_alert(
                alert_id=f"ALT-IOT-ENV-{sensor['id']}",
                category="Storage Condition Issue",
                severity="Critical" if (temp > t_max + 2 or hum > h_max + 10) else "Warning",
                title=f"Storage Threshold Breach: {sensor['name']}",
                description=f"{sensor['hub_name']} ({sensor['zone']}) reports {', '.join(issues)}.",
                recommended_action="Inspect HVAC / cold-chain compressor unit and relocate sensitive stock if unstabilized.",
                source="IoT Telemetry",
                hub_name=sensor["hub_name"],
                offset_minutes=6 + idx * 11,
            )

        if sensor["connectivity"] in ("Offline", "Degraded"):
            sev = "Critical" if sensor["connectivity"] == "Offline" else "Warning"
            add_alert(
                alert_id=f"ALT-IOT-CONN-{sensor['id']}",
                category="Sensor Disconnection",
                severity=sev,
                title=f"Sensor {sensor['connectivity']}: {sensor['id']}",
                description=(
                    f"{sensor['name']} at {sensor['hub_name']} is {sensor['connectivity']} "
                    f"(Battery {sensor['battery_pct']}%, Signal {sensor['signal_dbm']} dBm)."
                ),
                recommended_action="Dispatch field technician to replace battery pack and verify mesh gateway link.",
                source="IoT Telemetry",
                hub_name=sensor["hub_name"],
                offset_minutes=14 + idx * 13,
            )

    # 6. Delayed Replenishment Alerts
    for idx, hub in enumerate(hubs):
        delay = hub.get("replenishment_delay_hours", 0)
        if delay > 0:
            add_alert(
                alert_id=f"ALT-LOG-DELAY-{hub['id']}",
                category="Delayed Replenishment",
                severity="Critical" if delay >= 12 else "Warning",
                title=f"Transit Delay (+{delay}h): {hub['name']}",
                description=(
                    f"Simulated corridor weather/congestion ({hub['weather']['condition']}, "
                    f"road status: {hub['weather']['road_status']}) is delaying inbound replenishment by ~{delay} hours."
                ),
                recommended_action="Re-route priority convoy via alternate demonstration corridor and pre-position buffer stock.",
                source="GIS Logistics Monitor",
                hub_name=hub["name"],
                offset_minutes=22 + idx * 15,
            )

    sev_rank = {"Critical": 0, "Warning": 1, "Info": 2}
    alerts.sort(key=lambda a: (a["acknowledged"], sev_rank.get(a["severity"], 9), a["timestamp"]))
    return alerts
