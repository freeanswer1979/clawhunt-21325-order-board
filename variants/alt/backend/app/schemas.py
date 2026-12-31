from typing import Literal

from pydantic import BaseModel, Field

Status = Literal["pending", "paid", "shipped", "completed", "cancelled"]


class OrderCreate(BaseModel):
    customer: str = Field(min_length=1, max_length=40)
    amount_cents: int = Field(gt=0, le=10_000_000)


class StatusUpdate(BaseModel):
    to_status: Status


class Order(BaseModel):
    id: int
    customer: str
    amount_cents: int
    status: Status
    created_at: str


class OrderPage(BaseModel):
    items: list[Order]
    total: int
    page: int
    page_size: int


class Stats(BaseModel):
    total_amount_cents: int
    by_status: dict[str, int]
