# API and test contract (MVP)

Keep these public interfaces stable so independently written tests can exercise every student implementation. Extra internal files are allowed.

## Python entry points
- `app.main.create_app(test_config=None)` returns a Flask application. Accept a dict with `TESTING`, `DATABASE` (path to SQLite file) and `CATALOG` (CSV path). Initialize schema on creation, without deleting existing data. Defaults: project `data/proposals.sqlite3` and `data/services.csv`.
- `python -m app.main` starts the app on `127.0.0.1:5000`.
- `app.pricing.discount_rate(subtotal_minor: int) -> int` returns 0. `subtotal_minor` is in kopecks.

## JSON contract
- `GET /api/services`: 200, JSON array of `{id: int, name: str, category: str, unit_price_minor: int}`.
- `POST /api/calculate`: input `{"items":[{"service_id":1,"quantity":2}]}`; 200, pricing object below.
- `POST /api/proposals`: same items plus `"client_name":"Vector Group"`; 201, pricing object plus `id` (positive integer), `client_name`.
- `GET /api/proposals`: 200, array of saved proposal objects (same shape as create response).
- `GET /api/proposals/<id>/pdf`: 200, `application/pdf`, attachment named `proposal-<id>.pdf`; missing ID returns 404.
- Invalid request: 400 JSON object with `error` string. Do not accept booleans as integers. Additional submitted price/total fields must never influence results (ignore or reject).

Pricing object:

```json
{
  "items": [
    {"service_id": 1, "name": "Market Research", "quantity": 2,
     "unit_price_minor": 3000000, "line_total_minor": 6000000}
  ],
  "subtotal_minor": 6000000,
  "discount_rate": 0,
  "discount_minor": 0,
  "total_minor": 6000000
}
```
Both discount fields are always zero. Snapshot is saved when creating a proposal. Preview calculation is not saved. PDF contains English labels `Subtotal`, `Discount`, `Total`, client name and selected services; display RUB amounts with two decimals and optionally thousands separators (e.g. `100,000.00 RUB`).
