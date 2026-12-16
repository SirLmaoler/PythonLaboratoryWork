# Лабораторная работа по Python: Вариант 1 - "Последняя коробка"

REST API сервис на FastAPI для резервирования товара на складе с хранением состояния в оперативной памяти.

## Требования и установка

1. Клонируйте репозиторий и перейдите в папку проекта:
   ```bash
   git clone https://github.com/SirLmaoler/PythonLaboratoryWork
   cd PythonLaboratoryWork
   ```
2. Создайте и активируйте виртуальное окружение (необходим Python 3.12):
   ```bash
   python -m venv .venv
   # Windows (PowerShell):
   .\.venv\Scripts\Activate.ps1
   # Linux / macOS:
   source .venv/bin/activate
   ```
   
3. Установите зависимости:
   ```bash
   pip install -r requirements-dev.txt
   ```

## Запуск сервиса

По умолчанию сервис загружает начальные данные из `examples/config.json`. Путь к альтернативному файлу конфигурации можно передать через переменную окружения `APP_CONFIG`.
Ниже приведены примеры как это можно сделать (нужен JSON-файл формата `{"stock": {"A": 5, "B": 10}}`).

  * Windows (PowerShell):
    ```powershell
    $env:APP_CONFIG="path/to/custom_config.json"
    python -m uvicorn app:app --reload
    ```
  * Windows (CMD):
    ```cmd
    set APP_CONFIG=path/to/custom_config.json
    python -m uvicorn app:app --reload
    ```
  * Linux / macOS:
    ```bash
    APP_CONFIG=path/to/custom_config.json python -m uvicorn app:app --reload
    ```

**Сервис запускается следующей командой:**
```bash
python -m uvicorn app:app --reload
```
Его можно открыть, перейдя по адресу: `http://127.0.0.1:8000`. Кроме того, после запуска доступна интерактивная документация Swagger UI по адресу: `http://127.0.0.1:8000/docs` - там можно нагляднее отправить все тестовые запросы прямо из браузера без использования терминала.

## Запуск тестов и линтера

Из корня репозитория:

```bash
python -m pytest -q
ruff check .
```

## Примеры запросов (`curl`)

1. **Проверить начальное состояние:**
   ```bash
   curl -i -X GET http://127.0.0.1:8000/state
   ```
   Ответ: Код - `200`, Тело - `{"available": {"A": 5}, "active_ids": []}`


2. **Зарезервировать 5 (все доступные) единиц товара `A` под ID `r1`:**
   ```bash
   curl -i -X POST http://127.0.0.1:8000/reservations \
     -H "Content-Type: application/json" \
     -d '{"id": "r1", "sku": "A", "quantity": 5}'
   ```
   Ответ: Код - `201`, Тело - `{"id": "r1"}`


3. **Попытка зарезервировать ещё 1 единицу товара при нехватке остатка под другим ID `r2`:**
   ```bash
   curl -i -X POST http://127.0.0.1:8000/reservations \
     -H "Content-Type: application/json" \
     -d '{"id": "r2", "sku": "A", "quantity": 1}'
   ```
   Ответ: Код - `409`, Тело - `{"detail": "insufficient_stock"}`


4. **Проверить, что после отказа состояние не изменилось:**
    ```bash
   curl -i http://127.0.0.1:8000/state
    ```
   Ответ: Код - `200`, Тело - `{"available": {"A": 0}, "active_ids": ["r1"]}`


5. **Отменить первый резерв `r1`:**
    ```bash
   curl -i -X DELETE http://127.0.0.1:8000/reservations/r1
   ```
   Ответ: Код - `204`, Тело - пустое


6. **Повторить резерв `r2` (ID остался свободным после отказа):**
   ```bash
   curl -i -X POST http://127.0.0.1:8000/reservations \
     -H "Content-Type: application/json" \
     -d '{"id": "r2", "sku": "A", "quantity": 1}'
   ```
   Ответ: Код - `201`, Тело - `{"id": "r2"}`


7. **Проверить итоговое состояние:**
   ```bash
   curl -i http://127.0.0.1:8000/state
   ```
   Ответ: Код - `200`, Тело - `{"available": {"A": 4}, "active_ids": ["r2"]}`

## Демонстрация работы GitHub Actions

* **Весь Pull Request с демонстрацией падения и исправления:** [Pull Request Link](https://github.com/SirLmaoler/PythonLaboratoryWork/pull/1)
* **Запуск с ошибкой (ошибка линтера Ruff):** [Failed CI Run Link](https://github.com/SirLmaoler/PythonLaboratoryWork/actions/runs/49890153371/job/153748663979?pr=1)
* **Запуск после исправления:** [Passed CI Run Link](https://github.com/SirLmaoler/PythonLaboratoryWork/actions/runs/49891257575/job/153752602408?pr=1)