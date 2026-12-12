from typing import Optional
from fastapi import APIRouter, Query
from controllers.logistics_controller import (
    acknowledge_alert,
    generate_report_payload,
    get_alerts,
    get_analytics,
    get_gis_hubs,
    get_iot_sensors,
    run_forecast,
)
from data.seed_data import CATEGORIES
from models.schemas import ForecastRequest

router = APIRouter(prefix="/api", tags=["Intelligence, GIS, IoT & Reports"])


@router.get("/forecasting/categories")
def forecast_categories():
    return {"categories": CATEGORIES}


@router.post("/forecasting/predict")
def predict_demand(payload: ForecastRequest):
    return run_forecast(
        category=payload.category,
        horizon_days=payload.horizon_days,
        history_days=payload.history_days,
        hub_id=payload.hub_id,
    )


@router.get("/gis/hubs")
def gis_hubs():
    return get_gis_hubs()


@router.get("/iot/sensors")
def iot_sensors():
    return get_iot_sensors(simulate_tick=False)


@router.post("/iot/tick")
def iot_tick():
    return get_iot_sensors(simulate_tick=True)


@router.get("/alerts")
def alerts_list(
    severity: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    acknowledged: Optional[bool] = Query(default=None),
):
    return get_alerts(severity=severity, category=category, acknowledged=acknowledged)


@router.post("/alerts/{alert_id}/acknowledge")
def ack_alert(alert_id: str, actor: str = Query(default="Logistics Administrator (Demo)")):
    return acknowledge_alert(alert_id, actor=actor)


@router.get("/analytics")
def analytics():
    return get_analytics()


@router.get("/reports/generate")
def generate_report(report_type: str = Query(default="inventory_summary")):
    return generate_report_payload(report_type)
