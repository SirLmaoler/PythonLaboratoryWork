import json
import os
from pydantic import BaseModel, Field

def load_config():
    config_path = os.getenv("APP_CONFIG", "examples/config.json")
    with open(config_path, "r", encoding="utf-8") as file:
        return json.load(file)


class ReservationService:
    def __init__(self, initial_stock):
        self.stock = dict(initial_stock)
        self.used_ids = set()
        self.reservations = dict()

    def get_state(self):
        return {"available": self.stock, "active_ids": sorted(self.reservations.keys())}

    def create_reservation(self, r_id, r_sku, r_quantity):
        self.reservations[r_id] = (r_sku, r_quantity)
        self.stock[r_sku] -= r_quantity
        self.used_ids.add(r_id)
        return r_id

    def remove_reservation(self, r_id):
        sku, quantity = self.reservations[r_id][0], self.reservations[r_id][1]
        self.stock[sku] += quantity
        del self.reservations[r_id]


config = load_config()
logic = ReservationService(config.get("stock", {}))

