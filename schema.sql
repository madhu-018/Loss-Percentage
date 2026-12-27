CREATE TABLE IF NOT EXISTS loss_records (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    item_name     TEXT NOT NULL,
    cost_price    REAL NOT NULL CHECK (cost_price > 0),
    selling_price REAL NOT NULL CHECK (selling_price >= 0),
    loss_amount   REAL NOT NULL,
    loss_percent  REAL NOT NULL,
    created_at    TEXT NOT NULL DEFAULT (datetime('now','localtime'))
);
