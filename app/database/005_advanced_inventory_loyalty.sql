CREATE TABLE IF NOT EXISTS price_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    old_cost_price INTEGER NOT NULL CHECK(old_cost_price >= 0),
    new_cost_price INTEGER NOT NULL CHECK(new_cost_price >= 0),
    old_sale_price INTEGER NOT NULL CHECK(old_sale_price >= 0),
    new_sale_price INTEGER NOT NULL CHECK(new_sale_price >= 0),
    changed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    reason TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS customer_loyalty (
    customer_id INTEGER PRIMARY KEY REFERENCES customers(id) ON DELETE CASCADE,
    points INTEGER NOT NULL DEFAULT 0 CHECK(points >= 0),
    lifetime_spend INTEGER NOT NOT NULL DEFAULT 0 CHECK(lifetime_spend >= 0),
    tier TEXT NOT NULL DEFAULT 'standard'
        CHECK(tier IN ('standard', 'silver', 'gold', 'platinum')),
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS loyalty_transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
    order_id INTEGER REFERENCES orders(id) ON DELETE SET NULL,
    points_delta INTEGER NOT NULL,
    description TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS stock_batches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    supplier_id INTEGER REFERENCES suppliers(id) ON DELETE SET NULL,
    quantity_original INTEGER NOT NULL CHECK(quantity_original >= 0),
    quantity_remaining INTEGER NOT NULL CHECK(quantity_remaining >= 0),
    unit_cost INTEGER NOT NULL CHECK(unit_cost >= 0),
    received_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    expires_at TEXT,
    CHECK(quantity_remaining <= quantity_original)
);

CREATE TABLE IF NOT EXISTS inventory_counts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_name TEXT NOT NULL,
    counted_by INTEGER REFERENCES users(id),
    status TEXT NOT NULL DEFAULT 'draft'
        CHECK(status IN ('draft', 'posted', 'cancelled')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    posted_at TEXT
);

CREATE TABLE IF NOT EXISTS inventory_count_lines (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    count_id INTEGER NOT NULL REFERENCES inventory_counts(id) ON DELETE CASCADE,
    product_id INTEGER NOT NULL REFERENCES products(id),
    system_quantity INTEGER NOT NULL CHECK(system_quantity >= 0),
    counted_quantity INTEGER NOT NULL CHECK(counted_quantity >= 0),
    difference INTEGER NOT NULL,
    UNIQUE(count_id, product_id)
);

CREATE TABLE IF NOT EXISTS barcode_aliases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    barcode TEXT NOT NULL UNIQUE,
    source TEXT NOT NULL DEFAULT 'manufacturer',
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS saved_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    report_name TEXT NOT NOT NULL UNIQUE,
    report_sql TEXT NOT NULL,
    parameters_json TEXT NOT NULL DEFAULT '{}',
    created_by INTEGER REFERENCES users(id),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_price_history_product ON price_history(product_id, changed_at);
CREATE INDEX IF NOT EXISTS idx_loyalty_transactions_customer ON loyalty_transactions(customer_id, created_at);
CREATE INDEX IF NOT EXISTS idx_stock_batches_product ON stock_batches(product_id, received_at);
CREATE INDEX IF NOT EXISTS idx_stock_batches_expiry ON stock_batches(expires_at);
CREATE INDEX IF NOT EXISTS idx_barcode_alias_active ON barcode_aliases(product_id, is_active);
CREATE INDEX IF NOT EXISTS idx_inventory_count_status ON inventory_counts(status, created_at);

CREATE VIEW IF NOT EXISTS v_low_stock AS
SELECT p.id,
       p.sku,
       p.name,
       p.stock,
       p.low_stock,
       CASE WHEN p.stock <= 0 THEN 'out'
            WHEN p.stock <= p.low_stock THEN 'low'
            ELSE 'healthy' END AS stock_status
FROM products p
WHERE p.is_active = 1;

CREATE VIEW IF NOT EXISTS v_inventory_value AS
SELECT p.id AS product_id,
       p.sku,
       p.name,
       p.stock,
       p.cost_price,
       p.stock * p.cost_price AS cost_value_vnd,
       p.sale_price,
       p.stock * p.sale_price AS retail_value_vnd
FROM products p
WHERE p.is_active = 1;

CREATE VIEW IF NOT EXISTS v_customer_loyalty AS
SELECT c.id AS customer_id,
       c.name,
       c.phone,
       COALESCE(cl.points, 0) AS points,
       COALESCE(cl.lifetime_spend, 0) AS lifetime_spend,
       COALESCE(cl.tier, 'standard') AS tier
FROM customers c
LEFT JOIN customer_loyalty cl ON cl.customer_id = c.id;
