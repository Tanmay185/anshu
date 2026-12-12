from typing import Optional
from fastapi import APIRouter, Query
from controllers.logistics_controller import (
    create_inventory_item,
    delete_inventory_item,
    get_dashboard_overview,
    list_inventory,
    list_transactions,
    reset_demo_database,
    update_inventory_item,
)
from models.schemas import InventoryItemCreate, InventoryItemUpdate

router = APIRouter(prefix="/api", tags=["Dashboard & Inventory"])


@router.get("/dashboard/overview")
def dashboard_overview():
    return get_dashboard_overview()


@router.get("/inventory")
def get_inventory(
    search: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    hub_id: Optional[str] = Query(default=None),
):
    return list_inventory(search=search, category=category, status=status, hub_id=hub_id)


@router.post("/inventory", status_code=201)
def add_inventory(payload: InventoryItemCreate, actor: str = Query(default="Logistics Administrator (Demo)")):
    return create_inventory_item(payload, actor=actor)


@router.put("/inventory/{item_id}")
def edit_inventory(
    item_id: str,
    payload: InventoryItemUpdate,
    actor: str = Query(default="Logistics Administrator (Demo)"),
):
    return update_inventory_item(item_id, payload, actor=actor)


@router.delete("/inventory/{item_id}")
def remove_inventory(item_id: str, actor: str = Query(default="Logistics Administrator (Demo)")):
    return delete_inventory_item(item_id, actor=actor)


@router.get("/inventory/transactions")
def inventory_transactions(limit: int = Query(default=40, ge=1, le=200)):
    return {"transactions": list_transactions(limit=limit)}


@router.post("/inventory/reset-demo")
def reset_demo():
    return reset_demo_database()
