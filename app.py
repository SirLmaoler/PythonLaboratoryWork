import json
import os
import functools # Добавлена неиспользуемая библиотеку для падения линтера (не пройдёт ruff check .)

from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel, Field, StrictInt


def load_config():
    config_path = os.getenv("APP_CONFIG", "examples/config.json")
    with open(config_path, "r", encoding="utf-8") as file:
        return json.load(file)


class BusinessError(Exception):
    def __init__(self, status_code, detail):
        self.status_code = status_code
        self.detail = detail
        super().__init__(detail)


class ReservationService:
    def __init__(self, initial_stock):
        self.stock = dict(initial_stock)
        self.used_ids = set()
        self.reservations = {}

    def get_state(self):
        return {"available": self.stock, "active_ids": sorted(self.reservations.keys())}

    def create_reservation(self, r_id, r_sku, r_quantity):
        if r_id in self.used_ids:
            raise BusinessError(409, "duplicate_id")
        if r_sku not in self.stock:
            raise BusinessError(404, "unknown_sku")
        if r_quantity < 1:
            raise BusinessError(422, "invalid_quantity")
        if self.stock[r_sku] < r_quantity:
            raise BusinessError(409, "insufficient_stock")

        self.reservations[r_id] = (r_sku, r_quantity)
        self.stock[r_sku] -= r_quantity
        self.used_ids.add(r_id)
        return r_id

    def remove_reservation(self, r_id):
        if r_id not in self.reservations:
            raise BusinessError(404, "not_active")
        sku, quantity = self.reservations[r_id][0], self.reservations[r_id][1]
        self.stock[sku] += quantity
        del self.reservations[r_id]


class ReservationRequest(BaseModel):
    id: str = Field(min_length=1, pattern=r"^[a-zA-Z0-9_-]+$")
    sku: str = Field(min_length=1)
    quantity: StrictInt


config = load_config()
logic = ReservationService(config.get("stock", {}))
app = FastAPI()

@app.get("/state", status_code=200)
def get_state():
    return logic.get_state()

@app.post("/reservations", status_code=201)
def create_reservation(new_reservation: ReservationRequest):
    try:
        new_res_id = logic.create_reservation(
            new_reservation.id,
            new_reservation.sku,
            new_reservation.quantity
        )
        return {"id": new_res_id}
    except BusinessError as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail) from e

@app.delete("/reservations/{r_id}", status_code=204)
def remove_reservation(r_id: str):
    try:
        logic.remove_reservation(r_id)
        return Response(status_code=204)
    except BusinessError as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail) from e