import pytest
from fastapi.testclient import TestClient

import app as app_module

client = TestClient(app_module.app)

@pytest.fixture(autouse=True)
def reset_state(monkeypatch):
    """Перед каждым тестом возвращает состояние сервиса на начальное {"A": 5}."""
    fresh_logic = app_module.ReservationService({"A": 5})
    monkeypatch.setattr(app_module, "logic", fresh_logic)

# ПРОВЕРКА КЛАССА БИЗНЕС-ЛОГИКИ (БЕЗ ЗАПУСКА HTTP-СЕРВЕРА).
def test_service_directly():
    service = app_module.ReservationService({"B": 3})
    assert service.create_reservation("res1", "B", 2) == "res1"
    assert service.get_state() == {"available": {"B": 1}, "active_ids": ["res1"]}

    service.remove_reservation("res1")
    assert service.get_state() == {"available": {"B": 3}, "active_ids": []}

    # Использованный ранее ID нельзя использовать повторно.
    with pytest.raises(app_module.BusinessError) as e:
        service.create_reservation("res1", "B", 1)
    assert e.value.status_code == 409
    assert e.value.detail == "duplicate_id"

# ПРОВЕРКА HTTP-ОПЕРАЦИЙ И СОРТИРОВКА active_ids.
def test_successful_http_operations():
    # Начальное состояние.
    res_state = client.get("/state")
    assert res_state.status_code == 200
    assert res_state.json() == {"available": {"A": 5}, "active_ids": []}

    # Создаём два резерва в обратном алфавитном порядке.
    r2 = client.post("/reservations", json={"id": "r2", "sku": "A", "quantity": 2})
    assert r2.status_code == 201
    assert r2.json() == {"id": "r2"}

    r1 = client.post("/reservations", json={"id": "r1", "sku": "A", "quantity": 1})
    assert r1.status_code == 201
    assert r1.json() == {"id": "r1"}

    # Проверяем сортировку active_ids и остаток.
    state = client.get("/state").json()
    assert state == {"available": {"A": 2}, "active_ids": ["r1", "r2"]}

    # Отмена резерва (статус-код 204 и пустое тело).
    del_res = client.delete("/reservations/r2")
    assert del_res.status_code == 204
    assert del_res.text == ""

    assert client.get("/state").json() == {"available": {"A": 4}, "active_ids": ["r1"]}

# ПРОВЕРКА ВСЕХ БИЗНЕС-ОШИБОК И ПОРЯДКА ИХ ПРОВЕРКИ.
def test_business_errors_and_priority():
    client.post("/reservations", json={"id": "r1", "sku": "A", "quantity": 1})

    # Порядок 1: duplicate_id важнее unknown_sku, invalid_quantity и insufficient_stock.
    err_dup = client.post(
        "/reservations", json={"id": "r1", "sku": "UNKNOWN", "quantity": 0}
    )
    assert err_dup.status_code == 409
    assert err_dup.json() == {"detail": "duplicate_id"}

    # Порядок 2: unknown_sku важнее invalid_quantity.
    err_sku = client.post(
        "/reservations", json={"id": "r2", "sku": "UNKNOWN", "quantity": 0}
    )
    assert err_sku.status_code == 404
    assert err_sku.json() == {"detail": "unknown_sku"}

    # Порядок 3: invalid_quantity (quantity < 1).
    err_qty = client.post("/reservations", json={"id": "r2", "sku": "A", "quantity": 0})
    assert err_qty.status_code == 422
    assert err_qty.json() == {"detail": "invalid_quantity"}

    # Порядок 4: insufficient_stock.
    err_stock = client.post(
        "/reservations", json={"id": "r2", "sku": "A", "quantity": 10}
    )
    assert err_stock.status_code == 409
    assert err_stock.json() == {"detail": "insufficient_stock"}

    # Отмена несуществующего или уже отменённого резерва -> 404 not_active.
    err_cancel = client.delete("/reservations/nonexistent")
    assert err_cancel.status_code == 404
    assert err_cancel.json() == {"detail": "not_active"}

# ОШИБКИ ВАЛИДАЦИИ FastAPI/Pydantic (422).
def test_validation_errors():
    # Отсутствует обязательное поле sku
    missing_field = client.post("/reservations", json={"id": "r1", "quantity": 1})
    assert missing_field.status_code == 422

    # Некорректный ID (русские буквы или пробелы запрещены).
    bad_id = client.post(
        "/reservations", json={"id": "резерв 1", "sku": "A", "quantity": 1}
    )
    assert bad_id.status_code == 422

    # Синтаксически некорректный JSON.
    broken_json = client.post(
        "/reservations",
        content='{"id": "r1", broken',
        headers={"Content-Type": "application/json"},
    )
    assert broken_json.status_code == 422

# КОНТРОЛЬНЫЙ СЦЕНАРИЙ И ПРОВЕРКА СОХРАНЕНИЯ СОСТОЯНИЯ ПОСЛЕ ОТКАЗА.
def test_control_scenario():
    # Резервируем все 5 единиц под ID r1.
    res1 = client.post("/reservations", json={"id": "r1", "sku": "A", "quantity": 5})
    assert res1.status_code == 201

    # Пробуем зарезервировать ещё 1 под ID r2 -> 409 insufficient_stock.
    res2_fail = client.post(
        "/reservations", json={"id": "r2", "sku": "A", "quantity": 1}
    )
    assert res2_fail.status_code == 409
    assert res2_fail.json() == {"detail": "insufficient_stock"}

    # Проверяем через GET /state, что состояние после отказа не изменилось.
    state_after_fail = client.get("/state")
    assert state_after_fail.status_code == 200
    assert state_after_fail.json() == {"available": {"A": 0}, "active_ids": ["r1"]}

    # Отменяем r1.
    del_res1 = client.delete("/reservations/r1")
    assert del_res1.status_code == 204

    # Повторяем запрос с ID r2 (он остался свободным после отказа).
    res2_ok = client.post("/reservations", json={"id": "r2", "sku": "A", "quantity": 1})
    assert res2_ok.status_code == 201
    assert res2_ok.json() == {"id": "r2"}

    # Итоговое состояние.
    final_state = client.get("/state")
    assert final_state.status_code == 200
    assert final_state.json() == {"available": {"A": 4}, "active_ids": ["r2"]}