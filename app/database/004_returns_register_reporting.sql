CREATE TABLE IF NOT EXISTS returns (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL REFERENCES orders(id),
    reason TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK(status IN ('pending', 'approved', 'rejected', 'refunded')),
    refund_amount INTEGER NOT NULL DEFAULT 0 CHECK(refund_amount >= 0),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    processed_at TEXT
);

CREATE TABLE IF NOT EXISTS return_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    return_id INTEGER NOT NULL REFERENCES returns(id) ON DELETE CASCADE,
    order_item_id INTEGER NOT NULL REFERENCES order_items(id),
    quantity INTEGER NOT NULL CHECK(quantity > 0),
    refund_unit_price INTEGER NOT NULL CHECK(refund_unit_price >= 0),
    UNIQUE(return_id, order_item_id)
);

CREATE TABLE IF NOT EXISTS cash_register_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES users(id),
    opening_cash INTEGER NOT NULL CHECK(opening_cash >= 0),
    expected_cash INTEGER NOT NULL DEFAULT 0 CHECK(expected_cash >= 0),
    counted_cash INTEGER CHECK(counted_cash IS NULL OR counted_cash >= 0),
    status TEXT NOT NULL DEFAULT 'open' CHECK(status IN ('open', 'closed')),
    opened_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    closed_at TEXT
);

CREATE TABLE IF NOT EXISTS cash_register_movements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL REFERENCES cash_register_sessions(id),
    direction TEXT NOT NULL CHECK(direction IN ('in', 'out')),
    amount INTEGER NOT NULL CHECK(amount > 0),
    reason TEXT NOT NULL,
    reference TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_returns_order_status ON returns(order_id, status);
CREATE INDEX IF NOT EXISTS idx_register_movements_session ON cash_register_movements(session_id, created_at);

CREATE VIEW IF NOT EXISTS v_daily_sales AS
SELECT date(o.created_at) AS sale_day,
       COUNT(*) AS order_count,
       COALESCE(SUM(o.subtotal), 0) AS subtotal_vnd,
       COALESCE(SUM(o.discount), 0) AS discount_vnd,
       COALESCE(SUM(o.total), 0) AS revenue_vnd
FROM orders AS o
WHERE o.status = 'paid'
GROUP BY date(o.created_at);

CREATE VIEW IF NOT EXISTS v_product_sales AS
SELECT p.id AS product_id,
       p.sku,
       p.name,
       COALESCE(SUM(CASE WHEN o.status = 'paid' THEN oi.quantity ELSE 0 END), 0) AS units_sold,
       COALESCE(SUM(CASE WHEN o.status = 'paid' THEN oi.quantity * oi.unit_price ELSE 0 END), 0) AS gross_vnd
FROM products AS p
LEFT JOIN order_items AS oi ON oi.product_id = p.id
LEFT JOIN orders AS o ON o.id = oi.order_id
GROUP BY p.id, p.sku, p.name;

CREATE VIEW IF NOT EXISTS v_payment_reconciliation AS
SELECT o.id AS order_id,
       o.total AS order_total_vnd,
       COALESCE(SUM(CASE WHEN p.method != 'credit' THEN p.amount ELSE 0 END), 0) AS received_vnd,
       o.total - COALESCE(SUM(CASE WHEN p.method != 'credit' THEN p.amount ELSE 0 END), 0) AS remaining_vnd
FROM orders AS o
LEFT JOIN payments AS p ON p.order_id = o.id
GROUP BY o.id, o.total;
