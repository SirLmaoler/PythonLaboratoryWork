import json
import os
from pydantic import BaseModel, Field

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
        self.reservations = dict()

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


config = load_config()
logic = ReservationService(config.get("stock", {}))

