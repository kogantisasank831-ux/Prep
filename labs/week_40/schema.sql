-- Fernhill Bikes (fictional): a bike-hire company with six stores.
-- svc_log came from an older workshop system, so its link to bikes is NOT declared.
CREATE TABLE stores (
  store_id  INTEGER PRIMARY KEY,
  name      TEXT NOT NULL UNIQUE,
  region    TEXT NOT NULL
);
CREATE TABLE staff (
  staff_id   INTEGER PRIMARY KEY,
  full_name  TEXT NOT NULL,
  store_id   INTEGER NOT NULL REFERENCES stores(store_id),
  manager_id INTEGER REFERENCES staff(staff_id)
);
CREATE TABLE customers (
  customer_id INTEGER PRIMARY KEY,
  full_name   TEXT NOT NULL,
  email       TEXT NOT NULL,
  tier        TEXT NOT NULL,
  home_store  INTEGER NOT NULL REFERENCES stores(store_id),
  joined_on   TEXT NOT NULL
);
CREATE TABLE models (
  model_id INTEGER PRIMARY KEY,
  name     TEXT NOT NULL,
  category TEXT NOT NULL
);
CREATE TABLE bikes (
  bike_id  INTEGER PRIMARY KEY,
  frame_no TEXT NOT NULL UNIQUE,
  model_id INTEGER NOT NULL REFERENCES models(model_id),
  store_id INTEGER NOT NULL REFERENCES stores(store_id)
);
CREATE TABLE rentals (
  rental_id   INTEGER PRIMARY KEY,
  customer_id INTEGER NOT NULL REFERENCES customers(customer_id),
  out_store   INTEGER NOT NULL REFERENCES stores(store_id),
  in_store    INTEGER NOT NULL REFERENCES stores(store_id),
  staff_id    INTEGER NOT NULL REFERENCES staff(staff_id),
  started_at  TEXT NOT NULL,
  status      TEXT NOT NULL CHECK (status IN ('B', 'O', 'R', 'X'))
);
CREATE TABLE rental_bikes (
  rental_id      INTEGER NOT NULL REFERENCES rentals(rental_id),
  bike_id        INTEGER NOT NULL REFERENCES bikes(bike_id),
  days           INTEGER NOT NULL,
  day_rate_cents INTEGER NOT NULL,
  PRIMARY KEY (rental_id, bike_id)
);
CREATE TABLE payments (
  payment_id   INTEGER PRIMARY KEY,
  rental_id    INTEGER NOT NULL REFERENCES rentals(rental_id),
  kind         TEXT NOT NULL CHECK (kind IN ('charge', 'refund')),
  amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
  paid_at      TEXT NOT NULL
);
CREATE TABLE svc_log (
  svc_id     INTEGER PRIMARY KEY,
  asset_tag  TEXT NOT NULL,
  opened_on  TEXT NOT NULL,
  reason     TEXT NOT NULL,
  cost_cents INTEGER NOT NULL
);
