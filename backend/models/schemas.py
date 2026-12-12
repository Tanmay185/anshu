from typing import List, Optional, Literal
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str
    password: str
    role: Optional[str] = None


class UserInfo(BaseModel):
    id: str
    username: str
    name: str
    role: Literal["Administrator", "Logistics Manager", "Inventory Officer"]
    rank_title: str
    assigned_hub: str
    permissions: List[str]


class LoginResponse(BaseModel):
    token: str
    user: UserInfo


class InventoryItemBase(BaseModel):
    sku: str = Field(..., min_length=2, max_length=32)
    name: str = Field(..., min_length=2, max_length=120)
    category: Literal[
        "Food Supplies",
        "Medical Supplies",
        "Clothing",
        "Fuel",
        "General Equipment",
    ]
    hub_id: str
    quantity: float = Field(..., ge=0)
    unit: str = Field(..., min_length=1, max_length=24)
    min_threshold: float = Field(..., gt=0)
    max_capacity: float = Field(..., gt=0)
    unit_cost_inr: float = Field(..., ge=0)
    expiry_date: Optional[str] = None
    daily_avg_consumption: float = Field(default=10.0, ge=0)
    lead_time_days: int = Field(default=5, ge=1, le=60)


class InventoryItemCreate(InventoryItemBase):
    pass


class InventoryItemUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[
        Literal[
            "Food Supplies",
            "Medical Supplies",
            "Clothing",
            "Fuel",
            "General Equipment",
        ]
    ] = None
    hub_id: Optional[str] = None
    quantity: Optional[float] = Field(default=None, ge=0)
    unit: Optional[str] = None
    min_threshold: Optional[float] = Field(default=None, gt=0)
    max_capacity: Optional[float] = Field(default=None, gt=0)
    unit_cost_inr: Optional[float] = Field(default=None, ge=0)
    expiry_date: Optional[str] = None
    daily_avg_consumption: Optional[float] = Field(default=None, ge=0)
    lead_time_days: Optional[int] = Field(default=None, ge=1, le=60)
    note: Optional[str] = None


class InventoryItem(InventoryItemBase):
    id: str
    hub_name: str
    status: Literal["Healthy", "Low Stock", "Critical"]
    days_of_supply: float
    last_updated: str


class TransactionRecord(BaseModel):
    id: str
    item_id: str
    item_name: str
    sku: str
    category: str
    hub_name: str
    action: Literal["RESTOCK", "DISPATCH", "ADJUSTMENT", "CREATED", "DELETED"]
    quantity_delta: float
    previous_qty: float
    new_qty: float
    performed_by: str
    note: str
    timestamp: str


class ForecastRequest(BaseModel):
    category: str
    horizon_days: int = Field(default=30, ge=7, le=60)
    history_days: int = Field(default=60, ge=14, le=90)
    hub_id: Optional[str] = None


class AlertAcknowledgeResponse(BaseModel):
    id: str
    acknowledged: bool
    acknowledged_at: str
    acknowledged_by: str
