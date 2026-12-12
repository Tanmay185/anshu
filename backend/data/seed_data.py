"""Synthetic demonstration dataset generator for SENTINEL.

All hubs, coordinates, units, inventory records, sensor metrics, and consumption
histories are strictly fictional and simulated for demonstration purposes.
"""

from datetime import datetime, timedelta
import math
import random
from typing import Dict, List, Any

CATEGORIES = [
    "Food Supplies",
    "Medical Supplies",
    "Clothing",
    "Fuel",
    "General Equipment",
]

# Fictional demonstration hubs using non-sensitive simulated grid points
FICTIONAL_HUBS: List[Dict[str, Any]] = [
    {
        "id": "HUB-ALPHA",
        "code": "SEC-A1",
        "name": "Sector Alpha Reserve Hub",
        "region": "Northern Demonstration Zone",
        "terrain": "Highland Ridge",
        "lat": 28.6139,
        "lng": 77.2090,
        "status": "Operational",
        "accessibility": "All-Weather Highway",
        "accessibility_score": 96,
        "capacity_units": 45000,
        "weather": {
            "condition": "Clear Skies",
            "temp_c": 18.4,
            "wind_kmh": 11,
            "visibility_km": 12.0,
            "road_status": "Clear",
        },
        "replenishment_delay_hours": 0,
    },
    {
        "id": "HUB-BRAVO",
        "code": "SEC-B2",
        "name": "Sector Bravo Forward Depot",
        "region": "Western Demonstration Zone",
        "terrain": "Arid Basin",
        "lat": 26.9124,
        "lng": 75.7873,
        "status": "Operational",
        "accessibility": "Primary Logistics Corridor",
        "accessibility_score": 91,
        "capacity_units": 36000,
        "weather": {
            "condition": "Dry & Breezy",
            "temp_c": 27.2,
            "wind_kmh": 19,
            "visibility_km": 10.5,
            "road_status": "Clear",
        },
        "replenishment_delay_hours": 0,
    },
    {
        "id": "HUB-CHARLIE",
        "code": "SEC-C3",
        "name": "Sector Charlie Cold-Chain Node",
        "region": "Himalayan Demo Sector",
        "terrain": "Alpine Valley",
        "lat": 31.1048,
        "lng": 77.1734,
        "status": "Weather Advisory",
        "accessibility": "Restricted Pass (Chain Req.)",
        "accessibility_score": 68,
        "capacity_units": 28000,
        "weather": {
            "condition": "Light Snowfall",
            "temp_c": -2.6,
            "wind_kmh": 28,
            "visibility_km": 4.2,
            "road_status": "Caution - Fog & Frost",
        },
        "replenishment_delay_hours": 14,
    },
    {
        "id": "HUB-DELTA",
        "code": "SEC-D4",
        "name": "Sector Delta Central Arsenal",
        "region": "Central Demonstration Zone",
        "terrain": "Plains Plateau",
        "lat": 23.2599,
        "lng": 77.4126,
        "status": "Operational",
        "accessibility": "Rail & Multi-Lane Transit",
        "accessibility_score": 98,
        "capacity_units": 62000,
        "weather": {
            "condition": "Partly Cloudy",
            "temp_c": 24.0,
            "wind_kmh": 9,
            "visibility_km": 14.0,
            "road_status": "Clear",
        },
        "replenishment_delay_hours": 0,
    },
    {
        "id": "HUB-ECHO",
        "code": "SEC-E5",
        "name": "Sector Echo Eastern Supply Node",
        "region": "Eastern Demonstration Zone",
        "terrain": "Riverine Foothills",
        "lat": 26.1445,
        "lng": 91.7362,
        "status": "Congested",
        "accessibility": "Monsoon Bypass Route",
        "accessibility_score": 74,
        "capacity_units": 32000,
        "weather": {
            "condition": "Heavy Mist / Rain",
            "temp_c": 19.5,
            "wind_kmh": 22,
            "visibility_km": 5.5,
            "road_status": "Delayed - Wet Gradient",
        },
        "replenishment_delay_hours": 9,
    },
    {
        "id": "HUB-FOXTROT",
        "code": "SEC-F6",
        "name": "Sector Foxtrot Southern Logistics Base",
        "region": "Southern Demonstration Zone",
        "terrain": "Coastal Corridor",
        "lat": 18.5204,
        "lng": 73.8567,
        "status": "Operational",
        "accessibility": "Express Freight Corridor",
        "accessibility_score": 94,
        "capacity_units": 40000,
        "weather": {
            "condition": "Clear & Humid",
            "temp_c": 26.8,
            "wind_kmh": 14,
            "visibility_km": 11.0,
            "road_status": "Clear",
        },
        "replenishment_delay_hours": 0,
    },
]

DEMO_USERS = [
    {
        "id": "USR-01",
        "username": "admin@sentinel.demo",
        "password": "sentinel-admin",
        "name": "Col. Vikram Rathore (Demo)",
        "role": "Administrator",
        "rank_title": "Command Logistics Director",
        "assigned_hub": "ALL SECTORS",
        "permissions": [
            "overview",
            "inventory",
            "forecasting",
            "analytics",
            "gis",
            "iot",
            "alerts",
            "reports",
            "settings",
        ],
    },
    {
        "id": "USR-02",
        "username": "manager@sentinel.demo",
        "password": "sentinel-manager",
        "name": "Maj. Ananya Deshmukh (Demo)",
        "role": "Logistics Manager",
        "rank_title": "Regional Supply Chain Lead",
        "assigned_hub": "Sector Alpha & Charlie",
        "permissions": [
            "overview",
            "inventory",
            "forecasting",
            "analytics",
            "gis",
            "iot",
            "alerts",
            "reports",
        ],
    },
    {
        "id": "USR-03",
        "username": "officer@sentinel.demo",
        "password": "sentinel-officer",
        "name": "Capt. Arjun Nair (Demo)",
        "role": "Inventory Officer",
        "rank_title": "Forward Depot Quartermaster",
        "assigned_hub": "Sector Bravo Forward Depot",
        "permissions": [
            "overview",
            "inventory",
            "iot",
            "alerts",
            "reports",
        ],
    },
]


def compute_status(quantity: float, min_threshold: float) -> str:
    if quantity <= min_threshold * 0.6 or quantity == 0:
        return "Critical"
    if quantity <= min_threshold:
        return "Low Stock"
    return "Healthy"


def build_seed_inventory(now: datetime) -> List[Dict[str, Any]]:
    hub_map = {h["id"]: h["name"] for h in FICTIONAL_HUBS}

    raw_items = [
        # Food Supplies (7 items)
        ("FD-101", "MRE High-Calorie Combat Rations (Pack-24)", "Food Supplies", "HUB-ALPHA", 2400, "cases", 900, 4000, 3200, 210, 82, 4),
        ("FD-102", "Dehydrated Mountain Meal Pouches", "Food Supplies", "HUB-CHARLIE", 420, "cases", 800, 2500, 2850, 140, 48, 7),
        ("FD-103", "Fortified Cereal & Grain Bulk Sacks", "Food Supplies", "HUB-DELTA", 5200, "kg", 2000, 9000, 110, 180, 145, 3),
        ("FD-104", "Electrolyte & Hydration Concentrate Packs", "Food Supplies", "HUB-BRAVO", 680, "boxes", 750, 2200, 1450, 95, 34, 5),
        ("FD-105", "Canned Protein & Pulse Reserves", "Food Supplies", "HUB-ECHO", 1850, "cases", 850, 3500, 2400, 320, 56, 6),
        ("FD-106", "Potable Water Purification Tablets (1000ct)", "Food Supplies", "HUB-FOXTROT", 1420, "packs", 500, 2500, 980, 450, 28, 4),
        ("FD-107", "High-Altitude Energy Ration Bars", "Food Supplies", "HUB-CHARLIE", 310, "boxes", 600, 2000, 1950, 75, 32, 7),

        # Medical Supplies (7 items)
        ("MD-201", "Trauma First-Aid & Hemostatic Kits", "Medical Supplies", "HUB-CHARLIE", 260, "kits", 500, 1800, 4600, 160, 24, 6),
        ("MD-202", "Cold-Chain Tetanus & Field Vaccines", "Medical Supplies", "HUB-ALPHA", 790, "vials", 400, 1500, 1250, 55, 22, 5),
        ("MD-203", "Broad-Spectrum Antibiotic Field Packs", "Medical Supplies", "HUB-DELTA", 1640, "boxes", 600, 2600, 2100, 240, 38, 4),
        ("MD-204", "IV Saline & Plasma Expanders (500ml)", "Medical Supplies", "HUB-ECHO", 390, "units", 700, 2400, 620, 130, 31, 6),
        ("MD-205", "Hypothermia Thermal Rescue Blankets", "Medical Supplies", "HUB-CHARLIE", 490, "units", 550, 1600, 890, None, 19, 6),
        ("MD-206", "Portable Oxygen Concentrator Canisters", "Medical Supplies", "HUB-BRAVO", 1120, "cylinders", 450, 1800, 3400, 300, 26, 5),
        ("MD-207", "Sterile Surgical Suture & Dressing Bundles", "Medical Supplies", "HUB-FOXTROT", 1380, "bundles", 500, 2200, 1750, 280, 29, 4),

        # Clothing (6 items)
        ("CL-301", "Extreme Cold Weather Insulated Parkas", "Clothing", "HUB-CHARLIE", 340, "sets", 600, 1800, 9400, None, 18, 8),
        ("CL-302", "All-Terrain Waterproof Tactical Boots", "Clothing", "HUB-ALPHA", 1480, "pairs", 550, 2400, 4800, None, 25, 6),
        ("CL-303", "Breathable Ripstop Field Uniforms", "Clothing", "HUB-DELTA", 2850, "sets", 1000, 4500, 3100, None, 42, 5),
        ("CL-304", "Thermal Merino Base Layer Kits", "Clothing", "HUB-ECHO", 590, "sets", 650, 2000, 2200, None, 21, 7),
        ("CL-305", "UV-Shielded Desert Combat Headgear", "Clothing", "HUB-BRAVO", 1290, "units", 450, 2000, 1350, None, 19, 5),
        ("CL-306", "Heavy-Duty Monsoon Poncho & Gaiters", "Clothing", "HUB-FOXTROT", 980, "sets", 400, 1800, 1650, None, 16, 5),

        # Fuel (6 items)
        ("FL-401", "Winter-Grade Low-Pour Diesel (HSD-W)", "Fuel", "HUB-CHARLIE", 8400, "liters", 15000, 45000, 98, 180, 920, 6),
        ("FL-402", "Ultra-Low Sulfur Convoy Diesel", "Fuel", "HUB-DELTA", 38500, "liters", 14000, 60000, 92, 240, 1180, 3),
        ("FL-403", "Aviation & Generator Turbine Fuel (ATF-S)", "Fuel", "HUB-ALPHA", 21400, "liters", 10000, 40000, 114, 210, 640, 4),
        ("FL-404", "High-Octane Petrol Reserves", "Fuel", "HUB-BRAVO", 7900, "liters", 9000, 28000, 102, 160, 410, 5),
        ("FL-405", "Synthetic Heavy-Duty Engine Lubricants", "Fuel", "HUB-ECHO", 1850, "liters", 1200, 5000, 420, 540, 68, 5),
        ("FL-406", "Portable Solid-Fuel Heating Blocks", "Fuel", "HUB-FOXTROT", 4200, "packs", 1500, 7500, 310, None, 115, 4),

        # General Equipment (7 items)
        ("EQ-501", "Solar-Hybrid Field Power Generator (5kW)", "General Equipment", "HUB-ALPHA", 46, "units", 20, 80, 145000, None, 1.4, 9),
        ("EQ-502", "Encrypted VHF/UHF Field Radio Battery Packs", "General Equipment", "HUB-ECHO", 180, "packs", 320, 950, 6800, None, 14, 7),
        ("EQ-503", "Modular Weatherproof Command Tents", "General Equipment", "HUB-DELTA", 94, "units", 35, 160, 68000, None, 2.2, 8),
        ("EQ-504", "Portable Water Filtration Pumping Units", "General Equipment", "HUB-BRAVO", 38, "units", 30, 90, 54000, None, 1.5, 7),
        ("EQ-505", "Night-Ops LED Perimeter Floodlight Kits", "General Equipment", "HUB-FOXTROT", 145, "kits", 60, 250, 18500, None, 3.8, 5),
        ("EQ-506", "Heavy-Load Recovery Winch & Tow Cables", "General Equipment", "HUB-CHARLIE", 22, "sets", 40, 110, 32000, None, 1.9, 8),
        ("EQ-507", "Ruggedized Barcode & RFID Inventory Scanners", "General Equipment", "HUB-ALPHA", 112, "devices", 45, 180, 24000, None, 2.6, 5),
    ]

    items: List[Dict[str, Any]] = []
    for idx, row in enumerate(raw_items, start=1):
        (
            sku,
            name,
            category,
            hub_id,
            qty,
            unit,
            min_th,
            max_cap,
            cost,
            exp_days,
            daily_avg,
            lead_time,
        ) = row
        expiry_date = (
            (now + timedelta(days=exp_days)).strftime("%Y-%m-%d")
            if exp_days is not None
            else None
        )
        days_of_supply = round(qty / daily_avg, 1) if daily_avg > 0 else 999.0
        items.append(
            {
                "id": f"INV-{1000 + idx}",
                "sku": sku,
                "name": name,
                "category": category,
                "hub_id": hub_id,
                "hub_name": hub_map[hub_id],
                "quantity": float(qty),
                "unit": unit,
                "min_threshold": float(min_th),
                "max_capacity": float(max_cap),
                "unit_cost_inr": float(cost),
                "expiry_date": expiry_date,
                "daily_avg_consumption": float(daily_avg),
                "lead_time_days": int(lead_time),
                "status": compute_status(float(qty), float(min_th)),
                "days_of_supply": days_of_supply,
                "last_updated": (now - timedelta(hours=(idx * 3) % 48)).isoformat(),
            }
        )
    return items


def build_seed_consumption_history(now: datetime, days: int = 90) -> Dict[str, List[Dict[str, Any]]]:
    """Generate deterministic 90-day daily consumption history per category.

    Includes weekly periodicity, category-specific trends (e.g., surging Medical
    demand, rising seasonal Fuel demand), and two realistic consumption spikes
    so anomaly detection discovers real anomalies from the data.
    """
    rng = random.Random(42)
    configs = {
        "Food Supplies": {"base": 355.0, "trend": 0.45, "amp": 38.0, "noise": 16.0, "surge_recent": 0.05},
        "Medical Supplies": {"base": 165.0, "trend": 0.85, "amp": 22.0, "noise": 11.0, "surge_recent": 0.28},
        "Clothing": {"base": 135.0, "trend": 0.30, "amp": 18.0, "noise": 9.0, "surge_recent": 0.14},
        "Fuel": {"base": 3100.0, "trend": 7.5, "amp": 340.0, "noise": 130.0, "surge_recent": 0.18},
        "General Equipment": {"base": 28.0, "trend": 0.08, "amp": 4.5, "noise": 2.2, "surge_recent": 0.08},
    }

    history: Dict[str, List[Dict[str, Any]]] = {}
    for cat, cfg in configs.items():
        series = []
        for i in range(days):
            date_str = (now - timedelta(days=days - 1 - i)).strftime("%Y-%m-%d")
            weekly_wave = math.sin(2 * math.pi * i / 7.0) * cfg["amp"]
            monthly_wave = math.cos(2 * math.pi * i / 30.0) * (cfg["amp"] * 0.45)
            recent_ramp = (
                cfg["base"] * cfg["surge_recent"] * ((i - (days - 25)) / 25.0)
                if i > days - 25
                else 0.0
            )
            noise = rng.gauss(0, cfg["noise"])
            val = cfg["base"] + cfg["trend"] * i + weekly_wave + monthly_wave + recent_ramp + noise

            # Inject deterministic realistic anomalies in recent window
            if cat == "Medical Supplies" and i == days - 4:
                val *= 1.62  # unexpected field drill medical consumption spike
            if cat == "Fuel" and i == days - 7:
                val *= 1.48  # cold-weather convoy refueling spike

            val = max(round(val, 1), 1.0)
            # Simulated replenishment / supply inflow every ~7 days with slight variation
            supply_inflow = round(val * (1.06 if i % 7 == 0 else 0.92), 1)
            series.append(
                {
                    "date": date_str,
                    "day_index": i,
                    "consumption": val,
                    "supply_received": supply_inflow,
                }
            )
        history[cat] = series
    return history


def build_seed_sensors(now: datetime) -> List[Dict[str, Any]]:
    sensors = [
        {
            "id": "IOT-A101",
            "name": "Alpha Dry-Ration Climate Node",
            "hub_id": "HUB-ALPHA",
            "hub_name": "Sector Alpha Reserve Hub",
            "zone": "Bay A - Dry Rations",
            "warehouse_stock_pct": 78.4,
            "temperature_c": 19.2,
            "target_temp_range": [12.0, 24.0],
            "humidity_pct": 44.0,
            "target_humidity_range": [30.0, 55.0],
            "connectivity": "Online",
            "battery_pct": 94,
            "signal_dbm": -58,
            "last_update": (now - timedelta(seconds=18)).isoformat(),
        },
        {
            "id": "IOT-A102",
            "name": "Alpha Cold-Chain Medical Vault",
            "hub_id": "HUB-ALPHA",
            "hub_name": "Sector Alpha Reserve Hub",
            "zone": "Bay M - Vaccine Vault",
            "warehouse_stock_pct": 62.5,
            "temperature_c": 4.6,
            "target_temp_range": [2.0, 8.0],
            "humidity_pct": 48.0,
            "target_humidity_range": [35.0, 60.0],
            "connectivity": "Online",
            "battery_pct": 98,
            "signal_dbm": -52,
            "last_update": (now - timedelta(seconds=11)).isoformat(),
        },
        {
            "id": "IOT-B201",
            "name": "Bravo Fuel Bladder Telemetry",
            "hub_id": "HUB-BRAVO",
            "hub_name": "Sector Bravo Forward Depot",
            "zone": "Tank Farm B",
            "warehouse_stock_pct": 39.2,
            "temperature_c": 26.8,
            "target_temp_range": [10.0, 35.0],
            "humidity_pct": 29.0,
            "target_humidity_range": [15.0, 65.0],
            "connectivity": "Online",
            "battery_pct": 87,
            "signal_dbm": -64,
            "last_update": (now - timedelta(seconds=24)).isoformat(),
        },
        {
            "id": "IOT-C301",
            "name": "Charlie Alpine Medical Storage",
            "hub_id": "HUB-CHARLIE",
            "hub_name": "Sector Charlie Cold-Chain Node",
            "zone": "Medical Vault C1",
            "warehouse_stock_pct": 24.5,
            "temperature_c": 10.8,  # Out of 2-8C range -> triggers storage alert!
            "target_temp_range": [2.0, 8.0],
            "humidity_pct": 66.5,
            "target_humidity_range": [35.0, 60.0],
            "connectivity": "Degraded",
            "battery_pct": 61,
            "signal_dbm": -82,
            "last_update": (now - timedelta(minutes=3)).isoformat(),
        },
        {
            "id": "IOT-C302",
            "name": "Charlie Heated Winter Gear Bay",
            "hub_id": "HUB-CHARLIE",
            "hub_name": "Sector Charlie Cold-Chain Node",
            "zone": "Thermal Bay C2",
            "warehouse_stock_pct": 22.8,
            "temperature_c": 11.4,
            "target_temp_range": [8.0, 22.0],
            "humidity_pct": 54.0,
            "target_humidity_range": [30.0, 60.0],
            "connectivity": "Online",
            "battery_pct": 79,
            "signal_dbm": -71,
            "last_update": (now - timedelta(seconds=32)).isoformat(),
        },
        {
            "id": "IOT-D401",
            "name": "Delta Central High-Bay Monitor",
            "hub_id": "HUB-DELTA",
            "hub_name": "Sector Delta Central Arsenal",
            "zone": "Central Warehouse D1",
            "warehouse_stock_pct": 81.0,
            "temperature_c": 22.1,
            "target_temp_range": [12.0, 28.0],
            "humidity_pct": 46.2,
            "target_humidity_range": [30.0, 60.0],
            "connectivity": "Online",
            "battery_pct": 99,
            "signal_dbm": -49,
            "last_update": (now - timedelta(seconds=9)).isoformat(),
        },
        {
            "id": "IOT-D402",
            "name": "Delta Fuel Reserve Flow Meter",
            "hub_id": "HUB-DELTA",
            "hub_name": "Sector Delta Central Arsenal",
            "zone": "Fuel Manifold D4",
            "warehouse_stock_pct": 72.4,
            "temperature_c": 23.0,
            "target_temp_range": [5.0, 35.0],
            "humidity_pct": 41.0,
            "target_humidity_range": [20.0, 65.0],
            "connectivity": "Online",
            "battery_pct": 92,
            "signal_dbm": -55,
            "last_update": (now - timedelta(seconds=15)).isoformat(),
        },
        {
            "id": "IOT-E501",
            "name": "Echo Riverine Dehumidifier Array",
            "hub_id": "HUB-ECHO",
            "hub_name": "Sector Echo Eastern Supply Node",
            "zone": "Electronics & Comms E1",
            "warehouse_stock_pct": 33.6,
            "temperature_c": 21.8,
            "target_temp_range": [12.0, 26.0],
            "humidity_pct": 74.2,  # High humidity alert!
            "target_humidity_range": [30.0, 60.0],
            "connectivity": "Online",
            "battery_pct": 73,
            "signal_dbm": -69,
            "last_update": (now - timedelta(seconds=27)).isoformat(),
        },
        {
            "id": "IOT-E502",
            "name": "Echo Perimeter Aux Sensor",
            "hub_id": "HUB-ECHO",
            "hub_name": "Sector Echo Eastern Supply Node",
            "zone": "Aux Shed E3",
            "warehouse_stock_pct": 48.0,
            "temperature_c": 20.5,
            "target_temp_range": [10.0, 28.0],
            "humidity_pct": 58.0,
            "target_humidity_range": [30.0, 65.0],
            "connectivity": "Offline",  # Disconnected sensor alert!
            "battery_pct": 12,
            "signal_dbm": -99,
            "last_update": (now - timedelta(minutes=47)).isoformat(),
        },
        {
            "id": "IOT-F601",
            "name": "Foxtrot Automated Rack Telemetry",
            "hub_id": "HUB-FOXTROT",
            "hub_name": "Sector Foxtrot Southern Logistics Base",
            "zone": "Automated Bay F1",
            "warehouse_stock_pct": 69.5,
            "temperature_c": 23.4,
            "target_temp_range": [12.0, 28.0],
            "humidity_pct": 51.5,
            "target_humidity_range": [30.0, 62.0],
            "connectivity": "Online",
            "battery_pct": 96,
            "signal_dbm": -54,
            "last_update": (now - timedelta(seconds=14)).isoformat(),
        },
    ]
    return sensors


def build_seed_transactions(items: List[Dict[str, Any]], now: datetime) -> List[Dict[str, Any]]:
    samples = [
        (items[0], "RESTOCK", 400, "Maj. Ananya Deshmukh (Demo)", "Scheduled replenishment convoy arrival"),
        (items[7], "DISPATCH", -120, "Capt. Arjun Nair (Demo)", "Medical readiness kit allocation"),
        (items[14], "DISPATCH", -85, "Capt. Arjun Nair (Demo)", "Winter gear issue to Sector Charlie"),
        (items[20], "DISPATCH", -2400, "Maj. Ananya Deshmukh (Demo)", "Cold-weather generator fuel dispatch"),
        (items[26], "RESTOCK", 12, "Col. Vikram Rathore (Demo)", "Solar-hybrid power unit induction"),
        (items[10], "ADJUSTMENT", -45, "Capt. Arjun Nair (Demo)", "Cycle count reconciliation"),
    ]
    txns = []
    for idx, (item, action, delta, actor, note) in enumerate(samples, start=1):
        new_q = item["quantity"]
        prev_q = max(0.0, new_q - delta)
        txns.append(
            {
                "id": f"TXN-{5000 + idx}",
                "item_id": item["id"],
                "item_name": item["name"],
                "sku": item["sku"],
                "category": item["category"],
                "hub_name": item["hub_name"],
                "action": action,
                "quantity_delta": float(delta),
                "previous_qty": float(prev_q),
                "new_qty": float(new_q),
                "performed_by": actor,
                "note": note,
                "timestamp": (now - timedelta(hours=idx * 5)).isoformat(),
            }
        )
    return txns


def generate_initial_database() -> Dict[str, Any]:
    now = datetime.now()
    items = build_seed_inventory(now)
    history = build_seed_consumption_history(now, days=90)
    sensors = build_seed_sensors(now)
    transactions = build_seed_transactions(items, now)
    return {
        "generated_at": now.isoformat(),
        "hubs": FICTIONAL_HUBS,
        "inventory": items,
        "consumption_history": history,
        "sensors": sensors,
        "transactions": transactions,
        "acknowledged_alerts": {},
    }
